from __future__ import annotations

import os

import httpx


def send(token: str, chat_id: str, text: str) -> bool:
    response = httpx.post(
        f"https://api.telegram.org/bot{token}/sendMessage",
        json={"chat_id": chat_id, "text": text, "parse_mode": "Markdown",
              "disable_web_page_preview": True},
        timeout=30,
    )
    return response.status_code == 200


def send_from_config(cfg: dict, text: str) -> bool:
    if not cfg.get("enabled"):
        return False
    token = os.environ.get(cfg.get("bot_token_env", ""), "")
    chat_id = os.environ.get(cfg.get("chat_id_env", ""), "")
    if not token or not chat_id:
        return False
    return send(token, chat_id, text)
