# run_test_suite.py
"""
CLI test runner for the 3-agent PA decisioning pipeline.
Seeds DB, runs all 20 test cases, captures metrics, outputs summary.

Usage:
    python run_test_suite.py

All data is synthetic -- no real PHI. HIPAA-safe POC architecture.
"""

import json
import os
import sys
import time
from datetime import datetime

# Fix Windows cp1252 encoding -- LLM output may contain unicode (>=, arrows, etc.)
if sys.stdout.encoding and sys.stdout.encoding.lower().startswith("cp"):
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")

from dotenv import load_dotenv

load_dotenv(os.path.join(os.path.dirname(__file__), ".env"), override=True)

from pre_auth_db import init_db, get_conn, fetch_request, fetch_records
from seed import seed_policies, seed_test_cases, TEST_CASES
from pa_agents import run_pipeline, reset_token_log, get_token_totals, OPENAI_MODEL

# ── Pipeline configuration ──────────────────────────────────────
ROLLOUT_PHASE = int(os.getenv("ROLLOUT_PHASE", "1"))
DEEP_EVAL = os.getenv("DEEP_EVAL", "false").lower() == "true"
FUZZY_THRESHOLD = float(os.getenv("FUZZY_THRESHOLD", "0.75"))

# ── Cost estimation ──────────────────────────────────────────────

MODEL_PRICING = {
    "gpt-4o":       {"input": 2.50,  "output": 10.00},
    "gpt-4o-mini":  {"input": 0.15,  "output": 0.60},
    "gpt-4-turbo":  {"input": 10.00, "output": 30.00},
    "gpt-4.1":      {"input": 2.00,  "output": 8.00},
    "gpt-4.1-mini": {"input": 0.40,  "output": 1.60},
    "gpt-4.1-nano": {"input": 0.10,  "output": 0.40},
}
DEFAULT_PRICING = {"input": 2.50, "output": 10.00}


def estimate_cost(prompt_tokens, completion_tokens, model=""):
    pricing = MODEL_PRICING.get(model, DEFAULT_PRICING)
    return round(
        (prompt_tokens / 1_000_000) * pricing["input"]
        + (completion_tokens / 1_000_000) * pricing["output"],
        6,
    )


# ── Correctness scoring ─────────────────────────────────────────

def score_correctness(expected, actual):
    expected = expected.upper().strip()
    actual = actual.upper().strip()
    if expected == actual:
        return "CORRECT"
    if expected == "EDGE_CASE" and actual == "ESCALATE":
        return "CORRECT"
    if expected == "EDGE_CASE" and actual in ("APPROVE", "DENY"):
        return "ACCEPTABLE"
    if expected in ("APPROVE", "DENY") and actual == "ESCALATE":
        return "PARTIAL"
    return "INCORRECT"


# ── Phase 1: Seed ───────────────────────────────────────────────

def seed_database():
    print("=" * 70)
    print("  PHASE 1: DATABASE SEEDING")
    print("=" * 70)
    init_db()
    # Clear prior test data to make seeding idempotent
    conn = get_conn()
    try:
        conn.execute("DELETE FROM pa_requests WHERE patient_mrn LIKE 'MRN-200%'")
        conn.commit()
    finally:
        conn.close()
    print("\n[1/2] Seeding 5 payer policies...")
    seed_policies()
    print("[2/2] Seeding 20 test cases...")
    seed_test_cases()
    print("\nDatabase ready.\n")


# ── Phase 2: Run ────────────────────────────────────────────────

def get_seeded_request_ids():
    conn = get_conn()
    try:
        rows = conn.execute(
            "SELECT request_id, patient_mrn FROM pa_requests "
            "WHERE patient_mrn LIKE 'MRN-200%' ORDER BY request_id"
        ).fetchall()
        return {row["patient_mrn"]: row["request_id"] for row in rows}
    finally:
        conn.close()


def run_test_cases():
    print("=" * 70)
    print("  PHASE 2: RUNNING 20 TEST CASES THROUGH 3-AGENT PIPELINE")
    print("=" * 70)
    print(f"  Model: {OPENAI_MODEL}")
    print(f"  Each case makes 3 LLM calls (expect 5-15 seconds per case)")
    print(f"  Estimated total time: 2-5 minutes\n")

    mrn_to_id = get_seeded_request_ids()
    results = []

    for i, tc in enumerate(TEST_CASES, 1):
        tc_id = f"TC-{i}"
        mrn = tc["request"]["patient_mrn"]
        request_id = mrn_to_id.get(mrn)
        expected = tc["expected_decision"]

        if not request_id:
            print(f"  [{i:2d}/20] {tc_id}: ERROR - MRN {mrn} not found in DB")
            results.append({
                "tc_id": tc_id, "expected": expected, "actual": "ERROR",
                "score": "INCORRECT", "confidence": 0, "latency_s": 0,
                "prompt_tokens": 0, "completion_tokens": 0, "total_tokens": 0,
                "cost_usd": 0, "error": f"MRN {mrn} not in DB",
                "payer": tc["request"]["payer"],
                "procedure": tc["request"]["procedure_code"],
                "agent_1_output": {}, "agent_2_output": {}, "agent_3_output": {},
            })
            continue

        request = fetch_request(request_id)
        records = fetch_records(request_id)

        reset_token_log()
        actual = "ERROR"
        confidence = 0
        result_data = {}
        error_msg = ""
        latency = 0

        for attempt in range(2):
            try:
                t0 = time.time()
                result_data = run_pipeline(
                    request, records,
                    rollout_phase=ROLLOUT_PHASE,
                    deep_eval=DEEP_EVAL,
                    fuzzy_threshold=FUZZY_THRESHOLD,
                )
                latency = round(time.time() - t0, 2)
                actual = result_data.get("decision", "ERROR")
                confidence = result_data.get("confidence", 0)
                error_msg = ""
                break
            except Exception as e:
                latency = round(time.time() - t0, 2)
                error_msg = f"{type(e).__name__}: {e}"
                if attempt == 0:
                    print(f"  [{i:2d}/20] {tc_id}: Attempt 1 failed ({error_msg}), retrying...")
                    reset_token_log()
                    time.sleep(2)
                else:
                    print(f"  [{i:2d}/20] {tc_id}: Attempt 2 failed. Marking as ERROR.")

        tokens = get_token_totals()
        cost = estimate_cost(tokens["prompt_tokens"], tokens["completion_tokens"], OPENAI_MODEL)
        score = score_correctness(expected, actual) if actual != "ERROR" else "INCORRECT"

        # Citation metrics
        cite_summary = result_data.get("citation_summary", {})
        cite_accuracy = cite_summary.get("citation_accuracy_pct", None)
        cite_verified = cite_summary.get("verified_count", 0)
        cite_total = cite_summary.get("total_citations", 0)
        sg_triggered = result_data.get("safety_gate_triggered", False)

        entry = {
            "tc_id": tc_id,
            "mrn": mrn,
            "payer": tc["request"]["payer"],
            "procedure": tc["request"]["procedure_code"],
            "expected": expected,
            "actual": actual,
            "score": score,
            "confidence": confidence,
            "latency_s": latency,
            "prompt_tokens": tokens["prompt_tokens"],
            "completion_tokens": tokens["completion_tokens"],
            "total_tokens": tokens["total_tokens"],
            "cost_usd": cost,
            "error": error_msg,
            # Citation & Safety
            "citation_accuracy_pct": cite_accuracy,
            "citations_verified": cite_verified,
            "citations_total": cite_total,
            "safety_gate_triggered": sg_triggered,
            "clinician_review_required": result_data.get("clinician_review_required", True),
            "rollout_phase": result_data.get("rollout_phase", ROLLOUT_PHASE),
            # Agent outputs
            "agent_1_output": result_data.get("agent_1_output", {}),
            "agent_2_output": result_data.get("agent_2_output", {}),
            "agent_3_output": result_data.get("agent_3_output", {}),
        }
        results.append(entry)

        symbol = {"CORRECT": "[OK]", "ACCEPTABLE": "[~~]",
                  "PARTIAL": "[!!]", "INCORRECT": "[XX]"}.get(score, "[??]")
        cite_pct_str = f"{cite_accuracy:.0f}%" if cite_accuracy is not None else "N/A"
        sg_str = " [SG!]" if sg_triggered else ""
        line = (f"  [{i:2d}/20] {tc_id} {symbol} "
                f"expected={expected:<10s} actual={actual:<10s} "
                f"conf={confidence:3d}% cite={cite_pct_str:>4s}{sg_str} "
                f"latency={latency:5.1f}s "
                f"tokens={tokens['total_tokens']:5d} cost=${cost:.4f}")
        if error_msg:
            line += f"  ERR: {error_msg}"
        print(line)

    return results


# ── Phase 3: Report ─────────────────────────────────────────────

def print_summary_table(results):
    print("\n" + "=" * 110)
    print("  RESULTS SUMMARY")
    print("=" * 110)
    header = (f"{'TC':>5s} | {'Expected':<10s} | {'Actual':<10s} | "
              f"{'Score':<11s} | {'Conf':>4s} | {'Cite%':>5s} | {'SG':>2s} | {'Lat(s)':>6s} | "
              f"{'Tokens':>6s} | {'Cost':>8s}")
    print(header)
    print("-" * len(header))
    for r in results:
        cite_pct = r.get("citation_accuracy_pct")
        cite_str = f"{cite_pct:4.0f}%" if cite_pct is not None else "  N/A"
        sg_str = " Y" if r.get("safety_gate_triggered") else " -"
        print(f"{r['tc_id']:>5s} | {r['expected']:<10s} | {r['actual']:<10s} | "
              f"{r['score']:<11s} | {r['confidence']:3d}% | {cite_str} | {sg_str} | {r['latency_s']:6.1f} | "
              f"{r['total_tokens']:6d} | ${r['cost_usd']:.4f}")
    print("-" * len(header))


def print_aggregate_stats(results):
    print("\n" + "=" * 70)
    print("  AGGREGATE STATISTICS")
    print("=" * 70)
    total = len(results)
    scores = [r["score"] for r in results]
    correct = scores.count("CORRECT")
    acceptable = scores.count("ACCEPTABLE")
    partial = scores.count("PARTIAL")
    incorrect = scores.count("INCORRECT")

    strict_acc = (correct / total * 100) if total else 0
    lenient_acc = ((correct + acceptable) / total * 100) if total else 0
    functional_acc = ((correct + acceptable + partial) / total * 100) if total else 0

    total_cost = sum(r["cost_usd"] for r in results)
    avg_latency = sum(r["latency_s"] for r in results) / total if total else 0
    total_tokens = sum(r["total_tokens"] for r in results)
    total_prompt = sum(r["prompt_tokens"] for r in results)
    total_completion = sum(r["completion_tokens"] for r in results)

    print(f"\n  Scoring Breakdown:")
    print(f"    CORRECT:    {correct:2d}/{total} ({correct/total*100:5.1f}%)")
    print(f"    ACCEPTABLE: {acceptable:2d}/{total} ({acceptable/total*100:5.1f}%)")
    print(f"    PARTIAL:    {partial:2d}/{total} ({partial/total*100:5.1f}%)")
    print(f"    INCORRECT:  {incorrect:2d}/{total} ({incorrect/total*100:5.1f}%)")

    print(f"\n  Accuracy Metrics:")
    print(f"    Strict accuracy  (CORRECT only):              {strict_acc:5.1f}%")
    print(f"    Lenient accuracy (CORRECT + ACCEPTABLE):      {lenient_acc:5.1f}%")
    print(f"    Functional accuracy (excl. INCORRECT only):   {functional_acc:5.1f}%")

    print(f"\n  Cost & Performance:")
    print(f"    Total cost:         ${total_cost:.4f}")
    if total:
        print(f"    Avg cost/case:      ${total_cost/total:.4f}")
    print(f"    Avg latency:        {avg_latency:.1f}s")
    print(f"    Total tokens:       {total_tokens:,d} (prompt: {total_prompt:,d} + completion: {total_completion:,d})")
    print(f"    Model:              {OPENAI_MODEL}")

    print(f"\n  Breakdown by Expected Category:")
    for cat in ["APPROVE", "DENY", "EDGE_CASE"]:
        cat_results = [r for r in results if r["expected"] == cat]
        if not cat_results:
            continue
        cat_ok = sum(1 for r in cat_results if r["score"] in ("CORRECT", "ACCEPTABLE"))
        print(f"    {cat:<10s}: {cat_ok}/{len(cat_results)} correct/acceptable "
              f"({cat_ok/len(cat_results)*100:.0f}%)")

    print(f"\n  Breakdown by Actual Decision:")
    for dec in ["APPROVE", "ESCALATE", "DENY", "ERROR"]:
        count = sum(1 for r in results if r["actual"] == dec)
        if count:
            print(f"    {dec:<10s}: {count}")

    # Citation & Safety Gate metrics
    cite_cases = [r for r in results if r.get("citation_accuracy_pct") is not None]
    if cite_cases:
        avg_cite = sum(r["citation_accuracy_pct"] for r in cite_cases) / len(cite_cases)
        total_cite = sum(r.get("citations_total", 0) for r in results)
        total_ver = sum(r.get("citations_verified", 0) for r in results)
        sg_count = sum(1 for r in results if r.get("safety_gate_triggered"))
        print(f"\n  Citation & Safety Metrics:")
        print(f"    Avg citation accuracy: {avg_cite:.1f}%")
        print(f"    Total citations:       {total_cite} ({total_ver} verified)")
        print(f"    Safety gate triggers:  {sg_count}/{total}")
        print(f"    Rollout phase:         {ROLLOUT_PHASE}")
        if DEEP_EVAL:
            print(f"    Deep eval (LLM judge): ENABLED")


def print_case_details(results):
    print("\n" + "=" * 70)
    print("  PER-CASE DETAIL (Agent 2 Criterion Evaluation)")
    print("=" * 70)
    for r in results:
        a2 = r.get("agent_2_output", {})
        criteria = a2.get("criteria_results", [])
        doc_q = a2.get("documentation_quality", "N/A")
        print(f"\n--- {r['tc_id']} | {r['payer']} / {r['procedure']} | "
              f"Expected: {r['expected']} -> Actual: {r['actual']} [{r['score']}] ---")
        print(f"    Doc Quality: {doc_q} | Criteria: "
              f"{a2.get('criteria_met_count', '?')}/{a2.get('criteria_total', '?')} met")
        for c in criteria:
            status = c.get("status", "?")
            tag = {"MET": "PASS", "NOT_MET": "FAIL",
                   "INSUFFICIENT_DOCUMENTATION": "INCOMPLETE"}.get(status, "?")
            crit_text = c.get("criterion", "")
            if len(crit_text) > 80:
                crit_text = crit_text[:77] + "..."
            print(f"    [{tag:>10s}] #{c.get('criterion_id', '?')}: {crit_text}")
            gap = c.get("evidence_gap", "")
            if gap and status != "MET":
                if len(gap) > 80:
                    gap = gap[:77] + "..."
                print(f"               Gap: {gap}")
        if r.get("error"):
            print(f"    ERROR: {r['error']}")


# ── Phase 4: Export ─────────────────────────────────────────────

def save_results_json(results):
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    filename = f"test_results_{timestamp}.json"
    total = len(results)
    # Citation aggregate metrics
    cite_cases = [r for r in results if r.get("citation_accuracy_pct") is not None]
    avg_cite = round(sum(r["citation_accuracy_pct"] for r in cite_cases) / len(cite_cases), 1) if cite_cases else 0
    total_cite = sum(r.get("citations_total", 0) for r in results)
    total_verified = sum(r.get("citations_verified", 0) for r in results)
    sg_count = sum(1 for r in results if r.get("safety_gate_triggered"))

    output = {
        "run_timestamp": datetime.now().isoformat(),
        "model": OPENAI_MODEL,
        "rollout_phase": ROLLOUT_PHASE,
        "deep_eval": DEEP_EVAL,
        "total_cases": total,
        "summary": {
            "correct": sum(1 for r in results if r["score"] == "CORRECT"),
            "acceptable": sum(1 for r in results if r["score"] == "ACCEPTABLE"),
            "partial": sum(1 for r in results if r["score"] == "PARTIAL"),
            "incorrect": sum(1 for r in results if r["score"] == "INCORRECT"),
            "total_cost_usd": round(sum(r["cost_usd"] for r in results), 6),
            "total_tokens": sum(r["total_tokens"] for r in results),
            "avg_latency_s": round(sum(r["latency_s"] for r in results) / total, 2) if total else 0,
            # Citation metrics
            "avg_citation_accuracy_pct": avg_cite,
            "total_citations": total_cite,
            "total_verified": total_verified,
            "safety_gate_trigger_count": sg_count,
        },
        "cases": results,
    }
    with open(filename, "w", encoding="utf-8") as f:
        json.dump(output, f, indent=2, default=str)
    print(f"\nResults saved to: {filename}")
    return filename


# ── Main ────────────────────────────────────────────────────────

def main():
    print("\n" + "#" * 70)
    print("  PA DECISIONING - 3-AGENT PIPELINE TEST SUITE")
    print(f"  {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print(f"  Model: {OPENAI_MODEL}")
    print("#" * 70 + "\n")

    seed_database()
    results = run_test_cases()
    save_results_json(results)
    print_summary_table(results)
    print_aggregate_stats(results)
    print_case_details(results)

    print("\n" + "#" * 70)
    print("  TEST SUITE COMPLETE")
    print("#" * 70 + "\n")


if __name__ == "__main__":
    main()
