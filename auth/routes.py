from flask import Blueprint, render_template, request, redirect, url_for, session, flash, current_app
from datetime import datetime, timezone
from extensions import mongo
from utils.security import hash_password, verify_password, generate_jwt, generate_otp, is_otp_expired
from utils.email import send_otp_email

auth_bp = Blueprint("auth", __name__)


# ─── REGISTER ────────────────────────────────────────────────────────────────

@auth_bp.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        username  = request.form.get("username", "").strip()
        email     = request.form.get("email", "").strip().lower()
        password  = request.form.get("password", "")
        confirm   = request.form.get("confirm_password", "")

        # Basic validation
        if not all([username, email, password, confirm]):
            flash("All fields are required.", "danger")
            return render_template("auth/register.html")

        if password != confirm:
            flash("Passwords do not match.", "danger")
            return render_template("auth/register.html")

        if len(password) < 8:
            flash("Password must be at least 8 characters.", "danger")
            return render_template("auth/register.html")

        # Check duplicates
        if mongo.db.users.find_one({"email": email}):
            flash("An account with that email already exists.", "danger")
            return render_template("auth/register.html")

        if mongo.db.users.find_one({"username": username}):
            flash("That username is already taken.", "danger")
            return render_template("auth/register.html")

        # Determine role: first user becomes admin
        role = "admin" if mongo.db.users.count_documents({}) == 0 else "user"

        # Hash and store
        hashed = hash_password(password)
        mongo.db.users.insert_one({
            "username":        username,
            "email":           email,
            "password":        hashed,
            "role":            role,
            "is_locked":       False,
            "failed_attempts": 0,
            "otp":             None,
            "otp_created_at":  None,
            "created_at":      datetime.now(timezone.utc),
        })

        flash("Account created! Please log in.", "success")
        return redirect(url_for("auth.login"))

    return render_template("auth/register.html")


# ─── LOGIN ────────────────────────────────────────────────────────────────────

@auth_bp.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        identifier = request.form.get("identifier", "").strip()
        password   = request.form.get("password", "")

        # Find user by email or username
        user = mongo.db.users.find_one({
            "$or": [{"email": identifier.lower()}, {"username": identifier}]
        })

        if not user:
            flash("Invalid credentials.", "danger")
            return render_template("auth/login.html")

        # Account lock check
        if user.get("is_locked"):
            flash("Your account is locked. Contact an administrator.", "danger")
            return render_template("auth/login.html")

        # Password verification
        if not verify_password(password, user["password"]):
            attempts = user.get("failed_attempts", 0) + 1
            update = {"failed_attempts": attempts}
            if attempts >= 5:
                update["is_locked"] = True
                flash("Too many failed attempts. Your account has been locked.", "danger")
            else:
                flash(f"Invalid credentials. {5 - attempts} attempt(s) remaining.", "danger")
            mongo.db.users.update_one({"_id": user["_id"]}, {"$set": update})
            return render_template("auth/login.html")

        # Reset failed attempts on successful password
        mongo.db.users.update_one({"_id": user["_id"]}, {"$set": {"failed_attempts": 0}})

        # Generate & send OTP
        otp = generate_otp()
        mongo.db.users.update_one({"_id": user["_id"]}, {"$set": {
            "otp":            otp,
            "otp_created_at": datetime.now(timezone.utc),
        }})

        try:
            send_otp_email(user["email"], user["username"], otp)
        except Exception as e:
            current_app.logger.error(f"Mail error: {e}")
            flash("Could not send OTP email. Check mail configuration.", "danger")
            return render_template("auth/login.html")

        # Store email in session temporarily for OTP step
        session["pending_email"] = user["email"]
        flash("A 6-digit code has been sent to your email.", "info")
        return redirect(url_for("auth.verify_otp"))

    return render_template("auth/login.html")


# ─── VERIFY OTP ───────────────────────────────────────────────────────────────

@auth_bp.route("/verify-otp", methods=["GET", "POST"])
def verify_otp():
    pending_email = session.get("pending_email")
    if not pending_email:
        return redirect(url_for("auth.login"))

    if request.method == "POST":
        entered_otp = request.form.get("otp", "").strip()
        user = mongo.db.users.find_one({"email": pending_email})

        if not user or not user.get("otp"):
            flash("OTP session expired. Please log in again.", "danger")
            return redirect(url_for("auth.login"))

        # Expiry check
        if is_otp_expired(user["otp_created_at"], current_app.config["OTP_EXPIRY_MINUTES"]):
            mongo.db.users.update_one({"_id": user["_id"]}, {"$set": {"otp": None, "otp_created_at": None}})
            flash("OTP has expired. Please log in again.", "danger")
            session.pop("pending_email", None)
            return redirect(url_for("auth.login"))

        # OTP match
        if entered_otp != user["otp"]:
            flash("Incorrect OTP. Please try again.", "danger")
            return render_template("auth/verify_otp.html")

        # Clear OTP
        mongo.db.users.update_one({"_id": user["_id"]}, {"$set": {"otp": None, "otp_created_at": None}})
        session.pop("pending_email", None)

        # Issue JWT and store in session
        token = generate_jwt(
            {"user_id": str(user["_id"]), "username": user["username"], "role": user["role"]},
            current_app.config["SECRET_KEY"]
        )
        session["jwt_token"] = token
        flash(f"Welcome back, {user['username']}!", "success")

        if user["role"] == "admin":
            return redirect(url_for("admin.dashboard"))
        return redirect(url_for("main.dashboard"))

    return render_template("auth/verify_otp.html")


# ─── LOGOUT ───────────────────────────────────────────────────────────────────

@auth_bp.route("/logout")
def logout():
    session.clear()
    flash("You have been logged out.", "info")
    return redirect(url_for("auth.login"))
