# CyberShield AI

Explainable, offline-capable cyber defense for the Indian threat landscape: **Digital Arrest** scams, **UPI/KYC phishing**, **malicious Android APKs** and **deceptive URLs**.

![FastAPI](https://img.shields.io/badge/FastAPI-backend-009688) ![Next.js](https://img.shields.io/badge/Next.js_14-frontend-black) ![scikit-learn](https://img.shields.io/badge/scikit--learn-TF--IDF%2BLR-F7931E) ![Static analysis](https://img.shields.io/badge/analysis-static_only-06B6D4)

## What it does
- **Hybrid message scoring**: rules (authority impersonation, coercion/isolation, PIN harvesting, urgency, risky links) + calibrated TF-IDF logistic regression, with a non-double-counting scorer and protective rules so genuine bank OTPs stay Safe.
- **Static URL analyzer**: HTTPS, raw IP, shorteners, risky TLDs, punycode, Indian brand typosquatting, subdomain depth, `@` trick, entropy. Never visits the link.
- **Static APK inspector**: size/ZIP validation, SHA-256, binary manifest parsing (androguard with a built-in AXML fallback) and banking-trojan permission combos. Never executes the file.
- **Explainable output** on every scan: score 0-100, level, category, confidence, signals with exact point weights, highlighted phrases, actions (1930 / cybercrime.gov.in), limitations.
- **Senior-Friendly Mode**, awareness centre with 6-question quiz, community reports with admin review, dashboard backed by the real database.

## ML metrics (from `backend/app/services/ml/artifacts/metrics.json`)
| Metric | Value |
|---|---|
| Dataset size | 360 (120 / 120 / 120) |
| Train / test | 288 / 72 (stratified 80/20) |
| Accuracy | 1.0 |
| Precision (macro) | 1.0 |
| Recall (macro) | 1.0 |
| F1 (macro) | 1.0 |
| Confusion matrix | [[24,0,0],[0,24,0],[0,0,24]] |

**Read this honestly:** the dataset is template-composed from real scam patterns, so train/test share templates and these numbers are optimistic. They show the pipeline works end to end, not real-world accuracy. See `docs/interview-prep.md` Q2.

## Quickstart
```bash
make setup                 # pip + npm install
make train                 # build dataset, train model, write metrics.json
make seed                  # alembic upgrade head + demo data
make test                  # backend pytest
make dev-backend           # http://localhost:8000/docs
make dev-frontend          # http://localhost:3000
# or: docker compose up --build
```
Copy `.env.example` to `backend/.env` and set `SECRET_KEY` for anything beyond local use.

## Demo credentials
| Role | Email | Password |
|---|---|---|
| User | demo@cybershield.in | Demo@1234 |
| Admin | admin@cybershield.in | Admin@1234 |

## Layout
`datasets/` dataset builder and CSV · `backend/` FastAPI app, services, Alembic, tests · `frontend/` Next.js app · `docs/` architecture and interview prep.

## Verification status
See the notes in the delivery summary: the dataset, ML training, detection engines, URL and APK analyzers have been executed and tested (29 passing tests). The FastAPI/SQLAlchemy/Alembic layer, its API tests, the seeder and the Next.js build require packages that were not installable where this was generated and **must be run on your machine** with `make setup && make train && make seed && make test` and `cd frontend && npm run build`.
