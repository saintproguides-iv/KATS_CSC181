CREATE TABLE public.user_profile (
    id integer NOT NULL,
    google_sub character varying(255) NOT NULL,
    name character varying(255),
    email character varying(255) NOT NULL,
    profile_pic text,
    cover_photo text,
    interests text,
    bio_description text,
    created_at timestamp without time zone DEFAULT CURRENT_TIMESTAMP,
    updated_at timestamp without time zone DEFAULT CURRENT_TIMESTAMP,
    
);