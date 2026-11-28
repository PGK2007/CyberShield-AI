"use client";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { useState, type FormEvent } from "react";
import { Eye, EyeOff, KeyRound, Mail, User } from "lucide-react";
import AuthShell from "@/components/AuthShell";
import { useAuth } from "@/lib/auth-context";

export default function RegisterPage() {
  const { register } = useAuth();
  const router = useRouter();
  const [name, setName] = useState("");
  const [email, setEmail] = useState("");
  const [pw, setPw] = useState("");
  const [show, setShow] = useState(false);
  const [err, setErr] = useState("");
  const [busy, setBusy] = useState(false);
  const strength = Math.min(4, (pw.length >= 8 ? 1 : 0) + (/[A-Z]/.test(pw) ? 1 : 0) + (/\d/.test(pw) ? 1 : 0) + (/[^A-Za-z0-9]/.test(pw) ? 1 : 0));
  const colors = ["bg-slate-200", "bg-red-500", "bg-amber-500", "bg-sky-500", "bg-emerald-500"];

  async function submit(e: FormEvent) {
    e.preventDefault(); setBusy(true); setErr("");
    try { await register(email, pw, name); router.push("/dashboard"); }
    catch (x) { setErr(x instanceof Error ? x.message : "Registration failed"); }
    finally { setBusy(false); }
  }
  return (
    <AuthShell title="Create your account" subtitle="Free. Save scans, track threats, report scams.">
      <form onSubmit={submit} className="space-y-4">
        <label className="block text-sm font-medium text-slate-700">Name
          <div className="relative mt-1"><User className="absolute left-3 top-3.5 h-4 w-4 text-slate-400" aria-hidden />
            <input className="input pl-9" value={name} onChange={(e) => setName(e.target.value)} placeholder="Your name" /></div></label>
        <label className="block text-sm font-medium text-slate-700">Email
          <div className="relative mt-1"><Mail className="absolute left-3 top-3.5 h-4 w-4 text-slate-400" aria-hidden />
            <input className="input pl-9" type="email" required value={email} onChange={(e) => setEmail(e.target.value)} placeholder="you@example.com" /></div></label>
        <label className="block text-sm font-medium text-slate-700">Password (min 8 characters)
          <div className="relative mt-1"><KeyRound className="absolute left-3 top-3.5 h-4 w-4 text-slate-400" aria-hidden />
            <input className="input px-9" type={show ? "text" : "password"} minLength={8} required value={pw} onChange={(e) => setPw(e.target.value)} />
            <button type="button" onClick={() => setShow(!show)} className="absolute right-2 top-2 rounded p-1.5 text-slate-500 hover:text-sky-700" aria-label={show ? "Hide password" : "Show password"}>
              {show ? <EyeOff className="h-4 w-4" /> : <Eye className="h-4 w-4" />}</button></div>
          <div className="mt-2 flex gap-1" aria-hidden>{[1, 2, 3, 4].map((n) => <span key={n} className={`h-1.5 flex-1 rounded-full transition-colors ${n <= strength ? colors[strength] : "bg-slate-200"}`} />)}</div></label>
        {err && <p className="rounded-lg bg-red-50 p-3 text-sm text-red-700" role="alert">{err}</p>}
        <button className="btn w-full py-3 text-base" disabled={busy}>{busy ? "Creating…" : "Sign up"}</button>
        <p className="text-center text-sm text-slate-600">Already registered? <Link className="font-semibold text-sky-600 hover:underline" href="/login">Login</Link></p>
      </form>
    </AuthShell>
  );
}
