from flask import Blueprint, render_template,url_for, render_template, request,redirect,session,flash
import psycopg2
from dotenv import load_dotenv
from supabase import create_client
from werkzeug.utils import secure_filename
import os
profile_bp = Blueprint(
    'profile', 
    __name__,
    template_folder='../../../templates'
)
load_dotenv()
SUPABASE_URL = os.getenv("SUPABASE_URL")
SUPABASE_KEY = os.getenv("SUPABASE_KEY")
SUPABASE_BUCKET = os.getenv("SUPABASE_BUCKET", "uploads")

supabase = create_client(SUPABASE_URL, SUPABASE_KEY)

UPLOAD_FOLDER = os.path.join(os.path.dirname(__file__), "..", "static", "uploads")
os.makedirs(UPLOAD_FOLDER, exist_ok=True)

@profile_bp.route('/')
def profile_page():   
    conn = psycopg2.connect(database=os.getenv("DB_NAME"),
                           user=os.getenv("DB_USER"),
                           password=os.getenv("DB_PASSWORD"),
                           host=os.getenv("DB_HOST"), 
                           port=os.getenv("DB_PORT"))
    cur = conn.cursor()
    ProfileID = request.args.get('ProfileID', session["user_id"], type=int)
    cur.execute('''select profile_pic from user_profile WHERE id = %s''', ([ProfileID]))
    prof_pic = cur.fetchone()[0]
    cur.execute('''select bio_description from user_profile WHERE id = %s''', ([ProfileID]))
    bio = cur.fetchone()[0]
    cur.execute('''select cover_photo from user_profile WHERE id = %s''', ([ProfileID]))
    cover_pic = cur.fetchone()[0]
    cur.execute('''select name from user_profile WHERE id = %s''', ([ProfileID]))
    name = cur.fetchone()[0]
    cur.execute('''select interests from user_profile WHERE id = %s''', ([ProfileID]))
    t = cur.fetchone()[0]
    interests = t.split(', ')
    query = '''select feed_block.*, categories.categories from feed_block left join categories ON feed_block.post_categ_id = categories.id  WHERE poster_id = %s ORDER BY feed_block.post_id DESC''' 
    cur.execute(query, ([ProfileID]))
    data = cur.fetchall()
    cur.execute('''select * from categories''', 
                   )
    categories= cur.fetchall()
    cur.execute('''select * from interests''', 
                   )
    #stage purposes
    ints= cur.fetchall()
    conn.commit()
    conn.close()
    mock_user_data = {
        'rating': '5',
      
    
    }

    mock_review_posts = [
        {
            'author': {'name': 'Allan Greg'},
            'date': 'Sept. 27, 2025',
            'status': 'Completed',
            'offer': 'I can teach you basic Programming',
            'swap_for': 'Math lessons',
            'feedback': [
                {'author': 'Kristelle', 'text': 'Very worth the time', 'rating': 5},
                {'author': 'Allan', 'text': 'I had fun', 'rating': 5}
            ] 
        }
    ]
    return render_template('profile.html', active_page='profile',ProfileID = ProfileID,ints=ints,bio=bio,name=name, user=mock_user_data, review_posts=mock_review_posts,categories=categories, prof_pic=prof_pic, cover_pic=cover_pic, data=data, interests=interests)
@profile_bp.route("/post_skill", methods=['POST'])
def create():
     conn = psycopg2.connect(database=os.getenv("DB_NAME"),
                           user=os.getenv("DB_USER"),
                           password=os.getenv("DB_PASSWORD"),
                           host=os.getenv("DB_HOST"), 
                           port=os.getenv("DB_PORT"))
  
     cur = conn.cursor()
     cur.execute('''select profile_pic from user_profile WHERE id = %s''', ([session["user_id"]]))
     prof_pic = cur.fetchone()
     cur.execute('''select name from user_profile WHERE id = %s''', ([session["user_id"]]))
     name = cur.fetchone()[0]
     msg2 = ''
     category = request.form['categories']
     offer = request.form['offer']
     swap = request.form['swap']
     if not offer or not swap or not category:
          msg2 = "Required fields missing"
     else:
            query = '''INSERT INTO feed_block (post_pic, poster_id, post_name, post_rating, post_categ_id, post_offer, post_swap) VALUES (%s, %s, %s,%s, %s,%s, %s)'''
            cur.execute(query
            ,
            (prof_pic,session["user_id"],name,3,category, offer, swap))
     conn.commit()
     conn.close()
     print("Insert successful!")
        
     return redirect(url_for('profile.profile_page')) 
     
@profile_bp.route("/update_cover", methods=['POST'])
def cover_update():
    conn = psycopg2.connect(database=os.getenv("DB_NAME"),
                           user=os.getenv("DB_USER"),
                           password=os.getenv("DB_PASSWORD"),
                           host=os.getenv("DB_HOST"), 
                           port=os.getenv("DB_PORT"))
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
    
    return redirect(url_for('profile.profile_page')) 
@profile_bp.route("/update_profile", methods=['POST'])
def profile_update():
    conn = psycopg2.connect(database=os.getenv("DB_NAME"),
                           user=os.getenv("DB_USER"),
                           password=os.getenv("DB_PASSWORD"),
                           host=os.getenv("DB_HOST"), 
                           port=os.getenv("DB_PORT"))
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
    
    return redirect(url_for('profile.profile_page')) 

@profile_bp.route("/update_bio", methods=['POST'])
def bioupdate():
    conn = psycopg2.connect(database=os.getenv("DB_NAME"),
                           user=os.getenv("DB_USER"),
                           password=os.getenv("DB_PASSWORD"),
                           host=os.getenv("DB_HOST"), 
                           port=os.getenv("DB_PORT"))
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
    return redirect(url_for('profile.profile_page', ProfileID=ProfileID)) 