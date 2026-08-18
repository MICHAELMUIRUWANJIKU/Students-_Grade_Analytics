# Student Marks Analytics

A full-stack application that ingests student marks (CSV/Excel), runs a comprehensive suite of
statistical, predictive, and equity analyses, and presents the results in an interactive dashboard
and a printable report.

- **Backend**: FastAPI + pandas + scikit-learn (`/backend`)
- **Frontend**: React + Vite + Recharts (`/frontend`)
- **Config-driven**: grade boundaries, column mapping, fairness attributes, and model settings all
  live in `backend/config.yaml` — edit that file, not the code, for most changes.

---

## 1. Quick start (local, no Docker)

### Backend

```bash
cd backend
python -m venv venv && source venv/bin/activate   # Windows: venv\Scripts\activate
pip install -r requirements.txt

# Optional: generate a realistic sample dataset to try the app with
python sample_data/generate_sample_data.py

uvicorn app.main:app --reload --port 8000
```
API docs: http://localhost:8000/docs

### Frontend
```bash
cd frontend
npm install
npm run dev
```
Open http://localhost:5173, then upload `backend/sample_data/student_marks_sample.csv` (or your own file).

### Run tests
```bash
cd backend
pytest --cov=app --cov-report=term-missing
```

## 2. Quick start (Docker)

```bash
docker compose up --build
```
Frontend: http://localhost:3000 · API: http://localhost:8000/docs

---

## 3. Architecture

```
┌──────────────────┐      HTTP/JSON      ┌───────────────────────────┐
│  React frontend   │ ◄─────────────────► │  FastAPI backend            │
│  (Vite, Recharts) │                     │  ingestion → analysis → API │
└──────────────────┘                     └──────────────┬────────────┘
                                                          │
                                            ┌─────────────┴─────────────┐
                                            │ In-memory dataset store    │
                                            │ (swap for Postgres/Redis   │
                                            │  for multi-user/production)│
                                            └────────────────────────────┘
```

**Data flow**: upload → `ingestion.py` (validate/clean) → `pipeline.py` (runs every analysis module) →
JSON report → frontend renders it across dashboard pages, or `html_report.py` renders a static
printable version.

### Why this stack (and its trade-offs)
- **FastAPI**: async, automatic OpenAPI docs (`/docs`), Pydantic validation — good fit for a
  data-processing API with file uploads.
- **pandas/scikit-learn**: the standard, well-documented toolset for this kind of tabular analysis;
  a non-expert extending this codebase will find abundant reference material.
- **React + Recharts**: interactive, componentized dashboard; Recharts is simple enough that adding a
  new chart type doesn't require deep D3 knowledge.
- **In-memory dataset store**: appropriate for the current requirement ("run locally for now", <5k
  students, single user). It is **not** production-multi-user-safe as-is — see §7.

---

## 4. Data schema

Minimum required columns (see `backend/app/analysis/ingestion.py::REQUIRED_CORE_COLUMNS`):

| Column | Type | Notes |
|---|---|---|
| student_id | string | required |
| class | string | required |
| subject | string | required |
| total_marks | number | required, > 0 |
| marks_obtained | number | required, 0 ≤ x ≤ total_marks |

Optional columns (enable additional analyses when present):

| Column | Enables |
|---|---|
| student_name | readable names in reports |
| section | section-level comparison |
| gender, socio_economic_status | equity/fairness analysis |
| assessment_id, assessment_name, date | trend analysis, weighted scoring, cohort progression |
| item_id, item_marks_obtained, item_total_marks | question-level difficulty/discrimination, Cronbach's alpha |

Sample row:
```csv
student_id,student_name,class,section,gender,socio_economic_status,assessment_id,assessment_name,date,subject,total_marks,marks_obtained
S001,Mike Muiru,10,A,M,Low,ASMT01,Midterm 1,2025-03-10,Mathematics,100,78
```

If your source file uses different header names, **don't rename your file** — edit
`column_mapping` in `backend/config.yaml` instead.

---

## 5. Feature list

| Class of analysis | Module | Notes |
|---|---|---|
| Descriptive statistics | `descriptive.py` | mean/median/mode/std/variance/percentiles, missing-data summary |
| Subject/student performance | `performance.py` | top/bottom performers, pass/fail rates |
| Trend analysis | `trends.py` | per-student slope + cohort progression over time |
| Comparative analysis | `comparative.py` | class/section comparison, z-scores, normalized scores |
| Item/assessment analysis | `item_analysis.py` | difficulty & discrimination indices (needs item-level data) |
| Reliability | `item_analysis.py::cronbachs_alpha` | needs item-level data |
| Correlation & multivariate | `correlation.py` | Pearson/Spearman matrix, PCA |
| Predictive modeling | `predictive.py` | Random Forest / Logistic Regression, CV, permutation-importance explainability |
| Clustering/segmentation | `clustering.py` | KMeans over per-subject profiles |
| Outlier detection | `outliers.py` | IQR or z-score method |
| Equity/fairness | `fairness.py` | subgroup gap + effect size + review flag |
| Custom aggregation | `aggregation.py` | weighted scores, grade boundaries |
| Recommendations | `recommendations.py` | rule-based, human-readable action items |
| Reporting | `reporting/html_report.py` | static, printable HTML |

Dashboard pages (frontend): Upload, Overview, Performance, Trends, Comparisons, Equity, Predictions,
Recommendations (with export links).

---

## 6. Configuration (`backend/config.yaml`)

This is the file to edit for almost any behavior change, without touching code:
- **Grade boundaries** — add/remove/adjust letter-grade cutoffs.
- **Column mapping** — point the app at your file's actual header names.
- **Assessment weights** — how much each assessment type counts toward a subject grade.
- **Fairness attributes** — which columns to run equity analysis on, and the gap threshold that
  triggers a flag.
- **Outlier method** — IQR (default, robust) or z-score.
- **Clustering** — number of segments, or `"auto"` to pick via silhouette score.
- **Predictive model** — algorithm choice, test split, CV folds, hyperparameters.
- **Privacy** — which columns are PII, whether to pseudonymize student IDs on export.

Every field has an inline comment in `config.yaml` explaining what it does.

---

## 7. Security, privacy, and performance

- **PII handling**: `student_name` is treated as PII by default (`privacy.pii_columns`). The
  `/export/deidentified.csv` endpoint drops it and salts+hashes `student_id`. Extend
  `pii_columns` if your data includes other identifying fields.
- **Fairness caveat**: the equity module reports *descriptive* gaps, not causal claims (see
  `fairness.py` docstring). Small subgroups (below `min_group_size`) are excluded from output for
  both statistical validity and privacy.
- **CORS**: `app/main.py` currently allows all origins for local dev convenience — **restrict this**
  (`allow_origins=["https://your-frontend-domain"]`) before any non-local deployment.
- **No authentication**: this is a local/single-user app as built. Before exposing it beyond your own
  machine, add an auth layer (e.g. FastAPI's `OAuth2PasswordBearer` + a proper user store, or put it
  behind your organization's SSO/reverse proxy).
- **Performance**: tested comfortably at ~2,400 rows / 120 students in-process. For much larger
  datasets (100k+ students), the main things to change are: (1) swap the in-memory store for a
  database with the DataFrame stored as Parquet, (2) move analysis to a background job queue so
  uploads don't block on a synchronous HTTP request, (3) consider `polars` instead of `pandas` for
  faster processing on very large files. None of the analysis module APIs need to change for this —
  they all just take a DataFrame in, dict out.
- **Known model limitation**: with a strongly imbalanced pass/fail split (e.g. most students pass),
  permutation feature importances can come out near-zero even for a reasonably accurate model,
  because shuffling a feature barely changes accuracy when the model already predicts the majority
  class most of the time. If you see this, set `class_weight: balanced` on the classifier (add it
  under `predictive_model.hyperparameters` in config.yaml and wire it into `predictive.py`), or
  report precision/recall per class (already available in `classification_report`) instead of relying
  on accuracy alone.

---

## 8. Extending the app

- **Add a new analysis**: create a function in `backend/app/analysis/<new_module>.py` that takes a
  DataFrame (+ config as needed) and returns a plain dict/DataFrame. Call it from
  `pipeline.py::run_full_analysis` and add its result under a new report key. Add a frontend page
  under `frontend/src/pages/` to display it, and a nav entry in `App.jsx`.
- **Add a new grade boundary or fairness attribute**: edit `config.yaml` only.
- **Swap the predictive model**: add a branch in `predictive.py::train_and_evaluate` and a config
  option under `predictive_model.algorithm`.
- **Add SHAP-based explanations**: install `shap`, and add a function in `predictive.py` that computes
  `shap.TreeExplainer(model).shap_values(X_test)` for Random Forest — swap it in wherever
  `permutation_importance` is currently used.

---

## 9. Example output

See `docs/example_report.html` (open in a browser) and `docs/example_report.json` for a full report
generated from the bundled sample dataset (120 students, 5 subjects, 4 assessments each, plus
question-level data for one assessment).

**Sample findings from that run** (illustrative — your data will differ):
- Cohort mean ≈ 70%, with `Art` scoring highest and `Mathematics` lowest on average, consistent with
  the difficulty offsets built into the synthetic data generator.
- Students cluster into ~4 performance segments, from broadly-strong to broadly-at-risk, rather than
  splitting cleanly along a single subject.
- A handful of students show a statistically meaningful declining trend across the four assessments —
  flagged as high-priority in Recommendations.
- The gender/SES fairness check found gaps within the configured threshold on this synthetic dataset
  (as expected, since group membership was assigned independently of ability when generating it).

---

## 10. Assumptions made building this version

- Data arrives as a batch CSV/Excel upload (not a live DB connection or streaming API) — matches your
  stated "small dataset, CSV/Excel upload, batch" requirement.
- One dataset "active" at a time per browser session; no multi-tenant user accounts yet — matches
  "run locally for now."
- Per-item (question-level) data is optional and sparse in typical inputs, so item analysis and
  Cronbach's alpha are skipped gracefully (not treated as errors) when absent — you indicated your
  data granularity was "mixed / not sure yet."
- Fairness analysis is included and enabled by default, per your instruction to include gender and
  socio-economic status — but see the caveat in §7 about not over-interpreting descriptive gaps.

If any of these don't match your actual situation, they're all one-line changes in `config.yaml` or a
small code change — flag it and I can adjust.
