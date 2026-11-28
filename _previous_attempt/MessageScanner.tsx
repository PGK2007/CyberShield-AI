"use client";

import { Loader2, ScanSearch } from "lucide-react";
import { useState } from "react";
import ScanResultView from "./ScanResultView";
import { api, ApiError } from "@/lib/api";
import { useAuth } from "@/lib/auth-context";
import type { ScanResult } from "@/lib/types";

export const MESSAGE_PRESETS: { label: string; text: string }[] = [
  {
    label: "Digital Arrest (CBI/FedEx)",
    text: "This is Inspector Rakesh Sharma from the CBI. A FedEx parcel booked in your name was seized at Mumbai airport with illegal drugs and fake passports. You are under digital arrest. Do not disconnect the WhatsApp video call and do not tell your family. Transfer Rs 2,40,000 to the RBI safe verification account to clear your name.",
  },
  {
    label: "Fake Electricity Disconnect",
    text: "Dear customer your electricity connection will be disconnected tonight at 9:30 PM because last month bill is unpaid. Call 9812345678 immediately to avoid disconnection.",
  },
  {
    label: "UPI Collect Refund Trap",
    text: "Congratulations! You have received a refund of Rs 5,000. Enter your UPI PIN to receive the money. Accept the collect request now.",
  },
  {
    label: "Legitimate HDFC Bank OTP (Safe)",
    text: "Your OTP for txn of Rs 450 at Swiggy is 839201. Do not share it with anyone. -HDFC Bank",
  },
];

interface Props {
  showPresets?: boolean;
  rows?: number;
}

export default function MessageScanner({ showPresets = true, rows = 6 }: Props) {
  const { user } = useAuth();
  const [text, setText] = useState("");
  const [scannedText, setScannedText] = useState("");
  const [result, setResult] = useState<ScanResult | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  async function scan(value: string) {
    const payload = value.trim();
    if (!payload) {
      setError("Paste a message first.");
      return;
    }
    setLoading(true);
    setError(null);
    try {
      const res = await api.scanMessage(payload);
      setResult(res);
      setScannedText(payload);
    } catch (e) {
      setResult(null);
      setError(e instanceof ApiError ? e.message : "Something went wrong.");
    } finally {
      setLoading(false);
    }
  }

  return (
    <div className="space-y-5">
      <div className="card">
        {showPresets && (
          <div className="mb-3 flex flex-wrap items-center gap-2">
            <span className="text-xs uppercase tracking-wide text-gray-500">Try an example:</span>
            {MESSAGE_PRESETS.map((p) => (
              <button
                key={p.label}
                type="button"
                className="chip"
                onClick={() => {
                  setText(p.text);
                  void scan(p.text);
                }}
              >
                {p.label}
              </button>
            ))}
          </div>
        )}
        <label htmlFor="msg" className="sr-only">
          Message to analyse
        </label>
        <textarea
          id="msg"
          className="input resize-y"
          rows={rows}
          maxLength={5000}
          value={text}
          onChange={(e) => setText(e.target.value)}
          placeholder="Paste an SMS, WhatsApp message, e-mail or call script here..."
        />
        <div className="mt-3 flex flex-wrap items-center justify-between gap-3">
          <p className="text-xs text-gray-500">
            {user ? "Signed in: this scan is saved to your history (masked preview + hash only)." : "Guest scan: nothing is stored."}
          </p>
          <button type="button" className="btn btn-primary" disabled={loading} onClick={() => void scan(text)}>
            {loading ? <Loader2 className="h-4 w-4 animate-spin" aria-hidden /> : <ScanSearch className="h-4 w-4" aria-hidden />}
            Analyse message
          </button>
        </div>
        {error && (
          <p role="alert" className="mt-3 rounded-md border border-rose-500/40 bg-rose-500/10 p-2 text-sm text-rose-300">
            {error}
          </p>
        )}
      </div>
      {result && <ScanResultView result={result} sourceText={scannedText} />}
    </div>
  );
}
