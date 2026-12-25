import React, { useEffect, useRef, useState } from "react";
import {
  View,
  Text,
  TouchableOpacity,
  StyleSheet,
  ActivityIndicator,
  ScrollView,
  Alert,
} from "react-native";
import { useLocalSearchParams, useRouter } from "expo-router";
import {
  buildMatchWsUrl,
  fetchMe,
  getCachedUser,
  fetchQuestions,
  QuestionItem,
  startAIMatch,
  submitMatchResult,
} from "../lib/api";

type MatchMode = "ai" | "human";
type MatchPhase = "loading" | "waiting" | "playing" | "finished";

const QUESTION_SECONDS = 15;


const playResultSound = (isCorrect: boolean) => {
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
};

export default function MatchScreen() {
  const router = useRouter();
  const params = useLocalSearchParams<{
    subject?: string;
    count?: string;
    mode?: string;
    difficulty?: string;
  }>();

  const subject = params.subject || "Chemistry";
  const parsedCount = Number(params.count);
  const count: 5 | 10 | 20 =
    parsedCount === 5 || parsedCount === 20 ? parsedCount : 10;
  const mode: MatchMode = params.mode === "human" ? "human" : "ai";
  const difficulty =
    params.difficulty === "easy" || params.difficulty === "hard"
      ? params.difficulty
      : "medium";

  const [phase, setPhase] = useState<MatchPhase>(
    mode === "human" ? "waiting" : "loading"
  );
  const [questions, setQuestions] = useState<QuestionItem[]>([]);
  const [currentIndex, setCurrentIndex] = useState(0);
  const [selectedIndex, setSelectedIndex] = useState<number | null>(null);
  const [revealedCorrectIdx, setRevealedCorrectIdx] = useState<number | null>(null);
  const myUserIdRef = useRef<number | null>(null);
  const selectedIndexRef = useRef<number | null>(null);
  const [myScore, setMyScore] = useState(0);
  const [opponentScore, setOpponentScore] = useState(0);
  const [opponentName, setOpponentName] = useState(
    mode === "ai" ? "StudyBot AI" : "Opponent"
  );
  const [timeLeft, setTimeLeft] = useState(QUESTION_SECONDS);
  const [statusText, setStatusText] = useState("Searching for opponent...");
  const [submitting, setSubmitting] = useState(false);
  const [matchId, setMatchId] = useState<number | null>(null);

  const sessionKeyRef = useRef(
    `${Date.now()}-${Math.random().toString(36).slice(2, 12)}`
  );

  const wsRef = useRef<WebSocket | null>(null);
  const timerRef = useRef<ReturnType<typeof setInterval> | null>(null);

  useEffect(() => {
    let active = true;

    async function initAiMatch() {
      try {
        // Load questions before charging the player.
        const list = await fetchQuestions(subject, count, difficulty);

        if (!active) return;

        if (list.length < count) {
          Alert.alert(
            "Not Enough Questions",
            `Only ${list.length} ${difficulty} questions are available for ${subject}. You need ${count}. No Diamond was deducted.`
          );
          router.back();
          return;
        }

        // Create the match and deduct one Diamond on the backend.
        const started = await startAIMatch(
          subject,
          count,
          sessionKeyRef.current,
          difficulty
        );

        if (!active) return;

        setMatchId(started.match_id);

        // Refresh the cached account information.
        await fetchMe().catch(() => undefined);

        if (!active) return;

        setQuestions(list);
        setPhase("playing");
        setTimeLeft(QUESTION_SECONDS);
      } catch (err: any) {
        if (!active) return;

        Alert.alert(
          "Could Not Start Match",
          err?.message || "The match could not be started. Please try again."
        );
        router.back();
      }
    }

    async function initHumanMatch() {
      try {
        const cachedMe = await getCachedUser().catch(() => null);
        if (cachedMe?.id) myUserIdRef.current = cachedMe.id;
        const url = await buildMatchWsUrl(subject, count, difficulty);
        if (!active) return;
        const ws = new WebSocket(url);
        wsRef.current = ws;

        ws.onopen = () => {
          setStatusText("Connected • Waiting for opponent...");
        };

        ws.onmessage = (event) => {
          try {
            const msg = JSON.parse(event.data);
            console.log("[WS_MSG]", msg.type, msg.questions?.length ?? 0);
            if (msg.type === "queued") {
              setStatusText("In queue • Waiting for opponent...");
            } else if (msg.type === "waiting") {
              setStatusText(msg.message || "Waiting for opponent...");
            } else if (msg.type === "match_start" || msg.type === "match_found") {
              if (msg.opponent_username) {
                setOpponentName(msg.opponent_username);
              } else if (Array.isArray(msg.players)) {
                getCachedUser().then((me) => {
                  const opp = msg.players.find((pl: any) => !me || pl.id !== me.id);
                  if (opp?.username) setOpponentName(opp.username);
                }).catch(() => undefined);
              }

              // The backend deducts the Diamond when the room is created.
              fetchMe().catch(() => undefined);
              if (Array.isArray(msg.questions) && msg.questions.length > 0) {
                setQuestions(msg.questions);
                setPhase("playing");
                setCurrentIndex(0);
                setTimeLeft(QUESTION_SECONDS);
              } else {
                setStatusText("Match found, but no questions received from server!");
              }
            } else if (msg.type === "opponent_score" || msg.type === "score_update") {
              if (typeof msg.opponent_score === "number") {
                setOpponentScore(msg.opponent_score);
              }
                        } else if (msg.type === "question") {
              setCurrentIndex(typeof msg.index === "number" ? msg.index : 0);
              setSelectedIndex(null);
              selectedIndexRef.current = null;
              setRevealedCorrectIdx(null);
              setTimeLeft(QUESTION_SECONDS);
              setPhase("playing");
            } else if (msg.type === "question_result") {
              if (typeof msg.correct_index === "number") {
                setRevealedCorrectIdx(msg.correct_index);
                playResultSound(selectedIndexRef.current === msg.correct_index);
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
            } else if (msg.type === "error") {
              Alert.alert("Match Error", msg.message || "Connection error.");
            }
          } catch {
            // ignore non-JSON frame
          }
        };

        ws.onerror = (e: any) => {
          if (active && phase === "waiting") {
            const msg = e?.message ? ` (${e.message})` : "";
            setStatusText(`Unable to connect to match server.${msg}`);
          }
        };
        ws.onclose = (ev: any) => {
          if (active && phase === "waiting") {
            setStatusText(`Match connection closed (code ${ev?.code || "unknown"}${ev?.reason ? ": " + ev.reason : ""}).`);
          }
        };
      } catch (err: any) {
        if (!active) return;
        Alert.alert("Connection Error", err?.message || "Could not join match.");
        router.back();
      }
    }

    if (mode === "ai") {
      initAiMatch();
    } else {
      initHumanMatch();
    }

    return () => {
      active = false;
      if (timerRef.current) clearInterval(timerRef.current);
      if (wsRef.current) {
        wsRef.current.close();
        wsRef.current = null;
      }
    };
  }, [subject, count, mode, difficulty]);

  useEffect(() => {
    if (phase !== "playing" || selectedIndex !== null) return;

    timerRef.current = setInterval(() => {
      setTimeLeft((prev) => {
        if (prev <= 1) {
          if (timerRef.current) clearInterval(timerRef.current);
          if (selectedIndex === null) {
            handleAnswer(-1);
          }
          return 0;
        }
        return prev - 1;
      });
    }, 1000);

    return () => {
      if (timerRef.current) clearInterval(timerRef.current);
    };
  }, [phase, currentIndex, selectedIndex]);

  const finishAiMatch = async (finalMyScore: number, finalOppScore: number) => {
    setPhase("finished");
    setSubmitting(true);

    try {
      if (matchId === null) {
        throw new Error("Match ID is missing. The result could not be saved.");
      }

      await submitMatchResult({
        match_id: matchId,
        subject,
        mode: "ai",
        question_count: count,
        player1_score: finalMyScore,
        player2_score: finalOppScore,
      });

      await fetchMe().catch(() => undefined);
    } catch (err: any) {
      Alert.alert(
        "Result Saving Error",
        err?.message || "The match result could not be saved."
      );
    } finally {
      setSubmitting(false);
    }
  };

  const handleAnswer = (optionIdx: number) => {
    if (selectedIndex !== null) return;
    if (timerRef.current) clearInterval(timerRef.current);

    setSelectedIndex(optionIdx);
    selectedIndexRef.current = optionIdx;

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

    const currentQ = questions[currentIndex] as any;
    const correctIdx =
      typeof currentQ?.correct_index === "number"
        ? currentQ.correct_index
        : typeof currentQ?.correctIndex === "number"
        ? currentQ.correctIndex
        : -1;

    const isCorrect = optionIdx === correctIdx;
    const newMyScore = myScore + (isCorrect ? 1 : 0);
    setMyScore(newMyScore);

    let newOppScore = opponentScore;
    if (mode === "ai") {
      const botCorrect = Math.random() < 0.65;
      newOppScore = opponentScore + (botCorrect ? 1 : 0);
      setOpponentScore(newOppScore);
    } else if (wsRef.current && wsRef.current.readyState === WebSocket.OPEN) {
      wsRef.current.send(
        JSON.stringify({
          type: "answer",
          question_index: currentIndex,
          selected_index: optionIdx,
          is_correct: isCorrect,
          score: newMyScore,
        })
      );
    }

    setTimeout(() => {
      const nextIdx = currentIndex + 1;
      if (nextIdx < questions.length) {
        setCurrentIndex(nextIdx);
        setSelectedIndex(null);
              selectedIndexRef.current = null;
        setTimeLeft(QUESTION_SECONDS);
      } else {
        if (mode === "ai") {
          finishAiMatch(newMyScore, newOppScore);
        } else {
          setPhase("finished");
        }
      }
    }, 900);
  };

  if (phase === "loading" || phase === "waiting") {
    return (
      <View style={styles.centerScreen}>
        <ActivityIndicator size="large" color="#7be5cb" />
        <Text style={styles.waitTitle}>
          {phase === "loading" ? "Preparing Match..." : "Finding Opponent"}
        </Text>
        <Text style={styles.waitSub}>
          {subject} • {difficulty.toUpperCase()} • {count} Questions • {mode === "ai" ? "vs AI" : "1v1 Live"}
        </Text>
        <Text style={styles.waitHint}>{statusText}</Text>

        <TouchableOpacity
          style={styles.cancelBtn}
          onPress={() => router.back()}
        >
          <Text style={styles.cancelBtnText}>Cancel</Text>
        </TouchableOpacity>
      </View>
    );
  }

  if (phase === "finished") {
    const won = myScore > opponentScore;
    const draw = myScore === opponentScore;
    return (
      <View style={styles.centerScreen}>
        <Text style={styles.resultEmoji}>
          {won ? "🏆" : draw ? "🤝" : "🔥"}
        </Text>
        <Text style={styles.resultTitle}>
          {won ? "Victory!" : draw ? "It's a Draw!" : "Defeat"}
        </Text>
        <Text style={styles.resultSub}>
          {subject} • {mode === "ai" ? "vs StudyBot AI" : `vs ${opponentName}`}
        </Text>

        <View style={styles.scoreSummary}>
          <View style={styles.scoreBox}>
            <Text style={styles.scoreLabel}>YOU</Text>
            <Text style={styles.scoreBig}>{myScore}</Text>
          </View>
          <Text style={styles.vsText}>VS</Text>
          <View style={styles.scoreBox}>
            <Text style={styles.scoreLabel}>{opponentName.toUpperCase()}</Text>
            <Text style={styles.scoreBigOpp}>{opponentScore}</Text>
          </View>
        </View>

        <Text style={styles.diamondNote}>
          💎 Match entry: 1 Diamond {submitting ? "• Saving..." : ""}
        </Text>

        <TouchableOpacity
          style={styles.primaryBtn}
          onPress={() => router.replace("/create" as any)}
        >
          <Text style={styles.primaryBtnText}>Play Again</Text>
        </TouchableOpacity>

        <TouchableOpacity
          style={styles.secondaryBtn}
          onPress={() => router.replace("/" as any)}
        >
          <Text style={styles.secondaryBtnText}>Back to Home</Text>
        </TouchableOpacity>
      </View>
    );
  }

  const currentQ = questions[currentIndex] as any;
  const options: string[] = Array.isArray(currentQ?.options)
    ? currentQ.options
    : [currentQ?.option_a, currentQ?.option_b, currentQ?.option_c, currentQ?.option_d].filter(Boolean);
  const correctIdx =
    typeof currentQ?.correct_index === "number"
      ? currentQ.correct_index
      : typeof currentQ?.correctIndex === "number"
      ? currentQ.correctIndex
      : -1;

  return (
    <ScrollView style={styles.screen} contentContainerStyle={styles.content}>
      {/* Top Scoreboard */}
      <View style={styles.topBar}>
        <View style={styles.playerPill}>
          <Text style={styles.playerName}>YOU</Text>
          <Text style={styles.playerScore}>{myScore}</Text>
        </View>

        <View style={styles.timerBadge}>
          <Text style={[styles.timerText, timeLeft <= 5 && styles.timerUrgent]}>
            {timeLeft}s
          </Text>
        </View>

        <View style={styles.playerPill}>
          <Text style={styles.playerName}>{opponentName}</Text>
          <Text style={styles.playerScoreOpp}>{opponentScore}</Text>
        </View>
      </View>

      <Text style={styles.progressText}>
        {subject} • Question {currentIndex + 1} / {questions.length}
      </Text>

      {/* Question Card */}
      <View style={styles.questionCard}>
        <Text style={styles.questionText}>
          {currentQ?.question_text || currentQ?.question || currentQ?.text || "Loading question..."}
        </Text>
      </View>

      {/* Answer Options */}
      <View style={styles.optionsWrap}>
        {options.map((opt, idx) => {
          const isPicked = selectedIndex === idx;
          const revealNow = mode === "ai" ? selectedIndex !== null : revealedCorrectIdx !== null;
          const targetCorrect = mode === "ai" ? correctIdx : revealedCorrectIdx;
          const isPendingHoney = mode === "human" && isPicked && !revealNow;
          const isRight = revealNow && idx === targetCorrect;
          const isWrong = revealNow && isPicked && idx !== targetCorrect;

          return (
            <TouchableOpacity
              key={idx}
              style={[
                styles.optionBtn,
                isRight && styles.optionCorrect,
                mode === "human" && selectedIndex === idx && revealedCorrectIdx === null && styles.optionPendingHoney,
                isWrong && styles.optionWrong,
              ]}
              onPress={() => handleAnswer(idx)}
              disabled={selectedIndex !== null}
              activeOpacity={0.85}
            >
              <Text style={styles.optionText}>{opt}</Text>
            </TouchableOpacity>
          );
        })}
      </View>
    </ScrollView>
  );
}

const styles = StyleSheet.create({
  screen: { flex: 1, backgroundColor: "#0a1024" },
  content: { padding: 18, paddingTop: 56, paddingBottom: 40 },
  centerScreen: {
    flex: 1,
    backgroundColor: "#0a1024",
    justifyContent: "center",
    alignItems: "center",
    padding: 24,
  },
  waitTitle: { color: "#ffffff", fontSize: 24, fontWeight: "900", marginTop: 18 },
  waitSub: { color: "#7be5cb", fontSize: 15, fontWeight: "700", marginTop: 6 },
  waitHint: { color: "#94a3b8", fontSize: 13, marginTop: 8, textAlign: "center" },
  cancelBtn: {
    marginTop: 28,
    backgroundColor: "#1e293b",
    paddingHorizontal: 28,
    paddingVertical: 12,
    borderRadius: 12,
  },
  cancelBtnText: { color: "#f8fafc", fontWeight: "700", fontSize: 15 },
  topBar: {
    flexDirection: "row",
    alignItems: "center",
    justifyContent: "space-between",
    marginBottom: 14,
  },
  playerPill: {
    backgroundColor: "#141f3d",
    borderRadius: 14,
    paddingHorizontal: 14,
    paddingVertical: 10,
    minWidth: 96,
    alignItems: "center",
    borderWidth: 1,
    borderColor: "#25345f",
  },
  playerName: { color: "#94a3b8", fontSize: 11, fontWeight: "700" },
  playerScore: { color: "#7be5cb", fontSize: 24, fontWeight: "900" },
  playerScoreOpp: { color: "#f472b6", fontSize: 24, fontWeight: "900" },
  timerBadge: {
    backgroundColor: "#19264a",
    width: 60,
    height: 60,
    borderRadius: 30,
    justifyContent: "center",
    alignItems: "center",
    borderWidth: 2,
    borderColor: "#7be5cb",
  },
  timerText: { color: "#ffffff", fontSize: 20, fontWeight: "900" },
  timerUrgent: { color: "#fb7185" },
  progressText: {
    color: "#94a3b8",
    textAlign: "center",
    fontSize: 13,
    fontWeight: "700",
    marginBottom: 16,
  },
  questionCard: {
    backgroundColor: "#16254c",
    borderRadius: 20,
    padding: 22,
    borderWidth: 1,
    borderColor: "#2b3e73",
    marginBottom: 18,
  },
  questionText: {
    color: "#ffffff",
    fontSize: 19,
    fontWeight: "800",
    lineHeight: 27,
    textAlign: "center",
  },
  optionsWrap: { gap: 12 },
  optionBtn: {
    backgroundColor: "#141f3d",
    borderRadius: 14,
    padding: 16,
    borderWidth: 1.5,
    borderColor: "#263563",
  },
  optionCorrect: { backgroundColor: "#065f46", borderColor: "#34d399" },
  optionWrong: { backgroundColor: "#7f1d1d", borderColor: "#fb7185" },
  optionText: { color: "#f8fafc", fontSize: 16, fontWeight: "700" },
  resultEmoji: { fontSize: 56, marginBottom: 8 },
  resultTitle: { color: "#ffffff", fontSize: 32, fontWeight: "900" },
  resultSub: { color: "#94a3b8", fontSize: 15, marginTop: 4, marginBottom: 24 },
  scoreSummary: {
    flexDirection: "row",
    alignItems: "center",
    gap: 18,
    marginBottom: 20,
  },
  scoreBox: {
    backgroundColor: "#141f3d",
    borderRadius: 18,
    paddingVertical: 18,
    paddingHorizontal: 26,
    alignItems: "center",
    borderWidth: 1,
    borderColor: "#25345f",
  },
  scoreLabel: { color: "#94a3b8", fontSize: 11, fontWeight: "800", marginBottom: 4 },
  scoreBig: { color: "#7be5cb", fontSize: 38, fontWeight: "900" },
  scoreBigOpp: { color: "#f472b6", fontSize: 38, fontWeight: "900" },
  vsText: { color: "#64748b", fontSize: 16, fontWeight: "900" },
  diamondNote: { color: "#cbd5e1", fontSize: 14, marginBottom: 26 },
  primaryBtn: {
    backgroundColor: "#7be5cb",
    width: "100%",
    paddingVertical: 15,
    borderRadius: 14,
    alignItems: "center",
    marginBottom: 12,
  },
  primaryBtnText: { color: "#052e2b", fontSize: 16, fontWeight: "900" },
  secondaryBtn: {
    backgroundColor: "#162040",
    width: "100%",
    paddingVertical: 15,
    borderRadius: 14,
    alignItems: "center",
    borderWidth: 1,
    borderColor: "#2b3e73",
  },
  secondaryBtnText: { color: "#ffffff", fontSize: 15, fontWeight: "700" },
});
