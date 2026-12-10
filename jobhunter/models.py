from __future__ import annotations

from dataclasses import dataclass, field


@dataclass
class Job:
    source: str
    title: str
    company: str
    location: str
    url: str
    description: str = ""
    posted_at: str = ""
    salary_raw: str = ""
    remote: bool = False
    extra: dict = field(default_factory=dict)

    @property
    def dedupe_hash(self) -> str:
        import hashlib

        def norm(value: str) -> str:
            return "".join(value.lower().split())

        return hashlib.sha256(
            f"{norm(self.title)}|{norm(self.company)}|{norm(self.location)}".encode()
        ).hexdigest()

    def to_row(self) -> dict:
        return {
            "hash": self.dedupe_hash,
            "source": self.source,
            "title": self.title,
            "company": self.company,
            "location": self.location,
            "url": self.url,
            "description": self.description[:8000],
            "posted_at": self.posted_at,
            "salary_raw": self.salary_raw,
            "remote": int(self.remote),
        }
