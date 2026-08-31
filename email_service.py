import os
import smtplib
from email.message import EmailMessage
from dotenv import load_dotenv

# Load email settings from the project .env file.
load_dotenv()


def _settings():
    host = os.getenv("SMTP_HOST", "smtp.gmail.com")
    port = int(os.getenv("SMTP_PORT", "587"))
    sender = os.getenv("SMTP_EMAIL", "")
    password = os.getenv("SMTP_APP_PASSWORD", "")
    government_email = os.getenv("GOVERNMENT_EMAIL", "")
    return host, port, sender, password, government_email


def email_enabled():
    _, _, sender, password, government_email = _settings()
    return bool(sender and password and government_email)


def send_email(to_email, subject, body, attachment_path=None):
    host, port, sender, password, _ = _settings()
    if not sender or not password:
        return False, "Email is not configured. Set SMTP_EMAIL and SMTP_APP_PASSWORD."
    if not to_email or "@" not in to_email:
        return False, "Invalid recipient email address."

    msg = EmailMessage()
    msg["From"] = sender
    msg["To"] = to_email
    msg["Subject"] = subject
    msg.set_content(body)

    if attachment_path and os.path.isfile(attachment_path):
        with open(attachment_path, "rb") as f:
            data = f.read()
        filename = os.path.basename(attachment_path)
        msg.add_attachment(data, maintype="application", subtype="octet-stream", filename=filename)

    try:
        with smtplib.SMTP(host, port, timeout=20) as smtp:
            smtp.starttls()
            smtp.login(sender, password)
            smtp.send_message(msg)
        return True, "Email sent successfully."
    except Exception as exc:
        return False, f"Email could not be sent: {exc}"


def send_complaint_to_government(complaint, attachment_path=None):
    _, _, _, _, government_email = _settings()
    if not government_email:
        return False, "Set GOVERNMENT_EMAIL in the environment before sending email."

    subject = f"New Smart City Complaint #{complaint['id']} - {complaint['category']}"
    body = f"""New citizen complaint received.

Complaint ID: {complaint['id']}
Citizen: {complaint['citizen_name']}
Citizen Email: {complaint['email']}
Phone: {complaint['phone']}
Category: {complaint['category']}
Priority: {complaint['priority']}
Department: {complaint['department']}
Location: {complaint['latitude']}, {complaint['longitude']}

Complaint:
{complaint['description']}

AI Response:
{complaint['ai_response']}

Please open the Government Complaint Management dashboard and update the status after taking action.
"""
    return send_email(government_email, subject, body, attachment_path)


def send_submission_confirmation(complaint, attachment_path=None):
    subject = f"Complaint #{complaint['id']} Received - AI Smart City"
    body = f"""Dear {complaint['citizen_name'] or 'Citizen'},

Your complaint has been received successfully.

Complaint ID: {complaint['id']}
Category: {complaint['category']}
Priority: {complaint['priority']}
Department: {complaint['department']}
Status: Submitted

You will receive another email when the complaint is resolved.

Thank you for helping improve our city.
"""
    return send_email(complaint['email'], subject, body, attachment_path)


def send_resolution_email(complaint, resolution_message):
    subject = f"Complaint #{complaint['id']} Resolved - AI Smart City"
    body = f"""Dear {complaint['citizen_name'] or 'Citizen'},

Your complaint has been marked as RESOLVED.

Complaint ID: {complaint['id']}
Category: {complaint['category']}
Department: {complaint['department']}
Status: Resolved

Resolution message from the concerned department:
{resolution_message}

Thank you for reporting the issue and helping improve our city.
"""
    return send_email(complaint['email'], subject, body)
