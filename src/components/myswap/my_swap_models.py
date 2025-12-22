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
                s.offerer_verified_photo,    
                s.requester_verified_photo,  
                s.category_post,
                rt.*,
                CASE
                    WHEN s.offerer_id = %s THEN r.name -- If I am the offerer, show the requester's name
                    ELSE o.name                   -- If I am the requester, show the offerer's name
                END AS other_user_name,
                CASE
				    WHEN s.offerer_id = %s THEN r.profile_pic 
                    ELSE o.profile_pic
				END AS other_user_profile,
                CASE
				    WHEN s.offerer_id = %s THEN o.id
                    ELSE r.id
				END AS my_user_id,
                CASE
				    WHEN s.offerer_id = %s THEN r.id
                    ELSE o.id
				END AS other_user_id,
                (s.requester_id = %s) AS is_user_requester,
                (s.offerer_id = %s) AS is_user_offerer
            FROM swaps s
            JOIN user_profile o ON s.offerer_id = o.id
            JOIN user_profile r ON s.requester_id = r.id
            LEFT JOIN ratings rt ON s.id = rt.rate_swap_id 
            WHERE (s.offerer_id = %s OR s.requester_id = %s)
        """
        
        params = [user_id] * 8
       
        # Status Filtering
        if status_filter:
            base_query += " AND s.status = %s"
            params.append(status_filter)

        # Direction Filtering (for Incoming/Sent Requests)
        if is_outgoing is not None:
            if is_outgoing:
                # Sent Request: User is the requester/initiator
                base_query += " AND s.requester_id = %s"
                params.append(user_id)
            else:
                # Incoming Request: User is the offerer/recipient
                base_query += " AND s.offerer_id = %s"
                params.append(user_id)
                
        base_query += " ORDER BY s.id DESC"

        cur.execute(base_query, tuple(params))
          
        columns = [desc[0] for desc in cur.description]
        # Calculate completion count for the front-end display (X/2)
        swaps_list = []
        for row in cur.fetchall():
            swap = dict(zip(columns, row))
            # Calculate the count based on the two new boolean fields
            swap['completion_count'] = (1 if swap['offerer_verified_photo'] else 0) + \
                                      (1 if swap['requester_verified_photo'] else 0)
            swaps_list.append(swap)
    
    except psycopg2.Error as e:
        # Re-raise the exception to be handled by the controller/route function
        raise e
    finally:
        if conn:
            conn.close()
            
    return swaps_list
def record_photo_proof(swap_id, user_id, file_path):
    """
    Records the photo path, sets the user's verification flag, and finalizes if possible.
    Returns the new status ('completed' or 'pending_completion').
    """
    conn = None
    try:
        conn = config.get_db_connection()
        cur = conn.cursor()
        
        # Fetch current status and IDs
        cur.execute("""
            SELECT status, offerer_id, requester_id, offerer_verified_photo, requester_verified_photo 
            FROM swaps WHERE id = %s
        """, (swap_id,))
        swap = cur.fetchone()
        
        

        if not swap or swap[0] != 'active':
            return None, "Swap is not active or does not exist."
            
        current_db_status, offerer_id, requester_id, offerer_done, requester_done = swap

        # Determine which flag/path to update
        if user_id == offerer_id and not offerer_done:
            update_field = 'offerer'
            offerer_done = True
        
            
        elif user_id == requester_id and not requester_done:
            
            update_field = 'requester'
            requester_done = True
          
            
            
           
        else:
            return None, "You have already submitted photo proof for this swap."

        # Perform the update (set flag and path)
        cur.execute(f"""
            UPDATE swaps SET 
                {update_field}_verified_photo = TRUE, 
                {update_field}_photo_path = %s
            WHERE id = %s
        """, (file_path, swap_id))
        
        conn.commit()

        # Check for final completion
        if offerer_done and requester_done:
            # Final step: Set status to completed
            cur.execute("UPDATE swaps SET status = 'completed' WHERE id = %s", (swap_id,))
            conn.commit()
            return 'completed', None
        else:
            # Status remains 'active' (effectively 'pending_completion')
            return 'active', None 

    except psycopg2.Error as e:
        if conn: conn.rollback()
        raise e
    finally:
        if conn: conn.close()

       
def give_feedback(rater_id,rate_swap_id, rating,cat, add_comm,other_id,offerer):
    conn = config.get_db_connection()
    cur = conn.cursor()
    cur.execute('''SELECT rate_swap_id FROM ratings WHERE rate_swap_id = %s''', (rate_swap_id, ))
    idexis = cur.fetchone()
    if idexis:
        cur.execute('''UPDATE ratings SET rate2 = %s, secondrater = %s WHERE rate_swap_id = %s ''', (rating,rater_id,rate_swap_id))
        cur.execute('''UPDATE ratings SET sname = (SELECT u.name 
        FROM user_profile AS u
        WHERE u.id = ratings.secondrater AND ratings.secondrater = %s), 
        secondraterfb = %s  
        WHERE rate_swap_id = %s''', (rater_id, add_comm,rate_swap_id))
        conn.commit()
        if other_id == offerer:
         cur.execute('''INSERT INTO c_rating_bucket(p_rated,c_id,rating) VALUES(%s,%s,%s) ''',(other_id,cat,rating))
         conn.commit()
        
        cur.execute('''select TRIM_SCALE(AVG(rate)) as full_rating1
                  FROM ratings
                  WHERE secondrater = %s ''', ([other_id]))
        otherrating1 = cur.fetchone()[0]
        cur.execute('''select TRIM_SCALE(AVG(rate2)) as full_rating2
                  FROM ratings
                  WHERE firstrater = %s ''', ([other_id]))
        otherrating2 = cur.fetchone()[0]
        otherrating1 = 0 if  otherrating1 is None else  otherrating1
        otherrating2 = 0 if  otherrating2 is None else  otherrating2
        
        dividend = 2 if (otherrating1 != 0 and otherrating2 != 0) else 1
        otherratingwhole = (otherrating1 + otherrating2 )
        otherrating = round(otherratingwhole / dividend, 2)
        cur.execute('''select TRIM_SCALE(AVG(rate)) as full_rating1
                  FROM ratings
                  WHERE secondrater = %s ''', ([rater_id]))
        yourrating1 = cur.fetchone()[0]
        cur.execute('''select TRIM_SCALE(AVG(rate2)) as full_rating2
                  FROM ratings
                  WHERE firstrater = %s ''', ([rater_id]))
        yourrating2 = cur.fetchone()[0]
        
        yourrating1 = 0 if yourrating1 is None else yourrating1
        yourrating2 = 0 if yourrating2 is None else yourrating2
        dividend = 2 if (yourrating1 != 0 and yourrating2 != 0) else 1
        yourratingwhole = (yourrating1 +  yourrating2)
        yourrating = round(yourratingwhole / dividend, 2)
        cur.execute('''UPDATE feed_block
        SET post_rating = %s WHERE poster_id = %s''',(yourrating, rater_id))
        cur.execute('''UPDATE feed_block
        SET post_rating = %s WHERE poster_id = %s''',(otherrating, other_id))
        conn.commit()
        
       
    else:
        query = '''INSERT INTO ratings (firstrater,rate_swap_id, rate, firstraterfb) VALUES (%s, %s, %s,%s)'''
        cur.execute(query,(rater_id,rate_swap_id, rating, add_comm))
        conn.commit()
        cur.execute('''UPDATE ratings 
        SET fname = (SELECT u.name 
        FROM user_profile AS u
        WHERE u.id = ratings.firstrater AND ratings.firstrater = %s)
		WHERE rate_swap_id = %s ''',(rater_id, rate_swap_id))
        if other_id == offerer:
         cur.execute('''INSERT INTO c_rating_bucket(p_rated,c_id,rating) VALUES(%s,%s,%s) ''',(other_id,cat,rating))
        conn.commit()
        
    
    conn.close()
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
        cur.execute("""
                SELECT 
                status, 
                offerer_id, 
                requester_id,
                offerer_verified_photo,     
                requester_verified_photo,
                post_id
            FROM swaps WHERE id = %s
        """, (swap_id,))
        swap = cur.fetchone()
        
        if not swap:
            return None, "Swap not found"
            
        current_db_status, offerer_id, requester_id, offerer_verified_photo, requester_verified_photo, post_id = swap
        new_status = None
        feedback = None 

        # Logic for INCOMING REQUESTS (Accept/Decline)
        if current_db_status == 'incoming_request':
            if action == 'accept' and user_id == offerer_id:
                new_status = 'active'

                # Auto-decline all other pending requests for the same post
                cur.execute("""
                    UPDATE swaps
                    SET status = 'cancelled',
                        cancellation_feedback = 'Declined: Another request was accepted by the owner.'
                    WHERE post_id = %s
                      AND id <> %s
                      AND status = 'incoming_request';
                """, (post_id, swap_id))

            elif action == 'decline' and user_id == offerer_id:
                new_status = 'cancelled'
                feedback = "Declined by recipient." 
            elif action == 'cancel' and user_id in (offerer_id, requester_id):
                new_status = 'cancelled'
                feedback = f"Cancelled by user."
        
        # Logic for ACTIVE SWAPS (Cancellation Conflict Check)
        elif current_db_status == 'active' and action == 'cancel' and user_id in (offerer_id, requester_id):
            
            partner_verified = False
            
            # Check if the partner has verified their part of the swap.
            # This logic safely handles None/NULL values by only checking if the value is explicitly True.
            if user_id == offerer_id:
                # I am the offerer, checking if the requester has verified
                if requester_verified_photo is True:
                     partner_verified = True
            elif user_id == requester_id:
                # I am the requester, checking if the offerer has verified
                if offerer_verified_photo is True:
                    partner_verified = True
                    
            if partner_verified:
                # CONFLICT PREVENTED: Block cancellation if completion proof has started.
                return None, "Cancellation failed: Partner has already provided photo verification."
            else:
                new_status = 'cancelled'
                feedback = f"Cancelled by user."
        
        elif action == 'complete':
            return None, "Completion action must be done via the photo submission modal."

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
            
    # return None, "Invalid action or state."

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
            SELECT post_offer, post_swap, post_categ_id 
            FROM feed_block 
            WHERE post_id = %s;
        """, (post_id,))
        
        return cur.fetchone() 

    except psycopg2.Error as e:
        raise e
    finally:
        if conn:
            conn.close()


def create_pending_swap(offerer_id: int, requester_id: int, offer_text: str, swap_for_text: str, post_id: int, category_post: int) -> bool:
    """
    Inserts a new swap request into the swaps table with status 'incoming_request'.
    Returns True on successful commit.
    """
    conn = None
    try:
        conn = config.get_db_connection()
        cur = conn.cursor()

        cur.execute("""
            INSERT INTO swaps (offerer_id, requester_id, status, offer_text, swap_for_text,post_id,category_post)
            VALUES (%s, %s, 'incoming_request',%s,%s, %s, %s);
        """, (offerer_id, requester_id, offer_text, swap_for_text, post_id,category_post))
        
        conn.commit()
        return True
        
    except psycopg2.Error as e:
        if conn:
            conn.rollback() # Rollback if the insert failed
        raise e
    finally:
        if conn:
            conn.close()

def fetch_swap_counts(user_id):
    """
    Fetches counts for Active, Pending Request (Incoming), Completed, Sent Request (Outgoing), and Cancelled swaps.
    Returns a dictionary of counts.
    """
    conn = None

    try:
        conn = config.get_db_connection()
        cur = conn.cursor()
        cur.execute("""

            SELECT
                COALESCE(SUM(CASE WHEN s.status = 'active' THEN 1 ELSE 0 END), 0) AS active_swaps,
                COALESCE(SUM(CASE WHEN s.status = 'incoming_request' AND s.offerer_id = %s THEN 1 ELSE 0 END), 0) AS incoming_requests,
                COALESCE(SUM(CASE WHEN s.status = 'completed' THEN 1 ELSE 0 END), 0) AS completed_tasks,
                COALESCE(SUM(CASE WHEN s.status = 'incoming_request' AND s.requester_id = %s THEN 1 ELSE 0 END), 0) AS sent_requests,
                COALESCE(SUM(CASE WHEN s.status = 'cancelled' THEN 1 ELSE 0 END), 0) AS cancelled_tasks
            FROM swaps s
            WHERE (s.offerer_id = %s OR s.requester_id = %s);
        """, (user_id, user_id, user_id, user_id))

        counts = cur.fetchone()
        if counts:
            columns = [desc[0] for desc in cur.description]
            return dict(zip(columns, counts))
        else:
            return {
                'active_swaps': 0, 
                'incoming_requests': 0, 
                'completed_tasks': 0, 
                'sent_requests': 0, 
                'cancelled_tasks': 0
            }

    except psycopg2.Error as e:
        raise e
    finally:
        if conn:
            conn.close()

def mark_user_verified(swap_id, user_id):
    """
    Sets the user's verification flag and finalizes swap if both parties are done.
    Returns the new status ('completed' or 'active').
    """
    conn = None
    try:
        conn = config.get_db_connection()
        cur = conn.cursor()
        cur.execute("""
            SELECT offerer_id, requester_id, offerer_verified_photo, requester_verified_photo 
            FROM swaps WHERE id = %s
        """, (swap_id,))
        swap = cur.fetchone()
        
        if not swap:
            return 'active'
            
        offerer_id, requester_id, offerer_done, requester_done = swap

        update_field = None
        if user_id == offerer_id and not offerer_done:
            update_field = 'offerer'
            offerer_done = True
        elif user_id == requester_id and not requester_done:
            update_field = 'requester'
            requester_done = True
        else:
            return 'active' 

        cur.execute(f"""
            UPDATE swaps SET 
                {update_field}_verified_photo = TRUE 
            WHERE id = %s
        """, (swap_id,))
        
        conn.commit()

        if offerer_done and requester_done:
            cur.execute("UPDATE swaps SET status = 'completed' WHERE id = %s", (swap_id,))
            conn.commit()
            return 'completed'
        else:
            return 'active' 
    except psycopg2.Error as e:
        if conn: conn.rollback()
        raise e
    finally:
        if conn: conn.close()