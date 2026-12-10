from __future__ import annotations

import re
from xml.etree import ElementTree

from ..models import Job
from ..http_client import fetch_text

ITEM_TAGS = ["title", "link", "pubDate", "description", "company", "location", "region"]


def fetch_feed(url: str) -> list[Job]:
    xml_text = fetch_text(url)
    xml_text = re.sub(r"<!\[CDATA\[(.*?)\]\]>", r"\1", xml_text, flags=re.DOTALL)
    root = ElementTree.fromstring(xml_text)
    jobs = []
    for item in root.iter("item"):
        fields = {}
        for child in item:
            tag = child.tag.split("}")[-1]
            if tag in ITEM_TAGS:
                fields[tag] = (child.text or "").strip()
        title = fields.get("title", "")
        if not title:
            continue
        company = fields.get("company", "")
        location = fields.get("region", "") or fields.get("location", "")
        jobs.append(
            Job(
                source="weworkremotely",
                title=title,
                company=company,
                location=location,
                url=fields.get("link", ""),
                description=fields.get("description", ""),
                posted_at=fields.get("pubDate", ""),
                remote=True,
            )
        )
    return jobs


def fetch(feeds: list[str]) -> list[Job]:
    jobs = []
    for url in feeds:
        jobs.extend(fetch_feed(url))
    return jobs
