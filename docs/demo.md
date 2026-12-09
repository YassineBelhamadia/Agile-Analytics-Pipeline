# Five-minute demo

The order to show v1 in, with the exact commands, what each should print, and what to do if one fails in front of people. All commands run from the repository root.

## Before the presentation (not part of the five minutes)

Do this once on the machine you will present from, the same day.

```bash
env | grep -E '^(POSTGRES_|AAP_)'     # must print nothing: exported variables override .env
uv sync
uv run python scripts/generate_raw_data.py
docker compose --env-file .env -f warehouse/docker-compose.yml up -d --wait
uv run --env-file .env python -m pipeline.run
uv run --env-file .env python scripts/reconcile.py
```

- Open `dashboard/AAP_dashboard.pbix` in Power BI Desktop and leave it on the **Health** page.
- Take a screenshot of each of the five pages and of the two terminal outputs. They are the fallback if the machine misbehaves.
- Time the rehearsal. The pipeline has taken from 13 to 98 seconds on the same machine. If yours takes more than a minute, start step 2 and then talk through step 5 while it runs: the dashboard reads data it imported earlier.

## The five minutes

| Time | Step | Say |
|---|---|---|
| 0:00 | 1. Database up | Jira has no notion of team capacity. This project joins the two. |
| 0:30 | 2. Run the pipeline | One command: mock Jira API, extraction, staging, dbt build, with a count check after each stage. |
| 1:30 | 3. Reconcile | The warehouse's sprint figures against an independent answer key, sprint by sprint. |
| 2:00 | 4. One query | The answer to "how do the teams compare?" is one table. |
| 2:30 | 5. Dashboard | Walk the five pages, one sentence each, then the limits. |

### 1. Database up

```bash
docker compose --env-file .env -f warehouse/docker-compose.yml up -d --wait
```

Expected: the command ends with the container `aap-warehouse-postgres-1` reported `Healthy` (or `Running` if it was already up).

**If it fails.** Check that Docker is running (`docker ps`). If port 5433 is taken, another Postgres is on it: stop that one. Without a database, switch to the screenshots and go to the dashboard.

### 2. Run the pipeline

```bash
uv run --env-file .env python -m pipeline.run
```

Expected, in this order:

```
Target database: aap_warehouse on localhost:5433
--- extraction
--- staging load
--- dbt build
  ... dbt lists its models and tests ...
Done. PASS=254 WARN=0 ERROR=0 SKIP=0 NO-OP=0 REUSED=0 TOTAL=254
Pipeline finished in 98.3 s
  extraction                      15.7 s
  staging load                     1.5 s
  dbt build                       81.1 s
landing:
  manifest_entries                 578
  projects                           3
  users                             12
  boards                             3
  sprints                           36
  capacity                          36
  issues                           530
  status_items                   1,488
  sprint_items                     320
  sprint_issue_entries             320
staging:
  teams                              3
  users                             12
  boards                             3
  sprints                           36
  capacity                          36
  issues                           530
  status_transitions             1,488
  sprint_memberships               320
marts:
  dim_team                           3
  dim_user                          12
  dim_sprint                        36
  dim_issue                        530
  fct_status_transitions         1,488
  fct_sprint_membership            320
  fct_capacity                      36
rpt_ tables:
  rpt_sprint_metrics                36
  rpt_data_as_of                     1
  rpt_q1_velocity                   36
  rpt_q2_velocity_vs_capacity       36
  rpt_q3_deadline_outcomes         320
  rpt_q4_status_stays            1,988
  rpt_q5_bug_to_story_ratio         39
  rpt_q6_team_portfolio              3
  rpt_q3_breach_rate                48
  rpt_q4_time_in_status             16
```

The seconds are from a slow run on 2026-12-09 (98 s in all). On 2026-11-06 the same machine took 13 s.

The first line names the database the run will write to. Read it aloud: it is the safety check.

**If it fails.** The exit code says what happened ([`etl/05-pipeline.md`](etl/05-pipeline.md#schema-or-contract)).

| Exit | Meaning | Do |
|---|---|---|
| 2 | A precondition failed, nothing was written | The message names it. Usually port 8000 is busy (stop the other server), or `raw_data/` is missing (`uv run python scripts/generate_raw_data.py`), or Postgres is down (step 1) |
| 1 | A stage failed | The message says which stage and what is stale. Say so, and go on with step 3 on the tables from the earlier run |
| 3 | A completeness check failed | That is the check doing its job. Show the message: it names the stage and both counts |

Do not debug live. The warehouse from the rehearsal is still there.

### 3. Reconcile with the answer key

```bash
uv run --env-file .env python scripts/reconcile.py
```

Expected:

```
marts.rpt_sprint_metrics in aap_warehouse on localhost:5433
against simulator/sprint_report.py on the raw data
  PHX  Phoenix  12 of 12 sprints match
  ATL  Atlas    12 of 12 sprints match
  NMD  Nomad    12 of 12 sprints match
36 of 36 sprints reconciled
```

Say what is compared: committed, scope added and completed points, hit or miss, bug count and issue count, for every sprint. The answer key is the simulator's own report on the raw data. It does not go through the API, the loader or dbt.

The dashboard's "36 of 36 sprints reconciled" is typed text. This command is the proof.

**If it fails.** Exit 1 prints `MISMATCH` lines naming the sprint, the value, the expected and the actual figure. Do not explain it away: say the check caught a difference, and that you will trace it. Exit 2 means it could not compare: Postgres is down or the warehouse is not built (steps 1 and 2).

### 4. One query

```bash
docker compose --env-file .env -f warehouse/docker-compose.yml exec postgres \
  psql -U aap -d aap_warehouse -c "select team_name, round(velocity_per_sprint, 1) as velocity, round(points_per_person_day::numeric, 2) as points_per_person_day, round(100 * hit_rate, 1) as hit_pct, round(100 * breach_rate_resolved, 1) as breach_pct from marts.rpt_q6_team_portfolio order by team_id"
```

Expected:

```
 team_name | velocity | points_per_person_day | hit_pct | breach_pct
-----------+----------+-----------------------+---------+------------
 Phoenix   |     42.4 |                  0.87 |    41.7 |       24.1
 Nomad     |     18.9 |                  0.53 |    50.0 |       30.2
 Atlas     |     11.8 |                  0.41 |    75.0 |       33.3
(3 rows)
```

If `.env` uses another user or database name, replace `aap` and `aap_warehouse`.

**If it fails.** Show the same three rows in the README ("Look at a result"), and move on.

### 5. Dashboard

Power BI Desktop, already open. Do not press Refresh during the demo: the refresh from this report has not been rehearsed by any test.

| Page | Question it asks | Reads |
|---|---|---|
| Health | Are my teams on track? | velocity, breach rate, bugs per story, sprint hits |
| Delivery & capacity | Are we delivering what we plan, with the people we have? | questions 1 and 2, PTO share |
| Predictability | Can I trust the dates we give? | question 3 |
| Flow & quality | Where does work get stuck, and what comes back? | questions 4 and 5 |
| About the data | Why should I trust these numbers? | definitions, checks, limits |

**If it does not open.** Use the screenshots.
