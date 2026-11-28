"use client";
import { useEffect, useState } from "react";
import type { RiskLevel } from "@/lib/types";

export const LEVEL_COLOR: Record<RiskLevel, string> = {
  Safe: "#059669", Suspicious: "#d97706", High: "#ea580c", Critical: "#dc2626",
};

export default function RiskGauge({ score, level, category }: { score: number; level: RiskLevel; category: string }) {
  const color = LEVEL_COLOR[level];
  const target = Math.max(0, Math.min(100, score));
  const [shown, setShown] = useState(0);

  // Count-up + sweep animation whenever a new score arrives.
  useEffect(() => {
    let raf = 0;
    const start = performance.now();
    const dur = 1000;
    const tick = (now: number) => {
      const t = Math.min(1, (now - start) / dur);
      setShown(Math.round(target * (1 - Math.pow(1 - t, 3))));
      if (t < 1) raf = requestAnimationFrame(tick);
    };
    raf = requestAnimationFrame(tick);
    return () => cancelAnimationFrame(raf);
  }, [target]);

  const r = 70, c = Math.PI * r;
  const dash = (shown / 100) * c;
  const danger = level === "Critical" || level === "High";
  return (
    <div className="flex flex-col items-center" role="img" aria-label={`Risk score ${score} out of 100, level ${level}`}>
      <svg viewBox="0 0 180 105" className="w-56">
        <path d="M20 90 A70 70 0 0 1 160 90" fill="none" stroke="#e2e8f0" strokeWidth="14" strokeLinecap="round" />
        <path d="M20 90 A70 70 0 0 1 160 90" fill="none" stroke={color} strokeWidth="14" strokeLinecap="round"
          strokeDasharray={`${dash} ${c}`} style={{ filter: danger ? `drop-shadow(0 0 6px ${color}88)` : undefined }} />
        <text x="90" y="78" textAnchor="middle" fontSize="34" fontWeight="700" fill="#0f172a">{shown}</text>
        <text x="90" y="98" textAnchor="middle" fontSize="10" fill="#475569">/ 100</text>
      </svg>
      <div className="mt-1 flex items-center gap-2">
        <span className={`rounded-full px-3 py-1 text-sm font-bold text-white ${danger ? "animate-pulse" : ""}`} style={{ background: color }}>{level}</span>
        <span className="rounded-full border border-slate-200 px-3 py-1 text-xs capitalize text-slate-700">{category.replace(/_/g, " ")}</span>
      </div>
    </div>
  );
}
