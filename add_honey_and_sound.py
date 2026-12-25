from pathlib import Path
import re

p = Path("mobile/app/match.tsx")
s = p.read_text(encoding="utf-8")

# 1) Add lightweight sound helper (Web Audio API for browser + Vibration fallback for mobile)
sound_helper = '''
const playResultSound = (isCorrect: boolean) => {
  try {
    if (typeof window !== "undefined" && ((window as any).AudioContext || (window as any).webkitAudioContext)) {
      const AudioCtx = (window as any).AudioContext || (window as any).webkitAudioContext;
      const ctx = new AudioCtx();
      const now = ctx.currentTime;

      const osc = ctx.createOscillator();
      const gain = ctx.createGain();
      osc.connect(gain);
      gain.connect(ctx.destination);

      if (isCorrect) {
        // Quick bright ascending chime for correct (green)
        osc.type = "sine";
        osc.frequency.setValueAtTime(523.25, now);       // C5
        osc.frequency.exponentialRampToValueAtTime(783.99, now + 0.12); // G5
        gain.gain.setValueAtTime(0.18, now);
        gain.gain.exponentialRampToValueAtTime(0.001, now + 0.35);
        osc.start(now);
        osc.stop(now + 0.35);
      } else {
        // Distinct low descending tone for wrong (red)
        osc.type = "triangle";
        osc.frequency.setValueAtTime(300, now);
        osc.frequency.exponentialRampToValueAtTime(175, now + 0.22);
        gain.gain.setValueAtTime(0.2, now);
        gain.gain.exponentialRampToValueAtTime(0.001, now + 0.35);
        osc.start(now);
        osc.stop(now + 0.35);
      }
    }
  } catch {
    // ignore audio errors
  }
};
'''

if "const playResultSound =" not in s:
    s = s.replace("export default function MatchScreen()", sound_helper + "\nexport default function MatchScreen()", 1)
    print("OK: Added playResultSound helper")

# 2) Keep a ref of selectedIndex so WS callback knows if the player was right or wrong
if "selectedIndexRef" not in s:
    s = s.replace(
        "const myUserIdRef = useRef<number | null>(null);",
        "const myUserIdRef = useRef<number | null>(null);\n  const selectedIndexRef = useRef<number | null>(null);",
        1,
    )
    s = s.replace(
        "setSelectedIndex(null);",
        "setSelectedIndex(null);\n              selectedIndexRef.current = null;",
    )
    s = s.replace(
        "setSelectedIndex(optionIdx);",
        "setSelectedIndex(optionIdx);\n    selectedIndexRef.current = optionIdx;",
        1,
    )
    print("OK: Added selectedIndexRef")

# 3) Play sound when question_result arrives (only at reveal moment)
old_reveal = '''            } else if (msg.type === "question_result") {
              if (typeof msg.correct_index === "number") {
                setRevealedCorrectIdx(msg.correct_index);
              }'''
new_reveal = '''            } else if (msg.type === "question_result") {
              if (typeof msg.correct_index === "number") {
                setRevealedCorrectIdx(msg.correct_index);
                playResultSound(selectedIndexRef.current === msg.correct_index);
              }'''
if "playResultSound(" not in s and old_reveal in s:
    s = s.replace(old_reveal, new_reveal, 1)
    print("OK: Triggered playResultSound on question_result")

# 4) Highlight picked answer in honey/amber ONLY for yourself while waiting for opponent
old_flags = '''          const isPicked = selectedIndex === idx;
          const revealNow = mode === "ai" ? selectedIndex !== null : revealedCorrectIdx !== null;
          const targetCorrect = mode === "ai" ? correctIdx : revealedCorrectIdx;
          const isRight = revealNow && idx === targetCorrect;
          const isWrong = revealNow && isPicked && idx !== targetCorrect;'''

new_flags = '''          const isPicked = selectedIndex === idx;
          const revealNow = mode === "ai" ? selectedIndex !== null : revealedCorrectIdx !== null;
          const targetCorrect = mode === "ai" ? correctIdx : revealedCorrectIdx;
          const isPendingHoney = mode === "human" && isPicked && !revealNow;
          const isRight = revealNow && idx === targetCorrect;
          const isWrong = revealNow && isPicked && idx !== targetCorrect;'''

if "isPendingHoney" not in s and old_flags in s:
    s = s.replace(old_flags, new_flags, 1)
    print("OK: Added isPendingHoney flag")

# Apply styles.optionPendingHoney before optionRight / optionWrong
if "isPendingHoney && styles.optionPendingHoney" not in s:
    s = s.replace(
        "isWrong && styles.optionWrong,",
        "isPendingHoney && styles.optionPendingHoney,\n                isWrong && styles.optionWrong,",
        1,
    )
    print("OK: Applied optionPendingHoney style to option button")

# 5) Add optionPendingHoney color definition (Honey / Amber)
if "optionPendingHoney:" not in s:
    s = s.replace(
        "optionRight: {",
        '''optionPendingHoney: {
    backgroundColor: "rgba(217, 119, 6, 0.35)",
    borderColor: "#F59E0B",
  },
  optionRight: {''',
        1,
    )
    print("OK: Added honey/amber color style")

p.write_text(s, encoding="utf-8")
print("DONE: Updated mobile/app/match.tsx")
