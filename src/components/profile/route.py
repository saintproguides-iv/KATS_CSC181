from flask import Blueprint, render_template,url_for, render_template, request,redirect,session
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
    conn = psycopg2.connect(database=os.getenv("DB_NAME"),
                           user=os.getenv("DB_USER"),
                           password=os.getenv("DB_PASSWORD"),
                           host=os.getenv("DB_HOST"), 
                           port=os.getenv("DB_PORT"))
    cur = conn.cursor()
    cur.execute('''select profile_pic from user_profile WHERE id = %s''', ([session["user_id"]]))
    prof_pic = cur.fetchone()[0]
    cur.execute('''select bio_description from user_profile WHERE id = %s''', ([session["user_id"]]))
    bio = cur.fetchone()[0]
    cur.execute('''select cover_photo from user_profile WHERE id = %s''', ([session["user_id"]]))
    cover_pic = cur.fetchone()[0]
    cur.execute('''select name from user_profile WHERE id = %s''', ([session["user_id"]]))
    name = cur.fetchone()[0]
    cur.execute('''select interests from user_profile WHERE id = %s''', ([session["user_id"]]))
    t = cur.fetchone()[0]
    interests = t.split(', ')
    query = '''select feed_block.*, categories.categories from feed_block left join categories ON feed_block.post_categ_id = categories.id  WHERE poster_id = %s''' 
    cur.execute(query, ([session["user_id"]]))
    data = cur.fetchall()
    cur.execute('''select * from categories''', 
                   )
    categories= cur.fetchall()
    conn.commit()
    conn.close()
    mock_user_data = {
        'name': 'Kristelle Ybanez',
        'rating': '5',
        'bio': "Hi everyone! I'm a Programmer and willing to work with you.",
        'skills': ['Programming', 'Design'],
        
        'profile_pic_filename': 'images/Profile_mock.jpg',
        'cover_photo_filename': 'images/CoverPhoto_mock.jpg'
    }

    mock_review_posts = [
        {
            'author': {'name': 'Allan Greg', 'profile_pic_filename': 'images/Profile_mock2.png'},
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
    return render_template('profile.html', active_page='profile',bio=bio,name=name, user=mock_user_data, review_posts=mock_review_posts,categories=categories, prof_pic=prof_pic, cover_pic=cover_pic, data=data, interests=interests)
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
            (prof_pic,session["user_id"], session["user_name"],3,category, offer, swap))
     conn.commit()
     conn.close()
     print("Insert successful!")
        
     return redirect(url_for('profile.profile_page')) 
     
     