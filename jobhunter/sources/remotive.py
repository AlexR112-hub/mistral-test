from __future__ import annotations

from ..models import Job
from ..http_client import fetch_json

BASE = "https://remotive.com/api/remote-jobs"


def fetch(category: str = "customer-support", limit: int = 50) -> list[Job]:
    data = fetch_json(f"{BASE}?category={category}&limit={limit}")
    jobs = []
    for item in data.get("jobs", []):
        jobs.append(
            Job(
                source="remotive",
                title=item.get("title", ""),
                company=item.get("company_name", ""),
                location=item.get("candidate_required_location", ""),
                url=item.get("url", ""),
                description=item.get("description", ""),
                posted_at=item.get("publication_date", ""),
                salary_raw=item.get("salary", "") or "",
                remote=True,
            )
        )
    return jobs
