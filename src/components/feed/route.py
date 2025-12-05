from flask import Blueprint, render_template, redirect, url_for, render_template, request,session
import psycopg2
from dotenv import load_dotenv
import os


feed_bp = Blueprint(
    'feed',  
    __name__,
    template_folder='../../../templates' 
)

@feed_bp.route('/', methods=['POST', 'GET'])
def feed_page():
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
    query = '''select feed_block.*, categories.categories from feed_block left join categories ON feed_block.post_categ_id = categories.id'''
    params = ()
    
    if request.method == 'POST':
       category = request.form.get('categories', '')
       sort = request.form.get('sort', '')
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
    
    return render_template('feed.html', active_page='feed',name=name, items=items_on_page, profpic=profile_pic_data, categories = categories, total_pages = total_pages, page=page)


@feed_bp.route("/post_skill", methods=['POST'])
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
        
     return redirect(url_for('feed.feed_page'))
@feed_bp.route("/postedit", methods=['POST'])
def postupdate():
    conn = psycopg2.connect(database=os.getenv("DB_NAME"),
                           user=os.getenv("DB_USER"),
                           password=os.getenv("DB_PASSWORD"),
                           host=os.getenv("DB_HOST"), 
                           port=os.getenv("DB_PORT"))
    
    cur = conn.cursor()
    postid = request.form['postid']
    Swapedit = request.form['Swapedit']
    Offeredit = request.form['Offeredit']
    Categedit = request.form['categoriesedit']
    cur.execute(
        '''UPDATE feed_block SET post_offer=%s, \
        post_swap=%s, post_categ_id=%s WHERE post_id=%s ''', (Offeredit, Swapedit, Categedit,postid))
    conn.commit()
    cur.close()
    conn.close()
    return redirect(url_for('feed.feed_page'))
@feed_bp.route("/postdelete", methods=['POST'])
def postdelete():
    
    conn = psycopg2.connect(database=os.getenv("DB_NAME"),
                           user=os.getenv("DB_USER"),
                           password=os.getenv("DB_PASSWORD"),
                           host=os.getenv("DB_HOST"), 
                           port=os.getenv("DB_PORT"))
    postid = request.form['postid']
    cur = conn.cursor()


    

    cur.execute('''DELETE FROM feed_block WHERE post_id=%s''', (postid,))

   
    conn.commit()

   
    cur.close()
    conn.close()
    return redirect(url_for('feed.feed_page'))
       
     