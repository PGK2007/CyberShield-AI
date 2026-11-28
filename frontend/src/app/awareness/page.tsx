"use client";
import { useState } from "react";
import {
  ArrowRight, BookOpen, CheckCircle2, ChevronDown, ChevronUp, FileText, Headset, LockKeyhole, Phone, QrCode,
  ShieldAlert, SmartphoneNfc, Sparkles, Video, XCircle, type LucideIcon,
} from "lucide-react";

interface Module { t: string; tag: string; tagColor: string; sum: string; ref: string; icon: LucideIcon; pts: string[] }

const MODULES: Module[] = [
  { t: "Digital Arrest Deconstruction", tag: "Active Priority", tagColor: "bg-red-600", icon: Video, ref: "Authority impersonation",
    sum: "Skype/WhatsApp video extortion with fake police stations, cloned IDs and forged warrants.",
    pts: ["No agency (CBI, ED, Police, NCB) arrests anyone over a video call.", "Scammers use fear and isolation (“do not tell your family”).", "Never transfer money to a “safe” or “verification” account.", "Hang up, then call 1930 or report at cybercrime.gov.in."] },
  { t: "The UPI PIN Myth", tag: "Core Rule", tagColor: "bg-sky-700", icon: QrCode, ref: "Refund trap",
    sum: "Perpetrators claim “scan this QR / enter your PIN to receive” a refund. You never need a PIN to receive money.",
    pts: ["A UPI PIN is only for SENDING money.", "An unexpected collect request is a payment demand, not a refund.", "Decline unknown collect requests and block the sender.", "Real refunds credit automatically."] },
  { t: "Wedding & Challan APKs", tag: "Trending Trojan", tagColor: "bg-orange-600", icon: FileText, ref: "Malware sideloading",
    sum: "Compressed .apk files disguised as wedding invites, PM Kisan or pending e-challans.",
    pts: ["Such APKs ask for SMS, Accessibility and overlay permissions to steal OTPs.", "Install apps only from Google Play or your bank's official app.", "Never allow “install unknown apps” for WhatsApp or browsers.", "Scan suspicious files with our APK inspector: it never runs them."] },
  { t: "Fake Search Care Numbers", tag: "Search Ad Hijack", tagColor: "bg-teal-700", icon: Headset, ref: "Fake customer care",
    sum: "Sponsored search ads and map listings carry scammer-planted “customer care” numbers.",
    pts: ["Use the number printed on your card or inside the official app.", "Real support never asks you to install AnyDesk/TeamViewer.", "Banks never ask for PIN, CVV or OTP on a call.", "Report fake listings at cybercrime.gov.in."] },
  { t: "SIM Swap & eSIM Porting", tag: "Network Vector", tagColor: "bg-slate-700", icon: SmartphoneNfc, ref: "Identity takeover",
    sum: "Coercing citizens into sharing SIM-replacement or eSIM activation codes so scammers receive bank OTPs.",
    pts: ["Sudden loss of mobile signal can mean your number was ported.", "Call your operator from another phone and your bank to freeze transactions.", "Never share SIM or eSIM activation codes.", "Be careful with Aadhaar copies."] },
  { t: "YouTube Like / Task Scams", tag: "Telegram Group", tagColor: "bg-red-600", icon: Sparkles, ref: "Task fraud",
    sum: "Small early payouts for liking videos grow into mandatory, ever-larger “deposits”.",
    pts: ["Genuine employers never charge registration or task deposits.", "Early payouts are bait to build trust.", "Leave the Telegram group and stop paying.", "Report to 1930 straight away."] },
];

interface Q { sms?: string; from?: string; q: string; o: string[]; a: number; e: string; trap?: string }
const QUIZ: Q[] = [
  { from: "+91 98765 43210", sms: "[URGENT ADVISORY] Dear Consumer, your electricity power supply will be disconnected tonight at 9:30 PM due to non-update of prior bill payment. Immediately call our Senior Disconnection Officer Mr. Sharma at 9876543210 to instantly verify and avoid residential disconnection.",
    q: "What is the accurate course of action?", o: ["Call Officer Sharma immediately on the mobile number to resolve the issue before power cuts.", "SCAM! Electricity boards never send 10-digit personal mobile numbers for disconnection notices.", "Forward the urgent message to your apartment society WhatsApp group to warn neighbours."], a: 1,
    e: "Utilities use registered alphanumeric sender IDs, not personal mobile numbers. The 9:30 PM deadline is a rush trap that switches off careful thinking.", trap: "Psychological exploitation (the rush trap): artificial deadlines push victims into fear-based panic." },
  { from: "Unknown caller (Skype)", sms: "This is CBI. A FedEx parcel in your name contains MDMA. You are under digital arrest. Stay on this video call and do not tell your family.",
    q: "What should you do?", o: ["Stay on the call and cooperate fully.", "Hang up and call 1930.", "Transfer money to the “verification account” to prove innocence."], a: 1,
    e: "Digital arrest does not exist in Indian law. Disconnect and report to 1930 / cybercrime.gov.in.", trap: "Isolation plus authority plus payment demand is the classic digital-arrest script." },
  { from: "PhonePe-style request", sms: "You have a refund of Rs 5,000 pending. Approve the collect request and enter your UPI PIN to receive the money.",
    q: "How do you handle this?", o: ["Enter your UPI PIN to receive it.", "Decline it. A PIN is never needed to receive money.", "Approve it quickly before it expires."], a: 1,
    e: "Collect requests pull money OUT of your account.", trap: "“Receive” language disguises a payment demand." },
  { from: "WhatsApp group", sms: "PM_Kisan_Yojana.apk: Download now to claim your Rs 4,000 installment before the last date.",
    q: "Safest action?", o: ["Install it; the group looks trusted.", "Install it only on a spare phone.", "Do not install. Use only official apps from the Play Store."], a: 2,
    e: "Sideloaded APKs requesting SMS and Accessibility permissions are a common banking-trojan route." },
  { from: "HDFCBK", sms: "839201 is your OTP for transaction of Rs 450 at Swiggy. Do not share this OTP with anyone. HDFC Bank never asks for your OTP.",
    q: "Which statement is correct?", o: ["This is a scam, because it contains an OTP.", "This looks genuine: it warns you not to share and has no links or urgency.", "Reply with the OTP to cancel the transaction."], a: 1,
    e: "Genuine alerts tell you NOT to share the code and do not push you to click links." },
  { from: "Mobile network", sms: "Your phone suddenly lost signal, then you receive bank SMS about transactions you did not make.",
    q: "What does this suggest?", o: ["A SIM swap: contact your operator and bank immediately.", "A harmless network outage.", "A low battery issue."], a: 0,
    e: "Act fast: ask your bank to block transactions and ask the operator about any SIM replacement." },
];

export default function Awareness() {
  const [i, setI] = useState(0);
  const [picked, setPicked] = useState<number | null>(null);
  const [score, setScore] = useState(0);
  const [done, setDone] = useState(false);
  const [open, setOpen] = useState<number | null>(null);
  const q = QUIZ[i];

  const choose = (n: number) => { if (picked === null) { setPicked(n); if (n === q.a) setScore((s) => s + 1); } };
  const next = () => { if (i + 1 >= QUIZ.length) setDone(true); else { setI(i + 1); setPicked(null); } };
  const restart = () => { setI(0); setPicked(null); setScore(0); setDone(false); };

  return (
    <div className="-mx-4 -mt-8 space-y-8">
      <section className="bg-sky-50/70 px-4 py-6">
        <div className="mx-auto flex max-w-7xl flex-col gap-4 lg:flex-row lg:items-center lg:justify-between">
          <div>
            <span className="pill border-sky-200 bg-white text-sky-600">Cyber Awareness Centre</span>
            <h1 className="mt-2 text-3xl font-bold tracking-tight text-slate-900">Scam Defense Academy</h1>
            <p className="text-slate-700">Practical, India-specific scam hygiene drills for citizens and senior defenders.</p>
          </div>
          <div className="flex flex-wrap gap-3">
            {[{ i: BookOpen, v: String(MODULES.length), l: "Playbooks" }, { i: ShieldAlert, v: String(QUIZ.length), l: "Triage drills" }, { i: Phone, v: "1930", l: "Cyber Crime helpline" }].map(({ i: Icon, v, l }) => (
              <div key={l} className="flex items-center gap-3 rounded-lg bg-white px-4 py-2 shadow-card"><Icon className="h-6 w-6 text-sky-600" aria-hidden /><div><div className="font-display text-xl font-bold text-slate-900">{v}</div><div className="text-xs text-slate-600">{l}</div></div></div>))}
          </div>
        </div>
      </section>

      <div className="mx-auto grid max-w-7xl gap-6 px-4 lg:grid-cols-[minmax(0,5fr),minmax(0,6fr)]">
        <section aria-live="polite" className="space-y-4">
          <div className="card flex items-center justify-between !p-4">
            <div className="flex items-center gap-3"><span className="flex h-10 w-10 items-center justify-center rounded-full bg-sky-100 font-display font-bold text-sky-600">{done ? QUIZ.length : i + 1}/{QUIZ.length}</span>
              <div><div className="font-display font-semibold text-slate-900">Spot the Scam challenge</div><div className="text-sm text-slate-600">Real-world triage scenarios</div></div></div>
            <span className="pill border-emerald-200 bg-emerald-50 text-emerald-800">Score {score}</span>
          </div>
          {done ? (
            <div className="card space-y-3 text-center">
              <p className="font-display text-5xl font-bold text-sky-600">{score} / {QUIZ.length}</p>
              <p className="text-slate-700">{score === QUIZ.length ? "Perfect. You are scam-ready." : score >= 4 ? "Good awareness. Review the playbooks you missed." : "Read the playbooks on the right, then try again."}</p>
              <button className="btn" onClick={restart}>Retake challenge</button>
            </div>
          ) : (
            <div className="card space-y-4">
              <div className="flex items-center justify-between"><span className="pill border-sky-200 bg-sky-50 text-sky-800">Live Threat Intercept</span>
                <span className="flex items-center gap-1 text-xs text-slate-600"><LockKeyhole className="h-3.5 w-3.5" aria-hidden />Simulated, sandboxed</span></div>
              {q.sms && <div className="rounded-lg bg-slate-100 p-3">
                <div className="mb-2 flex items-center justify-between text-sm"><span className="font-semibold text-slate-900">{q.from}</span><span className="pill border-slate-200 bg-white text-slate-600">SMS</span></div>
                <p className="rounded-lg bg-sky-100/70 p-3 text-slate-900">{q.sms}</p></div>}
              <h2 className="text-lg font-semibold text-slate-900">Tactical choice: {q.q}</h2>
              <div className="space-y-2">
                {q.o.map((opt, n) => {
                  const st = picked === null ? "border-slate-200 bg-sky-50/60 hover:border-sky-600" : n === q.a ? "border-emerald-500 bg-emerald-50" : n === picked ? "border-red-500 bg-red-50" : "border-slate-200 bg-white opacity-70";
                  return (
                    <button key={opt} onClick={() => choose(n)} disabled={picked !== null} className={`flex w-full items-center gap-3 rounded-lg border-[1.5px] px-4 py-3 text-left text-slate-900 ${st}`}>
                      <span className="flex h-7 w-7 shrink-0 items-center justify-center rounded-full border border-slate-200 bg-white text-sm font-semibold">{"ABC"[n]}</span>
                      <span className="flex-1">{opt}</span>
                      {picked !== null && n === q.a && <CheckCircle2 className="h-5 w-5 text-emerald-600" aria-label="Correct" />}
                      {picked === n && n !== q.a && <XCircle className="h-5 w-5 text-red-600" aria-label="Wrong" />}
                    </button>);
                })}
              </div>
              {picked !== null && (
                <div className="rounded-lg border border-emerald-200 bg-emerald-50 p-4 text-slate-900">
                  <p className="mb-1 font-display font-semibold text-emerald-800">{picked === q.a ? "Correct. " : "Not quite. "}Tactical intelligence</p>
                  <p className="text-sm">{q.e}</p>
                  {q.trap && <p className="mt-2 text-sm text-slate-700"><b>Pattern: </b>{q.trap}</p>}
                  <div className="mt-3 flex justify-end"><button className="btn" onClick={next}>{i + 1 >= QUIZ.length ? "See score" : "Next scenario"} <ArrowRight className="h-4 w-4" aria-hidden /></button></div>
                </div>)}
            </div>)}
        </section>

        <section>
          <div className="mb-3"><h2 className="text-2xl font-bold text-slate-900">Threat Playbooks</h2><p className="text-sm text-slate-700">Six Indian cyber-fraud tactics and how to respond</p></div>
          <div className="grid gap-4 sm:grid-cols-2">
            {MODULES.map((m, idx) => {
              const Icon = m.icon; const isOpen = open === idx;
              return (
                <article key={m.t} className="card flex flex-col !p-0 overflow-hidden">
                  <div className="relative flex h-28 items-center justify-center bg-gradient-to-br from-sky-50 to-slate-100">
                    <span className={`absolute left-3 top-3 rounded px-2 py-0.5 text-xs font-semibold text-slate-900 ${m.tagColor}`}>{m.tag}</span>
                    <Icon className="h-12 w-12 text-sky-600" aria-hidden />
                  </div>
                  <div className="flex flex-1 flex-col gap-2 p-4">
                    <h3 className="text-lg font-semibold text-slate-900">{idx + 1}. {m.t}</h3>
                    <p className="text-sm text-slate-700">{m.sum}</p>
                    {isOpen && <ul className="list-disc space-y-1 pl-5 text-sm text-slate-800">{m.pts.map((p) => <li key={p}>{p}</li>)}</ul>}
                    <div className="mt-auto flex items-center justify-between pt-2">
                      <span className="rounded bg-slate-100 px-2 py-1 font-mono text-xs text-slate-700">{m.ref}</span>
                      <button className="flex items-center gap-1 text-sm font-semibold text-sky-600" onClick={() => setOpen(isOpen ? null : idx)} aria-expanded={isOpen}>
                        Field Guide {isOpen ? <ChevronUp className="h-4 w-4" aria-hidden /> : <ChevronDown className="h-4 w-4" aria-hidden />}</button>
                    </div>
                  </div>
                </article>);
            })}
          </div>
        </section>
      </div>

      <section className="mx-auto max-w-7xl px-4 pb-4">
        <div className="flex flex-col gap-5 rounded-xl border border-red-100 bg-red-50/60 p-6 lg:flex-row lg:items-center">
          <span className="flex h-14 w-14 shrink-0 items-center justify-center rounded-lg bg-red-600 text-slate-900"><ShieldAlert className="h-8 w-8" aria-hidden /></span>
          <div className="flex-1">
            <span className="pill border-red-200 bg-white text-red-800">The Golden Hour</span>
            <h2 className="mt-1 text-2xl font-bold text-slate-900">Lost money to a scam? Act within the first hour.</h2>
            <p className="text-slate-700">Report on <b>1930</b> or at <b>cybercrime.gov.in</b> as quickly as possible and inform your bank. Early reporting gives the best chance of stopping the transfer.</p>
          </div>
          <div className="flex flex-wrap gap-3">
            <a href="tel:1930" className="btn-danger"><Phone className="h-5 w-5" aria-hidden /> Dial 1930</a>
            <a href="https://cybercrime.gov.in" target="_blank" rel="noopener noreferrer" className="btn-ghost"><FileText className="h-5 w-5" aria-hidden /> Report at cybercrime.gov.in</a>
          </div>
        </div>
      </section>
    </div>
  );
}
