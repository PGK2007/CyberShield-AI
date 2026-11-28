"use client";
import { useEffect, useState } from "react";
import Link from "next/link";
import { Bar, BarChart, CartesianGrid, Cell, Legend, Line, LineChart, Pie, PieChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { LEVEL_COLOR } from "@/components/RiskGauge";
import { api } from "@/lib/api";
import { useRequireAuth } from "@/lib/auth-context";
import type { DashboardStats } from "@/lib/types";

const PALETTE = ["#0284c7", "#dc2626", "#F59E0B", "#10B981", "#A78BFA", "#F97316"];

function Kpi({ label, value, color }: { label: string; value: string | number; color?: string }) {
  return <div className="card"><p className="text-xs uppercase tracking-wide text-slate-600">{label}</p><p className="mt-1 text-3xl font-bold" style={{ color }}>{value}</p></div>;
}

export default function Dashboard() {
  const { user, loading } = useRequireAuth();
  const [s, setS] = useState<DashboardStats | null>(null);
  const [err, setErr] = useState("");
  useEffect(() => { if (user) api.stats().then(setS).catch((e: Error) => setErr(e.message)); }, [user]);

  if (loading || !user) return <p className="text-slate-600">Loading…</p>;
  if (err) return <p className="text-red-600" role="alert">{err}</p>;
  if (!s) return <p className="text-slate-600">Loading dashboard…</p>;
  const cats = Object.entries(s.category_breakdown).map(([name, value]) => ({ name: name.replace(/_/g, " "), value }));
  const m = s.model_metrics;
  return (
    <div className="space-y-6">
      <h1 className="text-2xl font-bold text-slate-900">Dashboard</h1>
      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
        <Kpi label="Total scans" value={s.total_scans} />
        <Kpi label="Critical" value={s.critical_count} color={LEVEL_COLOR.Critical} />
        <Kpi label="High" value={s.high_count} color={LEVEL_COLOR.High} />
        <Kpi label="Model accuracy (held-out)" value={m.accuracy !== undefined ? `${(m.accuracy * 100).toFixed(1)}%` : "n/a"} color="#0284c7" />
      </div>
      <div className="grid gap-4 lg:grid-cols-2">
        <div className="card">
          <h2 className="mb-3 font-semibold text-slate-900">7-day scan trend</h2>
          <div className="h-64"><ResponsiveContainer>
            <LineChart data={s.trend_7d}><CartesianGrid stroke="#e2e8f0" /><XAxis dataKey="date" tickFormatter={(d: string) => d.slice(5)} stroke="#475569" /><YAxis allowDecimals={false} stroke="#475569" />
              <Tooltip contentStyle={{ background: "#ffffff", border: "1px solid #e2e8f0", borderRadius: 8 }} /><Legend />
              <Line type="monotone" dataKey="total" name="All scans" stroke="#0284c7" strokeWidth={2} />
              <Line type="monotone" dataKey="high_risk" name="High/Critical" stroke="#dc2626" strokeWidth={2} /></LineChart>
          </ResponsiveContainer></div>
        </div>
        <div className="card">
          <h2 className="mb-3 font-semibold text-slate-900">Category breakdown</h2>
          <div className="h-64">{cats.length === 0 ? <p className="text-slate-600">No scans yet.</p> : <ResponsiveContainer>
            <PieChart><Pie data={cats} dataKey="value" nameKey="name" outerRadius={90} label>{cats.map((_, i) => <Cell key={i} fill={PALETTE[i % PALETTE.length]} />)}</Pie>
              <Tooltip contentStyle={{ background: "#ffffff", border: "1px solid #e2e8f0", borderRadius: 8 }} /><Legend /></PieChart>
          </ResponsiveContainer>}</div>
        </div>
      </div>
      <div className="grid gap-4 lg:grid-cols-2">
        <div className="card">
          <h2 className="mb-3 font-semibold text-slate-900">Scans by type</h2>
          <div className="h-48"><ResponsiveContainer>
            <BarChart data={Object.entries(s.type_breakdown).map(([name, value]) => ({ name, value }))}><CartesianGrid stroke="#e2e8f0" /><XAxis dataKey="name" stroke="#475569" /><YAxis allowDecimals={false} stroke="#475569" />
              <Tooltip contentStyle={{ background: "#ffffff", border: "1px solid #e2e8f0", borderRadius: 8 }} /><Bar dataKey="value" fill="#0284c7" /></BarChart>
          </ResponsiveContainer></div>
        </div>
        <div className="card">
          <h2 className="mb-3 font-semibold text-slate-900">Recent scans</h2>
          {s.recent_scans.length === 0 ? <p className="text-slate-600">Nothing yet. Try the <Link href="/scanner/message" className="text-sky-600">message scanner</Link>.</p> :
            <ul className="divide-y divide-slate-200">{s.recent_scans.map((r) => (
              <li key={r.id} className="flex items-center justify-between gap-3 py-2 text-sm">
                <span className="truncate text-slate-700"><b className="mr-2 uppercase text-slate-600">{r.scan_type}</b>{r.input_preview}</span>
                <span className="shrink-0 rounded-full px-2 py-0.5 text-xs font-bold text-slate-900" style={{ background: LEVEL_COLOR[r.risk_level] }}>{r.risk_score} {r.risk_level}</span>
              </li>))}</ul>}
        </div>
      </div>
      <div className="card text-sm text-slate-600">
        <h2 className="mb-2 font-semibold text-slate-900">Live ML model metrics (from artifacts/metrics.json)</h2>
        <p>Precision {m.precision_macro} · Recall {m.recall_macro} · F1 {m.f1_macro} · dataset size {m.dataset_size}</p>
        {m.note && <p className="mt-1 text-xs text-slate-600">{m.note}</p>}
      </div>
    </div>
  );
}
