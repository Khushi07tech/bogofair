import json
import os
from datetime import datetime
from flask import Flask, jsonify, render_template, request
from agent import run_deterministic_checks, build_diff

app = Flask(__name__)

with open("mock_data.json", "r", encoding="utf-8") as f:
    DATA = json.load(f)

CASES = {c["id"]: c for c in DATA["cases"]}


@app.route("/")
def index():
    return render_template("index.html", cases=DATA["cases"])


@app.route("/api/evaluate", methods=["POST"])
def evaluate():
    payload = request.get_json(force=True)
    case_id = payload.get("case_id", "CASE-1")
    case = CASES.get(case_id)
    if not case:
        return jsonify({"error": "Unknown case_id"}), 404

    override = payload.get("override")
    previous = payload.get("previous")
    result = run_deterministic_checks(case, override=override)

    diff = build_diff(previous, result) if previous else []
    return jsonify({
        "case_id": case_id,
        "result": result,
        "diff": diff,
        "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
    })


@app.route("/api/approve", methods=["POST"])
def approve():
    payload = request.get_json(force=True)
    action = payload.get("action", "Escalate to Support Lead")
    case_id = payload.get("case_id", "CASE-1")
    verdict = payload.get("verdict_label", "")
    return jsonify({
        "status": "LOGGED",
        "message": f"[{datetime.now().strftime('%H:%M:%S')}] Human reviewer selected '{action}' on {case_id} ({verdict})."
    })


if __name__ == "__main__":
    port = int(os.environ.get("PORT", 8080))
    app.run(host="0.0.0.0", port=port, debug=True)