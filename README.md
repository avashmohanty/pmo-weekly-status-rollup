# Weekly Status Roll-up for PMO

![Weekly Status Roll-up thumbnail](assets/thumbnail.png)

![Sample output](examples/sample_output.png)
Text version: [examples/sample_output.md](examples/sample_output.md)


Turns per-workstream status rows into one executive status note in seconds.

## Problem

Every week, PMO analysts copy RAG status, milestones, and blockers from many workstream trackers into one executive report. The task is trivial per row but takes hours each cycle, and it is error-prone: stale updates and overdue milestones slip through because nobody checks dates across all rows at once.

## Approach

A small, dependency-free Python tool reads one CSV (one row per workstream) and:

1. Validates the schema, RAG values (G/A/R), percent range, and dates. Bad rows fail loudly with a line number.
2. Flags overdue milestones (due before the report date and under 100% complete).
3. Lists open blockers, ignoring blank or "none" values.
4. Flags stale updates (no update in more than 7 days).
5. Writes a Markdown note ready to paste into the exec pack.

Usage:

```
python src/rollup.py data/sample_workstreams.csv 2026-11-30
```

## Measured result

Measured on this repo's sample data (12 workstreams, synthetic and sanitized):

- Test suite: 8 tests, all passing.
- Sample run: 12 workstreams, 5 Green / 4 Amber / 3 Red, 3 overdue milestones, 7 open blockers, 3 stale updates.
- Processing speed was not benchmarked.
- Manual baseline: an assumed 2 to 3 minutes per workstream for copy, check, and format. This is an estimate, not a timed study. For 40 workstreams that is roughly 1.5 to 2 hours per week, reduced to a few seconds of tool time plus a short review.

The estimate is labelled as an assumption so you can replace it with your own timings before publishing.

## Running the tests

```
pip install -r requirements.txt
pytest
```

## Files

- `src/rollup.py` - loader, validation, summary, Markdown renderer
- `tests/test_rollup.py` - unit tests
- `data/sample_workstreams.csv` - sanitized sample input
- `push.sh` - pushes this repo to `github.com/avashmohanty`

## Audience

PMO, PgM, and delivery leads across health, consumer products, automotive and transport, freight operations, and banking. The schema is generic and maps to any portfolio tracker that can export CSV.

## License

MIT. See [LICENSE](LICENSE).
