from __future__ import annotations

import logging
from datetime import datetime
from pathlib import Path

from .notify import email_smtp, telegram

log = logging.getLogger(__name__)


def render(rows) -> str:
    lines = [f"# Job Digest — {datetime.now().strftime('%Y-%m-%d %H:%M')}", ""]
    if not rows:
        lines.append("No new matches above threshold.")
        return "\n".join(lines)
    for row in rows:
        lines.append(f"## [{row['title']}]({row['url']}) — {row['company']}")
        lines.append(f"- Fit: **{row['score']}** | Verdict: {row['verdict']} | "
                     f"Location: {row['location'] or 'n/a'} | Source: {row['source']}")
        if row["salary_raw"]:
            lines.append(f"- Salary: {row['salary_raw']}")
        if row["reasons"]:
            for reason in row["reasons"].split("\n"):
                lines.append(f"- {reason}")
        lines.append("")
    return "\n".join(lines)


def deliver(rows, config: dict) -> Path:
    out_dir = Path(config["digest"]["out_dir"])
    out_dir.mkdir(parents=True, exist_ok=True)
    path = out_dir / f"digest-{datetime.now().strftime('%Y%m%d-%H%M%S')}.md"
    text = render(rows)
    path.write_text(text, encoding="utf-8")

    summary_lines = []
    for row in rows[:10]:
        summary_lines.append(f"*[{row['score']}]* {row['title']} @ {row['company']}\n{row['url']}")
    if summary_lines:
        telegram.send_from_config(config["notify"].get("telegram", {}),
                                  "\n\n".join(summary_lines))
        email_smtp.send_from_config(config["notify"].get("email", {}),
                                    f"Job digest: {len(rows)} new matches", text)
    return path
