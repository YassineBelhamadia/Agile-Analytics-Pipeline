"""Shows that rpt_sprint_metrics equals the answer key, sprint by sprint.

Run from the repo root after the pipeline has built the warehouse:

    uv run --env-file .env python scripts/reconcile.py [--schema marts]

The expected side is simulator/sprint_report.py run on raw_data/ (or the
directory named by AAP_RAW_DATA_DIR). The actual side is
<schema>.rpt_sprint_metrics. Six values are compared for every sprint, the
ones tests/test_metrics.py compares. The connection comes from the POSTGRES_*
variables and is read only.

Exit codes: 0 every sprint matches, 1 at least one differs, 2 the comparison
could not run (a missing variable, no database, no table, no raw_data/).

This is a command to run and show. It is not part of pipeline.run, whose
runtime checks stay count only (D-044).
"""

from __future__ import annotations

import argparse
import os
import sys
from decimal import Decimal
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent

# Running a file inside scripts/ puts scripts/ on sys.path, not the repo root.
sys.path.insert(0, str(REPO_ROOT))

import psycopg  # noqa: E402
from psycopg import sql  # noqa: E402

from ingestion.load_staging import StagingError, connect_from_environment  # noqa: E402
from simulator.persistence import load_from_json  # noqa: E402
from simulator.sprint_report import compute_sprint_report  # noqa: E402

TABLE = "rpt_sprint_metrics"
COLUMNS = {
    "committed": "committed_points",
    "scope_added": "scope_added_points",
    "completed": "completed_points",
    "hit": "is_hit",
    "bug_count": "bug_count",
    "total_count": "issue_count",
}
"""Value reported by sprint_report -> the warehouse column holding it."""

EXIT_OK, EXIT_MISMATCH, EXIT_CANNOT_RUN = 0, 1, 2


def answer_key(raw_data_dir: Path) -> tuple[dict[str, str], dict[tuple[str, str], dict]]:
    """Team key -> name, and (team key, sprint name) -> the answer key's figures."""
    collector = load_from_json(raw_data_dir)
    keys = {team.team_id: team.key for team in collector.teams}
    expected = {}
    for sprint in collector.sprints:
        report = compute_sprint_report(sprint, collector)
        expected[(keys[sprint.team_id], report["name"])] = {value: report[value] for value in COLUMNS}
    return {team.key: team.name for team in collector.teams}, expected


def warehouse_rows(conn: psycopg.Connection, schema: str) -> list[tuple]:
    columns = sql.SQL(", ").join(map(sql.Identifier, ("team_key", "sprint_name", *COLUMNS.values())))
    return conn.execute(
        sql.SQL("select {} from {}").format(columns, sql.Identifier(schema, TABLE))
    ).fetchall()


def sprint_number(sprint: tuple[str, str]) -> tuple[str, int, str]:
    """Sort key: "Sprint 2" before "Sprint 10"."""
    team, name = sprint
    digits = name.rsplit(" ", 1)[-1]
    return team, int(digits) if digits.isdigit() else 0, name


def shown(value: object) -> str:
    return str(int(value)) if isinstance(value, Decimal) and value == int(value) else str(value)


def compare(expected: dict[tuple[str, str], dict], rows: list[tuple]) -> dict[tuple[str, str], list[str]]:
    """Sprint -> what differs, for every sprint that does not match exactly."""
    actual: dict[tuple[str, str], list[dict]] = {}
    for team, name, *values in rows:
        actual.setdefault((team, name), []).append(dict(zip(COLUMNS, values)))

    problems: dict[tuple[str, str], list[str]] = {}
    for sprint in expected.keys() | actual.keys():
        found = actual.get(sprint, [])
        if sprint not in expected:
            problems[sprint] = ["is in the warehouse but not in the answer key"]
        elif not found:
            problems[sprint] = [f"is missing from {TABLE}"]
        elif len(found) > 1:
            problems[sprint] = [f"has {len(found)} rows in {TABLE}, expected 1"]
        else:
            wrong = [
                f"{value} ({column}): expected {shown(expected[sprint][value])}, found {shown(found[0][value])}"
                for value, column in COLUMNS.items()
                if found[0][value] != expected[sprint][value]
            ]
            if wrong:
                problems[sprint] = wrong
    return problems


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(prog="python scripts/reconcile.py", description=__doc__.splitlines()[0])
    parser.add_argument("--schema", default="marts", help=f"schema holding {TABLE} (default: marts)")
    args = parser.parse_args(argv)
    raw_data_dir = Path(os.environ.get("AAP_RAW_DATA_DIR") or REPO_ROOT / "raw_data")

    try:
        names, expected = answer_key(raw_data_dir)
    except FileNotFoundError as exc:
        print(f"Cannot reconcile: {exc}. Generate it with `uv run python scripts/generate_raw_data.py`.", file=sys.stderr)
        return EXIT_CANNOT_RUN
    if not expected:
        print(f"Cannot reconcile: {raw_data_dir} holds no sprint.", file=sys.stderr)
        return EXIT_CANNOT_RUN

    try:
        with connect_from_environment() as conn:
            conn.execute("set default_transaction_read_only = on")
            info = conn.info
            print(f"{args.schema}.{TABLE} in {info.dbname} on {info.host}:{info.port}")
            print("against simulator/sprint_report.py on the raw data", flush=True)
            rows = warehouse_rows(conn, args.schema)
    except (StagingError, psycopg.Error) as exc:
        print(f"Cannot reconcile: {exc}".rstrip(), file=sys.stderr)
        print("Is Postgres up, and has `python -m pipeline.run` built the warehouse?", file=sys.stderr)
        return EXIT_CANNOT_RUN

    problems = compare(expected, rows)
    sprints = expected.keys() | {(team, name) for team, name, *_ in rows}
    for team in dict.fromkeys([*names, *(team for team, _ in sorted(sprints))]):
        own = [sprint for sprint in sprints if sprint[0] == team]
        matching = sum(sprint not in problems for sprint in own)
        print(f"  {team}  {names.get(team, '?'):<8} {matching} of {len(own)} sprints match")
    for sprint in sorted(problems, key=sprint_number):
        for problem in problems[sprint]:
            print(f"MISMATCH {sprint[0]} {sprint[1]}: {problem}")
    print(f"{len(sprints) - len(problems)} of {len(sprints)} sprints reconciled")
    return EXIT_MISMATCH if problems else EXIT_OK


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
