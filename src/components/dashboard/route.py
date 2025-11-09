from flask import Blueprint, render_template, session, redirect, url_for, render_template 
from src.models import db, UserProfile

dashboard_bp = Blueprint(
    'dashboard', 
    __name__,
    template_folder='../../templates' 
)

@dashboard_bp.route('/')
def dashboard_page():
    """Main dashboard view — only accessible after login and profile completion."""
    
    # if user not logged in
    if "user" not in session:
        return redirect(url_for("auth.login_page"))
    
    google_sub = session["user"]["sub"]

    # Retrieve the user profile from the database with the prereq data and all
    user = UserProfile.query.filter_by(google_sub=google_sub).first()

    if not user:
        # If the user somehow skipped profile completion
        return redirect(url_for("auth.complete_profile"))

    # Split interests (stored as CSV in DB)
    interests = user.interests.split(",") if user.interests else []

    return render_template(
        'dashboard.html',
        user=user,
        interests=interests,
        active_page='dashboard'
    )
