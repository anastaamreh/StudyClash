import React, { useEffect, useState } from "react";
import {
  View,
  Text,
  TouchableOpacity,
  StyleSheet,
  ScrollView,
  Alert,
  ActivityIndicator,
  Platform,
} from "react-native";
import { useLocalSearchParams, useRouter } from "expo-router";
import Constants from "expo-constants";
import Purchases, { PurchasesPackage } from "react-native-purchases";
import { fetchMe, UserProfile } from "../lib/api";

// ⚠️ استبدلها بمفاتيح RevenueCat الحقيقية لاحقاً في المرحلة 3
const REVENUECAT_IOS_KEY = "appl_YOUR_IOS_PUBLIC_KEY";
const REVENUECAT_ANDROID_KEY = "goog_YOUR_ANDROID_PUBLIC_KEY";

const IS_EXPO_GO = Constants.appOwnership === "expo";

interface DiamondPackage {
  id: string;
  rcProductId: string;
  diamonds: number;
  price: string;
  unitHint: string;
  badge?: string;
}

interface SubscriptionPlan {
  id: "free" | "monthly" | "annual";
  rcProductId?: string;
  name: string;
  price: string;
  period: string;
  badge?: string;
  subnote?: string;
  features: string[];
}

const SUBSCRIPTIONS: SubscriptionPlan[] = [
  {
    id: "free",
    name: "Free",
    price: "0€",
    period: "",
    features: [
      "Play against AI robot only",
      "No online human matches",
    ],
  },
  {
    id: "monthly",
    rcProductId: "studyclash_premium_monthly",
    name: "Premium Monthly",
    price: "3.99€",
    period: "/ month",
    features: [
      "Online human 1v1 competitions",
      "250 Diamonds monthly",
      "Unused Diamonds roll over",
      "No ads",
    ],
  },
  {
    id: "annual",
    rcProductId: "studyclash_premium_annual",
    name: "Premium Annual",
    price: "24.99€",
    period: "/ year",
    badge: "BEST VALUE",
    subnote: "Equals ~2.08€ / month",
    features: [
      "All Premium Monthly features",
      "250 Diamonds monthly",
      "Unused Diamonds roll over",
      "No ads",
    ],
  },
];

// متطابقة مع DIAMOND_PACK_MAP في main.py
const PACKAGES: DiamondPackage[] = [
  { id: "d30", rcProductId: "diamonds_30", diamonds: 30, price: "$1.29", unitHint: "4.3¢ / diamond" },
  { id: "d80", rcProductId: "diamonds_80", diamonds: 80, price: "$2.99", unitHint: "3.7¢ / diamond" },
  { id: "d180", rcProductId: "diamonds_180", diamonds: 180, price: "$5.99", unitHint: "3.3¢ / diamond" },
  { id: "d400", rcProductId: "diamonds_400", diamonds: 400, price: "$11.99", unitHint: "3.0¢ / diamond", badge: "POPULAR" },
  { id: "d900", rcProductId: "diamonds_900", diamonds: 900, price: "$21.99", unitHint: "2.4¢ / diamond" },
  { id: "d2200", rcProductId: "diamonds_2200", diamonds: 2200, price: "$49.99", unitHint: "2.27¢ / diamond" },
  { id: "d5000", rcProductId: "diamonds_5000", diamonds: 5000, price: "$99.99", unitHint: "2.0¢ / diamond", badge: "BEST VALUE" },
];

export default function StoreScreen() {
  const router = useRouter();
  const params = useLocalSearchParams<{ tab?: string }>();
  const [activeTab, setActiveTab] = useState<"subscriptions" | "diamonds">(
    params.tab === "diamonds" ? "diamonds" : "subscriptions"
  );
  const [user, setUser] = useState<UserProfile | null>(null);
  const [diamonds, setDiamonds] = useState<number>(0);
  const [currentPlan, setCurrentPlan] = useState<"free" | "monthly" | "annual">("free");
  const [rcPackages, setRcPackages] = useState<Record<string, PurchasesPackage>>({});
  const [loading, setLoading] = useState(true);
  const [processing, setProcessing] = useState(false);

  const refreshProfile = async () => {
    const me = await fetchMe();
    setUser(me);
    setDiamonds(me.diamonds ?? 0);
    const plan = (me as any).subscription_plan;
    if (plan === "monthly" || plan === "annual") {
      setCurrentPlan(plan);
    } else {
      setCurrentPlan("free");
    }
    return me;
  };

  useEffect(() => {
    let active = true;
    async function init() {
      try {
        const me = await refreshProfile();

        if (!IS_EXPO_GO) {
          try {
            const apiKey = Platform.OS === "ios" ? REVENUECAT_IOS_KEY : REVENUECAT_ANDROID_KEY;
            if (!apiKey.includes("YOUR_")) {
              Purchases.configure({ apiKey, appUserID: String(me.id) });
              const offerings = await Purchases.getOfferings();
              if (offerings.current && active) {
                const map: Record<string, PurchasesPackage> = {};
                for (const p of offerings.current.availablePackages) {
                  map[p.product.identifier] = p;
                }
                setRcPackages(map);
              }
            }
          } catch (rcErr) {
            console.warn("RevenueCat init warning:", rcErr);
          }
        }
      } catch {
        if (active) router.replace("/login" as any);
      } finally {
        if (active) setLoading(false);
      }
    }
    init();
    return () => {
      active = false;
    };
  }, [router]);

  const executePurchase = async (rcProductId: string, label: string) => {
    if (Platform.OS === "web") {
      if (typeof window !== "undefined" && window.alert) {
        window.alert(
          "In-App Purchase Only\n\nSubscriptions and Diamond packages can only be purchased inside the StudyClash mobile app (iOS & Android)."
        );
      }
      return;
    }
    if (IS_EXPO_GO) {
      Alert.alert(
        "Expo Go Mode",
        "Real Apple/Google purchases are disabled in Expo Go.\nThey will work once we run an EAS Development Build with your RevenueCat API keys."
      );
      return;
    }

    const rcPkg = rcPackages[rcProductId];
    if (!rcPkg) {
      Alert.alert(
        "Store Not Connected",
        `Product "${rcProductId}" is not configured in RevenueCat yet.`
      );
      return;
    }

    setProcessing(true);
    try {
      await Purchases.purchasePackage(rcPkg);
      // Wait briefly for the backend webhook to credit the user in Supabase
      await new Promise((r) => setTimeout(r, 1500));
      await refreshProfile();
      Alert.alert("Success", `${label} completed! Your balance is synced with the server.`);
    } catch (e: any) {
      if (!e?.userCancelled) {
        Alert.alert("Purchase Failed", e?.message ?? "Could not complete purchase.");
      }
    } finally {
      setProcessing(false);
    }
  };

  const handleSelectPlan = (plan: SubscriptionPlan) => {
    if (plan.id === currentPlan) return;
    if (plan.id === "free") {
      Alert.alert(
        "Manage Subscription",
        "To downgrade to Free, cancel your subscription in your App Store or Google Play settings."
      );
      return;
    }
    if (!plan.rcProductId) return;
    executePurchase(plan.rcProductId, plan.name);
  };

  const handlePurchase = (pkg: DiamondPackage) => {
    executePurchase(pkg.rcProductId, `${pkg.diamonds} Diamonds`);
  };

  const handleRestore = async () => {
    if (Platform.OS === "web") {
      if (typeof window !== "undefined" && window.alert) {
        window.alert(
          "In-App Purchase Only\n\nRestoring purchases is only available inside the StudyClash mobile app (iOS & Android)."
        );
      }
      return;
    }
    if (IS_EXPO_GO) {
      Alert.alert("Expo Go Mode", "Restore purchases works inside the EAS Build / App Store build.");
      return;
    }
    setProcessing(true);
    try {
      await Purchases.restorePurchases();
      await refreshProfile();
      Alert.alert("Restored", "Your active subscriptions have been synced.");
    } catch (e: any) {
      Alert.alert("Restore Failed", e?.message ?? "Could not restore purchases.");
    } finally {
      setProcessing(false);
    }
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
          <Text style={styles.headerTitle}>
            {activeTab === "subscriptions" ? "Subscriptions" : "Buy Diamonds"}
          </Text>
          <View style={styles.spacer} />
        </View>

        <View style={styles.balanceCard}>
          <Text style={styles.balanceLabel}>YOUR BALANCE</Text>
          <View style={styles.balanceRow}>
            <Text style={styles.diamondEmoji}>💎</Text>
            <Text style={styles.balanceValue}>{diamonds}</Text>
          </View>
          <Text style={styles.balanceSub}>
            {user?.username ? `${user.username} • ` : ""}1 Diamond per match entry
          </Text>
        </View>

        {IS_EXPO_GO ? (
          <View style={styles.expoBanner}>
            <Text style={styles.expoBannerText}>
              Expo Go Preview: Real payments are secured via RevenueCat + Backend Webhook and activate in EAS Build.
            </Text>
          </View>
        ) : null}

        {/* Two Main Tabs */}
        <View style={styles.tabRow}>
          <TouchableOpacity
            style={[styles.tabBtn, activeTab === "subscriptions" && styles.tabBtnActive]}
            onPress={() => setActiveTab("subscriptions")}
          >
            <Text
              style={[styles.tabText, activeTab === "subscriptions" && styles.tabTextActive]}
            >
              ⭐ Subscriptions
            </Text>
          </TouchableOpacity>
          <TouchableOpacity
            style={[styles.tabBtn, activeTab === "diamonds" && styles.tabBtnActive]}
            onPress={() => setActiveTab("diamonds")}
          >
            <Text
              style={[styles.tabText, activeTab === "diamonds" && styles.tabTextActive]}
            >
              💎 Buy Diamonds
            </Text>
          </TouchableOpacity>
        </View>

        {processing ? (
          <ActivityIndicator size="small" color="#7be5cb" style={{ marginBottom: 14 }} />
        ) : null}

        {activeTab === "subscriptions" ? (
          <View>
            {SUBSCRIPTIONS.map((plan) => {
              const isCurrent = currentPlan === plan.id;
              return (
                <View
                  key={plan.id}
                  style={[
                    styles.planCard,
                    plan.badge && styles.planCardHighlight,
                  ]}
                >
                  <View style={styles.planTop}>
                    <Text style={styles.planName}>{plan.name}</Text>
                    {plan.badge ? (
                      <View style={styles.badge}>
                        <Text style={styles.badgeText}>{plan.badge}</Text>
                      </View>
                    ) : null}
                  </View>

                  <View style={styles.planPriceRow}>
                    <Text style={styles.planPrice}>{plan.price}</Text>
                    {plan.period ? (
                      <Text style={styles.planPeriod}> {plan.period}</Text>
                    ) : null}
                  </View>

                  {plan.subnote ? (
                    <Text style={styles.planSubnote}>{plan.subnote}</Text>
                  ) : null}

                  <View style={styles.featuresList}>
                    {plan.features.map((feat, idx) => (
                      <Text key={idx} style={styles.featureItem}>
                        - {feat}
                      </Text>
                    ))}
                  </View>

                  <TouchableOpacity
                    style={[
                      styles.planBtn,
                      plan.badge && styles.planBtnHighlight,
                      isCurrent && styles.planBtnCurrent,
                    ]}
                    onPress={() => handleSelectPlan(plan)}
                    disabled={isCurrent || processing}
                  >
                    <Text
                      style={[
                        styles.planBtnText,
                        plan.badge && styles.planBtnTextHighlight,
                        isCurrent && styles.planBtnTextCurrent,
                      ]}
                    >
                      {isCurrent ? "Current Plan" : `Choose ${plan.name}`}
                    </Text>
                  </TouchableOpacity>
                </View>
              );
            })}

            <TouchableOpacity style={styles.restoreBtn} onPress={handleRestore} disabled={processing}>
              <Text style={styles.restoreText}>Restore Purchases</Text>
            </TouchableOpacity>
          </View>
        ) : (
          <View>
            <Text style={styles.sectionTitle}>Diamond Packages</Text>
            {PACKAGES.map((pkg) => (
              <View
                key={pkg.id}
                style={[styles.pkgCard, pkg.badge && styles.pkgCardHighlight]}
              >
                <View style={styles.pkgInfo}>
                  <View style={styles.pkgTitleRow}>
                    <Text style={styles.pkgDiamonds}>💎 {pkg.diamonds}</Text>
                    {pkg.badge ? (
                      <View style={styles.badge}>
                        <Text style={styles.badgeText}>{pkg.badge}</Text>
                      </View>
                    ) : null}
                  </View>
                  <Text style={styles.pkgHint}>{pkg.unitHint}</Text>
                </View>
                <TouchableOpacity
                  style={[styles.buyBtn, pkg.badge && styles.buyBtnHighlight]}
                  onPress={() => handlePurchase(pkg)}
                  disabled={processing}
                  activeOpacity={0.85}
                >
                  <Text style={[styles.buyText, pkg.badge && styles.buyTextHighlight]}>
                    {rcPackages[pkg.rcProductId]?.product.priceString ?? pkg.price}
                  </Text>
                </TouchableOpacity>
              </View>
            ))}
          </View>
        )}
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
  balanceCard: {
    backgroundColor: "#19264a",
    borderRadius: 20,
    padding: 20,
    alignItems: "center",
    borderWidth: 1,
    borderColor: "#2b3e73",
    marginBottom: 14,
  },
  balanceLabel: { color: "#94a3b8", fontSize: 12, fontWeight: "700", letterSpacing: 1.2 },
  balanceRow: { flexDirection: "row", alignItems: "center", gap: 8, marginVertical: 4 },
  diamondEmoji: { fontSize: 30 },
  balanceValue: { color: "#7be5cb", fontSize: 38, fontWeight: "900" },
  balanceSub: { color: "#cbd5e1", fontSize: 13 },
  expoBanner: {
    backgroundColor: "#1e293b",
    borderRadius: 12,
    padding: 12,
    marginBottom: 14,
    borderWidth: 1,
    borderColor: "#334155",
  },
  expoBannerText: { color: "#fcd34d", fontSize: 12, textAlign: "center", lineHeight: 18 },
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
  planCard: {
    backgroundColor: "#141f3d",
    borderRadius: 18,
    padding: 18,
    borderWidth: 1,
    borderColor: "#25345f",
    marginBottom: 14,
  },
  planCardHighlight: {
    backgroundColor: "#16254c",
    borderColor: "#7be5cb",
    borderWidth: 1.5,
  },
  planTop: { flexDirection: "row", justifyContent: "space-between", alignItems: "center" },
  planName: { color: "#ffffff", fontSize: 19, fontWeight: "800" },
  planPriceRow: { flexDirection: "row", alignItems: "baseline", marginTop: 6 },
  planPrice: { color: "#7be5cb", fontSize: 28, fontWeight: "900" },
  planPeriod: { color: "#94a3b8", fontSize: 14, fontWeight: "600" },
  planSubnote: { color: "#4ade80", fontSize: 13, fontWeight: "700", marginTop: 2 },
  featuresList: { marginVertical: 12, gap: 6 },
  featureItem: { color: "#cbd5e1", fontSize: 14, lineHeight: 20 },
  planBtn: {
    backgroundColor: "#1d4ed8",
    borderRadius: 12,
    paddingVertical: 13,
    alignItems: "center",
  },
  planBtnHighlight: { backgroundColor: "#7be5cb" },
  planBtnCurrent: { backgroundColor: "#1e293b", borderWidth: 1, borderColor: "#334155" },
  planBtnText: { color: "#ffffff", fontWeight: "800", fontSize: 15 },
  planBtnTextHighlight: { color: "#052e2b" },
  planBtnTextCurrent: { color: "#94a3b8" },
  restoreBtn: { alignItems: "center", paddingVertical: 12, marginTop: 4 },
  restoreText: { color: "#94a3b8", fontSize: 13, fontWeight: "700", textDecorationLine: "underline" },
  sectionTitle: { color: "#f8fafc", fontSize: 17, fontWeight: "800", marginBottom: 12 },
  pkgCard: {
    flexDirection: "row",
    alignItems: "center",
    justifyContent: "space-between",
    backgroundColor: "#141f3d",
    borderRadius: 16,
    padding: 15,
    borderWidth: 1,
    borderColor: "#25345f",
    marginBottom: 10,
  },
  pkgCardHighlight: {
    backgroundColor: "#16254c",
    borderColor: "#7be5cb",
    borderWidth: 1.5,
  },
  pkgInfo: { flex: 1, paddingRight: 10 },
  pkgTitleRow: { flexDirection: "row", alignItems: "center", gap: 8 },
  pkgDiamonds: { color: "#f8fafc", fontSize: 17, fontWeight: "800" },
  badge: {
    backgroundColor: "#7be5cb",
    paddingHorizontal: 8,
    paddingVertical: 2,
    borderRadius: 6,
  },
  badgeText: { color: "#052e2b", fontSize: 10, fontWeight: "900" },
  pkgHint: { color: "#94a3b8", fontSize: 12, marginTop: 2 },
  buyBtn: {
    backgroundColor: "#1d4ed8",
    paddingHorizontal: 18,
    paddingVertical: 11,
    borderRadius: 12,
  },
  buyBtnHighlight: { backgroundColor: "#7be5cb" },
  buyText: { color: "#ffffff", fontWeight: "800", fontSize: 15 },
  buyTextHighlight: { color: "#052e2b" },
});

