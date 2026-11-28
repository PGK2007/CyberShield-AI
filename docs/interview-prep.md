# Interview prep: CyberShield AI

Answers are grounded in this repository. Numbers come from `backend/app/services/ml/artifacts/metrics.json`.

**1. Why TF-IDF + logistic regression instead of a transformer?**
Latency, explainability and offline operation. Inference is a sparse dot product (~1 ms) with no GPU and no paid API. Because the model is linear, `predictor.py` can return the exact top-5 n-gram contributions (`tfidf_value * mean_coef`) for the predicted class, which feeds the UI's evidence. A transformer (e.g. IndicBERT/MuRIL) would handle Hinglish, paraphrase and code-mixing better, but costs 100x more latency, needs a GPU or ONNX runtime, and needs post-hoc explainers (SHAP/attention) that are less faithful. Next step would be a distilled multilingual model behind the same `predict()` interface.

**2. Your held-out accuracy is 100%. Do you believe it?**
No, and the README says so. The 360 samples are template-composed from real scam patterns, so train and test share templates (test 72 samples, confusion matrix 24/24/24 on the diagonal). That measures the pipeline works, not real-world accuracy. To evaluate honestly I would collect real reported messages, split by template/campaign (group k-fold) rather than randomly, and report precision/recall on the scam classes with false-positive rate on genuine bank messages.

**3. What are hard negatives and why do they matter here?**
The `safe` class (120 samples) contains genuine OTPs, debit alerts, courier codes, ITR reminders and bills that use the same words as scams ("OTP", "bank", "Rs", "KYC"). Without them the model learns the shortcut "OTP => scam". With them it must use context ("do not share", transaction format, absence of urgency/links). Tests in `test_detection.py::test_hard_negatives_score_safe` enforce <25 on seven genuine messages. One real bug found this way: "valid for 10 minutes" was an urgency pattern and pushed a real OTP to 28; I narrowed it to "offer valid for N minutes".

**4. Explain the non-double-counting scorer.**
Rules and the ML model often react to the same words, so naive addition inflates scores. `scorer.py` (a) scales ML to at most 60 points, (b) discounts a rule by 30% when its matched phrase overlaps the model's top n-grams, (c) caps total positive rule points at `100 - ML_points`, and (d) rescales signal bars so they still sum to the displayed score. Protective rules are negative and uncapped.

**5. Why can't an attacker abuse the -25 protective rule?**
It only fires when no authority, coercion, PIN-harvesting or shortened-link signal exists (`risky` flag in `rule_engine.py`). `test_protective_rule_does_not_rescue_scams` appends "Do not share this OTP with anyone" to a digital-arrest script and still requires >=80.

**6. How do you parse AndroidManifest.xml from a binary APK safely?**
The manifest is Android binary XML (AXML): a string pool chunk followed by start-tag chunks with typed attributes. `apk_analyzer.py` uses androguard when installed and otherwise a built-in parser that walks chunk headers (type, header size, chunk size), decodes UTF-8/UTF-16 string pools and reads `uses-permission` names, `package`, `versionName` and SDK levels. All reads are bounds-checked and errors surface as `ApkError` -> HTTP 400. Tests build real AXML fixtures (`tests/apk_builder.py`) and round-trip them.

**7. What is your APK risk logic and what does it not prove?**
Critical combo = (RECEIVE_SMS|READ_SMS) + (BIND_ACCESSIBILITY_SERVICE|SYSTEM_ALERT_WINDOW) + (REQUEST_INSTALL_PACKAGES|READ_CONTACTS), which matches Indian banking trojans that intercept OTPs, overlay fake bank screens and spread via contacts. It is labelled "High-Risk Permission Profile" because permissions are intent signals, not behaviour; legitimate SMS or accessibility apps exist. No code is executed.

**8. How do you guarantee the URL analyzer is safe?**
It never resolves or fetches the URL (no SSRF, no tracking pixel, no malware download). A test monkeypatches `socket.socket` and `getaddrinfo` to raise, then runs the analyzer. Brand impersonation compares the registered domain against an allow-list per brand after homoglyph normalisation (0->o, 1->l), so `sbi-kyc-update.xyz` is flagged and `www.sbi.co.in` is not; `www.sbi.co.in@evil.top` is caught by the `@` rule.

**9. How does persistence respect privacy?**
`mask_preview` masks digit runs of 4+ (OTPs, phone, account numbers) and truncates to 120 chars; `input_hash` stores SHA-256 so duplicates can be detected without the text; the structured result is stored as JSON. Guest scans are never persisted. Users can delete their scans. Caveat: the result's `highlighted_phrases` can echo short snippets, which a stricter policy would also mask.

**10. How would you scale this horizontally?**
The API is stateless (JWT), so run N uvicorn/gunicorn workers behind a load balancer. Move SQLite to PostgreSQL via `DATABASE_URL` (Alembic uses batch mode so migrations work on both). Rate limiting must move from in-memory slowapi to Redis storage so limits are shared. The model is loaded once per process (thread-safe lazy singleton); for heavy models, split inference into its own service with request batching. Dashboard stats currently aggregate in Python; at scale push them into SQL `GROUP BY` queries with indexes already on `created_at`, `risk_level`, `category`. APK parsing is CPU-bound, so move it to a worker queue.
