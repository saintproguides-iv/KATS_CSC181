from flask import Blueprint, render_template

dashboard_bp = Blueprint(
    'dashboard', 
    __name__,
    template_folder='../../templates' 
)

@dashboard_bp.route('/')
def dashboard_page():
    current_user_name = "Kristelle" # Placeholder for current user's name
    
    return render_template('dashboard.html', username=current_user_name, active_page='dashboard')

