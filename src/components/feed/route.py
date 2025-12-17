from flask import Blueprint, flash, render_template, redirect, url_for, render_template, request,session
import psycopg2
from dotenv import load_dotenv
from . import feed_model
import os


feed_bp = Blueprint(
    'feed',  
    __name__,
    template_folder='../../../templates' 
)

@feed_bp.route('/', methods=['POST', 'GET'])
def feed_page():
    name,items_on_page,profile_pic_data,categories,total_pages,page=feed_model.get_feed()
    conn = psycopg2.connect(database=os.getenv("DB_NAME"),
                           user=os.getenv("DB_USER"),
                           password=os.getenv("DB_PASSWORD"),
                           host=os.getenv("DB_HOST"), 
                           port=os.getenv("DB_PORT"))
    cur = conn.cursor()
    user_id = session["user_id"]
    
    cur.execute('''select profile_pic from user_profile WHERE id = %s''', ([session["user_id"]]))
    prof_pic = cur.fetchone()
    cur.execute('''select name from user_profile WHERE id = %s''', ([user_id]))
    name = cur.fetchone()[0]
    first_visit = not session.get("seen_own_posts_in_feed")
    session["seen_own_posts_in_feed"] = True
    query = '''
        SELECT feed_block.*, categories.categories 
        FROM feed_block 
        LEFT JOIN categories ON feed_block.post_categ_id = categories.id
        WHERE NOT EXISTS (
            SELECT 1 FROM swaps s
            WHERE s.post_id = feed_block.post_id
                AND s.requester_id = %s
                AND s.status IN ('incoming_request', 'active', 'completed')
        )
        AND NOT EXISTS (
        SELECT 1 FROM swaps s2
        WHERE s2.post_id = feed_block.post_id
          AND s2.status IN ('active', 'completed')
    )
        '''
    params = [user_id]
    if first_visit:
        query += '''
            ORDER BY (feed_block.poster_id = %s) DESC,
                    feed_block.post_id DESC
    '''
    else:
        query += '''
            ORDER BY (feed_block.poster_id = %s) ASC,
                    feed_block.post_id DESC
        '''

    params.append(user_id)
    
#     if request.method == 'POST':
#        category = request.form.get('categories', '')
#        sort = request.form.get('sort', '')
       
#        if category and category != 'All Categories':
#         category_id = int(category)
#         query += ''' WHERE post_categ_id = %s'''
#         params += (category_id,)
#        if sort and sort in ['ASC', 'DESC']:
#         query += ''' ORDER BY post_id ''' + sort
    
# # Execute query regardless of request method
#     if params:
#      cur.execute(query, params)
#     else:
#      cur.execute(query)

    # if request.method == 'POST':
    #     category = request.form.get('categories', '')
    #     sort = request.form.get('sort', '')

    #     if category and category != 'All Categories':
    #         category_id = int(category)
    #         query += ' AND feed_block.post_categ_id = %s'
    #         params.append(category_id)

    #     if sort and sort in ['ASC', 'DESC']:
    #         query += f' ORDER BY feed_block.post_id {sort}'
    #     else:
    #         query += ' ORDER BY feed_block.post_id DESC'
    # else:
    #     query += ' ORDER BY feed_block.post_id DESC'

    cur.execute(query, params)
  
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
    
    return render_template('feed.html', active_page='feed',name=name, items=items_on_page, profpic=profile_pic_data, categories = categories, total_pages = total_pages, page=page , current_user={'id': user_id}) 
@feed_bp.route("/post_skill", methods=['POST'])
def create():
    category = request.form['categories']
    offer = request.form['offer']
    swap = request.form['swap']
    msg2 = feed_model.createpost(category, offer, swap)
    flash("Post created successfully!") 
    return redirect(url_for('feed.feed_page'))
@feed_bp.route("/postedit", methods=['POST'])
def postupdate():
    Swapedit = request.form['Swapedit']
    Offeredit = request.form['Offeredit']
    Categedit = request.form['categoriesedit']
    postid = request.form['postid']
    msg2 = feed_model.updatepost(Offeredit, Swapedit, Categedit,postid)
    flash("Post updated successfully!") 
    return redirect(url_for('feed.feed_page'))
@feed_bp.route("/postdelete", methods=['POST'])
def postdelete():
    postid = request.form['postid']
    print(postid)
    msg2 =feed_model.deletepost(postid)
    flash("Post deleted successfully!") 
    return redirect(url_for('feed.feed_page'))
       
     