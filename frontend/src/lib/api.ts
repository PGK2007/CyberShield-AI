import type { DashboardStats, GraphData, LookupResult, RadarData, Report, ScanDetail, ScanResult, ScanSummary, TokenOut, User } from "./types";

export const API_URL = process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000";
const BASE = `${API_URL}/api/v1`;
const TOKEN_KEY = "cybershield_token";

export const tokenStore = {
  get(): string | null {
    try { return typeof window === "undefined" ? null : window.localStorage.getItem(TOKEN_KEY); } catch { return null; }
  },
  set(t: string) { try { window.localStorage.setItem(TOKEN_KEY, t); } catch { /* storage unavailable */ } },
  clear() { try { window.localStorage.removeItem(TOKEN_KEY); } catch { /* storage unavailable */ } },
};

export class ApiError extends Error {
  constructor(public status: number, message: string) { super(message); }
}

async function request<T>(path: string, init: RequestInit = {}): Promise<T> {
  const headers = new Headers(init.headers);
  const token = tokenStore.get();
  if (token) headers.set("Authorization", `Bearer ${token}`);
  if (init.body && !(init.body instanceof FormData)) headers.set("Content-Type", "application/json");
  let res: Response;
  try {
    res = await fetch(`${BASE}${path}`, { ...init, headers });
  } catch {
    throw new ApiError(0, "Cannot reach the CyberShield API. Is the backend running on " + API_URL + "?");
  }
  if (!res.ok) {
    let msg = res.statusText;
    try {
      const j = await res.json();
      msg = typeof j.detail === "string" ? j.detail : Array.isArray(j.detail) ? j.detail.map((d: { msg: string }) => d.msg).join("; ") : msg;
    } catch { /* non-JSON error body */ }
    throw new ApiError(res.status, msg);
  }
  if (res.status === 204) return undefined as T;
  return (await res.json()) as T;
}

export const api = {
  register: (email: string, password: string, full_name: string) =>
    request<TokenOut>("/auth/register", { method: "POST", body: JSON.stringify({ email, password, full_name }) }),
  login: (email: string, password: string) =>
    request<TokenOut>("/auth/login", { method: "POST", body: JSON.stringify({ email, password }) }),
  me: () => request<User>("/auth/me"),
  scanMessage: (text: string) => request<ScanResult>("/scans/message", { method: "POST", body: JSON.stringify({ text }) }),
  scanUrl: (url: string) => request<ScanResult>("/scans/url", { method: "POST", body: JSON.stringify({ url }) }),
  scanApk: (file: File) => {
    const fd = new FormData();
    fd.append("file", file);
    return request<ScanResult>("/scans/apk", { method: "POST", body: fd });
  },
  history: () => request<ScanSummary[]>("/scans/history"),
  scan: (id: string) => request<ScanDetail>(`/scans/${id}`),
  deleteScan: (id: string) => request<void>(`/scans/${id}`, { method: "DELETE" }),
  intelCampaigns: () => request<RadarData>("/intel/campaigns"),
  intelLookup: (q: string) => request<LookupResult>(`/intel/lookup?q=${encodeURIComponent(q)}`),
  intelGraph: () => request<GraphData>("/intel/graph"),
  stats: () => request<DashboardStats>("/dashboard/stats"),
  reports: () => request<Report[]>("/reports"),
  createReport: (scam_type: string, identifier: string, description: string) =>
    request<Report>("/reports", { method: "POST", body: JSON.stringify({ scam_type, identifier, description }) }),
  reviewReport: (id: number, status: "approved" | "rejected", reviewer_note: string) =>
    request<Report>(`/reports/${id}/review`, { method: "PATCH", body: JSON.stringify({ status, reviewer_note }) }),
};
