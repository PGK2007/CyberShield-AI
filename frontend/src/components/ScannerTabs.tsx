"use client";
import Link from "next/link";
import { usePathname } from "next/navigation";

const TABS = [
  { href: "/scanner/message", label: "Message & Digital Arrest" },
  { href: "/scanner/url", label: "URL" },
  { href: "/scanner/apk", label: "APK" },
];

export default function ScannerTabs() {
  const path = usePathname();
  return (
    <div className="mb-6 flex w-fit max-w-full gap-1 overflow-x-auto rounded-xl bg-slate-200/70 p-1" role="tablist" aria-label="Scanner type">
      {TABS.map((t) => (
        <Link key={t.href} href={t.href} role="tab" aria-selected={path === t.href}
          className={`hit whitespace-nowrap rounded-lg px-4 py-2 text-sm font-semibold ${path === t.href ? "bg-white text-sky-600 shadow-sm" : "text-ink2 hover:text-ink"}`}>
          {t.label}
        </Link>
      ))}
    </div>
  );
}
