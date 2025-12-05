from flask import Blueprint, render_template,url_for, render_template, request,redirect,session,flash
import psycopg2
from dotenv import load_dotenv
from supabase import create_client
from werkzeug.utils import secure_filename
import os
SUPABASE_URL = os.getenv("SUPABASE_URL")
SUPABASE_KEY = os.getenv("SUPABASE_KEY")
SUPABASE_BUCKET = os.getenv("SUPABASE_BUCKET", "uploads")

supabase = create_client(SUPABASE_URL, SUPABASE_KEY)

UPLOAD_FOLDER = os.path.join(os.path.dirname(__file__), "..", "static", "uploads")
os.makedirs(UPLOAD_FOLDER, exist_ok=True)
def get_conn():
    conn = psycopg2.connect(database=os.getenv("DB_NAME"),
                           user=os.getenv("DB_USER"),
                           password=os.getenv("DB_PASSWORD"),
                           host=os.getenv("DB_HOST"), 
                           port=os.getenv("DB_PORT"))
    return conn

def update_cover():
    conn = get_conn()
    cur = conn.cursor()
    print("here")
    covpic_file = request.files.get("coverPhotoUpload")
    print("here4")
    if covpic_file and covpic_file.filename:
        filename = secure_filename(covpic_file.filename)
        file_ext = os.path.splitext(filename)[1].lower() or '.png'
        ext_without_dot = file_ext[1:] if file_ext.startswith('.') else file_ext
        if ext_without_dot == 'jpeg':
            ext_without_dot = 'jpg'
        allowed_extensions = ['jpg', 'jpeg', 'png']
        if ext_without_dot not in allowed_extensions:
            flash("Invalid file type. Only image files (JPG, JPEG, PNG) are allowed.")
            cur.close()
            conn.close()
            return redirect(url_for('profile.profile_page')) 
        
        content_type = f"image/{ext_without_dot}"
        unique_filename = f"cover_{session['user_id']}_{filename}"
        file_data = covpic_file.read()
        
        try:
            print(f"Uploading cover photo '{unique_filename}' to Supabase...")
            supabase.storage.from_(SUPABASE_BUCKET).upload(
                unique_filename,
                file_data,
                file_options={"content-type": content_type, "upsert": "true"}
            )
            cover_photo_url = supabase.storage.from_(SUPABASE_BUCKET).get_public_url(unique_filename)
            print(f"Uploaded cover photo URL: {cover_photo_url}")
          
            query = '''UPDATE user_profile SET cover_photo = %s WHERE id = %s '''
            cur.execute(query
            ,
            (cover_photo_url, session["user_id"] ))
            conn.commit()
            conn.close()
        except Exception as e:
            print(f"Error uploading cover photo: {e}")
            flash("Failed to upload cover photo.")
            
def update_profile():
    conn = get_conn()
    cur = conn.cursor()
    
    profpic_file = request.files.get("profilePictureUpload")
   
    if profpic_file and profpic_file.filename:
        filename = secure_filename(profpic_file.filename)
        file_ext = os.path.splitext(filename)[1].lower() or '.png'
        ext_without_dot = file_ext[1:] if file_ext.startswith('.') else file_ext
        if ext_without_dot == 'jpeg':
            ext_without_dot = 'jpg'
        allowed_extensions = ['jpg', 'jpeg', 'png']
        if ext_without_dot not in allowed_extensions:
            flash("Invalid file type. Only image files (JPG, JPEG, PNG) are allowed.")
            cur.close()
            conn.close()
            return redirect(url_for('profile.profile_page')) 
        
        content_type = f"image/{ext_without_dot}"
        unique_filename = f"cover_{session['user_id']}_{filename}"
        file_data = profpic_file.read()
        
        try:
            print(f"Uploading cover photo '{unique_filename}' to Supabase...")
            supabase.storage.from_(SUPABASE_BUCKET).upload(
                unique_filename,
                file_data,
                file_options={"content-type": content_type, "upsert": "true"}
            )
            prof_photo_url = supabase.storage.from_(SUPABASE_BUCKET).get_public_url(unique_filename)
            print(f"Uploaded cover photo URL: {prof_photo_url}")
          
            query = '''UPDATE user_profile SET profile_pic = %s WHERE id = %s '''
            cur.execute(query
            ,
            (prof_photo_url, session["user_id"] ))
            conn.commit()
            conn.close()
        except Exception as e:
            print(f"Error uploading cover photo: {e}")
            flash("Failed to upload cover photo.")

def update_bio():
    conn = get_conn()
    cur = conn.cursor()
    ProfileID = request.args.get('ProfileID', session["user_id"], type=int)
    bio = request.form['bioupdate']
    interests = request.form.getlist("interests")
    cur.execute("""
            UPDATE user_profile
            SET bio_description = %s, interests = %s
            WHERE id = %s;
        """, (bio, ", ".join(interests) if interests else None, session["user_id"]))
    print("queues")
    conn.commit()
    conn.close()
    return ProfileID