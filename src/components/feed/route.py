from flask import Blueprint, render_template, redirect, url_for, render_template, request,session
import psycopg2
from dotenv import load_dotenv
import os


feed_bp = Blueprint(
    'feed',  
    __name__,
    template_folder='../../../templates' 
)

@feed_bp.route('/', methods=['POST', 'GET'])
def feed_page():
  
    
    return render_template('feed.html', active_page='feed')
