from flask import Flask, session, url_for
from dotenv import load_dotenv 
from supabase import create_client
from flask_socketio import SocketIO
import os
from src.components.profile import profile_model
#Global Variables
socketio = None 
supabase = None 

def create_app():
    """Application factory function."""

    global SocketIO, supabase
    load_dotenv()
    
    
    app = Flask(__name__, 
                template_folder='templates',  # Find templates in 'src/templates'
                static_folder='../assets')   # Find static files in 'assets'
    app.secret_key = os.getenv("SECRET_KEY", "dev_secret_key")  # kinda like the password  

    @app.context_processor
    def inject_user_profile():
        if "user_id" in session:
            prof_pic, name = profile_model.get_profile_header(session["user_id"])
        else:
            prof_pic = url_for('static', filename='images/default_avatar.png')
            name = "Guest"
        return dict(prof_pic=prof_pic, name=name)

    # Initialize Supabase only once
    SUPABASE_URL = os.getenv("SUPABASE_URL")
    SUPABASE_KEY = os.getenv("SUPABASE_KEY")

    if not SUPABASE_URL or not SUPABASE_KEY:
        raise ValueError("Missing Supabase credentials in .env file!")

    supabase = create_client(SUPABASE_URL, SUPABASE_KEY)
    print("Supabase connected successfully!")

    socketio = SocketIO(app, cors_allowed_origins="*")
    print("Flask-socketio connected successfully!")

    # --- Import Blueprints ---
    from .routes import main_bp
    from .components.auth.routes import auth_bp
    from .components.dashboard.route import dashboard_bp
    from .components.feed.route import feed_bp
    from .components.myswap.route import myswap_bp
    from .components.messages.route import messages_bp  
    from .components.profile.route import profile_bp
    from .components.settings.route import settings_bp
    from .components.notifications.route import notifications_bp

    from .components.messages.route import register_socket_handlers
    register_socket_handlers(socketio)

    # --- Register Blueprints ---
    app.register_blueprint(main_bp)
    app.register_blueprint(auth_bp, url_prefix='/auth')
    app.register_blueprint(dashboard_bp, url_prefix='/dashboard')
    app.register_blueprint(feed_bp, url_prefix='/feed')
    app.register_blueprint(myswap_bp, url_prefix='/myswap')
    app.register_blueprint(messages_bp, url_prefix='/messages')
    app.register_blueprint(profile_bp, url_prefix='/profile')
    app.register_blueprint(settings_bp, url_prefix='/settings')
    app.register_blueprint(notifications_bp, url_prefix= '/notifications')

    #something so socketio can be accessed and store instances of flask
    app.extensions['socketio'] = socketio

    return app
