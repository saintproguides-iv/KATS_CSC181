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
     cur.execute('''select profile_pic from user_profile WHERE id = %s''', ([session["user_id"]]))
     prof_pic = cur.fetchone()
     cur.execute('''select name from user_profile WHERE id = %s''', ([session["user_id"]]))
     name = cur.fetchone()[0]
     cur.execute('''select TRIM_SCALE(AVG(rate)) as full_rating1
                  FROM ratings
                  WHERE secondrater = %s ''', ([session["user_id"]]))
     rating1 = cur.fetchone()[0]
     cur.execute('''select TRIM_SCALE(AVG(rate2)) as full_rating2
                  FROM ratings
                  WHERE firstrater = %s ''', ([session["user_id"]]))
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
        rating =  round(ratingwhole / dividend, 2)
     
     if not offer or not swap or not category:
          msg2 = "Required fields missing"
     else:
            query = '''INSERT INTO feed_block (post_pic, poster_id, post_name, post_rating, post_categ_id, post_offer, post_swap) VALUES (%s, %s, %s,%s, %s,%s, %s)'''
            cur.execute(query
            ,
            (prof_pic,session["user_id"],name,rating,category, offer, swap))
     conn.commit()
     conn.close()
     msg2 = ("Insert successful!")
     return msg2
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