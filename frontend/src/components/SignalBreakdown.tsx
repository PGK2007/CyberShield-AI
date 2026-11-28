import type { Signal } from "@/lib/types";

export default function SignalBreakdown({ signals, score }: { signals: Signal[]; score: number }) {
  const max = Math.max(1, ...signals.map((s) => Math.abs(s.weight)));
  const ml = signals.filter((s) => s.source === "ml").reduce((a, s) => a + s.weight, 0);
  const rules = signals.filter((s) => s.source !== "ml").reduce((a, s) => a + s.weight, 0);
  return (
    <div>
      <div className="mb-3 flex flex-wrap gap-4 text-sm text-slate-600">
        <span><span className="mr-1 inline-block h-2 w-2 rounded-full bg-sky-600" />ML model: {ml.toFixed(1)} pts</span>
        <span><span className="mr-1 inline-block h-2 w-2 rounded-full bg-orange-600" />Rules: {rules >= 0 ? "+" : ""}{rules.toFixed(1)} pts</span>
        <span>Final score: <b className="text-slate-900">{score}</b></span>
      </div>
      <ul className="space-y-3">
        {signals.map((s, i) => {
          const neg = s.weight < 0;
          const color = neg ? "bg-emerald-600" : s.source === "ml" ? "bg-sky-600" : "bg-orange-600";
          return (
            <li key={i}>
              <div className="flex justify-between text-sm">
                <span className="font-medium text-slate-900">{s.name}</span>
                <span className={neg ? "text-emerald-600" : "text-slate-800"}>{s.weight > 0 ? "+" : ""}{s.weight}</span>
              </div>
              <div className="mt-1 h-2 rounded bg-slate-100">
                <div className={`h-2 rounded ${color}`} style={{ width: `${(Math.abs(s.weight) / max) * 100}%` }} />
              </div>
              <p className="mt-1 text-xs text-slate-600">{s.evidence}</p>
            </li>
          );
        })}
      </ul>
    </div>
  );
}
