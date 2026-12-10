from __future__ import annotations

import html as html_module
import json
import logging
import re
from urllib.parse import quote

from ..models import Job
from ..http_client import fetch_text

log = logging.getLogger(__name__)

JSON_LD_RE = re.compile(
    r'<script[^>]*type=["\']application/ld\+json["\'][^>]*>(.*?)</script>',
    re.DOTALL | re.IGNORECASE,
)


def _clean(text: str) -> str:
    text = html_module.unescape(text)
    text = re.sub(r"<[^>]+>", " ", text)
    return re.sub(r"\s+", " ", text).strip()


def extract_jsonld_jobs(page_text: str, source: str) -> list[Job]:
    jobs = []
    for block in JSON_LD_RE.findall(page_text):
        try:
            data = json.loads(block.strip())
        except json.JSONDecodeError:
            continue
        items = data if isinstance(data, list) else [data]
        queue = list(items)
        while queue:
            entry = queue.pop(0)
            if isinstance(entry, list):
                queue.extend(entry)
                continue
            if not isinstance(entry, dict):
                continue
            if entry.get("@graph"):
                queue.extend(entry["@graph"])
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
            elif isinstance(loc, list) and loc and isinstance(loc[0], dict):
                location = loc[0].get("name", "")
            description = entry.get("description", "")
            if isinstance(description, str):
                description = _clean(description)
            jobs.append(
                Job(
                    source=source,
                    title=entry.get("title", "") or entry.get("name", ""),
                    company=company,
                    location=location,
                    url=entry.get("url", "") or entry.get("@id", ""),
                    description=description,
                    posted_at=entry.get("datePosted", ""),
                    salary_raw=json.dumps(entry.get("baseSalary", ""))
                    if entry.get("baseSalary")
                    else "",
                )
            )
    return jobs


EJOBS_CARD_SPLIT = re.compile(r'<li data-testid="b2c-job-card-\d+')
EJOBS_TITLE = re.compile(
    r'<h2 class="job-card-content-middle__title"><a href="([^"]+)"[^>]*>(.*?)</a>',
    re.DOTALL,
)
EJOBS_COMPANY = re.compile(r'<a href="/company/[^"]*"[^>]*>([^<]+)</a>')
EJOBS_LOCATION = re.compile(
    r'job-card-content-middle__info--darker">.*?</h3>'
    r'<div class="job-card-content-middle__info">([^<]*)',
    re.DOTALL,
)
EJOBS_DATE = re.compile(r'job-card-content-top__date">([^<]+)')


def parse_ejobs_page(page_text: str) -> list[Job]:
    jobs = []
    for card in EJOBS_CARD_SPLIT.split(page_text)[1:]:
        title_match = EJOBS_TITLE.search(card)
        if not title_match:
            continue
        href, title_html = title_match.groups()
        title = _clean(title_html)
        company_match = EJOBS_COMPANY.search(card)
        location_match = EJOBS_LOCATION.search(card)
        date_match = EJOBS_DATE.search(card)
        jobs.append(
            Job(
                source="ejobs",
                title=title,
                company=_clean(company_match.group(1)) if company_match else "",
                location=_clean(location_match.group(1)) if location_match else "",
                url="https://www.ejobs.ro" + href,
                description="",
                posted_at=_clean(date_match.group(1)) if date_match else "",
            )
        )
    return jobs


def search_url_ejobs(query: str, page: int = 1) -> str:
    slug = quote(query.replace(" ", "+"))
    return f"https://www.ejobs.ro/locuri-de-munca/{slug}/pagina{page}" if page > 1 else (
        f"https://www.ejobs.ro/locuri-de-munca/{slug}"
    )


def fetch_ejobs(queries: list[str], pages: int = 1) -> list[Job]:
    jobs: list[Job] = []
    for query in queries:
        for page in range(1, pages + 1):
            page_jobs = parse_ejobs_page(fetch_text(search_url_ejobs(query, page)))
            if not page_jobs:
                break
            jobs.extend(page_jobs)
    return jobs


BESTJOBS_NEXT_DATA = re.compile(
    r'<script id="__NEXT_DATA__"[^>]*>(.*?)</script>', re.DOTALL
)


def parse_bestjobs_page(page_text: str) -> list[Job]:
    match = BESTJOBS_NEXT_DATA.search(page_text)
    if not match:
        return []
    try:
        data = json.loads(match.group(1))
    except json.JSONDecodeError:
        return []
    items = (
        data.get("props", {})
        .get("pageProps", {})
        .get("jobListCardsFromServer", {})
        .get("items", [])
    )
    jobs = []
    for item in items:
        title = item.get("title", "")
        slug = item.get("slug", "")
        if not title or not slug:
            continue
        locations = ", ".join(
            loc.get("name", "") for loc in item.get("locations", []) if loc.get("name")
        )
        salary = item.get("salary", "") or item.get("estimatedSalary", "")
        work_mode = item.get("workMode", "")
        if work_mode:
            salary = f"{salary} ({work_mode})" if salary else work_mode
        jobs.append(
            Job(
                source="bestjobs",
                title=title,
                company=item.get("companyName", ""),
                location=locations,
                url=f"https://www.bestjobs.eu/locuri-de-munca/{slug}",
                description="",
                salary_raw=salary,
                remote=work_mode == "remote",
            )
        )
    return jobs


def search_url_bestjobs(query: str, page: int = 1) -> str:
    slug = quote(query.replace(" ", "-"))
    suffix = f"?page={page}" if page > 1 else ""
    return f"https://www.bestjobs.eu/locuri-de-munca/{slug}{suffix}"


def fetch_bestjobs(queries: list[str], pages: int = 1) -> list[Job]:
    jobs: list[Job] = []
    for query in queries:
        for page in range(1, pages + 1):
            page_jobs = parse_bestjobs_page(fetch_text(search_url_bestjobs(query, page)))
            if not page_jobs:
                break
            jobs.extend(page_jobs)
    return jobs


def search_url_hipo(query: str, page: int = 1) -> str:
    slug = quote(query.replace(" ", "+"))
    suffix = f"?page={page}" if page > 1 else ""
    return f"https://www.hipo.ro/locuri-de-munca/cauta/{slug}{suffix}"


def fetch_hipo(queries: list[str], pages: int = 1) -> list[Job]:
    jobs: list[Job] = []
    for query in queries:
        for page in range(1, pages + 1):
            page_jobs = extract_jsonld_jobs(
                fetch_text(search_url_hipo(query, page)), "hipo"
            )
            if not page_jobs:
                break
            jobs.extend(page_jobs)
    if not jobs:
        log.warning(
            "hipo: no jobs parsed; Hipo renders results via JavaScript, "
            "consider disabling it in config.yaml"
        )
    return jobs
