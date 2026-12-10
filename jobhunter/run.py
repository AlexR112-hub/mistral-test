from __future__ import annotations

import logging

from . import digest, sources
from .db import Database
from .models import Job
from .pipeline import prescreen, score

log = logging.getLogger(__name__)


def run(config: dict, dry_run: bool = False) -> dict:
    db = Database(config["db_path"])
    profile = config["profile"]

    fetched = sources.fetch_all(config)
    log.info("fetched %d raw jobs", len(fetched))

    new_jobs: list[Job] = []
    for job in fetched:
        if db.insert_new(job.to_row()):
            new_jobs.append(job)
    log.info("%d new jobs", len(new_jobs))

    screened = 0
    for job in new_jobs:
        ok, reason = prescreen.prescreen(job, profile)
        if not ok:
            db.record_score(job.dedupe_hash, 0, "skip", [f"prescreen: {reason}"])
        else:
            screened += 1
    log.info("%d jobs passed prescreen", screened)

    scored = 0
    if not dry_run:
        scoring = config["scoring"]
        max_score = int(scoring.get("max_score_per_run", 40))
        pending = db.unscored(max_score)
        for row in pending:
            try:
                result = score.score_row_ollama(row, profile, scoring["ollama"])
            except Exception as exc:
                log.warning("scoring failed for %s: %s", row["hash"][:8], exc)
                continue
            if result:
                db.record_score(row["hash"], result["fit"], result["verdict"],
                                result["reasons"])
                scored += 1
        log.info("scored %d jobs", scored)

    threshold = int(config["scoring"].get("threshold_apply", 70))
    pending_digest = db.pending_digest(min(threshold, 50))
    digest_path = digest.deliver(pending_digest, config)
    for row in pending_digest:
        db.mark_notified(row["hash"])
    log.info("digest written to %s (%d jobs)", digest_path, len(pending_digest))

    db.close()
    return {"fetched": len(fetched), "new": len(new_jobs), "scored": scored,
            "digest": str(digest_path)}
