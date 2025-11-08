from flask import Blueprint, redirect, url_for, render_template, request, session, current_app, abort, flash
from google_auth_oauthlib.flow import Flow
import google.auth.transport.requests
import google.oauth2.id_token
import requests
from cachecontrol import CacheControl 
import os

main_bp = Blueprint('main', __name__)
auth_bp = Blueprint("auth", __name__)

# Allow insecure transport for local dev only:
os.environ["OAUTHLIB_INSECURE_TRANSPORT"] = "1"

CLIENT_SECRETS_FILE = os.path.join(os.path.dirname(__file__), "client_secret.json")
SCOPES = [
    "openid",
    "https://www.googleapis.com/auth/userinfo.email",
    "https://www.googleapis.com/auth/userinfo.profile",
]

# Auth routes (Google OAuth)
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
    # Redirect to the main index (use correct blueprint.endpoint)
    return redirect(url_for("dashboard.dashboard_page"))

@auth_bp.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("dashboard.dashboard_page"))
