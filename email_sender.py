"""
email_sender.py — Sends emails via Gmail SMTP using App Password.

HOW TO SET UP GMAIL APP PASSWORD:
1. Go to myaccount.google.com
2. Security → 2-Step Verification (must be ON)
3. Security → App Passwords
4. Select "Mail" + "Windows Computer" → Generate
5. Copy the 16-character password into config.py GMAIL_APP_PASSWORD

NEVER use your real Gmail password here.
"""

import smtplib
import logging
import os
import time
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from email.mime.base import MIMEBase
from email import encoders
from datetime import datetime
from config import GMAIL_ADDRESS, GMAIL_APP_PASSWORD, DRY_RUN, DELAY_BETWEEN_EMAILS, EMAILS_DIR

logger = logging.getLogger(__name__)

SMTP_HOST = "smtp.gmail.com"
SMTP_PORT = 587


def _build_message(
    to_email:   str,
    subject:    str,
    body:       str,
    from_name:  str = "",
    reply_to:   str = "",
    attachment_path: str = None,
) -> MIMEMultipart:
    """Build a MIME email message."""
    msg = MIMEMultipart("alternative")
    msg["From"]    = f"{from_name} <{GMAIL_ADDRESS}>" if from_name else GMAIL_ADDRESS
    msg["To"]      = to_email
    msg["Subject"] = subject
    if reply_to:
        msg["Reply-To"] = reply_to

    # Plain text version
    msg.attach(MIMEText(body, "plain", "utf-8"))

    # Optional HTML version (same content, nicer rendering)
    html_body = body.replace("\n", "<br>")
    html = f"""<html><body style="font-family: Arial, sans-serif; font-size: 14px; 
    line-height: 1.6; color: #333; max-width: 600px;">
    {html_body}</body></html>"""
    msg.attach(MIMEText(html, "html", "utf-8"))

    # Optional attachment (e.g., resume)
    if attachment_path and os.path.exists(attachment_path):
        with open(attachment_path, "rb") as f:
            part = MIMEBase("application", "octet-stream")
            part.set_payload(f.read())
        encoders.encode_base64(part)
        filename = os.path.basename(attachment_path)
        part.add_header("Content-Disposition", f"attachment; filename={filename}")
        msg.attach(part)

    return msg


def save_email_draft(to_email: str, subject: str, body: str, job_id: str):
    """Save email to disk (used in dry-run mode)."""
    os.makedirs(EMAILS_DIR, exist_ok=True)
    safe_name = job_id[:12] + "_" + to_email.split("@")[0]
    path = os.path.join(EMAILS_DIR, f"{safe_name}.txt")
    with open(path, "w", encoding="utf-8") as f:
        f.write(f"TO: {to_email}\n")
        f.write(f"SUBJECT: {subject}\n")
        f.write(f"DATE: {datetime.now().isoformat()}\n")
        f.write("-" * 60 + "\n")
        f.write(body)
    logger.info("[DRY RUN] Email saved to %s", path)
    return path


def send_email(
    to_email:  str,
    subject:   str,
    body:      str,
    job_id:    str = "",
    from_name: str = "",
    attachment_path: str = None,
) -> bool:
    """
    Send an email via Gmail SMTP.

    Args:
        to_email:        Recipient email address
        subject:         Email subject line
        body:            Plain text email body
        job_id:          For logging/tracking
        from_name:       Display name (e.g., "John Doe")
        attachment_path: Optional path to resume PDF

    Returns:
        True if sent (or saved in dry-run), False on failure.
    """
    if DRY_RUN:
        logger.info("[DRY RUN] Would send to %s | %s", to_email, subject)
        save_email_draft(to_email, subject, body, job_id or "draft")
        return True  # Treat as success in dry-run

    msg = _build_message(to_email, subject, body, from_name, GMAIL_ADDRESS, attachment_path)

    try:
        with smtplib.SMTP(SMTP_HOST, SMTP_PORT, timeout=30) as server:
            server.ehlo()
            server.starttls()
            server.login(GMAIL_ADDRESS, GMAIL_APP_PASSWORD)
            server.sendmail(GMAIL_ADDRESS, to_email, msg.as_string())
        logger.info("Sent to %s | Subject: %s", to_email, subject[:50])
        time.sleep(DELAY_BETWEEN_EMAILS)  # avoid spam triggers
        return True
    except smtplib.SMTPAuthenticationError:
        logger.error(
            "Gmail auth failed! Make sure you're using an App Password, not your real password. "
            "Guide: myaccount.google.com -> Security -> App Passwords"
        )
        return False
    except smtplib.SMTPRecipientsRefused:
        logger.warning("Recipient refused: %s (invalid email?)", to_email)
        return False
    except smtplib.SMTPException as e:
        logger.error("SMTP error for %s: %s", to_email, e)
        return False
    except Exception as e:
        logger.error("Unexpected send error for %s: %s", to_email, e)
        return False


def test_connection() -> bool:
    """Verify Gmail SMTP credentials work (before running the full agent)."""
    logger.info("Testing Gmail connection...")
    try:
        with smtplib.SMTP(SMTP_HOST, SMTP_PORT, timeout=15) as server:
            server.ehlo()
            server.starttls()
            server.login(GMAIL_ADDRESS, GMAIL_APP_PASSWORD)
        logger.info("Gmail connection successful!")
        return True
    except smtplib.SMTPAuthenticationError:
        logger.error(
            "Gmail auth FAILED.\n"
            "   - Make sure 2-Step Verification is ON.\n"
            "   - Use an App Password (not your real Gmail password).\n"
            "   - Get one at: myaccount.google.com -> Security -> App Passwords"
        )
        return False
    except Exception as e:
        logger.error("Connection failed: %s", e)
        return False


def send_test_email() -> bool:
    """Send a test email to yourself to verify everything works."""
    return send_email(
        to_email=GMAIL_ADDRESS,
        subject="Job Agent Test — Setup Successful!",
        body=(
            "Congratulations! Your AI Job Application Agent is configured correctly.\n\n"
            "This test email confirms:\n"
            "• Gmail SMTP is working\n"
            "• App Password is correctly set\n\n"
            "Set DRY_RUN = False in config.py when ready to send real emails.\n\n"
            "Good luck with your job search! 🚀"
        ),
        job_id="test",
        from_name="Job Agent",
    )


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    print("Testing Gmail connection...")
    if test_connection():
        print("Sending test email to yourself...")
        send_test_email()
    else:
        print("\nFix the Gmail auth issue before running the agent.")
        print("   - Get an App Password: myaccount.google.com -> Security -> App Passwords")
