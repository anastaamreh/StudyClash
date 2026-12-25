from pathlib import Path

p = Path("app/create.tsx")
s = p.read_text(encoding="utf-8")

# توحيد ألوان Difficulty لتطابق باقي الأزرار (نفس choiceActive)
s = s.replace(
    '{ key: "easy", label: "Easy", activeBg: "#15803d", activeBorder: "#4ade80" },',
    '{ key: "easy", label: "Easy", activeBg: "#1d4ed8", activeBorder: "#60a5fa" },'
)
s = s.replace(
    '{ key: "hard", label: "Hard", activeBg: "#b91c1c", activeBorder: "#f87171" },',
    '{ key: "hard", label: "Hard", activeBg: "#1d4ed8", activeBorder: "#60a5fa" },'
)

p.write_text(s, encoding="utf-8")
print("OK: Difficulty buttons now match Opponent Mode & Questions style")
