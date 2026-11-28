export type RiskLevel = "Safe" | "Suspicious" | "High" | "Critical";

export interface Signal { source: string; name: string; weight: number; evidence: string }

export interface ApkInfo {
  filename: string; sha256: string; size_bytes: number; package_name: string | null;
  version_name: string | null; min_sdk: string | number | null; target_sdk: string | number | null;
  permissions: string[]; parser: string;
}

export interface ScanResult {
  scan_id: string; scan_type: "message" | "url" | "apk"; risk_score: number; risk_level: RiskLevel;
  category: string; confidence: number; analysis_time_ms: number; model_version: string;
  signals: Signal[]; highlighted_phrases: string[]; explanation: string; recommended_actions: string[];
  limitations: string; campaign?: CampaignBrief | null; plain_language_summary?: string | null; apk?: ApkInfo | null; saved?: boolean;
}

export interface ScanSummary {
  id: string; scan_type: string; input_preview: string; risk_score: number; risk_level: RiskLevel;
  category: string; created_at: string;
}
export interface ScanDetail extends ScanSummary { result: ScanResult }

export interface User { id: string; email: string; full_name: string; role: "user" | "admin"; created_at: string }
export interface TokenOut { access_token: string; token_type: string; user: User }

export interface ModelMetrics {
  accuracy?: number; precision_macro?: number; recall_macro?: number; f1_macro?: number;
  confusion_matrix?: number[][]; labels?: string[]; dataset_size?: number; note?: string;
}
export interface DashboardStats {
  total_scans: number; critical_count: number; high_count: number; high_or_critical: number;
  category_breakdown: Record<string, number>; type_breakdown: Record<string, number>;
  trend_7d: { date: string; total: number; high_risk: number }[];
  recent_scans: ScanSummary[]; model_metrics: ModelMetrics;
}

export interface Report {
  id: number; scam_type: string; identifier_masked: string; description: string;
  status: "pending" | "approved" | "rejected"; reviewer_note: string; created_at: string;
}

export interface CampaignBrief { id: string; label: string; sightings: number; sightings_24h: number; first_seen: string | null; last_seen: string | null }
export interface Campaign {
  id: string; label: string; category: string; sightings: number; sightings_48h: number; emerging: boolean; avg_risk: number;
  first_seen: string; last_seen: string; skeleton: string; trend: number[];
  identifiers: { type: string; masked: string; count: number; hash: string }[];
}
export interface RadarData { campaigns: Campaign[]; stats: { campaigns: number; emerging: number; sightings: number; identifiers: number } }
export interface LookupResult {
  type: string; masked: string; sightings: number; reports: number; campaigns: CampaignBrief[];
  first_seen: string | null; last_seen: string | null; rule_findings: { level: "warn" | "info"; text: string }[];
  verdict: { level: "Known" | "Reported" | "Unknown"; title: string }; note: string;
}
export interface GraphData {
  campaigns: { id: string; label: string; sightings: number; emerging: boolean }[];
  identifiers: { id: string; type: string; masked: string; degree: number }[];
  links: { campaign: string; identifier: string; count: number }[];
}
