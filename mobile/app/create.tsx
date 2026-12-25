import React, { useState } from "react";
import {
  View,
  Text,
  TouchableOpacity,
  StyleSheet,
  ScrollView,
  Modal,
} from "react-native";
import { useLocalSearchParams, useRouter } from "expo-router";

interface SubjectCard {
  name: string;
  icon: string;
  bg: string;
  border: string;
  accent: string;
}

type DifficultyLevel = "easy" | "medium" | "hard";

const DIFFICULTIES: Array<{
  key: DifficultyLevel;
  label: string;
  activeBg: string;
  activeBorder: string;
}> = [
  { key: "easy", label: "Easy", activeBg: "#15803d", activeBorder: "#4ade80" },
  { key: "medium", label: "Medium", activeBg: "#1d4ed8", activeBorder: "#60a5fa" },
  { key: "hard", label: "Hard", activeBg: "#b91c1c", activeBorder: "#f87171" },
];

const SUBJECTS: SubjectCard[] = [
  { name: "Medicine", icon: "❤️", bg: "#2c1420", border: "#7f1d1d", accent: "#fb7185" },
  { name: "Biology", icon: "🧬", bg: "#112925", border: "#0f766e", accent: "#2dd4bf" },
  { name: "Chemistry", icon: "🧪", bg: "#13291b", border: "#15803d", accent: "#4ade80" },
  { name: "Physics", icon: "⚛️", bg: "#221636", border: "#6d28d9", accent: "#c084fc" },
  { name: "Mathematics", icon: "🔢", bg: "#12233b", border: "#1d4ed8", accent: "#60a5fa" },
  { name: "Computer Science", icon: "💻", bg: "#112633", border: "#0284c7", accent: "#38bdf8" },
  { name: "Geography", icon: "🌍", bg: "#10282e", border: "#0e7490", accent: "#22d3ee" },
  { name: "History", icon: "📜", bg: "#26201a", border: "#b45309", accent: "#fbbf24" },
  { name: "Astronomy", icon: "🔭", bg: "#171836", border: "#4338ca", accent: "#818cf8" },
  { name: "Psychology", icon: "🧠", bg: "#2b162a", border: "#a21caf", accent: "#f472b6" },
];

const QUESTION_COUNTS: Array<5 | 10 | 20> = [5, 10, 20];

export default function CreateChallengeScreen() {
  const router = useRouter();
  const params = useLocalSearchParams<{ presetMode?: string }>();
  const [mode, setMode] = useState<"human" | "ai">(
    params.presetMode === "ai" ? "ai" : "human"
  );
  const [count, setCount] = useState<5 | 10 | 20>(5);
  const [difficulty, setDifficulty] = useState<DifficultyLevel>("medium");
  const [selectedSubject, setSelectedSubject] = useState<string>(SUBJECTS[0].name);

  const [confirmVisible, setConfirmVisible] = useState(false);

  const difficultyLabel =
    DIFFICULTIES.find((d) => d.key === difficulty)?.label ?? "Medium";

  const handleStart = () => {
    setConfirmVisible(true);
  };

  const confirmAndStart = () => {
    setConfirmVisible(false);
    router.push({
      pathname: "/match" as any,
      params: {
        subject: selectedSubject,
        mode,
        count: String(count),
        difficulty,
      },
    });
  };

  return (
    <View style={styles.screen}>
      <ScrollView contentContainerStyle={styles.content}>
        <View style={styles.topRow}>
          <TouchableOpacity onPress={() => router.back()} style={styles.backBtn}>
            <Text style={styles.backText}>← Back</Text>
          </TouchableOpacity>
          <Text style={styles.headerTitle}>Choose Challenge</Text>
          <View style={styles.spacer} />
        </View>

        <Text style={styles.sectionTitle}>Opponent Mode</Text>
        <View style={styles.row}>
          <TouchableOpacity
            style={[styles.choiceBtn, mode === "human" && styles.choiceActive]}
            onPress={() => setMode("human")}
          >
            <Text style={[styles.choiceText, mode === "human" && styles.choiceTextActive]}>
              👥 Human 1v1
            </Text>
          </TouchableOpacity>
          <TouchableOpacity
            style={[styles.choiceBtn, mode === "ai" && styles.choiceActive]}
            onPress={() => setMode("ai")}
          >
            <Text style={[styles.choiceText, mode === "ai" && styles.choiceTextActive]}>
              🤖 vs AI
            </Text>
          </TouchableOpacity>
        </View>

        <Text style={styles.sectionTitle}>Questions</Text>
        <View style={styles.row}>
          {QUESTION_COUNTS.map((c) => (
            <TouchableOpacity
              key={c}
              style={[styles.choiceBtn, count === c && styles.choiceActive]}
              onPress={() => setCount(c)}
            >
              <Text style={[styles.choiceText, count === c && styles.choiceTextActive]}>
                {c} Qs
              </Text>
            </TouchableOpacity>
          ))}
        </View>

        <Text style={styles.sectionTitle}>Difficulty</Text>
        <View style={styles.row}>
          {DIFFICULTIES.map((d) => {
            const isActive = difficulty === d.key;
            return (
              <TouchableOpacity
                key={d.key}
                style={[
                  styles.choiceBtn,
                  isActive && {
                    backgroundColor: d.activeBg,
                    borderColor: d.activeBorder,
                  },
                ]}
                onPress={() => setDifficulty(d.key)}
                activeOpacity={0.85}
              >
                <Text style={[styles.choiceText, isActive && styles.choiceTextActive]}>
                  {d.label}
                </Text>
              </TouchableOpacity>
            );
          })}
        </View>

        <Text style={styles.sectionTitle}>Select Subject (10 Topics)</Text>
        <View style={styles.grid}>
          {SUBJECTS.map((item) => {
            const isSelected = selectedSubject === item.name;
            return (
              <TouchableOpacity
                key={item.name}
                style={[
                  styles.subjectCard,
                  {
                    backgroundColor: item.bg,
                    borderColor: isSelected ? item.accent : item.border,
                    borderWidth: isSelected ? 2.5 : 1,
                  },
                ]}
                onPress={() => setSelectedSubject(item.name)}
                activeOpacity={0.85}
              >
                <Text style={styles.subjectIcon}>{item.icon}</Text>
                <Text style={[styles.subjectName, isSelected && { color: item.accent }]}>
                  {item.name}
                </Text>
              </TouchableOpacity>
            );
          })}
        </View>

        <TouchableOpacity style={styles.startBtn} onPress={handleStart} activeOpacity={0.85}>
          <Text style={styles.startBtnText}>
            {mode === "human"
              ? `Find Opponent • ${selectedSubject} • ${difficultyLabel} (1 Diamond)`
              : `Start vs AI • ${selectedSubject} • ${difficultyLabel} (1 Diamond)`}
          </Text>
        </TouchableOpacity>
      </ScrollView>
      <Modal
        visible={confirmVisible}
        transparent
        animationType="fade"
        onRequestClose={() => setConfirmVisible(false)}
      >
        <View style={styles.modalOverlay}>
          <View style={styles.modalCard}>
            <Text style={styles.modalTitle}>Confirm Match Entry</Text>
            <View style={styles.modalBadgeWrap}>
              <Text style={styles.modalBadge}>1💎 will be deducted</Text>
            </View>
            <Text style={styles.modalDesc}>
              {mode === "human"
                ? `1 Diamond will be deducted only when a human opponent is found in ${selectedSubject} (${difficultyLabel}) and the match starts. No Diamond is deducted while waiting or if you cancel.`
                : `1 Diamond will be deducted when your AI match in ${selectedSubject} (${difficultyLabel}, ${count} Qs) is created. Do you want to continue?`}
            </Text>
            <View style={styles.modalButtons}>
              <TouchableOpacity
                style={[styles.modalBtn, styles.cancelBtn]}
                onPress={() => setConfirmVisible(false)}
                activeOpacity={0.8}
              >
                <Text style={styles.cancelBtnText}>Cancel</Text>
              </TouchableOpacity>
              <TouchableOpacity
                style={[styles.modalBtn, styles.confirmBtn]}
                onPress={confirmAndStart}
                activeOpacity={0.85}
              >
                <Text style={styles.confirmBtnText}>Continue</Text>
              </TouchableOpacity>
            </View>
          </View>
        </View>
      </Modal>
    </View>
  );
}

const styles = StyleSheet.create({
  screen: { flex: 1, backgroundColor: "#0a1024" },
  content: { padding: 18, paddingTop: 54, paddingBottom: 36 },
  topRow: {
    flexDirection: "row",
    alignItems: "center",
    justifyContent: "space-between",
    marginBottom: 20,
  },
  backBtn: {
    paddingVertical: 8,
    paddingHorizontal: 12,
    borderRadius: 10,
    backgroundColor: "#162040",
  },
  backText: { color: "#7be5cb", fontWeight: "700", fontSize: 14 },
  headerTitle: { color: "#ffffff", fontSize: 19, fontWeight: "800" },
  spacer: { width: 64 },
  sectionTitle: { color: "#cbd5e1", fontSize: 14, fontWeight: "700", marginBottom: 10 },
  row: { flexDirection: "row", gap: 10, marginBottom: 18 },
  choiceBtn: {
    flex: 1,
    backgroundColor: "#162040",
    paddingVertical: 12,
    borderRadius: 12,
    alignItems: "center",
    borderWidth: 1,
    borderColor: "#263563",
  },
  choiceActive: { backgroundColor: "#1d4ed8", borderColor: "#60a5fa" },
  choiceText: { color: "#94a3b8", fontWeight: "700", fontSize: 14 },
  choiceTextActive: { color: "#ffffff" },
  grid: {
    flexDirection: "row",
    flexWrap: "wrap",
    justifyContent: "space-between",
    marginBottom: 22,
  },
  subjectCard: {
    width: "48.2%",
    borderRadius: 16,
    paddingVertical: 16,
    paddingHorizontal: 12,
    marginBottom: 12,
    alignItems: "center",
    justifyContent: "center",
  },
  subjectIcon: { fontSize: 28, marginBottom: 8 },
  subjectName: { color: "#f8fafc", fontSize: 14, fontWeight: "800", textAlign: "center" },
  startBtn: {
    backgroundColor: "#7be5cb",
    borderRadius: 14,
    paddingVertical: 16,
    alignItems: "center",
  },
  startBtnText: { color: "#052e2b", fontSize: 14, fontWeight: "900", textAlign: "center" },
  modalOverlay: {
    flex: 1,
    backgroundColor: "rgba(2, 6, 23, 0.78)",
    justifyContent: "center",
    alignItems: "center",
    padding: 24,
  },
  modalCard: {
    width: "100%",
    backgroundColor: "#0f172a",
    borderRadius: 20,
    padding: 22,
    borderWidth: 1,
    borderColor: "#1e293b",
    alignItems: "center",
  },
  modalTitle: {
    color: "#f8fafc",
    fontSize: 18,
    fontWeight: "800",
    marginBottom: 12,
  },
  modalBadgeWrap: {
    backgroundColor: "rgba(45, 212, 191, 0.12)",
    borderWidth: 1,
    borderColor: "rgba(45, 212, 191, 0.35)",
    borderRadius: 999,
    paddingVertical: 6,
    paddingHorizontal: 14,
    marginBottom: 14,
  },
  modalBadge: {
    color: "#2dd4bf",
    fontSize: 15,
    fontWeight: "800",
  },
  modalDesc: {
    color: "#cbd5e1",
    fontSize: 14,
    textAlign: "center",
    lineHeight: 20,
    marginBottom: 22,
  },
  modalButtons: {
    flexDirection: "row",
    gap: 12,
    width: "100%",
  },
  modalBtn: {
    flex: 1,
    paddingVertical: 13,
    borderRadius: 12,
    alignItems: "center",
  },
  cancelBtn: {
    backgroundColor: "#1e293b",
    borderWidth: 1,
    borderColor: "#334155",
  },
  cancelBtnText: {
    color: "#e2e8f0",
    fontWeight: "700",
    fontSize: 15,
  },
  confirmBtn: {
    backgroundColor: "#2dd4bf",
  },
  confirmBtnText: {
    color: "#052e2b",
    fontWeight: "900",
    fontSize: 15,
  },
});
