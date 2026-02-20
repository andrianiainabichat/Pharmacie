from flask import Blueprint, render_template, redirect, url_for, flash, request
from flask_login import login_required
from models.database import db
from models.entree import Entree
from models.medicament import Medicament
from datetime import date

entree_bp = Blueprint('entrees', __name__)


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


@entree_bp.route('/')
@login_required
def list():
    entrees = Entree.query.order_by(Entree.dateEntree.desc()).all()
    return render_template('entrees/list.html', entrees=entrees)


@entree_bp.route('/add', methods=['GET', 'POST'])
@login_required
def add():
    medicaments = Medicament.query.order_by(Medicament.Design).all()

    if request.method == 'POST':
        numEntree   = request.form.get('numEntree', '').strip()
        numMedoc    = request.form.get('numMedoc', '').strip()
        stockEntree = request.form.get('stockEntree', '0').strip()
        date_str    = request.form.get('dateEntree', '').strip()

        # Validation champs obligatoires
        if not numEntree:
            flash("Le numéro d'entrée est obligatoire.", 'danger')
            return render_template('entrees/form.html', medicaments=medicaments)

        if Entree.query.get(numEntree):
            flash("Ce numéro d'entrée existe déjà.", 'danger')
            return render_template('entrees/form.html', medicaments=medicaments)

        med = Medicament.query.get(numMedoc)
        if not med:
            flash('Veuillez sélectionner un médicament valide.', 'danger')
            return render_template('entrees/form.html', medicaments=medicaments)

        try:
            stock_int = int(stockEntree)
            if stock_int <= 0:
                raise ValueError
        except (ValueError, TypeError):
            flash('La quantité doit être un entier positif.', 'danger')
            return render_template('entrees/form.html', medicaments=medicaments)

        # Conversion explicite de la date : string -> objet date Python
        date_entree = parse_date(date_str)

        entree = Entree(
            numEntree=numEntree,
            numMedoc=numMedoc,
            stockEntree=stock_int,
            dateEntree=date_entree   # objet datetime.date, jamais une string
        )
        med.stock += stock_int
        db.session.add(entree)
        db.session.commit()
        flash(
            f'Entrée enregistrée. Stock de "{med.Design}" mis à jour : {med.stock} unité(s).',
            'success'
        )
        return redirect(url_for('entrees.list'))

    return render_template('entrees/form.html', medicaments=medicaments)


@entree_bp.route('/delete/<string:numEntree>')
@login_required
def delete(numEntree):
    entree = Entree.query.get_or_404(numEntree)
    med = Medicament.query.get(entree.numMedoc)
    if med:
        med.stock = max(0, med.stock - entree.stockEntree)
    db.session.delete(entree)
    db.session.commit()
    flash('Entrée supprimée et stock ajusté.', 'warning')
    return redirect(url_for('entrees.list'))