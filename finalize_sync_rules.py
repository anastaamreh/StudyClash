from pathlib import Path

# ---------------------------------------------------------
# 1. Update backend/ws_manager.py
# ---------------------------------------------------------
ws_path = Path("backend/ws_manager.py")
ws = ws_path.read_text(encoding="utf-8")

# Scoring rule:
# - Correct & faster (or sole correct): +2
# - Correct & slower: +1
# - Tie in exact time: +1 each
# - Wrong or timeout: 0
old_score_marker = "    def _score_question(self, room: MatchRoom):"
next_method_marker = "    async def handle_answer(self, user_id: int, chosen_index: int):"

if old_score_marker in ws and next_method_marker in ws:
    start = ws.index(old_score_marker)
    end = ws.index(next_method_marker)
    new_score_block = '''    def _score_question(self, room: MatchRoom):
        p1 = room.p1
        p2 = room.p2

        p1_correct = p1.answered_current and p1.answer_correct
        p2_correct = p2.answered_current and p2.answer_correct

        if p1_correct and not p2_correct:
            p1.score += 2
        elif p2_correct and not p1_correct:
            p2.score += 2
        elif p1_correct and p2_correct:
            if p1.answer_elapsed < p2.answer_elapsed:
                p1.score += 2
                p2.score += 1
            elif p2.answer_elapsed < p1.answer_elapsed:
                p2.score += 2
                p1.score += 1
            else:
                p1.score += 1
                p2.score += 1

'''
    ws = ws[:start] + new_score_block + ws[end:]
    print("OK: _score_question updated")

# Ensure handle_answer accepts timeout (chosen_index = -1) without ending the match
old_handle = '''        elapsed = time.time() - room.question_start_ts

        if elapsed > QUESTION_TIME_LIMIT:
            return'''
new_handle = '''        elapsed = time.time() - room.question_start_ts

        if elapsed > QUESTION_TIME_LIMIT + 1.0:
            return'''
if old_handle in ws:
    ws = ws.replace(old_handle, new_handle, 1)
    print("OK: handle_answer timeout grace period updated")

# Leaderboard: add round points for BOTH players even if one lost
old_rating_marker = "            if user1 and user2:"
commit_marker = "            # Diamonds were already deducted when the match started."
if old_rating_marker in ws and commit_marker in ws:
    r_start = ws.index(old_rating_marker)
    r_end = ws.index(commit_marker)
    new_rating_block = '''            if user1 and user2:
                user1.human_rating += room.p1.score
                user2.human_rating += room.p2.score

'''
    ws = ws[:r_start] + new_rating_block + ws[r_end:]
    print("OK: _save_match_result leaderboard updated")

ws_path.write_text(ws, encoding="utf-8")

# ---------------------------------------------------------
# 2. Update mobile/app/match.tsx
# ---------------------------------------------------------
match_path = Path("mobile/app/match.tsx")
m = match_path.read_text(encoding="utf-8")

# Remove any "Waiting for opponent..." text appended to progressText
m = m.replace(
    '{mode === "human" && waitingForOpp ? " • Waiting for opponent..." : ""}',
    ""
)

# Make sure timer expiring in human mode does NOT end the match or advance locally
# It only locks the player's answer (-1) and waits for the server's question_result
old_handle_ans = '''    if (mode === "human") {
      setWaitingForOpp(true);
      if (wsRef.current && wsRef.current.readyState === WebSocket.OPEN) {
        wsRef.current.send(
          JSON.stringify({
            type: "answer",
            chosen_index: optionIdx,
          })
        );
      }
      return;
    }'''

new_handle_ans = '''    if (mode === "human") {
      if (wsRef.current && wsRef.current.readyState === WebSocket.OPEN) {
        wsRef.current.send(
          JSON.stringify({
            type: "answer",
            chosen_index: optionIdx,
          })
        );
      }
      return;
    }'''

if old_handle_ans in m:
    m = m.replace(old_handle_ans, new_handle_ans, 1)
    print("OK: Removed waiting indicator from human handleAnswer")

# Ensure timer stops cleanly at 0 for human mode and sends timeout (-1) once
old_timer = '''        if (prev <= 1) {
          if (timerRef.current) clearInterval(timerRef.current);
          handleAnswer(-1);
          return 0;
        }'''
new_timer = '''        if (prev <= 1) {
          if (timerRef.current) clearInterval(timerRef.current);
          if (selectedIndex === null) {
            handleAnswer(-1);
          }
          return 0;
        }'''
if old_timer in m:
    m = m.replace(old_timer, new_timer, 1)
    print("OK: Timer safe timeout handling updated")

match_path.write_text(m, encoding="utf-8")
print("OK: match.tsx saved")
