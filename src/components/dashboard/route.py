from flask import Blueprint, render_template, session, redirect, url_for
import os
import psycopg2
from psycopg2.extras import RealDictCursor


def get_db_connection():
    """Establishes a connection to the PostgreSQL database."""
    # Ensure .env variables are loaded globally in your main app file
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
    # 2. Security Check: If not logged in, redirect to login page
    if not user_id:
        # Assuming your auth blueprint is registered as 'auth'
        return redirect(url_for('auth.login_page')) 

    current_user_name = "User" # Placeholder for current user's name

    try:
        # Use the connection context manager for safety
        with get_db_connection() as conn:
            with conn.cursor(cursor_factory=RealDictCursor) as cur:
                # Select only the 'name' column
                cur.execute("SELECT name FROM user_profile WHERE id = %s;", (user_id,))
                user = cur.fetchone()
                
                if user:
                    current_user_name = user['name']
                # If no user is found for the ID, the session might be stale, forcing a logout is safer.
                else:
                    session.clear()
                    return redirect(url_for('auth.login_page'))
                    
    except Exception as e:
        print(f"Database error fetching dashboard user data: {e}")
        # On a critical DB failure, redirect to a safe place
        return redirect(url_for('auth.logout'))
    
    return render_template('dashboard.html', username=current_user_name, active_page='dashboard')

