from __future__ import annotations

from .scraper_ro import fetch_ejobs


def fetch(queries: list[str], pages: int = 1):
    return fetch_ejobs(queries, pages)
