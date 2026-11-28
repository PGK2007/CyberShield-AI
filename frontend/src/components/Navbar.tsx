"use client";
import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
import { Eye, LogOut, Shield } from "lucide-react";
import { useAuth } from "@/lib/auth-context";

const LINKS = [
  { href: "/dashboard", label: "Dashboard" },
  { href: "/scanner/message", label: "Message" },
  { href: "/scanner/url", label: "URL" },
  { href: "/scanner/apk", label: "APK" },
  { href: "/radar", label: "Radar" },
  { href: "/awareness", label: "Awareness" },
  { href: "/simulator", label: "Simulator" },
  { href: "/reports", label: "Reports" },
  { href: "/history", label: "History" },
];

export default function Navbar() {
  const { user, logout, senior, toggleSenior } = useAuth();
  const path = usePathname();
  const router = useRouter();
  return (
    <header className="sticky top-0 z-30 border-b border-slate-200 bg-white/90 backdrop-blur">
      <div className="mx-auto flex max-w-6xl flex-wrap items-center gap-x-5 gap-y-2 px-4 py-3">
        <Link href="/" className="flex items-center gap-2 font-display text-lg font-bold text-slate-900">
          <span className="flex h-9 w-9 items-center justify-center rounded-lg bg-sky-600 text-white"><Shield className="h-5 w-5" aria-hidden /></span>
          CyberShield <span className="text-sky-600">AI</span>
        </Link>
        <nav className="flex flex-wrap items-center gap-1 rounded-xl bg-slate-100 p-1 text-sm" aria-label="Main">
          {LINKS.map((l) => (
            <Link key={l.href} href={l.href}
              className={`hit rounded-lg px-3 py-1.5 font-medium transition ${path === l.href ? "bg-white text-sky-700 shadow-sm" : "text-slate-600 hover:text-slate-900"}`}>
              {l.label}
            </Link>
          ))}
        </nav>
        <div className="ml-auto flex items-center gap-2">
          <button onClick={toggleSenior} aria-pressed={senior} title="Larger text and a simple plain-language result box"
            className={`btn-ghost ${senior ? "border-sky-600 bg-sky-50 text-sky-700" : ""}`}>
            <Eye className="h-4 w-4" aria-hidden /> Senior Mode: {senior ? "On" : "Off"}
          </button>
          {user ? (
            <>
              <span className="hidden text-sm font-medium text-slate-700 md:inline">{user.full_name || user.email}</span>
              <button className="btn-ghost" onClick={() => { logout(); router.push("/"); }}>
                <LogOut className="h-4 w-4" aria-hidden /> Logout
              </button>
            </>
          ) : (
            <>
              <Link href="/login" className="btn-ghost">Login</Link>
              <Link href="/register" className="btn">Sign up</Link>
            </>
          )}
        </div>
      </div>
    </header>
  );
}
