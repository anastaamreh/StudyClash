from pathlib import Path

p = Path("app/match.tsx")
s = p.read_text(encoding="utf-8")

old_line = '} else if (msg.type === "match_start") {'
new_line = '} else if (msg.type === "match_start" || msg.type === "match_found") {'

if old_line in s:
    s = s.replace(old_line, new_line, 1)
    p.write_text(s, encoding="utf-8")
    print("OK: match.tsx now handles both match_found and match_start")
else:
    print("WARN: line not found")
