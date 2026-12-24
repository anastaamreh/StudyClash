import json
import sys
from sqlalchemy import func
from database import SessionLocal
import models

if len(sys.argv) < 2:
    print("Usage: python import_questions.py <file.json>")
    sys.exit(1)

path = sys.argv[1]
with open(path, "r", encoding="utf-8-sig") as f:
    items = json.load(f)

db = SessionLocal()
added = 0
skipped = 0

for q in items:
    subj = q["subject"].strip()
    text = q["question_text"].strip()
    exists = (
        db.query(models.Question)
        .filter(
            models.Question.subject == subj,
            func.lower(models.Question.question_text) == text.lower(),
        )
        .first()
    )
    if exists:
        skipped += 1
        continue
    db.add(
        models.Question(
            subject=subj,
            question_text=text,
            options=q["options"],
            correct_index=int(q["correct_index"]),
            difficulty=q["difficulty"],
            is_active=True,
        )
    )
    added += 1

db.commit()
total_all = db.query(models.Question).count()
subj_name = items[0]["subject"] if items else ""
total_subj = db.query(models.Question).filter(models.Question.subject == subj_name).count() if subj_name else 0
db.close()
print(f"DONE: Added={added}, SkippedDuplicates={skipped} | {subj_name} Total={total_subj} | Grand Total={total_all}")
