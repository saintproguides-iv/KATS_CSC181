import os
import psycopg2
from dotenv import load_dotenv
from supabase import create_client, Client

load_dotenv() 

SECRET_KEY = os.getenv("SECRET_KEY", "default_secret_key_fallback")

DB_HOST = os.getenv("DB_HOST", "localhost")
DB_PORT = os.getenv("DB_PORT", "5432")
DB_NAME = os.getenv("DB_NAME")
DB_USER = os.getenv("DB_USER")
DB_PASSWORD = os.getenv("DB_PASSWORD")

def get_db_connection():
    """
    Establishes and returns a new psycopg2 database connection.
    Must be called within a try/finally block to ensure connection closure.
    """
    if not all([DB_NAME, DB_USER, DB_PASSWORD, DB_HOST, DB_PORT]):
        raise ValueError("Missing PostgreSQL database credentials in environment variables.")
        
    return psycopg2.connect(
        database=DB_NAME,
        user=DB_USER,
        password=DB_PASSWORD,
        host=DB_HOST, 
        port=DB_PORT
    )

# Supabase Configuration
SUPABASE_URL: str = os.getenv("SUPABASE_URL")
SUPABASE_KEY: str = os.getenv("SUPABASE_KEY") 
STORAGE_BUCKET = os.getenv("SUPABASE_BUCKET", 'uploads') # Uses your default 'uploads'

# Initialize the global Supabase client object
supabase: Client = None
SUPABASE_BASE_URL: str = None

if SUPABASE_URL and SUPABASE_KEY:
    try:
        supabase = create_client(SUPABASE_URL, SUPABASE_KEY)
        print("Supabase client initialized successfully for storage.")
        
        SUPABASE_BASE_URL = f"{SUPABASE_URL}/storage/v1/object/public/{STORAGE_BUCKET}/"

    except Exception as e:
        print(f"Failed to initialize Supabase client: {e}")