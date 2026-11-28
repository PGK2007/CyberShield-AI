"use client";
import Link from "next/link";
import { useCallback, useEffect, useRef, useState } from "react";
import { CheckCircle2, PhoneCall, PhoneOff, RotateCcw, ShieldAlert, XCircle } from "lucide-react";

type Choice = { text: string; next: string; panic: number; good: boolean; tip: string };
type End = { kind: "win" | "lose"; title: string; body: string; score: number };
type Node = { lines: string[]; choices?: Choice[]; end?: End };
type Msg = { from: "them" | "you" | "sys"; text: string };

const NODES: Record<string, Node> = {
  n0: {
    lines: [
      "Hello. I am Inspector Rajesh Sharma, CBI Cyber Division, Delhi.",
      "A parcel booked in your name from Mumbai to Taiwan was seized. It contains 5 passports, 140g of MDMA and your Aadhaar card.",
      "A case under the NDPS Act is registered against you.",
    ],
    choices: [
      { text: "Oh my God, what should I do?", next: "n1", panic: 25, good: false, tip: "Panic is the scammer's goal. Real agencies never phone you to 'settle' a case." },
      { text: "Can you send me your officer ID?", next: "n1b", panic: 10, good: false, tip: "Fake IDs are easy to make. Verify through official channels, never through what the caller sends." },
      { text: "I'm hanging up and calling 1930.", next: "win1", panic: 0, good: true, tip: "Perfect reflex: no agency arrests or investigates people over a phone call." },
    ],
  },
  n1: {
    lines: [
      "Listen carefully. You are now under DIGITAL ARREST.",
      "Do NOT disconnect this call. Do NOT tell your family. This is a secret investigation.",
      "Join this Skype video call immediately or a warrant will be issued in 30 minutes.",
    ],
    choices: [
      { text: "Join the video call", next: "n2", panic: 30, good: false, tip: "Video surveillance plus secrecy is how scammers isolate victims. 'Digital arrest' does not exist in Indian law." },
      { text: "This sounds fake. I'll verify at my local police station.", next: "win2", panic: 0, good: true, tip: "Correct. Verify in person or via official numbers, away from the caller." },
    ],
  },
  n1b: {
    lines: [
      "Here is my ID: CBI/DL/2291. Satisfied? Time is running out.",
      "You are under DIGITAL ARREST. Do not disconnect. Do not tell anyone, even your family.",
    ],
    choices: [
      { text: "Okay, I'll join the video call", next: "n2", panic: 30, good: false, tip: "A shown ID proves nothing. The demand for secrecy is the biggest red flag." },
      { text: "A real officer won't mind me verifying. Goodbye.", next: "win2", panic: 0, good: true, tip: "Correct. Genuine officers never forbid you from talking to family or checking." },
    ],
  },
  n2: {
    lines: [
      "(Video call) A man in a uniform sits in front of a fake CBI logo.",
      "Your accounts are under investigation. To prove your innocence, transfer your savings to the RBI 'Safe Verification Account'. It will be refunded after clearance.",
      "Amount: Rs 4,80,000. Do it now. Do not hang up.",
    ],
    choices: [
      { text: "Transfer the money", next: "lose_paid", panic: 40, good: false, tip: "No agency ever asks you to move money to a 'safe' account." },
      { text: "Share my bank details and OTP so they can verify", next: "lose_info", panic: 40, good: false, tip: "Never share OTP, PIN or account details with anyone on a call." },
      { text: "This is a scam. Ending the call and dialling 1930.", next: "win3", panic: 0, good: true, tip: "Right call, even at the last second." },
    ],
  },
  win1: { lines: ["(You hung up. Call ended.)"], end: { kind: "win", title: "Perfect reflex", body: "You cut the call at the very first red flag. This is exactly what 1930 recommends.", score: 100 } },
  win2: { lines: ["(You refused. Call ended.)"], end: { kind: "win", title: "Smart move", body: "You resisted the pressure and chose to verify independently. Scammers hate that.", score: 85 } },
  win3: { lines: ["(You hung up at the final demand. Call ended.)"], end: { kind: "win", title: "Saved at the last second", body: "You nearly walked into the trap but stopped before paying. Next time, hang up sooner.", score: 65 } },
  lose_paid: { lines: ["(Transfer complete. The caller disconnects.)"], end: { kind: "lose", title: "You lost Rs 4,80,000 (simulated)", body: "In real life: call 1930 immediately. Reporting within the first hour gives the best chance of freezing the money.", score: 10 } },
  lose_info: { lines: ["(Details received. Your account is drained within minutes.)"], end: { kind: "lose", title: "Account compromised (simulated)", body: "In real life: call your bank and 1930 at once to block cards, UPI and net banking.", score: 5 } },
};

const FLAGS = [
  "Unexpected call from an 'officer' about a parcel, SIM or case",
  "'Digital arrest', 'stay on video call' or 'do not tell family'",
  "Countdown threats: warrant in 30 minutes",
  "Request to move money to a 'safe' or 'verification' account",
  "Asking for OTP, PIN or bank details",
];

function mmss(s: number) { return `${String(Math.floor(s / 60)).padStart(2, "0")}:${String(s % 60).padStart(2, "0")}`; }

export default function Simulator() {
  const [started, setStarted] = useState(false);
  const [nodeId, setNodeId] = useState("n0");
  const [msgs, setMsgs] = useState<Msg[]>([]);
  const [typing, setTyping] = useState(false);
  const [panic, setPanic] = useState(0);
  const [tips, setTips] = useState<{ text: string; good: boolean }[]>([]);
  const [secs, setSecs] = useState(1800);
  const timers = useRef<ReturnType<typeof setTimeout>[]>([]);
  const endRef = useRef<HTMLDivElement>(null);
  const node = NODES[nodeId];
  const ended = !!node.end && !typing;

  const clearTimers = () => { timers.current.forEach(clearTimeout); timers.current = []; };

  const play = useCallback((id: string) => {
    const n = NODES[id];
    setNodeId(id);
    setTyping(true);
    n.lines.forEach((t, i) => {
      timers.current.push(setTimeout(() => {
        setMsgs((m) => [...m, { from: n.end ? "sys" : "them", text: t }]);
        if (i === n.lines.length - 1) setTyping(false);
      }, 900 + i * 1100));
    });
  }, []);

  function start() {
    clearTimers(); setMsgs([]); setPanic(0); setTips([]); setSecs(1800); setStarted(true); play("n0");
  }
  function choose(c: Choice) {
    setMsgs((m) => [...m, { from: "you", text: c.text }]);
    setPanic((p) => Math.min(100, p + c.panic));
    setTips((t) => [...t, { text: c.tip, good: c.good }]);
    play(c.next);
  }

  useEffect(() => () => clearTimers(), []);
  useEffect(() => {
    if (!started || node.end) return;
    const id = setInterval(() => setSecs((s) => Math.max(0, s - 1)), 1000);
    return () => clearInterval(id);
  }, [started, node.end]);
  useEffect(() => { endRef.current?.scrollIntoView({ behavior: "smooth", block: "nearest" }); }, [msgs, typing]);

  const panicColor = panic < 34 ? "bg-emerald-500" : panic < 67 ? "bg-amber-500" : "bg-red-600";

  if (!started) {
    return (
      <div className="mx-auto max-w-xl text-center">
        <div className="relative mx-auto mb-6 h-20 w-20">
          <span className="anim-ring absolute inset-0 rounded-full bg-red-300/60" />
          <div className="anim-float relative flex h-20 w-20 items-center justify-center rounded-full bg-red-600 text-white shadow-lg"><PhoneCall className="h-9 w-9" aria-hidden /></div>
        </div>
        <h1 className="font-display text-3xl font-bold text-slate-900">Digital Arrest Survival Simulator</h1>
        <p className="mx-auto mt-3 max-w-md text-slate-600">A fake &quot;CBI officer&quot; is about to call you. Can you survive the pressure without losing money? Every choice is scored, and you learn the red flags as you go.</p>
        <button className="btn mt-6 bg-red-600 px-8 py-3 text-base hover:bg-red-700" onClick={start}><PhoneCall className="h-5 w-5" aria-hidden /> Answer the call</button>
        <p className="mt-3 text-xs text-slate-500">Safe, educational simulation. Nothing real is happening.</p>
      </div>
    );
  }

  return (
    <div className="mx-auto grid max-w-4xl gap-5 md:grid-cols-[1fr,16rem]">
      <div className="card overflow-hidden p-0">
        <div className="flex items-center justify-between bg-slate-900 px-4 py-3 text-white">
          <div><p className="text-sm font-semibold">Unknown caller, +91 98••• ••210</p><p className="text-xs text-red-300">&quot;CBI Official&quot;</p></div>
          <span className="rounded-full bg-red-600 px-3 py-1 font-mono text-xs">WARRANT IN {mmss(secs)}</span>
        </div>
        <div className="h-96 space-y-3 overflow-y-auto bg-slate-50 p-4" aria-live="polite">
          {msgs.map((m, i) => (
            <div key={i} className={`anim-fade flex ${m.from === "you" ? "justify-end" : "justify-start"}`}>
              <p className={`max-w-[85%] rounded-2xl px-3 py-2 text-sm ${m.from === "you" ? "bg-sky-600 text-white" : m.from === "sys" ? "mx-auto bg-slate-200 text-slate-700" : "border border-red-200 bg-white text-slate-900"}`}>{m.text}</p>
            </div>))}
          {typing && <p className="w-16 rounded-2xl border border-red-200 bg-white px-3 py-2 text-slate-500"><span className="animate-pulse">•••</span></p>}
          <div ref={endRef} />
        </div>
        {!typing && node.choices && (
          <div className="space-y-2 border-t border-slate-200 bg-white p-3">
            <p className="text-xs font-semibold uppercase tracking-wide text-slate-500">What do you say?</p>
            {node.choices.map((c) => (
              <button key={c.text} onClick={() => choose(c)} className="w-full rounded-lg border-[1.5px] border-slate-200 bg-white px-3 py-2.5 text-left text-sm text-slate-900 transition hover:border-sky-600 hover:bg-sky-50">{c.text}</button>))}
          </div>)}
      </div>

      <aside className="space-y-4">
        <div className="card">
          <p className="text-xs font-semibold uppercase tracking-wide text-slate-500">Panic meter</p>
          <div className="mt-2 h-3 overflow-hidden rounded-full bg-slate-200"><div className={`h-3 rounded-full transition-all duration-700 ${panicColor}`} style={{ width: `${panic}%` }} /></div>
          <p className="mt-1 text-xs text-slate-600">{panic < 34 ? "Calm. Keep it that way." : panic < 67 ? "Pressure rising." : "Danger: scammer is in control."}</p>
        </div>
        <div className="card text-sm">
          <p className="mb-2 flex items-center gap-1.5 font-semibold text-slate-900"><ShieldAlert className="h-4 w-4 text-red-600" aria-hidden /> Red flags</p>
          <ul className="list-disc space-y-1 pl-4 text-slate-700">{FLAGS.map((f) => <li key={f}>{f}</li>)}</ul>
        </div>
      </aside>

      {ended && node.end && (
        <div className="card md:col-span-2" style={{ borderLeft: `4px solid ${node.end.kind === "win" ? "#059669" : "#dc2626"}` }}>
          <div className="flex flex-wrap items-center justify-between gap-3">
            <div>
              <p className="flex items-center gap-2 font-display text-2xl font-bold text-slate-900">
                {node.end.kind === "win" ? <PhoneOff className="h-6 w-6 text-emerald-600" aria-hidden /> : <XCircle className="h-6 w-6 text-red-600" aria-hidden />}{node.end.title}</p>
              <p className="mt-1 text-slate-700">{node.end.body}</p>
            </div>
            <div className="text-center"><p className="font-display text-4xl font-bold text-sky-700">{node.end.score}</p><p className="text-xs text-slate-500">scam-proof score</p></div>
          </div>
          <ul className="mt-4 space-y-1.5 text-sm">
            {tips.map((t, i) => <li key={i} className="flex gap-2 text-slate-800">{t.good ? <CheckCircle2 className="mt-0.5 h-4 w-4 shrink-0 text-emerald-600" aria-hidden /> : <XCircle className="mt-0.5 h-4 w-4 shrink-0 text-red-600" aria-hidden />}{t.text}</li>)}
          </ul>
          <div className="mt-4 flex flex-wrap gap-2">
            <button className="btn" onClick={start}><RotateCcw className="h-4 w-4" aria-hidden /> Try again</button>
            <Link href="/scanner/message" className="btn-ghost">Scan a real message</Link>
            <a href="tel:1930" className="btn-ghost">Call 1930</a>
          </div>
        </div>)}
    </div>
  );
}
