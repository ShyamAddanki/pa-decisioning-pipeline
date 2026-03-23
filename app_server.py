# app_server.py
"""
FastAPI server for the PA Decisioning POC.
Exposes individual agent endpoints + full pipeline ingest.

    uvicorn app_server:app --reload --port 8000

All data is synthetic -- no real PHI. HIPAA-safe POC architecture.
"""

import time
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, field_validator
from typing import Any, Dict, List, Optional

from pre_auth_db import (
    init_db,
    insert_request,
    add_medical_record,
    fetch_request,
    fetch_records,
    match_policies,
    insert_decision,
)
from decisioning import decide
from pa_agents import (
    agent_policy_retrieval,
    agent_clinical_evaluation,
    agent_decision,
    verify_citations,
    safety_gate,
    reset_token_log,
    get_token_totals,
    OPENAI_MODEL,
)

app = FastAPI(
    title="PA Decisioning POC API",
    description="3-Agent Prior Authorization pipeline with individual agent endpoints. All data is synthetic.",
    version="2.0.0",
)

# CORS for local development (Streamlit default port + localhost variants)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:8501", "http://127.0.0.1:8501"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


class PARequestIn(BaseModel):
    patient_mrn: str
    procedure_code: str
    payer: str
    diagnosis_code: Optional[str] = None
    provider_npi: Optional[str] = None
    urgency: str = "Routine"
    doc_type: str = "Progress Note"
    key_findings: str = ""

    @field_validator("patient_mrn", "procedure_code", "payer")
    @classmethod
    def not_empty(cls, v: str, info) -> str:
        if not v or not v.strip():
            raise ValueError(f"{info.field_name} is required and cannot be empty")
        return v.strip()

    @field_validator("urgency")
    @classmethod
    def valid_urgency(cls, v: str) -> str:
        allowed = {"Routine", "Urgent", "Emergency"}
        if v not in allowed:
            raise ValueError(f"urgency must be one of: {', '.join(allowed)}")
        return v


@app.on_event("startup")
def _startup():
    init_db()


@app.get("/health")
def health():
    return {"status": "ok"}


@app.post("/pa/ingest")
def ingest(req: PARequestIn):
    try:
        request_id = insert_request(req.model_dump())
        add_medical_record(
            request_id, req.doc_type, extracted_text="", key_findings=req.key_findings
        )

        r = fetch_request(request_id)
        recs = fetch_records(request_id)
        policies = match_policies(req.payer, req.procedure_code)

        d = decide(r, policies, recs)
        insert_decision(request_id, d)

        return {"request_id": request_id, "decision": d}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# ====================================================================
#  AGENT ENDPOINT PYDANTIC MODELS
# ====================================================================

class Agent1Request(BaseModel):
    """Input for Agent 1: Policy Retrieval."""
    payer: str
    procedure_code: str

    @field_validator("payer", "procedure_code")
    @classmethod
    def not_blank(cls, v: str, info) -> str:
        if not v or not v.strip():
            raise ValueError(f"{info.field_name} is required")
        return v.strip()


class MedicalRecord(BaseModel):
    document_type: str = "Progress Note"
    key_findings: str = ""


class Agent2Request(BaseModel):
    """Input for Agent 2: Clinical Evaluation."""
    request: Dict[str, Any]
    policy_output: Dict[str, Any]
    records: List[MedicalRecord] = []


class Agent3Request(BaseModel):
    """Input for Agent 3: Decision."""
    request: Dict[str, Any]
    policy_output: Dict[str, Any]
    evaluation_output: Dict[str, Any]


class PipelineRequest(BaseModel):
    """Input for the full 3-agent pipeline in one call."""
    patient_mrn: str
    procedure_code: str
    payer: str
    diagnosis_code: Optional[str] = None
    provider_npi: Optional[str] = None
    urgency: str = "Routine"
    records: List[MedicalRecord] = []
    rollout_phase: int = 1
    deep_eval: bool = False

    @field_validator("patient_mrn", "procedure_code", "payer")
    @classmethod
    def not_blank(cls, v: str, info) -> str:
        if not v or not v.strip():
            raise ValueError(f"{info.field_name} is required")
        return v.strip()


class VerifyCitationsRequest(BaseModel):
    """Input for standalone citation verification."""
    evaluation_output: Dict[str, Any]
    records: List[MedicalRecord] = []
    fuzzy_threshold: float = 0.75


# ====================================================================
#  AGENT 1: POLICY RETRIEVAL ENDPOINT
# ====================================================================

@app.post("/agent1/retrieve-policy", tags=["Agents"])
def agent1_retrieve_policy(body: Agent1Request):
    """
    **Agent 1 -- Policy Retrieval**

    Matches payer policy from DB and uses LLM to extract a numbered
    criteria checklist.

    Input: `{ "payer": "Aetna", "procedure_code": "MRI_LUMBAR" }`

    Returns: policy matches, criteria checklist, payer rules, guidelines.
    """
    try:
        reset_token_log()
        t0 = time.time()
        result = agent_policy_retrieval(body.payer, body.procedure_code)
        latency = round(time.time() - t0, 2)
        tokens = get_token_totals()
        return {
            "agent": "policy_retrieval",
            "model": OPENAI_MODEL,
            "latency_s": latency,
            "tokens": tokens,
            "result": result,
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Agent 1 error: {e}")


# ====================================================================
#  AGENT 2: CLINICAL EVALUATION ENDPOINT
# ====================================================================

@app.post("/agent2/match-evidence", tags=["Agents"])
def agent2_match_evidence(body: Agent2Request):
    """
    **Agent 2 -- Clinical Evaluation**

    Evaluates each policy criterion against the patient's clinical
    notes. Requires Agent 1 output as `policy_output`.

    Input: `{ "request": {...}, "policy_output": {...}, "records": [...] }`

    Returns: per-criterion MET/NOT_MET/INSUFFICIENT status with evidence.
    """
    try:
        reset_token_log()
        t0 = time.time()
        records_dicts = [r.model_dump() for r in body.records]
        result = agent_clinical_evaluation(body.request, body.policy_output, records_dicts)
        # Run citation verification on Agent 2 output
        result = verify_citations(result, records_dicts)
        latency = round(time.time() - t0, 2)
        tokens = get_token_totals()
        return {
            "agent": "clinical_evaluation",
            "model": OPENAI_MODEL,
            "latency_s": latency,
            "tokens": tokens,
            "result": result,
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Agent 2 error: {e}")


# ====================================================================
#  AGENT 3: DECISION ENDPOINT
# ====================================================================

@app.post("/agent3/decide", tags=["Agents"])
def agent3_decide(body: Agent3Request):
    """
    **Agent 3 -- Decision**

    Renders APPROVE / ESCALATE / DENY with full audit trail.
    Requires Agent 1 output as `policy_output` and Agent 2 output
    as `evaluation_output`.

    Input: `{ "request": {...}, "policy_output": {...}, "evaluation_output": {...} }`

    Returns: decision, confidence, clinical reasoning, criteria evaluation.
    """
    try:
        reset_token_log()
        t0 = time.time()
        result = agent_decision(body.request, body.policy_output, body.evaluation_output)
        latency = round(time.time() - t0, 2)
        tokens = get_token_totals()
        return {
            "agent": "decision",
            "model": OPENAI_MODEL,
            "latency_s": latency,
            "tokens": tokens,
            "result": result,
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Agent 3 error: {e}")


# ====================================================================
#  FULL PIPELINE (all 3 agents in one call)
# ====================================================================

@app.post("/pipeline/run", tags=["Pipeline"])
def run_full_pipeline(body: PipelineRequest):
    """
    **Full 3-Agent Pipeline**

    Runs Agent 1 -> Agent 2 -> Agent 3 sequentially and returns the
    combined result with per-agent outputs and token/cost metrics.
    """
    from pa_agents import run_pipeline

    try:
        reset_token_log()
        t0 = time.time()

        request_dict = {
            "patient_mrn": body.patient_mrn,
            "procedure_code": body.procedure_code,
            "payer": body.payer,
            "diagnosis_code": body.diagnosis_code or "",
            "provider_npi": body.provider_npi or "",
            "urgency": body.urgency,
        }
        records_dicts = [r.model_dump() for r in body.records]

        result = run_pipeline(
            request_dict, records_dicts,
            rollout_phase=body.rollout_phase,
            deep_eval=body.deep_eval,
        )
        latency = round(time.time() - t0, 2)
        tokens = get_token_totals()

        return {
            "pipeline": "3-agent",
            "model": OPENAI_MODEL,
            "latency_s": latency,
            "tokens": tokens,
            "result": result,
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Pipeline error: {e}")


# ====================================================================
#  CITATION VERIFICATION ENDPOINT
# ====================================================================

@app.post("/pipeline/verify-citations", tags=["Pipeline"])
def verify_citations_endpoint(body: VerifyCitationsRequest):
    """
    **Standalone Citation Verification**

    Runs fuzzy-match citation verification on an Agent 2 evaluation output.
    Returns the evaluation with `quote_verified`, `match_score`, and
    `citation_summary` injected.
    """
    try:
        records_dicts = [r.model_dump() for r in body.records]
        result = verify_citations(
            body.evaluation_output, records_dicts,
            fuzzy_threshold=body.fuzzy_threshold,
        )
        gate = safety_gate(result)
        result["safety_gate_triggered"] = gate["safety_gate_triggered"]
        result["safety_gate_action"] = gate.get("safety_gate_action", "none")
        result["clinician_review_required"] = gate["clinician_review_required"]
        return {"result": result}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Verification error: {e}")
