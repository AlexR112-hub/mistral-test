from __future__ import annotations

import html

from ..models import Job
from ..http_client import fetch_json

BASE = "https://api.lever.co/v0/postings/{board}?mode=json"


def fetch_board(board: str) -> list[Job]:
    data = fetch_json(BASE.format(board=board))
    jobs = []
    for item in data:
        location = (item.get("categories", {}) or {}).get("location", "")
        jobs.append(
            Job(
                source="lever",
                title=item.get("text", ""),
                company=board,
                location=location,
                url=item.get("hostedUrl", ""),
                description=html.unescape(item.get("descriptionPlain", "") or ""),
                posted_at=str(item.get("createdAt", "")),
                remote="remote" in location.lower(),
            )
        )
    return jobs


def fetch(boards: list[str]) -> list[Job]:
    jobs = []
    for board in boards:
        jobs.extend(fetch_board(board))
    return jobs
