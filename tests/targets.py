"""First-pass answers from plan.md section 5. Used ONLY to check the build, never to produce a number."""
TARGETS = {
    "q01": {"delivered_orders": 316981},
    "q02": {"net_gmv": [32123772, 29164027, 17017373, 16815853]},
    "q03": {"night_share_pct": 16.89},
    "q04": {"night_aov": 475.08, "day_aov": 575.30},
    "q05": {"night_on_time_pct": 80.31, "day_on_time_pct": 66.58},
    "q06": {"night_margin": -21.52, "day_margin": 97.17,
            "night_margin_after_refunds": -24.36, "day_margin_after_refunds": 94.88},
    "q07": {"night_margin": [-52.14, -50.65, -9.41, -1.77]},
    "q08": {"repeat_rate_pct": 85.72, "night_customers": 8968},
    "q09": {"night_refund_pct": 2.72, "day_refund_pct": 1.81},
    "q10": {"duplicate_rows": 3702},
    "q11": {"utc_rows": 102224},
    "q12": {"free_delivery": 0.7467, "control": 0.6501, "lift_pct": 14.9},
}
STORE_COST_TOTAL = 2060800

# Text that must never be typed into sql/, src/ or app/.
FORBIDDEN = ["316981", "316,981", "32123772", "32,123,772", "29164027", "17017373", "16815853", "16.89", "475.08",
             "575.30", "575.3", "80.31", "66.58", "21.52", "97.17", "24.36", "94.88", "52.14", "50.65", "85.72",
             "2.72", "1.81", "3702", "3,702", "102224", "102,224", "0.7467", "0.6501", "14.9", "2060800", "2,060,800"]
