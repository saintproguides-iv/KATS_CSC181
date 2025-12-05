from flask import Blueprint, render_template, redirect, url_for, render_template, request,session
import psycopg2
from dotenv import load_dotenv
from . import feed_model
import os


feed_bp = Blueprint(
    'feed',  
    __name__,
    template_folder='../../../templates' 
)

@feed_bp.route('/', methods=['POST', 'GET'])
def feed_page():
    name,items_on_page,profile_pic_data,categories,total_pages,page=feed_model.get_feed()
    
    return render_template('feed.html', active_page='feed',name=name, items=items_on_page, profpic=profile_pic_data, categories = categories, total_pages = total_pages, page=page)
@feed_bp.route("/post_skill", methods=['POST'])
def create():
    category = request.form['categories']
    offer = request.form['offer']
    swap = request.form['swap']
    msg2 = feed_model.createpost(category, offer, swap)
        
    return redirect(url_for('feed.feed_page', msg2=msg2))
@feed_bp.route("/postedit", methods=['POST'])
def postupdate():
    Swapedit = request.form['Swapedit']
    Offeredit = request.form['Offeredit']
    Categedit = request.form['categoriesedit']
    postid = request.form['postid']
    feed_model.updatepost(Offeredit, Swapedit, Categedit,postid)
    return redirect(url_for('feed.feed_page'))
@feed_bp.route("/postdelete", methods=['POST'])
def postdelete():
    postid = request.form['postid']
    print(postid)
    feed_model.deletepost(postid)
    return redirect(url_for('feed.feed_page'))
       
     