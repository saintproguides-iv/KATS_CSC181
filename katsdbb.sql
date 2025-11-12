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
  post_categ_id int
  post_offer VARCHAR(256),
  post_swap VARCHAR(256),
  FOREIGN KEY (poster_id) REFERENCES user_profiles(id)
  FOREIGN KEY (post_categ_id) REFERENCES categories(id)

  
)
Create table categories(
categories VARCHAR(256),
id SERIAL PRIMARY KEY )
INSERT INTO public.user_profile
(id, google_sub, name, email, profile_pic, cover_photo, interests, bio_description, created_at, updated_at)
VALUES
(
  15,
  '111965736055998248694',
  'MARCUS MIGUEL CUATON',
  'marcusmiguel.cuaton@g.msuiit.edu.ph',
  'https://oigqnhdhwbhaufinzxic.supabase.co/storage/v1/object/public/uploads/ProfileReviews.png',
  'https://oigqnhdhwbhaufinzxic.supabase.co/storage/v1/object/public/uploads/cover_15_Log-in_Completion.png',
  'Programming,Arts,Music',
  'adwasdaw'
  '2025-11-12 09:26:39.607854',
  '2025-11-12 09:26:39.607854',
);
INSERT INTO categories (categories, id) VALUES
('Programming & Development', 1),
('Design & Creative', 2),
('Language Learning', 3),
('Music & Instruments', 4),
('Cooking & Baking', 5),
('Fitness & Sports', 6),
('Academic Subjects', 7),
('Business & Finance', 8),
('Arts & Crafts', 9),
('Photography & Videography', 10),
('Writing & Editing', 11),
('Public Speaking', 12),
('DIY & Home Improvement', 13);


