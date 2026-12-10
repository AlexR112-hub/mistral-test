from __future__ import annotations

from ..models import Job
from ..http_client import fetch_json

BASE = "https://boards-api.greenhouse.io/v1/boards/{board}/jobs"


def fetch_board(board: str) -> list[Job]:
    data = fetch_json(BASE.format(board=board))
    jobs = []
    for item in data.get("jobs", []):
        location = item.get("location", {}).get("name", "")
        jobs.append(
            Job(
                source="greenhouse",
                title=item.get("title", ""),
                company=board,
                location=location,
                url=item.get("absolute_url", ""),
                description=item.get("content", ""),
                posted_at=item.get("updated_at", ""),
                remote="remote" in location.lower(),
            )
        )
    return jobs


def fetch(boards: list[str]) -> list[Job]:
    jobs = []
    for board in boards:
        jobs.extend(fetch_board(board))
    return jobs
