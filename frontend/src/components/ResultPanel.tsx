"use client";
import Link from "next/link";
import { AlertTriangle, CheckCircle2, Phone, Radar } from "lucide-react";
import { useAuth } from "@/lib/auth-context";
import type { ScanResult } from "@/lib/types";
import ComplaintDraft from "./ComplaintDraft";
import HighlightedText from "./HighlightedText";
import RiskGauge, { LEVEL_COLOR } from "./RiskGauge";
import SignalBreakdown from "./SignalBreakdown";

export default function ResultPanel({ result, inputText }: { result: ScanResult; inputText?: string }) {
  const { senior } = useAuth();
  const bad = result.risk_level === "High" || result.risk_level === "Critical";
  return (
    <div className="space-y-4">
      {senior && (
        <div className="rounded-xl border-4 p-5 text-xl font-semibold text-slate-900" style={{ borderColor: LEVEL_COLOR[result.risk_level] }}
          role="alert" aria-label="Plain-language action box">
          <div className="mb-2 flex items-center gap-2">
            {bad ? <AlertTriangle className="h-7 w-7 text-red-600" aria-hidden /> : <CheckCircle2 className="h-7 w-7 text-emerald-600" aria-hidden />}
            What should I do?
          </div>
          <p>{result.plain_language_summary ?? result.recommended_actions[0]}</p>
          {bad && <p className="mt-2 flex items-center gap-2"><Phone className="h-6 w-6" aria-hidden /> Call 1930 (Cyber Crime Helpline)</p>}
        </div>
      )}
      <div className="card grid gap-6 md:grid-cols-[auto,1fr]">
        <RiskGauge score={result.risk_score} level={result.risk_level} category={result.category} />
        <div>
          <p className="text-slate-900">{result.explanation}</p>
          <p className="mt-2 text-xs text-slate-600">
            Confidence {(result.confidence * 100).toFixed(0)}% · {result.analysis_time_ms} ms · {result.model_version} · scan {result.scan_id.slice(0, 8)}
            {result.saved ? " · saved to history" : ""}
          </p>
          {inputText && result.highlighted_phrases.length > 0 && (
            <div className="mt-4 rounded-lg bg-slate-100 p-3">
              <p className="mb-1 text-xs uppercase tracking-wide text-slate-600">Detected scam phrases</p>
              <HighlightedText text={inputText} phrases={result.highlighted_phrases} />
            </div>
          )}
          {!inputText && result.highlighted_phrases.length > 0 && (
            <div className="mt-3 flex flex-wrap gap-1.5">
              {result.highlighted_phrases.map((p) => <mark key={p} className="rounded bg-red-100 px-2 py-0.5 text-sm text-red-800">{p}</mark>)}
            </div>
          )}
        </div>
      </div>
      {result.campaign && result.campaign.sightings >= 1 && (
        <div className="card flex flex-wrap items-center gap-3 border-l-4 border-l-sky-600">
          <Radar className="h-6 w-6 shrink-0 text-sky-600" aria-hidden />
          <div className="flex-1">
            <p className="font-semibold text-slate-900">
              {result.campaign.sightings > 1 ? `Part of an active scam campaign: seen ${result.campaign.sightings} times` : "New scam fingerprint recorded"}
              {result.campaign.sightings_24h > 1 ? `, ${result.campaign.sightings_24h} in the last 24 hours` : ""}
            </p>
            <p className="text-sm text-slate-600">We match scam templates, not exact words, so variants with different numbers and links still link up. Only a fingerprint is kept, never your message.</p>
          </div>
          <Link href="/radar" className="btn-ghost">Open Threat Radar</Link>
        </div>
      )}
      {bad && <ComplaintDraft result={result} inputText={inputText} />}
      {result.apk && (
        <div className="card text-sm">
          <h3 className="mb-2 font-semibold text-slate-900">APK facts (static)</h3>
          <dl className="grid gap-x-6 gap-y-1 md:grid-cols-2">
            <dt className="text-slate-600">Package</dt><dd>{result.apk.package_name ?? "unknown"}</dd>
            <dt className="text-slate-600">Version</dt><dd>{result.apk.version_name ?? "unknown"}</dd>
            <dt className="text-slate-600">SDK (min / target)</dt><dd>{result.apk.min_sdk ?? "?"} / {result.apk.target_sdk ?? "?"}</dd>
            <dt className="text-slate-600">Size</dt><dd>{(result.apk.size_bytes / 1024).toFixed(1)} KB</dd>
            <dt className="text-slate-600">SHA-256</dt><dd className="break-all font-mono text-xs">{result.apk.sha256}</dd>
            <dt className="text-slate-600">Parser</dt><dd>{result.apk.parser}</dd>
          </dl>
          <p className="mt-3 text-slate-600">Permissions ({result.apk.permissions.length})</p>
          <div className="mt-1 flex flex-wrap gap-1.5">
            {result.apk.permissions.map((p) => (
              <span key={p} className={`rounded px-2 py-0.5 font-mono text-xs ${result.highlighted_phrases.includes(p) ? "bg-red-100 text-red-800" : "bg-slate-100 text-slate-700"}`}>{p}</span>
            ))}
          </div>
        </div>
      )}
      <div className="grid gap-4 md:grid-cols-2">
        <div className="card"><h3 className="mb-3 font-semibold text-slate-900">Why this score</h3><SignalBreakdown signals={result.signals} score={result.risk_score} /></div>
        <div className="card">
          <h3 className="mb-3 font-semibold text-slate-900">Recommended actions</h3>
          <ul className="list-disc space-y-1.5 pl-5 text-slate-800">{result.recommended_actions.map((a) => <li key={a}>{a}</li>)}</ul>
          <p className="mt-4 rounded bg-slate-100 p-3 text-xs text-slate-600"><b>Limitations:</b> {result.limitations}</p>
        </div>
      </div>
    </div>
  );
}
