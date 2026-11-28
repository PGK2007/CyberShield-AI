"use client";
import { useState } from "react";
import { UploadCloud } from "lucide-react";
import ScannerTabs from "@/components/ScannerTabs";
import ResultPanel from "@/components/ResultPanel";
import { api } from "@/lib/api";
import type { ScanResult } from "@/lib/types";

export default function ApkScanner() {
  const [file, setFile] = useState<File | null>(null);
  const [res, setRes] = useState<ScanResult | null>(null);
  const [err, setErr] = useState("");
  const [busy, setBusy] = useState(false);

  async function run() {
    if (!file) return;
    setBusy(true); setErr(""); setRes(null);
    try { setRes(await api.scanApk(file)); } catch (e) { setErr(e instanceof Error ? e.message : "Scan failed"); } finally { setBusy(false); }
  }
  return (
    <div className="space-y-5">
      <ScannerTabs />
      <div><h1 className="text-2xl font-bold text-slate-900">Static APK permission &amp; hash inspector</h1>
        <p className="text-sm text-slate-600">Upload an .apk (max 25 MB). It is parsed as data and never installed or executed. Findings are a &quot;High-Risk Permission Profile&quot;, not runtime confirmation.</p></div>
      <div className="card">
        <label className="flex cursor-pointer flex-col items-center gap-2 rounded-lg border border-dashed border-slate-200 p-8 text-slate-600 hover:border-sky-600">
          <UploadCloud className="h-8 w-8 text-sky-600" aria-hidden />
          <span>{file ? `${file.name} (${(file.size / 1024).toFixed(1)} KB)` : "Choose an APK file"}</span>
          <input type="file" accept=".apk,application/vnd.android.package-archive" className="sr-only" onChange={(e) => { setFile(e.target.files?.[0] ?? null); setRes(null); }} />
        </label>
        <div className="mt-3 flex items-center gap-3">
          <button className="btn" disabled={!file || busy} onClick={run}>{busy ? "Inspecting…" : "Inspect APK"}</button>
          {err && <span className="text-sm text-red-600" role="alert">{err}</span>}
        </div>
      </div>
      {res && <ResultPanel result={res} />}
    </div>
  );
}
