from flask import Blueprint, jsonify, request, session, redirect, url_for, flash
import os
import psycopg2
from dotenv import load_dotenv

# Loading env variables
load_dotenv()

# Blueprint for notifications
notifications_bp = Blueprint(
    'notifications',
    __name__,
    template_folder='../../../templates',
    url_prefix='/notifications',
)

# POSTGRESQL CONNECTION
def get_db_connection():
    """Get PostgreSQL connection"""
    try:
        conn = psycopg2.connect(
            dbname=os.getenv("DB_NAME"),
            user=os.getenv("DB_USER"),
            password=os.getenv("DB_PASSWORD"),
            host=os.getenv("DB_HOST"),
            port=os.getenv("DB_PORT")
        )
        return conn
    except psycopg2.Error as e:
        print(f"Database connection error: {e}")
        return None

def get_current_user_id():
    """Get user ID from session"""
    return session.get('user_id')

# GET BUTTON HANDLER 

def create_swap_notification(requester_id, post_id, offerer_id):  # FIXED: Removed 'a'
    """
    Create notification when someone request a SWAP from GET Button
    """
    try:
        conn = get_db_connection()
        if not conn:
            return False, "Database connection failed"
            
        cursor = conn.cursor()
        
        # Get requester's name and profile pic
        cursor.execute("""
            SELECT name, profile_pic FROM user_profile WHERE id = %s
        """, (requester_id,))
        requester_result = cursor.fetchone()
        
        if not requester_result:
            cursor.close()
            conn.close()
            return False, "Requester not found"
        
        requester_name, requester_profile_pic = requester_result
        
        # Get post details
        cursor.execute("""
            SELECT post_name, post_offer, post_swap 
            FROM feed_block 
            WHERE post_id = %s
        """, (post_id,))
        post_result = cursor.fetchone()
        
        if not post_result:
            cursor.close()
            conn.close()
            return False, "Post not found"
        
        post_name, post_offer, post_swap = post_result
        
        # Get offerer's name
        cursor.execute("""
            SELECT name FROM user_profile WHERE id = %s
        """, (offerer_id,))
        offerer_result = cursor.fetchone()
        offerer_name = offerer_result[0] if offerer_result else "User"
        
        # Create notification message
        message = f"{requester_name} wants to swap for your post: '{post_name}'"
        
        # Insert notification WITH profile picture - FIXED: Added requester_profile_pic parameter
        cursor.execute("""
            INSERT INTO notifications 
            (user_id, sender_id, post_id, message, notification_type, is_read, sender_profile_pic)
            VALUES (%s, %s, %s, %s, 'swap_request', FALSE, %s)
            RETURNING id
        """, (offerer_id, requester_id, post_id, message, requester_profile_pic))  # FIXED: Added 5th parameter
        
        notification_id = cursor.fetchone()[0]
        
        # Create confirmation for requester 
        confirmation_message = f"You requested to swap with {offerer_name} for: '{post_name}'"
        cursor.execute("""
            INSERT INTO notifications 
            (user_id, sender_id, post_id, message, notification_type, is_read, sender_profile_pic)
            VALUES (%s, %s, %s, %s, 'swap_request_sent', FALSE, %s)
        """, (requester_id, requester_id, post_id, confirmation_message, requester_profile_pic))  
        
        conn.commit()
        cursor.close()
        conn.close()
        
        return True, f"Notification created: {notification_id}"
        
    except psycopg2.Error as e:
        print(f"Database error creating notification: {e}")
        if conn:
            conn.rollback()
            cursor.close()
            conn.close()
        return False, f"Database error: {e}"
    except Exception as e:
        print(f"Error creating swap notification: {str(e)}")
        return False, f"Error: {str(e)}"
    
# swap response notification for when accept decline or cancel

def create_swap_response_notification(swap_id, responder_id, action):
    """
    Create notification when someone accepts/declines a swap request
    action: 'accepted' or 'declined'
    """
    try:
        conn = get_db_connection()
        if not conn:
            return False, "Database connection failed"
            
        cursor = conn.cursor()
        
        # Get swap details
        cursor.execute("""
            SELECT s.requester_id, s.offerer_id, s.post_id, 
                   fb.post_name, up_offerer.name as offerer_name,
                   up_requester.name as requester_name
            FROM swaps s
            JOIN feed_block fb ON s.post_id = fb.post_id
            JOIN user_profile up_offerer ON s.offerer_id = up_offerer.id
            JOIN user_profile up_requester ON s.requester_id = up_requester.id
            WHERE s.id = %s
        """, (swap_id,))
        
        swap_info = cursor.fetchone()
        if not swap_info:
            cursor.close()
            conn.close()
            return False, "Swap not found"
        
        requester_id, offerer_id, post_id, post_name, offerer_name, requester_name = swap_info
        
        # Determine who gets the notification
        # If responder is offerer, notify requester (and vice versa)
        if responder_id == offerer_id:
            # Offerer responded, notify requester
            notification_user_id = requester_id
            sender_id = offerer_id
            sender_name = offerer_name
            
        else:
            # Requester responded, notify offerer
            notification_user_id = offerer_id
            sender_id = requester_id
            sender_name = requester_name
            
        
        # Get responder's profile pic
        cursor.execute("""
            SELECT profile_pic FROM user_profile WHERE id = %s
        """, (sender_id,))
        result = cursor.fetchone()
        sender_profile_pic = result[0] if result else None
        
        # Create notification message
        if action == 'accepted':
            message = f"{sender_name} accepted your swap request for: '{post_name}'"
            notification_type = 'swap_accepted'
        elif action == 'declined':
            message = f"{sender_name} declined your swap request for: '{post_name}'"
            notification_type = 'swap_declined'
        elif action == 'cancelled':
            message = f"{sender_name} cancelled the swap for: '{post_name}'"
            notification_type = 'swap_cancelled'
        else:
            cursor.close()
            conn.close()
            return False, "Invalid action"
        
        # Insert notification
        cursor.execute("""
            INSERT INTO notifications 
            (user_id, sender_id, post_id, message, notification_type, is_read, sender_profile_pic)
            VALUES (%s, %s, %s, %s, %s, FALSE, %s)
            RETURNING id
        """, (notification_user_id, sender_id, post_id, message, notification_type, sender_profile_pic))
        
        notification_id = cursor.fetchone()[0]
        conn.commit()
        
        cursor.close()
        conn.close()
        
        return True, f"Response notification created: {notification_id}"
        
    except Exception as e:
        print(f"Error creating swap response notification: {str(e)}")
        return False, f"Error: {str(e)}"

#Pending Completion Notification
def create_pending_completion_notification(swap_id, initiator_id):
    """
    Create notification when one user marks swap as completed,
    notifying the other user that their completion is pending
    """
    try:
        conn = get_db_connection()
        if not conn:
            return False, "Database connection failed"
            
        cursor = conn.cursor()
        
        # Get swap details
        cursor.execute("""
            SELECT s.requester_id, s.offerer_id, s.post_id, 
                   fb.post_name, up_offerer.name as offerer_name,
                   up_requester.name as requester_name
            FROM swaps s
            JOIN feed_block fb ON s.post_id = fb.post_id
            JOIN user_profile up_offerer ON s.offerer_id = up_offerer.id
            JOIN user_profile up_requester ON s.requester_id = up_requester.id
            WHERE s.id = %s
        """, (swap_id,))
        
        swap_info = cursor.fetchone()
        if not swap_info:
            cursor.close()
            conn.close()
            return False, "Swap not found"
        
        requester_id, offerer_id, post_id, post_name, offerer_name, requester_name = swap_info
        
        # Determine who needs to complete (the other user)
        if initiator_id == offerer_id:
            pending_user_id = requester_id
            initiator_name = offerer_name
        else:
            pending_user_id = offerer_id
            initiator_name = requester_name
        
        # Get initiator's profile pic
        cursor.execute("""
            SELECT profile_pic FROM user_profile WHERE id = %s
        """, (initiator_id,))
        result = cursor.fetchone()
        sender_profile_pic = result[0] if result else None
        
        # Create notification message
        message = f"{initiator_name} marked swap for '{post_name}' as completed. Please confirm completion."
        notification_type = 'swap_pending_completion'
        
        # Insert notification
        cursor.execute("""
            INSERT INTO notifications 
            (user_id, sender_id, post_id, message, notification_type, is_read, sender_profile_pic)
            VALUES (%s, %s, %s, %s, %s, FALSE, %s)
            RETURNING id
        """, (pending_user_id, initiator_id, post_id, message, notification_type, sender_profile_pic))
        
        notification_id = cursor.fetchone()[0]
        conn.commit()
        
        cursor.close()
        conn.close()
        
        return True, f"Pending completion notification created: {notification_id}"
        
    except Exception as e:
        print(f"Error creating pending completion notification: {str(e)}")
        return False, f"Error: {str(e)}"
    
#completion notification

def create_swap_completion_notification(swap_id, completer_id):
    """
    Create notification when a swap is completed
    """
    try:
        conn = get_db_connection()
        if not conn:
            return False, "Database connection failed"
            
        cursor = conn.cursor()
        
        # Get swap details
        cursor.execute("""
            SELECT s.requester_id, s.offerer_id, s.post_id, 
                   fb.post_name, up_offerer.name as offerer_name,
                   up_requester.name as requester_name
            FROM swaps s
            JOIN feed_block fb ON s.post_id = fb.post_id
            JOIN user_profile up_offerer ON s.offerer_id = up_offerer.id
            JOIN user_profile up_requester ON s.requester_id = up_requester.id
            WHERE s.id = %s
        """, (swap_id,))
        
        swap_info = cursor.fetchone()
        if not swap_info:
            cursor.close()
            conn.close()
            return False, "Swap not found"
        
        requester_id, offerer_id, post_id, post_name, offerer_name, requester_name = swap_info
        
        # Determine who gets notified (the other person)
        if completer_id == offerer_id:
            notification_user_id = requester_id
            sender_id = offerer_id
            sender_name = offerer_name
        else:
            notification_user_id = offerer_id
            sender_id = requester_id
            sender_name = requester_name
        
        # Get completer's profile pic
        cursor.execute("""
            SELECT profile_pic FROM user_profile WHERE id = %s
        """, (sender_id,))
        result = cursor.fetchone()
        sender_profile_pic = result[0] if result else None
        
        # Create notification message
        message = f"{sender_name} marked the swap for '{post_name}' as completed"
        notification_type = 'swap_completed'
        
        # Insert notification
        cursor.execute("""
            INSERT INTO notifications 
            (user_id, sender_id, post_id, message, notification_type, is_read, sender_profile_pic)
            VALUES (%s, %s, %s, %s, %s, FALSE, %s)
            RETURNING id
        """, (notification_user_id, sender_id, post_id, message, notification_type, sender_profile_pic))
        
        notification_id = cursor.fetchone()[0]
        conn.commit()
        
        cursor.close()
        conn.close()
        
        return True, f"Completion notification created: {notification_id}"
        
    except Exception as e:
        print(f"Error creating swap completion notification: {str(e)}")
        return False, f"Error: {str(e)}"


# NOTIFICATION API ENDPOINTS 

@notifications_bp.route('/get-notifications', methods=['GET'])
def get_notifications():
    """Get notifications for the current user WITH profile pictures"""
    try:
        user_id = get_current_user_id()
        filter_type = request.args.get('filter', 'all')
        
        if not user_id:
            return jsonify({'error': 'Not authenticated'}), 401
        
        conn = get_db_connection()
        if not conn:
            return jsonify({'error': 'Database connection failed'}), 500
            
        cursor = conn.cursor()
        
        # Updated query to match your database schema WITH sender_profile_pic column
        query = """
            SELECT 
                n.id,
                n.message,
                n.notification_type,
                n.is_read,
                n.created_at,
                n.post_id,
                up.name as sender_name,
                -- Use sender_profile_pic if available, otherwise fallback to up.profile_pic
                COALESCE(n.sender_profile_pic, up.profile_pic) as sender_avatar
            FROM notifications n
            JOIN user_profile up ON n.sender_id = up.id
            WHERE n.user_id = %s
        """
        
        params = [user_id]
        
        if filter_type == 'unread':
            query += " AND n.is_read = FALSE"
        elif filter_type == 'read':
            query += " AND n.is_read = TRUE"
        
        query += " ORDER BY n.created_at DESC"
        
        cursor.execute(query, params)
        notifications = cursor.fetchall()
        
        # Format response
        formatted_notifications = []
        for notif in notifications:
            # Get sender_avatar (column index 7)
            sender_avatar = notif[7]
            
            # Determine avatar URL
            if not sender_avatar:
                avatar_url = "/static/images/default-avatar.png"
            elif sender_avatar.startswith('http://') or sender_avatar.startswith('https://'):
                # Full URL from Google/Facebook
                avatar_url = sender_avatar
            elif '/' in sender_avatar or sender_avatar.endswith(('.jpg', '.jpeg', '.png', '.gif')):
                # Likely a file path
                avatar_url = f"/static/images/{sender_avatar}"
            else:
                # Default
                avatar_url = "/static/images/default-avatar.png"
            
            formatted_notifications.append({
                'id': notif[0],                    # n.id
                'message': notif[1],               # n.message
                'type': notif[2],                  # n.notification_type
                'read': notif[3],                  # n.is_read
                'timestamp': notif[4].isoformat() if notif[4] else None,  # n.created_at
                'post_id': notif[5],               # n.post_id
                'sender_name': notif[6],           # up.name
                'sender_avatar': sender_avatar,    # avatar data
                'avatar_url': avatar_url           # processed URL for frontend
            })
        
        # Get unread count for badge
        cursor.execute("""
            SELECT COUNT(*) 
            FROM notifications 
            WHERE user_id = %s AND is_read = FALSE
        """, (user_id,))
        unread_count = cursor.fetchone()[0]
        
        cursor.close()
        conn.close()
        
        return jsonify({
            'success': True,
            'notifications': formatted_notifications,
            'unread_count': unread_count
        })
        
    except Exception as e:
        print(f"Error getting notifications: {str(e)}")
        return jsonify({'error': str(e)}), 500
    
@notifications_bp.route('/mark-notification-read/<int:notification_id>', methods=['POST'])
def mark_notification_read(notification_id):
    """Mark a single notification as read"""
    try:
        user_id = get_current_user_id()
        
        if not user_id:
            return jsonify({'error': 'Not authenticated'}), 401
        
        conn = get_db_connection()
        if not conn:
            return jsonify({'error': 'Database connection failed'}), 500
            
        cursor = conn.cursor()
        
        cursor.execute("""
            UPDATE notifications 
            SET is_read = TRUE 
            WHERE id = %s AND user_id = %s
            RETURNING id
        """, (notification_id, user_id))
        
        updated = cursor.fetchone()
        
        if not updated:
            cursor.close()
            conn.close()
            return jsonify({'error': 'Notification not found or unauthorized'}), 404
        
        conn.commit()
        cursor.close()
        conn.close()
        
        return jsonify({'success': True})
        
    except Exception as e:
        print(f"Error marking notification as read: {str(e)}")
        return jsonify({'error': str(e)}), 500

@notifications_bp.route('/mark-all-read', methods=['POST'])
def mark_all_notifications_read():
    """Mark all notifications as read"""
    try:
        user_id = get_current_user_id()
        
        if not user_id:
            return jsonify({'error': 'Not authenticated'}), 401
        
        conn = get_db_connection()
        if not conn:
            return jsonify({'error': 'Database connection failed'}), 500
            
        cursor = conn.cursor()
        
        cursor.execute("""
            UPDATE notifications 
            SET is_read = TRUE 
            WHERE user_id = %s AND is_read = FALSE
        """, (user_id,))
        
        conn.commit()
        cursor.close()
        conn.close()
        
        return jsonify({'success': True})
        
    except Exception as e:
        print(f"Error marking all as read: {str(e)}")
        return jsonify({'error': str(e)}), 500

@notifications_bp.route('/notification-count', methods=['GET'])
def notification_count():
    """Get unread notification count for badge"""
    try:
        user_id = get_current_user_id()
        
        if not user_id:
            return jsonify({'error': 'Not authenticated'}), 401
        
        conn = get_db_connection()
        if not conn:
            return jsonify({'error': 'Database connection failed'}), 500
            
        cursor = conn.cursor()
        
        cursor.execute("""
            SELECT COUNT(*) 
            FROM notifications 
            WHERE user_id = %s AND is_read = FALSE
        """, (user_id,))
        
        count = cursor.fetchone()[0]
        
        cursor.close()
        conn.close()
        
        return jsonify({
            'success': True,
            'unread_count': count
        })
        
    except Exception as e:
        print(f"Error getting notification count: {str(e)}")
        return jsonify({'error': str(e)}), 500