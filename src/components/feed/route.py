from flask import Blueprint, render_template, redirect, url_for, render_template, request,session
import psycopg2, psycopg2.extras
from dotenv import load_dotenv
import os

os.getenv("SUPABASE_URL")
feed_bp = Blueprint(
    'feed',  
    __name__,
    template_folder='../../../templates' 
)

@feed_bp.route('/', methods=['POST', 'GET'])
def feed_page():
    conn = psycopg2.connect(database=os.getenv("DATABASE_NAME"),
                           user=os.getenv("DATABASE_USER"),
                           password=os.getenv("DATABASE_PASS"),
                           host=os.getenv("DATABASE_HOST"), 
                           port=os.getenv("DATABASE_PORT"))
    cur = conn.cursor()
    cur.execute('''select profile_pic from user_profiles WHERE id = %s''', ([session["user_id"]]))
    prof_pic = cur.fetchone()
    query = '''select feed_block.*, categories.categories from feed_block left join categories ON feed_block.post_categ_id = categories.id'''
    params = ()
    
    if request.method == 'POST':
       Category = request.form.get('Categories', '')
       Sort = request.form.get('Sort', '')
       if Category and Category != 'All Categories':
        category_id = int(Category)
        query += ''' WHERE post_categ_id = %s'''
        params += (category_id,)
       if Sort and Sort in ['ASC', 'DESC']:
        query += ''' ORDER BY post_id ''' + Sort
    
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
    
    return render_template('feed.html', active_page='feed', items=items_on_page, profpic=profile_pic_data, categories = categories, total_pages = total_pages, page=page)
@feed_bp.route("/post_skill", methods=['POST'])
def create():
     conn = psycopg2.connect(database=os.getenv("DATABASE_NAME"),
                           user=os.getenv("DATABASE_USER"),
                           password=os.getenv("DATABASE_PASS"),
                           host=os.getenv("DATABASE_HOST"), 
                           port=os.getenv("DATABASE_PORT"))
  
     cur = conn.cursor()
     cur.execute('''select profile_pic from user_profiles WHERE id = %s''', ([session["user_id"]]))
     prof_pic = cur.fetchone()
     msg2 = ''
     Category = request.form['Categories']
     Offer = request.form['Offer']
     Swap = request.form['Swap']
     if not Offer or not Swap or not Category:
          msg2 = "Required fields missing"
     else:
            query = '''INSERT INTO feed_block (post_pic, poster_id, post_name, post_rating, post_categ_id, post_offer, post_swap) VALUES (%s, %s, %s,%s, %s,%s, %s)'''
            cur.execute(query
            ,
            (prof_pic,session["user_id"], session["user_name"],3,Category, Offer, Swap))
     conn.commit()
     conn.close()
     print("Insert successful!")
        
     return redirect(url_for('feed.feed_page')) 
     