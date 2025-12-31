from flask import Blueprint, render_template,url_for, render_template, request,redirect,session,flash
import psycopg2
from dotenv import load_dotenv
from config import get_db_connection
from supabase import create_client
from werkzeug.utils import secure_filename
import os
SUPABASE_URL = os.getenv("SUPABASE_URL")
SUPABASE_KEY = os.getenv("SUPABASE_KEY")
SUPABASE_BUCKET = os.getenv("SUPABASE_BUCKET", "uploads")

supabase = create_client(SUPABASE_URL, SUPABASE_KEY)

UPLOAD_FOLDER = os.path.join(os.path.dirname(__file__), "..", "static", "uploads")
os.makedirs(UPLOAD_FOLDER, exist_ok=True)


def get_profile():
    conn = get_db_connection()
    cur = conn.cursor()
    ProfileID = request.args.get('ProfileID', session["user_id"], type=int)
    
    cur.execute('''SELECT profile_pic, bio_description, cover_photo, name, interests 
                   FROM user_profile WHERE id = %s''', (ProfileID,))
    profile_data = cur.fetchone()
    prof_pic, bio, cover_pic, name, t = profile_data
    interests = t.split(', ') if t else []

    cur.execute('SELECT AVG(rate) FROM ratings WHERE secondrater = %s', (ProfileID,))
    r1 = cur.fetchone()[0]
    cur.execute('SELECT AVG(rate2) FROM ratings WHERE firstrater = %s', (ProfileID,))
    r2 = cur.fetchone()[0]

    val1 = float(r1) if r1 is not None else 0.0
    val2 = float(r2) if r2 is not None else 0.0
    
    if r1 is not None and r2 is not None:
        rating_raw = (val1 + val2) / 2
    else:
        rating_raw = val1 if r1 is not None else val2

    rating = int(rating_raw) if rating_raw == int(rating_raw) else round(rating_raw, 2)

    cur.execute(''' SELECT categories.categories, AVG(c_rating_bucket.rating)::FLOAT
                    FROM c_rating_bucket
                    INNER JOIN categories ON categories.id = c_rating_bucket.c_id 
                    WHERE p_rated = %s
                    GROUP BY categories.categories''', ([ProfileID]))
    raw_cat_rates = cur.fetchall()

    cat_rates = []
    for row in raw_cat_rates:
        cat_name = row[0]
        cat_val = row[1]
        
        if cat_val is not None:
            formatted_val = int(cat_val) if cat_val == int(cat_val) else round(cat_val, 2)
        else:
            formatted_val = 0
            
        cat_rates.append((cat_name, formatted_val))

    cur.execute('''SELECT DISTINCT r.*, u.id, s.offer_text, s.swap_for_text, f.post_date, f.post_pic, f.post_name, s.status
                   FROM ratings r
                   INNER JOIN user_profile u ON r.firstrater = u.id OR r.secondrater = u.id
                   INNER JOIN swaps s ON r.rate_swap_id = s.id
                   INNER JOIN feed_block f ON r.firstrater = f.poster_id OR r.secondrater = f.poster_id
                   WHERE u.id = %s AND ((f.poster_id = s.offerer_id OR f.poster_id = s.requester_id) 
                   AND (f.post_offer = s.offer_text AND post_swap = s.swap_for_text))
                   ORDER BY r.rate_swap_id DESC''', (ProfileID,))
    reviewblock = cur.fetchall()

    cur.execute('''SELECT feed_block.*, categories.categories FROM feed_block 
                   LEFT JOIN categories ON feed_block.post_categ_id = categories.id  
                   WHERE poster_id = %s ORDER BY feed_block.post_id DESC''', (ProfileID,))
    data = cur.fetchall()

    cur.execute('SELECT * FROM categories')
    categories = cur.fetchall()
    cur.execute('SELECT * FROM interests')
    ints = cur.fetchall()

    conn.close()
    return ProfileID, prof_pic, bio, cover_pic, name, interests, data, categories, ints, reviewblock, rating, cat_rates
def update_cover(covpic_file):
    conn = get_db_connection()
    cur = conn.cursor()
    print("here")
    
    print("here4")
    if covpic_file and covpic_file.filename:
        filename = secure_filename(covpic_file.filename)
        file_ext = os.path.splitext(filename)[1].lower() or '.png'
        ext_without_dot = file_ext[1:] if file_ext.startswith('.') else file_ext
        if ext_without_dot == 'jpeg':
            ext_without_dot = 'jpg'
        allowed_extensions = ['jpg', 'jpeg', 'png']
        if ext_without_dot not in allowed_extensions:
            msg = ("Invalid file type. Only image files (JPG, JPEG, PNG) are allowed.")
            cur.close()
            conn.close()
            return msg
        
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
            msg = ("Image updated!")
            
            conn.commit()
            conn.close()
            return msg
        except Exception as e:
             msg = (f"Error uploading cover photo: {e}")
             return msg
            
def update_profile(profpic_file):
    conn = get_db_connection()
    cur = conn.cursor()
    
    
   
    if profpic_file and profpic_file.filename:
        filename = secure_filename(profpic_file.filename)
        file_ext = os.path.splitext(filename)[1].lower() or '.png'
        ext_without_dot = file_ext[1:] if file_ext.startswith('.') else file_ext
        if ext_without_dot == 'jpeg':
            ext_without_dot = 'jpg'
        allowed_extensions = ['jpg', 'jpeg', 'png']
        if ext_without_dot not in allowed_extensions:
            msg = ("Invalid file type. Only image files (JPG, JPEG, PNG) are allowed.")
            cur.close()
            conn.close()
            return msg
        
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
            
            
            twoquery = '''UPDATE feed_block SET post_pic = %s WHERE poster_id = %s '''
            cur.execute(twoquery
            ,
            (prof_photo_url, session["user_id"] ))
            
            msg =("Image updated!")
            conn.commit()
            conn.close()
            return msg
        except Exception as e:
            msg =(f"Error uploading cover photo: {e}")
        
            return msg

def update_bio(bio, interests):
    conn = get_db_connection()
    cur = conn.cursor()
    
    cur.execute("""
            UPDATE user_profile
            SET bio_description = %s, interests = %s
            WHERE id = %s;
        """, (bio, ", ".join(interests) if interests else None, session["user_id"]))
    msg = ("Bio updated!")
    print("queues")
    conn.commit()
    conn.close()
    return msg
    
def get_profile_header(user_id):
    conn = get_db_connection()
    cur = conn.cursor()
    cur.execute("""
        SELECT profile_pic, name
        FROM user_profile
        WHERE id = %s;
    """, (user_id,))
    row = cur.fetchone()
    cur.close()

    if not row:
        return None, "Guest"

    prof_pic, name = row[0], row[1]
    return prof_pic, name