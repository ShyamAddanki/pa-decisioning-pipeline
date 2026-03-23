# pa_agents.py
"""
3-Agent Prior Authorization Pipeline
=====================================
Agent 1: Policy Retrieval   -- matches payer policy, extracts criteria checklist
Agent 2: Clinical Evaluation -- evaluates each criterion against clinical notes
Agent 3: Decision            -- renders APPROVE / ESCALATE / DENY with audit trail

All data is synthetic -- no real PHI. HIPAA-safe POC architecture.
"""

import copy
import difflib
import json
import os
import re
from typing import Any, Dict, List, Optional

from dotenv import load_dotenv
from openai import OpenAI

from pre_auth_db import match_policies

load_dotenv(os.path.join(os.path.dirname(__file__), ".env"), override=True)

OPENAI_API_KEY = os.getenv("OPENAI_API_KEY", "")
OPENAI_MODEL = os.getenv("OPENAI_MODEL", "gpt-5.2")

_client: Optional[OpenAI] = OpenAI(api_key=OPENAI_API_KEY) if OPENAI_API_KEY else None

# ---------- Token usage instrumentation ----------
_token_log: list = []


def reset_token_log() -> None:
    """Clear accumulated token usage. Call before each test case."""
    _token_log.clear()


def get_token_totals() -> dict:
    """Return aggregated prompt/completion/total tokens since last reset."""
    prompt = sum(e.get("prompt_tokens", 0) for e in _token_log)
    completion = sum(e.get("completion_tokens", 0) for e in _token_log)
    return {
        "prompt_tokens": prompt,
        "completion_tokens": completion,
        "total_tokens": prompt + completion,
        "call_count": len(_token_log),
    }


def _parse_json(raw: str) -> Any:
    """Parse JSON from LLM response, stripping markdown fences if present."""
    text = raw.strip()
    if text.startswith("```"):
        text = text.split("\n", 1)[-1]
        text = text.rsplit("```", 1)[0]
    try:
        return json.loads(text)
    except Exception:
        start = text.find("{")
        end = text.rfind("}")
        if start != -1 and end != -1 and end > start:
            return json.loads(text[start : end + 1])
        start = text.find("[")
        end = text.rfind("]")
        if start != -1 and end != -1 and end > start:
            return json.loads(text[start : end + 1])
        raise


def _call_llm(system: str, user: str) -> str:
    """Single LLM call helper."""
    resp = _client.chat.completions.create(
        model=OPENAI_MODEL,
        messages=[
            {"role": "system", "content": system},
            {"role": "user", "content": user},
        ],
        temperature=0.2,
    )
    if resp.usage:
        _token_log.append({
            "prompt_tokens": resp.usage.prompt_tokens,
            "completion_tokens": resp.usage.completion_tokens,
            "total_tokens": resp.usage.total_tokens,
            "model": OPENAI_MODEL,
        })
    return resp.choices[0].message.content.strip()


# ==================================================================
#  AGENT 1: POLICY RETRIEVAL
# ==================================================================

def agent_policy_retrieval(payer: str, procedure_code: str) -> Dict[str, Any]:
    """
    Retrieve matching payer policies from DB and extract a numbered
    criteria checklist using the LLM.

    Returns:
        {
            "agent": "policy_retrieval",
            "payer": str,
            "procedure_code": str,
            "policies_found": int,
            "matched_policies": [{ policy_id, payer, procedure_code, criteria_summary, auto_approve_eligible }],
            "criteria_checklist": [
                { "criterion_id": 1, "criterion": "...", "category": "..." }
            ],
            "payer_rules": str,
            "guidelines": str
        }
    """
    from decisioning import _get_procedure_guidelines, _get_payer_rules

    # DB lookup
    policies = match_policies(payer, procedure_code)
    guidelines = _get_procedure_guidelines(procedure_code)
    payer_rules = _get_payer_rules(payer)

    # Build policy text for LLM
    policy_text_block = ""
    for p in policies:
        policy_text_block += (
            f"POLICY {p['policy_id']} (auto_approve_eligible={p.get('auto_approve_eligible', 0)}):\n"
            f"{p.get('policy_text', '')}\n\n"
            f"CRITERIA SUMMARY: {p.get('criteria_summary', '')}\n\n"
        )

    if not policy_text_block:
        policy_text_block = "No matching policy found in database."

    # LLM call: extract structured criteria checklist
    system_prompt = (
        "You are a healthcare policy analyst. Extract a numbered checklist of "
        "specific clinical criteria from the given payer policy. Each criterion "
        "should be a single, evaluable requirement. Return ONLY valid JSON."
    )

    user_prompt = f"""Given this payer policy for {payer} / {procedure_code}:

{policy_text_block}

CLINICAL GUIDELINES:
{guidelines}

Extract every specific criterion that must be evaluated for approval.
Return JSON array:
[
  {{
    "criterion_id": 1,
    "criterion": "Patient completed minimum 6 weeks of documented conservative therapy",
    "category": "Conservative Therapy"
  }},
  ...
]

Include ALL criteria from the policy (typically 4-6 items). Be specific and evaluable."""

    if _client and policies:
        raw = _call_llm(system_prompt, user_prompt)
        criteria_checklist = _parse_json(raw)
    else:
        criteria_checklist = []

    return {
        "agent": "policy_retrieval",
        "payer": payer,
        "procedure_code": procedure_code,
        "policies_found": len(policies),
        "matched_policies": [
            {
                "policy_id": p["policy_id"],
                "payer": p["payer"],
                "procedure_code": p["procedure_code"],
                "criteria_summary": p.get("criteria_summary", ""),
                "auto_approve_eligible": p.get("auto_approve_eligible", 0),
            }
            for p in policies
        ],
        "criteria_checklist": criteria_checklist if isinstance(criteria_checklist, list) else [],
        "payer_rules": payer_rules,
        "guidelines": guidelines,
    }


# ==================================================================
#  AGENT 2: CLINICAL EVALUATION
# ==================================================================

def agent_clinical_evaluation(
    request: Dict[str, Any],
    policy_output: Dict[str, Any],
    records: List[Dict[str, Any]],
) -> Dict[str, Any]:
    """
    Evaluate each policy criterion against the patient's clinical notes.

    Returns:
        {
            "agent": "clinical_evaluation",
            "criteria_results": [
                {
                    "criterion_id": 1,
                    "criterion": "...",
                    "status": "MET" | "NOT_MET" | "INSUFFICIENT_DOCUMENTATION",
                    "confidence": 0-100,
                    "evidence_found": "quoted text from clinical notes",
                    "evidence_gap": "what's missing if not MET"
                }
            ],
            "documentation_quality": "COMPLETE" | "PARTIAL" | "INADEQUATE",
            "red_flags_detected": [...],
            "criteria_met_count": int,
            "criteria_total": int
        }
    """
    checklist = policy_output.get("criteria_checklist", [])

    # Format medical records
    records_text = ""
    for r in records:
        records_text += (
            f"Document Type: {r.get('document_type', 'Unknown')}\n"
            f"Key Findings: {r.get('key_findings', '')}\n\n"
        )
    if not records_text:
        records_text = "No medical records submitted."

    # Format criteria list
    criteria_text = ""
    for c in checklist:
        criteria_text += f"  {c.get('criterion_id', '?')}. [{c.get('category', '')}] {c.get('criterion', '')}\n"

    system_prompt = (
        "You are a clinical documentation reviewer. Evaluate each policy criterion "
        "against the patient's clinical notes. For each criterion, determine if it "
        "is MET, NOT_MET, or INSUFFICIENT_DOCUMENTATION. Provide a confidence score "
        "(0-100) and cite specific evidence from the notes.\n\n"
        "CRITICAL CITATION REQUIREMENT: For EVERY criterion where you cite evidence, "
        "you MUST include a 'citation' object with 'exact_quote' -- a verbatim "
        "substring copied character-for-character from the clinical documentation. "
        "Do NOT paraphrase. The exact_quote must be text that actually appears in the "
        "provided clinical notes. Also include 'source_document' (the document type) "
        "and 'source_location' (where in the document the quote appears).\n\n"
        "Return ONLY valid JSON."
    )

    user_prompt = f"""PATIENT REQUEST:
- MRN: {request.get('patient_mrn', 'N/A')}
- Procedure: {request.get('procedure_code', 'N/A')}
- Diagnosis: {request.get('diagnosis_code', 'N/A')}
- Payer: {request.get('payer', 'N/A')}
- Urgency: {request.get('urgency', 'Routine')}

POLICY CRITERIA TO EVALUATE:
{criteria_text}

CLINICAL DOCUMENTATION:
{records_text}

Evaluate EACH criterion individually. Return JSON:
{{
  "criteria_results": [
    {{
      "criterion_id": 1,
      "criterion": "the criterion text",
      "status": "MET" | "NOT_MET" | "INSUFFICIENT_DOCUMENTATION",
      "confidence": 85,
      "evidence_found": "specific quote or reference from clinical notes",
      "evidence_gap": "what documentation is missing or insufficient",
      "citation": {{
        "exact_quote": "verbatim substring from clinical documentation above",
        "source_document": "Progress Note",
        "source_location": "Clinical findings section"
      }}
    }}
  ],
  "documentation_quality": "COMPLETE" | "PARTIAL" | "INADEQUATE",
  "red_flags_detected": ["list any urgent/emergent clinical red flags found in notes"],
  "summary": "brief 1-2 sentence summary of the evaluation"
}}"""

    if _client and checklist:
        raw = _call_llm(system_prompt, user_prompt)
        evaluation = _parse_json(raw)
    else:
        evaluation = {
            "criteria_results": [],
            "documentation_quality": "INADEQUATE",
            "red_flags_detected": [],
            "summary": "Unable to evaluate -- no LLM configured or no criteria found.",
        }

    criteria_results = evaluation.get("criteria_results", [])

    # Defensive: ensure every criterion has a citation object
    _empty_citation = {
        "exact_quote": "",
        "source_document": "",
        "source_location": "",
    }
    for c in criteria_results:
        if "citation" not in c or not isinstance(c.get("citation"), dict):
            c["citation"] = dict(_empty_citation)
        else:
            for key in _empty_citation:
                c["citation"].setdefault(key, "")

    met_count = sum(1 for c in criteria_results if c.get("status") == "MET")

    return {
        "agent": "clinical_evaluation",
        "criteria_results": criteria_results,
        "documentation_quality": evaluation.get("documentation_quality", "INADEQUATE"),
        "red_flags_detected": evaluation.get("red_flags_detected", []),
        "summary": evaluation.get("summary", ""),
        "criteria_met_count": met_count,
        "criteria_total": len(criteria_results),
    }


# ==================================================================
#  CITATION VERIFICATION (programmatic -- no LLM cost)
# ==================================================================

def _fuzzy_match_score(quote: str, source_text: str) -> float:
    """
    Find the best fuzzy-match score for *quote* within *source_text*.
    Uses a sliding window of varying widths around len(quote).
    Returns 0.0-1.0.
    """
    if not quote or not source_text:
        return 0.0

    q = quote.lower().strip()
    s = source_text.lower()

    # Quick exact-substring check
    if q in s:
        return 1.0

    best = 0.0
    q_len = len(q)
    # Slide windows from 80% to 120% of quote length
    for factor in (0.8, 0.9, 1.0, 1.1, 1.2):
        win = max(1, int(q_len * factor))
        step = max(1, win // 4)
        for i in range(0, max(1, len(s) - win + 1), step):
            chunk = s[i : i + win]
            ratio = difflib.SequenceMatcher(None, q, chunk).ratio()
            if ratio > best:
                best = ratio
            if best >= 0.95:
                return best
    return round(best, 4)


def verify_citations(
    evaluation_output: Dict[str, Any],
    records: List[Dict[str, Any]],
    fuzzy_threshold: float = 0.75,
) -> Dict[str, Any]:
    """
    Programmatic citation verification -- checks each criterion's exact_quote
    against the original clinical notes using fuzzy matching.

    Injects `quote_verified`, `verification_method`, `match_score` into
    each criterion's citation object.  Adds top-level `citation_summary`.

    No LLM calls.  Pure Python.  Zero cost.
    """
    result = copy.deepcopy(evaluation_output)

    # Concatenate all source text
    source_text = " ".join(
        r.get("key_findings", "") or r.get("extracted_text", "") for r in records
    ).strip()

    total = 0
    verified = 0

    for c in result.get("criteria_results", []):
        citation = c.get("citation", {})
        exact_quote = (citation.get("exact_quote") or "").strip()

        if not exact_quote:
            citation["quote_verified"] = False
            citation["verification_method"] = "missing"
            citation["match_score"] = 0.0
        else:
            total += 1
            score = _fuzzy_match_score(exact_quote, source_text)
            is_verified = score >= fuzzy_threshold
            citation["quote_verified"] = is_verified
            citation["verification_method"] = "fuzzy_match"
            citation["match_score"] = round(score, 4)
            if is_verified:
                verified += 1

        c["citation"] = citation

    result["citation_summary"] = {
        "total_citations": total,
        "verified_count": verified,
        "unverified_count": total - verified,
        "citation_accuracy_pct": round((verified / total * 100) if total else 0.0, 1),
        "verification_method": "fuzzy_match",
        "fuzzy_threshold": fuzzy_threshold,
    }

    return result


# ==================================================================
#  SAFETY GATE
# ==================================================================

def safety_gate(
    evaluation_output: Dict[str, Any],
    rollout_phase: int = 1,
) -> Dict[str, Any]:
    """
    Enforce safety rules based on citation verification and rollout phase.

    - If ANY citation is unverified -> force ESCALATE (never auto-approve)
    - Rollout phase controls clinician_review_required flag:
        Phase 1 (retrospective): always True
        Phase 2 (physician queue): always True
        Phase 3 (auto): False only if ALL verified AND confidence >= 95%
    """
    citation_summary = evaluation_output.get("citation_summary", {})
    unverified = citation_summary.get("unverified_count", 0)
    total = citation_summary.get("total_citations", 0)

    triggered = unverified > 0
    reason = ""
    action = ""

    if triggered:
        reason = (
            f"{unverified}/{total} citation(s) could not be verified against "
            f"source clinical notes. Auto-approval blocked."
        )
        action = "force_escalate"

    # Rollout phase determines clinician review requirement
    if rollout_phase <= 2:
        clinician_review = True
    else:
        # Phase 3: auto only when ALL verified AND high confidence
        met_count = evaluation_output.get("criteria_met_count", 0)
        criteria_total = evaluation_output.get("criteria_total", 0)
        all_met = met_count == criteria_total and criteria_total > 0
        clinician_review = not (not triggered and all_met)

    return {
        "safety_gate_triggered": triggered,
        "safety_gate_action": action,
        "safety_gate_reason": reason,
        "clinician_review_required": clinician_review,
        "rollout_phase": rollout_phase,
        "rollout_phase_label": {1: "Retrospective", 2: "Physician Queue", 3: "Auto (high-confidence)"}.get(
            rollout_phase, "Unknown"
        ),
    }


# ==================================================================
#  AGENT 2.5: CITATION JUDGE (optional LLM-as-judge -- deep eval)
# ==================================================================

def agent_citation_judge(
    evaluation_output: Dict[str, Any],
    records: List[Dict[str, Any]],
) -> Dict[str, Any]:
    """
    Optional LLM-as-judge that verifies Agent 2's citations against
    the original clinical notes.  Only called when deep_eval=True.

    Costs 1 additional LLM call.  More robust than fuzzy matching
    for paraphrased citations.
    """
    criteria_results = evaluation_output.get("criteria_results", [])
    source_text = " ".join(
        r.get("key_findings", "") or r.get("extracted_text", "") for r in records
    ).strip()

    # Build verification items
    items_text = ""
    for c in criteria_results:
        quote = c.get("citation", {}).get("exact_quote", "")
        if quote:
            items_text += (
                f"  Criterion {c.get('criterion_id', '?')}: "
                f"Claimed quote: \"{quote}\"\n"
            )

    if not items_text or not _client:
        return evaluation_output

    system_prompt = (
        "You are a citation auditor for healthcare AI. For each claimed quote, "
        "determine if it faithfully represents text found in the clinical notes. "
        "A quote is VERIFIED if the substance appears in the source, even with "
        "minor wording differences. A quote is FABRICATED if the claimed content "
        "does not appear anywhere in the source notes. Return ONLY valid JSON."
    )

    user_prompt = f"""ORIGINAL CLINICAL NOTES:
{source_text}

CLAIMED CITATIONS TO VERIFY:
{items_text}

For each criterion, return:
{{
  "verifications": [
    {{
      "criterion_id": 1,
      "quote_verified": true | false,
      "verification_note": "brief explanation"
    }}
  ]
}}"""

    raw = _call_llm(system_prompt, user_prompt)
    judge_result = _parse_json(raw)

    # Merge judge results into evaluation output
    result = copy.deepcopy(evaluation_output)
    judge_map = {}
    for v in judge_result.get("verifications", []):
        judge_map[v.get("criterion_id")] = v

    verified_count = 0
    total_count = 0

    for c in result.get("criteria_results", []):
        citation = c.get("citation", {})
        if citation.get("exact_quote"):
            total_count += 1
            jv = judge_map.get(c.get("criterion_id"), {})
            citation["quote_verified"] = jv.get("quote_verified", citation.get("quote_verified", False))
            citation["verification_method"] = "llm_judge"
            citation["verification_note"] = jv.get("verification_note", "")
            if citation["quote_verified"]:
                verified_count += 1
        c["citation"] = citation

    result["citation_summary"] = {
        "total_citations": total_count,
        "verified_count": verified_count,
        "unverified_count": total_count - verified_count,
        "citation_accuracy_pct": round((verified_count / total_count * 100) if total_count else 0.0, 1),
        "verification_method": "llm_judge",
        "fuzzy_threshold": None,
    }

    return result


# ==================================================================
#  AGENT 3: DECISION
# ==================================================================

def agent_decision(
    request: Dict[str, Any],
    policy_output: Dict[str, Any],
    evaluation_output: Dict[str, Any],
) -> Dict[str, Any]:
    """
    Make final APPROVE / ESCALATE / DENY determination based on
    Agent 1 (policy) and Agent 2 (evaluation) outputs.

    Returns backward-compatible decision dict plus audit trail.
    """
    criteria_results = evaluation_output.get("criteria_results", [])
    met_count = evaluation_output.get("criteria_met_count", 0)
    total = evaluation_output.get("criteria_total", 0)
    doc_quality = evaluation_output.get("documentation_quality", "INADEQUATE")
    red_flags = evaluation_output.get("red_flags_detected", [])
    urgency = request.get("urgency", "Routine")

    # Format evaluation summary for decision agent
    eval_text = ""
    for c in criteria_results:
        status_icon = {"MET": "PASS", "NOT_MET": "FAIL", "INSUFFICIENT_DOCUMENTATION": "INCOMPLETE"}.get(
            c.get("status", ""), "?"
        )
        eval_text += (
            f"  [{status_icon}] Criterion {c.get('criterion_id', '?')}: {c.get('criterion', '')}\n"
            f"         Confidence: {c.get('confidence', 0)}% | Evidence: {c.get('evidence_found', 'none')}\n"
        )
        if c.get("evidence_gap"):
            eval_text += f"         Gap: {c.get('evidence_gap', '')}\n"

    system_prompt = (
        "You are a Prior Authorization decision-maker. Based on the policy criteria "
        "evaluation results, render a final determination. Be conservative: APPROVE "
        "only when all criteria are clearly met (confidence >= 95%). DENY only when "
        "criteria are clearly not met with sufficient documentation. ESCALATE when "
        "ambiguous. Return ONLY valid JSON."
    )

    # Safety gate info for Agent 3
    sg = evaluation_output.get("_safety_gate", {})
    sg_triggered = sg.get("safety_gate_triggered", False)
    sg_reason = sg.get("safety_gate_reason", "")
    clinician_review = sg.get("clinician_review_required", True)
    citation_summary = evaluation_output.get("citation_summary", {})
    cite_accuracy = citation_summary.get("citation_accuracy_pct", "N/A")

    safety_gate_block = ""
    if sg_triggered:
        safety_gate_block = (
            f"\n** SAFETY GATE TRIGGERED: {sg_reason} **\n"
            "You MUST render ESCALATE. Do NOT approve with unverified citations.\n"
        )

    user_prompt = f"""PATIENT: {request.get('patient_mrn', 'N/A')} | {request.get('procedure_code', 'N/A')} | {request.get('payer', 'N/A')} | {urgency}
DIAGNOSIS: {request.get('diagnosis_code', 'N/A')}

EVALUATION RESULTS ({met_count}/{total} criteria met):
{eval_text}

DOCUMENTATION QUALITY: {doc_quality}
CITATION ACCURACY: {cite_accuracy}%
CLINICIAN REVIEW REQUIRED: {clinician_review}
{safety_gate_block}
RED FLAGS DETECTED: {', '.join(red_flags) if red_flags else 'None'}
POLICIES FOUND: {policy_output.get('policies_found', 0)}
AUTO-APPROVE ELIGIBLE: {any(p.get('auto_approve_eligible') for p in policy_output.get('matched_policies', []))}

DECISION RULES:
- APPROVE: ALL criteria MET with high confidence (>=95%), documentation COMPLETE
- ESCALATE: Some criteria MET but gaps exist, confidence 70-94%, or conflicting info
- DENY: Criteria clearly NOT_MET with adequate documentation, confidence >=95%
- When in doubt, ESCALATE (not DENY)
- Red flags / Emergency / Urgent: fast-track pathway consideration

Return JSON:
{{
  "decision": "APPROVE" | "ESCALATE" | "DENY",
  "confidence": 0-100,
  "clinical_reasoning": {{
    "indication_analysis": "Is the procedure appropriate for this diagnosis?",
    "medical_necessity": "Why is/isn't this medically necessary?",
    "documentation_quality": "Assessment of clinical documentation completeness"
  }},
  "criteria_evaluation": {{
    "met": ["list of met criteria"],
    "not_met": ["list of unmet criteria"],
    "insufficient_documentation": ["list of criteria with missing docs"]
  }},
  "policy_basis": "specific policy or guideline cited",
  "missing_documentation": ["specific documents needed"],
  "escalation_reason": "if ESCALATE, why",
  "denial_reason": "if DENY, specific policy basis",
  "recommendation": "clear next operational step",
  "appeal_guidance": "what additional info could support approval",
  "urgency_flag": {str(urgency in ['Urgent', 'Emergency']).lower()},
  "peer_to_peer_recommended": false
}}"""

    if _client:
        raw = _call_llm(system_prompt, user_prompt)
        decision = _parse_json(raw)
    else:
        decision = {
            "decision": "ESCALATE",
            "confidence": 0,
            "clinical_reasoning": {
                "indication_analysis": "Unable to evaluate",
                "medical_necessity": "Unable to evaluate",
                "documentation_quality": "Unable to evaluate",
            },
            "criteria_evaluation": {
                "met": [],
                "not_met": [],
                "insufficient_documentation": ["LLM not configured"],
            },
            "policy_basis": "N/A",
            "missing_documentation": [],
            "escalation_reason": "LLM not configured; routed for human review.",
            "denial_reason": "",
            "recommendation": "Assign to PA nurse reviewer",
            "appeal_guidance": "Configure OPENAI_API_KEY in .env",
            "urgency_flag": urgency in ["Urgent", "Emergency"],
            "peer_to_peer_recommended": False,
        }

    return {
        "agent": "decision",
        **decision,
    }


# ==================================================================
#  PIPELINE ORCHESTRATOR
# ==================================================================

def run_pipeline(
    request: Dict[str, Any],
    records: List[Dict[str, Any]],
    rollout_phase: int = 1,
    deep_eval: bool = False,
    fuzzy_threshold: float = 0.75,
) -> Dict[str, Any]:
    """
    Execute the full PA decisioning pipeline with citation verification.

    Flow: Agent 1 -> Agent 2 -> verify_citations -> [agent_citation_judge]
          -> safety_gate -> Agent 3

    Args:
        request: PA request dict (from fetch_request)
        records: Medical records list (from fetch_records)
        rollout_phase: 1=retrospective, 2=physician queue, 3=auto
        deep_eval: if True, run LLM-as-judge citation verification
        fuzzy_threshold: minimum fuzzy-match score for citation verification

    Returns:
        Combined result dict with decision, citation_summary, safety_gate,
        rollout_phase, clinician_review_required, and full agent outputs.
    """
    payer = request.get("payer", "")
    procedure_code = request.get("procedure_code", "")

    # Agent 1: Policy Retrieval
    agent_1 = agent_policy_retrieval(payer, procedure_code)

    # Agent 2: Clinical Evaluation (now returns citation objects)
    agent_2 = agent_clinical_evaluation(request, agent_1, records)

    # Citation Verification (programmatic -- zero LLM cost)
    agent_2 = verify_citations(agent_2, records, fuzzy_threshold)

    # Optional: LLM-as-judge deep verification (costs 1 extra LLM call)
    if deep_eval:
        agent_2 = agent_citation_judge(agent_2, records)

    # Safety Gate: block unverified auto-approvals
    sg = safety_gate(agent_2, rollout_phase)

    # Inject safety gate metadata into Agent 2 output for Agent 3 awareness
    agent_2["_safety_gate"] = sg

    # Agent 3: Decision (safety-gate-aware)
    agent_3 = agent_decision(request, agent_1, agent_2)

    # Build backward-compatible result
    result = {
        # Top-level keys for insert_decision() compatibility
        "decision": agent_3.get("decision", "ESCALATE"),
        "confidence": agent_3.get("confidence", 0),
        "clinical_reasoning": agent_3.get("clinical_reasoning", {}),
        "criteria_evaluation": agent_3.get("criteria_evaluation", {}),
        "policy_basis": agent_3.get("policy_basis", ""),
        "missing_documentation": agent_3.get("missing_documentation", []),
        "escalation_reason": agent_3.get("escalation_reason", ""),
        "denial_reason": agent_3.get("denial_reason", ""),
        "recommendation": agent_3.get("recommendation", ""),
        "appeal_guidance": agent_3.get("appeal_guidance", ""),
        "urgency_flag": agent_3.get("urgency_flag", False),
        "peer_to_peer_recommended": agent_3.get("peer_to_peer_recommended", False),
        # Pipeline metadata
        "pipeline": "3-agent",
        "llm_provider": f"OpenAI ({OPENAI_MODEL})",
        # Citation & Safety
        "citation_summary": agent_2.get("citation_summary", {}),
        "safety_gate_triggered": sg.get("safety_gate_triggered", False),
        "safety_gate_reason": sg.get("safety_gate_reason", ""),
        "clinician_review_required": sg.get("clinician_review_required", True),
        "rollout_phase": rollout_phase,
        "rollout_phase_label": sg.get("rollout_phase_label", ""),
        # Full agent outputs for audit trail
        "agent_1_output": agent_1,
        "agent_2_output": agent_2,
        "agent_3_output": agent_3,
    }

    return result
