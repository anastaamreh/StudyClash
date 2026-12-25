import json, random
from collections import Counter
from database import SessionLocal  # عدل الاسم إذا كان ملف قاعدة البيانات مختلفاً
from models import Question        # عدل الاسم إذا كان موديل السؤال مختلفاً

db = SessionLocal()
try:
    all_q = db.query(Question).all()
    print(f"Total questions in DB: {len(all_q)}\n")

    # تجميع حسب (المادة، الصعوبة)
    groups = {}
    for q in all_q:
        key = (q.subject, q.difficulty)
        groups.setdefault(key, []).append(q)

    print("=== Summary per Subject & Difficulty ===")
    for (subj, diff) in sorted(groups.keys()):
        print(f"  {subj:18s} | {diff:8s} | count={len(groups[(subj, diff)])}")

    print("\n=== Rebalancing correct_index evenly (25% per option) ===")
    for (subj, diff), qs in sorted(groups.items()):
        random.shuffle(qs)
        n = len(qs)
        # توزيع متوازن 0,1,2,3 (مثلاً في 67: 17, 17, 17, 16)
        targets = [i % 4 for i in range(n)]
        random.shuffle(targets)

        for q, target_idx in zip(qs, targets):
            opts = list(q.options) if isinstance(q.options, list) else json.loads(q.options)
            if len(opts) != 4:
                continue
            correct_text = opts[q.correct_index]
            wrong_texts = [opt for i, opt in enumerate(opts) if i != q.correct_index]
            random.shuffle(wrong_texts)

            new_opts = wrong_texts[:target_idx] + [correct_text] + wrong_texts[target_idx:]
            q.options = new_opts if isinstance(q.options, list) else json.dumps(new_opts, ensure_ascii=False)
            q.correct_index = target_idx

        dist = Counter(q.correct_index for q in qs)
        print(f"  {subj:18s} | {diff:8s} | 0:{dist[0]} 1:{dist[1]} 2:{dist[2]} 3:{dist[3]}")

    db.commit()
    print("\nDONE: Database updated and balanced successfully.")
finally:
    db.close()
