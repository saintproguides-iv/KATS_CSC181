from flask import Blueprint, render_template,url_for, render_template, request,redirect
import psycopg2
from dotenv import load_dotenv
import os
profile_bp = Blueprint(
    'profile', 
    __name__,
    template_folder='../../../templates'
)

@profile_bp.route('/')
def profile_page():    
 
    return render_template('profile.html', active_page='profile')


     