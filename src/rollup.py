"""Weekly status roll-up for PMO reporting.

Consolidates per-workstream status rows into one executive summary:
RAG counts, stale updates, overdue milestones and open blockers.
"""

from __future__ import annotations

import csv
from dataclasses import dataclass
from datetime import date, datetime
from pathlib import Path

REQUIRED_COLUMNS = [
    "workstream",
    "owner",
    "rag",
    "pct_complete",
    "milestone",
    "milestone_date",
    "blocker",
    "updated_on",
]
VALID_RAG = {"G", "A", "R"}
STALE_AFTER_DAYS = 7


@dataclass
class StatusRow:
    workstream: str
    owner: str
    rag: str
    pct_complete: float
    milestone: str
    milestone_date: date
    blocker: str
    updated_on: date


class StatusFormatError(ValueError):
    pass


def _parse_date(value: str, field: str, line_no: int) -> date:
    try:
        return datetime.strptime(value.strip(), "%Y-%m-%d").date()
    except ValueError as exc:
        raise StatusFormatError(f"line {line_no}: bad {field} '{value}'") from exc


def load_rows(path: Path) -> list[StatusRow]:
    """Load and validate status rows from a CSV file."""
    with open(path, newline="", encoding="utf-8") as fh:
        reader = csv.DictReader(fh)
        missing = set(REQUIRED_COLUMNS) - set(reader.fieldnames or [])
        if missing:
            raise StatusFormatError(f"missing columns: {sorted(missing)}")
        rows: list[StatusRow] = []
        for line_no, rec in enumerate(reader, start=2):
            rag = rec["rag"].strip().upper()
            if rag not in VALID_RAG:
                raise StatusFormatError(f"line {line_no}: rag must be G/A/R, got '{rag}'")
            pct = float(rec["pct_complete"])
            if not 0 <= pct <= 100:
                raise StatusFormatError(f"line {line_no}: pct_complete out of range")
            rows.append(
                StatusRow(
                    workstream=rec["workstream"].strip(),
                    owner=rec["owner"].strip(),
                    rag=rag,
                    pct_complete=pct,
                    milestone=rec["milestone"].strip(),
                    milestone_date=_parse_date(rec["milestone_date"], "milestone_date", line_no),
                    blocker=rec["blocker"].strip(),
                    updated_on=_parse_date(rec["updated_on"], "updated_on", line_no),
                )
            )
    return rows


def summarise(rows: list[StatusRow], report_date: date) -> dict:
    """Compute the roll-up figures for one reporting date."""
    rag_counts = {"G": 0, "A": 0, "R": 0}
    for r in rows:
        rag_counts[r.rag] += 1
    stale = [r.workstream for r in rows if (report_date - r.updated_on).days > STALE_AFTER_DAYS]
    overdue = [
        {"workstream": r.workstream, "milestone": r.milestone, "due": r.milestone_date.isoformat()}
        for r in rows
        if r.milestone_date < report_date and r.pct_complete < 100
    ]
    blockers = [
        {"workstream": r.workstream, "owner": r.owner, "blocker": r.blocker}
        for r in rows
        if r.blocker and r.blocker.lower() not in {"none", "-", ""}
    ]
    return {
        "report_date": report_date.isoformat(),
        "total_workstreams": len(rows),
        "rag_counts": rag_counts,
        "stale_updates": stale,
        "overdue_milestones": overdue,
        "open_blockers": blockers,
    }


def to_markdown(summary: dict) -> str:
    """Render the summary as a short executive status note."""
    lines = [
        f"# Weekly status roll-up - {summary['report_date']}",
        "",
        f"Workstreams: {summary['total_workstreams']}",
        f"Green: {summary['rag_counts']['G']} | Amber: {summary['rag_counts']['A']} | Red: {summary['rag_counts']['R']}",
        "",
        "## Overdue milestones",
    ]
    lines += [f"- {o['workstream']}: {o['milestone']} (due {o['due']})" for o in summary["overdue_milestones"]] or ["- None"]
    lines += ["", "## Open blockers"]
    lines += [f"- {b['workstream']} ({b['owner']}): {b['blocker']}" for b in summary["open_blockers"]] or ["- None"]
    lines += ["", f"## Stale updates (>{STALE_AFTER_DAYS} days)"]
    lines += [f"- {w}" for w in summary["stale_updates"]] or ["- None"]
    return "\n".join(lines) + "\n"


def main(argv: list[str]) -> int:
    if len(argv) != 3:
        print("usage: rollup.py <status.csv> <YYYY-MM-DD>")
        return 2
    report_date = _parse_date(argv[2], "report_date", 0)
    rows = load_rows(Path(argv[1]))
    print(to_markdown(summarise(rows, report_date)))
    return 0


if __name__ == "__main__":
    import sys

    raise SystemExit(main(sys.argv))
