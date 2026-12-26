"""Write report/zippto_night_owl_report.pdf. Page 1 is the CFO memo. Run after build.py.

Run:  .venv\\Scripts\\python.exe src/report.py
"""
import re
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import mm
from reportlab.platypus import Image, PageBreak, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

import memo

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "report"
BLUE, RED, GRID, MUTED = "#257de0", "#ec4647", "#e6e6e6", "#666666"

BODY = ParagraphStyle("body", fontName="Helvetica", fontSize=9.6, leading=13.4, spaceAfter=4)
CELL = ParagraphStyle("cell", parent=BODY, fontSize=8, leading=10, spaceAfter=0)
H1 = ParagraphStyle("h1", fontName="Helvetica-Bold", fontSize=17, leading=21, spaceAfter=6)
H2 = ParagraphStyle("h2", fontName="Helvetica-Bold", fontSize=11.5, leading=15, spaceBefore=7, spaceAfter=3)


def pdf_text(text):
    """Markdown to PDF: bold and code marks, and Rs because the PDF font has no rupee sign."""
    text = text.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;").replace("(₹)", "(Rs)").replace("₹", "Rs ")
    text = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", text)
    text = re.sub(r"`(.+?)`", r"<font face='Courier'>\1</font>", text)
    return re.sub(r"^- ", "• ", text)


def para(text, style=BODY):
    return Paragraph(pdf_text(text), style)


def markdown(text):
    out = []
    for line in text.strip().splitlines():
        if line.startswith("#"):
            out.append(para(line.lstrip("# "), H2))
        elif line.strip():
            out.append(para(line))
    return out


def table(df, widths):
    data = [[para(f"**{c}**", CELL) for c in df.columns]] + [[para(str(v), CELL) for v in row] for row in df.itertuples(index=False)]
    t = Table(data, colWidths=[w * mm for w in widths], repeatRows=1)
    t.setStyle(TableStyle([("LINEBELOW", (0, 0), (-1, -1), 0.4, colors.HexColor(GRID)), ("VALIGN", (0, 0), (-1, -1), "TOP"),
                           ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#f2f4f7")), ("TOPPADDING", (0, 0), (-1, -1), 3),
                           ("BOTTOMPADDING", (0, 0), (-1, -1), 3)]))
    return t


def chart(name, draw, height=2.5):
    fig, ax = plt.subplots(figsize=(6.8, height), dpi=170)
    draw(ax)
    ax.spines[["top", "right"]].set_visible(False)
    ax.spines[["left", "bottom"]].set_color(GRID)
    ax.tick_params(colors=MUTED, labelsize=8)
    ax.axhline(0, color="#999999", linewidth=0.8)
    fig.tight_layout()
    path = OUT / f"{name}.png"
    fig.savefig(path)
    plt.close(fig)
    return Image(str(path), width=170 * mm, height=170 * mm * height / 6.8)


def read(name):
    return pd.read_csv(ROOT / "results" / f"{name}.csv")


def build_report():
    OUT.mkdir(exist_ok=True)
    rs = memo.rs
    story = [para("Zippto Night Owl: CFO memo", H1)]
    for heading, lines in memo.sections():
        story.append(para(heading, H2))
        story += [para(line) for line in lines]
    story.append(PageBreak())

    # --- Data quality ---
    issues, steps, utc = read("quality_issues"), read("cleaning_steps"), read("utc_mistake").iloc[0]
    story += [para("1. Data quality", H1),
              table(pd.DataFrame({"Issue": issues.issue, "Raw rows affected": issues.rows_affected.map("{:,}".format), "Fix": issues.fix,
                                  "Why it matters": issues.why_it_matters}), [42, 24, 54, 54]),
              para("Rows before and after", H2),
              table(pd.DataFrame({"Step": steps.action, "Before": steps.rows_before.map("{:,}".format), "Removed": steps.rows_removed.map("{:,}".format),
                                  "After": steps.rows_after.map("{:,}".format)}), [84, 30, 30, 30]),
              Spacer(1, 5),
              para(f"The time fix matters most for a midnight window. Without it, nights would look like {utc.night_share_without_fix:.1f}% of orders "
                   f"since launch, when the correct figure is {utc.night_share_with_fix:.1f}%.")]

    # --- Unit economics ---
    b = read("margin_bridge").set_index("period")
    lines = [("Average order value (GMV)", "gmv", 1), ("Discount", "discount", -1), ("22% margin on goods after discount", "goods_margin", 1),
             ("Delivery fee", "delivery_fee", 1), ("Net revenue", "net_revenue", 1), ("Rider cost", "rider_cost", -1), ("Packaging", "packaging_cost", -1),
             ("Night store cost", "store_cost", -1), ("Contribution margin", "margin", 1), ("Margin after refunds (stricter)", "margin_strict", 1)]
    story += [PageBreak(), para("2. Unit economics", H1),
              table(pd.DataFrame([{"Per order, since launch": n, "Night": rs(k * b.loc["Night", c] + 0.0), "Day": rs(k * b.loc["Day", c] + 0.0)} for n, c, k in lines]), [94, 40, 40]),
              Spacer(1, 5),
              para("Net revenue is 22% of (GMV - discount) plus the delivery fee, exactly as the cost sheet defines it. That formula leaves refunds out, and so does "
                   "question 6, so the main margin does too. The stricter line also takes off the 22% margin lost on refunded goods. Store cost covers every "
                   "night-enabled store on every night since launch, whether or not it had orders.")]
    grid = read("margin_city_band").pivot(index="city", columns="hour_band", values="margin")
    bands = ["Night 0-4", "Morning 6-12", "Afternoon 12-17", "Evening 17-22", "Late evening 22-24"]
    grid = grid.loc[["Bengaluru", "Mumbai", "Gurugram", "Hyderabad"], bands].map(rs).rename_axis(None, axis=1).reset_index().rename(columns={"city": "City"})
    story += [para("Margin per order by city and hour band", H2), table(grid, [29, 29, 29, 29, 29, 29])]
    scen = read("city_scenario").pivot(index="city", columns="scenario", values=["profit", "profit_low", "profit_high"])
    be = read("break_even").set_index("city")
    paid = "Everyone pays the fee"
    story += [para("What each city needs", H2),
              table(pd.DataFrame([{"City": x, "Orders per store per night": f"{be.orders_per_store_night[x]:.1f}", "Break-even if fee is paid": f"{be.break_even_paid[x]:.1f}",
                                   "8-week night profit": rs(be.night_profit[x], 0), "Estimate if everyone pays (95% interval)":
                                   f"{rs(scen.loc[x, ('profit', paid)], 0)} ({rs(scen.loc[x, ('profit_low', paid)], 0)} to {rs(scen.loc[x, ('profit_high', paid)], 0)})"} for x in be.index]),
                    [26, 30, 30, 32, 56]),
              Spacer(1, 4), para("The last column assumes every user would behave like the control group. The interval covers differences between users, not changes over time.")]

    # --- 12 questions ---
    q = read("answer_table")
    story += [PageBreak(), para("3. The 12 questions", H1),
              table(pd.DataFrame({"#": q.no, "Question": q.question, "Answer": q.answer, "Query": q.query_file.str.replace("sql/questions/", "")}), [8, 72, 76, 18]),
              Spacer(1, 5), para("Every query is in `sql/questions/` in the repo, and is shown under its answer on the dashboard.")]

    # --- Experiment ---
    checks, res, w = read("experiment_checks"), read("experiment_results"), read("experiment_weekly")
    p = lambda v: "<0.001" if v < 0.001 else f"{v:.3f}"  # noqa: E731
    story += [PageBreak(), para("4. Free delivery experiment", H1),
              para(f"**Free delivery brought more orders but less profit.** It loses money per user, and its effect on orders faded to about zero by week {w.launch_week.iloc[-1]}."),
              para("Was the split fair?", H2),
              table(pd.DataFrame({"Check": checks.check, "Free delivery": checks.free_delivery.map("{:,.5g}".format), "Control": checks.control.map("{:,.5g}".format),
                                  "p-value": checks.p_value.map(p)}), [84, 30, 30, 30]),
              para("What changed?", H2),
              table(pd.DataFrame({"Metric": res.metric, "Free delivery": res.free_delivery.map("{:,.3f}".format), "Control": res.control.map("{:,.3f}".format),
                                  "Difference (95% interval)": [f"{r.difference:+.3f} ({r.ci_low:+.3f} to {r.ci_high:+.3f})" for r in res.itertuples()],
                                  "Adjusted p": res.p_adjusted.map(p)}), [58, 24, 24, 50, 18]),
              para("Did the effect wear off?", H2)]

    def lift(ax):
        ax.errorbar(w.launch_week, w.lift_pct, yerr=[w.lift_pct - w.lift_low, w.lift_high - w.lift_pct], color=BLUE, marker="o", linewidth=2, elinewidth=1, capsize=0)
        ax.set_xlabel("Week since launch", fontsize=8, color=MUTED)
        ax.set_ylabel("Extra night orders (%)", fontsize=8, color=MUTED)
        for i in (0, len(w) - 1):
            ax.annotate(f"{w.lift_pct[i]:.0f}%".replace("-0%", "0%"), (w.launch_week[i], w.lift_pct[i]), textcoords="offset points", xytext=(8, 6), fontsize=8)

    story += [chart("weekly_lift", lift),
              para("**Method.** Users are compared, not orders, because users were assigned at random. Users with no night orders count as zero. Averages per user use Welch's "
                   "t-test, the share of users who ordered uses a two-proportion z-test, and per-order figures use a bootstrap that resamples whole users. "
                   "p-values are adjusted (Holm) because several metrics are tested."),
              para("**Could it be wrong?** The effect was still fading, so the 8-week average overstates the future. Only fees of ₹0 and ₹25 were tested. Eight weeks can't show long-term loyalty.")]

    # --- AI judgment ---
    log = (ROOT / "ai_log.md").read_text(encoding="utf-8").replace("# AI mistakes log", "## Where AI was wrong", 1)
    story += [PageBreak(), para("5. AI judgment", H1), *markdown(memo.AI_HELPED), *markdown(log)]

    path = OUT / "zippto_night_owl_report.pdf"
    SimpleDocTemplate(str(path), pagesize=A4, leftMargin=18 * mm, rightMargin=18 * mm, topMargin=15 * mm, bottomMargin=14 * mm,
                      title="Zippto Night Owl report", author="").build(story)
    return path


if __name__ == "__main__":
    print(build_report())
