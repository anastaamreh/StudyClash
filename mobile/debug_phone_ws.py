from pathlib import Path

p = Path("app/match.tsx")
s = p.read_text(encoding="utf-8")

# Add visible status updates for debugging WebSocket frames on the phone
old_msg = '''        ws.onmessage = (event) => {
          try {
            const msg = JSON.parse(event.data);
            if (msg.type === "waiting") {'''

new_msg = '''        ws.onmessage = (event) => {
          try {
            const msg = JSON.parse(event.data);
            console.log("[WS_MSG]", msg.type, msg.questions?.length ?? 0);
            if (msg.type === "queued") {
              setStatusText("In queue • Waiting for opponent...");
            } else if (msg.type === "waiting") {'''

if 'msg.type === "queued"' not in s and old_msg in s:
    s = s.replace(old_msg, new_msg, 1)

# Show a clear error if match_found arrives without questions
old_found = '''              if (Array.isArray(msg.questions) && msg.questions.length > 0) {
                setQuestions(msg.questions);
                setPhase("playing");
                setCurrentIndex(0);
                setTimeLeft(QUESTION_SECONDS);
              }'''

new_found = '''              if (Array.isArray(msg.questions) && msg.questions.length > 0) {
                setQuestions(msg.questions);
                setPhase("playing");
                setCurrentIndex(0);
                setTimeLeft(QUESTION_SECONDS);
              } else {
                setStatusText("Match found, but no questions received from server!");
              }'''

if 'no questions received' not in s and old_found in s:
    s = s.replace(old_found, new_found, 1)

p.write_text(s, encoding="utf-8")
print("OK: Added live WS status & empty-questions check to match.tsx")
