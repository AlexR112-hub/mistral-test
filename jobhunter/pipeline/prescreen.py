from __future__ import annotations

import re


def _matches_any(text: str, phrases: list[str]) -> bool:
    return any(re.search(re.escape(p.lower()), text) for p in phrases)


def prescreen(job, profile: dict) -> tuple[bool, str]:
    text = f"{job.title} {job.description}".lower()
    title = job.title.lower()

    dealbreakers = profile.get("keywords_dealbreaker", [])
    if dealbreakers and _matches_any(text, dealbreakers):
        return False, "dealbreaker keyword"

    titles_apply = profile.get("titles_apply", [])
    titles_watch = profile.get("titles_watch", [])
    if titles_apply or titles_watch:
        known = _matches_any(title, titles_apply + titles_watch)
        must_words = profile.get("keywords_must", [])
        if not known and must_words:
            known = _matches_any(title, must_words)
        if not known:
            return False, "title not relevant"

    locations = [loc.lower() for loc in profile.get("locations_include", [])]
    if locations and not profile.get("remote_ok"):
        loc_text = job.location.lower()
        if not any(loc in loc_text for loc in locations):
            return False, "location mismatch"

    if profile.get("locations_include") and job.location:
        loc_text = job.location.lower()
        loc_hit = any(loc.lower() in loc_text for loc in profile["locations_include"])
        if not loc_hit and not job.remote:
            return False, f"location mismatch: {job.location}"

    return True, "ok"
