from __future__ import annotations

import httpx

USER_AGENT = (
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/124.0 Safari/537.36 jobhunter-agent/1.0"
)


def fetch_text(url: str, timeout: float = 30.0) -> str:
    response = httpx.get(
        url, timeout=timeout, headers={"User-Agent": USER_AGENT}, follow_redirects=True
    )
    response.raise_for_status()
    return response.text


def fetch_json(url: str, timeout: float = 30.0):
    response = httpx.get(
        url,
        timeout=timeout,
        headers={"User-Agent": USER_AGENT, "Accept": "application/json"},
        follow_redirects=True,
    )
    response.raise_for_status()
    return response.json()
