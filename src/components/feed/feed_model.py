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
def createpost():
     conn = get_conn
  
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