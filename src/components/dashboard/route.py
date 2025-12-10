from flask import Blueprint, render_template, session, redirect, url_for
from ..myswap import my_swap_models
from . import dashboard_model

dashboard_bp = Blueprint(
    'dashboard', 
    __name__,
    template_folder='../../templates' 
)

@dashboard_bp.route('/', methods=['GET'])
def dashboard_page():
    user_id = session.get("user_id")
    username = session.get("username")
    rating = dashboard_model.get_rating()
    if not user_id:
        return redirect(url_for('auth.login')) 
       
    swap_counts = {}
    try:
        swap_counts = my_swap_models.fetch_swap_counts(user_id)

    except Exception as e:
        print(f"Error fetching dashboard counts: {e}")
        # Default to 0 counts on error
        swap_counts = {
            'active_swaps': 0, 
            'incoming_requests': 0, 
            'completed_tasks': 0, 
            'sent_requests': 0, 
            'cancelled_tasks': 0
        }
        user_rating = "N/A"

    return render_template('dashboard.html', 
                           rating=rating,
                           username=username,
                           active_page='dashboard',
                           swap_counts=swap_counts,
                           user_rating=user_rating
                          )