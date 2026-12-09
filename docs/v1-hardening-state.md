# v1 hardening: run state

Written as the run goes, so it can be resumed. Plan: [`etl-plan.md`](etl-plan.md#v1-hardening-get-v1-ready-to-present). Branch: `feat/v1-hardening`, from `main` at `b51a173`. Started 2026-12-09.

## Blocks

| Block | Status | Commit |
|---|---|---|
| 1. The repo tells the truth | done | `8083364` |
| 2. Visible reconciliation | done | `0e856e7` |
| 3. Honest limits, robust test | done | `551112c` |
| 4. Journey PDF | done | this commit |
| 5. CI (step 5.4, optional) | committed; **GitHub run pending** (Yassine pushes) | `45985d0`; journey updated in `docs: add CI to the journey report` |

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

**Block 3** (2026-12-09)
- `test_values_survive_the_round_trip` reproduced before the fix: with `PGTZ=Africa/Casablanca`, `13 == 14` (sprint of 2024-03-04 to 2024-03-18, across Morocco's clock change). After converting both instants to UTC: passes with `PGTZ=UTC` and with `PGTZ=Africa/Casablanca`.
- `test_sigterm_during_the_dbt_build_exits_143_and_stops_dbt`: run three times here, passed 3 of 3 (about 56 s each). Left unchanged. The failure seen in the review sandbox was not reproduced and its cause was not investigated.
- Full suite: **143 passed, 0 skipped**, in reverse order with `PGTZ=Africa/Casablanca`, 2799.98 s (46 min 40 s).
- Numbers added to the docs, each from a query run on the real warehouse (read only); the SQL is in `docs/metrics/q3-breach-rate.md`, `docs/metrics/q5-bug-to-story.md` and `docs/demo.md`:
  - Q3, resolved issues: committed 241, 9.8 days given, 6.9 taken (7.8 and 5.5 working days), 19.5% late; scope added 72, 5.0 given, 7.8 taken (4.0 and 5.4 working), 54.2% late. Per type in the page. Nomad 34.8% (8 of 23) against 28.6% (18 of 63).
  - Q5, Nomad cumulative ratio: 0.43 before Sprint 1, 0.38 after Sprint 1, peak 0.89 at Sprint 8, 0.79 at Sprint 12. Per sprint 4 to 6 Stories, 1 to 8 Bugs, ratio 0.25 to 1.60.
  - To Do: 320 completed first stays, median 912.5 h; 99.3% of the time passes before the issue joins its first sprint (median 906.1 h).
- Links: 48 checked in the new pages, 0 broken.

**Block 4** (2026-12-09)
- Build command, from the repo root, no arguments: `uv run --with reportlab==5.1.3 python scripts/build_journey_pdf.py`. Prints `Wrote docs/journey/aap-journey.pdf: 16 pages`. reportlab is a one-off (`--with`); `pyproject.toml` and `uv.lock` unchanged.
- **16 pages** (A4): title page, contents with page numbers, 7 sections, appendix. Page numbers in the footer of every page but the title page. PDF outline (bookmarks) for every section.
- Deterministic: built twice, same MD5 (`b9d650e65f9bb97995bc565cd864b5b4`). reportlab's invariant mode fixes the dates (metadata shows 2000-01-01).
- Every page rendered to PNG with PyMuPDF (`uv run --no-project --with pymupdf`, in the scratchpad; `pdftoppm` is not installed) and looked at, plus a 170 dpi close-up of the diagram. After three builds: no cut-off table or diagram, no raw Markdown, no blank page, accents correct.
- Text extraction (PyMuPDF): `Université`, `Faculté`, `×`, `−`, `±`, `–` present; no `**`, no backticks, no `|---`, no `##`, no `[TOC]`, no `pagebreak`; the word "Claude" appears nowhere in the PDF text or the Markdown.
- Diagram: drawn by the script as vector graphics (Graphviz is not installed), following the README's Mermaid flowchart; dashed lines for the independent checks.
- Appendix: 49 entries found in `docs/decisions.md` (`grep -c '^## D-0'`), D-001 to D-049. A script compared the appendix's 49 dates with the first date of each entry: 0 differences.
- Relative links in `aap-journey.md`: 2, both resolve. Links added to the READMEs (`docs/journey/aap-journey.pdf`, `docs/journey/aap-journey.md`) resolve.
- `CLAUDE.md`: 123 lines.

Spot checks (claim in the report, source, result):

| # | Claim | Source checked | Result |
|---|---|---|---|
| 1 | 49 decisions, D-001 to D-049 | `grep -c '^## D-0' docs/decisions.md`; scripted date comparison of all 49 appendix rows | 49; 0 date differences |
| 2 | 143 pytest tests | `uv run python -m pytest --collect-only -q` (collection only, no database) | `143 tests collected` |
| 3 | 229 dbt data tests | `dbt ls --resource-type test` with target and log paths in the scratchpad (parses the project, no connection) | 229 tests listed |
| 4 | Seed 22 gives 3 teams, 12 users, 36 sprints, 530 issues, 1,488 transitions, 320 memberships, 36 capacity rows; 320 issues with a due date, 210 without | `simulator/clock.py:33` (`SEED = 22`); `len()` of each file in `raw_data/` | all equal |
| 5 | Breach, resolved only: Story 20.4%, Task 28.9%, Bug 38.8% | Recomputed from `raw_data/issues.json` (resolution day > due date) | 31/152, 22/76, 33/85: 20.4, 28.9, 38.8 |
| 6 | The calendar-day rule changes 17 of the 36 sprints | `tests/test_metrics.py:57` (`CALENDAR_DAY_MISMATCHES = 17`); `docs/etl/04-metrics.md`, gate run 4.1 (PHX 8, ATL 5, NMD 4) | confirmed |
| 7 | 65 issues and 343 points finish after their sprint | `tests/test_metrics.py:308-311`, assertion `(343, 65)` | confirmed |
| 8 | Final crf 0.35 / 0.29 / 0.22 (Phoenix, Nomad, Atlas) | `simulator/personalities.py` lines 98 (PHX), 172 (NMD), 135 (ATL) | confirmed |
| 9 | Commit `9170e54`, 2026-10-11, fixed the sprint report; `256cc1f` changed SEED 11 to 22 | `git show -s 9170e54`; `git show 256cc1f` body (`SEED 11 -> 22`) | confirmed |
| 10 | D-001 dated 2026-09-17 = the decision-log commit; D-049 dated 2026-12-09; 58 commits from 2026-09-16 to 2026-12-09 | `docs/decisions.md`; `git show -s 03e7a39` (2026-09-17); `git log --oneline \| wc -l` | confirmed |

"Not recorded" gaps listed in the report (section 7):
- why SimPy (option A) was chosen over B after the log leaned toward B (D-002);
- the alternatives weighed for each locked stack tool (D-005);
- the options and reason for the fixed status IDs (D-013) and the options for the due-date rule (D-015);
- any alternative to ground truth vs. views (D-004);
- why landing is files rather than `jsonb` (D-018), and why staging has no foreign keys beyond "dbt tests check relationships" (D-019);
- the end of the early decision log's section 7, cut off in the commit that added it;
- a commit of its own for calibration pass 1 (its figures exist only in the domain model text written with pass 2);
- why seed 11 was the first seed, and where the calibration target bands come from;
- the first version of the dashboard, and why it was rebuilt;
- time spent per session, and the project's target date ("to be set");
- the cause of the slow machine and of the SIGTERM test failure seen once in a review sandbox.

**Block 4, checked by the lead** (2026-12-09)
- The block was delegated to one Opus subagent, which did not commit. The lead rebuilt the PDF with `uv run --with reportlab==5.1.3 python scripts/build_journey_pdf.py`: 16 pages, same MD5 as the agent's build (`b9d650e65f9bb97995bc565cd864b5b4`), so the build is reproducible.
- Text scan of the PDF: 0 mentions of an AI tool, 0 raw Markdown leftovers, accents correct (Université, Faculté, ×), 31 bookmarks, table of contents with page numbers.
- All 16 pages rendered to PNG and looked at by the lead: nothing cut off. Pages 8 and 14 are mostly white space because every top-level section starts on a new page.
- Ten claims re-checked by the lead against their sources (separate from the agent's ten): 58 commits at `551112c` from 2026-09-16 to 2026-12-09; hashes and dates `03e7a39` (2026-09-17), `9170e54` (2026-10-11), `256cc1f` (2026-10-11), `bf54cff` (2026-10-16), `7484e56` (2026-09-22); personality crf values 0.35 / 0.22 / 0.29 in `simulator/personalities.py`; 4 pipeline sabotage tests that expect exit 3; Atlas scope added 90 on 139 committed points (65%) from `rpt_sprint_metrics`; 65 issues, 343 points, 28.1% finishing after their sprint (`rpt_q1_velocity`); sprint hits 5 / 6 / 9; "byte for byte" seed reproduction stated in `domain-model.md`; D-001 dated 2026-09-17 and D-025 dated 2026-10-30; Nomad PTO share 10.3% (`rpt_q6_team_portfolio`). All match.
- The agent's own ten spot checks and its "not recorded" list are in the sections below.

**Block 5** (2026-12-09)
- `.github/workflows/ci.yml`: push and pull_request, `ubuntu-24.04`, `postgres:18.6` service container, `uv sync`, `generate_raw_data.py`, both verify scripts, full pytest, and a guard that fails the job on any `SKIPPED` line. Action versions pinned to commits looked up on GitHub: `actions/checkout` v7.0.1 (`3d3c42e5`), `astral-sh/setup-uv` v10.3.3 (`68559e99`; the latest, v10.4.2, was 6 days old, so a six-week-old release was chosen). uv pinned to 0.13.6.
- Workflow file parses (PyYAML): 1 job, 6 steps.
- Skip guard proven: the same step on one Postgres test without `POSTGRES_*` prints the error and exits 1.
- Local gate: the workflow's own commands (extracted from the file), run in a fresh clone of `b3f013c` (no `raw_data/`, `landing/`, `.env` or `.venv`), with the workflow's environment variables, against a throwaway `postgres:18.6` container started with `docker run --rm` on port 5436 (the only difference from the workflow). Exit 0; `ALL CHECKS PASSED`, `ALL APP CHECKS PASSED`; **143 passed, 0 skipped**, 2,622.95 s; whole script 2,699 s. The container was stopped, and the Docker volume list is identical before and after. The real warehouse (port 5433) was not used.

**What Yassine must check on GitHub** (the run has not happened):
1. Push `feat/v1-hardening` (or open a pull request) and open the Actions tab: the `CI` run is green and its log ends with `143 passed` and no `SKIPPED` line.
2. Confirm the Postgres service container was healthy before the first Postgres test, and note the run time (the suite took about 6 minutes on a normal-speed machine).
3. The sabotage on GitHub: a throwaway branch that breaks one assertion makes the run red on that test. Delete the branch afterwards and do not merge it.
4. The README badge shows "no status" until a run on `main` exists; it points at `ci.yml` on `main`.
5. If the run fails on something that passed here, the likely places are the runner image, the uv cache, or the service container's host and port.

**Journey update after CI** (2026-12-09)
- CI sentences updated in `docs/journey/aap-journey.md`: header commit `45985d0`, 60 commits (`git rev-list --count 45985d0`), the hardening list, known limits, what comes next. Rebuilt: 16 pages, 2 builds with the same MD5 (`26652cd51a91ff4b119ab55adc43d5f3`).
- Pages whose text changed (1, 5, 7, 8, 12, 13) were rendered and looked at: nothing cut off. 0 mentions of an AI tool, 0 raw Markdown, table of contents unchanged.

## Decisions taken

- `reconcile.py` exits 2 when it cannot compare (not 1), so "no database" is never read as a mismatch. Same convention as `pipeline.run` (D-046).
- Added D-049 for keeping the reconciliation as a separate command. Decisions go from 48 to 49, which makes a second typed number in the dashboard out of date.
- The demo's pipeline output was captured in a throwaway database, so the real `aap_warehouse` was not rebuilt.

- The shell holds no `POSTGRES_*` or `AAP_*` variable, so `--env-file .env` reaches the real warehouse on port 5433. Postgres was already up at the start.

- Block 4: reportlab with a small Markdown parser of my own, rather than a Markdown library or WeasyPrint: it works offline from the uv cache, needs no system library, and draws the diagram as vector graphics. The supported subset is documented at the top of `scripts/build_journey_pdf.py`. reportlab is pinned in the command (`==5.1.3`) so the build stays reproducible.
- Block 4: the report names no AI tool and does not name the project-context file by its file name (it contains the word the hooks reject); it says "a standing project-context file".
- Block 4: decisions that the repo records as mine (reviews, choices at session start) are written as "I chose" / "I confirmed"; the building work is written without claiming who typed it.

## Problems met

- The machine was about 8 times slower than in earlier sessions (a 20-million-step Python loop took 9.6 s; plugged in, idle, normal reported clock). Timings from this run are not comparable with earlier ones, and no public timing was replaced with them.

- A command containing `git config` (reading `core.hooksPath`) was refused by the permission rules. It was not retried another way. Only the hook test script was rerun.

- Q3 and README wording: added "partly because it gets about half the time before its due date" to the Q3 headline row of both READMEs.

- Block 4: the first build put the "1.3 Architecture" heading alone at the bottom of page 3, left a near-empty page after a split table, and a blank page after a full page. Fixed by keeping the heading with the diagram, removing one page break, and using a page break that is skipped at the top of a page. No other problem; the PyPI downloads (`reportlab`, `pymupdf`) worked.
- Block 4: an untracked `.github/` directory was already in the working tree when block 4 started. It is not from block 4 and was left untouched.

## Noticed, not changed (outside the task)

- The dashboard's headline sentences are typed text, and some state findings more strongly than the data supports (Predictability: added work "2.8x more" late; Flow: Nomad's bugs per story "almost doubled", work "waits ~38 days"). Block 3 puts the limits in the docs; the `.pbix` is not edited.
- The dashboard still says "140 Python tests" and "48 modelling decisions".

- `CLAUDE.md` says the ingestion client maps Jira's custom fields; the mapping is in `ingestion/parse.py` (walkthrough, known gap 3).
- The README author email (`...28@gmail.com`) differs from the one in `pyproject.toml` (`...02@gmail.com`). Both were left as they were.

## Assumptions

- Also fixed, though not listed: both READMEs still said "18 of the 28 hook cases fail" without the hooks. Rerun: 30 pass with the hooks, 19 fail without.
- Added `pipeline-walkthrough.md` to the documentation list of both READMEs, so the new dashboard row has a page to point to.

- Block 4: "first person singular" is Yassine. Dates are commit dates or `decisions.md` dates only. Section titles give date ranges from `git log`.
- Block 4: the report says 16 pages nowhere in its own text, and the README lines do not give a page count, so a rebuild with a different length does not make them wrong.
- Block 4: the reconcile output quoted in the report is the one recorded in `docs/demo.md`; the warehouse was not queried for this block.

## Uncommitted changes

None. `git status` is clean after the last commit.

## Next step

The run is finished: blocks 1 to 4 and block 5 are committed, with their gates passing. What is left is Yassine's:

1. **Push `feat/v1-hardening`** and read the first CI run (the checklist is under "What Yassine must check on GitHub", above). Delete the sabotage branch afterwards.
2. **Dashboard text** (the `.pbix` was not edited). Typed numbers: "140 Python tests pass" is now **143**; "48 modelling decisions logged" is now **49**. The "229 dbt data tests" and "36 of 36 reconciled" lines are still true, and `scripts/reconcile.py` is the live proof of the second.
3. **Dashboard sentences stronger than the data** (each is explained in `docs/demo.md`, "Limits to say out loud"): Predictability "Added work misses its due date 54% of the time, 2.8x more than committed work (20%)" (the numbers are right; the gap is partly built into the due-date rule); Flow "Work waits ~38 days before anyone starts it" (99.3% of that is time before the issue joins a sprint); Flow "Nomad's bugs per story almost doubled" (the cumulative ratio peaks at 0.89 at Sprint 8, then falls to 0.79); Health "each struggles for a different reason" (the reasons are simulator parameters).
4. **Email.** The READMEs use `yassinebelhamadia28@gmail.com`, `pyproject.toml` has `yassinebelhamadia02@gmail.com`. Both were left as they were.

Docker volumes at the end of this run: `aap-warehouse_pgdata` (the real warehouse) and four `tp-hadoop_*` volumes, which belong to another project and were not touched. This run created none, and no `aap-cleanrun` or `aap-sigterm` volume remains.
