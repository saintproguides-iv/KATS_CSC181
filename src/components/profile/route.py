from flask import Blueprint, render_template,url_for, render_template, request,redirect,session,flash
import psycopg2
from dotenv import load_dotenv
from supabase import create_client
from werkzeug.utils import secure_filename
from . import profile_model
from src.components.feed import feed_model
import os
profile_bp = Blueprint(
    'profile', 
    __name__,
    template_folder='../../../templates'
)

@profile_bp.route('/')
def profile_page():  
    msg = request.args.get('msg')  
    ProfileID, prof_pic,bio,cover_pic,name,interests,data,categories,ints,reviewblock,rating,cat_rates= profile_model.get_profile()
    return render_template('profile.html', active_page='profile',msg=msg,cat_rates=cat_rates,rating=rating,reviewblock=reviewblock,ProfileID = ProfileID,ints=ints,bio=bio,name=name,categories=categories, prof_pic=prof_pic, cover_pic=cover_pic, data=data, interests=interests)
@profile_bp.route("/post_skill", methods=['POST'])
def create():
    category = request.form['categories']
    offer = request.form['offer']
    swap = request.form['swap']
    feed_model.createpost(category, offer, swap)
        
    return redirect(url_for('profile.profile_page')) 
     
@profile_bp.route("/update_cover", methods=['POST'])
def cover_update():
    covpic_file = request.files.get("coverPhotoUpload")
    msg = profile_model.update_cover(covpic_file)
    flash(msg)
    return redirect(url_for('profile.profile_page')) 

@profile_bp.route("/update_profile", methods=['POST'])
def profile_update():
    profpic_file = request.files.get("profilePictureUpload")
    msg = profile_model.update_profile(profpic_file)
    flash(msg)
    return redirect(url_for('profile.profile_page')) 

@profile_bp.route("/update_bio", methods=['POST'])
def bioupdate():
    ProfileID = request.args.get('ProfileID', session["user_id"], type=int)
    bio = request.form['bioupdate']
    interests = request.form.getlist("interests")
    msg = profile_model.update_bio(bio, interests)
    flash(msg)
    return redirect(url_for('profile.profile_page', ProfileID=ProfileID)) 
@profile_bp.route("/postupdate", methods=['POST'])
def postupdate():
    Swapedit = request.form['Swapedit']
    Offeredit = request.form['Offeredit']
    Categedit = request.form['categoriesedit']
    postid = request.form['postid']
    msg = feed_model.updatepost(Offeredit, Swapedit, Categedit,postid)
    flash(msg)
    return redirect(url_for('profile.profile_page'))
@profile_bp.route("/postdelete", methods=['POST'])
def postdelete():
    postid = request.form['postid']
    print(postid)
    msg = feed_model.deletepost(postid)
    flash(msg)
    return redirect(url_for('profile.profile_page'))
