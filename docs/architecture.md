# CyberShield AI: Architecture

## System diagram

```mermaid
flowchart LR
  subgraph Browser
    UI[Next.js 14 App Router<br/>Tailwind + Recharts]
  end
  subgraph API[FastAPI backend]
    R[/api/v1 routers/]
    AUTH[JWT auth + slowapi rate limits]
    subgraph DET[services/detection]
      RULES[rule_engine + digital_arrest]
      URL[url_analyzer - static]
      APK[apk_analyzer - static AXML]
      SCORE[scorer]
    end
    subgraph ML[services/ml]
      PRED[predictor: TF-IDF + calibrated LR]
      ART[(model.joblib + metrics.json)]
    end
  end
  DB[(SQLite / PostgreSQL)]
  UI -->|REST + Bearer JWT| R
  R --> AUTH
  R --> RULES --> SCORE
  R --> URL
  R --> APK
  PRED --> SCORE
  R --> PRED
  PRED --- ART
  R -->|hash + masked preview + result_json| DB
```

## ER diagram

```mermaid
erDiagram
  USERS ||--o{ SCAN_RECORDS : owns
  USERS ||--o{ REPORTS : submits
  USERS { string id PK
          string email UK
          string hashed_password
          string role
          datetime created_at }
  SCAN_RECORDS { string id PK
          string user_id FK
          string scan_type
          string input_preview
          string input_hash
          int risk_score
          string risk_level
          string category
          json result_json
          datetime created_at }
  REPORTS { int id PK
          string user_id FK
          string scam_type
          string identifier_masked
          text description
          string status
          string reviewer_note }
```

## Hybrid risk-scoring formula (messages)

```
P(scam)      = 1 - P(safe)                       # from calibrated TF-IDF + logistic regression
ML_points    = 60 * P(scam)                      # 0..60
rule_eff_i   = w_i                  if rule i evidence is not among the model's top-5 n-grams
             = 0.7 * w_i            otherwise    # 30% overlap discount: no double counting
Positive     = min( sum(rule_eff_i for w_i>0), 100 - ML_points )
Protective   = sum(w_j for w_j<0)                # e.g. -25 for "Do not share OTP with anyone"
score        = clamp( ML_points + Positive + Protective, 0, 100 )
```

Levels: Safe 0-24, Suspicious 25-54, High 55-79, Critical 80-100.
If the positive cap binds, rule bars are scaled proportionally so the signal bars shown in the UI still sum to the final score.
The protective rule applies only when no authority-impersonation, coercion, PIN-harvesting or shortener signal is present, so a scammer cannot add "do not share OTP" to a scam and lower its score.

URL and APK scores are additive rule sums (clamped 0-100); they use no ML, so there is nothing to double count.

## Static sandboxing threat model

| Threat | Mitigation |
|---|---|
| Malicious APK executes on the server | Files are read as bytes only: `zipfile` + manifest parsing. Nothing is installed, unpacked to disk, or run. |
| Zip bomb / oversized upload | 25 MB upload cap (reads at most cap+1 bytes) and an uncompressed-size ceiling (400 MB) checked from the ZIP directory before reading members. |
| Malformed manifest crashes parser | androguard first, then a built-in bounds-checked AXML parser; parse errors become HTTP 400. |
| SSRF through URL scanner | `url_analyzer` performs **no** DNS or HTTP requests; a unit test blocks `socket` and asserts the analysis still works. |
| Sensitive message retention | Only SHA-256 + masked (digit-runs masked) 120-char preview + structured result stored; guests are never persisted. |
| Credential attacks | bcrypt hashes, JWT HS256 with expiry, per-IP rate limits (10/min auth, 30/min scans, 10/min APK). |
| Cross-user data access | Scan queries filter by `user_id`; other users get 404, not 403. |
| CORS abuse | Explicit origin allow-list, restricted methods and headers. |

Residual risk: a static verdict cannot see runtime behaviour or newly registered clean-looking domains; every result carries a `limitations` field saying so.
