"use client";
import { useState } from "react";
import ScannerTabs from "@/components/ScannerTabs";
import ResultPanel from "@/components/ResultPanel";
import { api } from "@/lib/api";
import { useAuth } from "@/lib/auth-context";
import type { ScanResult } from "@/lib/types";

const PRESETS = [
  { label: "Digital Arrest (CBI/FedEx)", text: "This is CBI officer. A FedEx parcel in your name contains MDMA tablets. You are under digital arrest. Join Skype now. Do not disconnect this call. Do not tell your family, this is a secret investigation. Transfer the amount to the RBI safe verification account for audit." },
  { label: "Fake Electricity Disconnect", text: "Dear consumer, your electricity power will be disconnected tonight at 9:30 PM because last month bill is not updated. Call 9876543210 immediately or pay at http://bit.ly/3kd9ab" },
  { label: "UPI Collect Refund Trap", text: "You have received a refund of Rs 5,000. Accept the UPI collect request and enter your UPI PIN to receive the money now. PhonePe cashback offer valid for 10 minutes." },
  { label: "Legitimate HDFC Bank OTP (Safe)", text: "839201 is your OTP for transaction of Rs 450 at Swiggy. Do not share this OTP with anyone. HDFC Bank never asks for your OTP." },
];

export default function MessageScanner() {
  const { user } = useAuth();
  const [text, setText] = useState("");
  const [scanned, setScanned] = useState("");
  const [res, setRes] = useState<ScanResult | null>(null);
  const [err, setErr] = useState("");
  const [busy, setBusy] = useState(false);

  async function run(t = text) {
    setBusy(true); setErr("");
    try { const r = await api.scanMessage(t); setRes(r); setScanned(t); }
    catch (e) { setErr(e instanceof Error ? e.message : "Scan failed"); }
    finally { setBusy(false); }
  }
  return (
    <div className="space-y-5">
      <ScannerTabs />
      <div><h1 className="text-2xl font-bold text-slate-900">Message &amp; Digital Arrest analyzer</h1>
        <p className="text-sm text-slate-600">SMS, WhatsApp, email or call-script text. {user ? "Results are saved to your history." : "Sign in to save results to your history."}</p></div>
      <div className="flex flex-wrap gap-2" aria-label="Test presets">
        {PRESETS.map((p) => <button key={p.label} className="chip" onClick={() => { setText(p.text); run(p.text); }}>{p.label}</button>)}
      </div>
      <div className="card">
        <textarea className="input min-h-40" placeholder="Paste a suspicious message…" value={text} onChange={(e) => setText(e.target.value)} aria-label="Message text" />
        <div className="mt-3 flex items-center gap-3">
          <button className="btn" disabled={busy || text.trim().length < 5} onClick={() => run()}>{busy ? "Analysing…" : "Analyse"}</button>
          {err && <span className="text-sm text-red-600" role="alert">{err}</span>}
        </div>
      </div>
      {res && <ResultPanel result={res} inputText={scanned} />}
    </div>
  );
}
