from pathlib import Path
import re

p = Path("mobile/app/match.tsx")
s = p.read_text(encoding="utf-8")

# 1) Add server-sync state variables right after selectedIndex
if "revealedCorrectIdx" not in s:
    s = re.sub(
        r'(const \[selectedIndex,\s*setSelectedIndex\]\s*=\s*useState<number \| null>\(null\);)',
        r'''\1
  const [revealedCorrectIdx, setRevealedCorrectIdx] = useState<number | null>(null);
  const myUserIdRef = useRef<number | null>(null);''',
        s,
        count=1,
    )

# 2) Ensure myUserIdRef is populated before connecting WS
if "myUserIdRef.current =" not in s:
    s = s.replace(
        'const url = await buildMatchWsUrl(subject, count, difficulty);',
        '''const cachedMe = await getCachedUser().catch(() => null);
        if (cachedMe?.id) myUserIdRef.current = cachedMe.id;
        const url = await buildMatchWsUrl(subject, count, difficulty);''',
        1,
    )

# 3) Add question, question_result, and match_over handlers cleanly right before `else if (msg.type === "error")`
sync_handlers = '''            } else if (msg.type === "question") {
              setCurrentIndex(typeof msg.index === "number" ? msg.index : 0);
              setSelectedIndex(null);
              setRevealedCorrectIdx(null);
              setTimeLeft(QUESTION_SECONDS);
              setPhase("playing");
            } else if (msg.type === "question_result") {
              if (typeof msg.correct_index === "number") {
                setRevealedCorrectIdx(msg.correct_index);
              }
              if (msg.scores && myUserIdRef.current !== null) {
                const myId = String(myUserIdRef.current);
                if (typeof msg.scores[myId] === "number") {
                  setMyScore(msg.scores[myId]);
                }
                const oppEntry = Object.entries(msg.scores).find(([k]) => k !== myId);
                if (oppEntry && typeof oppEntry[1] === "number") {
                  setOpponentScore(oppEntry[1] as number);
                }
              }
            } else if (msg.type === "match_end" || msg.type === "match_over") {
              if (msg.scores && myUserIdRef.current !== null) {
                const myId = String(myUserIdRef.current);
                if (typeof msg.scores[myId] === "number") {
                  setMyScore(msg.scores[myId]);
                }
                const oppEntry = Object.entries(msg.scores).find(([k]) => k !== myId);
                if (oppEntry && typeof oppEntry[1] === "number") {
                  setOpponentScore(oppEntry[1] as number);
                }
              }
              fetchMe().catch(() => undefined);
              setPhase("finished");
            } else if (msg.type === "error") {'''

if 'msg.type === "question_result"' not in s:
    # Replace existing match_end/match_over block + error line if present
    pattern = r'\}\s*else if \(msg\.type === "match_end" \|\| msg\.type === "match_over"\) \{[\s\S]*?\} else if \(msg\.type === "error"\) \{'
    if re.search(pattern, s):
        s = re.sub(pattern, sync_handlers, s, count=1)
        print("OK: Replaced match_end/match_over with full question/question_result/match_over handlers")
    else:
        s = s.replace('} else if (msg.type === "error") {', sync_handlers, 1)
        print("OK: Inserted question/question_result/match_over handlers before error")

# 4) In handleAnswer: for human mode, ONLY lock selection & send chosen_index to server (no local score, no setTimeout, no waiting text)
if 'if (mode === "human") {' not in s[s.find("const handleAnswer"):s.find("const handleAnswer")+1500]:
    s = s.replace(
        '    setSelectedIndex(optionIdx);\n    const currentQ = questions[currentIndex] as any;',
        '''    setSelectedIndex(optionIdx);

    if (mode === "human") {
      if (wsRef.current && wsRef.current.readyState === WebSocket.OPEN) {
        wsRef.current.send(
          JSON.stringify({
            type: "answer",
            chosen_index: optionIdx,
          })
        );
      }
      return;
    }

    const currentQ = questions[currentIndex] as any;''',
        1,
    )
    print("OK: handleAnswer now locks silently and waits for server in human mode")

# 5) Delay option color reveal in human mode until revealedCorrectIdx arrives from server
if "const revealNow =" not in s:
    s = s.replace(
        '''          const isPicked = selectedIndex === idx;
          const isRight = selectedIndex !== null && idx === correctIdx;
          const isWrong = isPicked && idx !== correctIdx;''',
        '''          const isPicked = selectedIndex === idx;
          const revealNow = mode === "ai" ? selectedIndex !== null : revealedCorrectIdx !== null;
          const targetCorrect = mode === "ai" ? correctIdx : revealedCorrectIdx;
          const isRight = revealNow && idx === targetCorrect;
          const isWrong = revealNow && isPicked && idx !== targetCorrect;''',
        1,
    )
    print("OK: Option reveal delayed until server sends question_result")

p.write_text(s, encoding="utf-8")
print("DONE: mobile/app/match.tsx updated successfully")
