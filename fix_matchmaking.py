from pathlib import Path

# 1. Fix backend/ws_manager.py: include questions in match_found payload
ws_path = Path("backend/ws_manager.py")
ws_text = ws_path.read_text(encoding="utf-8")

old_ws = '''                "diamonds_charged": 1,
            })'''
new_ws = '''                "questions": room.questions,
                "diamonds_charged": 1,
            })'''

if '"questions": room.questions' not in ws_text and old_ws in ws_text:
    ws_text = ws_text.replace(old_ws, new_ws, 1)
    ws_path.write_text(ws_text, encoding="utf-8")
    print("OK: Added questions to match_found in backend/ws_manager.py")
else:
    print("SKIP: ws_manager.py already updated or pattern not found")

# 2. Fix mobile/app/match.tsx: handle match_over as well as match_end
match_path = Path("mobile/app/match.tsx")
match_text = match_path.read_text(encoding="utf-8")

old_end = '} else if (msg.type === "match_end") {'
new_end = '} else if (msg.type === "match_end" || msg.type === "match_over") {'

if old_end in match_text:
    match_text = match_text.replace(old_end, new_end, 1)
    match_path.write_text(match_text, encoding="utf-8")
    print("OK: match.tsx now handles match_over")
else:
    print("SKIP: match.tsx already updated or pattern not found")
