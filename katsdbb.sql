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