from __future__ import annotations

import json
import logging
import re

import httpx

log = logging.getLogger(__name__)

PROMPT_TEMPLATE = """You are a job-fit evaluator. Compare the job posting against the candidate profile and return strict JSON only.

Candidate profile:
{profile}

Job posting:
Title: {title}
Company: {company}
Location: {location}
Salary: {salary}
Description: {description}

Return JSON with exactly these keys:
{{"fit": <integer 0-100>, "verdict": "<apply|watch|skip>", "reasons": ["<short reason>", ...], "contract": "<angajat|B2B|unknown>", "languages": ["<languages required>"]}}

Rules:
- "apply" only if fit >= 70 and the role matches the target titles and seniority.
- "watch" for plausible but imperfect matches.
- "skip" for irrelevant roles, pure phone-queue agent jobs, or missing language requirements.
- Be conservative: do not inflate fit scores."""


def build_prompt(profile: dict, row) -> str:
    resume = ""
    resume_file = profile.get("resume_file")
    if resume_file:
        from pathlib import Path

        p = Path(resume_file)
        if p.exists():
            resume = p.read_text(encoding="utf-8")[:4000]
    profile_text = json.dumps(
        {k: v for k, v in profile.items() if k != "resume_file"}, indent=2
    )
    if resume:
        profile_text += f"\n\nResume summary:\n{resume}"
    return PROMPT_TEMPLATE.format(
        profile=profile_text,
        title=row["title"],
        company=row["company"],
        location=row["location"],
        salary=row["salary_raw"] or "not stated",
        description=(row["description"] or "")[:6000],
    )


def parse_verdict(text: str) -> dict | None:
    match = re.search(r"\{.*\}", text, re.DOTALL)
    if not match:
        return None
    try:
        data = json.loads(match.group(0))
        fit = int(data.get("fit", 0))
        verdict = str(data.get("verdict", "skip")).lower()
        if verdict not in ("apply", "watch", "skip"):
            verdict = "skip"
        reasons = [str(r) for r in data.get("reasons", [])][:5]
        return {
            "fit": max(0, min(100, fit)),
            "verdict": verdict,
            "reasons": reasons,
        }
    except (json.JSONDecodeError, ValueError, TypeError):
        return None


def _local_headers(local_cfg: dict) -> dict:
    import os

    headers = {"Content-Type": "application/json"}
    key_env = local_cfg.get("api_key_env", "")
    if key_env:
        api_key = os.environ.get(key_env, "")
        if api_key:
            headers["Authorization"] = f"Bearer {api_key}"
    return headers


def resolve_local_model(local_cfg: dict) -> str:
    model = str(local_cfg.get("model", "auto"))
    if model and model != "auto":
        return model
    url = local_cfg["url"].rstrip("/")
    response = httpx.get(f"{url}/v1/models", headers=_local_headers(local_cfg), timeout=10)
    response.raise_for_status()
    models = [m.get("id", "") for m in response.json().get("data", []) if m.get("id")]
    if not models:
        raise RuntimeError(f"no models reported by local server at {url}")
    return models[0]


def score_row_local(row, profile: dict, local_cfg: dict) -> dict | None:
    prompt = build_prompt(profile, row)
    url = local_cfg["url"].rstrip("/")
    response = httpx.post(
        f"{url}/v1/chat/completions",
        headers=_local_headers(local_cfg),
        json={
            "model": resolve_local_model(local_cfg),
            "messages": [{"role": "user", "content": prompt}],
            "temperature": 0.1,
        },
        timeout=local_cfg.get("timeout_seconds", 120),
    )
    response.raise_for_status()
    content = response.json()["choices"][0]["message"]["content"]
    return parse_verdict(content)


CLOUD_ENDPOINTS = {
    "mistral": {
        "url": "https://api.mistral.ai/v1/chat/completions",
        "model": "mistral-small-latest",
        "key_env": "MISTRAL_API_KEY",
    },
    "groq": {
        "url": "https://api.groq.com/openai/v1/chat/completions",
        "model": "llama-3.1-8b-instant",
        "key_env": "GROQ_API_KEY",
    },
}


def score_row_cloud(row, profile: dict, provider: str) -> dict | None:
    import os

    endpoint = CLOUD_ENDPOINTS[provider]
    api_key = os.environ.get(endpoint["key_env"], "")
    if not api_key:
        log.warning("cloud fallback %s: %s not set", provider, endpoint["key_env"])
        return None
    prompt = build_prompt(profile, row)
    response = httpx.post(
        endpoint["url"],
        headers={"Authorization": f"Bearer {api_key}"},
        json={
            "model": endpoint["model"],
            "messages": [{"role": "user", "content": prompt}],
            "temperature": 0.1,
        },
        timeout=60,
    )
    response.raise_for_status()
    content = response.json()["choices"][0]["message"]["content"]
    return parse_verdict(content)
