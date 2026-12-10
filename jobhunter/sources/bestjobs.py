from __future__ import annotations

from .scraper_ro import fetch_bestjobs


def fetch(queries: list[str], pages: int = 1):
    return fetch_bestjobs(queries, pages)
