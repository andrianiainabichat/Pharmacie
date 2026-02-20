from models.database import db


class Medicament(db.Model):
    __tablename__ = 'medicament'

    numMedoc = db.Column(db.String(20), primary_key=True)
    Design = db.Column(db.String(100), nullable=False)
    prix_unitaire = db.Column(db.Integer, nullable=False)
    stock = db.Column(db.Integer, default=0)

    entrees = db.relationship('Entree', backref='medicament', lazy=True)
    achats = db.relationship('Achat', backref='medicament', lazy=True)

    def __repr__(self):
        return f'<Medicament {self.numMedoc} - {self.Design}>'