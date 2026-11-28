# Scam Campaign Radar (Scam DNA)

## The idea
Most scam checkers judge **one message at a time**. Scammers do not work that way: one operator sends thousands of
near-identical messages, changing only the phone number, amount, link or bank name. CyberShield AI treats scams as
**campaigns**.

1. **Scam DNA fingerprint.** A message is reduced to a *skeleton* (numbers, phones, UPI IDs, links, amounts, bank /
   authority / courier / app names replaced by placeholders), cut into word 3-grams, and compressed into a 64-value
   **MinHash** signature. Variants of one template get near-identical signatures. Only the signature and a short
   skeleton are stored, never the message.
2. **Campaign clustering.** A new signature joins the campaign whose representative it matches best (estimated Jaccard
   >= 0.5), otherwise it starts a new campaign. A campaign is **emerging** when it has >= 3 sightings in 48h and they are
   at least half of its total.
3. **Identifier graph.** Phone numbers, UPI IDs, domains and APK hashes found in scams are stored hashed (SHA-256) for
   matching and masked for display. An identifier shared by several campaigns links them, which suggests one operator.
4. **Citizen lookup.** Anyone can check a number, UPI ID or website against the index, plus India-specific rules:
   1600xx (registered service-call series), 140xx (promotional series), personal mobiles claiming to be banks or
   agencies, official-format domains (.bank.in / .gov.in), and UPI handle sanity.
5. **Instant context.** A scan result says "you are the Nth person to receive this campaign" and links to the radar.

## Why it is different
- India's tools are **institution-side**: the RBI Digital Payment Intelligence Platform, MuleHunter.AI, the DoT
  Financial Fraud Risk Indicator, the Mobile Number Revocation List. They help banks and telcos; citizens get thin
  pathways.
- Global on-device detectors (Google DeepMind with Singapore's GovTech) judge a **single conversation** privately on
  the phone.
- Academic campaign clustering (e.g. Web Phishing Net, locality-sensitive hashing of URLs) targets **phishing URLs**
  for defenders.
- The Radar combines campaign-level linking across **messages + identifiers**, in the open, with **citizen access**
  and **Indian conventions**. I could not find a citizen-facing, open equivalent for India. That is not proof none
  exists.

## Limits (be upfront in interviews)
- It only knows what users of this deployment scan or report, so a small index shows few campaigns.
- Absence is not proof of safety. Lookup says so explicitly.
- Poisoning: someone could submit fake scans. Mitigations here: rate limits, risk threshold (>= 25), no user influence
  on other users' scores. Production would add reputation weighting and review.
- MinHash similarity is lexical. A rewritten template with different wording becomes a new campaign. A multilingual
  embedding model could merge those.
- Scale: clustering compares against one representative per campaign (3000 newest rows). Production would use LSH
  banding or a vector index.

## Files
`backend/app/services/intel/fingerprint.py` (pure Python, unit-tested), `store.py` (DB glue), `api/v1/intel.py`,
`models/intel.py`, migration `0002_intel.py`, frontend `app/radar/page.tsx`.
