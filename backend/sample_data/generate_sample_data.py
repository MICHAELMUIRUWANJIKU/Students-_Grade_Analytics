"""
Generates a realistic synthetic sample dataset (student_marks_sample.csv)
for testing and demoing the app. Not part of the production pipeline —
run manually: `python generate_sample_data.py`.
"""
import numpy as np
import pandas as pd

rng = np.random.default_rng(42)

N_STUDENTS = 120
CLASSES = ["9", "10"]
SECTIONS = ["A", "B"]
SUBJECTS = ["Mathematics", "English", "Science", "History", "Art"]
ASSESSMENTS = [
    ("ASMT01", "Quiz 1", "2025-02-05"),
    ("ASMT02", "Midterm 1", "2025-03-10"),
    ("ASMT03", "Quiz 2", "2025-04-02"),
    ("ASMT04", "Final", "2025-05-20"),
]
GENDERS = ["M", "F"]
SES = ["Low", "Medium", "High"]

students = []
for i in range(1, N_STUDENTS + 1):
    students.append({
        "student_id": f"S{i:04d}",
        "student_name": f"Student {i}",
        "class": rng.choice(CLASSES),
        "section": rng.choice(SECTIONS),
        "gender": rng.choice(GENDERS),
        "socio_economic_status": rng.choice(SES, p=[0.3, 0.5, 0.2]),
        # latent ability per student, drives correlated performance across subjects/time
        "_ability": rng.normal(70, 12),
        "_trend": rng.normal(0.8, 2.5),  # improving/declining slope per term
    })

rows = []
for s in students:
    for subject in SUBJECTS:
        subject_difficulty = {"Mathematics": -5, "English": 3, "Science": -2, "History": 4, "Art": 6}[subject]
        for term_idx, (aid, aname, date) in enumerate(ASSESSMENTS):
            base = s["_ability"] + subject_difficulty + s["_trend"] * term_idx
            noise = rng.normal(0, 7)
            pct = np.clip(base + noise, 2, 100)
            total_marks = 100
            marks_obtained = round(total_marks * pct / 100)
            rows.append({
                "student_id": s["student_id"],
                "student_name": s["student_name"],
                "class": s["class"],
                "section": s["section"],
                "gender": s["gender"],
                "socio_economic_status": s["socio_economic_status"],
                "assessment_id": aid,
                "assessment_name": aname,
                "date": date,
                "subject": subject,
                "total_marks": total_marks,
                "marks_obtained": marks_obtained,
            })

df = pd.DataFrame(rows)

# Inject a bit of realistic messiness: a few missing values, one negative
# score (data-entry error), a couple of duplicate rows.
missing_idx = rng.choice(df.index, size=15, replace=False)
df.loc[missing_idx, "marks_obtained"] = np.nan
df.loc[df.sample(3, random_state=1).index, "marks_obtained"] = -5
dupes = df.sample(4, random_state=2)
df = pd.concat([df, dupes], ignore_index=True)

df.to_csv("student_marks_sample.csv", index=False)
print(f"Wrote student_marks_sample.csv with {len(df)} rows, {df['student_id'].nunique()} students")

# ---- Item-level sample (optional, separate file) ----
# One assessment (Midterm 1, Mathematics only) with 10 questions, to
# demonstrate item-analysis / Cronbach's alpha.
item_rows = []
for s in students:
    ability = s["_ability"]
    for q in range(1, 11):
        item_difficulty = rng.uniform(-10, 10)
        p_correct = np.clip((ability + item_difficulty) / 100, 0.05, 0.98)
        item_total = 10
        item_score = rng.binomial(item_total, p_correct)
        item_rows.append({
            "student_id": s["student_id"],
            "assessment_id": "ASMT02",
            "subject": "Mathematics",
            "item_id": f"Q{q}",
            "item_total_marks": item_total,
            "item_marks_obtained": item_score,
        })
item_df = pd.DataFrame(item_rows)
item_df.to_csv("student_item_level_sample.csv", index=False)
print(f"Wrote student_item_level_sample.csv with {len(item_df)} rows")
