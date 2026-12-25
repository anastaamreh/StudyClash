from pathlib import Path

p = Path("app/match.tsx")
s = p.read_text(encoding="utf-8")

old_err = """        ws.onerror = () => {
          if (active && phase === "waiting") {
            setStatusText("Unable to connect to match server.");
          }
        };"""

new_err = """        ws.onerror = (e: any) => {
          if (active && phase === "waiting") {
            const msg = e?.message ? ` (${e.message})` : "";
            setStatusText(`Unable to connect to match server.${msg}`);
          }
        };
        ws.onclose = (ev: any) => {
          if (active && phase === "waiting") {
            setStatusText(`Match connection closed (code ${ev?.code || "unknown"}${ev?.reason ? ": " + ev.reason : ""}).`);
          }
        };"""

if old_err in s:
    s = s.replace(old_err, new_err, 1)
    p.write_text(s, encoding="utf-8")
    print("OK: WebSocket error & close details added to match.tsx")
else:
    print("WARN: Could not find ws.onerror block")
