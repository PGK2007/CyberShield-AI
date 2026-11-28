"use client";
import { useCallback, useEffect, useState } from "react";
import { ChevronDown, ChevronUp, Trash2 } from "lucide-react";
import ResultPanel from "@/components/ResultPanel";
import { LEVEL_COLOR } from "@/components/RiskGauge";
import { api } from "@/lib/api";
import { useRequireAuth } from "@/lib/auth-context";
import type { ScanDetail, ScanSummary } from "@/lib/types";

export default function History() {
  const { user, loading } = useRequireAuth();
  const [items, setItems] = useState<ScanSummary[]>([]);
  const [open, setOpen] = useState<string | null>(null);
  const [detail, setDetail] = useState<ScanDetail | null>(null);
  const [err, setErr] = useState("");

  const load = useCallback(() => { api.history().then(setItems).catch((e: Error) => setErr(e.message)); }, []);
  useEffect(() => { if (user) load(); }, [user, load]);

  async function toggle(id: string) {
    if (open === id) { setOpen(null); setDetail(null); return; }
    setOpen(id); setDetail(null);
    try { setDetail(await api.scan(id)); } catch (e) { setErr(e instanceof Error ? e.message : "Failed"); }
  }
  async function del(id: string) {
    if (!window.confirm("Delete this scan permanently?")) return;
    try { await api.deleteScan(id); if (open === id) { setOpen(null); setDetail(null); } load(); } catch (e) { setErr(e instanceof Error ? e.message : "Failed"); }
  }
  if (loading || !user) return <p className="text-slate-600">Loading…</p>;
  return (
    <div className="space-y-4">
      <h1 className="text-2xl font-bold text-slate-900">Scan history</h1>
      {err && <p className="text-red-600" role="alert">{err}</p>}
      {items.length === 0 && <p className="text-slate-600">No saved scans yet.</p>}
      {items.map((s) => (
        <div key={s.id} className="card">
          <div className="flex items-center gap-3">
            <button className="flex flex-1 items-center gap-3 text-left" onClick={() => toggle(s.id)} aria-expanded={open === s.id}>
              <span className="rounded-full px-2 py-0.5 text-xs font-bold text-slate-900" style={{ background: LEVEL_COLOR[s.risk_level] }}>{s.risk_score} {s.risk_level}</span>
              <span className="text-xs uppercase text-slate-600">{s.scan_type}</span>
              <span className="flex-1 truncate text-sm text-slate-700">{s.input_preview}</span>
              <span className="hidden text-xs text-slate-600 md:inline">{new Date(s.created_at).toLocaleString()}</span>
              {open === s.id ? <ChevronUp className="h-4 w-4" aria-hidden /> : <ChevronDown className="h-4 w-4" aria-hidden />}
            </button>
            <button className="btn-ghost" onClick={() => del(s.id)} aria-label="Delete scan"><Trash2 className="h-4 w-4" aria-hidden /></button>
          </div>
          {open === s.id && <div className="mt-4">{detail ? <ResultPanel result={detail.result} /> : <p className="text-slate-600">Loading report…</p>}</div>}
        </div>))}
    </div>
  );
}
