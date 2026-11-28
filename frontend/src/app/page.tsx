"use client";
import Link from "next/link";
import { useState } from "react";
import { FileSearch, Link2, MessageSquareWarning, ScanLine, ShieldCheck, Smartphone } from "lucide-react";
import ResultPanel from "@/components/ResultPanel";
import { api } from "@/lib/api";
import type { ScanResult } from "@/lib/types";

const SAMPLE = "This is CBI officer. A FedEx parcel in your name contains MDMA tablets. You are under digital arrest. Join Skype now. Do not disconnect this call. Transfer money to the RBI safe verification account.";

export default function Home() {
  const [text, setText] = useState(SAMPLE);
  const [res, setRes] = useState<ScanResult | null>(null);
  const [scanned, setScanned] = useState("");
  const [err, setErr] = useState("");
  const [busy, setBusy] = useState(false);

  async function run() {
    setBusy(true); setErr("");
    try { const r = await api.scanMessage(text); setRes(r); setScanned(text); }
    catch (e) { setErr(e instanceof Error ? e.message : "Scan failed"); }
    finally { setBusy(false); }
  }

  return (
    <div className="space-y-12">
      <section className="text-center">
        <p className="mx-auto mb-3 w-fit rounded-full border border-sky-600/40 px-3 py-1 text-xs text-sky-600">Built for the Indian threat landscape</p>
        <h1 className="text-4xl font-extrabold text-slate-900 md:text-5xl">Stop <span className="text-sky-600">Digital Arrest</span> and UPI scams<br />before they stop you.</h1>
        <p className="mx-auto mt-4 max-w-2xl text-slate-600">
          CyberShield AI scores messages, links and APK files with a transparent hybrid of rules and machine learning.
          Every score shows exactly which signals added or removed points. No file or link is ever opened or executed.
        </p>
        <div className="mt-6 flex justify-center gap-3"><Link href="/register" className="btn">Create free account</Link><Link href="/awareness" className="btn-ghost">Cyber Awareness Centre</Link></div>
      </section>

      <section className="card">
        <h2 className="mb-1 flex items-center gap-2 text-xl font-bold text-slate-900"><ScanLine className="h-5 w-5 text-sky-600" aria-hidden /> Try it live (no sign-up)</h2>
        <p className="mb-3 text-sm text-slate-600">Paste any suspicious SMS, WhatsApp or email text. Guest scans are not saved.</p>
        <textarea className="input min-h-32" value={text} onChange={(e) => setText(e.target.value)} aria-label="Message to analyse" />
        <div className="mt-3 flex items-center gap-3">
          <button className="btn" onClick={run} disabled={busy || text.trim().length < 5}>{busy ? "Analysing…" : "Analyse message"}</button>
          {err && <span className="text-sm text-red-600" role="alert">{err}</span>}
        </div>
        {res && <div className="mt-6"><ResultPanel result={res} inputText={scanned} /></div>}
      </section>

      <section className="grid gap-4 md:grid-cols-3">
        {[
          { i: MessageSquareWarning, t: "Message & Digital Arrest", d: "Authority impersonation, coercion, PIN harvesting and urgency rules plus a TF-IDF classifier trained with hard negatives so real bank OTPs stay Safe.", h: "/scanner/message" },
          { i: Link2, t: "Static URL intelligence", d: "Typosquatting of SBI, HDFC, UPI brands, punycode, shorteners, risky TLDs and entropy, all without visiting the link.", h: "/scanner/url" },
          { i: Smartphone, t: "APK permission inspector", d: "Binary manifest parsing and SHA-256 hashing to spot banking-trojan permission combos. Files are never executed.", h: "/scanner/apk" },
        ].map(({ i: Icon, t, d, h }) => (
          <Link key={t} href={h} className="card transition hover:border-sky-600">
            <Icon className="mb-2 h-6 w-6 text-sky-600" aria-hidden /><h3 className="font-semibold text-slate-900">{t}</h3><p className="mt-1 text-sm text-slate-600">{d}</p>
          </Link>
        ))}
      </section>
      <section className="grid gap-4 text-sm text-slate-600 md:grid-cols-2">
        <div className="card"><ShieldCheck className="mb-2 h-5 w-5 text-emerald-600" aria-hidden />Privacy-first: long messages are stored only as a SHA-256 hash plus a masked 120-character preview.</div>
        <div className="card"><FileSearch className="mb-2 h-5 w-5 text-emerald-600" aria-hidden />Explainable by design: each result lists rule and ML contributions, matched phrases and limitations.</div>
      </section>
    </div>
  );
}
