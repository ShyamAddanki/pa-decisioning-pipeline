# db.py

import sqlite3
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple
from openai import OpenAI
import os
from dotenv import load_dotenv

DB_PATH = Path("pa_decisioning.db")
client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))

load_dotenv()
api_token = os.getenv("api_token")
ad_obj_id = os.getenv("ad_object_id")
url = os.getenv("url")

SCHEMA_SQL = """
PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS pa_requests (
  request_id INTEGER PRIMARY KEY AUTOINCREMENT,
  patient_mrn TEXT NOT NULL,
  procedure_code TEXT NOT NULL,
  diagnosis_code TEXT,
  provider_npi TEXT,
  payer TEXT NOT NULL,
  urgency TEXT DEFAULT 'Routine',
  request_date TEXT,
  status TEXT DEFAULT 'Pending',
  decision_reason TEXT,
  created_at TEXT DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS clinical_policies (
  policy_id INTEGER PRIMARY KEY AUTOINCREMENT,
  payer TEXT NOT NULL,
  procedure_code TEXT NOT NULL,
  policy_text TEXT NOT NULL,
  criteria_summary TEXT,
  auto_approve_eligible INTEGER DEFAULT 0
);

CREATE TABLE IF NOT EXISTS medical_records (
  record_id INTEGER PRIMARY KEY AUTOINCREMENT,
  request_id INTEGER NOT NULL,
  document_type TEXT NOT NULL,
  extracted_text TEXT,
  key_findings TEXT,
  FOREIGN KEY (request_id) REFERENCES pa_requests(request_id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS decisions (
  decision_id INTEGER PRIMARY KEY AUTOINCREMENT,
  request_id INTEGER NOT NULL,
  decision TEXT NOT NULL, -- APPROVE | ESCALATE | DENY
  confidence_score REAL,
  reasoning TEXT,
  criteria_met TEXT,
  criteria_missing TEXT,
  missing_documentation TEXT,
  escalation_reason TEXT,
  recommendation TEXT,
  human_reviewer TEXT,
  final_decision TEXT,
  decided_at TEXT DEFAULT CURRENT_TIMESTAMP,
  FOREIGN KEY (request_id) REFERENCES pa_requests(request_id) ON DELETE CASCADE
);

CREATE INDEX IF NOT EXISTS idx_policies_payer_proc ON clinical_policies(payer, procedure_code);
CREATE INDEX IF NOT EXISTS idx_records_request ON medical_records(request_id);
CREATE INDEX IF NOT EXISTS idx_decisions_request ON decisions(request_id);
"""


def get_conn() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db() -> None:
    conn = get_conn()
    try:
        conn.executescript(SCHEMA_SQL)
        conn.commit()
    finally:
        conn.close()


def insert_request(payload: Dict[str, Any]) -> int:
    conn = get_conn()
    try:
        cur = conn.cursor()
        cur.execute(
            """
            INSERT INTO pa_requests (patient_mrn, procedure_code, diagnosis_code, provider_npi, payer, urgency, request_date)
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (
                payload["patient_mrn"],
                payload["procedure_code"],
                payload.get("diagnosis_code"),
                payload.get("provider_npi"),
                payload["payer"],
                payload.get("urgency", "Routine"),
                payload.get("request_date"),
            ),
        )
        conn.commit()
        return int(cur.lastrowid)
    finally:
        conn.close()


def add_medical_record(
    request_id: int,
    document_type: str,
    extracted_text: str = "",
    key_findings: str = "",
) -> None:
    conn = get_conn()
    try:
        conn.execute(
            """
            INSERT INTO medical_records (request_id, document_type, extracted_text, key_findings)
            VALUES (?, ?, ?, ?)
            """,
            (request_id, document_type, extracted_text, key_findings),
        )
        conn.commit()
    finally:
        conn.close()


def fetch_request(request_id: int) -> Optional[Dict[str, Any]]:
    conn = get_conn()
    try:
        row = conn.execute(
            "SELECT * FROM pa_requests WHERE request_id = ?", (request_id,)
        ).fetchone()
        return dict(row) if row else None
    finally:
        conn.close()


def fetch_records(request_id: int) -> List[Dict[str, Any]]:
    conn = get_conn()
    try:
        rows = conn.execute(
            "SELECT * FROM medical_records WHERE request_id = ? ORDER BY record_id DESC",
            (request_id,),
        ).fetchall()
        return [dict(r) for r in rows]
    finally:
        conn.close()


def match_policies(payer: str, procedure_code: str) -> List[Dict[str, Any]]:
    conn = get_conn()
    try:
        rows = conn.execute(
            """
            SELECT * FROM clinical_policies
            WHERE payer = ? AND procedure_code = ?
            ORDER BY auto_approve_eligible DESC, policy_id DESC
            """,
            (payer, procedure_code),
        ).fetchall()
        return [dict(r) for r in rows]
    finally:
        conn.close()


def insert_decision(request_id: int, d: Dict[str, Any]) -> None:
    conn = get_conn()
    try:
        conn.execute(
            """
            INSERT INTO decisions
              (request_id, decision, confidence_score, reasoning, criteria_met, criteria_missing,
               missing_documentation, escalation_reason, recommendation)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                request_id,
                d.get("decision"),
                float(d.get("confidence", 0)),
                d.get("reasoning", ""),
                ", ".join(d.get("criteria_met", []) or []),
                ", ".join(d.get("criteria_missing", []) or []),
                ", ".join(d.get("missing_documentation", []) or []),
                d.get("escalation_reason", ""),
                d.get("recommendation", ""),
            ),
        )
        conn.execute(
            "UPDATE pa_requests SET status = ?, decision_reason = ? WHERE request_id = ?",
            (d.get("decision"), d.get("reasoning", "")[:240], request_id),
        )
        conn.commit()
    finally:
        conn.close()


def list_recent_decisions(limit: int = 25) -> List[Dict[str, Any]]:
    conn = get_conn()
    try:
        rows = conn.execute(
            """
            SELECT r.request_id, r.patient_mrn, r.procedure_code, r.payer, r.urgency, r.status,
                   d.decision, d.confidence_score, d.decided_at
            FROM pa_requests r
            LEFT JOIN decisions d ON r.request_id = d.request_id
            ORDER BY COALESCE(d.decided_at, r.created_at) DESC
            LIMIT ?
            """,
            (limit,),
        ).fetchall()
        return [dict(r) for r in rows]
    finally:
        conn.close()


def fetch_decision_detail(request_id: int) -> Optional[Dict[str, Any]]:
    conn = get_conn()
    try:
        row = conn.execute(
            "SELECT * FROM decisions WHERE request_id = ? ORDER BY decision_id DESC LIMIT 1",
            (request_id,),
        ).fetchone()
        return dict(row) if row else None
    finally:
        conn.close()
