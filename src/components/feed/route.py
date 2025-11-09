from flask import Blueprint, render_template

feed_bp = Blueprint(
    'feed',  
    __name__,
    template_folder='../../../templates' 
)

@feed_bp.route('/')
def feed_page():
    items = ["1st", "2nd", "3rd","4th","5th" ]
    return render_template('feed.html', active_page='feed', items=items)
