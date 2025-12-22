from flask import Blueprint, render_template, request, jsonify, session, url_for
from flask_socketio import emit, join_room, leave_room
import psycopg2
import psycopg2.extras
from contextlib import contextmanager
import os
from dotenv import load_dotenv

#load .env variables
load_dotenv()


#  POSTGRESQL CONNECTION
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
    except Exception as e:
        print(f"Database connection error: {e}")
        raise

# DATABASE HELPER 
@contextmanager
def get_db_cursor(dict_cursor=False):
    """Context manager for database cursor"""
    conn = get_db_connection()
    conn.autocommit = False
    try:
        if dict_cursor:
            cursor = conn.cursor(cursor_factory=psycopg2.extras.DictCursor)
        else:
            cursor = conn.cursor()
        yield cursor
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        cursor.close()
        conn.close()

#  BLUEPRINT DEFINITION 
messages_bp = Blueprint(
    'messages',
    __name__,
    template_folder='../../../templates',
    url_prefix='/messages'  # Added URL prefix
)

#  SOCKETIO HELPER 
def get_socketio_instance():
    """Get socketio instance from app context"""
    from flask import current_app
    return current_app.extensions.get('socketio')

# SIMPLE USER MANAGEMENT 
def get_current_user_id():
    """Get user ID from session or query parameter"""
    # From session
    if 'user_id' in session:
        return session['user_id']
    
    # From query parameter (for testing)
    user_id = request.args.get('user_id')
    if user_id:
        try:
            session['user_id'] = int(user_id)
            return int(user_id)
        except:
            pass
    
    return None

#  UNIFIED MESSAGE SENDING FUNCTION
def send_message_via_socket(user_id, receiver_id, message_text):
    """Unified function to send messages via SocketIO """
    try:
        # Convert to int
        receiver_id = int(receiver_id)
        
        
        
        # Create message in database
        with get_db_cursor(dict_cursor=True) as cursor:
            cursor.callproc('create_message', [user_id, receiver_id, message_text])
            message_id = cursor.fetchone()[0]
            
            
            
            # Get the NEWLY CREATED message details
            cursor.execute("""
                SELECT 
                    m.id as message_id,
                    m.sender_id,
                    m.receiver_id,
                    m.message_text,
                    m.is_read,
                    m.created_at,
                    u.name as sender_name
                FROM messages m
                JOIN user_profile u ON u.id = m.sender_id
                WHERE m.id = %s
            """, (message_id,))
            
            message_data = cursor.fetchone()
            
            if not message_data:
                print(f"ERROR: Could not fetch newly created message {message_id}")
                return None
            
           
            
            # Build the payload for messaging
            message_payload = {
                'id': str(message_data['message_id']),  # Frontend expects string
                'sender_id': int(message_data['sender_id']),
                'receiver_id': int(message_data['receiver_id']),
                'message_text': message_data['message_text'],  # This is what frontend expects
                'text': message_data['message_text'],  # Also include 'text' for compatibility
                'is_read': bool(message_data['is_read']),
                'created_at': message_data['created_at'].isoformat(),
                'sender_name': message_data['sender_name']
            }
            
            
            
            # Get socketio instance
            socketio = get_socketio_instance()
            if not socketio:
                print("ERROR: socketio instance not found!")
                return None
            
            # Generate conversation room ID
            user1_id, user2_id = sorted([user_id, receiver_id])
            conversation_id = f"conversation_{user1_id}_{user2_id}"
            
            # Emit to conversation room
            socketio.emit('new_message', message_payload, room=conversation_id)
            
            # ALSO emit to sender's personal room (so they see it immediately)
            socketio.emit('new_message', message_payload, room=f"user_{user_id}")
            
            # Send notification to receiver
            socketio.emit('new_message_notification', message_payload, room=f"user_{receiver_id}")
            
            
            
            return message_payload
    
    except Exception as e:
        print(f"ERROR in send_message_via_socket: {str(e)}")
        import traceback
        traceback.print_exc()
        raise

# ========== PAGE ROUTES ==========
@messages_bp.route('/')
def messages_page():
    """Render main messages page"""
    user_id = get_current_user_id()
    
    # Get poster ID from query parameter (for feed rows)
    post_pic = request.args.get('post_pic')
    poster_id = request.args.get('poster_id')
    post_name = request.args.get('post_name', 'User')


    return render_template('messages.html', 
                           active_page='messages', 
                           current_user={'id': user_id},
                           post_pic=post_pic,
                           poster_id=poster_id,
                           post_name=post_name)

# API ROUTES
@messages_bp.route('/api/conversations')
def get_conversations_api():
    """Get all conversations for current user"""
    try:
        user_id = get_current_user_id()
        
        with get_db_cursor(dict_cursor=True) as cursor:
            cursor.callproc('get_user_conversations', [user_id])
            conversations = cursor.fetchall()
            
            conversations_list = []
            for conv in conversations:
                conversations_list.append({
                    'conversation_id': str(conv['conversation_id']),
                    'other_user': {
                        'id': conv['other_user_id'],
                        'name': conv['other_user_name'],
                        'profile_pic': conv['other_user_profile_pic'] or '/assets/images/image.png'
                    },
                    'last_message': {
                        'text': conv['last_message_text'] or 'Start a conversation',
                        'created_at': conv['last_message_created_at'].isoformat() if conv['last_message_created_at'] else None,
                        'is_read': True
                    },
                    'unread_count': conv['unread_count'] or 0
                })
            
            return jsonify(conversations_list)
    
    except Exception as e:
        print(f"Error in get_conversations: {e}")
        return jsonify({'error': str(e)}), 500

@messages_bp.route('/api/messages/<int:other_user_id>')
def get_messages_api(other_user_id):
    """Get messages between current user and another user"""
    try:
        user_id = get_current_user_id()
        limit = request.args.get('limit', 50, type=int)
        offset = request.args.get('offset', 0, type=int)
        
        with get_db_cursor(dict_cursor=True) as cursor:
            cursor.callproc('get_messages_between_users', [user_id, other_user_id, limit, offset])
            messages = cursor.fetchall()
            
            messages_list = []
            for msg in messages:
                messages_list.append({
                    'id': str(msg['message_id']),
                    'sender_id': msg['sender_id'],
                    'receiver_id': msg['receiver_id'],
                    'message_text': msg['message_text'],
                    'message_type': msg['message_type'],
                    'is_read': msg['is_read'],
                    'created_at': msg['created_at'].isoformat(),
                    'is_own_message': msg['is_own_message'],
                    'sender_name': msg['sender_name'],
                    'username': msg['sender_name']  # For HTML compatibility
                })
            
            return jsonify(messages_list)
    
    except Exception as e:
        print(f"Error in get_messages: {e}")
        return jsonify({'error': str(e)}), 500

@messages_bp.route('/api/send', methods=['POST'])
def send_message_api():
    """Send a new message via API (uses unified SocketIO function)"""
    try:
        user_id = get_current_user_id()
        data = request.get_json()
        receiver_id = data.get('receiver_id')
        message_text = data.get('message')
        
        if not receiver_id or not message_text:
            return jsonify({'error': 'Missing receiver_id or message'}), 400
        
        # Use the unified function
        message_payload = send_message_via_socket(user_id, receiver_id, message_text)
        
        if message_payload:
            return jsonify({
                'success': True,
                'message': 'Message sent successfully',
                'message_data': message_payload
            })
        else:
            return jsonify({
                'success': False,
                'error': 'Failed to send message'
            }), 500
    
    except Exception as e:
        print(f"Error in send_message: {e}")
        return jsonify({'error': str(e)}), 500

@messages_bp.route('/api/mark_read/<int:sender_id>', methods=['POST'])
def mark_messages_read_api(sender_id):
    """Mark messages from a sender as read"""
    try:
        user_id = get_current_user_id()
        
        with get_db_cursor() as cursor:
            cursor.callproc('mark_messages_as_read', [user_id, sender_id])
            updated_count = cursor.fetchone()[0]
            
            return jsonify({
                'success': True,
                'marked_read': updated_count
            })
    
    except Exception as e:
        print(f"Error in mark_messages_read: {e}")
        return jsonify({'error': str(e)}), 500

@messages_bp.route('/api/users/search')
def search_users_api():
    """Search users for starting new conversations"""
    try:
        user_id = get_current_user_id()
        query = request.args.get('q', '')
        
        if not query or len(query) < 2:
            return jsonify([])
        
        with get_db_cursor(dict_cursor=True) as cursor:
            # Search users excluding current user
            cursor.execute("""
                SELECT id, name, email, profile_pic
                FROM user_profile
                WHERE (name ILIKE %s OR email ILIKE %s)
                AND id != %s
                LIMIT 10
            """, (f'%{query}%', f'%{query}%', user_id))
            
            users = cursor.fetchall()
            
            users_list = []
            for user in users:
                users_list.append({
                    'id': user['id'],
                    'name': user['name'],
                    'email': user['email'],
                    'profile_pic': user['profile_pic'] or '/assets/images/image.png'
                })
            
            return jsonify(users_list)
    
    except Exception as e:
        print(f"Error in search_users: {e}")
        return jsonify({'error': str(e)}), 500

@messages_bp.route('/api/users/<int:user_id>')
def get_user_public_api(user_id):
    """Public API: return minimal user info for messaging (no auth token required)."""
    try:
        user = get_public_user_info(user_id)
        if not user:
            return jsonify({'error': 'User not found'}), 404
        return jsonify({'user': user})
    except Exception as e:
        print(f"Error in get_user_public_api: {e}")
        return jsonify({'error': str(e)}), 500

def get_public_user_info(user_id):
    """Return minimal public info for a user (id, name, full profile_pic URL) or None if not found."""
    try:
        with get_db_cursor(dict_cursor=True) as cursor:
            cursor.execute("""
                SELECT id, name, profile_pic
                FROM user_profile
                WHERE id = %s
            """, (user_id,))
            user = cursor.fetchone()
            if not user:
                return None

            # Build absolute URL for profile_pic
            pic = user.get('profile_pic')
            if pic:
                if pic.startswith('http://') or pic.startswith('https://'):
                    profile_pic_url = pic
                else:
                    # ensure leading slash
                    if not pic.startswith('/'):
                        pic = '/' + pic
                    profile_pic_url = request.host_url.rstrip('/') + pic
            else:
                profile_pic_url = request.host_url.rstrip('/') + url_for('static', filename='images/image.png')

            return {
                'id': int(user['id']),
                'name': user['name'],
                'profile_pic': profile_pic_url
            }
    except Exception as e:
        print(f"Error in get_public_user_info: {e}")
        return None

@messages_bp.route('/api/users/all')
def get_all_users_api():
    """Get all users for quick messaging (except current user)"""
    try:
        user_id = get_current_user_id()
        if not user_id:
            return jsonify({'error': 'Not authenticated'}), 401
        
        #limit number of users returned (keeping it at 50)
        limit = request.args.get('limit', 50, type=int)

        # Get search query if provided
        search_query = request.args.get('q', '').strip()
        limit = request.args.get('limit', 100, type=int)
        
        with get_db_cursor(dict_cursor=True) as cursor:
            if search_query:
                # Search by name or email
                search_term = f"%{search_query}%"
                cursor.execute("""
                    SELECT id, name, email, profile_pic
                    FROM user_profile
                    WHERE id != %s 
                    AND (LOWER(name) LIKE LOWER(%s) OR 
                         LOWER(email) LIKE LOWER(%s))
                    ORDER BY name ASC
                    LIMIT %s
                """, (user_id, search_term, search_term, limit))
            else:
                # Get all users
                cursor.execute("""
                    SELECT id, name, email, profile_pic
                    FROM user_profile
                    WHERE id != %s
                    ORDER BY name ASC
                    LIMIT %s
                """, (user_id, limit))
            
            users = cursor.fetchall()
            
            users_list = []
            for user in users:
                users_list.append({
                    'id': user['id'],
                    'name': user['name'],
                    'email': user['email'] or '',
                    'profile_pic': user['profile_pic'] or '/assets/images/image.png'
                })
            
            return jsonify(users_list)
    
    except Exception as e:
        print(f"Error in get_all_users: {e}")
        return jsonify({'error': str(e)}), 500

# SOCKETIO EVENT HANDLERS 
def register_socket_handlers(socketio):
    """Register all SocketIO event handlers"""
    
    def get_user_from_socket():
        """Get user ID from SocketIO session"""
        # Get from socketio sessions if exists
        if hasattr(socketio, 'user_sessions'):
            return socketio.user_sessions.get(request.sid)
        
        # Fallback: try to get from current request
        return get_current_user_id()
    
    @socketio.on('connect')
    def handle_connect():
        """Handle new SocketIO connection"""
        print(f"Client connected: {request.sid}")
        
        # Initialize session storage if not exists
        if not hasattr(socketio, 'user_sessions'):
            socketio.user_sessions = {}
        
        # Get user ID and store it
        user_id = get_current_user_id()
        socketio.user_sessions[request.sid] = user_id
        
        # Join user's personal room
        join_room(f"user_{user_id}")
        emit('connected', {'status': 'success', 'user_id': user_id})
    
    @socketio.on('disconnect')
    def handle_disconnect():
        """Handle SocketIO disconnect"""
        print(f"Client disconnected: {request.sid}")
        
        # Clean up session storage
        if hasattr(socketio, 'user_sessions'):
            user_id = socketio.user_sessions.pop(request.sid, None)
            if user_id:
                print(f"User {user_id} disconnected from session {request.sid}")
    
    @socketio.on('join_conversation')
    def handle_join_conversation(data):
        """Join a conversation room"""
        user_id = get_user_from_socket()
        if not user_id:
            emit('error', {'message': 'User not identified'})
            return
        
        other_user_id = data.get('other_user_id')
        
        if not other_user_id:
            emit('error', {'message': 'Missing other_user_id'})
            return
        
        try:
            other_user_id = int(other_user_id)
        except ValueError:
            emit('error', {'message': 'Invalid user ID'})
            return
        
        # Generate consistent conversation room ID
        user1_id, user2_id = sorted([user_id, other_user_id])
        conversation_id = f"conversation_{user1_id}_{user2_id}"
        
        # Leave previous conversation rooms from session
        if 'active_rooms' in session:
            for room in list(session['active_rooms']):
                if room.startswith('conversation_'):
                    leave_room(room)
        
        join_room(conversation_id)
        
        # Store in session
        if 'active_rooms' not in session:
            session['active_rooms'] = []
        
        # Remove any existing conversation rooms
        session['active_rooms'] = [r for r in session['active_rooms'] 
                                 if not r.startswith('conversation_')]
        session['active_rooms'].append(conversation_id)
        
        # Mark messages as read
        try:
            with get_db_cursor() as cursor:
                cursor.callproc('mark_messages_as_read', [user_id, other_user_id])
        except Exception as e:
            print(f"Error marking messages as read: {e}")
        
        emit('joined_conversation', {
            'conversation_id': conversation_id,
            'other_user_id': other_user_id
        })
    
    @socketio.on('send_message')
    def handle_send_message(data):
        """Handle sending a new message via socket"""
        user_id = get_user_from_socket()
        if not user_id:
            emit('error', {'message': 'User not identified'})
            return
        
        receiver_id = data.get('receiver_id')
        message_text = data.get('message')
        
        print(f"SOCKET SEND: User {user_id} wants to send to {receiver_id}: '{message_text}'")

        if not receiver_id or not message_text:
            emit('error', {'message': 'Missing receiver_id or message'})
            return
        
        try:
            # Use the unified function
            message_payload = send_message_via_socket(user_id, receiver_id, message_text)
            
            if not message_payload:
                emit('error', {'message': 'Failed to send message'})
            else:
                print(f"SOCKET SEND: Success! Sent message ID: {message_payload['id']}")
            # Note: The emit is already handled inside send_message_via_socket
        
        except Exception as e:
            print(f"Error in handle_send_message: {e}")
            emit('error', {'message': f'Failed to send message: {str(e)}'})
    
    @socketio.on('typing_start')
    def handle_typing_start(data):
        """Handle typing start indicator"""
        user_id = get_user_from_socket()
        if not user_id:
            return
        
        receiver_id = data.get('receiver_id')
        
        if receiver_id:
            try:
                receiver_id = int(receiver_id)
                user1_id, user2_id = sorted([user_id, receiver_id])
                conversation_id = f"conversation_{user1_id}_{user2_id}"
                
                # Get user name
                with get_db_cursor(dict_cursor=True) as cursor:
                    cursor.execute("SELECT name FROM user_profile WHERE id = %s", (user_id,))
                    user_data = cursor.fetchone()
                    user_name = user_data['name'] if user_data else f"User {user_id}"
                
                emit('user_typing', {
                    'user_id': user_id,
                    'user_name': user_name
                }, room=conversation_id, include_self=False)
            except Exception as e:
                print(f"Error in typing_start: {e}")
    
    @socketio.on('typing_stop')
    def handle_typing_stop(data):
        """Handle typing stop indicator"""
        user_id = get_user_from_socket()
        if not user_id:
            return
        
        receiver_id = data.get('receiver_id')
        
        if receiver_id:
            try:
                receiver_id = int(receiver_id)
                user1_id, user2_id = sorted([user_id, receiver_id])
                conversation_id = f"conversation_{user1_id}_{user2_id}"
                
                emit('user_stopped_typing', {
                    'user_id': user_id
                }, room=conversation_id, include_self=False)
            except Exception as e:
                print(f"Error in typing_stop: {e}")
    
    @socketio.on('leave_conversation')
    def handle_leave_conversation():
        """Leave current conversation room"""
        user_id = get_user_from_socket()
        if not user_id:
            return
        
        # Leave any conversation rooms
        if 'active_rooms' in session:
            for room in list(session['active_rooms']):
                if room.startswith('conversation_'):
                    leave_room(room)
                    session['active_rooms'].remove(room)
        
        emit('left_conversation', {'status': 'success'})

    



