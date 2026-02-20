from flask import Blueprint, render_template, redirect, url_for, flash, request, make_response
from flask_login import login_required
from models.database import db
from models.achat import Achat
from models.medicament import Medicament
from datetime import date
from io import BytesIO

from reportlab.lib.pagesizes import A4
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import cm
from reportlab.platypus import (
    SimpleDocTemplate, Table, TableStyle,
    Paragraph, Spacer, HRFlowable
)

achat_bp = Blueprint('achats', __name__)

GREEN_DARK  = colors.HexColor('#1a6b3c')
GREEN_LIGHT = colors.HexColor('#e8f5ee')
GRAY_DARK   = colors.HexColor('#222222')
GRAY_MID    = colors.HexColor('#aaaaaa')


def parse_date(date_str):
    """
    Convertit une chaîne 'YYYY-MM-DD' en objet datetime.date.
    SQLAlchemy SQLite n'accepte QUE des objets date Python, jamais des strings.
    """
    if date_str and date_str.strip():
        try:
            return date.fromisoformat(date_str.strip())
        except (ValueError, AttributeError):
            pass
    return date.today()


@achat_bp.route('/')
@login_required
def list():
    achats = Achat.query.order_by(Achat.dateAchat.desc()).all()
    return render_template('achats/list.html', achats=achats)


@achat_bp.route('/add', methods=['GET', 'POST'])
@login_required
def add():
    medicaments = Medicament.query.order_by(Medicament.Design).all()

    if request.method == 'POST':
        numAchat  = request.form.get('numAchat', '').strip()
        numMedoc  = request.form.get('numMedoc', '').strip()
        nomClient = request.form.get('nomClient', '').strip()
        nbr_str   = request.form.get('nbr', '0').strip()
        date_str  = request.form.get('dateAchat', '').strip()

        # Validation champs obligatoires
        if not numAchat:
            flash("Le numéro d'achat est obligatoire.", 'danger')
            return render_template('achats/form.html', medicaments=medicaments)

        if Achat.query.get(numAchat):
            flash("Ce numéro d'achat existe déjà.", 'danger')
            return render_template('achats/form.html', medicaments=medicaments)

        med = Medicament.query.get(numMedoc)
        if not med:
            flash('Veuillez sélectionner un médicament valide.', 'danger')
            return render_template('achats/form.html', medicaments=medicaments)

        try:
            nbr = int(nbr_str)
            if nbr <= 0:
                raise ValueError
        except (ValueError, TypeError):
            flash('La quantité doit être un entier positif.', 'danger')
            return render_template('achats/form.html', medicaments=medicaments)

        # Vérification stock insuffisant (-1)
        if med.stock < nbr:
            flash(
                f'Stock insuffisant ! Stock disponible pour "{med.Design}" : {med.stock} (-1)',
                'danger'
            )
            return render_template('achats/form.html', medicaments=medicaments)

        # Conversion explicite de la date : string -> objet date Python
        date_achat = parse_date(date_str)

        achat = Achat(
            numAchat=numAchat,
            numMedoc=numMedoc,
            nomClient=nomClient,
            nbr=nbr,
            dateAchat=date_achat   # objet datetime.date, jamais une string
        )
        med.stock -= nbr
        db.session.add(achat)
        db.session.commit()
        flash('Achat enregistré avec succès !', 'success')
        return redirect(url_for('achats.list'))

    return render_template('achats/form.html', medicaments=medicaments)


@achat_bp.route('/delete/<string:numAchat>')
@login_required
def delete(numAchat):
    achat = Achat.query.get_or_404(numAchat)
    med = Medicament.query.get(achat.numMedoc)
    if med:
        med.stock += achat.nbr
    db.session.delete(achat)
    db.session.commit()
    flash('Achat supprimé et stock restauré.', 'warning')
    return redirect(url_for('achats.list'))


@achat_bp.route('/facture/<string:nomClient>/<string:date_achat>')
@login_required
def facture_pdf(nomClient, date_achat):
    """Génère une facture PDF pour tous les achats d'un client à une date donnée."""
    # date_achat dans l'URL est une string — on filtre avec la date Python
    date_obj = parse_date(date_achat)
    achats = Achat.query.filter_by(nomClient=nomClient, dateAchat=date_obj).all()

    if not achats:
        flash('Aucun achat trouvé pour générer la facture.', 'warning')
        return redirect(url_for('achats.list'))

    buffer = BytesIO()
    doc = SimpleDocTemplate(
        buffer, pagesize=A4,
        leftMargin=2*cm, rightMargin=2*cm,
        topMargin=2*cm, bottomMargin=2*cm
    )
    styles = getSampleStyleSheet()
    story  = []

    # En-tête
    title_style = ParagraphStyle(
        'CustomTitle', parent=styles['Title'],
        textColor=GREEN_DARK, fontSize=22, spaceAfter=4
    )
    sub_style = ParagraphStyle(
        'Sub', parent=styles['Normal'],
        textColor=GRAY_MID, fontSize=10, spaceAfter=2
    )
    normal_bold = ParagraphStyle(
        'NormalBold', parent=styles['Normal'],
        fontSize=11, spaceAfter=4
    )
    footer_style = ParagraphStyle(
        'Footer', parent=styles['Normal'],
        fontSize=9, textColor=GRAY_MID,
        alignment=1, spaceBefore=8
    )

    story.append(Paragraph('PHARMACIE', title_style))
    story.append(Paragraph('Gestion des médicaments', sub_style))
    story.append(HRFlowable(width='100%', thickness=2, color=GREEN_DARK, spaceAfter=12))
    story.append(Paragraph(f'<b>Date :</b> {date_achat}', normal_bold))
    story.append(Paragraph(f'<b>Nom du client :</b> {nomClient}', normal_bold))
    story.append(Spacer(1, 16))

    # Tableau des articles
    table_data = [['Désignation', 'Prix unitaire', 'Quantité', 'Total']]
    total_general = 0

    for achat in achats:
        med = Medicament.query.get(achat.numMedoc)
        if med:
            total = med.prix_unitaire * achat.nbr
            total_general += total
            table_data.append([
                med.Design,
                f'{med.prix_unitaire:,} Ar'.replace(',', ' '),
                str(achat.nbr),
                f'{total:,} Ar'.replace(',', ' ')
            ])

    table_data.append(['', '', 'TOTAL', f'{total_general:,} Ar'.replace(',', ' ')])

    table = Table(table_data, colWidths=[9*cm, 4*cm, 3*cm, 4*cm])
    table.setStyle(TableStyle([
        ('BACKGROUND',     (0, 0),  (-1, 0),  GREEN_DARK),
        ('TEXTCOLOR',      (0, 0),  (-1, 0),  colors.white),
        ('FONTNAME',       (0, 0),  (-1, 0),  'Helvetica-Bold'),
        ('FONTSIZE',       (0, 0),  (-1, 0),  11),
        ('FONTSIZE',       (0, 1),  (-1, -2), 10),
        ('ROWBACKGROUNDS', (0, 1),  (-1, -2), [colors.white, GREEN_LIGHT]),
        ('BACKGROUND',     (0, -1), (-1, -1), GRAY_DARK),
        ('TEXTCOLOR',      (0, -1), (-1, -1), colors.white),
        ('FONTNAME',       (0, -1), (-1, -1), 'Helvetica-Bold'),
        ('FONTSIZE',       (0, -1), (-1, -1), 11),
        ('ALIGN',          (1, 0),  (-1, -1), 'CENTER'),
        ('ALIGN',          (0, 0),  (0, -1),  'LEFT'),
        ('GRID',           (0, 0),  (-1, -2), 0.5, GRAY_MID),
        ('LINEBELOW',      (0, -2), (-1, -2), 1.5, GREEN_DARK),
        ('TOPPADDING',     (0, 0),  (-1, -1), 8),
        ('BOTTOMPADDING',  (0, 0),  (-1, -1), 8),
        ('LEFTPADDING',    (0, 0),  (-1, -1), 10),
    ]))

    story.append(table)
    story.append(Spacer(1, 24))
    story.append(HRFlowable(width='100%', thickness=1, color=GRAY_MID))
    story.append(Paragraph(
        '<i>Merci de votre confiance. Conservez cette facture pour tout remboursement.</i>',
        footer_style
    ))

    doc.build(story)
    buffer.seek(0)

    response = make_response(buffer.read())
    response.headers['Content-Type'] = 'application/pdf'
    response.headers['Content-Disposition'] = (
        f'inline; filename=facture_{nomClient}_{date_achat}.pdf'
    )
    return response