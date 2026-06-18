from flask import Blueprint, render_template, request, redirect, url_for, flash, current_app
from bson import ObjectId
from extensions import mongo
from decorators import admin_required
from utils.security import decode_jwt
from flask import session

admin_bp = Blueprint("admin", __name__)


def get_current_user():
    token = session.get("jwt_token")
    if not token:
        return None
    return decode_jwt(token, current_app.config["SECRET_KEY"])


@admin_bp.route("/dashboard")
@admin_required
def dashboard():
    users = list(mongo.db.users.find({}, {
        "password": 0, "otp": 0, "otp_created_at": 0
    }))
    # Convert ObjectId to string for template
    for u in users:
        u["_id"] = str(u["_id"])

    stats = {
        "total":   mongo.db.users.count_documents({}),
        "admins":  mongo.db.users.count_documents({"role": "admin"}),
        "locked":  mongo.db.users.count_documents({"is_locked": True}),
        "active":  mongo.db.users.count_documents({"is_locked": False}),
    }
    current_user = get_current_user()
    return render_template("admin/dashboard.html", users=users, stats=stats, current_user=current_user)


@admin_bp.route("/user/<user_id>/toggle-lock", methods=["POST"])
@admin_required
def toggle_lock(user_id):
    user = mongo.db.users.find_one({"_id": ObjectId(user_id)})
    if not user:
        flash("User not found.", "danger")
        return redirect(url_for("admin.dashboard"))

    current_user = get_current_user()
    if str(user["_id"]) == current_user.get("user_id"):
        flash("You cannot lock your own account.", "warning")
        return redirect(url_for("admin.dashboard"))

    new_status = not user.get("is_locked", False)
    mongo.db.users.update_one({"_id": ObjectId(user_id)}, {"$set": {
        "is_locked": new_status,
        "failed_attempts": 0 if not new_status else user.get("failed_attempts", 0)
    }})
    action = "locked" if new_status else "unlocked"
    flash(f"User '{user['username']}' has been {action}.", "success")
    return redirect(url_for("admin.dashboard"))


@admin_bp.route("/user/<user_id>/change-role", methods=["POST"])
@admin_required
def change_role(user_id):
    user = mongo.db.users.find_one({"_id": ObjectId(user_id)})
    if not user:
        flash("User not found.", "danger")
        return redirect(url_for("admin.dashboard"))

    current_user = get_current_user()
    if str(user["_id"]) == current_user.get("user_id"):
        flash("You cannot change your own role.", "warning")
        return redirect(url_for("admin.dashboard"))

    new_role = "admin" if user.get("role") == "user" else "user"
    mongo.db.users.update_one({"_id": ObjectId(user_id)}, {"$set": {"role": new_role}})
    flash(f"User '{user['username']}' is now a {new_role}.", "success")
    return redirect(url_for("admin.dashboard"))


@admin_bp.route("/user/<user_id>/delete", methods=["POST"])
@admin_required
def delete_user(user_id):
    user = mongo.db.users.find_one({"_id": ObjectId(user_id)})
    if not user:
        flash("User not found.", "danger")
        return redirect(url_for("admin.dashboard"))

    current_user = get_current_user()
    if str(user["_id"]) == current_user.get("user_id"):
        flash("You cannot delete your own account.", "warning")
        return redirect(url_for("admin.dashboard"))

    mongo.db.users.delete_one({"_id": ObjectId(user_id)})
    flash(f"User '{user['username']}' has been deleted.", "success")
    return redirect(url_for("admin.dashboard"))
