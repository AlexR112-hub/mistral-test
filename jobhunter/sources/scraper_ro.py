from __future__ import annotations

import json
import re
from urllib.parse import quote

from ..models import Job
from ..http_client import fetch_text

JSON_LD_RE = re.compile(
    r'<script[^>]*type=["\']application/ld\+json["\'][^>]*>(.*?)</script>',
    re.DOTALL | re.IGNORECASE,
)


def extract_jsonld_jobs(html_text: str, source: str) -> list[Job]:
    jobs = []
    for block in JSON_LD_RE.findall(html_text):
        block = block.strip()
        try:
            data = json.loads(block)
        except json.JSONDecodeError:
            continue
        items = data if isinstance(data, list) else [data]
        for item in items:
            if isinstance(item, dict):
                item = item.get("@graph", item)
            if not isinstance(item, list):
                item = [item]
            for entry in item:
                if not isinstance(entry, dict):
                    continue
                types = entry.get("@type", "")
                if isinstance(types, list):
                    types = " ".join(types)
                if "JobPosting" not in types:
                    continue
                org = entry.get("hiringOrganization", {})
                if isinstance(org, list):
                    org = org[0] if org else {}
                company = org.get("name", "") if isinstance(org, dict) else str(org)
                loc = entry.get("jobLocation", {})
                location = ""
                if isinstance(loc, dict):
                    address = loc.get("address", {})
                    if isinstance(address, dict):
                        parts = [
                            address.get(k, "")
                            for k in ("addressLocality", "addressRegion", "addressCountry")
                        ]
                        location = ", ".join(p for p in parts if p)
                elif isinstance(loc, list) and loc:
                    first = loc[0]
                    if isinstance(first, dict):
                        location = first.get("name", "")
                date_posted = entry.get("datePosted", "")
                description = entry.get("description", "")
                if isinstance(description, str):
                    description = re.sub(r"<[^>]+>", " ", description)
                    description = re.sub(r"\s+", " ", description).strip()
                jobs.append(
                    Job(
                        source=source,
                        title=entry.get("title", "") or entry.get("name", ""),
                        company=company,
                        location=location,
                        url=entry.get("url", "") or entry.get("@id", ""),
                        description=description,
                        posted_at=date_posted,
                        salary_raw=json.dumps(entry.get("baseSalary", ""))
                        if entry.get("baseSalary")
                        else "",
                    )
                )
    return jobs


def search_url_ejobs(query: str, page: int = 1) -> str:
    slug = quote(query.replace(" ", "+"))
    return f"https://www.ejobs.ro/locuri-de-munca/{slug}/pagina{page}" if page > 1 else (
        f"https://www.ejobs.ro/locuri-de-munca/{slug}"
    )


def search_url_bestjobs(query: str, page: int = 1) -> str:
    slug = quote(query.replace(" ", "-"))
    suffix = f"?page={page}" if page > 1 else ""
    return f"https://www.bestjobs.eu/ro/locuri-de-munca/{slug}{suffix}"


def search_url_hipo(query: str, page: int = 1) -> str:
    slug = quote(query.replace(" ", "+"))
    suffix = f"?page={page}" if page > 1 else ""
    return f"https://www.hipo.ro/locuri-de-munca/cauta/{slug}{suffix}"


def fetch_board(query: str, url_builder, source: str, pages: int = 1) -> list[Job]:
    jobs: list[Job] = []
    for page in range(1, pages + 1):
        html_text = fetch_text(url_builder(query, page))
        page_jobs = extract_jsonld_jobs(html_text, source)
        if not page_jobs:
            break
        jobs.extend(page_jobs)
    return jobs


def fetch_ejobs(queries: list[str], pages: int = 1) -> list[Job]:
    jobs = []
    for query in queries:
        jobs.extend(fetch_board(query, search_url_ejobs, "ejobs", pages))
    return jobs


def fetch_bestjobs(queries: list[str], pages: int = 1) -> list[Job]:
    jobs = []
    for query in queries:
        jobs.extend(fetch_board(query, search_url_bestjobs, "bestjobs", pages))
    return jobs


def fetch_hipo(queries: list[str], pages: int = 1) -> list[Job]:
    jobs = []
    for query in queries:
        jobs.extend(fetch_board(query, search_url_hipo, "hipo", pages))
    return jobs
