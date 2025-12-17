from flask import Blueprint, render_template, redirect, url_for, request, session, flash
import psycopg2
import config
from . import my_swap_models
from ..notifications.route import create_swap_notification
from ..notifications.route import create_swap_response_notification
from ..notifications.route import create_swap_completion_notification
from ..notifications.route import create_pending_completion_notification

myswap_bp = Blueprint(
    'myswap',
    __name__,
    template_folder='../../../templates'
)

@myswap_bp.route('/', defaults={'status': 'all-swaps'}, methods=['GET'])
@myswap_bp.route('/<status>', methods=['GET', 'POST'])
def myswap_page(status):
    """Renders the My Swap page, filtered by status."""
    
    user_id = session.get("user_id")
    if not user_id:
        return redirect(url_for('auth.login')) 

    normalized_status = status.replace('-', ' ')
    db_status_filter = normalized_status.lower() 

    swaps_list = []
    
    try:
        if db_status_filter == 'all swaps':
            swaps_list = my_swap_models.fetch_swaps_data(user_id)
            column_headers = ['User', 'Transaction', 'Status', 'Actions']
            current_status = 'All Swaps'
            
        elif db_status_filter == 'active':
            swaps_list = my_swap_models.fetch_swaps_data(user_id, status_filter='active')
            column_headers = ['User', 'Transaction', 'Status', 'Actions']
            current_status = 'Active'
            
        elif db_status_filter == 'completed':
            swaps_list = my_swap_models.fetch_swaps_data(user_id, status_filter='completed')
            column_headers = ['User', 'Transaction', 'Status', "Feedback"]
            current_status = 'Completed'

        elif db_status_filter == 'incoming request':
            # Incoming requests (User is the offerer/recipient)
            swaps_list =my_swap_models.fetch_swaps_data(user_id, status_filter='incoming_request', is_outgoing=False)
            column_headers = ['User', 'Transaction', 'Actions']
            current_status = 'Incoming Request'

        elif db_status_filter == 'sent request':
            # Outgoing requests (User is the requester/initiator)
            swaps_list =my_swap_models.fetch_swaps_data(user_id, status_filter='incoming_request', is_outgoing=True)
            column_headers = ['User', 'Transaction', 'Actions']
            current_status = 'Sent Request'

        elif db_status_filter == 'cancelled':
            swaps_list =my_swap_models.fetch_swaps_data(user_id, status_filter='cancelled')
            column_headers = ['User', 'Transaction', 'Status', 'Feedback']
            current_status = 'Cancelled'
            
        else:
            return redirect(url_for('myswap.myswap_page', status='all-swaps'))

    except psycopg2.Error as e:
        print(f"Database Error: {e}")
        return render_template('error.html', message="Could not load swap data."), 500
    
    return render_template('myswap.html', 
                           active_page='myswap',
                           current_status=current_status,
                           swaps=swaps_list,
                           column_headers=column_headers)

@myswap_bp.route('/send_request', methods=['POST'])
def send_swap_request():
    user_id = session.get("user_id")
    if not user_id:
        return redirect(url_for('auth.login')) 
    
    post_id = request.form.get("post_id", type=int)
    offerer_id = request.form.get("offerer_id", type=int)

    if not post_id or not offerer_id or user_id == offerer_id:
        flash("Invalid request. You cannot swap with yourself or the post is missing data.")
        return redirect(url_for('feed.feed_page'))
    
    if user_id == offerer_id:
        flash("You cannot swap with your own post.", "warning")
        return redirect(url_for('feed.feed_page'))

    conn = config.get_db_connection()
    cur = conn.cursor()
    try:
        # Block duplicate request *for this user + post* if not cancelled
        cur.execute("""
            SELECT 1 FROM swaps
            WHERE post_id = %s
              AND requester_id = %s
              AND status IN ('incoming_request', 'active', 'completed')
            LIMIT 1
        """, (post_id, user_id))
        if cur.fetchone():
            flash("You have already requested this post.", "warning")
            return redirect(url_for('feed.feed_page'))

    finally:
        cur.close()
        conn.close()
    try:
        # Fetch the offer/swap text using the Model
        post_details = my_swap_models.fetch_post_details (post_id)

        if not post_details:
            flash("Error: The requested post no longer exists.")
            return redirect(url_for('feed.feed_page'))
            
        offer_text, swap_for_text,category_post = post_details

        # Insert the new record into the swaps table using the Model
        my_swap_models.create_pending_swap(offerer_id, user_id, offer_text, swap_for_text,post_id,category_post)
        #notification request for swap request
        success, notification_message =  create_swap_notification(user_id, post_id, offerer_id)

        flash("Swap request sent successfully! Awaiting approval.")
        
    except psycopg2.Error as e:
        print(f"Database Error sending request: {e}")
        flash("An error occurred while sending your swap request.")
        
    return redirect(url_for('myswap.myswap_page', status='sent-request'))

@myswap_bp.route('/action/<int:swap_id>/<action>', methods=['POST'])
def swap_action(swap_id, action):
    user_id = session.get("user_id")
    if not user_id:
        return redirect(url_for('auth.login'))

    try:
        new_status, error_message = my_swap_models.perform_swap_action(swap_id, action, user_id)

        if error_message:
            flash(error_message, "warning")
            return redirect(url_for('myswap.myswap_page', status='active'))
        #accept or decline or cancel
        notification_action = 'accepted' if action == 'accept' else 'declined' if action == 'decline' else 'cancelled'
        
        # Create notification for the other party
        success, notification_msg = create_swap_response_notification(swap_id, user_id, notification_action)

        if new_status == 'active' or new_status == 'completed':
            return redirect(url_for('myswap.myswap_page', status='active'))
        else:
            return redirect(url_for('myswap.myswap_page', status='cancelled'))
            
    except psycopg2.Error as e:
        print(f"Database Error during action: {e}")
        return "An error occurred during the transaction.", 500
    

# def allowed_file(filename):
#     # Allow JPG, JPEG, PNG
#     return '.' in filename and filename.rsplit('.', 1)[1].lower() in {'png', 'jpg', 'jpeg'}

@myswap_bp.route('/complete/<int:swap_id>', methods=['POST'])
def complete_swap(swap_id):
    user_id = session.get("user_id")

    if not user_id:
        return redirect(url_for('auth.login'))

    rating = request.form.get('rating')
    comments = request.form.get('additional_comments')
    rater_id = request.form.get('rater_id')
    other_id = request.form.get('other_id')
    cat = request.form.get('cat')
    offerer = request.form.get('offerer')

    if not rating or not comments:
        flash("Please provide rating and feedback.")
        return redirect(url_for('myswap.myswap_page', status='active'))

    try:

        my_swap_models.give_feedback(
            rater_id=rater_id,
            rate_swap_id=swap_id,
            rating=rating,
            cat=cat,
            add_comm=comments,
            other_id=other_id,
            offerer=offerer
        )

        new_status = my_swap_models.mark_user_verified(
            swap_id=swap_id,
            user_id=user_id
        )

        if new_status == 'completed':
            create_swap_completion_notification(swap_id, user_id)
            flash("Swap fully completed!")
            return redirect(url_for('myswap.myswap_page', status='completed'))
        else:
            create_pending_completion_notification(swap_id, user_id)
            flash("Verification submitted. Waiting for partner.")
            return redirect(url_for('myswap.myswap_page', status='active'))

    except Exception as e:
        print(f"Error during completion: {e}")
        flash("An error occurred during the completion process.")
        return redirect(url_for('myswap.myswap_page', status='active'))