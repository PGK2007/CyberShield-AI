"use client";
import { useEffect, useState, type ReactNode } from "react";
import { Lock, ShieldAlert, ShieldCheck } from "lucide-react";

const DEMOS = [
  { t: "CBI officer: you are under digital arrest. Stay on video call.", r: "Critical", c: "#dc2626" },
  { t: "Enter your UPI PIN to receive Rs 5,000 refund.", r: "High", c: "#ea580c" },
  { t: "839201 is your OTP for Rs 450 at Swiggy. Do not share it.", r: "Safe", c: "#059669" },
  { t: "Your SBI KYC expires today! bit.ly/kyc-4821", r: "Critical", c: "#dc2626" },
];

export default function AuthShell({ title, subtitle, children }: { title: string; subtitle: string; children: ReactNode }) {
  const [i, setI] = useState(0);
  const [shown, setShown] = useState(0);
  useEffect(() => {
    const full = DEMOS[i].t.length;
    if (shown < full) { const id = setTimeout(() => setShown(shown + 1), 28); return () => clearTimeout(id); }
    const id = setTimeout(() => { setI((i + 1) % DEMOS.length); setShown(0); }, 2200);
    return () => clearTimeout(id);
  }, [i, shown]);
  const d = DEMOS[i];
  const done = shown >= d.t.length;
  return (
    <div className="mx-auto grid max-w-5xl overflow-hidden rounded-3xl border border-slate-200 bg-white shadow-[0_20px_40px_-10px_rgba(15,23,42,0.16)] md:grid-cols-2">
      <div className="anim-drift relative hidden flex-col justify-between overflow-hidden bg-gradient-to-br from-sky-50 via-white to-emerald-50 p-8 text-slate-900 md:flex">
        <div className="absolute -right-16 -top-16 h-56 w-56 rounded-full bg-sky-100/70" />
        <div className="absolute -bottom-20 -left-10 h-64 w-64 rounded-full bg-emerald-100/70" />
        <div className="relative">
          <div className="relative mb-6 h-16 w-16">
            <span className="anim-ring absolute inset-0 rounded-full bg-sky-300/50" />
            <div className="anim-float relative flex h-16 w-16 items-center justify-center rounded-2xl bg-sky-600 text-white shadow-lg shadow-sky-200"><ShieldCheck className="h-9 w-9" aria-hidden /></div>
          </div>
          <h2 className="font-display text-3xl font-bold text-slate-900">Catch the scam before it catches you.</h2>
          <p className="mt-2 text-sm text-slate-600">Digital Arrest, UPI traps, fake KYC and malicious APKs, explained in plain language.</p>
        </div>
        <div className="relative mt-8 rounded-2xl border border-slate-200 bg-white p-4 text-slate-900 shadow-[0_10px_25px_-5px_rgba(15,23,42,0.08)]" aria-hidden>
          <p className="mb-2 flex items-center gap-1.5 text-xs font-semibold uppercase tracking-wide text-slate-500"><ShieldAlert className="h-3.5 w-3.5" /> Live scan preview</p>
          <p className="min-h-[3.2rem] text-sm text-slate-800">{d.t.slice(0, shown)}<span className="animate-pulse">|</span></p>
          <div className={`mt-2 flex items-center gap-2 transition-opacity duration-300 ${done ? "opacity-100" : "opacity-0"}`}>
            <span className="rounded-full px-3 py-0.5 text-xs font-bold text-white" style={{ background: d.c }}>{d.r}</span>
            <span className="text-xs text-slate-500">scored by rules + ML</span>
          </div>
        </div>
        <p className="relative mt-4 flex items-center gap-1.5 text-xs text-slate-500"><Lock className="h-3.5 w-3.5" /> Links and files are never opened or executed</p>
      </div>
      <div className="anim-fade p-8 md:p-10">
        <h1 className="font-display text-3xl font-bold text-slate-900">{title}</h1>
        <p className="mb-6 mt-1 text-slate-600">{subtitle}</p>
        {children}
      </div>
    </div>
  );
}
