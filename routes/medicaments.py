from flask import Blueprint, render_template, redirect, url_for, flash, request
from flask_login import login_required
from models.database import db
from models.medicament import Medicament

med_bp = Blueprint('medicaments', __name__)


@med_bp.route('/')
@login_required
def list():
    search = request.args.get('search', '').strip()
    if search:
        meds = Medicament.query.filter(Medicament.Design.like(f'%{search}%')).all()
    else:
        meds = Medicament.query.all()
    return render_template('medicaments/list.html', medicaments=meds, search=search)


@med_bp.route('/add', methods=['GET', 'POST'])
@login_required
def add():
    if request.method == 'POST':
        numMedoc     = request.form.get('numMedoc', '').strip()
        Design       = request.form.get('Design', '').strip()
        prix_unitaire = request.form.get('prix_unitaire', 0)

        if Medicament.query.get(numMedoc):
            flash('Ce numéro de médicament existe déjà.', 'danger')
            return render_template('medicaments/form.html', action='Ajouter', med=None)

        med = Medicament(
            numMedoc=numMedoc,
            Design=Design,
            prix_unitaire=int(prix_unitaire),
            stock=0
        )
        db.session.add(med)
        db.session.commit()
        flash('Médicament ajouté avec succès !', 'success')
        return redirect(url_for('medicaments.list'))

    return render_template('medicaments/form.html', action='Ajouter', med=None)


@med_bp.route('/edit/<string:numMedoc>', methods=['GET', 'POST'])
@login_required
def edit(numMedoc):
    med = Medicament.query.get_or_404(numMedoc)

    if request.method == 'POST':
        med.Design        = request.form.get('Design', '').strip()
        med.prix_unitaire = int(request.form.get('prix_unitaire', med.prix_unitaire))
        db.session.commit()
        flash('Médicament modifié avec succès !', 'success')
        return redirect(url_for('medicaments.list'))

    return render_template('medicaments/form.html', action='Modifier', med=med)


@med_bp.route('/delete/<string:numMedoc>')
@login_required
def delete(numMedoc):
    med = Medicament.query.get_or_404(numMedoc)
    db.session.delete(med)
    db.session.commit()
    flash('Médicament supprimé.', 'warning')
    return redirect(url_for('medicaments.list'))