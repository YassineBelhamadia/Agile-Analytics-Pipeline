# v1 hardening: run state

Written as the run goes, so it can be resumed. Plan: [`etl-plan.md`](etl-plan.md#v1-hardening-get-v1-ready-to-present). Branch: `feat/v1-hardening`, from `main` at `b51a173`. Started 2026-12-09.

## Blocks

| Block | Status | Commit |
|---|---|---|
| 1. The repo tells the truth | done | this commit |
| 2. Visible reconciliation | not started | |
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

## Decisions taken

- The shell holds no `POSTGRES_*` or `AAP_*` variable, so `--env-file .env` reaches the real warehouse on port 5433. Postgres was already up at the start.

## Problems met

- A command containing `git config` (reading `core.hooksPath`) was refused by the permission rules. It was not retried another way. Only the hook test script was rerun.

## Noticed, not changed (outside the task)

- `CLAUDE.md` says the ingestion client maps Jira's custom fields; the mapping is in `ingestion/parse.py` (walkthrough, known gap 3).
- The README author email (`...28@gmail.com`) differs from the one in `pyproject.toml` (`...02@gmail.com`). Both were left as they were.

## Assumptions

- Also fixed, though not listed: both READMEs still said "18 of the 28 hook cases fail" without the hooks. Rerun: 30 pass with the hooks, 19 fail without.
- Added `pipeline-walkthrough.md` to the documentation list of both READMEs, so the new dashboard row has a page to point to.

## Uncommitted changes

None after the block 1 commit.

## Next step

Block 2: `scripts/reconcile.py`, its tests and `docs/demo.md`.
