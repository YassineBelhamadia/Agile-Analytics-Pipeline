# v1 hardening: run state

Written as the run goes, so it can be resumed. Plan: [`etl-plan.md`](etl-plan.md#v1-hardening-get-v1-ready-to-present). Branch: `feat/v1-hardening`, from `main` at `b51a173`. Started 2026-12-09.

## Blocks

| Block | Status | Commit |
|---|---|---|
| 1. The repo tells the truth | done | this commit |
| 2. Visible reconciliation | done | this commit |
| 3. Honest limits, robust test | not started | |
| 4. Journey PDF | not started | |
| 5. CI (step 5.4, optional) | not started | |

## Check results

**Block 1** (2026-12-09)
- `uv sync` exit 0; `uv.lock` unchanged.
- `grep -rniE "planned, not started|planned, empty|Hello from" README*.md src CLAUDE.md`: nothing.
- Relative links in the changed pages: 284 checked, 0 broken.
- README parity, scripted: 12 sections each, same table rows, bullets, link targets and numbers; bash commands identical.
- The report has 5 pages (read from the `.pbix` archive): Health, Delivery & capacity, Predictability, Flow & quality, About the data.
- `CLAUDE.md`: 121 lines.

**Block 2** (2026-12-09)
- `uv run --env-file .env python scripts/reconcile.py` on the real warehouse (`aap_warehouse`, read only): 12 of 12 per team, `36 of 36 sprints reconciled`, exit 0.
- Sabotage test: one `completed_points` +1 in `marts_test` gives exit 1 naming PHX Sprint 3, then 35 of 36; the removed row is reported as missing.
- Full suite: **143 passed, 0 skipped**, 2860.46 s (47 min 40 s). Normal order. **New pytest count: 143** (was 140). Sabotage functions: 35 (was 34). Fast subset: 58 (was 57).
- `pipeline.run` into a throwaway database `aap_demo_check` (dropped afterwards): exit 0, `PASS=254`, 98.3 s, then reconcile 36 of 36. Its output is in `docs/demo.md`.
- Demo steps 1 and 4 run as written against the real warehouse (step 4 read only): `Healthy`, and the three expected rows.
- Links: 575 checked, 0 broken. README parity: 0 differences. `CLAUDE.md`: 122 lines.

## Decisions taken

- `reconcile.py` exits 2 when it cannot compare (not 1), so "no database" is never read as a mismatch. Same convention as `pipeline.run` (D-046).
- Added D-049 for keeping the reconciliation as a separate command. Decisions go from 48 to 49, which makes a second typed number in the dashboard out of date.
- The demo's pipeline output was captured in a throwaway database, so the real `aap_warehouse` was not rebuilt.

- The shell holds no `POSTGRES_*` or `AAP_*` variable, so `--env-file .env` reaches the real warehouse on port 5433. Postgres was already up at the start.

## Problems met

- The machine was about 8 times slower than in earlier sessions (a 20-million-step Python loop took 9.6 s; plugged in, idle, normal reported clock). Timings from this run are not comparable with earlier ones, and no public timing was replaced with them.

- A command containing `git config` (reading `core.hooksPath`) was refused by the permission rules. It was not retried another way. Only the hook test script was rerun.

## Noticed, not changed (outside the task)

- The dashboard's headline sentences are typed text, and some state findings more strongly than the data supports (Predictability: added work "2.8x more" late; Flow: Nomad's bugs per story "almost doubled", work "waits ~38 days"). Block 3 puts the limits in the docs; the `.pbix` is not edited.
- The dashboard still says "140 Python tests" and "48 modelling decisions".

- `CLAUDE.md` says the ingestion client maps Jira's custom fields; the mapping is in `ingestion/parse.py` (walkthrough, known gap 3).
- The README author email (`...28@gmail.com`) differs from the one in `pyproject.toml` (`...02@gmail.com`). Both were left as they were.

## Assumptions

- Also fixed, though not listed: both READMEs still said "18 of the 28 hook cases fail" without the hooks. Rerun: 30 pass with the hooks, 19 fail without.
- Added `pipeline-walkthrough.md` to the documentation list of both READMEs, so the new dashboard row has a page to point to.

## Uncommitted changes

None after the block 2 commit.

## Next step

Block 3: the time-zone fix in `tests/test_staging.py`, three runs of the SIGTERM-during-dbt test, the Q3 and Q5 limits, the limits list in `docs/demo.md`.
