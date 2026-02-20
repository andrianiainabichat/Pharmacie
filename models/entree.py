from models.database import db
from datetime import date


class Entree(db.Model):
    __tablename__ = 'entree'

    numEntree   = db.Column(db.String(20), primary_key=True)
    numMedoc    = db.Column(db.String(20), db.ForeignKey('medicament.numMedoc'), nullable=False)
    stockEntree = db.Column(db.Integer, nullable=False)
    dateEntree  = db.Column(db.Date, nullable=False)

    def __repr__(self):
        return f'<Entree {self.numEntree}>'