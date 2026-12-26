# Zippto Night Owl: guide for AI agents

Read this first. It assumes you know nothing about the project.

## What this is

A solo entry for the India AI Open, Round 2, "Data Analyst (Gen AI), Build". Deadline: **27 Dec 2026, 11:59 PM IST**.
Zippto is a made-up 10-minute grocery app. It started midnight-to-4 AM delivery in 4 cities on 28 Sep 2026 and gave a random half of users free night delivery. The CFO thinks nights burn cash, and Growth says they build a habit. We settle it with data.

- **Submit:** a public GitHub repo, a live dashboard link and a public report (the PDF in `report/`).
- **Marks:** 50% project, 50% a 20-minute AI walkthrough of the code. The owner must be able to explain every line, so **keep code simple**.
- **Mandatory items count only if they work on the live link.**

| Item | Points | Where it is |
|---|---|---|
| M1 Data quality | 12 | `sql/02_clean.sql`, `sql/04_quality.sql`, Data quality page |
| M2 Unit economics | 18 | `sql/03_margin.sql`, `sql/05_economics.sql`, Unit economics page |
| M3 12 questions | 20 | `sql/questions/`, `results/answer_table.csv`, 12 questions page |
| M4 Experiment | 20 | `src/experiment.py`, Experiment page |
| M5 Dashboard | 12 | `app/`, `src/metrics.py`, Overview page |
| M6 CFO memo | 10 | `src/memo.py`, CFO memo page, page 1 of the PDF |
| M7 AI judgment | 8 | `ai_log.md`, `src/memo.py`, AI judgment page |
| Bonus: habit, forecast, chat | +30 | not started (see Status) |

## Rules

1. **Ask before publishing.** The repository is https://github.com/Ravi8043/zippto_analytics. Push only when the owner asks for it, and never deploy for them. Local commits are fine. Keep personal email addresses out of commits.
2. **Never type an answer into the code.** Every number comes from the data through `src/build.py`. A test enforces this for `sql/`, `src/` and `app/`.
3. **No bonus work until M1 to M7 are live and tested.**
4. **Log real AI mistakes in `ai_log.md`.** Never invent one.
5. **Python 3.11 only.** On the owner's first laptop plain `python` and `py` are the wrong versions, so use `.venv\Scripts\python.exe`. If there is no `.venv`, use Docker.
6. No secrets in the repo. The chat's AI key will go in `.streamlit/secrets.toml`, which git ignores.
7. If the results change, reread `src/memo.py`. It stops with an error if they no longer support the recommendation.
8. Write for a beginner: plain English, short sentences.

## Commands (PowerShell, from the project folder)

```powershell
py -3.11 -m venv .venv                                              # first time only
.venv\Scripts\python.exe -m pip install -r requirements-dev.txt     # first time only
.venv\Scripts\python.exe src/build.py                               # rebuild all data and results (about 10 seconds)
.venv\Scripts\python.exe src/report.py                              # rebuild the PDF (after build.py)
.\run_tests.ps1                                                     # all tests at the same time
.venv\Scripts\python.exe -m streamlit run app/streamlit_app.py      # open the dashboard
```

The app only reads `data/clean/` and `results/`. It never rebuilds them, so run `build.py`, commit the output, then restart the app.

## Docker (any laptop, no Python needed)

`docker compose up` runs the dashboard on http://localhost:8501. For anything else use `docker compose run --rm app python ...`, for example `python -m pytest -q`. The project folder is shared with the container. Streamlit Community Cloud doesn't use Docker: it reads `requirements.txt`. Setup steps for a new laptop are in `SETUP_GUIDE.md`.

## How data flows

`data/raw/*.zip` → `src/build.py` runs `sql/01` to `sql/05` in an in-memory DuckDB → `data/clean/*.parquet` and `results/*.csv` → app, memo and PDF.

| File | Job |
|---|---|
| `sql/01_load.sql` | Load files as they are, and hold fixed settings such as the launch date |
| `sql/02_clean.sql` | One table per fix: time, duplicates, test orders, cities, refunds |
| `sql/03_margin.sql` | `store_nights` calendar and `fact_orders`, the main table (one row per clean order) |
| `sql/04_quality.sql` | Counts for the data-quality page |
| `sql/05_economics.sql` | Margin build-up, city by hour band, break-even |
| `sql/questions/q01-q12.sql` | One query per question. The first line is the question text shown in the app |
| `src/experiment.py` | All the statistics |
| `src/metrics.py` | Filters and headline numbers, used by both the app and the tests |
| `src/memo.py` | Memo and AI judgment text, used by both the app and the PDF |
| `app/views/*.py` | One file per page. `app/common.py` has shared formatting and charts |

## Definitions

- **Night:** 00:00 up to, not including, 04:00 IST. Everything else is day. There are no orders from 04:00 to 06:00.
- **Since launch:** from 28 Sep 2026 00:00 IST: weeks 9 to 16, 56 nights.
- **Net revenue:** 22% x (GMV - discount) + delivery fee (from `cost_sheet.json`).
- **Margin:** net revenue - rider cost by hour - Rs 7 packaging - night store cost.
- **Night store cost:** Rs 2,300 x 16 night stores x 56 nights, including nights with no orders. Split equally across each store-night's orders.
- **`margin`** leaves refunds out, because the cost sheet and question 6 do. **`margin_strict`** also takes off 22% of refunded GMV. Show both.
- **Experiment margin** is before store cost, because that cost is fixed and belongs to neither group.
- **Repeat rate on the dashboard:** customers with 2+ orders inside the current filters.

## Data traps

- `legacy_pos` rows are in UTC (they end in Z). Add 5h30m. Without this, the night share is 13.7%, not 16.9%.
- `'bengaluru '` and `'hyderabad '` have an invisible space at the end. Always trim.
- Duplicates repeat `order_id`, but their raw text can differ (UTC in one copy, IST in the other). Match on `order_id`, not whole rows.
- Refund ids are the order id plus `-R`, stamped 6 hours after the order. Count a refund in the period of its **original order**.
- Test orders: `is_test = True`, customer `C_TEST_QA`, GMV of Rs 1.
- Night orders are promised in 15 minutes and day orders in 10, so on-time % isn't like for like.
- In SQL, `<>` skips empty values. Use `IS DISTINCT FROM` in checks.
- DuckDB 2: read results with `fetchall()` or `.df()`. After `fetchone()` the connection counts as busy.

## Validation targets (for checking only, never copy into code)

| Q | Target | Q | Target |
|---|---|---|---|
| 1 | 316,981 | 7 | Hyderabad, -52.14 |
| 2 | BLR 32,123,772; MUM 29,164,027; GUR 17,017,373; HYD 16,815,853 | 8 | 85.72% |
| 3 | 16.89% | 9 | night 2.72%, day 1.81% |
| 4 | night 475.08, day 575.30 | 10 | 3,702 |
| 5 | night 80.31%, day 66.58% | 11 | 102,224 |
| 6 | night -21.52, day +97.17 (after refunds -24.36, +94.88) | 12 | 0.7467 vs 0.6501, +14.9% |

## Findings

- Nights lose about Rs 6.3 lakh over 8 weeks. Days are profitable.
- Free delivery: +14.9% night orders per user but Rs 12.48 **less** margin per user (95% interval 10.80 to 14.16 less). The share of users who order at night didn't change. The lift faded from 37% to 0%.
- **Recommendation:** stop free night delivery, keep Bengaluru and Mumbai with the Rs 25 fee, pause Gurugram and Hyderabad, review after 4 weeks. Mumbai is close to break-even, so its interval includes a loss.

## Decisions already made

See `plan.md` section 2 for all 15. Ask the owner before changing any.

## Status

Update this after every stage.

- [x] M1 to M7 built and tested locally (25 Dec 2026)
- [x] Pushed to GitHub (25 Dec 2026)
- [ ] Owner deploys the mandatory version (`DEPLOY.md`)
- [ ] Live link checked
- [ ] Bonus: day-time habit, 4-week forecast, "ask the data" chat
- [ ] Walkthrough practice (`walkthrough.md`), then submit
