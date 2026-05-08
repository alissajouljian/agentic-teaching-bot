import asyncio
import logging
import os
import smtplib
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText

logger = logging.getLogger(__name__)

def _send_sync(to, subject, body, from_addr, host, port, user, pw):
    msg = MIMEMultipart("alternative")
    msg["Subject"] = subject
    msg["From"] = from_addr
    msg["To"] = to
    msg.attach(MIMEText(body, "plain", "utf-8"))
    html = f"<html><body><pre style='font-family:sans-serif;white-space:pre-wrap'>{body}</pre></body></html>"
    msg.attach(MIMEText(html, "html", "utf-8"))
    with smtplib.SMTP(host, port) as s:
        s.starttls()
        s.login(user, pw)
        s.sendmail(from_addr, [to], msg.as_string())

async def send_email(to, subject, body):
    host = os.getenv("SMTP_HOST", "smtp.gmail.com")
    port = int(os.getenv("SMTP_PORT", "587"))
    user = os.getenv("SMTP_USER", "")
    pw = os.getenv("SMTP_PASS", "")
    frm = os.getenv("EMAIL_FROM", user)
    if not user or not pw: raise RuntimeError("Email creds missing")
    await asyncio.to_thread(_send_sync, to, subject, body, frm, host, port, user, pw)

def format_preview(subject, to, body):
    return f"📧 **Email Preview**\n---\n**To:** {to}\n**Subject:** {subject}\n---\n{body}\n---"
