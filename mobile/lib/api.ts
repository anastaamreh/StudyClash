import AsyncStorage from "@react-native-async-storage/async-storage";

export const API_BASE_URL = "https://studyclash.onrender.com";
export const WS_BASE_URL = "wss://studyclash.onrender.com";

const TOKEN_KEY = "studyclash_token";
const USER_KEY = "studyclash_user";

export interface UserProfile {
  id: number;
  username: string;
  email: string;
  diamonds: number;
  human_rating: number;
  ai_rating: number;
}

export interface QuestionItem {
  id: number;
  subject: string;
  question_text: string;
  options: string[];
  correct_index: number;
  difficulty: string;
}

export interface LeaderboardEntry {
  rank: number;
  username: string;
  rating: number;
}

export async function saveSession(token: string, user: UserProfile) {
  await AsyncStorage.setItem(TOKEN_KEY, token);
  await AsyncStorage.setItem(USER_KEY, JSON.stringify(user));
}

export async function getToken(): Promise<string | null> {
  return AsyncStorage.getItem(TOKEN_KEY);
}

export async function getCachedUser(): Promise<UserProfile | null> {
  const raw = await AsyncStorage.getItem(USER_KEY);
  return raw ? JSON.parse(raw) : null;
}

export async function clearSession() {
  await AsyncStorage.removeItem(TOKEN_KEY);
  await AsyncStorage.removeItem(USER_KEY);
}

async function request<T>(path: string, options: RequestInit = {}): Promise<T> {
  const token = await getToken();
  const headers: Record<string, string> = {
    "Content-Type": "application/json",
    ...(options.headers as Record<string, string>),
  };
  if (token) {
    headers["Authorization"] = `Bearer ${token}`;
  }

  const res = await fetch(`${API_BASE_URL}${path}`, { ...options, headers });
  const data = await res.json().catch(() => ({}));
  if (!res.ok) {
    throw new Error(data.detail || `Request failed (${res.status})`);
  }
  return data as T;
}

export async function registerUser(username: string, email: string, password: string) {
  const data = await request<{ access_token: string; user: UserProfile }>("/auth/register", {
    method: "POST",
    body: JSON.stringify({ username, email, password }),
  });
  await saveSession(data.access_token, data.user);
  return data.user;
}

export async function loginUser(email: string, password: string) {
  const data = await request<{ access_token: string; user: UserProfile }>("/auth/login", {
    method: "POST",
    body: JSON.stringify({ email, password }),
  });
  await saveSession(data.access_token, data.user);
  return data.user;
}

export async function requestPasswordReset(email: string) {
  return request<{ message: string }>("/auth/forgot-password", {
    method: "POST",
    body: JSON.stringify({ email }),
  });
}

export async function confirmPasswordReset(email: string, code: string, new_password: string) {
  return request<{ message: string }>("/auth/reset-password", {
    method: "POST",
    body: JSON.stringify({ email, code, new_password }),
  });
}

export async function fetchMe(): Promise<UserProfile> {
  const user = await request<UserProfile>("/auth/me");
  await AsyncStorage.setItem(USER_KEY, JSON.stringify(user));
  return user;
}

export async function startAIMatch(
  subject: string,
  questionCount: 5 | 10 | 20,
  sessionKey: string,
  difficulty: string = "medium"
): Promise<{
  match_id: number;
  diamonds: number;
  status: string;
  already_started: boolean;
}> {
  return request("/matches/start-ai", {
    method: "POST",
    body: JSON.stringify({
      subject,
      difficulty,
      question_count: questionCount,
      session_key: sessionKey,
    }),
  });
}

export async function fetchQuestions(subject: string, limit: 5 | 10 | 20, difficulty: string = "medium"): Promise<QuestionItem[]> {
  const data = await request<{ questions: QuestionItem[] }>(
    `/questions?subject=${encodeURIComponent(subject)}&limit=${limit}&difficulty=${encodeURIComponent(difficulty)}`
  );
  return data.questions;
}

export async function submitMatchResult(payload: {
  match_id: number;
  subject: string;
  mode: "ai";
  question_count: 5 | 10 | 20;
  player1_score: number;
  player2_score: number;
}) {
  return request<{
    match_id: number;
    diamonds: number;
    human_rating: number;
    ai_rating: number;
    rating_delta: number;
  }>("/matches/submit", {
    method: "POST",
    body: JSON.stringify(payload),
  });
}
export async function fetchLeaderboard(mode: "human" | "ai"): Promise<LeaderboardEntry[]> {
  const data = await request<{ leaderboard: LeaderboardEntry[] }>(`/leaderboard/${mode}`);
  return data.leaderboard;
}

export async function buildMatchWsUrl(subject: string, count: 5 | 10 | 20, difficulty: string = "medium"): Promise<string> {
  const token = await getToken();
  if (!token) throw new Error("Not authenticated");
  return `${WS_BASE_URL}/ws/match?token=${encodeURIComponent(token)}&subject=${encodeURIComponent(subject)}&count=${count}&difficulty=${encodeURIComponent(difficulty)}`;
}



export async function deleteAccount(): Promise<{ status: string; message: string }> {
  const res = await request<{ status: string; message: string }>("/auth/me", {
    method: "DELETE",
  });
  await clearSession();
  return res;
}
