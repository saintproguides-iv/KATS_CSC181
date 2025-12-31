from flask import Blueprint, render_template, redirect, url_for, render_template, request,session
import psycopg2
from dotenv import load_dotenv
import os
def get_conn():
    conn = psycopg2.connect(database=os.getenv("DB_NAME"),
                           user=os.getenv("DB_USER"),
                           password=os.getenv("DB_PASSWORD"),
                           host=os.getenv("DB_HOST"), 
                           port=os.getenv("DB_PORT"))
    return conn
def get_feed():
    conn = get_conn()
    cur = conn.cursor()
    cur.execute('''select profile_pic from user_profile WHERE id = %s''', ([session["user_id"]]))
    prof_pic = cur.fetchone()
    cur.execute('''select name from user_profile WHERE id = %s''', ([session["user_id"]]))
    name = cur.fetchone()[0]
    query = '''select feed_block.*, categories.categories from feed_block left join categories ON feed_block.post_categ_id = categories.id'''
    params = ()
    sort = request.form.get('sort', 'ASC')
    
    if request.method == 'POST':
       category = request.form.get('categories', '')
       
       if category and category != 'All Categories':
        category_id = int(category)
        query += ''' WHERE post_categ_id = %s'''
        params += (category_id,)
       if sort and sort in ['ASC', 'DESC']:
        query += ''' ORDER BY post_id ''' + sort
    
# Execute query regardless of request method
    if params:
     cur.execute(query, params)
    else:
     cur.execute(query)

    
  
    items= cur.fetchall()
    page = request.args.get('page', 1, type=int)
    per_page = 10
    start = (page - 1) * per_page
    end = start + per_page
    total_pages = (len(items) + per_page - 1) // per_page
    items_on_page = items[start:end]
    cur.execute('''select * from categories''', 
                   )
    categories= cur.fetchall()
    conn.commit()
    conn.close()
    profile_pic_data = prof_pic[0] if prof_pic else None
    return name,items_on_page,profile_pic_data,categories,total_pages,page
def createpost(category, offer, swap):
    conn = get_conn()
    cur = conn.cursor()
    
    cur.execute('''SELECT profile_pic, name FROM user_profile WHERE id = %s''', ([session["user_id"]]))
    user_data = cur.fetchone()
    prof_pic = user_data[0] if user_data else None
    name = user_data[1] if user_data else "Unknown"

    cur.execute('''SELECT AVG(rate) FROM ratings WHERE secondrater = %s''', ([session["user_id"]]))
    rating1 = cur.fetchone()[0]
    cur.execute('''SELECT AVG(rate2) FROM ratings WHERE firstrater = %s''', ([session["user_id"]]))
    rating2 = cur.fetchone()[0]

    r1 = float(rating1) if rating1 is not None else 0.0
    r2 = float(rating2) if rating2 is not None else 0.0
    
    if rating1 is not None and rating2 is not None:
        rating_raw = (r1 + r2) / 2
    else:
        rating_raw = r1 if rating1 is not None else r2

    rating = int(rating_raw) if rating_raw == int(rating_raw) else round(rating_raw, 2)
     
    if not offer or not swap or not category:
        msg2 = "Required fields missing"
    else:
        query = '''INSERT INTO feed_block (post_pic, poster_id, post_name, post_rating, post_categ_id, post_offer, post_swap) 
                   VALUES (%s, %s, %s, %s, %s, %s, %s)'''
        cur.execute(query, (prof_pic, session["user_id"], name, rating, category, offer, swap))
        
    conn.commit()
    conn.close()
    return "Insert successful!"
def updatepost(Offeredit, Swapedit, Categedit,postid):
    conn = get_conn()
  
    cur = conn.cursor()
    cur.execute(
        '''UPDATE feed_block SET post_offer=%s, \
        post_swap=%s, post_categ_id=%s WHERE post_id=%s ''', (Offeredit, Swapedit, Categedit,postid))
    conn.commit()
    cur.close()
    conn.close()
    msg2 = ("Update successful!")
    return msg2
    
def deletepost(postid):
    conn = get_conn()
    cur = conn.cursor()
    cur.execute('''DELETE FROM feed_block WHERE post_id=%s''', (postid,))
    conn.commit()
    cur.close()
    conn.close()
    msg2 = ("Delete successful!")
    return msg2