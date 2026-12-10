from __future__ import annotations

import logging

from . import bestjobs, ejobs, greenhouse, hipo, lever, remotive, weworkremotely

log = logging.getLogger(__name__)

FETCHERS = {
    "remotive": lambda opts: remotive.fetch(
        category=opts.get("category", "customer-support"),
        limit=int(opts.get("limit", 50)),
    ),
    "weworkremotely": lambda opts: weworkremotely.fetch(opts.get("feeds", [])),
    "greenhouse": lambda opts: greenhouse.fetch(opts.get("boards", [])),
    "lever": lambda opts: lever.fetch(opts.get("boards", [])),
    "ejobs": lambda opts: ejobs.fetch(opts.get("queries", []), int(opts.get("pages", 1))),
    "bestjobs": lambda opts: bestjobs.fetch(
        opts.get("queries", []), int(opts.get("pages", 1))
    ),
    "hipo": lambda opts: hipo.fetch(opts.get("queries", []), int(opts.get("pages", 1))),
}


def fetch_all(config: dict) -> list:
    jobs = []
    for name, opts in config["sources"].items():
        if not opts or not opts.get("enabled"):
            continue
        fetcher = FETCHERS.get(name)
        if fetcher is None:
            log.warning("unknown source: %s", name)
            continue
        try:
            fetched = fetcher(opts)
            jobs.extend(fetched)
            log.info("%s: %d jobs", name, len(fetched))
        except Exception as exc:
            log.warning("source %s failed: %s", name, exc)
    return jobs
