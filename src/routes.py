from flask import Blueprint, redirect, url_for, render_template, request, session

main_bp = Blueprint('main', __name__)

@main_bp.route('/')
def index():
    #If user is not logged in, show log-in page 
    if 'user' not in session:
        return render_template('landingpage.html')
    
    # Redirect '/' to dashboard page if logged in
    return redirect(url_for('dashboard.dashboard_page'))

@main_bp.route('/search')
def search():
    # Get the search query from the URL
    query = request.args.get('q')
    # In a real app, you would search your database here
    return render_template('search_results.html', query=query)

