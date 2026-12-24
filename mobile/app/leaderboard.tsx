import React, { useCallback, useEffect, useState } from "react";
import {
  View,
  Text,
  TouchableOpacity,
  FlatList,
  StyleSheet,
  ActivityIndicator,
  RefreshControl,
} from "react-native";
import { useRouter } from "expo-router";
import { fetchLeaderboard, fetchMe, LeaderboardEntry } from "../lib/api";

export default function LeaderboardScreen() {
  const router = useRouter();
  const [mode, setMode] = useState<"human" | "ai">("human");
  const [entries, setEntries] = useState<LeaderboardEntry[]>([]);
  const [currentUsername, setCurrentUsername] = useState<string | null>(null);
  const [loading, setLoading] = useState(true);
  const [refreshing, setRefreshing] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const loadData = useCallback(async (selectedMode: "human" | "ai", isRefresh = false) => {
    if (isRefresh) {
      setRefreshing(true);
    } else {
      setLoading(true);
    }
    setError(null);
    try {
      const [data, me] = await Promise.all([
        fetchLeaderboard(selectedMode),
        fetchMe().catch(() => null),
      ]);
      setEntries(data);
      if (me?.username) setCurrentUsername(me.username);
    } catch (err: any) {
      setError(err?.message || "Failed to load leaderboard");
    } finally {
      setLoading(false);
      setRefreshing(false);
    }
  }, []);

  useEffect(() => {
    loadData(mode);
  }, [mode, loadData]);

  const getRankBadge = (rank: number) => {
    if (rank === 1) return "🥇";
    if (rank === 2) return "🥈";
    if (rank === 3) return "🥉";
    return `#${rank}`;
  };

  return (
    <View style={styles.screen}>
      <View style={styles.topRow}>
        <TouchableOpacity onPress={() => router.back()} style={styles.backBtn}>
          <Text style={styles.backText}>← Back</Text>
        </TouchableOpacity>
        <Text style={styles.headerTitle}>Leaderboard</Text>
        <View style={styles.spacer} />
      </View>

      <View style={styles.tabRow}>
        <TouchableOpacity
          style={[styles.tabBtn, mode === "human" && styles.tabBtnActive]}
          onPress={() => setMode("human")}
        >
          <Text style={[styles.tabText, mode === "human" && styles.tabTextActive]}>
            ⚔️ Human 1v1
          </Text>
        </TouchableOpacity>

        <TouchableOpacity
          style={[styles.tabBtn, mode === "ai" && styles.tabBtnActive]}
          onPress={() => setMode("ai")}
        >
          <Text style={[styles.tabText, mode === "ai" && styles.tabTextActive]}>
            🤖 vs AI
          </Text>
        </TouchableOpacity>
      </View>

      {loading ? (
        <View style={styles.center}>
          <ActivityIndicator size="large" color="#7be5cb" />
        </View>
      ) : error ? (
        <View style={styles.center}>
          <Text style={styles.errorText}>{error}</Text>
          <TouchableOpacity style={styles.retryBtn} onPress={() => loadData(mode)}>
            <Text style={styles.retryText}>Retry</Text>
          </TouchableOpacity>
        </View>
      ) : (
        <FlatList
          data={entries}
          keyExtractor={(item) => `${mode}-${item.rank}-${item.username}`}
          contentContainerStyle={styles.listContent}
          refreshControl={
            <RefreshControl
              refreshing={refreshing}
              onRefresh={() => loadData(mode, true)}
              tintColor="#7be5cb"
            />
          }
          ListEmptyComponent={
            <Text style={styles.emptyText}>No players ranked yet.</Text>
          }
          renderItem={({ item }) => {
            const isMe =
              currentUsername &&
              item.username.toLowerCase() === currentUsername.toLowerCase();
            const isTop3 = item.rank <= 3;

            return (
              <View
                style={[
                  styles.row,
                  isTop3 && styles.rowTop3,
                  isMe && styles.rowMe,
                ]}
              >
                <Text style={[styles.rank, isTop3 && styles.rankTop3]}>
                  {getRankBadge(item.rank)}
                </Text>
                <View style={styles.userCol}>
                  <Text style={[styles.username, isMe && styles.usernameMe]}>
                    {item.username} {isMe ? "(You)" : ""}
                  </Text>
                </View>
                <View style={styles.ratingBadge}>
                  <Text style={styles.rating}>{item.rating} pts</Text>
                </View>
              </View>
            );
          }}
        />
      )}
    </View>
  );
}

const styles = StyleSheet.create({
  screen: { flex: 1, backgroundColor: "#0a1024", paddingHorizontal: 18, paddingTop: 54 },
  topRow: {
    flexDirection: "row",
    alignItems: "center",
    justifyContent: "space-between",
    marginBottom: 18,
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
  tabRow: { flexDirection: "row", gap: 10, marginBottom: 18 },
  tabBtn: {
    flex: 1,
    backgroundColor: "#162040",
    paddingVertical: 12,
    borderRadius: 12,
    alignItems: "center",
    borderWidth: 1,
    borderColor: "#263563",
  },
  tabBtnActive: { backgroundColor: "#1d4ed8", borderColor: "#60a5fa" },
  tabText: { color: "#94a3b8", fontWeight: "700", fontSize: 14 },
  tabTextActive: { color: "#ffffff" },
  center: { flex: 1, justifyContent: "center", alignItems: "center", paddingBottom: 60 },
  errorText: { color: "#fb7185", textAlign: "center", fontSize: 15, marginBottom: 12 },
  retryBtn: {
    backgroundColor: "#1d4ed8",
    paddingHorizontal: 20,
    paddingVertical: 10,
    borderRadius: 10,
  },
  retryText: { color: "#ffffff", fontWeight: "700" },
  emptyText: { color: "#94a3b8", textAlign: "center", marginTop: 40, fontSize: 15 },
  listContent: { paddingBottom: 30 },
  row: {
    flexDirection: "row",
    alignItems: "center",
    backgroundColor: "#141f3d",
    padding: 15,
    borderRadius: 14,
    marginBottom: 10,
    borderWidth: 1,
    borderColor: "#25345f",
  },
  rowTop3: {
    backgroundColor: "#16254c",
    borderColor: "#3b5998",
  },
  rowMe: {
    borderColor: "#7be5cb",
    borderWidth: 1.5,
  },
  rank: { width: 46, color: "#94a3b8", fontWeight: "800", fontSize: 16, textAlign: "center" },
  rankTop3: { fontSize: 22 },
  userCol: { flex: 1, paddingHorizontal: 8 },
  username: { color: "#f8fafc", fontWeight: "700", fontSize: 16 },
  usernameMe: { color: "#7be5cb" },
  ratingBadge: {
    backgroundColor: "#19264a",
    paddingHorizontal: 12,
    paddingVertical: 6,
    borderRadius: 10,
    borderWidth: 1,
    borderColor: "#2b3e73",
  },
  rating: { color: "#7be5cb", fontWeight: "800", fontSize: 14 },
});
