import math, struct, wave
from pathlib import Path
import re

# --- Generate WAV files in assets/sounds/ ---
sound_dir = Path("assets/sounds")
sound_dir.mkdir(parents=True, exist_ok=True)
SAMPLE_RATE = 44100

def write_tones(filename, notes, wave_type="sine", volume=0.85):
    frames = bytearray()
    for freq, dur in notes:
        n_samples = int(SAMPLE_RATE * dur)
        for i in range(n_samples):
            t = i / SAMPLE_RATE
            env = max(0.0, 1.0 - (i / n_samples) * 0.9)
            if wave_type == "sine":
                val = math.sin(2 * math.pi * freq * t)
            else:
                # crisp sawtooth/buzzer for wrong answer
                val = 2.0 * (t * freq - math.floor(0.5 + t * freq))
            sample = int(max(-1.0, min(1.0, val * env * volume)) * 32767)
            frames.extend(struct.pack("<h", sample))
    with wave.open(str(sound_dir / filename), "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(SAMPLE_RATE)
        wf.writeframes(bytes(frames))

# Bright loud ascending chime (Correct / Green)
write_tones("correct.wav", [(659.25, 0.14), (1046.50, 0.28)], wave_type="sine", volume=0.9)
# Distinct loud descending buzzer (Wrong / Red)
write_tones("wrong.wav", [(260.0, 0.16), (175.0, 0.28)], wave_type="saw", volume=0.75)
print("OK: Generated assets/sounds/correct.wav and wrong.wav")

# --- Patch mobile/app/match.tsx ---
p = Path("app/match.tsx")
s = p.read_text(encoding="utf-8")

# Add expo-av & Platform import
if 'from "expo-av"' not in s:
    s = s.replace(
        'import React,',
        'import { Audio } from "expo-av";\nimport { Platform } from "react-native";\nimport React,',
        1,
    )

# Replace playResultSound with cross-platform (Web + iOS/Android) version
cross_platform_sound = '''const playResultSound = async (isCorrect: boolean) => {
  try {
    if (Platform.OS === "web" && typeof window !== "undefined" && ((window as any).AudioContext || (window as any).webkitAudioContext)) {
      const AudioCtx = (window as any).AudioContext || (window as any).webkitAudioContext;
      const ctx = new AudioCtx();
      if (ctx.state === "suspended") await ctx.resume().catch(() => undefined);
      const now = ctx.currentTime;
      const osc = ctx.createOscillator();
      const gain = ctx.createGain();
      osc.type = isCorrect ? "sine" : "sawtooth";
      osc.frequency.setValueAtTime(isCorrect ? 659.25 : 260, now);
      osc.frequency.setValueAtTime(isCorrect ? 1046.5 : 175, now + 0.14);
      gain.gain.setValueAtTime(0.6, now);
      gain.gain.exponentialRampToValueAtTime(0.01, now + 0.42);
      osc.connect(gain);
      gain.connect(ctx.destination);
      osc.start(now);
      osc.stop(now + 0.42);
      return;
    }

    // Native iOS / Android playback via expo-av
    await Audio.setAudioModeAsync({
      playsInSilentModeIOS: true,
      shouldDuckAndroid: true,
    });
    const source = isCorrect
      ? require("../assets/sounds/correct.wav")
      : require("../assets/sounds/wrong.wav");
    const { sound } = await Audio.Sound.createAsync(source, { volume: 1.0 });
    await sound.playAsync();
    sound.setOnPlaybackStatusUpdate((status) => {
      if ("didJustFinish" in status && status.didJustFinish) {
        sound.unloadAsync().catch(() => undefined);
      }
    });
  } catch {
    // ignore audio errors
  }
};'''

sound_pattern = r'const playResultSound = (?:async )?\(isCorrect: boolean\) => \{[\s\S]*?\n\};'
if re.search(sound_pattern, s):
    s = re.sub(sound_pattern, cross_platform_sound, s, count=1)
    print("OK: Replaced playResultSound with cross-platform Web + Native Audio")
else:
    s = s.replace("export default function MatchScreen()", cross_platform_sound + "\n\nexport default function MatchScreen()", 1)
    print("OK: Inserted cross-platform playResultSound")

# Force unmistakable Honey/Amber inline style on TouchableOpacity directly
honey_inline = '(mode === "human" && selectedIndex === idx && revealedCorrectIdx === null) && { backgroundColor: "#D97706", borderColor: "#FBBF24", borderWidth: 2 },'
if 'backgroundColor: "#D97706"' not in s:
    # Insert right before onPress={() => handleAnswer(idx)} closing style array
    replaced = re.sub(
        r'(isWrong\s*&&\s*styles\.optionWrong,?)',
        honey_inline + "\n                " + r'\1',
        s,
        count=1,
    )
    if replaced != s:
        s = replaced
        print("OK: Added inline Honey/Amber style to TouchableOpacity")
    else:
        print("WARN: Could not locate isWrong && styles.optionWrong")
else:
    print("OK: Honey/Amber inline style already present")

p.write_text(s, encoding="utf-8")
print("DONE: match.tsx updated for native sound + honey pending highlight")
