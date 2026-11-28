"use client";
import { useEffect, useState, type FormEvent } from "react";
import { Activity, Link2, Radar, Search, Siren, TrendingUp } from "lucide-react";
import { api } from "@/lib/api";
import type { Campaign, LookupResult, RadarData } from "@/lib/types";

const VERDICT = {
  Known: "border-red-600 bg-red-50 text-red-800",
  Reported: "border-orange-500 bg-orange-50 text-orange-800",
  Unknown: "border-slate-300 bg-slate-50 text-slate-700",
} as const;

function ago(iso: string) {
  const h = Math.max(0, Math.round((Date.now() - new Date(iso).getTime()) / 3600000));
  return h < 1 ? "just now" : h < 48 ? `${h}h ago` : `${Math.round(h / 24)}d ago`;
}

function plainName(c: { category: string; skeleton?: string; label: string }) {
  const k = (c.skeleton ?? c.label).toLowerCase();
  if (k.includes("digital arrest") || k.includes("<auth>") && k.includes("parcel")) return "Digital Arrest: fake CBI / parcel call";
  if (k.includes("electricity")) return "Fake electricity-bill disconnection";
  if (k.includes("kyc")) return "Fake bank KYC expiry";
  if (k.includes("refund") || k.includes("upi pin")) return "UPI refund trap";
  if (k.includes("lottery") || k.includes("kbc")) return "Fake lottery / KBC prize";
  if (k.includes("job") || k.includes("telegram")) return "Fake job / task scam";
  return c.category.replace(/_/g, " ").replace(/^./, (ch) => ch.toUpperCase());
}

const TYPE_LABEL: Record<string, string> = { phone: "Phone number", upi: "UPI ID", domain: "Website", apk: "APK file" };

function RepeatOffenders({ campaigns }: { campaigns: Campaign[] }) {
  const map = new Map<string, { masked: string; type: string; total: number; scams: Set<string> }>();
  campaigns.forEach((c) => c.identifiers.forEach((i) => {
    const e = map.get(i.hash) ?? { masked: i.masked, type: i.type, total: 0, scams: new Set<string>() };
    e.total += i.count; e.scams.add(plainName(c)); map.set(i.hash, e);
  }));
  const list = Array.from(map.values())
    .filter((e) => e.type !== "domain" || !/^(bit\.ly|tinyurl\.com|t\.co|cutt\.ly|rb\.gy|is\.gd)$/.test(e.masked))
    .sort((a, b) => b.scams.size - a.scams.size || b.total - a.total).slice(0, 6);
  if (!list.length) return <p className="text-sm text-slate-500">No repeat offenders yet.</p>;
  return (
    <ul className="grid gap-3 md:grid-cols-2">
      {list.map((e) => (
        <li key={e.type + e.masked} className={`rounded-xl border p-4 ${e.scams.size > 1 ? "border-red-200 bg-red-50" : "border-slate-200 bg-white"}`}>
          <p className="text-xs font-semibold uppercase tracking-wide text-slate-500">{TYPE_LABEL[e.type] ?? e.type}</p>
          <p className="font-mono text-lg font-bold text-slate-900">{e.masked}</p>
          <p className="mt-1 text-sm text-slate-800">
            {e.scams.size > 1 ? <b className="text-red-700">Behind {e.scams.size} different scams, likely the same gang. </b> : "Seen in 1 scam. "}
            Reported {e.total} time{e.total > 1 ? "s" : ""}.
          </p>
          <div className="mt-2 flex flex-wrap gap-1.5">{Array.from(e.scams).map((n) => <span key={n} className="rounded-full bg-white px-2 py-0.5 text-xs text-slate-700 ring-1 ring-slate-200">{n}</span>)}</div>
        </li>))}
    </ul>
  );
}

function Spark({ data, color }: { data: number[]; color: string }) {
  const max = Math.max(1, ...data);
  const pts = data.map((v, i) => `${(i / (data.length - 1)) * 110 + 5},${34 - (v / max) * 28}`).join(" ");
  return (
    <svg viewBox="0 0 120 40" className="h-10 w-28" role="img" aria-label={`Last 7 days: ${data.join(", ")}`}>
      <polyline points={pts} fill="none" stroke={color} strokeWidth="2.5" strokeLinecap="round" strokeLinejoin="round" />
      {data.map((v, i) => <circle key={i} cx={(i / (data.length - 1)) * 110 + 5} cy={34 - (v / max) * 28} r={i === data.length - 1 ? 3.5 : 1.8} fill={color} />)}
    </svg>
  );
}

function CampaignCard({ c }: { c: Campaign }) {
  const color = c.emerging ? "#dc2626" : "#0284c7";
  return (
    <article className={`card ${c.emerging ? "border-l-4 border-l-red-600" : ""}`}>
      <div className="flex items-start justify-between gap-3">
        <div className="min-w-0">
          <div className="mb-1 flex flex-wrap items-center gap-2">
            {c.emerging && <span className="inline-flex items-center gap-1 rounded-full bg-red-600 px-2 py-0.5 text-xs font-bold text-white"><Siren className="h-3 w-3" aria-hidden /> EMERGING</span>}
            <span className="rounded-full bg-slate-100 px-2 py-0.5 text-xs font-medium capitalize text-slate-700">{c.category.replace(/_/g, " ")}</span>
          </div>
          <h3 className="font-display text-base font-bold leading-snug text-slate-900">{plainName(c)}</h3>
        </div>
        <Spark data={c.trend} color={color} />
      </div>
      <p className="mt-2 rounded-lg bg-slate-50 p-2 text-xs text-slate-600"><span className="font-semibold text-slate-700">Typical wording: </span>{c.skeleton.replace(/<phone>/g, "[phone]").replace(/<url>/g, "[link]").replace(/<n>/g, "[number]").replace(/<amt>/g, "[amount]").replace(/<(\w+)>/g, "[$1]").slice(0, 150)}</p>
      <div className="mt-3 flex flex-wrap items-center gap-x-4 gap-y-1 text-sm text-slate-700">
        <span><b className="text-slate-900">{c.sightings}</b> sightings</span>
        <span><b className="text-slate-900">{c.sightings_48h}</b> in 48h</span>
        <span>avg risk <b className="text-slate-900">{c.avg_risk}</b></span>
        <span>last seen {ago(c.last_seen)}</span>
      </div>
      {c.identifiers.length > 0 && (
        <div className="mt-3 flex flex-wrap gap-1.5">
          {c.identifiers.map((i) => (
            <span key={i.hash} className="rounded-md border border-slate-200 bg-white px-2 py-0.5 font-mono text-xs text-slate-700" title={`${i.type}, seen ${i.count}x`}>
              <span className="mr-1 text-slate-400">{i.type}</span>{i.masked}
            </span>))}
        </div>)}
    </article>
  );
}

export default function RadarPage() {
  const [data, setData] = useState<RadarData | null>(null);
  const [err, setErr] = useState("");
  const [q, setQ] = useState("");
  const [res, setRes] = useState<LookupResult | null>(null);
  const [busy, setBusy] = useState(false);

  useEffect(() => {
    api.intelCampaigns().then(setData).catch((e: Error) => setErr(e.message));
  }, []);

  async function check(e: FormEvent) {
    e.preventDefault(); setBusy(true); setErr("");
    try { setRes(await api.intelLookup(q)); } catch (x) { setErr(x instanceof Error ? x.message : "Lookup failed"); } finally { setBusy(false); }
  }

  const st = data?.stats;
  return (
    <div className="space-y-8">
      <div>
        <p className="mb-1 inline-flex items-center gap-1.5 rounded-full bg-sky-50 px-3 py-1 text-xs font-semibold text-sky-700"><Radar className="h-3.5 w-3.5" aria-hidden /> Scam Campaign Radar</p>
        <h1 className="font-display text-3xl font-bold text-slate-900">Catch scams as campaigns, not one message at a time</h1>
        <p className="mt-1 max-w-3xl text-slate-600">Every scan and report is turned into a privacy-safe fingerprint of the scam template. Variants with different numbers, links and bank names link into one campaign, and shared phone numbers, UPI IDs and domains connect campaigns to each other.</p>
      </div>
      {err && <p className="text-red-600" role="alert">{err}</p>}

      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
        {[["Active campaigns", st?.campaigns, Activity], ["Emerging now", st?.emerging, Siren], ["Total sightings", st?.sightings, TrendingUp], ["Scammer numbers & links", st?.identifiers, Link2]].map(([label, v, Icon]) => {
          const I = Icon as typeof Activity;
          return <div key={label as string} className="card"><I className="mb-1 h-5 w-5 text-sky-600" aria-hidden /><p className="text-xs uppercase tracking-wide text-slate-600">{label as string}</p><p className="text-3xl font-bold text-slate-900">{(v as number | undefined) ?? "…"}</p></div>;
        })}
      </div>

      <form onSubmit={check} className="card">
        <h2 className="mb-1 font-display text-xl font-bold text-slate-900">Check a number, UPI ID or website</h2>
        <p className="mb-3 text-sm text-slate-600">Got a call or message? Check the caller number, UPI ID or link against everything this platform has seen, plus India-specific checks (1600xx / 140xx call series, official domains).</p>
        <div className="flex flex-col gap-3 sm:flex-row">
          <input className="input" value={q} onChange={(e) => setQ(e.target.value)} placeholder="+91 98765 43211, name@okaxis, or sbi-kyc-update.xyz" aria-label="Number, UPI ID or website" />
          <button className="btn" disabled={busy || q.trim().length < 3}><Search className="h-4 w-4" aria-hidden /> {busy ? "Checking…" : "Check"}</button>
        </div>
        <div className="mt-2 flex flex-wrap gap-2">
          {["9876543211", "refund.help@okaxis", "sbi-kyc-4821.xyz", "9000000999"].map((s) => <button type="button" key={s} className="chip" onClick={() => setQ(s)}>{s}</button>)}
        </div>
        {res && (
          <div className="anim-fade mt-4 space-y-3">
            <div className={`rounded-xl border-l-4 p-4 ${VERDICT[res.verdict.level]}`}>
              <p className="font-display text-lg font-bold">{res.verdict.level}: {res.masked}</p>
              <p className="text-sm">{res.verdict.title}{res.reports ? ` (${res.reports} citizen report${res.reports > 1 ? "s" : ""})` : ""}</p>
              {res.first_seen && <p className="text-xs opacity-80">First seen {ago(res.first_seen)}, last seen {ago(res.last_seen!)}</p>}
            </div>
            {res.campaigns.map((c) => <p key={c.id} className="rounded-lg bg-slate-50 p-3 text-sm text-slate-800"><b>Linked scam:</b> {plainName({ category: "", label: c.label })} ({c.sightings} sightings)</p>)}
            {res.rule_findings.map((f, i) => <p key={i} className={`rounded-lg p-3 text-sm ${f.level === "warn" ? "bg-amber-50 text-amber-900" : "bg-sky-50 text-sky-900"}`}>{f.level === "warn" ? "Warning: " : "Note: "}{f.text}</p>)}
            <p className="text-xs text-slate-500">{res.note}</p>
          </div>)}
      </form>

      <section>
        <h2 className="mb-3 font-display text-xl font-bold text-slate-900">Live campaigns</h2>
        <div className="grid gap-4 lg:grid-cols-2">
          {data?.campaigns.map((c) => <CampaignCard key={c.id} c={c} />)}
          {data && data.campaigns.length === 0 && <p className="text-slate-500">No campaigns yet. Scan a suspicious message to start the radar.</p>}
        </div>
      </section>

      <section>
        <h2 className="font-display text-xl font-bold text-slate-900">Repeat offenders</h2>
        <p className="mb-3 text-sm text-slate-600">Phone numbers, UPI IDs and websites that keep showing up. When one is behind several different scams, it is probably the same gang.</p>
        {data ? <RepeatOffenders campaigns={data.campaigns} /> : <p className="text-sm text-slate-500">Loading…</p>}
      </section>
    </div>
  );
}
