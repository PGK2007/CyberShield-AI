"use client";
import { useState } from "react";
import { Check, Copy, Download, ExternalLink, FileText } from "lucide-react";
import type { ScanResult } from "@/lib/types";

function build(r: ScanResult, input?: string): string {
  const L: string[] = [];
  L.push("CYBER CRIME COMPLAINT DRAFT");
  L.push("(Prepared with CyberShield AI. Review and complete before submitting.)");
  L.push("");
  L.push(`Date and time: ${new Date().toLocaleString("en-IN")}`);
  L.push(`Type of incident: ${r.category.replace(/_/g, " ")} (${r.scan_type})`);
  L.push(`Automated risk assessment: ${r.risk_score}/100 (${r.risk_level}), scan ID ${r.scan_id}`);
  L.push("");
  L.push("WHAT HAPPENED");
  L.push(r.explanation);
  if (input) { L.push(""); L.push("MESSAGE / CONTENT RECEIVED"); L.push(input.trim()); }
  if (r.highlighted_phrases.length) { L.push(""); L.push("SUSPICIOUS ELEMENTS DETECTED"); L.push(r.highlighted_phrases.map((p) => `- ${p}`).join("\n")); }
  if (r.apk) { L.push(""); L.push("APK DETAILS"); L.push(`Package: ${r.apk.package_name ?? "unknown"}`); L.push(`SHA-256: ${r.apk.sha256}`); }
  L.push("");
  L.push("SUSPECT DETAILS (fill in)");
  L.push("Phone number(s): ");
  L.push("UPI ID / bank account: ");
  L.push("Website / link / app name: ");
  L.push("");
  L.push("FINANCIAL LOSS (fill in, write 0 if none)");
  L.push("Amount lost: Rs ");
  L.push("Date, time and transaction ID(s): ");
  L.push("Your bank and last 4 digits of account: ");
  L.push("");
  L.push("NEXT STEPS");
  L.push("1. If money was sent, call 1930 immediately (the first hour matters most).");
  L.push("2. File this complaint at https://cybercrime.gov.in");
  L.push("3. Inform your bank and ask them to block further transactions.");
  L.push("4. Do not delete the message, call log or screenshots. Keep them as evidence.");
  return L.join("\n");
}

export default function ComplaintDraft({ result, inputText }: { result: ScanResult; inputText?: string }) {
  const [open, setOpen] = useState(false);
  const [copied, setCopied] = useState(false);
  const text = build(result, inputText);

  async function copy() {
    try { await navigator.clipboard.writeText(text); setCopied(true); setTimeout(() => setCopied(false), 2000); } catch { /* clipboard blocked */ }
  }
  function download() {
    const url = URL.createObjectURL(new Blob([text], { type: "text/plain" }));
    const a = document.createElement("a");
    a.href = url; a.download = `cybercrime-complaint-${result.scan_id.slice(0, 8)}.txt`; a.click();
    URL.revokeObjectURL(url);
  }
  return (
    <div className="card border-l-4 border-l-red-600">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <p className="font-display text-lg font-bold text-slate-900">Report this scam in 1 minute</p>
          <p className="text-sm text-slate-600">We turn this scan into a ready-to-file complaint draft for 1930 and cybercrime.gov.in.</p>
        </div>
        <button className="btn bg-red-600 hover:bg-red-700" onClick={() => setOpen(!open)}>
          <FileText className="h-4 w-4" aria-hidden /> {open ? "Hide draft" : "Generate complaint draft"}
        </button>
      </div>
      {open && (
        <div className="mt-4">
          <textarea readOnly value={text} className="h-72 w-full rounded-lg border border-slate-200 bg-slate-50 p-3 font-mono text-xs text-slate-800" aria-label="Complaint draft" />
          <div className="mt-3 flex flex-wrap gap-2">
            <button className="btn" onClick={copy}>{copied ? <Check className="h-4 w-4" /> : <Copy className="h-4 w-4" />} {copied ? "Copied" : "Copy"}</button>
            <button className="btn-ghost" onClick={download}><Download className="h-4 w-4" /> Download .txt</button>
            <a className="btn-ghost" href="https://cybercrime.gov.in" target="_blank" rel="noreferrer"><ExternalLink className="h-4 w-4" /> Open cybercrime.gov.in</a>
            <a className="btn-ghost" href="tel:1930">Call 1930</a>
          </div>
        </div>
      )}
    </div>
  );
}
