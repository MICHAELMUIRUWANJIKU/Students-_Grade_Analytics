"""
Renders the analysis report dict into a single self-contained HTML file
(no external assets) so it can be emailed, printed to PDF via the
browser, or archived. This is the "static report" deliverable requested
alongside the interactive dashboard.
"""
from __future__ import annotations

from datetime import datetime
from typing import Any

from jinja2 import Environment, BaseLoader

_TEMPLATE = r"""
<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<title>Student Marks Analysis Report</title>
<style>
  body { font-family: -apple-system, Segoe UI, Roboto, sans-serif; max-width: 960px; margin: 40px auto; padding: 0 20px; color: #1c1c1c; line-height: 1.5; }
  h1 { border-bottom: 3px solid #2b6cb0; padding-bottom: 8px; }
  h2 { margin-top: 40px; color: #2b6cb0; border-bottom: 1px solid #ddd; padding-bottom: 4px; }
  h3 { margin-top: 24px; }
  table { border-collapse: collapse; width: 100%; margin: 12px 0; font-size: 14px; }
  th, td { border: 1px solid #ddd; padding: 6px 10px; text-align: left; }
  th { background: #f4f6f8; }
  .stat-grid { display: grid; grid-template-columns: repeat(4, 1fr); gap: 10px; margin: 12px 0; }
  .stat-box { background: #f4f6f8; border-radius: 6px; padding: 10px 14px; }
  .stat-box .label { font-size: 12px; color: #666; text-transform: uppercase; }
  .stat-box .value { font-size: 20px; font-weight: 600; }
  .rec { border-left: 4px solid #2b6cb0; background: #f4f6f8; padding: 10px 14px; margin: 10px 0; border-radius: 0 6px 6px 0; }
  .rec.high { border-color: #c53030; }
  .rec.medium { border-color: #d69e2e; }
  .rec.low, .rec.info { border-color: #38a169; }
  .badge { display: inline-block; padding: 2px 8px; border-radius: 10px; font-size: 11px; font-weight: 600; text-transform: uppercase; }
  .badge.high { background: #fed7d7; color: #822727; }
  .badge.medium { background: #fefcbf; color: #744210; }
  .badge.low, .badge.info { background: #c6f6d5; color: #22543d; }
  .muted { color: #666; font-size: 13px; }
  .summary-box { background: #ebf8ff; border: 1px solid #90cdf4; border-radius: 8px; padding: 16px 20px; margin: 16px 0; }
</style>
</head>
<body>

<h1>Student Marks Analysis Report</h1>
<p class="muted">Generated {{ generated_at }} {% if filename %}&middot; source file: {{ filename }}{% endif %}</p>

<div class="summary-box">
  <strong>Summary:</strong> {{ overall.n }} records analyzed, cohort mean score {{ overall.mean }}%
  (median {{ overall.median }}%, std dev {{ overall.std }}). {{ recommendations|length }} recommendation(s) below.
</div>

<h2>1. Descriptive Statistics</h2>
<div class="stat-grid">
  <div class="stat-box"><div class="label">Mean</div><div class="value">{{ overall.mean }}%</div></div>
  <div class="stat-box"><div class="label">Median</div><div class="value">{{ overall.median }}%</div></div>
  <div class="stat-box"><div class="label">Std Dev</div><div class="value">{{ overall.std }}</div></div>
  <div class="stat-box"><div class="label">Range</div><div class="value">{{ overall.range }}</div></div>
</div>

<h3>By Subject</h3>
<table>
<tr><th>Subject</th><th>N</th><th>Mean</th><th>Median</th><th>Std</th><th>Min</th><th>Max</th></tr>
{% for subj, s in by_subject.items() %}
<tr><td>{{ subj }}</td><td>{{ s.n }}</td><td>{{ s.mean }}</td><td>{{ s.median }}</td><td>{{ s.std }}</td><td>{{ s.min }}</td><td>{{ s.max }}</td></tr>
{% endfor %}
</table>

<h2>2. Top &amp; Bottom Performers</h2>
<table>
<tr><th>Rank</th><th>Student ID</th><th>Name</th><th>Mean %</th></tr>
{% for s in top_performers %}
<tr><td>Top</td><td>{{ s.student_id }}</td><td>{{ s.get('student_name','') }}</td><td>{{ s.mean_pct }}</td></tr>
{% endfor %}
{% for s in bottom_performers %}
<tr><td>Bottom</td><td>{{ s.student_id }}</td><td>{{ s.get('student_name','') }}</td><td>{{ s.mean_pct }}</td></tr>
{% endfor %}
</table>

<h2>3. Class / Section Comparison</h2>
<table>
<tr><th>Rank</th><th>Group</th><th>N Students</th><th>Mean %</th><th>Std</th></tr>
{% for c in by_class %}
<tr><td>{{ c.rank }}</td><td>{{ c.get('class', c.get('section','')) }}</td><td>{{ c.n_students }}</td><td>{{ c.mean_pct }}</td><td>{{ c.std_pct }}</td></tr>
{% endfor %}
</table>

<h2>4. Predictive Model</h2>
{% if predictive_model and predictive_model.status == 'ok' %}
<p>Algorithm: <strong>{{ predictive_model.algorithm }}</strong> &middot;
   Cross-validated accuracy: <strong>{{ (predictive_model.cv_accuracy_mean*100)|round(1) }}%</strong>
   (&plusmn;{{ (predictive_model.cv_accuracy_std*100)|round(1) }}) &middot;
   Held-out test accuracy: <strong>{{ (predictive_model.test_accuracy*100)|round(1) }}%</strong></p>
<h3>Feature importance (which subjects drive the pass/fail prediction)</h3>
<table>
<tr><th>Subject</th><th>Importance</th></tr>
{% for f in predictive_model.feature_importances %}
<tr><td>{{ f.subject }}</td><td>{{ f.importance }}</td></tr>
{% endfor %}
</table>
{% else %}
<p class="muted">Predictive model skipped: {{ predictive_model.reason if predictive_model else 'disabled in config.yaml' }}</p>
{% endif %}

<h2>5. Equity / Fairness</h2>
{% if fairness %}
{% for attr, result in fairness.items() %}
<h3>{{ attr }}</h3>
{% if result.available and result.groups %}
<table>
<tr><th>Group</th><th>N Students</th><th>Mean %</th><th>Pass Rate %</th></tr>
{% for g, v in result.groups.items() %}
<tr><td>{{ g }}</td><td>{{ v.n_students }}</td><td>{{ v.mean_pct }}</td><td>{{ v.pass_rate_pct }}</td></tr>
{% endfor %}
</table>
<p class="muted">{{ result.interpretation }}</p>
{% else %}
<p class="muted">Not enough data to compare subgroups for this attribute.</p>
{% endif %}
{% endfor %}
{% else %}
<p class="muted">Fairness analysis disabled in config.yaml.</p>
{% endif %}

<h2>6. Recommendations</h2>
{% for r in recommendations %}
<div class="rec {{ r.priority }}">
  <span class="badge {{ r.priority }}">{{ r.priority }}</span>
  <strong>{{ r.category }}</strong> — {{ r.finding }}<br>
  <span class="muted">{{ r.action }}</span>
</div>
{% endfor %}

<p class="muted" style="margin-top:40px; border-top:1px solid #ddd; padding-top:10px;">
  Generated by the Student Marks Analytics pipeline. Fairness and equity findings describe outcome
  differences, not causes — see the README before acting on them.
</p>

</body>
</html>
"""


def render_html_report(report: dict[str, Any], filename: str = "") -> str:
    env = Environment(loader=BaseLoader(), autoescape=True)
    template = env.from_string(_TEMPLATE)
    return template.render(
        generated_at=datetime.now().strftime("%Y-%m-%d %H:%M"),
        filename=filename,
        overall=report["descriptive"]["overall"],
        by_subject=report["descriptive"]["by_subject"],
        top_performers=report["performance"]["top_bottom_performers"]["top"],
        bottom_performers=report["performance"]["top_bottom_performers"]["bottom"],
        by_class=report["comparative"]["by_class"],
        predictive_model=report["predictive_model"],
        fairness=report["fairness"],
        recommendations=report["recommendations"],
    )
