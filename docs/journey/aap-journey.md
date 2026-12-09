# Agile Analytics Pipeline: decisions and journey

Why the project is built the way it is, and how it got there. A report written from the repository's own records: the docs, the code, the git history and the state file of the v1 hardening run.

Yassine Belhamadia. Master IA et Innovation Digitale, Université Mohammed V de Rabat, Faculté des Sciences.

Written on 2026-12-09, on branch `feat/v1-hardening` (after commit `45985d0`). The PDF is built from [`aap-journey.md`](aap-journey.md) by [`scripts/build_journey_pdf.py`](../../scripts/build_journey_pdf.py).

<!-- pagebreak -->

[TOC]

<!-- pagebreak -->

## 1. The problem and what v1 delivers

### 1.1 The problem

Jira's built-in reports (velocity chart, sprint report, burndown) are scoped to one board at a time. A cross-team portfolio view needs paid add-ons. Jira also has no notion of capacity: it does not know how many people a team had in a sprint, or how many days they were away. Two teams with the same velocity are not equivalent if one of them lost a fifth of its time to leave.

My project builds the missing layer. It blends Jira delivery data with capacity data (headcount and days off per team and sprint) across several teams, in one warehouse, and answers six business questions about delivery against capacity. It is the data engineering deliverable of my internship at ISICOD, and a portfolio piece for junior data and analytics engineering roles. Every design choice is recorded with the options I rejected, because the project has to hold up in an interview.

I had no access to real company Jira data. So the data is simulated, and it is served through a mock of Jira's real REST contract. Section 3.1 explains why.

### 1.2 What v1 delivers

- **A simulated source system.** A SimPy discrete-event simulation of three teams with different working styles (Phoenix, Nomad, Atlas) over 12 two-week sprints each. With the shipped seed, 22, it produces 3 teams, 12 users, 36 sprints, 36 capacity rows, 530 issues, 1,488 status transitions and 320 sprint memberships. 320 issues have a due date and 210 do not.
- **A mock Jira API.** A FastAPI app that serves that ground truth in Jira's REST shapes (token paging on search, offset paging elsewhere, story points in `customfield_10016`, two timestamp styles), plus a `/capacity` endpoint of my own design.
- **An ETL.** An extraction client that lands every response page untouched with a manifest (579 files), a staging loader that fills 8 typed Postgres tables in one transaction, and a dbt project: 8 `stg` views, a star schema of 4 dimensions and 3 facts, and 10 `rpt_` tables that answer the six questions.
- **One command.** `python -m pipeline.run` takes an empty database to the built and tested tables, starts and stops the mock API itself, and checks after each stage that no row was lost.
- **A Power BI dashboard** of five pages on the `rpt_` tables.
- **Proof.** The sprint metrics equal an independent answer key (`simulator/sprint_report.py`) on all 36 sprints. Staging equals the ground truth row by row. 143 pytest tests, 229 dbt data tests and 30 hook tests pass, and 35 sabotage tests show that the checks can fail. `scripts/reconcile.py` prints the sprint reconciliation for anyone to see.
- **A decision log** of 49 entries, D-001 to D-049 (`docs/decisions.md`).

### 1.3 Architecture

```diagram:architecture
Simulator (SimPy) --> raw_data/ (ground truth JSON)
raw_data/ --> Mock Jira API (FastAPI, plus /capacity)
Mock Jira API --> Extraction client (HTTP: auth, paging, retries)
Extraction client --> landing/ (raw pages + manifest)
landing/ --> Postgres staging (8 typed tables)
Postgres staging --> dbt stg (8 views)
dbt stg --> dbt marts (star schema + rpt_ tables)
dbt marts --> Power BI dashboard (5 pages)
raw_data/ -.-> independent checks (pytest, sprint_report.py, reconcile.py) -.-> staging and marts
```

Solid arrows are the data flow. The dashed lines are the independent checks: they read `raw_data/` directly, without the API or the pipeline's code, and compare it with the warehouse. The diagram follows the Mermaid source in the README.

| Stage | What it does | Code |
|---|---|---|
| Simulation | Generates the ground truth for 3 teams over 12 sprints each (seed 22) | `simulator/`, `scripts/generate_raw_data.py` |
| Mock Jira API | Serves the ground truth in Jira's REST shape, plus `/capacity` | `mock_api/` |
| Extraction | Pages through every endpoint and lands each response untouched, with a manifest | `ingestion/client.py`, `ingestion/extract.py` |
| Staging | Parses the landed pages into 8 typed tables, in one transaction | `ingestion/parse.py`, `ingestion/load_staging.py` |
| dbt star schema | Renames in `stg` views, then 4 dimensions and 3 facts in `marts` | `dbt/models/staging/`, `dbt/models/marts/` |
| Metrics | Sprint metrics and the six questions, as 10 `rpt_` tables | `dbt/models/metrics/` |
| One-command run | Runs every stage, starts and stops the mock API, checks counts between stages | `pipeline/` |
| Dashboard | Power BI report, 5 pages | `dashboard/AAP_dashboard.pbix` |

### 1.4 The six questions and what the data says

Results from the shipped dataset (seed 22), from the READMEs and the metric pages in `docs/metrics/`.

| # | Question | Headline result |
|---|---|---|
| 1 | Story points finished per sprint, and the trend | Phoenix 42.4, Nomad 18.9, Atlas 11.8 points per sprint. 343 points (28.1% of all completed) finish after their sprint ends and count in no sprint. |
| 2 | Delivery for the capacity a team actually had | 0.87, 0.53 and 0.41 points per available person-day (Phoenix, Nomad, Atlas). The gap mostly reflects how many hours a point costs in each team. |
| 3 | How often work finishes after its due date | Resolved only: Story 20.4%, Task 28.9%, Bug 38.8%. 3 issues are open and overdue at the end of the data. Scope-added work is late far more often, partly because it gets about half the time. |
| 4 | Time spent in each status | Median 74.8 h in In Progress, 4.6 h in Code Review, 19.0 h in QA (calendar hours). To Do (912.5 h) is mostly backlog wait. |
| 5 | Bugs created per Story, over time | Nomad 0.79, Phoenix 0.68, Atlas 0.25. |
| 6 | The teams side by side, size taken into account | Phoenix delivers the most per person-day but hits its commitment least often (5 of 12). Atlas hits most often (9 of 12) but has the highest breach rate (33.3%). Nomad loses the most time to PTO (10.3%). |

## 2. The journey

Dates are commit dates from `git log`. The project has 60 commits, from 2026-09-16 to 2026-12-09.

### 2.1 First choices (2026-09-16 to 2026-09-17)

The repository started on 2026-09-16. On 2026-09-17 I added a decision log (`docs/decision-log.md`, commit `03e7a39`). It records the first and most important choices, and the arguments against the easier options: why not a public Jira instance, why not an LLM-written CSV, why not real Jira Cloud fed with generated data, why a simulation instead of naive randomness, and why a mock API instead of reading files. It also fixes the six business questions and keeps "why" questions out of scope, because Jira-shaped data can show a pattern but cannot support a causal claim. The same day, the simulator was scaffolded from the domain model.

### 2.2 The simulator (2026-09-21 to 2026-09-22)

The simulator was built in small commits: a working-hours clock, a data collector, a single-issue lifecycle with a QA rework loop, issue arrivals with developers as a contended resource, the Epic and Story hierarchy, then sprint planning, scope creep and PTO-driven capacity variance. Then per-team personalities (pace, bug share, rework, PTO, how boldly a team commits) and multi-team concurrent execution, and JSON persistence with a `run_simulation()` entry point.

**What went wrong.** The domain model had drifted from the code. On 2026-09-22 I corrected it to match what the generator actually did (commit `7484e56`): only Epic links are generated (no Story to Task links), capacity is tied to a team and a sprint (not to the team only), and "completed" reads `resolutiondate` rather than the transition to Done.

### 2.3 Serializers, the sprint report bug and two calibration passes (2026-10-11)

On 2026-10-11 the Jira-shaped serializers arrived, and the changelog gained Sprint items (`customfield_10020`). Those items are the only place in Jira's payload that says when an issue joined a sprint, so committed vs. scope added is derived from them.

**The sprint report date bug.** `simulator/sprint_report.py`, which later became the answer key, compared calendar days: an issue added at 14:00 on the start day counted as committed, and work resolved at 15:00 on the end day, which is really the next sprint's first morning, counted as completed in the sprint that had just ended. Commit `9170e54` switched it to exact instants: sprints start and end at 09:00, and one sprint's end is the next one's start. In the shipped data, the old rule changes 17 of the 36 sprints; the test suite keeps it as a sabotage case. Switching to timestamps lowered every team's hit rate.

**Two calibration passes.** The team personalities had been tuned under the old rule, so the capacity realization factor (crf) had to be retuned.

1. Pass 1 retuned crf from 0.42 / 0.35 / 0.28 (Phoenix, Nomad, Atlas) to 0.37 / 0.30 / 0.23 on 20 seeds. It was fragile: all teams still drew from one random stream, so retuning one team moved the others by several points, and the 20-seed averages carried about ±3 points of seed noise, as wide as the target bands. Measured on other seeds, Phoenix fell out of band.
2. **Per-team random streams** fixed the coupling (commit `256cc1f`, the same day). Each team now draws from its own numpy `Generator`, derived from the base seed and the team key, and transition IDs are numbered per team. I verified that the same seed reproduces `raw_data/` byte for byte, that changing Phoenix's crf leaves Atlas and Nomad byte-identical, and that adding a fourth team leaves the first three unchanged. Pass 2 then tuned each team alone on seeds 1 to 60 and checked it on seeds 61 to 100, never used for tuning: crf 0.35 / 0.29 / 0.22. Held out, every team stayed in its band (Phoenix 42.9%, Nomad 55.0%, Atlas 71.2%).

**The seed change.** Under the new calibration the old seed, 11, gave 50% / 42% / 58%, putting Nomad below Phoenix. I changed it to 22: of seeds 1 to 100, it is the closest to the 60-seed averages among those where Phoenix < Nomad < Atlas holds strictly. The shipped data shows 42% / 50% / 75% against averages of 43% / 53% / 73%.

### 2.4 The mock API, the stack and due dates (2026-10-13 to 2026-10-16)

The FastAPI server and its reference page came on 2026-10-13. The page (`docs/mock-api.md`) separates what was confirmed against Atlassian's published OpenAPI specs from what I assumed. Today its two verification scripts check 48 documented claims. On 2026-10-14 I added a standing project-context file, and on 2026-10-16 I recorded the locked stack and what was deferred on purpose (orchestration, and a written dbt vs. plain SQL comparison).

Also on 2026-10-16, the simulator started to generate due dates from sprint membership (commit `bf54cff`), because question 3 needs deadlines and Jira has no native SLA here. The rule is an authored policy, fixed before any breach rate was measured: Stories and Tasks are due on their sprint's last workday, Bugs 5 workdays after joining, capped at that day. The rule draws no random numbers, so every other generated value stayed byte-identical.

### 2.5 Session 1: capacity, Postgres, extraction (2026-10-20)

From here the work was organized in ETL sessions. From Session 2 on, each ran on its own branch, with one commit per plan step after its gate passed. Session 1 added the `/capacity` endpoint, Postgres 18 in Docker with a check that data survives a container recreation, and the extraction client. The client pages through every endpoint, lands each response untouched with a manifest, replaces the landing folder only after a successful run, and retries only transient errors. It came with 13 tests, including a sabotage case.

### 2.6 Session 2: staging (2026-10-23)

Session 2 started by setting up the working rules: commit hooks that enforce Conventional Commits, refuse commits on `main` and refuse pipeline code without docs, plus the commit plan (`docs/etl-plan.md`), the workflow guide and the decision log in its current form (`docs/decisions.md`). Then the staging loader: reference entities first, then issues, status transitions and sprint memberships, then a reconciliation with `raw_data/` and sabotage checks.

**What went wrong, twice.**

- **Drop and recreate.** Step 2.1 dropped and recreated the tables on every run. dbt views on staging would make `DROP TABLE` fail, and `CASCADE` would delete them silently. A step 2.1b was added after 2.1 was approved: truncate and `COPY` in one transaction, a definition check, and `--rebuild` for real schema changes (D-022).
- **Microseconds.** 2,403 of 2,651 raw timestamps differed from staging below the millisecond, because the API emits milliseconds, truncated. Exact equality would fail, a ±1 ms tolerance would hide off-by-one bugs, and rounding still failed on 1,236 values. The reconciliation applies the contract's own rule, truncation, and nothing else (D-024).

### 2.7 Session 3: the dbt star schema (2026-10-31)

Before Session 3, two fixes to `.env.example`: a `.env` copied from it lacked the API settings, so extraction failed with "Missing AAP_API_BASE_URL and AAP_API_TOKEN", and then the template URL had backslashes instead of slashes (D-025). Session 3 set up dbt Core 1.12 with a committed profile that reads every value from the environment, `stg` views, the four dimensions, the three facts and the data tests.

Two findings shaped it. A user's team is not in the API, so it is derived from assigned issues, with a test that each user has exactly one team (D-029). A transition's sprint can be read two ways, and they differ on 216 of 1,488 transitions, all after the issue's sprint ended; I confirmed the time-window rule at the 3.2 review (D-030). The sprint `complete_at` column had no source to reconcile with; the gap was found at step 3.1, and I accepted a derived rule at the 3.2 review (D-032).

### 2.8 Session 4: sprint metrics and the six questions (2026-11-01)

Step 4.1 built `rpt_sprint_metrics` and its reconciliation with the answer key: 36 of 36 sprints, all six values. The calendar-day rule returned as the sabotage case and changed 17 sprints, as expected. Steps 4.2 and 4.3 built the business-question models, each recomputed in plain Python from `raw_data/` by the tests. At session start I ruled out pandas metrics and a separate `metrics` schema (D-033). At the 4.1 review I chose the capacity formula, headcount × 10 working days − PTO days, on condition that it matched the simulator; it does (D-037).

**What went wrong.** The first full-suite run at step 4.3 gave 3 failures out of 103: Session 3 tests that edit `staging_test` now also tripped the new metric tests (one moved a transition to before its issue was created). The tests were fixed; no metric model changed. Separately, the as-of instant for "open and overdue" had been typed as a fixed value (D-020); D-036 replaced it with the latest event in the data, recomputed on every build. The English and French READMEs were written the same day.

### 2.9 Session 5: one command, faster tests, a clean run (2026-11-03 to 2026-11-06)

The Session 5 plan was detailed on 2026-11-03, and I confirmed it on 2026-11-06. The session added the one-command run with completeness checks, pytest wrappers for the mock API's verify scripts, the `is_rollup` flag, and the final docs with a clean-run acceptance.

- **Slow tests.** 103 tests took 359 s, mostly because every Postgres test rebuilt the warehouse. A shared read-only build for the 11 tests that only read cut a full run from 431.75 s to 338.97 s, with 127 and 132 tests (D-045).
- **Double counting.** Two `rpt_` tables mix totals with detail rows, and Power BI sums numeric columns by default. A boolean `is_rollup` fixes it without breaking the contract (D-047).
- **The wrong database.** The first clean-run attempt reached the existing warehouse: `POSTGRES_*` variables exported in the shell overrode the clone's `.env`. The recorded run, in a separate Compose project on port 5434, matched 46 of 46 documented counts. The run now prints its target database first (D-048).
- **SIGTERM.** A plain SIGTERM ended Python at once and left the mock API holding its port. It now takes the same cleanup path as Ctrl-C and exits 143 (D-048).

CI (step 5.4) was moved out of the session on 2026-11-06, to run on its own branch. It was written in the hardening run (section 2.11).

### 2.10 Dashboard and walkthrough (2026-11-17 to 2026-11-20)

The Power BI report was rebuilt and merged through pull request #1 (2026-11-17, merged 2026-11-18). On 2026-11-20 I added a pipeline walkthrough that maps the data flow file by file and lists its known gaps and what it could not verify.

### 2.11 The v1 hardening run (2026-12-09)

A run to get v1 ready to present, in blocks, on `feat/v1-hardening`:

1. **The repo tells the truth.** Both READMEs and the project-context file still called the dashboard empty or not started, while the `.pbix` existed; an unused console script went. The dashboard's typed text still says "140 Python tests" and "48 modelling decisions"; the `.pbix` was not edited.
2. **A visible reconciliation.** The proof that the warehouse equals the answer key lived only inside pytest, where a pass shows nothing. `scripts/reconcile.py` prints it: 12 of 12 per team, 36 of 36 sprints, exit 0 (D-049). A five-minute demo guide (`docs/demo.md`) came with it. Tests went from 140 to 143.
3. **Honest limits, a robust test.** A staging test failed when the Postgres session time zone was Africa/Casablanca (13 == 14, a sprint across Morocco's clock change); both instants are now converted to UTC. The Q3 and Q5 pages now state the limits behind their findings (section 5).
4. **This report.**
5. **CI** (step 5.4). `.github/workflows/ci.yml` runs on every push and pull request, against a `postgres:18.6` service container: `uv sync`, `generate_raw_data.py`, the two verify scripts and the full suite, and it fails the job if any test is skipped. I ran its commands in a fresh clone against a throwaway container: 143 passed, 0 skipped. **It has not run on GitHub yet**; the README badge shows no status until it does.

<!-- pagebreak -->

## 3. The major decisions

Each decision below gives the context, the options, the choice, why the others lost, the consequences and what I would revisit. "What I would revisit" only lists what the repo itself names: known limits, v1.1 candidates and rejected options that stay possible.

### 3.1 Synthetic data from a simulator (D-001)

**Context.** I had no real company Jira data, and the project is about team delivery against capacity.

**Options.** Public Jira instances (Apache, Red Hat) with anonymous REST reads; an LLM-written CSV; a real Jira Cloud site fed with generated data; a simulation.

**Choice.** A simulation.

**Why the others lost.** Public instances are open-source bug trackers with no sprints and no stable team structure, so they would make a different project. An LLM-written CSV fails on scale, referential integrity (changelogs must reference real issues, in order, inside each lifecycle), statistical realism and reproducibility. Real Jira Cloud stamps timestamps at the moment of the API call, so months of history cannot be backdated, and the time-in-status and sprint questions depend on that history.

**Consequences.** Every figure is synthetic, and I say so: the pipeline is real, the teams are not. Team differences come from the simulator's parameters; the pipeline finds them again, it does not discover anything about people.

**What I would revisit.** Nothing in the repo plans a move to real data. It does name what would change: with a real Jira there would be no answer key to reconcile with (D-049), and a migration that renumbers IDs would need surrogate keys (D-028).

### 3.2 A discrete-event simulation in SimPy (D-002, D-009, D-011)

**Context.** Naive per-field randomness gives data with no structure: no link between a capacity drop and a velocity drop, flat distributions instead of the skewed shape real cycle times have.

**Options.** A: a discrete-event simulation (SimPy), where correlations emerge from the process. B: statistical sampling with a few scripted events, simpler but with a hand-authored causal structure. Naive randomness was rejected early.

**Choice.** A. The early log leaned toward B for timeline reasons, then records "Decided on Option A (SimPy)".

**Why the others lost.** B's correlations would be authored, not emergent, which would have to be said plainly in an interview. Naive randomness has no structure at all.

**Consequences.** Realism came with calibration work: two passes, per-team random streams and a seed chosen as a typical run (section 2.3). Calibration is pinned to seeds 1 to 60 and 61 to 100; changing either set invalidates the reported figures.

**What I would revisit.** The domain model lists v1.1 candidates: carryover of unfinished issues, priority-aware queueing, and staggered sprint starts (committed work is released all at once, which explains part of the low crf). Scope creep arrives at the same rate for every team; making it a per-team parameter would need a recalibration. One team per user and PTO recorded per team are also named as limits.

### 3.3 A mock API in Jira's real REST shape (D-003, D-004, D-007, D-016, D-017)

**Context.** The ingestion layer should show real API client work: authentication, pagination, parsing against a real schema.

**Options.** Read the simulator's files directly; serve them through a mock API. For story points: a clean `story_points` key, or Jira's opaque `customfield_10016`.

**Choice.** A FastAPI mock of Jira's contract. Each endpoint is a serializer that projects the one ground truth; no second Jira-shaped copy is stored. The mock emits the opaque custom fields, and ingestion maps them back. Search uses `/rest/api/3/search/jql` once per project, and each issue's history comes from the dedicated changelog endpoint.

**Why the others lost.** Reading files would show no client work. A clean `story_points` key is an acceptable shortcut, but real integrations always do the mapping. `expand=changelog` caps at 100 histories, and the old `/rest/api/3/search` is removed.

**Consequences.** The client could point at a real Jira with few changes. The mock's fidelity is documented item by item as confirmed or assumed. One request or more per issue for changelogs: 530 changelog pages.

**What I would revisit.** The assumed items in `mock-api.md` section 8: error wording, the sprint issue list shape, default orders, the Sprint changelog item format. The exact Sprint Report field names are an open item. Whether real Jira rejects unbounded enhanced-search queries the way the mock does is not listed as confirmed.

### 3.4 Capacity as its own endpoint (D-008, D-037)

**Context.** Jira has no capacity concept, so there is no contract to imitate.

**Options.** A small REST endpoint of my own design; a flat CSV, which many companies really use.

**Choice.** `GET /capacity`: snake_case fields, full-precision `pto_days`, agile-style paging, `team` and `sprint` filters, 36 rows. It is kept separate from the Jira-shaped endpoints in code and docs.

**Why the other lost.** Pipeline consistency: two APIs, one client pattern, rather than an API client mixed with a file reader.

**Consequences.** Available capacity is headcount × 10 working days − actual PTO days. I chose that formula at the 4.1 review on condition that it matches the simulator, which sizes commitment with the same formula in hours. Points per person-day then compares a team with itself, not teams with each other, because a point costs 3.5 to 6 hours depending on the team.

**What I would revisit.** The flat CSV stays noted as a legitimate alternative. PTO is recorded per team, not per person, so per-person availability cannot be answered.

### 3.5 Postgres and dbt (D-005, D-021, D-022, D-026, D-027, D-031, D-033)

**Context.** The stack had to be free, standard and match junior data and analytics engineering roles.

**Options.** For each layer, the repo records only the chosen tool. Inside the stack, real options were weighed: psycopg 3, psycopg2, SQLAlchemy or pandas `to_sql` for loading; six ways to reload staging; dbt-core 1.12, 1.13 beta or "dbt v2"; dbt_utils or a small custom test; metrics in pandas, in Power BI DAX, as views or as dbt tables.

**Choice.** PostgreSQL 18 in Docker, loaded with psycopg 3 and `COPY` in one transaction. dbt Core 1.12 with dbt-postgres 1.11, two layers (`stg` views, `marts` tables) with exact schema names, no dbt packages, and the metrics as dbt SQL models named `rpt_`.

**Why the others lost.** `to_sql` infers column types instead of using the declared ones. Drop-and-recreate breaks dependent views, and `CASCADE` deletes them silently. dbt v2 is not a dbt-core release on PyPI, and the locked choice is dbt Core added with uv. dbt_utils would add a network install step for one test. DAX measures would live only in the BI file, unreconciled and invisible in git.

**Consequences.** One lineage graph and one test runner for the star schema and the metrics. `dbt build` gives `PASS=254`: 8 views, 17 tables, 229 data tests. The `rpt_` names are a contract with the dashboard. A failed `dbt build` can leave `marts` mixed, so the dashboard should be refreshed only after exit 0.

**What I would revisit.** The written dbt vs. plain SQL comparison is deferred until it can rest on what dbt cost and saved here. A shadow schema swap for `marts` is a v1.1 candidate. If several dbt_utils macros become useful, the package is the better trade. The 16 row-count tests are tied to seed 22, so another seed fails at `dbt build`.

### 3.6 The star schema grain (D-028, D-029, D-030)

**Context.** The grain was set early: facts for status transitions, sprint memberships and capacity per team and sprint; dimensions for team, user, sprint and issue. The metrics compare exact instants with sprint boundaries.

**Options.** Surrogate or natural keys; a date dimension or none; sprint membership as a column on the issue or as its own fact; a transition's sprint by membership or by the time window it happened in.

**Choice.** Natural keys, no date dimension in v1, a separate membership fact with `added_at`, and `event_sprint_id` from a half-open window (`start_at <= t < end_at`).

**Why the others lost.** Surrogate keys protect against key reuse across sources and support slowly changing dimensions; there is one source and no history of dimension changes. A sprint ID on the issue loses `added_at` and holds only one sprint. Assigning transitions by membership would label work done in sprint N+1 as sprint N (216 transitions) and duplicate rows once an issue joins two sprints.

**Consequences.** Keys can be read in any query and joined back to staging and `raw_data/` without a lookup. Every transition falls in exactly one window, which a dbt test checks.

**What I would revisit.** Power BI date slicing needs a date table, in the report or in v1.1. A real migration that renumbers IDs would need surrogate keys. Carryover would need a membership end column.

### 3.7 Exact timestamps (D-012, D-024, D-034, D-035)

**Context.** The calendar-day bug (section 2.3). Sprints start and end at 09:00 UTC, and one sprint's end is the next one's start.

**Options.** Calendar days; exact timestamps. For the API's millisecond precision: assume it is harmless, load microseconds, a tolerance, or a check on the raw side.

**Choice.** Committed is `added_at <= start`, scope added `added_at > start`, completed `resolved_at <= end`, all exact instants. A test proves that no raw timestamp falls in the first millisecond after a sprint boundary, where flooring could flip a comparison.

**Why the others lost.** Calendar days change 17 of 36 sprints. Microseconds would mean reading `raw_data/` in the pipeline, since the API emits milliseconds. A tolerance would hide real off-by-one bugs.

**Consequences.** Shipped data: 0 of 320 `added_at`, 0 of 313 `resolutiondate`, 0 of 1,488 transition and 0 of 530 creation timestamps fall in that first millisecond. So the exact match does not pass by luck.

**What I would revisit.** If the check ever fails on a new dataset, the repo says the fix belongs in the contract (for example emitting microseconds), not in a tolerance.

### 3.8 The verification approach (D-034, D-044, D-045, D-049)

**Context.** The numbers are only worth showing if they can be proven, and a passing test that could never fail proves nothing.

**Options.** For the answer key: a hand-written expected formula, or calling `sprint_report.py` itself. For runtime checks: dbt tests, checks inside each stage, pytest, or a separate module. For showing the proof: pytest only, a step in the pipeline, a dbt test, or a separate command.

**Choice.** Several independent layers (section 4): reconciliations that read `raw_data/` with their own code; the answer key called as is; a separate completeness module that compares counts between adjacent stages; sabotage tests for every important check; and `reconcile.py` as a separate, read-only command.

**Why the others lost.** A restated formula could agree with the warehouse on a shared misreading. Checks inside a stage would share its parsing bugs. Running the reconciliation inside the pipeline would make it read the simulator's ground truth, which a real source would not offer. dbt cannot read `raw_data/` or run the answer key.

**Consequences.** Tests prove the values on their own schemas; the completeness checks prove that a given run lost nothing. The matching rule now exists twice (script and test), both calling the same answer key.

**What I would revisit.** CI runs the full suite, not the fast subset, and fails on any skipped test; its first run on GitHub is still to be checked. The completeness checks count rows and do not compare values. The reconciliation only means something on simulated data.

## 4. How the numbers are proven

| Layer | What is checked | How | Result |
|---|---|---|---|
| Mock API | 48 documented claims about the serializers and the HTTP app | `mock_api.verify`, `mock_api.verify_app`, wrapped in pytest with 2 sabotage cases | all pass |
| Extraction | Every page landed, reruns byte-identical | `tests/test_extraction.py`, completeness checks | 579 files |
| Staging | All 8 tables equal `raw_data/` row by row | Standard-library JSON reading, no import of the parser or the mock API | 8 of 8 |
| Star schema | Keys, relationships, grains, one sprint window per transition | 229 dbt data tests, 12 of them singular | all pass |
| Sprint metrics | Committed, scope added, completed, hit, bugs, issues | Answer key `sprint_report.py` called on `raw_data/` | 36 of 36 sprints |
| Questions 1 to 5 | Every row and cell | Recomputed in plain Python from `raw_data/`; Q6 equals them team by team | all match |
| Millisecond floor | No raw value in the first ms after a sprint boundary | Raw-side count, with a 0.5 ms sabotage | 0 values |
| A real run | No row lost between stages | `pipeline/completeness.py`, exit 3 on a gap | 4 sabotage cases fail as designed |
| The live warehouse | The sprint figures | `scripts/reconcile.py`, read only | 36 of 36 |
| Commit rules | Message format, no commit on `main`, docs with code | `scripts/test_hooks.sh` | 30 pass; 19 fail without hooks |

Anyone with the warehouse built can see the sprint proof. The output below is the one recorded in `docs/demo.md` for the real warehouse:

```text
$ uv run --env-file .env python scripts/reconcile.py
marts.rpt_sprint_metrics in aap_warehouse on localhost:5433
against simulator/sprint_report.py on the raw data
  PHX  Phoenix  12 of 12 sprints match
  ATL  Atlas    12 of 12 sprints match
  NMD  Nomad    12 of 12 sprints match
36 of 36 sprints reconciled
```

**Sabotage.** 35 `test_sabotage_*` functions break one thing on purpose and assert that the right check fails. For example: calendar days change 17 of 36 sprints; a flipped breach comparison turns 20.4% into 79.6%; one `completed_points` raised by 1 makes `reconcile.py` exit 1 and name PHX Sprint 3; a row deleted between staging and marts stops the pipeline with 319 rows against 320.

**Order and time zone.** On 2026-12-09 the full suite gave 143 passed, 0 skipped, in normal order, and again in reverse order with the Postgres session time zone set to Africa/Casablanca.

**Clean run.** On 2026-11-06, a fresh clone and an empty database in a separate Compose project reproduced 46 of 46 documented counts, and all 25 tables hashed identical to the existing warehouse. Changing one expected number (1,488 to 1,489) made the comparison report exactly that table.

## 5. Known limits

From the domain model, the stage pages and the hardening findings.

- **No carryover.** Unfinished work stays in its sprint. 65 issues finish after their sprint ended, so their 343 points count in no sprint's velocity, and all 65 are late by construction: 65 of the 86 late issues.
- **The late-rate gap is partly built in.** Added work is given about half the working days (4.0 against 7.8) and takes about the same (5.4 against 5.5), because the due date is tied to the sprint's end. For Nomad the gap is small (34.8% against 28.6%).
- **Nomad's bug trend is weak.** The cumulative ratio goes 0.43, up to 0.89 at Sprint 8, back to 0.79, and a single sprint holds 4 to 6 Stories.
- **To Do time is mostly backlog wait:** 99.3% of the first To Do stay passes before the issue joins a sprint.
- **Points are team-relative.** A point costs 3.5 to 6 hours depending on the team.
- **Scope creep is not scaled to team size,** so it weighs most on Atlas: 90 points added on 139 committed.
- **Model limits.** One team per user; PTO per team, not per person; fixed ten-day sprints; Epics never change status; no `priority` field, on purpose.
- **Durations are calendar hours,** nights and weekends included. There is no date dimension.
- **Pipeline limits.** Full refresh only, sequential requests; a failed `dbt build` can leave `marts` mixed; SIGKILL cannot be handled; exported variables win over `.env`.
- **Dashboard.** Its headline sentences are typed text, some stronger than the data, and it still states 140 tests and 48 decisions. `docs/demo.md` lists what to say when each sentence is on screen.
- **CI has not run on GitHub yet.** The workflow is committed and its commands pass locally; nothing has pushed it.

## 6. What comes next

- **Check the first CI run on GitHub (step 5.4).** Push the branch and read the run: green, `143 passed`, no `SKIPPED` line. Then a throwaway branch that breaks one assertion must turn it red, and is deleted without merging.
- **v1.1 candidates named in the docs.** Carryover of unfinished issues (with a membership end column), priority-aware queueing, staggered sprint starts, a date dimension, and a shadow schema swap for `marts`.
- **Deferred on purpose.** Orchestration (Airflow or similar), and the written dbt vs. plain SQL comparison.

## 7. Not recorded

The repo does not record:

- why SimPy (option A) was chosen over option B, after the log had leaned toward B (D-002);
- which alternatives were weighed for each locked stack tool (D-005);
- the options and reason behind the fixed status IDs 10000 to 10004 (D-013), and the options behind the due-date rule (D-015);
- any alternative to the ground-truth-vs-views principle (D-004);
- why the landing layer is files on disk rather than raw `jsonb` in Postgres (D-018), and why staging has no foreign keys beyond "dbt tests check relationships" (D-019);
- the end of section 7 ("v1 goal") of the early decision log, cut off mid-sentence in the commit that added it;
- a commit of its own for calibration pass 1: its figures exist only in the domain model text written with pass 2;
- why seed 11 was the first seed, and where the calibration target bands come from;
- the first version of the dashboard, or why it was rebuilt: the `.pbix` first appears in the rebuild commit;
- time spent per session (only commit dates exist), and the project's target date ("to be set");
- the cause of the machine running about 8 times slower during the hardening run, and of a SIGTERM test failure seen once in a review sandbox; neither was investigated.

<!-- pagebreak -->

## Appendix: the decision log

All 49 entries of `docs/decisions.md`, D-001 to D-049, one line each. A seeded entry's date is the date of the commit that first recorded it, so it means "decided on or before".

| ID | Date | Decision |
|---|---|---|
| D-001 | 2026-09-17 | Synthetic data from a simulator, not a public Jira instance |
| D-002 | 2026-09-17 | Model delivery as a SimPy discrete-event simulation |
| D-003 | 2026-09-17 | Serve the data through a mock API in Jira's REST shape |
| D-004 | 2026-09-21 | One ground truth; each endpoint is a serializer, no second copy |
| D-005 | 2026-10-16 | Locked stack: Python, Postgres in Docker, dbt Core, GitHub Actions, Power BI |
| D-006 | 2026-10-16 | Orchestration and the dbt vs. plain SQL write-up are deferred |
| D-007 | 2026-09-21 | Story points as `customfield_10016`, mapped in ingestion |
| D-008 | 2026-09-21 | Capacity through its own small REST endpoint (built 2026-10-20) |
| D-009 | 2026-10-11 | Per-team random streams; transition IDs namespaced per team |
| D-010 | 2026-09-21 | Bugs carry story points and count toward velocity; Epics have none |
| D-011 | 2026-10-11 | Calibrate on seeds 1–60, hold out 61–100, ship SEED=22 |
| D-012 | 2026-10-11 | Sprint metrics compare exact timestamps, never calendar days |
| D-013 | 2026-10-11 | Fixed status IDs 10000–10004 for every team |
| D-014 | 2026-10-11 | No `priority` field in v1 |
| D-015 | 2026-10-16 | The due-date rule is an authored policy, never tuned |
| D-016 | 2026-10-20 | One JQL search per project |
| D-017 | 2026-10-20 | Dedicated changelog endpoint, not `expand=changelog` |
| D-018 | 2026-10-20 | Raw landing files are kept untouched, with a manifest |
| D-019 | 2026-10-23 | Staging has primary keys but no foreign keys |
| D-020 | 2026-10-23 | Breach headline is resolved-only; bug ratio counts all created issues |
| D-021 | 2026-10-23 | Postgres driver: psycopg 3, loading with `COPY` |
| D-022 | 2026-10-23 | Staging reloads by truncate and `COPY`; `--rebuild` for schema changes |
| D-023 | 2026-10-23 | Staging changelog and status rules fail loudly on contract changes |
| D-024 | 2026-10-23 | Reconciliation truncates raw timestamps to milliseconds |
| D-025 | 2026-10-30 | Extraction settings from the environment only, via `--env-file .env` |
| D-026 | 2026-10-31 | dbt Core 1.12 with dbt-postgres 1.11, profile from the environment |
| D-027 | 2026-10-31 | Two dbt layers with exact schema names: `stg` views, `marts` tables |
| D-028 | 2026-10-31 | Star schema with natural keys and no date dimension |
| D-029 | 2026-10-31 | A user's team is derived from the issues assigned to them |
| D-030 | 2026-10-31 | A transition's sprint is the window it happened in |
| D-031 | 2026-10-31 | No dbt packages in v1; a small custom generic test instead |
| D-032 | 2026-10-31 | Sprint `complete_at` is reconciled against a derived value |
| D-033 | 2026-11-01 | Metrics are dbt SQL models, built as `rpt_` tables in `marts` |
| D-034 | 2026-11-01 | Sprint metrics read the membership fact, reconciled with `sprint_report.py` |
| D-035 | 2026-11-01 | The millisecond floor is checked at sprint boundaries, not tolerated |
| D-036 | 2026-11-01 | The as-of instant is derived from the data |
| D-037 | 2026-11-01 | Available capacity is headcount × 10 working days − PTO days |
| D-038 | 2026-11-01 | Rolling figures cover the sprint and the two before it |
| D-039 | 2026-11-01 | Breach rates ship with labelled rollups, plus an issue-level table |
| D-040 | 2026-11-01 | Time metrics: calendar hours, no Epics, open stays kept out of the statistics |
| D-041 | 2026-11-01 | Q5 counts issues by the sprint window they were created in |
| D-042 | 2026-11-01 | The portfolio reads Q1 to Q5 and normalizes only size-dependent figures |
| D-043 | 2026-11-06 | The pipeline starts the mock API as a subprocess and always stops it |
| D-044 | 2026-11-06 | Completeness is its own module, comparing counts between adjacent stages |
| D-045 | 2026-11-06 | Read-only tests share one warehouse, built once |
| D-046 | 2026-11-06 | Exit codes by kind of failure; each stage keeps its own guarantee |
| D-047 | 2026-11-06 | Rollup rows carry an `is_rollup` flag |
| D-048 | 2026-11-06 | SIGTERM stops the run like Ctrl-C; the run names its target database |
| D-049 | 2026-12-09 | The sprint reconciliation is also a command, outside the pipeline |

Count: 49 entries found in `docs/decisions.md`, D-001 to D-049, none missing.
