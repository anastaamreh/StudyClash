from pathlib import Path

p = Path("app/match.tsx")
s = p.read_text(encoding="utf-8")

if "getCachedUser" not in s:
    s = s.replace("  fetchMe,\n", "  fetchMe,\n  getCachedUser,\n", 1)

old_name = 'setOpponentName(msg.opponent_username || "Opponent");'
new_name = '''if (msg.opponent_username) {
                setOpponentName(msg.opponent_username);
              } else if (Array.isArray(msg.players)) {
                getCachedUser().then((me) => {
                  const opp = msg.players.find((pl: any) => !me || pl.id !== me.id);
                  if (opp?.username) setOpponentName(opp.username);
                }).catch(() => undefined);
              }'''

if old_name in s:
    s = s.replace(old_name, new_name, 1)
    p.write_text(s, encoding="utf-8")
    print("OK: Updated opponent name extraction in match.tsx")
else:
    print("SKIP: pattern not found")
