from datetime import datetime
import os


def _day_of_week(date_str: str) -> str:
    return datetime.strptime(date_str, "%Y-%m-%d").strftime("%a")


def run_deterministic_checks(case: dict, override: dict | None = None) -> dict:
    offer = case["offer"]
    bill = dict(case["bill"])
    evidence_note = None

    if override:
        if override.get("date"):
            bill["date"] = override["date"]
        if override.get("total") is not None:
            bill["total"] = int(override["total"])
        evidence_note = override.get("note")

    bill_day = _day_of_week(bill["date"])
    checks = []

    # 1. Expiry check
    not_expired = bill["date"] <= offer["expires"]
    checks.append({
        "rule": "Offer Expiry",
        "passed": not_expired,
        "detail": f"Bill date {bill['date']} vs. expiry {offer['expires']} ({offer['offer_id']})."
    })

    # 2. Valid days check
    day_valid = bill_day in offer["valid_days"]
    checks.append({
        "rule": "Valid Days",
        "passed": day_valid,
        "detail": f"Bill day is {bill_day} ({bill['date']}); allowed days are {', '.join(offer['valid_days'])}."
    })

    # 3. Minimum spend check
    spend_ok = bill["total"] >= offer["min_spend"]
    checks.append({
        "rule": "Minimum Spend",
        "passed": spend_ok,
        "detail": f"Bill total Rs {bill['total']:,} vs. minimum Rs {offer['min_spend']:,} ({bill['bill_id']})."
    })

    # 4. Excluded items check
    bill_items_lower = [i.lower() for i in bill.get("items", [])]
    hits = [ex for ex in offer.get("excluded_items", []) if ex.lower() in bill_items_lower]
    no_exclusions = len(hits) == 0
    checks.append({
        "rule": "Excluded Items",
        "passed": no_exclusions,
        "detail": "No excluded items found." if no_exclusions else f"Excluded item(s): {', '.join(hits)}."
    })

    # 5. Past cases / fraud flag check
    flagged = any(
        pc.get("bill_id") == bill["bill_id"] and pc.get("fraud_flag")
        for pc in case.get("past_cases", [])
    )
    checks.append({
        "rule": "Past Cases & Fraud Check",
        "passed": not flagged,
        "detail": "Prior dispute/fraud flag found on this bill ID." if flagged else "No matching fraud flag on this bill ID."
    })

    discount_amount = int(round(bill["total"] * (offer["discount_pct"] / 100.0)))
    all_rules_ok = not_expired and day_valid and spend_ok and no_exclusions

    # Verdict + confidence logic
    if flagged or discount_amount >= 3000:
        verdict = "ESCALATE"
        verdict_label = f"Escalate to Support Lead (Rs {discount_amount:,} claim)"
        confidence = 68 if flagged else 74
        reason = "High-value claim or prior bill flag requires human review."
    elif all_rules_ok:
        verdict = "APPROVE"
        verdict_label = f"Recommend Rs {discount_amount:,} Credit"
        confidence = 86
        reason = f"All offer rules passed for {offer['offer_id']} on {bill['bill_id']}."
    else:
        verdict = "REJECT"
        verdict_label = "Reject / Hold for Manual Review"
        confidence = 91
        failed_names = [c["rule"] for c in checks if not c["passed"]]
        reason = f"Failed check(s): {', '.join(failed_names)}."

    summary = _generate_ai_summary(case, bill, checks, verdict_label, reason, evidence_note)

    return {
        "bill": bill,
        "bill_day": bill_day,
        "checks": checks,
        "verdict": verdict,
        "verdict_label": verdict_label,
        "discount_amount": discount_amount,
        "confidence": confidence,
        "reason": reason,
        "evidence_note": evidence_note,
        "ai_summary": summary,
    }


def _generate_ai_summary(case, bill, checks, verdict_label, reason, evidence_note) -> str:
    """Uses Gemini via Vertex AI on Cloud Run; falls back cleanly offline/locally."""
    use_enterprise = os.environ.get("GOOGLE_GENAI_USE_ENTERPRISE") == "1"
    if not use_enterprise:
        note_text = f" New evidence noted: {evidence_note}" if evidence_note else ""
        return (
            f"[Local deterministic mode] Checked {case['offer']['offer_id']} against {bill['bill_id']} "
            f"({bill['date']}, Rs {bill['total']:,}). Outcome: {verdict_label}. {reason}{note_text}"
        )

    try:
        from google import genai

        location = (
            os.environ.get("GOOGLE_CLOUD_LOCATION")
            or os.environ.get("LOCATION")
            or "us-central1"
        )
        project = (
            os.environ.get("GOOGLE_CLOUD_PROJECT")
            or os.environ.get("PROJECT")
        )
        model_name = os.environ.get("GEMINI_MODEL", "gemini-3.8-flash")

        prompt = (
            "You are BogoFair, an Offer Dispute Agent. In 2-3 concise sentences, explain the dispute verdict "
            "citing the exact Offer ID and Bill ID. Do not invent facts.\n\n"
            f"Offer ID: {case['offer']['offer_id']}\n"
            f"Bill ID: {bill['bill_id']} (date: {bill['date']}, total: Rs {bill['total']})\n"
            f"Customer Claim: {case['customer_claim']}\n"
            f"Merchant Reply: {case['merchant_reply']}\n"
            f"Checks: {checks}\n"
            f"New Evidence Note: {evidence_note or 'None'}\n"
            f"Verdict: {verdict_label}\n"
            f"Reason: {reason}"
        )

        client = genai.Client(
            vertexai=True,
            project=project,
            location=location,
        )
        resp = client.models.generate_content(
            model=model_name,
            contents=prompt,
        )
        return (resp.text or "").strip() or f"{verdict_label}. {reason}"
    except Exception as exc:
        return f"[Fallback summary — LLM unavailable: {exc}] {verdict_label}. {reason}"

def build_diff(before: dict, after: dict) -> list[str]:
    changes = []
    if before["bill"]["date"] != after["bill"]["date"]:
        changes.append(
            f"Bill date changed: {before['bill']['date']} ({before['bill_day']}) -> "
            f"{after['bill']['date']} ({after['bill_day']})"
        )
    if before["bill"]["total"] != after["bill"]["total"]:
        changes.append(
            f"Bill total changed: Rs {before['bill']['total']:,} -> Rs {after['bill']['total']:,}"
        )
    if before["verdict_label"] != after["verdict_label"]:
        changes.append(
            f"Verdict flipped: '{before['verdict_label']}' -> '{after['verdict_label']}'"
        )
    if not changes and after.get("evidence_note"):
        changes.append(f"New evidence recorded: {after['evidence_note']}")
    return changes