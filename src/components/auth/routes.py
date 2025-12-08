from flask import Blueprint, redirect, url_for, render_template, request, session, current_app, abort, flash
from google_auth_oauthlib.flow import Flow
import google.auth.transport.requests
import google.oauth2.id_token
import requests
from cachecontrol import CacheControl
from werkzeug.utils import secure_filename
import os
import psycopg2
from psycopg2.extras import RealDictCursor
from supabase import create_client
from dotenv import load_dotenv


#load .env variables
load_dotenv()

auth_bp = Blueprint("auth", __name__)

    # Supabase
SUPABASE_URL = os.getenv("SUPABASE_URL")
SUPABASE_KEY = os.getenv("SUPABASE_KEY")
SUPABASE_BUCKET = os.getenv("SUPABASE_BUCKET", "uploads")

supabase = create_client(SUPABASE_URL, SUPABASE_KEY)

UPLOAD_FOLDER = os.path.join(os.path.dirname(__file__), "..", "static", "uploads")
os.makedirs(UPLOAD_FOLDER, exist_ok=True)


os.environ["OAUTHLIB_INSECURE_TRANSPORT"] = "1"

CLIENT_SECRETS_FILE = os.path.join(os.path.dirname(__file__), "client_secret.json")
SCOPES = [
    "openid",
    "https://www.googleapis.com/auth/userinfo.email",
    "https://www.googleapis.com/auth/userinfo.profile",
]

#POSTGRESQL CONNECTION
def get_db_connection():
    conn = psycopg2.connect(
        dbname=os.getenv("DB_NAME"),
        user=os.getenv("DB_USER"),
        password=os.getenv("DB_PASSWORD"),
        host=os.getenv("DB_HOST"),
        port=os.getenv("DB_PORT")
)
    
    return conn

# ========== LOGIN PAGE ==========
@auth_bp.route("/login_page")
def login_page():
    """Show login page unless user is already fully logged in."""
    user_id = session.get("user_id")

    conn = get_db_connection()
    cur = conn.cursor(cursor_factory=RealDictCursor)
    cur.execute("SELECT * FROM user_profile WHERE id = %s;", (user_id,))
    user = cur.fetchone()
    cur.close()
    conn.close()

    #if not logged in -> landingpage directly for login
    if not user:
        session.clear()
        return render_template("landingpage.html")

    #if prereq done then dashboard or go to complete_profile
    if user["profile_pic"] and user["cover_photo"] and user["interests"]:
        return redirect(url_for("dashboard.dashboard_page"))
    else:
        return redirect(url_for("auth.complete_profile"))


#  GOOGLE LOGIN FLOW 
@auth_bp.route("/login")
def login():
    flow = Flow.from_client_secrets_file(
        os.path.join(os.path.dirname(__file__), "client_secret.json"),
        scopes=[
            "openid",
            "https://www.googleapis.com/auth/userinfo.email",
            "https://www.googleapis.com/auth/userinfo.profile",
        ],
        redirect_uri=url_for("auth.callback", _external=True),
    )

    authorization_url, state = flow.authorization_url(
        prompt="consent",
        access_type="offline",
        hd="g.msuiit.edu.ph",  # Restrict to IIT domain
    )

    session["oauth_state"] = state
    return redirect(authorization_url)

#fix that random Token verification error: Token used too early with a 30 second grace period
def validate_id_token(auth_token):
    try:
        request_adapter = google.auth.transport.requests.Request()
        idinfo = google.oauth2.id_token.verify_oauth2_token(
            auth_token,
            request_adapter,
            clock_skew_in_seconds= 30
        )
        return idinfo

    except Exception as e:
        print("Token validation error:", e)
        return None


# GOOGLE CALLBACK
@auth_bp.route("/callback")
def callback():
    saved_state = session.get("oauth_state")
    req_state = request.args.get("state")
    if not saved_state or saved_state != req_state:
        abort(400, "OAuth state mismatch")

    flow = Flow.from_client_secrets_file(
        os.path.join(os.path.dirname(__file__), "client_secret.json"),
        scopes=[
            "openid",
            "https://www.googleapis.com/auth/userinfo.email",
            "https://www.googleapis.com/auth/userinfo.profile",
        ],
        state=saved_state,
        redirect_uri=url_for("auth.callback", _external=True),
    )

    try:
        flow.fetch_token(authorization_response=request.url)
    except Exception:
        abort(400, "Failed to fetch token")

    credentials = flow.credentials
    token_request = google.auth.transport.requests.Request()

    try:
        id_info = google.oauth2.id_token.verify_oauth2_token(
        id_token=credentials.id_token,
        request=token_request,
        audience=flow.client_config["client_id"]
    )
    except ValueError as e:
        print("Token verification error:", str(e))
        print("ID Token:", credentials.id_token)
        print("Audience:", flow.client_config["client_id"])
        print("Redirect URI:", url_for("auth.callback", _external=True))
        abort(400, "Failed to verify token")

    # Restrict login to msuiit emails
    domain = id_info.get("hd")
    if domain != "g.msuiit.edu.ph":
        if current_app.config.get("ENV") == "development":
            # allow test login
            print("DEV MODE: Bypassing domain restriction.")
        else:
            flash("Only institutional accounts (g.msuiit.edu.ph) are allowed.")
            return redirect(url_for("auth.login_page"))

    google_sub = id_info.get("sub")
    email = id_info.get("email")
    name = id_info.get("name")
    picture = id_info.get("picture")

    conn = get_db_connection()
    cur = conn.cursor(cursor_factory=RealDictCursor)
    # Check if user already exists
    cur.execute("SELECT * FROM user_profile WHERE google_sub = %s;", (google_sub,))
    user = cur.fetchone()

    # If new user, insert with Google profile pic URL
    if not user:
        # Insert user record
        cur.execute("""
            INSERT INTO user_profile (google_sub, name, email, profile_pic)
            VALUES (%s, %s, %s, %s)
            RETURNING id;
        """, (google_sub, name, email, picture))
        user = cur.fetchone()
        conn.commit()

    else:
        # --- Existing user: use stored profile_pic, don't reupload ---
        profile_pic_url = user.get("profile_pic") or picture
        print(f"Existing user {email} logged in — using stored profile pic.")

    session["user_id"] = user["id"]
    session["user_name"] = user.get("name")
    session["user_email"] = user.get("email")
    session["profile_pic"] = user.get("profile_pic")
    session["cover_photo"] = user.get("cover_photo")
    session["interests"] = user.get("interests")
    session["bio_description"] = user.get("bio_description")

    # Check profile completion (using existing user data, no need to query again)
    session["profile_complete"] = bool(user.get("interests") and user.get("cover_photo") and user.get("profile_pic") and user.get("bio_description"))
    
    cur.close()
    conn.close()

    if session["profile_complete"]:
        return redirect(url_for("dashboard.dashboard_page"))
    else:
        return redirect(url_for("auth.complete_profile"))

# PROFILE SETUP PAGE
@auth_bp.route("/complete_profile", methods=["GET", "POST"])
def complete_profile():
    if "user_id" not in session:
        flash("Please log in first.")
        return redirect(url_for("auth.login_page"))

    conn = get_db_connection()
    cur = conn.cursor(cursor_factory=RealDictCursor)

    cur.execute("SELECT * FROM user_profile WHERE id = %s;", (session["user_id"],))
    user = cur.fetchone()

    if not user:
        session.clear()
        flash("User not found.")
        cur.close()
        conn.close()
        return redirect(url_for("auth.login_page"))

    if request.method == "GET":
        cur.close()
        conn.close()
        return render_template("logincompletion.html", user=user)

    # Handle form submission
    profile_pic_file = request.files.get("profile_picture")
    cover_photo_file = request.files.get("cover_photo")
    interests = request.form.getlist("interests")
    bio_description = request.form.get("bio_description")

    profile_pic_url = user["profile_pic"]
    cover_photo_url = user["cover_photo"]

    # Upload Profile Picture to Supabase
    if profile_pic_file and profile_pic_file.filename:
        filename = secure_filename(profile_pic_file.filename)
        # Get file extension and validate it's an image
        file_ext = os.path.splitext(filename)[1].lower() or '.png'
        ext_without_dot = file_ext[1:] if file_ext.startswith('.') else file_ext
        # Normalize jpeg to jpg for content-type
        if ext_without_dot == 'jpeg':
            ext_without_dot = 'jpg'
        
        # Validate file type - only allow image files
        allowed_extensions = ['jpg', 'jpeg', 'png']
        if ext_without_dot not in allowed_extensions:
            flash("Invalid file type. Only image files (JPG, JPEG, PNG) are allowed.")
            cur.close()
            conn.close()
            return redirect(url_for("auth.complete_profile"))
        
        content_type = f"image/{ext_without_dot}"
        unique_filename = f"profile_{session['user_id']}_{filename}"
        file_data = profile_pic_file.read()
        try:
            print(f"Uploading profile picture '{unique_filename}' to Supabase...")
            supabase.storage.from_(SUPABASE_BUCKET).upload(
                unique_filename,
                file_data,
                file_options={"content-type": content_type, "upsert": "true"}
            )
            profile_pic_url = supabase.storage.from_(SUPABASE_BUCKET).get_public_url(unique_filename)
            print(f"Uploaded profile pic URL: {profile_pic_url}")
        except Exception as e:
            print(f"Error uploading profile picture: {e}")
            flash("Failed to upload profile picture.")
    
    # Upload Cover Photo to Supabase
    if cover_photo_file and cover_photo_file.filename:
        filename = secure_filename(cover_photo_file.filename)
        # Get file extension and validate it's an image
        file_ext = os.path.splitext(filename)[1].lower() or '.png'
        ext_without_dot = file_ext[1:] if file_ext.startswith('.') else file_ext
        # Normalize jpeg to jpg for content-type
        if ext_without_dot == 'jpeg':
            ext_without_dot = 'jpg'
        
        # Validate file type - only allow image files
        allowed_extensions = ['jpg', 'jpeg', 'png']
        if ext_without_dot not in allowed_extensions:
            flash("Invalid file type. Only image files (JPG, JPEG, PNG) are allowed.")
            cur.close()
            conn.close()
            return redirect(url_for("auth.complete_profile"))
        
        content_type = f"image/{ext_without_dot}"
        unique_filename = f"cover_{session['user_id']}_{filename}"
        file_data = cover_photo_file.read()

        try:
            print(f"Uploading cover photo '{unique_filename}' to Supabase...")
            supabase.storage.from_(SUPABASE_BUCKET).upload(
                unique_filename,
                file_data,
                file_options={"content-type": content_type, "upsert": "true"}
            )
            cover_photo_url = supabase.storage.from_(SUPABASE_BUCKET).get_public_url(unique_filename)
            print(f"Uploaded cover photo URL: {cover_photo_url}")
        except Exception as e:
            print(f"Error uploading cover photo: {e}")
            flash("Failed to upload cover photo.")

    # Update user profile
    try:
        cur.execute("""
            UPDATE user_profile
            SET profile_pic = %s, cover_photo = %s, interests = %s, bio_description = %s
            WHERE id = %s;
        """, (profile_pic_url, cover_photo_url, ", ".join(interests) if interests else None, bio_description, session["user_id"]))
        
        if cur.rowcount == 0:
            flash("Failed to update profile. User not found.")
            cur.close()
            conn.close()
            return redirect(url_for("auth.complete_profile"))
        
        conn.commit()
        print(f"Successfully updated profile for user {session['user_id']}")
    except Exception as e:
        conn.rollback()
        print(f"Error updating user profile: {e}")
        flash("Failed to update profile. Please try again.")
        cur.close()
        conn.close()
        return redirect(url_for("auth.complete_profile"))

    cur.close()
    conn.close()

    session["profile_complete"] = True
    flash("Profile setup complete!")
    return redirect(url_for("dashboard.dashboard_page"))

@auth_bp.route("/whoami")
def whoami():
    if "user_id" not in session:
        return "No user is logged in."

    return {
        "user_id": session["user_id"],
        "user_name": session.get("user_name"),
        "user_email": session.get("user_email"),
        "profile_pic": session.get("profile_pic"),
        "cover_photo": session.get("cover_photo"),
        "interests": session.get("interests"),
        "bio_description": session.get("bio_description"),
    }


@auth_bp.route("/logout")
def logout():
    # Clear Flask session
    session.clear()

    # Render a simple template that triggers Google logout via JS
    return render_template("logout.html")

# --------------------READ ME FIRST!!!!----------------------------------------------
#------------------------------------------------------------------------------------   
# NOTE THAT WE MUST DECIDE FIRST WHETHER TO KEEP THIS ROUTE OR NOT!!!----------------
# THIS IS A DEVELOPMENT ONLY ROUTE TO SIMULATE LOGINS FOR TESTING MULTIPLE ACCOUNTS--
#------------------------------------------------------------------------------------
#------------------------------------------------------------------------------------

@auth_bp.route("/dev_login/<int:user_id>")
def dev_login(user_id):
    """
    DEVELOPMENT LOGIN ROUTE
    -----------------------
    This route allows you to manually log in as any user in the database
    by their `user_id` without going through Google OAuth. 
    We will use this for testing multiple accounts during development.

    First, make sure to store a dummy user in the database with the desired `user_id`.
    
    INSERT INTO public.user_profile 
    (google_sub, name, email, profile_pic, cover_photo, interests, bio_description) 
        VALUES 
            ('TEST_SUB_USER_X', 
            'Test User X', 
            'test.user.x@g.msuiit.edu.ph', 
            'http://test/pic.jpg',
            'http://test/cover.jpg',
            'Coding, Art, Cooking',
            'Test account for internal swap verification.',
            )
        RETURNING id, name; use this to get the user_id.

    USAGE:
    1. Make sure your Flask app is running in development mode:
        pipenv shell
        set FLASK_ENV=development      # Windows CMD or
        $env:FLASK_ENV="development"   # Windows PowerShell

    2. Run your app:
        flask run

    3. Access this route in your browser:
        http://127.0.0.1:5000/auth/dev_login/<user_id>
       Example: http://127.0.0.1:5000/auth/dev_login/22

    NOTES:
    - This simulates a real login by creating a session like Google login.
    """

    # --- Connect to the database and fetch the user by ID
    conn = get_db_connection()
    cur = conn.cursor(cursor_factory=RealDictCursor)
    cur.execute("SELECT * FROM user_profile WHERE id = %s;", (user_id,))
    user = cur.fetchone()
    cur.close()
    conn.close()

    if not user:
        return "User not found.", 404

    # --- Manually create session to mimic Google login
    session["user_id"] = user["id"]
    session["user_name"] = user.get("name")
    session["user_email"] = user.get("email")
    session["profile_pic"] = user.get("profile_pic")
    session["cover_photo"] = user.get("cover_photo")
    session["interests"] = user.get("interests")
    session["bio_description"] = user.get("bio_description")

    # --- Determine if the user's profile is complete
    session["profile_complete"] = bool(
        user.get("interests")
        and user.get("cover_photo")
        and user.get("profile_pic")
        and user.get("bio_description")
    )

    return redirect(url_for("dashboard.dashboard_page"))

# -----------------------------------------------------------------------------------
#------------------------------------------------------------------------------------
# NOTE THAT WE MUST DECIDE FIRST WHETHER TO KEEP THIS ROUTE OR NOT!!!----------------
# THIS IS A DEVELOPMENT ONLY ROUTE TO SIMULATE LOGINS FOR TESTING MULTIPLE ACCOUNTS--
#------------------------------------------------------------------------------------
#------------------------------------------------------------------------------------
