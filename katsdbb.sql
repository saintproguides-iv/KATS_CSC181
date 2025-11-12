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

INSERT INTO public.user_profile
(id, google_sub, name, email, profile_pic, cover_photo, interests, created_at, updated_at, bio_description)
VALUES
(
  15,
  '111965736055998248694',
  'MARCUS MIGUEL CUATON',
  'marcusmiguel.cuaton@g.msuiit.edu.ph',
  'https://oigqnhdhwbhaufinzxic.supabase.co/storage/v1/object/public/uploads/ProfileReviews.png',
  'https://oigqnhdhwbhaufinzxic.supabase.co/storage/v1/object/public/uploads/cover_15_Log-in_Completion.png',
  'Programming,Arts,Music',
  '2025-11-12 09:26:39.607854',
  '2025-11-12 09:26:39.607854',
  'adwasdaw'
);


