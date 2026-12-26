"""Build everything from the raw zip: clean data, 12 answers and saved results.

Run:  .venv\\Scripts\\python.exe src/build.py
"""
import json
import sys
import zipfile
from pathlib import Path

import duckdb
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))
import experiment  # noqa: E402

RAW_ZIP = ROOT / "data" / "raw" / "zippto_night_owl_v1.1.zip"
WORK = ROOT / "data" / "work"
CLEAN = ROOT / "data" / "clean"
RESULTS = ROOT / "results"
SQL = ROOT / "sql"
FLOATS = "%.10g"  # 10 digits is plenty, and hides tiny differences between computers

# Tables saved as CSV for the app, memo and report to read.
RESULT_TABLES = [
    "cleaning_steps", "quality_issues", "duplicate_breakdown", "duplicate_source", "city_spellings", "clean_checks",
    "utc_mistake", "margin_bridge", "margin_city_band", "margin_night_hour", "break_even",
]


def rupees(x, decimals=2):
    sign = "-" if x < 0 else ""
    return f"{sign}₹{abs(x):,.{decimals}f}"


# How to turn each question's result table into one sentence.
ANSWER_TEXT = {
    1: lambda d: f"{d.delivered_orders[0]:,}",
    2: lambda d: "Highest first: " + "; ".join(f"{r.city} {rupees(r.net_gmv, 0)}" for r in d.itertuples()),
    3: lambda d: f"{d.night_share_pct[0]:.2f}% ({d.night_orders[0]:,} of {d.all_orders[0]:,})",
    4: lambda d: f"Night {rupees(d.night_aov[0])}, day {rupees(d.day_aov[0])}",
    5: lambda d: f"Night {d.night_on_time_pct[0]:.2f}%, day {d.day_on_time_pct[0]:.2f}%",
    6: lambda d: f"Night {rupees(d.night_margin[0])}, day {rupees(d.day_margin[0])} "
                 f"(after refunds: {rupees(d.night_margin_after_refunds[0])} and {rupees(d.day_margin_after_refunds[0])})",
    7: lambda d: f"{d.city[0]}, at {rupees(d.night_margin[0])} per night order",
    8: lambda d: f"{d.repeat_rate_pct[0]:.2f}% of {d.night_customers[0]:,} night customers",
    9: lambda d: f"Night {d.night_refund_pct[0]:.2f}%, day {d.day_refund_pct[0]:.2f}%",
    10: lambda d: f"{d.duplicate_rows[0]:,}",
    11: lambda d: f"{d.utc_rows[0]:,}",
    12: lambda d: f"Free delivery {d.free_delivery[0]:.4f}, control {d.control[0]:.4f}, lift {d.lift_pct[0]:+.1f}%",
}


def run_sql(con, name, folder):
    text = (SQL / name).read_text(encoding="utf-8").replace("{data}", folder.as_posix())
    con.execute(text)


def build_database(folder=WORK):
    """Unzip the raw files into folder and run SQL steps 1 to 5. Returns the open database."""
    folder.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(RAW_ZIP) as z:
        z.extractall(folder)
    con = duckdb.connect()
    for name in ["01_load.sql", "02_clean.sql", "03_margin.sql", "04_quality.sql", "05_economics.sql"]:
        run_sql(con, name, folder)
    return con


def answer_questions(con):
    """Run each question file and save its result and a readable answer."""
    rows = []
    for no in range(1, 13):
        file = SQL / "questions" / f"q{no:02d}.sql"
        query = file.read_text(encoding="utf-8")
        result = con.sql(query).df()
        result.to_csv(RESULTS / f"q{no:02d}.csv", index=False, float_format=FLOATS)
        question = query.splitlines()[0].removeprefix("-- ")
        rows.append({"no": no, "question": question, "answer": ANSWER_TEXT[no](result),
                     "query_file": f"sql/questions/{file.name}"})
    table = pd.DataFrame(rows)
    table.to_csv(RESULTS / "answer_table.csv", index=False, float_format=FLOATS)
    return table


def main():
    RESULTS.mkdir(exist_ok=True)
    CLEAN.mkdir(exist_ok=True)
    con = build_database()

    for t in RESULT_TABLES:
        con.sql(f"SELECT * FROM {t}").df().to_csv(RESULTS / f"{t}.csv", index=False, float_format=FLOATS)
    answers = answer_questions(con)

    # Small, fast files for the dashboard.
    for t, order in {"fact_orders": "order_id", "store_nights": "store_id, night_date", "assignment": "customer_id"}.items():
        con.execute(f"COPY (SELECT * FROM {t} ORDER BY {order}) TO '{(CLEAN / (t + '.parquet')).as_posix()}' (FORMAT parquet, COMPRESSION zstd)")

    outputs = experiment.run(con)
    for name, table in outputs["tables"].items():
        table.to_csv(RESULTS / f"{name}.csv", index=False, float_format=FLOATS)
    summary = {k: float(FLOATS % v) if isinstance(v, float) else v for k, v in outputs["summary"].items()}
    (RESULTS / "experiment_summary.json").write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")

    sys.stdout.reconfigure(encoding="utf-8")
    print(answers[["no", "answer"]].to_string(index=False))


if __name__ == "__main__":
    main()
