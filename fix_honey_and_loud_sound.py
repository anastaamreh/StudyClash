from pathlib import Path
import re

p = Path("mobile/app/match.tsx")
s = p.read_text(encoding="utf-8")

# ---------------------------------------------------------
# 1. Replace playResultSound with a LOUD, clear chime for BOTH correct & wrong
# ---------------------------------------------------------
loud_sound = '''const playResultSound = (isCorrect: boolean) => {
  try {
    if (typeof window !== "undefined" && ((window as any).AudioContext || (window as any).webkitAudioContext)) {
      const AudioCtx = (window as any).AudioContext || (window as any).webkitAudioContext;
      const ctx = new AudioCtx();
      if (ctx.state === "suspended") {
        ctx.resume().catch(() => undefined);
      }
      const now = ctx.currentTime;

      if (isCorrect) {
        // Loud bright two-tone ascending chime (Green)
        const osc1 = ctx.createOscillator();
        const gain1 = ctx.createGain();
        osc1.type = "sine";
        osc1.frequency.setValueAtTime(659.25, now); // E5
        gain1.gain.setValueAtTime(0.6, now);
        gain1.gain.exponentialRampToValueAtTime(0.01, now + 0.25);
        osc1.connect(gain1);
        gain1.connect(ctx.destination);
        osc1.start(now);
        osc1.stop(now + 0.25);

        const osc2 = ctx.createOscillator();
        const gain2 = ctx.createGain();
        osc2.type = "sine";
        osc2.frequency.setValueAtTime(1046.5, now + 0.12); // C6
        gain2.gain.setValueAtTime(0.65, now + 0.12);
        gain2.gain.exponentialRampToValueAtTime(0.01, now + 0.5);
        osc2.connect(gain2);
        gain2.connect(ctx.destination);
        osc2.start(now + 0.12);
        osc2.stop(now + 0.5);
      } else {
        // Loud distinct two-tone descending buzzer (Red)
        const osc1 = ctx.createOscillator();
        const gain1 = ctx.createGain();
        osc1.type = "sawtooth";
        osc1.frequency.setValueAtTime(260, now);
        gain1.gain.setValueAtTime(0.5, now);
        gain1.gain.exponentialRampToValueAtTime(0.01, now + 0.2);
        osc1.connect(gain1);
        gain1.connect(ctx.destination);
        osc1.start(now);
        osc1.stop(now + 0.2);

        const osc2 = ctx.createOscillator();
        const gain2 = ctx.createGain();
        osc2.type = "sawtooth";
        osc2.frequency.setValueAtTime(180, now + 0.16);
        gain2.gain.setValueAtTime(0.55, now + 0.16);
        gain2.gain.exponentialRampToValueAtTime(0.01, now + 0.45);
        osc2.connect(gain2);
        gain2.connect(ctx.destination);
        osc2.start(now + 0.16);
        osc2.stop(now + 0.45);
      }
    }
  } catch {
    // ignore audio errors
  }
};'''

sound_pattern = r'const playResultSound = \(isCorrect: boolean\) => \{[\s\S]*?\n\};'
if re.search(sound_pattern, s):
    s = re.sub(sound_pattern, loud_sound, s, count=1)
    print("OK: Upgraded playResultSound to LOUD chime for both correct & wrong")
else:
    s = s.replace("export default function MatchScreen()", loud_sound + "\n\nexport default function MatchScreen()", 1)
    print("OK: Inserted loud playResultSound")

# ---------------------------------------------------------
# 2. Force Honey/Amber highlight directly on the TouchableOpacity style
# ---------------------------------------------------------
# Inject inline style condition directly before `isWrong && styles.optionWrong` or `onPress={() => handleAnswer(idx)}`
if "optionPendingHoney" in s:
    # Upgrade existing honey style to be unmistakably bright honey/amber
    s = re.sub(
        r'optionPendingHoney:\s*\{[^}]*\}',
        '''optionPendingHoney: {
    backgroundColor: "#D97706",
    borderColor: "#FBBF24",
    borderWidth: 2,
  }''',
        s,
        count=1,
    )
    print("OK: Upgraded optionPendingHoney color to solid bright honey (#D97706 / #FBBF24)")
else:
    s = s.replace(
        "optionRight: {",
        '''optionPendingHoney: {
    backgroundColor: "#D97706",
    borderColor: "#FBBF24",
    borderWidth: 2,
  },
  optionRight: {''',
        1,
    )
    print("OK: Added optionPendingHoney style definition")

# Apply the honey style directly using state variables (no dependency on isPendingHoney variable)
honey_condition = 'mode === "human" && selectedIndex === idx && revealedCorrectIdx === null && styles.optionPendingHoney,'
if "styles.optionPendingHoney" not in s:
    s = s.replace(
        "isWrong && styles.optionWrong,",
        f"{honey_condition}\n                isWrong && styles.optionWrong,",
        1,
    )
    print("OK: Bound optionPendingHoney directly to TouchableOpacity")
elif "isPendingHoney && styles.optionPendingHoney," in s:
    s = s.replace("isPendingHoney && styles.optionPendingHoney,", honey_condition, 1)
    print("OK: Switched TouchableOpacity to direct honey condition")

p.write_text(s, encoding="utf-8")
print("DONE: mobile/app/match.tsx saved")
