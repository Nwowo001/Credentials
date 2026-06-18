from functools import wraps
from flask import request, redirect, url_for, session, flash, current_app
from utils.security import decode_jwt


def login_required(f):
    """Decorator: ensures the user is logged in via a valid JWT session cookie."""
    @wraps(f)
    def decorated(*args, **kwargs):
        token = session.get("jwt_token")
        if not token:
            flash("Please log in to access this page.", "warning")
            return redirect(url_for("auth.login"))
        payload = decode_jwt(token, current_app.config["SECRET_KEY"])
        if not payload:
            session.clear()
            flash("Your session has expired. Please log in again.", "warning")
            return redirect(url_for("auth.login"))
        request.user = payload
        return f(*args, **kwargs)
    return decorated


def admin_required(f):
    """Decorator: ensures the user is logged in AND has the 'admin' role."""
    @wraps(f)
    def decorated(*args, **kwargs):
        token = session.get("jwt_token")
        if not token:
            flash("Please log in to access this page.", "warning")
            return redirect(url_for("auth.login"))
        payload = decode_jwt(token, current_app.config["SECRET_KEY"])
        if not payload:
            session.clear()
            flash("Your session has expired. Please log in again.", "warning")
            return redirect(url_for("auth.login"))
        if payload.get("role") != "admin":
            flash("You do not have permission to access this page.", "danger")
            return redirect(url_for("main.dashboard"))
        request.user = payload
        return f(*args, **kwargs)
    return decorated
