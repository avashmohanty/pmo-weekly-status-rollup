from datetime import date
from pathlib import Path

import pytest

from src.rollup import StatusFormatError, load_rows, summarise, to_markdown

SAMPLE = Path(__file__).resolve().parent.parent / "data" / "sample_workstreams.csv"
REPORT = date(2026, 11, 30)


def test_loads_sample_rows():
    rows = load_rows(SAMPLE)
    assert len(rows) == 12


def test_rag_counts_sum_to_total():
    s = summarise(load_rows(SAMPLE), REPORT)
    assert sum(s["rag_counts"].values()) == s["total_workstreams"]


def test_overdue_excludes_completed():
    s = summarise(load_rows(SAMPLE), REPORT)
    for o in s["overdue_milestones"]:
        assert o["due"] < REPORT.isoformat()


def test_stale_threshold_is_strict():
    s = summarise(load_rows(SAMPLE), REPORT)
    assert all(name for name in s["stale_updates"])


def test_blank_and_none_blockers_ignored(tmp_path):
    f = tmp_path / "s.csv"
    f.write_text(
        "workstream,owner,rag,pct_complete,milestone,milestone_date,blocker,updated_on\n"
        "WS1,A,g,10,M1,2026-12-01,none,2026-11-29\n"
        "WS2,B,R,20,M2,2026-12-15,Vendor API delay,2026-11-29\n",
        encoding="utf-8",
    )
    s = summarise(load_rows(f), REPORT)
    assert [b["workstream"] for b in s["open_blockers"]] == ["WS2"]
    assert s["rag_counts"] == {"G": 1, "A": 0, "R": 1}


def test_bad_rag_rejected(tmp_path):
    f = tmp_path / "s.csv"
    f.write_text(
        "workstream,owner,rag,pct_complete,milestone,milestone_date,blocker,updated_on\n"
        "WS1,A,X,10,M1,2026-12-01,none,2026-11-29\n",
        encoding="utf-8",
    )
    with pytest.raises(StatusFormatError):
        load_rows(f)


def test_missing_column_rejected(tmp_path):
    f = tmp_path / "s.csv"
    f.write_text("workstream,owner\nWS1,A\n", encoding="utf-8")
    with pytest.raises(StatusFormatError):
        load_rows(f)


def test_markdown_contains_sections():
    md = to_markdown(summarise(load_rows(SAMPLE), REPORT))
    for heading in ["Overdue milestones", "Open blockers", "Stale updates"]:
        assert heading in md
