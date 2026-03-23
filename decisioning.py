# decisioning.py

import json
import os
from typing import Any, Dict, List, Optional

from dotenv import load_dotenv
from openai import OpenAI

load_dotenv(os.path.join(os.path.dirname(__file__), ".env"), override=True)

# OpenAI config
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY", "")
OPENAI_MODEL = os.getenv("OPENAI_MODEL", "gpt-5.2")

# Initialize client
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


def _get_procedure_guidelines(procedure_code: str) -> str:
    """Return clinical guidelines for common procedure types."""
    guidelines = {
        "MRI_LUMBAR": """
LUMBAR MRI MEDICAL NECESSITY CRITERIA:
- Failed conservative therapy: Minimum 4-6 weeks of documented treatment (physical therapy, NSAIDs, muscle relaxants)
- Red flag symptoms requiring urgent imaging: saddle anesthesia, progressive neurological deficit, bowel/bladder dysfunction, suspected cauda equina
- Radiculopathy with correlating exam findings (positive straight leg raise, dermatomal sensory loss, motor weakness)
- Recent physical examination documented within 30 days
- No prior lumbar MRI within 12 months unless new symptoms or progression
- For chronic pain: psychological evaluation may be required per some payers""",
        "CT_HEAD": """
CT HEAD MEDICAL NECESSITY CRITERIA:
- Acute trauma with loss of consciousness, amnesia, or focal neurological signs
- New onset severe headache (thunderclap) concerning for subarachnoid hemorrhage
- Suspected stroke with acute neurological deficit (within treatment window)
- Altered mental status without clear metabolic cause
- Focal neurological findings on examination
- Follow-up of known intracranial pathology
- Pre-operative planning for neurosurgical procedures""",
        "PT_KNEE": """
PHYSICAL THERAPY (KNEE) MEDICAL NECESSITY CRITERIA:
- Documented functional limitation or mobility impairment
- Specific diagnosis requiring rehabilitation (post-surgical, injury, osteoarthritis)
- Measurable treatment goals with expected improvement timeline
- Physician referral with diagnosis and clinical indication
- For post-operative: within appropriate window from surgery date
- Prior therapy history and response (if applicable)
- Home exercise program compliance documentation""",
        "SURG_ORTHO": """
ORTHOPEDIC SURGERY MEDICAL NECESSITY CRITERIA:
- Failed conservative management: 6-12 weeks of documented non-operative treatment
- Imaging confirmation of pathology correlating with clinical presentation
- Functional impairment affecting activities of daily living
- BMI requirements may apply (typically <40 for elective joint replacement)
- Medical clearance and optimization of comorbidities
- For joint replacement: documented arthritis severity (Kellgren-Lawrence grade)
- Tobacco cessation documentation if applicable
- No active infection at surgical site""",
        "CARDIAC_CATH": """
DIAGNOSTIC CARDIAC CATHETERIZATION MEDICAL NECESSITY CRITERIA:
- Abnormal non-invasive cardiac testing: stress test with ST depression ≥1mm, nuclear perfusion defect ≥10%, stress echo wall motion abnormality, CCTA ≥50% stenosis, or CAC score ≥400
- Clinical symptoms: exertional chest pain/anginal equivalent, new-onset heart failure (EF <40%), sustained ventricular arrhythmia (VT/VF), or syncope with suspected cardiac etiology
- Cardiac risk factors: at least 2 of HTN, DM, dyslipidemia, tobacco use, family history of premature CAD, obesity (BMI ≥30), CKD (eGFR <60)
- No absolute contraindications: active bleeding/coagulopathy (INR >3.0), severe contrast allergy without premedication, acute renal failure (Cr >4.0), patient refusal
- Provider documentation: ECG within 7 days, echocardiogram within 90 days with EF, non-invasive stress test results, current medication list
- Exception: non-invasive testing waived for ACS (STEMI, NSTEMI, unstable angina with dynamic ECG changes)""",
    }
    return guidelines.get(
        procedure_code,
        "No specific guidelines available for this procedure code. Apply general medical necessity principles.",
    )


def _get_payer_rules(payer: str) -> str:
    """Return payer-specific rules and tendencies."""
    payer_info = {
        "Aetna": """
AETNA SPECIFIC CONSIDERATIONS:
- Clinical Policy Bulletins (CPBs) govern most decisions
- Strict documentation requirements for advanced imaging
- Prefers step therapy compliance documentation
- Electronic submission preferred via Availity
- Appeals must cite specific CPB criteria""",
        "United": """
UNITEDHEALTHCARE SPECIFIC CONSIDERATIONS:
- Uses InterQual and MCG criteria for many determinations
- Prior authorization list updated quarterly - verify current requirements
- Gold Card program may exempt certain providers
- Strict timely filing requirements (90 days)
- Advance Notification vs Prior Auth distinction important""",
        "BCBS": """
BLUE CROSS BLUE SHIELD SPECIFIC CONSIDERATIONS:
- Policies vary by state/plan - verify specific plan requirements
- Medical Policy Reference Manual governs decisions
- May require peer-to-peer for certain denials
- Some plans use eviCore for specialty management
- FEP (Federal Employee Program) has separate criteria""",
        "Cigna": """
CIGNA SPECIFIC CONSIDERATIONS:
- Coverage Policy documents available online
- EviCore manages radiology and cardiology PAs
- Collaborative Accountable Care may have reduced PA requirements
- Clinical rationale documentation highly valued
- 15-day standard review, 72-hour urgent review""",
    }
    return payer_info.get(
        payer, "Standard commercial payer - apply general medical necessity criteria."
    )


def build_prompt(
    request: Dict[str, Any],
    policies: List[Dict[str, Any]],
    records: List[Dict[str, Any]],
) -> str:
    procedure_code = request.get("procedure_code", "")
    payer = request.get("payer", "")
    urgency = request.get("urgency", "Routine")

    return f"""You are an expert Prior Authorization (PA) Clinical Reviewer with deep expertise in:
- CMS medical necessity guidelines and coverage determinations
- Commercial payer coverage policies and clinical criteria
- Clinical documentation requirements and evidence evaluation
- HIPAA compliance and patient safety considerations
- InterQual, MCG, and payer-specific clinical criteria

Your role is to make fair, consistent, and clinically sound PA determinations while:
- Protecting patient access to medically necessary care
- Ensuring appropriate utilization of healthcare resources
- Maintaining regulatory compliance
- Providing clear, actionable feedback

═══════════════════════════════════════════════════════════════
                    PRIOR AUTHORIZATION REQUEST
═══════════════════════════════════════════════════════════════

PATIENT & REQUEST INFORMATION:
┌─────────────────────────────────────────────────────────────┐
│ Patient MRN:     {request.get('patient_mrn', 'N/A')}
│ Procedure:       {procedure_code}
│ Diagnosis (ICD): {request.get('diagnosis_code', 'N/A')}
│ Payer:           {payer}
│ Provider NPI:    {request.get('provider_npi', 'N/A')}
│ Urgency:         {urgency}
└─────────────────────────────────────────────────────────────┘

CLINICAL GUIDELINES FOR {procedure_code}:
{_get_procedure_guidelines(procedure_code)}

PAYER-SPECIFIC INFORMATION ({payer}):
{_get_payer_rules(payer)}

MATCHED COVERAGE POLICIES:
{_format_policies(policies)}

SUBMITTED MEDICAL RECORD EVIDENCE:
{_format_records(records)}

═══════════════════════════════════════════════════════════════
                    CLINICAL REVIEW PROCESS
═══════════════════════════════════════════════════════════════

Perform your review using this structured approach:

**STEP 1: CLINICAL INDICATION ANALYSIS**
- Is the diagnosis code appropriate for the requested procedure?
- Does the clinical presentation support medical necessity?
- Are there any red flags or urgent clinical indicators?

**STEP 2: POLICY CRITERIA MATCHING**
- Which specific policy criteria apply to this request?
- Evaluate each criterion: MET, NOT MET, or INSUFFICIENT DOCUMENTATION
- Note any payer-specific requirements

**STEP 3: DOCUMENTATION SUFFICIENCY ASSESSMENT**
- Is the clinical documentation complete and current?
- Are required elements present (exam findings, prior treatments, test results)?
- What specific documentation gaps exist, if any?

**STEP 4: MEDICAL NECESSITY DETERMINATION**
- Does the evidence support that this service is medically necessary?
- Is this the appropriate level/type of service for the condition?
- Have conservative/step therapy requirements been met?

**STEP 5: FINAL DETERMINATION**
Apply these decision thresholds:

► APPROVE (Auto-authorization):
  - ALL required policy criteria are clearly documented and met
  - Medical necessity is unambiguous
  - No documentation gaps
  - Confidence level ≥ 95%
  - {"URGENT PATHWAY: Expedite for " + urgency + " request" if urgency in ["Urgent", "Emergency"] else ""}

► ESCALATE (Physician Review Required):
  - Some criteria met but documentation incomplete
  - Clinical judgment needed for edge cases
  - Confidence level 70-94%
  - Complex case requiring peer-to-peer discussion
  - Conflicting clinical information

► DENY (Coverage Not Met):
  - Policy explicitly excludes this service/indication
  - Required criteria clearly NOT met despite adequate documentation
  - Experimental/investigational per policy
  - Confidence level ≥ 95% that criteria are not met
  - NOTE: Denial requires clear policy basis - when in doubt, ESCALATE

═══════════════════════════════════════════════════════════════
                    RESPONSE FORMAT
═══════════════════════════════════════════════════════════════

Return ONLY valid JSON (no markdown, no explanation outside JSON):

{{
  "decision": "APPROVE" | "ESCALATE" | "DENY",
  "confidence": <0-100>,
  "clinical_reasoning": {{
    "indication_analysis": "<Is the procedure clinically appropriate for this diagnosis?>",
    "medical_necessity": "<Why is/isn't this service medically necessary?>",
    "documentation_quality": "<Assessment of submitted clinical documentation>"
  }},
  "criteria_evaluation": {{
    "met": ["<List each specific criterion that IS satisfied>"],
    "not_met": ["<List each specific criterion that is NOT satisfied>"],
    "insufficient_documentation": ["<List criteria that cannot be evaluated due to missing docs>"]
  }},
  "policy_basis": "<Specific policy ID or guideline supporting this decision>",
  "missing_documentation": ["<Specific documents or information needed>"],
  "escalation_reason": "<If ESCALATE: specific reason requiring physician review>",
  "denial_reason": "<If DENY: specific policy-based reason for non-coverage>",
  "recommendation": "<Clear next step: what should happen next?>",
  "appeal_guidance": "<If DENY/ESCALATE: what additional info could support approval?>",
  "urgency_flag": {str(urgency in ["Urgent", "Emergency"]).lower()},
  "peer_to_peer_recommended": <true if complex case warrants P2P discussion, else false>
}}""".strip()


def _parse_json_response(raw: str) -> Dict[str, Any]:
    """Parse JSON from LLM response, handling extra text."""
    try:
        return json.loads(raw)
    except Exception:
        start = raw.find("{")
        end = raw.rfind("}")
        if start != -1 and end != -1 and end > start:
            return json.loads(raw[start : end + 1])
        raise


def decide_legacy(
    request: Dict[str, Any],
    policies: List[Dict[str, Any]],
    records: List[Dict[str, Any]],
) -> Dict[str, Any]:
    """
    Legacy single-prompt PA decisioning using OpenAI GPT.
    Kept as fallback; new code should use decide() which runs the 3-agent pipeline.
    """
    if _client is None:
        return {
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
            "escalation_reason": "OpenAI API not configured; routed for human review.",
            "denial_reason": "",
            "recommendation": "Assign to PA nurse reviewer",
            "appeal_guidance": "Configure OPENAI_API_KEY in .env file",
            "urgency_flag": False,
            "peer_to_peer_recommended": False,
            "llm_provider": "none",
        }

    prompt = build_prompt(request, policies, records)

    resp = _client.chat.completions.create(
        model=OPENAI_MODEL,
        messages=[{"role": "user", "content": prompt}],
        temperature=0.2,
    )
    raw = resp.choices[0].message.content.strip()

    result = _parse_json_response(raw)
    result["llm_provider"] = f"OpenAI ({OPENAI_MODEL})"
    return result


def decide(
    request: Dict[str, Any],
    policies: List[Dict[str, Any]],
    records: List[Dict[str, Any]],
    rollout_phase: int = 1,
    deep_eval: bool = False,
) -> Dict[str, Any]:
    """
    Run PA decisioning via the 3-agent pipeline (Policy Retrieval ->
    Clinical Evaluation -> Decision) with citation verification and safety gate.

    Accepts the same (request, policies, records) signature for backward
    compatibility. The policies arg is unused because Agent 1 fetches
    policies internally, but it keeps the call-site unchanged.
    """
    from pa_agents import run_pipeline
    return run_pipeline(request, records, rollout_phase=rollout_phase, deep_eval=deep_eval)
