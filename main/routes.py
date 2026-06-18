from flask import Blueprint, render_template, redirect, url_for, session, current_app
from decorators import login_required
from utils.security import decode_jwt

main_bp = Blueprint("main", __name__)


def get_current_user():
    token = session.get("jwt_token")
    if not token:
        return None
    return decode_jwt(token, current_app.config["SECRET_KEY"])


@main_bp.route("/")
def index():
    current_user = get_current_user()
    return render_template("index.html", current_user=current_user)


@main_bp.route("/dashboard")
@login_required
def dashboard():
    current_user = get_current_user()
    if current_user and current_user.get("role") == "admin":
        return redirect(url_for("admin.dashboard"))
    return render_template("main/dashboard.html", current_user=current_user)
