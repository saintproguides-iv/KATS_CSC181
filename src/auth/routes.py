from flask import Blueprint, redirect, url_for, render_template, request, session, current_app, abort, flash
from google_auth_oauthlib.flow import Flow
import google.auth.transport.requests
import google.oauth2.id_token
import requests
from cachecontrol import CacheControl
from werkzeug.utils import secure_filename
import os
from src.models import db, UserProfile
from src import supabase
from supabase import create_client
from dotenv import load_dotenv

auth_bp = Blueprint("auth", __name__)

UPLOAD_FOLDER = os.path.join(os.path.dirname(__file__), "..", "static", "uploads")
os.makedirs(UPLOAD_FOLDER, exist_ok=True)


os.environ["OAUTHLIB_INSECURE_TRANSPORT"] = "1"

CLIENT_SECRETS_FILE = os.path.join(os.path.dirname(__file__), "client_secret.json")
SCOPES = [
    "openid",
    "https://www.googleapis.com/auth/userinfo.email",
    "https://www.googleapis.com/auth/userinfo.profile",
]


# ========== LOGIN PAGE ==========
@auth_bp.route("/login_page")
def login_page():
    """Show login page unless user is already fully logged in."""
    user_id = session.get("user_id")

    # If not logged in → show login.html
    if not user_id:
        return render_template("login.html")

    # If logged in → check if user exists in DB
    user = UserProfile.query.get(user_id)
    if not user:
        session.clear()
        return render_template("login.html")

    # If profile complete → go to dashboard
    if user.profile_pic and user.cover_photo and user.interests:
        return redirect(url_for("dashboard.dashboard_page"))

    # If not complete → show profile completion
    return redirect(url_for("auth.complete_profile"))



# ========== GOOGLE LOGIN FLOW ==========
@auth_bp.route("/login")
def login():
    flow = Flow.from_client_secrets_file(
        CLIENT_SECRETS_FILE,
        scopes=SCOPES,
        redirect_uri=url_for("auth.callback", _external=True)
    )

    authorization_url, state = flow.authorization_url(
        prompt="consent",
        access_type="offline",
        hd="g.msuiit.edu.ph"  # Restrict to IIT domain
    )

    session["oauth_state"] = state
    return redirect(authorization_url)



# ========== GOOGLE CALLBACK ==========
@auth_bp.route("/callback")
def callback():
    
    saved_state = session.get("oauth_state")
    req_state = request.args.get("state")
    if not saved_state or saved_state != req_state:
    
        abort(400, "OAuth state mismatch")

    flow = Flow.from_client_secrets_file(
        CLIENT_SECRETS_FILE,
        scopes=SCOPES,
        state=saved_state,
        redirect_uri=url_for("auth.callback", _external=True)
    )

    try:
        flow.fetch_token(authorization_response=request.url)
    except Exception:
        abort(400, "Failed to fetch token")

    credentials = flow.credentials
    token_request = google.auth.transport.requests.Request(session=CacheControl(requests.Session()))

    try:
        id_info = google.oauth2.id_token.verify_oauth2_token(
            id_token=credentials.id_token,
            request=token_request,
            audience=flow.client_config["client_id"]
        )
    except Exception:
        abort(400, "Failed to verify token")

    # ✅ Restrict login to IIT domain
    domain = id_info.get("hd")
    if domain != "g.msuiit.edu.ph":
        flash("Only institutional accounts (g.msuiit.edu.ph) are allowed.")
        return redirect(url_for("auth.login_page"))

    # Extract user data
    google_sub = id_info.get("sub")
    email = id_info.get("email")
    name = id_info.get("name")
    picture = id_info.get("picture")

    # ✅ Check if user exists in DB
    user = UserProfile.query.filter_by(google_sub=google_sub).first()
    if not user:
        user = UserProfile(
            google_sub=google_sub,
            name=name,
            email=email,
            profile_pic=picture
        )
        db.session.add(user)
        db.session.commit()

    # ✅ Store session safely
    session["user_id"] = user.id
    session["profile_complete"] = bool(user.interests and user.cover_photo and user.profile_pic)

    # Redirect based on profile completion
    if session["profile_complete"]:
        return redirect(url_for("dashboard.dashboard_page"))
    else:
        return redirect(url_for("auth.complete_profile"))

# ========== PROFILE SETUP PAGE ==========
@auth_bp.route("/complete_profile", methods=["GET", "POST"])
def complete_profile():
    """Page for completing user profile after Google login."""
    from src import supabase  # ✅ make sure this import is here
    SUPABASE_BUCKET = os.getenv("SUPABASE_BUCKET", "user_uploads")

    if "user_id" not in session:
        flash("Please log in first.")
        return redirect(url_for("auth.login_page"))

    user = UserProfile.query.get(session["user_id"])
    if not user:
        session.clear()
        flash("User not found.")
        return redirect(url_for("auth.login_page"))

    # ----- GET: Show the completion form -----
    if request.method == "GET":
        return render_template("logincompletion.html", user=user)

  
    # ----- POST: Handle form submission -----
  
    profile_pic_file = request.files.get("profile_picture")
    cover_photo_file = request.files.get("cover_photo")
    interests = request.form.getlist("interests")

    # Upload Profile Picture
    if profile_pic_file and profile_pic_file.filename:
        filename = secure_filename(profile_pic_file.filename)
        file_data = profile_pic_file.read()
        try:
            print(f"📤 Uploading profile picture '{filename}' to Supabase bucket '{SUPABASE_BUCKET}'...")
            response = supabase.storage.from_(SUPABASE_BUCKET).upload(filename, file_data)
            print(f"✅ Supabase upload response: {response}")
            public_url = supabase.storage.from_(SUPABASE_BUCKET).get_public_url(filename)
            print(f"🌐 Public URL for profile picture: {public_url}")
            user.profile_pic = public_url
        except Exception as e:
            current_app.logger.error(f"❌ Supabase profile pic upload failed: {e}")
            print(f"❌ Error uploading profile picture: {e}")
            flash("Failed to upload profile picture.")

    # Upload Cover Photo
    if cover_photo_file and cover_photo_file.filename:
        filename = secure_filename(cover_photo_file.filename)
        file_data = cover_photo_file.read()
        try:
            print(f"📤 Uploading cover photo '{filename}' to Supabase bucket '{SUPABASE_BUCKET}'...")
            response = supabase.storage.from_(SUPABASE_BUCKET).upload(filename, file_data)
            print(f"✅ Supabase upload response: {response}")
            public_url = supabase.storage.from_(SUPABASE_BUCKET).get_public_url(filename)
            print(f"🌐 Public URL for cover photo: {public_url}")
            user.cover_photo = public_url
        except Exception as e:
            current_app.logger.error(f"❌ Supabase cover upload failed: {e}")
            print(f"❌ Error uploading cover photo: {e}")
            flash("Failed to upload cover photo.")

    # Save Interests
    if interests:
        user.interests = ",".join(interests)
        print(f"🎯 Saved interests: {user.interests}")

    db.session.commit()
    print("✅ Profile data committed to database.")

    session["profile_complete"] = True

    flash("Profile setup complete!")
    return redirect(url_for("dashboard.dashboard_page"))



# ========== LOGOUT ==========
@auth_bp.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("auth.login_page"))
