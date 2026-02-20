from flask import Blueprint, render_template
from flask_login import login_required
from models.database import db
from models.medicament import Medicament
from models.achat import Achat
from sqlalchemy import func
from datetime import date, timedelta
import calendar

dashboard_bp = Blueprint('dashboard', __name__)

@dashboard_bp.route('/')
@login_required
def index():
    # Médicaments en rupture de stock (moins de 5)
    ruptures = Medicament.query.filter(Medicament.stock < 5).all()

    # Recette totale
    achats = Achat.query.all()
    recette_totale = sum(
        a.nbr * Medicament.query.get(a.numMedoc).prix_unitaire
        for a in achats
        if Medicament.query.get(a.numMedoc)
    )

    # 5 médicaments les plus vendus
    top5 = (
        db.session.query(
            Achat.numMedoc,
            func.sum(Achat.nbr).label('total_vendu')
        )
        .group_by(Achat.numMedoc)
        .order_by(func.sum(Achat.nbr).desc())
        .limit(5)
        .all()
    )
    top5_data = []
    for row in top5:
        med = Medicament.query.get(row.numMedoc)
        if med:
            top5_data.append({'nom': med.Design, 'vendu': row.total_vendu})

    # Histogramme recettes 5 derniers mois
    today = date.today()
    mois_labels = []
    mois_recettes = []

    for i in range(4, -1, -1):
        # Calculer le mois
        year = today.year
        month = today.month - i
        while month <= 0:
            month += 12
            year -= 1
        
        debut = date(year, month, 1)
        fin = date(year, month, calendar.monthrange(year, month)[1])
        mois_labels.append(f'{calendar.month_abbr[month]} {year}')

        achats_mois = Achat.query.filter(
            Achat.dateAchat >= debut,
            Achat.dateAchat <= fin
        ).all()
        recette_mois = sum(
            a.nbr * Medicament.query.get(a.numMedoc).prix_unitaire
            for a in achats_mois
            if Medicament.query.get(a.numMedoc)
        )
        mois_recettes.append(recette_mois)

    return render_template(
        'dashboard/index.html',
        ruptures=ruptures,
        recette_totale=recette_totale,
        top5=top5_data,
        mois_labels=mois_labels,
        mois_recettes=mois_recettes
    )