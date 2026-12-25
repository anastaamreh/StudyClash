import React, { useState } from "react";
import {
  View,
  Text,
  TextInput,
  TouchableOpacity,
  StyleSheet,
  ActivityIndicator,
  Alert,
  KeyboardAvoidingView,
  Platform,
  ScrollView,
  Image,
} from "react-native";
import { useRouter } from "expo-router";
import {
  loginUser,
  registerUser,
  requestPasswordReset,
  confirmPasswordReset,
} from "../lib/api";

type AuthMode = "login" | "register" | "forgot" | "reset";

export default function LoginScreen() {
  const router = useRouter();
  const [mode, setMode] = useState<AuthMode>("login");
  const [username, setUsername] = useState("");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [resetCode, setResetCode] = useState("");
  const [loading, setLoading] = useState(false);

  const handleSubmit = async () => {
    const cleanEmail = email.trim().toLowerCase();
    if (!cleanEmail) {
      Alert.alert("Error", "Please enter your email.");
      return;
    }

    setLoading(true);
    try {
      if (mode === "login") {
        if (!password) throw new Error("Please enter your password.");
        await loginUser(cleanEmail, password);
        router.replace("/");
      } else if (mode === "register") {
        if (username.trim().length < 3) throw new Error("Username must be at least 3 characters.");
        if (password.length < 6) throw new Error("Password must be at least 6 characters.");
        await registerUser(username.trim(), cleanEmail, password);
        router.replace("/");
      } else if (mode === "forgot") {
        const res = await requestPasswordReset(cleanEmail);
        Alert.alert("Reset Code Sent", res.message);
        setMode("reset");
      } else if (mode === "reset") {
        if (resetCode.trim().length !== 6) throw new Error("Enter the 6-digit reset code.");
        if (password.length < 6) throw new Error("New password must be at least 6 characters.");
        const res = await confirmPasswordReset(cleanEmail, resetCode.trim(), password);
        Alert.alert("Success", res.message);
        setPassword("");
        setResetCode("");
        setMode("login");
      }
    } catch (err: any) {
      Alert.alert("Error", err?.message || "Something went wrong.");
    } finally {
      setLoading(false);
    }
  };

  return (
    <KeyboardAvoidingView
      style={styles.flex}
      behavior={Platform.OS === "ios" ? "padding" : undefined}
    >
      <ScrollView contentContainerStyle={styles.container} keyboardShouldPersistTaps="handled">
        <Image
          source={require("../assets/images/icon.png")}
          style={{
            width: 170,
            height: 170,
            borderRadius: 24,
            alignSelf: "center",
            marginBottom: 16,
            borderWidth: 0,
            borderColor: "#D4AF37",
          }}
          resizeMode="contain"
        />
        <Text style={styles.brand}>StudyClash</Text>
        <Text style={styles.title}>
          {mode === "login" && "Sign In"}
          {mode === "register" && "Create Account"}
          {mode === "forgot" && "Forgot Password"}
          {mode === "reset" && "Reset Password"}
        </Text>

        {mode === "register" && (
          <TextInput
            style={styles.input}
            placeholder="Username"
            placeholderTextColor="#64748b"
            autoCapitalize="none"
            value={username}
            onChangeText={setUsername}
          />
        )}

        <TextInput
          style={styles.input}
          placeholder="Email"
          placeholderTextColor="#64748b"
          keyboardType="email-address"
          autoCapitalize="none"
          value={email}
          onChangeText={setEmail}
        />

        {mode === "reset" && (
          <TextInput
            style={styles.input}
            placeholder="6-Digit Reset Code"
            placeholderTextColor="#64748b"
            keyboardType="number-pad"
            maxLength={6}
            value={resetCode}
            onChangeText={setResetCode}
          />
        )}

        {mode !== "forgot" && (
          <TextInput
            style={styles.input}
            placeholder={mode === "reset" ? "New Password" : "Password"}
            placeholderTextColor="#64748b"
            secureTextEntry
            value={password}
            onChangeText={setPassword}
          />
        )}

        <TouchableOpacity
          style={[styles.button, loading && styles.buttonDisabled]}
          onPress={handleSubmit}
          disabled={loading}
        >
          {loading ? (
            <ActivityIndicator color="#ffffff" />
          ) : (
            <Text style={styles.buttonText}>
              {mode === "login" && "Sign In"}
              {mode === "register" && "Sign Up"}
              {mode === "forgot" && "Send Reset Code"}
              {mode === "reset" && "Update Password"}
            </Text>
          )}
        </TouchableOpacity>

        {mode === "login" && (
          <>
            <TouchableOpacity onPress={() => setMode("forgot")} style={styles.linkBtn}>
              <Text style={styles.linkText}>Forgot password?</Text>
            </TouchableOpacity>
            <TouchableOpacity onPress={() => setMode("register")} style={styles.linkBtn}>
              <Text style={styles.linkText}>No account? Create one</Text>
            </TouchableOpacity>
          </>
        )}

        {mode === "register" && (
          <TouchableOpacity onPress={() => setMode("login")} style={styles.linkBtn}>
            <Text style={styles.linkText}>Already have an account? Sign in</Text>
          </TouchableOpacity>
        )}

        {(mode === "forgot" || mode === "reset") && (
          <TouchableOpacity onPress={() => setMode("login")} style={styles.linkBtn}>
            <Text style={styles.linkText}>Back to Sign In</Text>
          </TouchableOpacity>
        )}
      </ScrollView>
    </KeyboardAvoidingView>
  );
}

const styles = StyleSheet.create({
  flex: { flex: 1, backgroundColor: "#0f172a" },
  container: { flexGrow: 1, justifyContent: "center", padding: 24 },
  brand: { fontSize: 32, fontWeight: "800", color: "#38bdf8", textAlign: "center", marginBottom: 8 },
  title: { fontSize: 20, fontWeight: "600", color: "#f8fafc", textAlign: "center", marginBottom: 24 },
  input: {
    backgroundColor: "#1e293b",
    color: "#f8fafc",
    borderRadius: 12,
    paddingHorizontal: 16,
    paddingVertical: 14,
    fontSize: 16,
    marginBottom: 14,
    borderWidth: 1,
    borderColor: "#334155",
  },
  button: {
    backgroundColor: "#0284c7",
    borderRadius: 12,
    paddingVertical: 15,
    alignItems: "center",
    marginTop: 4,
  },
  buttonDisabled: { opacity: 0.6 },
  buttonText: { color: "#ffffff", fontSize: 16, fontWeight: "700" },
  linkBtn: { marginTop: 14, alignItems: "center" },
  linkText: { color: "#38bdf8", fontSize: 14, fontWeight: "500" },
});


