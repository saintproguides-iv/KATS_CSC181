import psycopg2
import config 

def fetch_swaps_data(user_id, status_filter=None, is_outgoing=None):
    """
    Fetches swap transactions for the current user from PostgreSQL.
    
    Returns a list of dictionaries containing swap data.
    """
    conn = None
    swaps_list = []
    
    try:
        conn = config.get_db_connection()
        cur = conn.cursor()
        
        # Base Query: Gets all swaps the user is involved in
        base_query = """
            SELECT 
                s.id,
                s.status,
                s.offer_text,
                s.swap_for_text,
                s.cancellation_feedback,
                s.offerer_id,
                s.requester_id,
                CASE
                    WHEN s.offerer_id = %s THEN r.name  -- If I am the offerer, show the requester's name
                    ELSE o.name                       -- If I am the requester, show the offerer's name
                END AS other_user_name,
                (s.requester_id = %s) AS is_user_requester,
                (s.offerer_id = %s) AS is_user_offerer
            FROM swaps s
            JOIN user_profile o ON s.offerer_id = o.id
            JOIN user_profile r ON s.requester_id = r.id
            WHERE (s.offerer_id = %s OR s.requester_id = %s)
        """
        
        params = [user_id] * 5

        # Status Filtering
        if status_filter:
            base_query += " AND s.status = %s"
            params.append(status_filter)

        # Direction Filtering (for Pending/Sent Requests)
        if is_outgoing is not None:
            if is_outgoing:
                # Sent Request: User is the requester/initiator
                base_query += " AND s.requester_id = %s"
                params.append(user_id)
            else:
                # Pending Request: User is the offerer/recipient
                base_query += " AND s.offerer_id = %s"
                params.append(user_id)
                
        base_query += " ORDER BY s.id DESC"

        cur.execute(base_query, tuple(params))
        
        columns = [desc[0] for desc in cur.description]
        swaps_list = [dict(zip(columns, row)) for row in cur.fetchall()]
        
    except psycopg2.Error as e:
        # Re-raise the exception to be handled by the controller/route function
        raise e
    finally:
        if conn:
            conn.close()
            
    return swaps_list

def perform_swap_action(swap_id, action, user_id):
    """
    Handles all status updates for a swap transaction.
    Returns the new status on success.
    """
    conn = None
    try:
        conn = config.get_db_connection()
        cur = conn.cursor()
        
        # Fetch the swap details
        cur.execute("SELECT status, offerer_id, requester_id FROM swaps WHERE id = %s", (swap_id,))
        swap = cur.fetchone()
        
        if not swap:
            return None, "Swap not found"
            
        current_db_status, offerer_id, requester_id = swap
        new_status = None
        feedback = None 

        # Determine the action and new status
        if action == 'accept' and user_id == offerer_id and current_db_status == 'pending_request':
            new_status = 'active'
        elif action == 'decline' and user_id == offerer_id and current_db_status == 'pending_request':
            new_status = 'cancelled'
            feedback = "Declined by recipient." 
        elif action == 'cancel' and user_id in (offerer_id, requester_id) and current_db_status == 'pending_request':
            new_status = 'cancelled'
            feedback = f"Cancelled by user."
        elif action == 'complete' and user_id in (offerer_id, requester_id) and current_db_status == 'active':
            new_status = 'completed'

        # Perform the Update
        if new_status:
            update_query = "UPDATE swaps SET status = %s"
            update_params = [new_status]
            if feedback:
                update_query += ", cancellation_feedback = %s"
                update_params.append(feedback)
            
            update_query += " WHERE id = %s"
            update_params.append(swap_id)
            
            cur.execute(update_query, tuple(update_params))
            conn.commit()
            return new_status, None
        else:
            return None, "Action not permitted or invalid status."
            
    except psycopg2.Error as e:
        # Re-raise the exception or handle connection issues
        raise e
    finally:
        if conn:
            conn.close()
            
    return None, "Invalid action or state."

def fetch_post_details(post_id: int):
    """
    Fetches the offer and swap-for text from the feed_block for a given post ID.
    Returns (post_offer, post_swap) or None.
    """
    conn = None
    try:
        conn = config.get_db_connection()
        cur = conn.cursor()

        cur.execute("""
            SELECT post_offer, post_swap 
            FROM feed_block 
            WHERE post_id = %s;
        """, (post_id,))
        
        return cur.fetchone() 

    except psycopg2.Error as e:
        raise e
    finally:
        if conn:
            conn.close()


def create_pending_swap(offerer_id: int, requester_id: int, offer_text: str, swap_for_text: str) -> bool:
    """
    Inserts a new swap request into the swaps table with status 'pending_request'.
    Returns True on successful commit.
    """
    conn = None
    try:
        conn = config.get_db_connection()
        cur = conn.cursor()

        cur.execute("""
            INSERT INTO swaps (offerer_id, requester_id, status, offer_text, swap_for_text)
            VALUES (%s, %s, 'pending_request', %s, %s);
        """, (offerer_id, requester_id, offer_text, swap_for_text))
        
        conn.commit()
        return True
        
    except psycopg2.Error as e:
        if conn:
            conn.rollback() # Rollback if the insert failed
        raise e
    finally:
        if conn:
            conn.close()