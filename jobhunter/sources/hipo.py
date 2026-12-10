from __future__ import annotations

from .scraper_ro import fetch_hipo


def fetch(queries: list[str], pages: int = 1):
    return fetch_hipo(queries, pages)
