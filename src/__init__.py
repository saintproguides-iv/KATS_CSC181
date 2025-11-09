from flask import Flask
from flask_sqlalchemy import SQLAlchemy
from src.models import db

 

def create_app():
    """Application factory function."""
    
    app = Flask(__name__, 
                template_folder='templates',  # Find templates in 'src/templates'
                static_folder='../assets')   # Find static files in 'assets'
    app.secret_key = "AlGregandFriends"  # kinda like the password for google auth   

    # Configure PostgreSQL
    app.config["SQLALCHEMY_DATABASE_URI"] = "postgresql://KATS:hello123@localhost:5432/KATS"
    app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False     

    db.init_app(app)
                                  

    # --- Import Blueprints ---
    from .routes import main_bp
    from .auth.routes import auth_bp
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
