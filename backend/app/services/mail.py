import logging
from email.message import EmailMessage
import aiosmtplib
from app.core.config import settings as cfg


async def send_link(email, purpose, token):
    verify = purpose == "verify"
    action = "Verify your email" if verify else "Reset your password"
    route = "verify-email" if verify else "reset-password"
    msg = EmailMessage()
    msg["To"], msg["From"] = email, cfg.SMTP_FROM
    msg["Subject"] = f"FraDec | {action}"
    msg.set_content(f"{action} for FraDec using this one-time link within "
                    f"{60 if verify else 20} minutes:\n\n{cfg.APP_ORIGIN}/{route}#token={token}"
                    "\n\nIf you didn't request this, ignore this email.")
    try:
        await aiosmtplib.send(msg, hostname=cfg.SMTP_HOST, port=cfg.SMTP_PORT,
            username=cfg.SMTP_USER or None, password=cfg.SMTP_PASSWORD.get_secret_value() or None,
            use_tls=cfg.SMTP_PORT == 465, start_tls=cfg.SMTP_PORT != 465 and cfg.SMTP_STARTTLS,
            timeout=12)
    except (aiosmtplib.SMTPException, OSError, TimeoutError):
        logging.error("FraDec email delivery failed. Check SMTP configuration.")

