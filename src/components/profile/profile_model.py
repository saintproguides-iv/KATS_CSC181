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
    cur.execute('''select profile_pic from user_profile WHERE id = %s''', ([ProfileID]))
    prof_pic = cur.fetchone()[0]
    cur.execute('''select bio_description from user_profile WHERE id = %s''', ([ProfileID]))
    bio = cur.fetchone()[0]
    cur.execute('''select cover_photo from user_profile WHERE id = %s''', ([ProfileID]))
    cover_pic = cur.fetchone()[0]
    cur.execute('''select name from user_profile WHERE id = %s''', ([ProfileID]))
    name = cur.fetchone()[0]
    cur.execute('''select TRIM_SCALE(AVG(rate)) as full_rating1
                  FROM ratings
                  WHERE secondrater = %s ''', ([ProfileID]))
    rating1 = cur.fetchone()[0]
    cur.execute('''select TRIM_SCALE(AVG(rate2)) as full_rating2
                  FROM ratings
                  WHERE firstrater = %s ''', ([ProfileID]))
    rating2 = cur.fetchone()[0]
    if rating1 is None:
        rating1 = 0 
        dividend = 1
        rating = rating2
    elif rating2 is None: 
        rating2 = 0 
        dividend = 1
        rating = rating1
    else: 
        dividend = 2
        ratingwhole = (rating1 + rating2)
        rating = round(ratingwhole / dividend, 2)
    cur.execute(''' SELECT categories,ROUND(AVG(rating), 2) AS avg_rating
                 FROM c_rating_bucket
                 INNER JOIN categories ON categories.id =  c_rating_bucket.c_id 
                 INNER JOIN user_profile ON user_profile.id =  c_rating_bucket.p_rated
                 WHERE p_rated = %s
                 GROUP BY categories''', ([ProfileID]))
    cat_rates=cur.fetchall()

    
    cur.execute('''select interests from user_profile WHERE id = %s''', ([ProfileID]))
    row = cur.fetchone()
    t = row[0] if row else None
    interests = t.split(', ') if t else []
    cur.execute(''' select DISTINCT r.*, u.id,s.offer_text, s.swap_for_text,f.post_date,f.post_pic,f.post_name,s.status
      FROM ratings r
      INNER JOIN user_profile u on r.firstrater = u.id or r.secondrater = u.id
      INNER JOIN swaps s on r.rate_swap_id = s.id
       INNER JOIN feed_block f on r.firstrater = f.poster_id or r.secondrater = f.poster_id
      WHERE u.id = %s and ((f.poster_id = s.offerer_id or f.poster_id = s.requester_id) and (f.post_offer = s.offer_text AND post_swap = s.swap_for_text))
      ORDER BY r.rate_swap_id DESC
      ''', ([ProfileID]))
    reviewblock = cur.fetchall()
    query = '''select feed_block.*, categories.categories from feed_block left join categories ON feed_block.post_categ_id = categories.id  WHERE poster_id = %s ORDER BY feed_block.post_id DESC''' 
    cur.execute(query, ([ProfileID]))
    data = cur.fetchall()
    cur.execute('''select * from categories''', 
                   )
    categories= cur.fetchall()
    cur.execute('''select * from interests''', 
                   )
    ints= cur.fetchall()
    conn.commit()
    conn.close()
    return ProfileID,prof_pic,bio,cover_pic,name,interests,data,categories,ints,reviewblock,rating,cat_rates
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