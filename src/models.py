from flask_sqlalchemy import SQLAlchemy
from datetime import datetime

db = SQLAlchemy()

class UserProfile(db.Model):
    __tablename__ = "user_profiles"

    id = db.Column(db.Integer, primary_key=True)
    google_sub = db.Column(db.String(255), unique=True, nullable=False)  # from Google ID
    name = db.Column(db.String(255), nullable=False)
    email = db.Column(db.String(255), unique=True, nullable=False)
    profile_pic = db.Column(db.String(255))     # file path or URL
    cover_photo = db.Column(db.String(255))     # file path or URL
    interests = db.Column(db.ARRAY(db.String))  # store list of strings
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
