"use client";
import { useState } from "react";
import ScannerTabs from "@/components/ScannerTabs";
import ResultPanel from "@/components/ResultPanel";
import { api } from "@/lib/api";
import type { ScanResult } from "@/lib/types";

const PRESETS = [
  { label: "Fake SBI KYC URL", url: "http://sbi-kyc-update.xyz/login" },
  { label: "Punycode Homograph", url: "https://xn--sbi-9ra.co.in/netbanking" },
  { label: "Official RBI Portal", url: "https://www.rbi.org.in" },
];

export default function UrlScanner() {
  const [url, setUrl] = useState("");
  const [res, setRes] = useState<ScanResult | null>(null);
  const [err, setErr] = useState("");
  const [busy, setBusy] = useState(false);

  async function run(u = url) {
    setBusy(true); setErr("");
    try { setRes(await api.scanUrl(u)); } catch (e) { setErr(e instanceof Error ? e.message : "Scan failed"); } finally { setBusy(false); }
  }
  return (
    <div className="space-y-5">
      <ScannerTabs />
      <div><h1 className="text-2xl font-bold text-slate-900">Static URL intelligence</h1>
        <p className="text-sm text-slate-600">The link is analysed as text only. We never visit it.</p></div>
      <div className="flex flex-wrap gap-2">{PRESETS.map((p) => <button key={p.label} className="chip" onClick={() => { setUrl(p.url); run(p.url); }}>{p.label}</button>)}</div>
      <div className="card">
        <div className="flex flex-col gap-3 sm:flex-row">
          <input className="input" placeholder="https://…" value={url} onChange={(e) => setUrl(e.target.value)} aria-label="URL to analyse" onKeyDown={(e) => { if (e.key === "Enter" && url.trim().length >= 3) run(); }} />
          <button className="btn" disabled={busy || url.trim().length < 3} onClick={() => run()}>{busy ? "Analysing…" : "Analyse"}</button>
        </div>
        {err && <p className="mt-2 text-sm text-red-600" role="alert">{err}</p>}
      </div>
      {res && <ResultPanel result={res} />}
    </div>
  );
}
