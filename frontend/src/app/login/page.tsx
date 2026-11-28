"use client";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { useEffect, useState, type FormEvent } from "react";
import { Eye, EyeOff, Mail, KeyRound } from "lucide-react";
import AuthShell from "@/components/AuthShell";
import { useAuth } from "@/lib/auth-context";

export default function LoginPage() {
  const { login } = useAuth();
  const router = useRouter();
  const [email, setEmail] = useState("");
  const [pw, setPw] = useState("");
  const [show, setShow] = useState(false);
  const [err, setErr] = useState("");
  const [busy, setBusy] = useState(false);

  useEffect(() => { router.prefetch("/dashboard"); }, [router]);

  async function submit(e: FormEvent) {
    e.preventDefault(); setBusy(true); setErr("");
    try { await login(email, pw); router.push("/dashboard"); return; }
    catch (x) { setErr(x instanceof Error ? x.message : "Login failed"); }
    finally { setBusy(false); }
  }
  return (
    <AuthShell title="Welcome back" subtitle="Sign in to see your scans and threat dashboard.">
      <form onSubmit={submit} className="space-y-4">
        <label className="block text-sm font-medium text-slate-700">Email
          <div className="relative mt-1"><Mail className="absolute left-3 top-3.5 h-4 w-4 text-slate-400" aria-hidden />
            <input className="input pl-9" type="email" required value={email} onChange={(e) => setEmail(e.target.value)} placeholder="you@example.com" /></div></label>
        <label className="block text-sm font-medium text-slate-700">Password
          <div className="relative mt-1"><KeyRound className="absolute left-3 top-3.5 h-4 w-4 text-slate-400" aria-hidden />
            <input className="input px-9" type={show ? "text" : "password"} required value={pw} onChange={(e) => setPw(e.target.value)} placeholder="Your password" />
            <button type="button" onClick={() => setShow(!show)} className="absolute right-2 top-2 rounded p-1.5 text-slate-500 hover:text-sky-700" aria-label={show ? "Hide password" : "Show password"}>
              {show ? <EyeOff className="h-4 w-4" /> : <Eye className="h-4 w-4" />}</button></div></label>
        {err && <p className="rounded-lg bg-red-50 p-3 text-sm text-red-700" role="alert">{err}</p>}
        <button className="btn w-full py-3 text-base" disabled={busy}>{busy ? "Signing in…" : "Login"}</button>
        <p className="text-center text-sm text-slate-600">New here? <Link className="font-semibold text-sky-600 hover:underline" href="/register">Create an account</Link></p>
      </form>
    </AuthShell>
  );
}
