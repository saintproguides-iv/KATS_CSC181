from flask import Blueprint, redirect, url_for, render_template, request, session, current_app, abort, flash
from google_auth_oauthlib.flow import Flow
import google.auth.transport.requests
import google.oauth2.id_token
import requests
from cachecontrol import CacheControl 
from werkzeug.utils import secure_filename
import os
from src.models import db, UserProfile

main_bp = Blueprint('main', __name__)
auth_bp = Blueprint("auth", __name__)

UPLOAD_FOLDER = os.path.join(os.path.dirname(__file__), '..', 'static', 'uploads')
os.makedirs(UPLOAD_FOLDER, exist_ok=True)

# Allow insecure transport for local dev only:
os.environ["OAUTHLIB_INSECURE_TRANSPORT"] = "1"

CLIENT_SECRETS_FILE = os.path.join(os.path.dirname(__file__), "client_secret.json")
SCOPES = [
    "openid",
    "https://www.googleapis.com/auth/userinfo.email",
    "https://www.googleapis.com/auth/userinfo.profile",
]

# Auth routes (Google OAuth)
@auth_bp.route("/login_page")
def login_page():
    # If user already logged in, go straight to dashboard
    if "user" in session:
        return redirect(url_for("dashboard.dashboard_page"))
    return render_template("login.html")

@auth_bp.route("/login")
def login():
    flow = Flow.from_client_secrets_file(
        CLIENT_SECRETS_FILE,
        scopes=SCOPES,
        redirect_uri=url_for("auth.callback", _external=True)
    )
    authorization_url, state = flow.authorization_url(prompt="consent", access_type="offline")
    session["oauth_state"] = state
    return redirect(authorization_url)

@auth_bp.route("/callback")
def callback():
    # Basic state check
    saved_state = session.get("oauth_state")
    req_state = request.args.get("state")
    if not saved_state or saved_state != req_state:
        # state mismatch -> possible CSRF
        abort(400, "OAuth state mismatch")

    flow = Flow.from_client_secrets_file(
        CLIENT_SECRETS_FILE,
        scopes=SCOPES,
        state=saved_state,
        redirect_uri=url_for("auth.callback", _external=True)
    )

    try:
        flow.fetch_token(authorization_response=request.url)
    except Exception as e:
        current_app.logger.exception("Error fetching token")
        abort(400, "Failed to fetch token")

    credentials = flow.credentials

    # Create a requests session and wrap it with cachecontrol (recommended by Google)
    request_session = requests.Session()
    cached_session = CacheControl(request_session)
    token_request = google.auth.transport.requests.Request(session=cached_session)

    try:
        id_info = google.oauth2.id_token.verify_oauth2_token(
            id_token=credentials.id_token,
            request=token_request,
            audience=flow.client_config.get("client_id")
        )
    except Exception as e:
        current_app.logger.exception("id_token verification failed")
        abort(400, "Failed to verify token")

    # Save user info in session
    session["user"] = {
        "name": id_info.get("name"),
        "email": id_info.get("email"),
        "picture": id_info.get("picture"),
        "sub": id_info.get("sub"),
    }
    print("✅ User logged in:", session["user"])  # Debug
    # Check if this user has a completed profile (for now, mock check)
    if not session.get("profile_complete"):
        return redirect(url_for("auth.complete_profile"))

    return redirect(url_for("dashboard.dashboard_page"))


# Prereqs for User Profile
@auth_bp.route("/complete_profile", methods=["GET"])
def complete_profile():
    """Show the Complete Profile page after Google login."""
    # If user not logged in via Google, redirect back to login
    if "user" not in session:
        flash("Please log in first.")
        return redirect(url_for("auth.login_page"))

    # If already has profile completed, skip to dashboard
    if session.get("profile_complete"):
        return redirect(url_for("dashboard.dashboard_page"))

    return render_template("logincompletion.html", user=session.get("user"))

@auth_bp.route("/save_profile", methods=["POST"])

def save_profile():
    """Handles profile completion form submission."""
    if "user" not in session:
        abort(403)

    user_info = session["user"]
    google_sub = user_info["sub"]
    name = user_info["name"]
    email = user_info["email"]

    # Get form data
    interests = request.form.getlist("interests")

    # Handle file uploads
    upload_folder = os.path.join(current_app.root_path, "static", "uploads")
    os.makedirs(upload_folder, exist_ok=True)

    profile_pic_file = request.files.get("profile_picture")
    cover_photo_file = request.files.get("cover_photo")

    profile_pic_path = None
    cover_photo_path = None

    if profile_pic_file and profile_pic_file.filename:
        filename = secure_filename(profile_pic_file.filename)
        profile_pic_path = os.path.join(upload_folder, filename)
        profile_pic_file.save(profile_pic_path)
        # store relative path
        profile_pic_path = f"uploads/{filename}"

    if cover_photo_file and cover_photo_file.filename:
        filename = secure_filename(cover_photo_file.filename)
        cover_photo_path = os.path.join(upload_folder, filename)
        cover_photo_file.save(cover_photo_path)
        cover_photo_path = f"uploads/{filename}"

    # Save to database
    existing_user = UserProfile.query.filter_by(google_sub=google_sub).first()
    if existing_user:
        existing_user.profile_pic = profile_pic_path
        existing_user.cover_photo = cover_photo_path
        existing_user.interests = ",".join(interests)
    else:
        new_user = UserProfile(
            google_sub=google_sub,
            name=name,
            email=email,
            profile_pic=profile_pic_path,
            cover_photo=cover_photo_path,
            interests = ",".join(interests)
        )
        db.session.add(new_user)

    db.session.commit()

    session["profile_complete"] = True
    flash("Profile setup complete!")
    return redirect(url_for("dashboard.dashboard_page"))


@auth_bp.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("auth.login_page"))
