from pathlib import Path

# ===== 1. تحديث ws_manager.py =====
ws_path = Path("ws_manager.py")
ws = ws_path.read_text(encoding="utf-8")

# تحديث _queue_key ليشمل difficulty
ws = ws.replace(
    "def _queue_key(self, subject: str) -> str:\n        return subject",
    "def _queue_key(self, subject: str, difficulty: str = 'medium') -> str:\n        return f'{subject}:{difficulty}'"
)

# تحديث _load_questions للفلترة حسب difficulty حصراً
old_load = """    def _load_questions(self, subject: str, count: int) -> List[dict]:
        db = SessionLocal()
        try:
            rows = (
                db.query(Question)
                .filter(
                    Question.subject == subject,
                    Question.is_active == True
                )"""
new_load = """    def _load_questions(self, subject: str, count: int, difficulty: str = "medium") -> List[dict]:
        db = SessionLocal()
        try:
            rows = (
                db.query(Question)
                .filter(
                    Question.subject == subject,
                    Question.difficulty == difficulty,
                    Question.is_active == True
                )"""
if old_load in ws:
    ws = ws.replace(old_load, new_load, 1)

# تحديث join_queue لقبول difficulty وتمريره
ws = ws.replace(
    """        subject: str,
        count: int,
        player: PlayerSession""",
    """        subject: str,
        count: int,
        player: PlayerSession,
        difficulty: str = "medium\""""
)
ws = ws.replace(
    "key = self._queue_key(subject)",
    "key = self._queue_key(subject, difficulty)"
)
ws = ws.replace(
    '"subject": subject,\n            "question_count": count,',
    '"subject": subject,\n            "difficulty": difficulty,\n            "question_count": count,'
)
ws = ws.replace(
    "await self._create_room(subject, shared_count, opponent, player)",
    "await self._create_room(subject, shared_count, opponent, player, difficulty)"
)

# تحديث _create_room و _load_questions داخلها
ws = ws.replace(
    """        subject: str,
        count: int,
        p1: PlayerSession,
        p2: PlayerSession""",
    """        subject: str,
        count: int,
        p1: PlayerSession,
        p2: PlayerSession,
        difficulty: str = "medium\""""
)
ws = ws.replace(
    "questions = self._load_questions(subject, count)",
    "questions = self._load_questions(subject, count, difficulty)"
)

ws_path.write_text(ws, encoding="utf-8")
print("OK: ws_manager.py updated")

# ===== 2. تحديث main.py =====
main_path = Path("main.py")
m = main_path.read_text(encoding="utf-8")

# إضافة FIXED_DIFFICULTIES
if "FIXED_DIFFICULTIES" not in m:
    m = m.replace(
        "FIXED_SUBJECTS = [",
        'FIXED_DIFFICULTIES = ("easy", "medium", "hard")\n\nFIXED_SUBJECTS = [',
        1
    )

# تحديث StartAIRequest / payload إذا وجد
m = m.replace(
    "subject: str\n    question_count: Literal[5, 10, 20]\n    session_key:",
    'subject: str\n    difficulty: Literal["easy", "medium", "hard"] = "medium"\n    question_count: Literal[5, 10, 20]\n    session_key:'
)

# تحديث GET /questions
old_get_q = """    subject: str = Query(...),
    limit: int = Query(5, ge=1, le=20),
    db: Session = Depends(get_db),"""
new_get_q = """    subject: str = Query(...),
    difficulty: str = Query("medium"),
    limit: int = Query(5, ge=1, le=20),
    db: Session = Depends(get_db),"""
if old_get_q in m:
    m = m.replace(old_get_q, new_get_q, 1)

old_get_q_filter = """            Question.subject == subject,
            Question.is_active == True"""
new_get_q_filter = """            Question.subject == subject,
            Question.difficulty == difficulty,
            Question.is_active == True"""
if old_get_q_filter in m:
    m = m.replace(old_get_q_filter, new_get_q_filter, 1)

# تحديث عداد الأسئلة عند بدء AI match
old_ai_filter = """            Question.subject == payload.subject,
            Question.is_active == True"""
new_ai_filter = """            Question.subject == payload.subject,
            Question.difficulty == payload.difficulty,
            Question.is_active == True"""
if old_ai_filter in m:
    m = m.replace(old_ai_filter, new_ai_filter, 1)

# تحديث WebSocket /ws/match
old_ws_sig = """    subject: str = Query(...),
    count: int = Query(5),
):
    if subject not in FIXED_SUBJECTS or count not in (5, 10, 20):"""
new_ws_sig = """    subject: str = Query(...),
    count: int = Query(5),
    difficulty: str = Query("medium"),
):
    if subject not in FIXED_SUBJECTS or count not in (5, 10, 20) or difficulty not in FIXED_DIFFICULTIES:"""
if old_ws_sig in m:
    m = m.replace(old_ws_sig, new_ws_sig, 1)

old_ws_join = """            subject=subject,
            count=count,
            player=player
        )"""
new_ws_join = """            subject=subject,
            count=count,
            player=player,
            difficulty=difficulty
        )"""
if old_ws_join in m:
    m = m.replace(old_ws_join, new_ws_join, 1)

main_path.write_text(m, encoding="utf-8")
print("OK: main.py updated")
