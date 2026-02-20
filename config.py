import os

class Config:
    SECRET_KEY = os.environ.get('SECRET_KEY', 'pharmacie-secret-key-2024')
    SQLALCHEMY_DATABASE_URI = 'sqlite:///pharmacie.db'
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    WTF_CSRF_ENABLED = True