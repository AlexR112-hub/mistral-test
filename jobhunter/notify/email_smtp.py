from __future__ import annotations

import os
import smtplib
from email.mime.text import MIMEText


def send_from_config(cfg: dict, subject: str, body: str) -> bool:
    if not cfg.get("enabled"):
        return False
    user = os.environ.get(cfg.get("user_env", ""), "")
    password = os.environ.get(cfg.get("password_env", ""), "")
    to = os.environ.get(cfg.get("to_env", ""), "")
    if not (user and password and to):
        return False
    msg = MIMEText(body, "plain", "utf-8")
    msg["Subject"] = subject
    msg["From"] = user
    msg["To"] = to
    with smtplib.SMTP(cfg.get("smtp_host", "smtp.gmail.com"),
                      int(cfg.get("smtp_port", 587))) as server:
        server.starttls()
        server.login(user, password)
        server.send_message(msg)
    return True
