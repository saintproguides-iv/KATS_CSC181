CREATE TABLE public.user_profile (
    id integer NOT NULL,
    google_sub character varying(255) NOT NULL,
    name character varying(255),
    email character varying(255) NOT NULL,
    profile_pic text,
    cover_photo text,
    interests text,
    created_at timestamp without time zone DEFAULT CURRENT_TIMESTAMP,
    updated_at timestamp without time zone DEFAULT CURRENT_TIMESTAMP,
    bio_description text
    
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

ALTER TABLE public.user_profile
ADD COLUMN bio_description text;
