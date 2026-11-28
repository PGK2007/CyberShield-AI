import type { RiskLevel } from "./types";

export const LEVEL_STYLE: Record<RiskLevel, { text: string; bg: string; border: string; hex: string }> = {
  Safe: { text: "text-emerald-400", bg: "bg-emerald-500/10", border: "border-emerald-500/40", hex: "#34D399" },
  Suspicious: { text: "text-amber-400", bg: "bg-amber-500/10", border: "border-amber-500/40", hex: "#FBBF24" },
  High: { text: "text-orange-400", bg: "bg-orange-500/10", border: "border-orange-500/40", hex: "#FB923C" },
  Critical: { text: "text-rose-400", bg: "bg-rose-500/10", border: "border-rose-500/40", hex: "#FB7185" },
};

export const PLAIN_VERDICT: Record<RiskLevel, { headline: string; body: string }> = {
  Safe: { headline: "This looks OK", body: "We found nothing dangerous. Still, never share your OTP or PIN with anyone." },
  Suspicious: { headline: "Be careful - check first", body: "Something looks odd. Do not click or reply until you check with the real company." },
  High: { headline: "Do NOT trust this", body: "This is very likely a scam. Do not click, pay, or share anything." },
  Critical: { headline: "STOP. This is a scam.", body: "Do not reply or pay. Hang up or close it. Call 1930 if you already shared anything." },
};
