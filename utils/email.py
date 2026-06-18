from flask import current_app
from flask_mail import Message
from extensions import mail


def send_otp_email(recipient_email: str, recipient_name: str, otp: str):
    """Send an OTP code to the user's email address."""
    subject = "Your SecureAuth Verification Code"
    body = f"""
Hello {recipient_name},

Your one-time verification code is:

    {otp}

This code expires in {current_app.config['OTP_EXPIRY_MINUTES']} minutes.

If you did not request this code, please ignore this email and consider 
changing your password immediately.

— The SecureAuth Team
"""
    msg = Message(subject=subject, recipients=[recipient_email], body=body)
    mail.send(msg)
