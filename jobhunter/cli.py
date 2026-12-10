from __future__ import annotations

import argparse
import logging
import sys

from . import sources
from .config import load_config
from .run import run


def main(argv=None):
    parser = argparse.ArgumentParser(prog="jobhunter")
    parser.add_argument("--config", default="config.yaml")
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("run", help="fetch, prescreen, score, and digest")
    sub.add_parser("run-dry", help="fetch and prescreen only, no LLM scoring")
    sub.add_parser("test-sources", help="fetch from every enabled source and report counts")
    args = parser.parse_args(argv)

    logging.basicConfig(level=logging.INFO,
                        format="%(asctime)s %(levelname)s %(name)s: %(message)s")
    config = load_config(args.config)

    if args.command in ("run", "run-dry"):
        stats = run(config, dry_run=(args.command == "run-dry"))
        print(stats)
    elif args.command == "test-sources":
        jobs = sources.fetch_all(config)
        by_source = {}
        for job in jobs:
            by_source[job.source] = by_source.get(job.source, 0) + 1
        print(by_source)
        return 0 if jobs else 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
