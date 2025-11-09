from . import db

class UserProfile(db.Model):
    __tablename__ = 'user_profiles'

    id = db.Column(db.Integer, primary_key=True)
    user_sub = db.Column(db.String(255), unique=True, nullable=False)  # Google 'sub' (unique ID)
    name = db.Column(db.String(255))
    email = db.Column(db.String(255), unique=True)
    profile_picture = db.Column(db.String(255))  # stored file path or URL
    cover_photo = db.Column(db.String(255))      # stored file path or URL
    interests = db.Column(db.ARRAY(db.String))   # PostgreSQL array of text values
    
