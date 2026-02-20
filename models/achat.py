from models.database import db
from datetime import date


class Achat(db.Model):
    __tablename__ = 'achat'

    numAchat  = db.Column(db.String(20), primary_key=True)
    numMedoc  = db.Column(db.String(20), db.ForeignKey('medicament.numMedoc'), nullable=False)
    nomClient = db.Column(db.String(100), nullable=False)
    nbr       = db.Column(db.Integer, nullable=False)
    dateAchat = db.Column(db.Date, nullable=False)

    def __repr__(self):
        return f'<Achat {self.numAchat}>'