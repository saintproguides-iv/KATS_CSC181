from flask import Flask
from flask_sqlalchemy import SQLAlchemy
from src.models import db
from dotenv import load_dotenv
from supabase import create_client
import os

supabase = None #making it a global variable

def create_app():
    """Application factory function."""
    global supabase
    load_dotenv()
    
    
    app = Flask(__name__, 
                template_folder='templates',  # Find templates in 'src/templates'
                static_folder='../assets')   # Find static files in 'assets'
    app.secret_key = os.getenv("SECRET_KEY", "dev_secret_key")  # kinda like the password  

    # Configure PostgreSQL
    app.config["SQLALCHEMY_DATABASE_URI"] = os.getenv("Database_URL","postgresql://KATS:hello123@localhost:5432/KATS")
    app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False     

    db.init_app(app)
                                  

    # ✅ Initialize Supabase only once
    SUPABASE_URL = os.getenv("SUPABASE_URL")
    SUPABASE_KEY = os.getenv("SUPABASE_KEY")

    if not SUPABASE_URL or not SUPABASE_KEY:
        raise ValueError("Missing Supabase credentials in .env file!")

    supabase = create_client(SUPABASE_URL, SUPABASE_KEY)
    print("✅ Supabase connected successfully!")

    # --- Import Blueprints ---
    from .routes import main_bp
    from .components.auth.routes import auth_bp
    from .components.dashboard.route import dashboard_bp
    from .components.feed.route import feed_bp
    from .components.myswap.route import myswap_bp
    from .components.messages.route import messages_bp  
    from .components.profile.route import profile_bp
    from .components.settings.route import settings_bp
    


    # --- Register Blueprints ---
    app.register_blueprint(main_bp)
    app.register_blueprint(auth_bp, url_prefix="/auth")
    app.register_blueprint(dashboard_bp, url_prefix='/dashboard')
    app.register_blueprint(feed_bp, url_prefix='/feed')
    app.register_blueprint(myswap_bp, url_prefix='/myswap')
    app.register_blueprint(messages_bp, url_prefix='/messages')
    app.register_blueprint(profile_bp, url_prefix='/profile')
    app.register_blueprint(settings_bp, url_prefix='/settings')

    with app.app_context():
        db.create_all() #create tables automatically
        print("Database connected and tables created successfully!")

    return app
