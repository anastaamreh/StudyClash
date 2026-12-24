import React, { useCallback, useState } from "react";
import {
  View,
  Text,
  TouchableOpacity,
  StyleSheet,
  ActivityIndicator,
  Modal,
  Pressable,
  ScrollView,
} from "react-native";
import { useFocusEffect, useRouter } from "expo-router";
import { clearSession, fetchMe, getToken, UserProfile } from "../lib/api";

export default function HomeScreen() {
  const router = useRouter();
  const [user, setUser] = useState<UserProfile | null>(null);
  const [loading, setLoading] = useState(true);
  const [menuOpen, setMenuOpen] = useState(false);

  useFocusEffect(
    useCallback(() => {
      let active = true;
      async function load() {
        setLoading(true);
        const token = await getToken();
        if (!token) {
          router.replace("/login" as any);
          return;
        }
        try {
          const me = await fetchMe();
          if (active) setUser(me);
        } catch {
          await clearSession();
          if (active) router.replace("/login" as any);
        } finally {
          if (active) setLoading(false);
        }
      }
      load();
      return () => {
        active = false;
      };
    }, [router])
  );

  const handleLogout = async () => {
    setMenuOpen(false);
    await clearSession();
    router.replace("/login" as any);
  };

  if (loading) {
    return (
      <View style={styles.center}>
        <ActivityIndicator size="large" color="#6ee7b7" />
      </View>
    );
  }

  return (
    <View style={styles.screen}>
      <ScrollView contentContainerStyle={styles.content}>
        {/* Header */}
        <View style={styles.headerRow}>
          <View>
            <Text style={styles.brand}>StudyClash</Text>
            <Text style={styles.tagline}>Learn. Compete. Win.</Text>
          </View>
          <TouchableOpacity
            style={styles.gearBtn}
            onPress={() => setMenuOpen(true)}
            activeOpacity={0.8}
          >
            <Text style={styles.gearIcon}>??</Text>
          </TouchableOpacity>
        </View>

        {/* Top Stats Bar */}
        <View style={styles.statsBar}>
          <View style={styles.statPill}>
            <Text style={styles.statIcon}>??</Text>
            <Text style={styles.statValue}>{user?.diamonds ?? 0}</Text>
          </View>
          <View style={styles.statPill}>
            <Text style={styles.statLabel}>Human</Text>
            <Text style={styles.statValue}>{user?.human_rating ?? 1000}</Text>
          </View>
          <View style={styles.statPill}>
            <Text style={styles.statLabel}>AI</Text>
            <Text style={styles.statValue}>{user?.ai_rating ?? 1000}</Text>
          </View>
        </View>

        {/* Motivational Hero Section */}
        <Text style={styles.kicker}>WELCOME TO STUDYCLASH</Text>
        <Text style={styles.heroTitle}>Ready to challenge{"\n"}your mind?</Text>
        <Text style={styles.heroSub}>
          Turn studying into a competition. Learn together and improve every day.
        </Text>

        {/* Center Challenge Card */}
        <View style={styles.heroCard}>
          <Text style={styles.cardEmoji}>?</Text>
          <Text style={styles.cardTitle}>Start a challenge</Text>
          <Text style={styles.cardDesc}>
            Pick one of 10 scientific subjects, find an opponent, and test your knowledge.
          </Text>
          <TouchableOpacity
            style={styles.ctaButton}
            onPress={() => router.push("/create" as any)}
            activeOpacity={0.85}
          >
            <Text style={styles.ctaText}>Create a challenge ?</Text>
          </TouchableOpacity>
        </View>

        {/* Quick Access */}
        <Text style={styles.quickTitle}>Quick access</Text>
        <View style={styles.quickRow}>
          <TouchableOpacity
            style={styles.quickCard}
            onPress={() => router.push("/leaderboard" as any)}
            activeOpacity={0.8}
          >
            <Text style={styles.quickEmoji}>??</Text>
            <Text style={styles.quickCardTitle}>Leaderboards</Text>
            <Text style={styles.quickCardSub}>Human & AI ranks</Text>
          </TouchableOpacity>

          <TouchableOpacity
            style={styles.quickCard}
            onPress={() => router.push({ pathname: "/create" as any, params: { presetMode: "ai" } })}
            activeOpacity={0.8}
          >
            <Text style={styles.quickEmoji}>??</Text>
            <Text style={styles.quickCardTitle}>vs AI Mode</Text>
            <Text style={styles.quickCardSub}>Practice anytime</Text>
          </TouchableOpacity>
        </View>
      </ScrollView>

      {/* Side Account / Settings Drawer */}
      <Modal
        visible={menuOpen}
        transparent
        animationType="fade"
        onRequestClose={() => setMenuOpen(false)}
      >
        <Pressable style={styles.backdrop} onPress={() => setMenuOpen(false)}>
          <Pressable style={styles.drawer} onPress={() => {}}>
            <View style={styles.drawerHeader}>
              <Text style={styles.drawerTitle}>Account</Text>
              <TouchableOpacity onPress={() => setMenuOpen(false)}>
                <Text style={styles.drawerClose}>?</Text>
              </TouchableOpacity>
            </View>

            <View style={styles.profileBox}>
              <Text style={styles.profileName}>{user?.username || "Player"}</Text>
              <Text style={styles.profileEmail}>{user?.email || ""}</Text>
            </View>

            <TouchableOpacity
              style={styles.drawerItem}
              onPress={() => {
                setMenuOpen(false);
                router.push("/leaderboard" as any);
              }}
            >
              <Text style={styles.drawerItemText}>??  Leaderboards</Text>
            </TouchableOpacity>

            <TouchableOpacity
              style={styles.drawerItem}
              onPress={() => {
                setMenuOpen(false);
                router.push("/store" as any);
              }}
            >
              <Text style={styles.drawerItemText}>??  Diamond Store & Plans</Text>
            </TouchableOpacity>

            <TouchableOpacity
              style={styles.drawerItem}
              onPress={() => {
                setMenuOpen(false);
                router.push("/settings" as any);
              }}
            >
              <Text style={styles.drawerItemText}>??  Account & Privacy Settings</Text>
            </TouchableOpacity>

            <View style={styles.drawerSpacer} />

            <TouchableOpacity style={styles.logoutDrawerBtn} onPress={handleLogout}>
              <Text style={styles.logoutDrawerText}>Log out</Text>
            </TouchableOpacity>
          </Pressable>
        </Pressable>
      </Modal>
    </View>
  );
}

const styles = StyleSheet.create({
  screen: { flex: 1, backgroundColor: "#0a1024" },
  center: { flex: 1, backgroundColor: "#0a1024", justifyContent: "center", alignItems: "center" },
  content: { padding: 20, paddingTop: 54, paddingBottom: 36 },
  headerRow: {
    flexDirection: "row",
    justifyContent: "space-between",
    alignItems: "center",
    marginBottom: 16,
  },
  brand: { fontSize: 30, fontWeight: "900", color: "#f8fafc", letterSpacing: 0.3 },
  tagline: { fontSize: 13, color: "#94a3b8", marginTop: 2 },
  gearBtn: {
    width: 46,
    height: 46,
    borderRadius: 23,
    backgroundColor: "#1d4ed8",
    justifyContent: "center",
    alignItems: "center",
    borderWidth: 2,
    borderColor: "#38bdf8",
  },
  gearIcon: { fontSize: 21 },
  statsBar: {
    flexDirection: "row",
    justifyContent: "space-between",
    gap: 8,
    marginBottom: 22,
  },
  statPill: {
    flex: 1,
    flexDirection: "row",
    alignItems: "center",
    justifyContent: "center",
    gap: 6,
    backgroundColor: "#162040",
    paddingVertical: 9,
    borderRadius: 12,
    borderWidth: 1,
    borderColor: "#263563",
  },
  statIcon: { fontSize: 14 },
  statLabel: { color: "#94a3b8", fontSize: 12, fontWeight: "600" },
  statValue: { color: "#facc15", fontSize: 14, fontWeight: "800" },
  kicker: {
    color: "#6ee7b7",
    fontSize: 12,
    fontWeight: "800",
    letterSpacing: 1.8,
    marginBottom: 8,
  },
  heroTitle: {
    color: "#ffffff",
    fontSize: 36,
    fontWeight: "900",
    lineHeight: 42,
    marginBottom: 10,
  },
  heroSub: {
    color: "#94a3b8",
    fontSize: 15,
    lineHeight: 22,
    marginBottom: 24,
  },
  heroCard: {
    backgroundColor: "#19264a",
    borderRadius: 22,
    padding: 22,
    borderWidth: 1,
    borderColor: "#2b3e73",
    marginBottom: 26,
  },
  cardEmoji: { fontSize: 32, marginBottom: 10 },
  cardTitle: { color: "#ffffff", fontSize: 23, fontWeight: "800", marginBottom: 6 },
  cardDesc: { color: "#cbd5e1", fontSize: 14, lineHeight: 20, marginBottom: 20 },
  ctaButton: {
    backgroundColor: "#7be5cb",
    borderRadius: 14,
    paddingVertical: 15,
    alignItems: "center",
  },
  ctaText: { color: "#052e2b", fontSize: 16, fontWeight: "800" },
  quickTitle: { color: "#f8fafc", fontSize: 19, fontWeight: "800", marginBottom: 12 },
  quickRow: { flexDirection: "row", gap: 12 },
  quickCard: {
    flex: 1,
    backgroundColor: "#141f3d",
    borderRadius: 16,
    padding: 16,
    borderWidth: 1,
    borderColor: "#25345f",
  },
  quickEmoji: { fontSize: 24, marginBottom: 8 },
  quickCardTitle: { color: "#ffffff", fontSize: 15, fontWeight: "800", marginBottom: 2 },
  quickCardSub: { color: "#94a3b8", fontSize: 12 },
  backdrop: {
    flex: 1,
    backgroundColor: "rgba(0,0,0,0.6)",
    flexDirection: "row",
    justifyContent: "flex-end",
  },
  drawer: {
    width: "76%",
    maxWidth: 320,
    backgroundColor: "#0f172a",
    padding: 22,
    paddingTop: 56,
    borderLeftWidth: 1,
    borderLeftColor: "#25345f",
  },
  drawerHeader: {
    flexDirection: "row",
    justifyContent: "space-between",
    alignItems: "center",
    marginBottom: 20,
  },
  drawerTitle: { color: "#f8fafc", fontSize: 22, fontWeight: "800" },
  drawerClose: { color: "#94a3b8", fontSize: 20, fontWeight: "700", paddingHorizontal: 6 },
  profileBox: {
    backgroundColor: "#162040",
    borderRadius: 14,
    padding: 14,
    marginBottom: 20,
    borderWidth: 1,
    borderColor: "#263563",
  },
  profileName: { color: "#ffffff", fontSize: 17, fontWeight: "800" },
  profileEmail: { color: "#94a3b8", fontSize: 13, marginTop: 2 },
  drawerItem: {
    paddingVertical: 14,
    borderBottomWidth: 1,
    borderBottomColor: "#1e293b",
  },
  drawerItemText: { color: "#e2e8f0", fontSize: 15, fontWeight: "600" },
  drawerSpacer: { flex: 1 },
  logoutDrawerBtn: {
    backgroundColor: "#7f1d1d",
    paddingVertical: 14,
    borderRadius: 12,
    alignItems: "center",
  },
  logoutDrawerText: { color: "#fecaca", fontSize: 15, fontWeight: "800" },
});




