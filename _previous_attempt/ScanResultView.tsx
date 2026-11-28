"use client";

import { AlertTriangle, CheckCircle2, Info, ShieldAlert } from "lucide-react";
import HighlightedText from "./HighlightedText";
import RiskGauge from "./RiskGauge";
import SignalBreakdown from "./SignalBreakdown";
import { LEVEL_STYLE, PLAIN_VERDICT } from "@/lib/risk";
import { useSenior } from "@/lib/senior-context";
import type { ScanResult } from "@/lib/types";

interface Props {
  result: ScanResult;
  /** Original text, so detected phrases can be highlighted inline (message scans only). */
  sourceText?: string;
}

const str = (v: unknown): string => (v === null || v === undefined ? "-" : String(v));

export default function ScanResultView({ result, sourceText }: Props) {
  const { senior } = useSenior();
  const style = LEVEL_STYLE[result.risk_level];
  const plain = PLAIN_VERDICT[result.risk_level];
  const Icon = result.risk_level === "Safe" ? CheckCircle2 : result.risk_level === "Suspicious" ? AlertTriangle : ShieldAlert;
  const md = result.metadata;
  const permissions = Array.isArray(md.permissions) ? (md.permissions as string[]) : [];
  const flagged = new Set(result.highlighted_phrases);

  return (
    <div className="space-y-5" aria-live="polite">
      {senior && (
        <section className={`rounded-2xl border-2 p-5 ${style.bg} ${style.border}`}>
          <div className="flex items-start gap-3">
            <Icon className={`mt-1 h-8 w-8 shrink-0 ${style.text}`} aria-hidden />
            <div>
              <h2 className={`text-2xl font-bold ${style.text}`}>{plain.headline}</h2>
              <p className="mt-1 text-xl text-gray-100">{plain.body}</p>
              {result.risk_level !== "Safe" && (
                <p className="mt-3 text-xl font-semibold text-white">
                  Helpline: call <span className="text-cyan-300">1930</span> - report at cybercrime.gov.in
                </p>
              )}
            </div>
          </div>
        </section>
      )}

      <div className="grid gap-5 md:grid-cols-[260px_1fr]">
        <div className="card flex items-center justify-center">
          <RiskGauge score={result.risk_score} level={result.risk_level} category={result.category} confidence={result.confidence} />
        </div>
        <div className="card">
          <h3 className="mb-2 flex items-center gap-2 font-semibold text-gray-100">
            <Info className="h-4 w-4 text-cyan-400" aria-hidden /> Why this rating
          </h3>
          <p className="text-gray-300">{result.explanation}</p>
          {sourceText && result.scan_type === "message" && (
            <div className="mt-4 rounded-lg border border-line bg-ink p-3">
              <p className="mb-2 text-xs uppercase tracking-wide text-gray-500">Message with detected phrases</p>
              <HighlightedText text={sourceText} phrases={result.highlighted_phrases} />
            </div>
          )}
          <p className="mt-3 text-xs text-gray-500">
            {result.model_version} · analysed in {result.analysis_time_ms.toFixed(1)} ms · scan {result.scan_id.slice(0, 8)}
          </p>
        </div>
      </div>

      {result.scan_type === "apk" && (
        <div className="card">
          <h3 className="mb-3 font-semibold text-gray-100">APK details (static inspection - never executed)</h3>
          <dl className="grid gap-x-6 gap-y-2 text-sm sm:grid-cols-2">
            {[
              ["Package", md.package_name],
              ["Version", md.version_name],
              ["Min SDK / Target SDK", `${str(md.min_sdk)} / ${str(md.target_sdk)}`],
              ["Size", typeof md.size_bytes === "number" ? `${(md.size_bytes / 1024).toFixed(1)} KB` : "-"],
              ["Parser", md.parser],
              ["v1 signature", md.signed_v1 ? "present" : "absent"],
            ].map(([k, v]) => (
              <div key={String(k)} className="flex justify-between gap-3 border-b border-line py-1">
                <dt className="text-gray-400">{String(k)}</dt>
                <dd className="break-all text-right text-gray-100">{str(v)}</dd>
              </div>
            ))}
          </dl>
          <p className="mt-3 text-xs text-gray-400">SHA-256</p>
          <code className="block break-all rounded bg-ink p-2 font-mono text-xs text-cyan-300">{str(md.sha256)}</code>
          <p className="mb-2 mt-4 text-xs text-gray-400">Permissions ({permissions.length})</p>
          <div className="flex flex-wrap gap-1.5">
            {permissions.map((p) => {
              const short = p.split(".").pop() ?? p;
              const danger = flagged.has(short);
              return (
                <span key={p} className={`rounded px-2 py-0.5 font-mono text-xs ${danger ? "bg-rose-500/20 text-rose-300" : "bg-line text-gray-300"}`}>
                  {short}
                </span>
              );
            })}
          </div>
        </div>
      )}

      <div className="card">
        <h3 className="mb-3 font-semibold text-gray-100">Signal breakdown - every point accounted for</h3>
        <SignalBreakdown signals={result.signals} score={result.risk_score} />
      </div>

      <div className="grid gap-5 md:grid-cols-2">
        <div className="card">
          <h3 className="mb-2 font-semibold text-gray-100">Recommended actions</h3>
          <ul className="list-disc space-y-1.5 pl-5 text-gray-300">
            {result.recommended_actions.map((a) => (
              <li key={a}>{a}</li>
            ))}
          </ul>
        </div>
        <div className="card">
          <h3 className="mb-2 font-semibold text-gray-100">Limitations</h3>
          <p className="text-sm text-gray-400">{result.limitations}</p>
        </div>
      </div>
    </div>
  );
}
