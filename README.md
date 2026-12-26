# Zippto Night Owl

Are midnight-to-4 AM grocery orders making or losing money? An analysis of 340,249 raw order rows over 16 weeks, for India AI Open Round 2 (Data Analyst).

**Short answer:** nights lose money. Free delivery brought more orders but less profit, and only Bengaluru and Mumbai have enough night orders to come close to covering their costs.

- **Report:** [report/zippto_night_owl_report.pdf](report/zippto_night_owl_report.pdf) (page 1 is the CFO memo)
- **Live dashboard:** add the link here after deploying
- **The 12 answers:** [results/answer_table.csv](results/answer_table.csv), with a query for each in [sql/questions](sql/questions)
- **Where AI was wrong:** [ai_log.md](ai_log.md)

## Run it with Docker

```powershell
docker compose up --build
```

Then open http://localhost:8501. More commands are in [SETUP_GUIDE.md](SETUP_GUIDE.md).

## Run it without Docker (Windows, Python 3.11)

```powershell
py -3.11 -m venv .venv
.venv\Scripts\python.exe -m pip install -r requirements-dev.txt
.venv\Scripts\python.exe src/build.py
.\run_tests.ps1
.venv\Scripts\python.exe -m streamlit run app/streamlit_app.py
```

## How it works

1. `src/build.py` unzips the raw data and runs the numbered SQL files in DuckDB: load, clean, margin, quality, economics.
2. It answers the 12 questions, runs the experiment analysis and saves everything to `results/` and `data/clean/`.
3. The dashboard, memo and PDF read those saved results, so they always agree.

The tests check the cleaning, costs, statistics and dashboard. They also recalculate the 12 answers separately in pandas.
