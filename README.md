# BogoFair — Offer Dispute Agent

**Category 3 Submission — GDG Peshawar BuildSprint**  
**Author:** Khushbakht Irfan  
**Live Deployment:** `https://bogofair-1079626479314.us-central1.run.app`

## Overview

BogoFair is a hybrid deterministic-and-LLM dispute resolution agent for promotional offers and customer claims. Deterministic Python checks evaluate verifiable policy rules first, while Vertex AI generates concise dispute rationales and re-evaluations—keeping final decisions gated behind human-in-the-loop approval.

## Architecture

- **Deterministic Rule Trace**
  - Step 1: Offer expiry check (bill date vs. offer expiry)
  - Step 2: Valid days check (e.g., Fri/Sat/Sun rules)
  - Step 3: Minimum spend check
  - Step 4: Excluded items check
  - Step 5: Past cases and fraud-flag check
- **LLM Layer (Vertex AI)**
  - Configurable location, project, and model selection via environment variables (`GOOGLE_CLOUD_LOCATION` / `LOCATION`, `GOOGLE_CLOUD_PROJECT` / `PROJECT`, `GEMINI_MODEL`), with regional routing stabilized for `global`
  - Generates dispute explanations and updates reasoning when new evidence is injected
- **Human-in-the-Loop Gate**
  - Surfaces escalation recommendations (e.g., *Escalate to Support Lead*) and explicit reviewer actions (*Approve Recommendation*, *Escalate to Support Lead*) before finalizing

## Cloud & Infrastructure

- **Project ID:** `gdp-event-kutotr`
- **Billing Account:** `GDP Event Credit: BuildSprint 2026: Build. Deply. Showcase` (`0199D7-7E3830-5C4843`, Active)
- **Compute:** Google Cloud Run service `bogofair` (`us-central1`)
- **Observed APIs:** Agent Platform API, Cloud Build API, Cloud Run Admin API, Cloud Logging API

## Repository & Workspace Layout

- `agent.py` — Dispute trace orchestration and Vertex AI summary/re-evaluation logic
- `app.py` — Application entry point and routes
- `mock_data.json` — Sample dispute cases and evidence records
- `templates/index.html` — Dispute trace, twist controls, and approval gate UI
- `Procfile` / `requirements.txt` — Runtime and dependency definitions

## Submission Bundle Structure

`BuildSprint_Khushbakht_Irfan_Category3.zip` (< 50 MB):

- `1-credits/` — Active BuildSprint credit account and project billing linkage
- `2-build/` — Local build progress, environment-based Vertex AI config update, and `404` / `global` routing debug proof
- `3-deploy/` — Cloud Run `bogofair` metrics/URL and APIs & Services traffic table
- `4-app/` — Live Cloud Run captures covering initial escalation, approval gate, and post-twist re-evaluation

## Verification Flow

1. Open `https://bogofair-1079626479314.us-central1.run.app`.
2. Run the agent check on `OFF-112` / `BILL-991` to inspect the 5-step trace and initial escalation.
3. Trigger **Inject Twist: Merchant Confirms Receipt** to verify the re-evaluated decision banner and updated rationale.
4. Confirm the Human-in-the-Loop approval gate blocks unreviewed finalization.