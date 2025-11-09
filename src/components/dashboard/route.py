from flask import Blueprint, render_template, session, redirect, url_for, render_template 

dashboard_bp = Blueprint(
    'dashboard', 
    __name__,
    template_folder='../../templates' 
)

@dashboard_bp.route('/')
def dashboard_page():
    """Main dashboard view — only accessible after login and profile completion."""
    
    # 1️⃣ Check if the user is logged in
    if "user" not in session:
        return redirect(url_for("auth.login_page"))
    
    # 2️⃣ Check if profile is complete
    if not session.get("profile_complete"):
        return redirect(url_for("auth.complete_profile"))

    # 3️⃣ Get current user info from session
    user = session["user"]
    current_user_name = user.get("name", "User")
    user_picture = user.get("picture", None)

    # 4️⃣ Render dashboard with dynamic data
    return render_template(
        'dashboard.html',
        username=current_user_name,
        picture=user_picture,
        active_page='dashboard'
    )
