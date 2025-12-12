CREATE TABLE public.user_profile (
    id SERIAL PRIMARY KEY,
    google_sub VARCHAR(255) NOT NULL,
    name VARCHAR(255),
    email VARCHAR(255) NOT NULL,
    profile_pic TEXT,
    cover_photo TEXT,
    interests TEXT,
    bio_description TEXT,
    created_at TIMESTAMP WITHOUT TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP WITHOUT TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

CREATE table feed_block(
  post_pic VARCHAR(500),
  post_id SERIAL PRIMARY KEY NOT NULL,
  poster_id int,
  post_name VARCHAR(256),
  post_rating int,
  post_date DATE DEFAULT NOW(),
  post_categ VARCHAR(256),
  post_categ_id int,
  post_offer VARCHAR(256),
  post_swap VARCHAR(256),
  FOREIGN KEY (poster_id) REFERENCES user_profile(id)
  FOREIGN KEY (post_categ_id) REFERENCES categories(id)

  
)
CREATE table categories(
categories VARCHAR(256),
id SERIAL PRIMARY KEY )

CREATE table interests(
name VARCHAR(256)
)

CREATE TABLE public.swaps (
    id SERIAL PRIMARY KEY,
    status VARCHAR(50) NOT NULL,
    offerer_id INT NOT NULL,
    requester_id INT NOT NULL,
    offer_text TEXT,
    swap_for_text TEXT,
    cancellation_feedback TEXT,
    post_id INT REFERENCES feed_block(post_id),
    offerer_photo_path TEXT,
    requester_photo_path TEXT,
    offerer_verified_photo BOOLEAN DEFAULT FALSE,
    requester_verified_photo BOOLEAN DEFAULT FALSE,
    
    FOREIGN KEY (offerer_id) REFERENCES public.user_profile(id),
    FOREIGN KEY (requester_id) REFERENCES public.user_profile(id)
);

CREATE TABLE c_rating_bucket (
    p_rated int,
    c_id int REFERENCES categories(id),
    rating int
);

ALTER TABLE c_rating_bucket
ALTER COLUMN post_rating TYPE NUMERIC(10,2);

CREATE TABLE ratings (
    rate int,
    rate_swap_id int REFERENCES swaps(id),
    firstrater int,
    secondrater int,
    firstraterfb TEXT,
    secondraterfb  TEXT,
    fname TEXT,
    sname  TEXT,
    rate2 int
   
);
--------------------------------------------------------
-- To add new columns to the existing swaps table-------
--------------------------------------------------------

-- ALTER TABLE public.swaps
-- ADD COLUMN offerer_photo_path TEXT, 
-- ADD COLUMN requester_photo_path TEXT;
-- ADD COLUMN offerer_verified_photo BOOLEAN DEFAULT FALSE,
-- ADD COLUMN requester_verified_photo BOOLEAN DEFAULT FALSE;
-- ADD COLUMN post_id INT REFERENCES feed_block(post_id);


-- FOR MESSAGING SYSTEM PLEASE FOLLOW THESE STEPS BELOW
/* 1. Enable UUID extension in your PostgreSQL database to use UUIDs for unique identifiers. NEED TO DO THIS FIRST
   2. Create 'messages' and 'conversations' tables with appropriate fields and relationships. 
   3. Add indexes to optimize query performance.
   4. Implement SQL functions to handle messaging operations such as creating messages, retrieving conversations, and marking messages as read.
*/

-- Enable UUID extension
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";

-- using UUIDs for message and conversation IDs to avoid conflicts
CREATE TABLE messages (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    sender_id int NOT NULL REFERENCES user_profile(id) ON DELETE CASCADE,
    receiver_id int NOT NULL REFERENCES user_profile(id) ON DELETE CASCADE,
    message_text TEXT NOT NULL,
    message_type VARCHAR(20) DEFAULT 'text',
    is_read BOOLEAN DEFAULT FALSE,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

-- Unique(user1_id, user2_id) ensures one conversation per user pair like example (A, B) is same as (B, A) dili mag duplicate or overlap to other conversations
CREATE TABLE conversations (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    user1_id int NOT NULL REFERENCES user_profile(id) ON DELETE CASCADE,
    user2_id int NOT NULL REFERENCES user_profile(id) ON DELETE CASCADE,
    last_message_id UUID REFERENCES messages(id) ON DELETE SET NULL,
    last_message_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    UNIQUE(user1_id, user2_id)
);

-- indexes for performance optimization gi suggest ni to improve query speeds  
CREATE INDEX idx_messages_sender_receiver_time ON messages (sender_id, receiver_id, created_at DESC);
CREATE INDEX idx_messages_receiver_sender_time ON messages (receiver_id, sender_id, created_at DESC);
CREATE INDEX idx_messages_unread ON messages (receiver_id, is_read) WHERE is_read = false;
CREATE INDEX idx_messages_created_at ON messages (created_at DESC);

CREATE INDEX idx_conversations_users ON conversations (user1_id, user2_id);
CREATE INDEX idx_conversations_last_message_at ON conversations (last_message_at DESC);
CREATE INDEX idx_conversations_last_message ON conversations (last_message_id);


-- These are SQL Functions to handle messaging operations, very needed for chat features to work properly IMPLEMENT LAST ON DB
-- Function to get or create conversation 
CREATE OR REPLACE FUNCTION get_or_create_conversation(
    p_user1_id INTEGER,
    p_user2_id INTEGER
) RETURNS UUID AS $$
DECLARE
    v_conversation_id UUID;
    v_smaller_id INTEGER;
    v_larger_id INTEGER;
BEGIN
    -- Ensure consistent ordering
    v_smaller_id := LEAST(p_user1_id, p_user2_id);
    v_larger_id := GREATEST(p_user1_id, p_user2_id);
    
    -- Find existing conversation
    SELECT id INTO v_conversation_id
    FROM conversations 
    WHERE user1_id = v_smaller_id AND user2_id = v_larger_id;
    
    -- Create if not exists
    IF v_conversation_id IS NULL THEN
        INSERT INTO conversations (user1_id, user2_id)
        VALUES (v_smaller_id, v_larger_id)
        RETURNING id INTO v_conversation_id;
    END IF;
    
    RETURN v_conversation_id;
END;
$$ LANGUAGE plpgsql;

-- Function to create a message and update conversation
CREATE OR REPLACE FUNCTION create_message(
    p_sender_id INTEGER,
    p_receiver_id INTEGER,
    p_message_text TEXT,
    p_message_type VARCHAR DEFAULT 'text'
) RETURNS UUID AS $$
DECLARE
    v_message_id UUID;
    v_conversation_id UUID;
BEGIN
    -- Create the message
    INSERT INTO messages (sender_id, receiver_id, message_text, message_type)
    VALUES (p_sender_id, p_receiver_id, p_message_text, p_message_type)
    RETURNING id INTO v_message_id;
    
    -- Get or create conversation
    SELECT get_or_create_conversation(p_sender_id, p_receiver_id) 
    INTO v_conversation_id;
    
    -- Update conversation with last message
    UPDATE conversations 
    SET last_message_id = v_message_id, 
        last_message_at = NOW()
    WHERE id = v_conversation_id;
    
    RETURN v_message_id;
END;
$$ LANGUAGE plpgsql;

-- Function to get user conversations
CREATE OR REPLACE FUNCTION get_user_conversations(p_user_id INTEGER)
RETURNS TABLE(
    conversation_id UUID,
    other_user_id INTEGER,
    other_user_name VARCHAR,
    other_user_profile_pic TEXT,
    last_message_text TEXT,
    last_message_created_at TIMESTAMP WITH TIME ZONE,
    unread_count BIGINT
) AS $$
BEGIN
    RETURN QUERY
    SELECT 
        c.id AS conversation_id,
        CASE 
            WHEN c.user1_id = p_user_id THEN c.user2_id
            ELSE c.user1_id
        END AS other_user_id,
        CASE 
            WHEN c.user1_id = p_user_id THEN u2.name
            ELSE u1.name
        END AS other_user_name,
        CASE 
            WHEN c.user1_id = p_user_id THEN u2.profile_pic
            ELSE u1.profile_pic
        END AS other_user_profile_pic,
        m.message_text AS last_message_text,
        m.created_at AS last_message_created_at,
        (SELECT COUNT(*) FROM messages 
         WHERE ((sender_id = other_user_id AND receiver_id = p_user_id)
                OR (sender_id = p_user_id AND receiver_id = other_user_id))
         AND is_read = FALSE AND receiver_id = p_user_id) AS unread_count
    FROM conversations c
    LEFT JOIN user_profile u1 ON u1.id = c.user1_id
    LEFT JOIN user_profile u2 ON u2.id = c.user2_id
    LEFT JOIN messages m ON m.id = c.last_message_id
    WHERE c.user1_id = p_user_id OR c.user2_id = p_user_id
    ORDER BY c.last_message_at DESC;
END;
$$ LANGUAGE plpgsql;

-- Function to get messages between users
CREATE OR REPLACE FUNCTION get_messages_between_users(
    p_user1_id INTEGER,
    p_user2_id INTEGER,
    p_limit INTEGER DEFAULT 50,
    p_offset INTEGER DEFAULT 0
) RETURNS TABLE(
    message_id UUID,
    sender_id INTEGER,
    receiver_id INTEGER,
    message_text TEXT,
    message_type VARCHAR,
    is_read BOOLEAN,
    created_at TIMESTAMP WITH TIME ZONE,
    sender_name VARCHAR,
    is_own_message BOOLEAN
) AS $$
BEGIN
    RETURN QUERY
    SELECT 
        m.id AS message_id,
        m.sender_id,
        m.receiver_id,
        m.message_text,
        m.message_type,
        m.is_read,
        m.created_at,
        u.name AS sender_name,
        (m.sender_id = p_user1_id) AS is_own_message
    FROM messages m
    JOIN user_profile u ON u.id = m.sender_id
    WHERE (m.sender_id = p_user1_id AND m.receiver_id = p_user2_id)
       OR (m.sender_id = p_user2_id AND m.receiver_id = p_user1_id)
    ORDER BY m.created_at ASC
    LIMIT p_limit OFFSET p_offset;
END;
$$ LANGUAGE plpgsql;

-- Function to mark messages as read
CREATE OR REPLACE FUNCTION mark_messages_as_read(
    p_receiver_id INTEGER,
    p_sender_id INTEGER
) RETURNS INTEGER AS $$
DECLARE
    v_updated_count INTEGER;
BEGIN
    UPDATE messages 
    SET is_read = TRUE,
        updated_at = NOW()
    WHERE receiver_id = p_receiver_id 
      AND sender_id = p_sender_id
      AND is_read = FALSE;
    
    GET DIAGNOSTICS v_updated_count = ROW_COUNT;
    RETURN v_updated_count;
END;
$$ LANGUAGE plpgsql;

----- End of messaging system SQL setup -------------------

--Notifications Table--
CREATE TABLE notifications (
    id SERIAL PRIMARY KEY,
    user_id INT NOT NULL REFERENCES user_profile(id) ON DELETE CASCADE,
    sender_id INT NOT NULL REFERENCES user_profile(id) ON DELETE CASCADE,
    post_id INT REFERENCES feed_block(post_id) ON DELETE CASCADE,
    message TEXT NOT NULL,
    notification_type VARCHAR(50) NOT NULL, -- 'get_request', 'swap_accepted', etc.
    is_read BOOLEAN DEFAULT FALSE,
    created_at TIMESTAMP WITHOUT TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    sender_profile_pic TEXT
);

---test users for testing---
INSERT INTO public.user_profile 
    (google_sub, name, email, profile_pic, cover_photo, interests, bio_description) 
        VALUES 
            ('TEST_SUB_USER_X', 
            'Test User X', 
            'test.user.x@g.msuiit.edu.ph', 
            'https://oigqnhdhwbhaufinzxic.supabase.co/storage/v1/object/public/uploads/test_profile.jpg',
            'https://oigqnhdhwbhaufinzxic.supabase.co/storage/v1/object/public/uploads/cover_test.png',
            'Programming, Arts, Cooking',
            'Test account for internal swap verification.',
            )
        RETURNING id, name; use this to get the user_id.


INSERT INTO public.user_profile 
    (google_sub, name, email, profile_pic, cover_photo, interests, bio_description) 
        VALUES 
            ('TEST_SUB_USER_IX', 
            'Test User IX', 
            'test.user.ix@g.msuiit.edu.ph', 
            'https://oigqnhdhwbhaufinzxic.supabase.co/storage/v1/object/public/uploads/testtestphoto.jpg',
            'https://oigqnhdhwbhaufinzxic.supabase.co/storage/v1/object/public/uploads/covercovertest.jpg',
            'Programming, Arts, Cooking',
            'Test account for internal swap verification.',
            )
        RETURNING id, name; use this to get the user_id.


INSERT INTO interests (name)
VALUES
    ('Programming'),
    ('Arts'),
    ('Music'),
    ('Fitness'),
    ('Cooking'),
    ('Photography'),
    ('Public Speaking'),
    ('Languages'),
    ('Business'),
    ('Instruments'),
    ('Creatives'),
    ('Tutor');
