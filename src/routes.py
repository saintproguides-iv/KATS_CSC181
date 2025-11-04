from flask import Blueprint, redirect, url_for, render_template, request, session, current_app, abort, flash
from google_auth_oauthlib.flow import Flow
import google.auth.transport.requests
import google.oauth2.id_token
import requests
from cachecontrol import CacheControl 
import os

main_bp = Blueprint('main', __name__)

@main_bp.route('/')
def index():
    # Redirect '/' to dashboard page
    return redirect(url_for('dashboard.dashboard_page'))

@main_bp.route('/search')
def search():
    # Get the search query from the URL
    query = request.args.get('q')
    # In a real app, you would search your database here
    return render_template('search_results.html', query=query)

