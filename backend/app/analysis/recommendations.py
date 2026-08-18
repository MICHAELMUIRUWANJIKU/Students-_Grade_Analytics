"""
Recommendations engine: turns the numeric analysis report into
plain-language, actionable observations. Rule-based (not a model) —
easy for a non-expert to audit and adjust the thresholds for.
"""
from __future__ import annotations

from typing import Any

import pandas as pd


def generate_recommendations(df: pd.DataFrame, report: dict[str, Any], cfg: dict[str, Any]) -> list[dict[str, str]]:
    recs: list[dict[str, str]] = []

    # 1. Students needing remediation: mean pct below pass threshold.
    from .performance import student_summary
    summary = student_summary(df)
    at_risk = summary[summary["mean_pct"] < cfg["pass_threshold_pct"]]
    if not at_risk.empty:
        recs.append({
            "category": "remediation",
            "priority": "high",
            "finding": f"{len(at_risk)} student(s) have an overall mean score below the "
                       f"{cfg['pass_threshold_pct']}% pass threshold.",
            "action": "Review these students individually for targeted remediation or tutoring "
                      "(see performance.top_bottom_performers.bottom and student_trends for declining cases).",
        })

    # 2. Subjects with low pass rates cohort-wide.
    pf_subject = report["performance"]["pass_fail_by_subject"]
    weak_subjects = {s: v for s, v in pf_subject.items() if v["pass_rate_pct"] < 60}
    if weak_subjects:
        names = ", ".join(weak_subjects.keys())
        recs.append({
            "category": "curriculum",
            "priority": "medium",
            "finding": f"Subject(s) with cohort pass rate below 60%: {names}.",
            "action": "Consider reviewing curriculum pacing, assessment difficulty, or providing "
                      "additional instructional support for these subjects.",
        })

    # 3. Declining trends.
    trend_records = report["trends"]["student_trends_sample"]
    declining = [t for t in trend_records if t["trend"] == "declining"]
    if declining:
        recs.append({
            "category": "trend",
            "priority": "high",
            "finding": f"{len(declining)} student-subject pair(s) in the sampled trend data show a "
                       f"declining trajectory over time.",
            "action": "Flag these students for early check-ins before the decline compounds; "
                      "see trends.student_trends_sample for the full list.",
        })

    # 4. Fairness flags.
    if report.get("fairness"):
        for attr, result in report["fairness"].items():
            if result.get("flagged_for_review"):
                recs.append({
                    "category": "equity",
                    "priority": "high",
                    "finding": result["interpretation"],
                    "action": f"Investigate the {attr} gap with staff who have context on curriculum "
                              f"access and assessment design before drawing conclusions.",
                })

    # 5. Item-quality flags.
    if report.get("item_analysis"):
        for aid, item_report in report["item_analysis"].items():
            bad_items = [i for i in item_report["items"] if i.get("flag")]
            if bad_items:
                recs.append({
                    "category": "assessment_design",
                    "priority": "low",
                    "finding": f"Assessment {aid} has {len(bad_items)} item(s) flagged for review "
                               f"(too hard, too easy, or poor discrimination).",
                    "action": "Review flagged items before reusing this assessment; see item_analysis for detail.",
                })

    # 6. Outliers worth a look.
    outlier_records = report.get("outliers", [])
    low_outliers = [o for o in outlier_records if o["direction"] == "low"]
    if low_outliers:
        recs.append({
            "category": "anomaly",
            "priority": "medium",
            "finding": f"{len(low_outliers)} unusually low score(s) detected relative to their subject's "
                       f"typical distribution.",
            "action": "Verify these aren't data-entry errors, then consider individual follow-up.",
        })

    if not recs:
        recs.append({
            "category": "general",
            "priority": "info",
            "finding": "No high-priority issues detected against the current thresholds.",
            "action": "No action required; continue routine monitoring.",
        })

    return recs
