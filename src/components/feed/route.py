from flask import Blueprint, render_template

feed_bp = Blueprint(
    'feed',  
    __name__,
    template_folder='../../../templates' 
)

@feed_bp.route('/')
def feed_page():
    return render_template('feed.html', active_page='feed')
