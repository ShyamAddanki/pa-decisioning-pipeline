# decisioning.py

import json
import os
from typing import Any, Dict, List, Optional

from dotenv import load_dotenv
from openai import OpenAI

load_dotenv()

OPENAI_API_KEY = os.getenv("OPENAI_API_KEY", "")
OPENAI_MODEL = os.getenv("OPENAI_MODEL", "gpt-5.1")

_client: Optional[OpenAI] = OpenAI(api_key=OPENAI_API_KEY) if OPENAI_API_KEY else None


def _format_policies(policies: List[Dict[str, Any]]) -> str:
    if not policies:
        return "No matching policy found."
    out = []
    for p in policies:
        out.append(
            f"- Policy {p['policy_id']} (auto_approve_eligible={p.get('auto_approve_eligible',0)}): "
            f"{p.get('criteria_summary') or p.get('policy_text','')[:400]}"
        )
    return "\n".join(out)


def _format_records(records: List[Dict[str, Any]]) -> str:
    if not records:
        return "No medical record evidence provided."
    out = []
    for r in records:
        out.append(
            f"- {r.get('document_type')}: key_findings={r.get('key_findings','')[:300]}"
        )
    return "\n".join(out)


def build_prompt(
    request: Dict[str, Any],
    policies: List[Dict[str, Any]],
    records: List[Dict[str, Any]],
) -> str:
    return f"""
You are a Prior Authorization decisioning assistant. You must be conservative and safe.

PA REQUEST:
- procedure_code: {request.get('procedure_code')}
- diagnosis_code: {request.get('diagnosis_code')}
- payer: {request.get('payer')}
- urgency: {request.get('urgency')}

APPLICABLE POLICIES:
{_format_policies(policies)}

MEDICAL RECORD EVIDENCE:
{_format_records(records)}

DECISION RULES:
- APPROVE only if ALL required criteria are met AND confidence >= 95.
- ESCALATE if missing key documentation OR confidence between 70 and 94 OR ambiguity exists.
- DENY only if the policy clearly disallows the request AND confidence >= 95.
- If there is no matching policy, default to ESCALATE.

Return ONLY valid JSON in exactly this shape:
{{
  "decision": "APPROVE" | "ESCALATE" | "DENY",
  "confidence": 0-100,
  "reasoning": "short, clear justification",
  "criteria_met": ["..."],
  "criteria_missing": ["..."],
  "missing_documentation": ["..."],
  "escalation_reason": "if ESCALATE, why",
  "recommendation": "next operational step"
}}
""".strip()


def decide(
    request: Dict[str, Any],
    policies: List[Dict[str, Any]],
    records: List[Dict[str, Any]],
) -> Dict[str, Any]:
    if _client is None:
        # fallback without LLM
        return {
            "decision": "ESCALATE",
            "confidence": 0,
            "reasoning": "LLM not configured; routed for human review.",
            "criteria_met": [],
            "criteria_missing": ["LLM not configured"],
            "missing_documentation": [],
            "escalation_reason": "System not configured",
            "recommendation": "Assign to PA nurse reviewer",
        }

    prompt = build_prompt(request, policies, records)

    resp = _client.chat.completions.create(
        model=OPENAI_MODEL,
        messages=[{"role": "user", "content": prompt}],
        temperature=0.2,
    )
    raw = resp.choices[0].message.content.strip()

    # best-effort JSON parse
    try:
        return json.loads(raw)
    except Exception:
        # If model returns extra text, extract JSON block
        start = raw.find("{")
        end = raw.rfind("}")
        if start != -1 and end != -1 and end > start:
            return json.loads(raw[start : end + 1])
        raise
