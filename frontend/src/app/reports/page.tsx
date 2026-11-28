"use client";
import { useCallback, useEffect, useState, type FormEvent } from "react";
import { api } from "@/lib/api";
import { useRequireAuth } from "@/lib/auth-context";
import type { Report } from "@/lib/types";

const TYPES = [["digital_arrest", "Digital Arrest"], ["phishing_upi_scam", "Phishing / UPI scam"], ["fake_customer_care", "Fake customer care"],
  ["malicious_apk", "Malicious APK"], ["job_task_fraud", "Job / task fraud"], ["sim_swap", "SIM swap"], ["other", "Other"]];
const STATUS_STYLE = { pending: "bg-orange-100 text-amber-600", approved: "bg-emerald-100 text-emerald-600", rejected: "bg-red-100 text-red-600" } as const;

export default function Reports() {
  const { user, loading } = useRequireAuth();
  const [list, setList] = useState<Report[]>([]);
  const [type, setType] = useState("digital_arrest");
  const [ident, setIdent] = useState("");
  const [desc, setDesc] = useState("");
  const [err, setErr] = useState("");
  const [ok, setOk] = useState("");

  const load = useCallback(() => { api.reports().then(setList).catch((e: Error) => setErr(e.message)); }, []);
  useEffect(() => { if (user) load(); }, [user, load]);

  async function submit(e: FormEvent) {
    e.preventDefault(); setErr(""); setOk("");
    try { await api.createReport(type, ident, desc); setIdent(""); setDesc(""); setOk("Report submitted for review. Identifiers are masked before storage."); load(); }
    catch (x) { setErr(x instanceof Error ? x.message : "Failed"); }
  }
  async function review(id: number, status: "approved" | "rejected") {
    try { await api.reviewReport(id, status, status === "approved" ? "Verified by admin." : "Insufficient evidence."); load(); }
    catch (x) { setErr(x instanceof Error ? x.message : "Failed"); }
  }
  if (loading || !user) return <p className="text-slate-600">Loading…</p>;
  return (
    <div className="grid gap-6 lg:grid-cols-[22rem,1fr]">
      <form onSubmit={submit} className="card h-fit space-y-3">
        <h1 className="text-xl font-bold text-slate-900">Report a scam</h1>
        <label className="block text-sm">Type<select className="input mt-1" value={type} onChange={(e) => setType(e.target.value)}>{TYPES.map(([v, l]) => <option key={v} value={v}>{l}</option>)}</select></label>
        <label className="block text-sm">Phone / UPI ID / URL used by scammer<input className="input mt-1" required minLength={3} value={ident} onChange={(e) => setIdent(e.target.value)} /></label>
        <label className="block text-sm">What happened?<textarea className="input mt-1 min-h-28" required minLength={10} value={desc} onChange={(e) => setDesc(e.target.value)} /></label>
        {err && <p className="text-sm text-red-600" role="alert">{err}</p>}{ok && <p className="text-sm text-emerald-600">{ok}</p>}
        <button className="btn w-full">Submit report</button>
        <p className="text-xs text-slate-600">This is community intelligence. To file an official complaint call 1930 or visit cybercrime.gov.in.</p>
      </form>
      <section className="space-y-3">
        <h2 className="text-xl font-bold text-slate-900">{user.role === "admin" ? "All reports (admin review)" : "Community reports"}</h2>
        {list.length === 0 && <p className="text-slate-600">No reports yet.</p>}
        {list.map((r) => (
          <article key={r.id} className="card">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <span className="font-semibold capitalize text-slate-900">{r.scam_type.replace(/_/g, " ")}</span>
              <span className={`rounded-full px-2 py-0.5 text-xs font-bold ${STATUS_STYLE[r.status]}`}>{r.status}</span>
            </div>
            <p className="mt-1 font-mono text-sm text-sky-600">{r.identifier_masked}</p>
            <p className="mt-1 text-sm text-slate-700">{r.description}</p>
            {r.reviewer_note && <p className="mt-1 text-xs text-slate-600">Reviewer: {r.reviewer_note}</p>}
            {user.role === "admin" && r.status === "pending" && (
              <div className="mt-3 flex gap-2"><button className="btn" onClick={() => review(r.id, "approved")}>Approve</button><button className="btn-ghost" onClick={() => review(r.id, "rejected")}>Reject</button></div>)}
          </article>))}
      </section>
    </div>
  );
}
