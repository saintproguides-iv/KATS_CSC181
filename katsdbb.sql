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
  FOREIGN KEY (poster_id) REFERENCES user_profiles(id)
  FOREIGN KEY (post_categ_id) REFERENCES categories(id)

  
)
CREATE table categories(
categories VARCHAR(256),
id SERIAL PRIMARY KEY )

CREATE table interests(
name VARCHAR(256)
)

INSERT INTO interests(name)
VALUES ('Programming','Arts','Music','Fitness','Cooking','Photography','Public Speaking','Business','Instruments','Creatives','Tutor')