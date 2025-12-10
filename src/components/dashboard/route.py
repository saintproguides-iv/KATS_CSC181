from flask import Blueprint, render_template, session, redirect, url_for
import os
import psycopg2
from psycopg2.extras import RealDictCursor
from . import dashboard_model


def get_db_connection():
    """Establishes a connection to the PostgreSQL database."""
    return psycopg2.connect(
        dbname=os.getenv("DB_NAME"),
        user=os.getenv("DB_USER"),
        password=os.getenv("DB_PASSWORD"),
        host=os.getenv("DB_HOST"),
        port=os.getenv("DB_PORT")
    )

dashboard_bp = Blueprint(
    'dashboard', 
    __name__,
    template_folder='../../templates' 
)

@dashboard_bp.route('/')
def dashboard_page():
    user_id = session.get('user_id')
    if not user_id:
        return redirect(url_for('auth.login_page')) 
    rating = dashboard_model.get_rating()
    current_user_name = "User" # Placeholder for current user's name
    # current_user_name = "Kristelle"  # Placeholder for current user's name
    
    try:
        with get_db_connection() as conn:
            with conn.cursor(cursor_factory=RealDictCursor) as cur:
                
                cur.execute("SELECT name FROM user_profile WHERE id = %s;", (user_id,))
                user = cur.fetchone()
                
                if user:
                    current_user_name = user['name']
                    
                else:
                    session.clear()
                    return redirect(url_for('auth.login_page'))
                    
    except Exception as e:
        print(f"Database error fetching dashboard user data: {e}")
        return redirect(url_for('auth.logout'))
    
    return render_template('dashboard.html',rating=rating,username=current_user_name, active_page='dashboard')

