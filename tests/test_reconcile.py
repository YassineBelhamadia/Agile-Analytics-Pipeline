"""scripts/reconcile.py, run as a real process (v1 hardening, block 2).

The passing case reads the shared warehouse (`built_warehouse`, read only).
The sabotage changes a value in its own throwaway schema, marts_test, built by
the `warehouse` fixture and dropped afterwards. The real marts are never touched.
"""

from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path

import pytest
from psycopg import sql

from conftest import SHARED_DATABASE
from ingestion import load_staging as loader
from test_dbt import MARTS, run_dbt, warehouse  # noqa: F401  (fixture)

SCRIPT = Path(__file__).resolve().parent.parent / "scripts" / "reconcile.py"


def reconcile(env: dict[str, str]) -> subprocess.CompletedProcess:
    return subprocess.run(
        [sys.executable, str(SCRIPT), "--schema", MARTS], env=env, capture_output=True, text=True
    )


@pytest.mark.postgres
def test_every_sprint_reconciles_with_the_answer_key(built_warehouse) -> None:
    result = reconcile(os.environ | {"POSTGRES_DB": SHARED_DATABASE})
    assert result.returncode == 0, result.stdout + result.stderr
    lines = result.stdout.splitlines()
    assert lines[-4:] == [
        "  PHX  Phoenix  12 of 12 sprints match",
        "  ATL  Atlas    12 of 12 sprints match",
        "  NMD  Nomad    12 of 12 sprints match",
        "36 of 36 sprints reconciled",
    ]
    assert "MISMATCH" not in result.stdout
    assert os.environ["POSTGRES_PASSWORD"] not in result.stdout + result.stderr


@pytest.mark.postgres
def test_sabotage_a_changed_value_fails_the_reconcile_script(warehouse, tmp_path: Path) -> None:
    """One completed_points raised by 1, then one sprint removed: exit 1, naming the sprint, the value and both figures."""
    assert run_dbt(tmp_path, "run").returncode == 0
    table = sql.Identifier(MARTS, "rpt_sprint_metrics")
    sprint = sql.SQL("team_key = 'PHX' and sprint_name = 'Sprint 3'")
    before = warehouse.execute(
        sql.SQL("update {t} set completed_points = completed_points + 1 where {w} returning completed_points - 1").format(
            t=table, w=sprint
        )
    ).fetchone()[0]

    result = reconcile(os.environ.copy())
    assert result.returncode == 1, result.stdout + result.stderr
    assert f"MISMATCH PHX Sprint 3: completed (completed_points): expected {int(before)}, found {int(before) + 1}" in result.stdout
    assert "  PHX  Phoenix  11 of 12 sprints match" in result.stdout
    assert result.stdout.splitlines()[-1] == "35 of 36 sprints reconciled"

    warehouse.execute(sql.SQL("delete from {t} where {w}").format(t=table, w=sprint))
    result = reconcile(os.environ.copy())
    assert result.returncode == 1
    assert "MISMATCH PHX Sprint 3: is missing from rpt_sprint_metrics" in result.stdout


def test_reconcile_without_a_database_exits_2_and_says_why(tmp_path: Path) -> None:
    """It could not compare anything: not a pass, and not reported as a mismatch."""
    env = {k: v for k, v in os.environ.items() if k not in loader.REQUIRED_ENV}
    result = reconcile(env)
    assert result.returncode == 2
    assert "POSTGRES_HOST" in result.stderr
    assert "reconciled" not in result.stdout
