import React, { useEffect, useState } from "react";
import {
  View,
  Text,
  TextInput,
  TouchableOpacity,
  StyleSheet,
  ScrollView,
  Switch,
  Alert,
  ActivityIndicator,
  Platform,
} from "react-native";
import { useRouter } from "expo-router";
import { clearSession, deleteAccount, fetchMe, UserProfile } from "../lib/api";

export default function SettingsScreen() {
  const router = useRouter();
  const [user, setUser] = useState<UserProfile | null>(null);
  const [loading, setLoading] = useState(true);
  const [deleting, setDeleting] = useState(false);
  const [username, setUsername] = useState("");
  const [showOnline, setShowOnline] = useState(true);
  const [allowChallenges, setAllowChallenges] = useState(true);
  const [currentPassword, setCurrentPassword] = useState("");
  const [newPassword, setNewPassword] = useState("");
  const [confirmPassword, setConfirmPassword] = useState("");

  useEffect(() => {
    let active = true;
    async function load() {
      try {
        const me = await fetchMe();
        if (active) {
          setUser(me);
          setUsername(me.username || "");
        }
      } catch {
        if (active) router.replace("/login" as any);
      } finally {
        if (active) setLoading(false);
      }
    }
    load();
    return () => {
      active = false;
    };
  }, [router]);

  const handleSaveProfile = () => {
    if (!username.trim()) {
      Alert.alert("Validation", "Username cannot be empty.");
      return;
    }
    Alert.alert("Saved", "Profile preference captured locally. Backend endpoint will be wired next.");
  };

  const handleChangePassword = () => {
    if (!currentPassword || !newPassword || !confirmPassword) {
      Alert.alert("Validation", "Please fill in all password fields.");
      return;
    }
    if (newPassword.length < 6) {
      Alert.alert("Validation", "New password must be at least 6 characters.");
      return;
    }
    if (newPassword !== confirmPassword) {
      Alert.alert("Validation", "New passwords do not match.");
      return;
    }
    setCurrentPassword("");
    setNewPassword("");
    setConfirmPassword("");
    Alert.alert("Updated", "Password request validated. Backend endpoint will be wired next.");
  };

  const handleLogout = async () => {
    await clearSession();
    router.replace("/login" as any);
  };

  const executeDeleteAccount = async () => {
    try {
      setDeleting(true);
      await deleteAccount();
      router.replace("/login" as any);
    } catch (err: any) {
      const msg = err?.message || "Could not delete account. Please try again.";
      if (Platform.OS === "web") {
        window.alert(msg);
      } else {
        Alert.alert("Error", msg);
      }
    } finally {
      setDeleting(false);
    }
  };

  const handleDeleteAccount = () => {
    const title = "Delete Account Permanently";
    const message =
      "Warning: This will permanently delete your account, profile, diamonds, and match history. All personal data will be erased and this action cannot be undone. Are you sure you want to continue?";

    if (Platform.OS === "web") {
      if (window.confirm(`${title}\n\n${message}`)) {
        executeDeleteAccount();
      }
      return;
    }

    Alert.alert(title, message, [
      { text: "Cancel", style: "cancel" },
      {
        text: "Delete Permanently",
        style: "destructive",
        onPress: executeDeleteAccount,
      },
    ]);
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
        <View style={styles.topRow}>
          <TouchableOpacity onPress={() => router.back()} style={styles.backBtn}>
            <Text style={styles.backText}>← Back</Text>
          </TouchableOpacity>
          <Text style={styles.headerTitle}>Settings</Text>
          <View style={styles.spacer} />
        </View>

        <View style={styles.card}>
          <Text style={styles.sectionTitle}>Profile</Text>
          <Text style={styles.label}>Email</Text>
          <TextInput
            style={[styles.input, styles.inputDisabled]}
            value={user?.email || ""}
            editable={false}
          />

          <Text style={styles.label}>Username</Text>
          <TextInput
            style={styles.input}
            value={username}
            onChangeText={setUsername}
            placeholder="Your username"
            placeholderTextColor="#64748b"
          />

          <TouchableOpacity style={styles.primaryBtn} onPress={handleSaveProfile}>
            <Text style={styles.primaryBtnText}>Save Profile</Text>
          </TouchableOpacity>
        </View>

        <View style={styles.card}>
          <Text style={styles.sectionTitle}>Privacy</Text>
          <View style={styles.switchRow}>
            <View style={styles.switchTextBox}>
              <Text style={styles.switchLabel}>Show Online Status</Text>
              <Text style={styles.switchSub}>Let other players see when you are active</Text>
            </View>
            <Switch value={showOnline} onValueChange={setShowOnline} />
          </View>

          <View style={styles.switchRow}>
            <View style={styles.switchTextBox}>
              <Text style={styles.switchLabel}>Allow Match Invites</Text>
              <Text style={styles.switchSub}>Receive 1v1 human challenges</Text>
            </View>
            <Switch value={allowChallenges} onValueChange={setAllowChallenges} />
          </View>
        </View>

        <View style={styles.card}>
          <Text style={styles.sectionTitle}>Change Password</Text>
          <Text style={styles.label}>Current Password</Text>
          <TextInput
            style={styles.input}
            value={currentPassword}
            onChangeText={setCurrentPassword}
            secureTextEntry
            placeholder="••••••••"
            placeholderTextColor="#64748b"
          />

          <Text style={styles.label}>New Password</Text>
          <TextInput
            style={styles.input}
            value={newPassword}
            onChangeText={setNewPassword}
            secureTextEntry
            placeholder="At least 6 characters"
            placeholderTextColor="#64748b"
          />

          <Text style={styles.label}>Confirm New Password</Text>
          <TextInput
            style={styles.input}
            value={confirmPassword}
            onChangeText={setConfirmPassword}
            secureTextEntry
            placeholder="Repeat new password"
            placeholderTextColor="#64748b"
          />

          <TouchableOpacity style={styles.secondaryBtn} onPress={handleChangePassword}>
            <Text style={styles.secondaryBtnText}>Update Password</Text>
          </TouchableOpacity>
        </View>

        <TouchableOpacity style={styles.logoutBtn} onPress={handleLogout}>
          <Text style={styles.logoutText}>Log out</Text>
        </TouchableOpacity>

        <View style={styles.dangerCard}>
          <Text style={styles.dangerTitle}>Danger Zone</Text>
          <Text style={styles.dangerSub}>
            Permanently delete your account and all associated personal data. This cannot be undone.
          </Text>
          <TouchableOpacity
            style={[styles.deleteBtn, deleting && styles.deleteBtnDisabled]}
            onPress={handleDeleteAccount}
            disabled={deleting}
          >
            {deleting ? (
              <ActivityIndicator size="small" color="#fecaca" />
            ) : (
              <Text style={styles.deleteBtnText}>Delete Account</Text>
            )}
          </TouchableOpacity>
        </View>
      </ScrollView>
    </View>
  );
}

const styles = StyleSheet.create({
  screen: { flex: 1, backgroundColor: "#0a1024" },
  center: { flex: 1, backgroundColor: "#0a1024", justifyContent: "center", alignItems: "center" },
  content: { padding: 18, paddingTop: 54, paddingBottom: 40 },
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
  card: {
    backgroundColor: "#141f3d",
    borderRadius: 18,
    padding: 18,
    borderWidth: 1,
    borderColor: "#25345f",
    marginBottom: 16,
  },
  sectionTitle: { color: "#f8fafc", fontSize: 17, fontWeight: "800", marginBottom: 14 },
  label: { color: "#94a3b8", fontSize: 13, fontWeight: "600", marginBottom: 6 },
  input: {
    backgroundColor: "#0f172a",
    borderRadius: 12,
    paddingHorizontal: 14,
    paddingVertical: 12,
    color: "#f8fafc",
    borderWidth: 1,
    borderColor: "#263563",
    marginBottom: 12,
    fontSize: 15,
  },
  inputDisabled: { color: "#64748b" },
  primaryBtn: {
    backgroundColor: "#7be5cb",
    borderRadius: 12,
    paddingVertical: 13,
    alignItems: "center",
    marginTop: 4,
  },
  primaryBtnText: { color: "#052e2b", fontWeight: "800", fontSize: 15 },
  secondaryBtn: {
    backgroundColor: "#1d4ed8",
    borderRadius: 12,
    paddingVertical: 13,
    alignItems: "center",
    marginTop: 4,
  },
  secondaryBtnText: { color: "#ffffff", fontWeight: "800", fontSize: 15 },
  switchRow: {
    flexDirection: "row",
    alignItems: "center",
    justifyContent: "space-between",
    paddingVertical: 10,
    borderBottomWidth: 1,
    borderBottomColor: "#1e293b",
  },
  switchTextBox: { flex: 1, paddingRight: 12 },
  switchLabel: { color: "#f8fafc", fontSize: 15, fontWeight: "700" },
  switchSub: { color: "#94a3b8", fontSize: 12, marginTop: 2 },
  logoutBtn: {
    backgroundColor: "#334155",
    paddingVertical: 14,
    borderRadius: 12,
    alignItems: "center",
    marginTop: 6,
  },
  logoutText: { color: "#f8fafc", fontSize: 15, fontWeight: "800" },
  dangerCard: {
    backgroundColor: "#1f0d14",
    borderRadius: 18,
    padding: 18,
    borderWidth: 1,
    borderColor: "#7f1d1d",
    marginTop: 18,
  },
  dangerTitle: { color: "#fca5a5", fontSize: 16, fontWeight: "800", marginBottom: 6 },
  dangerSub: { color: "#fecaca", fontSize: 13, lineHeight: 19, marginBottom: 14 },
  deleteBtn: {
    backgroundColor: "#b91c1c",
    paddingVertical: 13,
    borderRadius: 12,
    alignItems: "center",
  },
  deleteBtnDisabled: { opacity: 0.6 },
  deleteBtnText: { color: "#ffffff", fontSize: 15, fontWeight: "800" },
});
