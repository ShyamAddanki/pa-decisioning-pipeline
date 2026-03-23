# app_streamlit.py

import glob
import json
import re

import streamlit as st
import pandas as pd
import requests
import streamlit.components.v1 as components
import plotly.graph_objects as go

from pre_auth_db import (
    init_db,
    insert_request,
    add_medical_record,
    list_recent_decisions,
    fetch_request,
    fetch_records,
    match_policies,
    insert_decision,
    fetch_decision_detail,
)
from decisioning import decide

st.set_page_config(page_title="PA Decisioning POC", layout="wide", page_icon="🏥")

# Mobile detection via query parameter
query_params = st.query_params
is_mobile = query_params.get("mobile", "false").lower() == "true"

# Inject JavaScript to auto-detect mobile and reload with param if needed
if "mobile_checked" not in st.session_state:
    st.session_state.mobile_checked = True
    components.html(
        """
        <script>
            function isMobile() {
                return /Android|webOS|iPhone|iPad|iPod|BlackBerry|IEMobile|Opera Mini/i.test(navigator.userAgent);
            }
            if (isMobile() && !window.location.search.includes('mobile=true')) {
                window.location.href = window.location.pathname + '?mobile=true';
            }
        </script>
        """,
        height=0,
    )

# ============ TEAL THEME CSS ============
st.markdown(
    """
<style>
/* Import Google Font */
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&display=swap');

/* Root variables */
:root {
    --teal-dark: #004d4d;
    --teal-primary: #008080;
    --teal-light: #20b2aa;
    --teal-accent: #40e0d0;
    --teal-bg: #e0f2f1;
    --teal-card: #f0fffe;
    --gold-accent: #d4af37;
}

/* Main background with subtle teal grid pattern */
.stApp {
    background: linear-gradient(135deg, #e0f7fa 0%, #b2dfdb 50%, #e0f2f1 100%);
    background-attachment: fixed;
}

.stApp::before {
    content: "";
    position: fixed;
    top: 0;
    left: 0;
    width: 100%;
    height: 100%;
    background-image:
        linear-gradient(rgba(0, 128, 128, 0.03) 1px, transparent 1px),
        linear-gradient(90deg, rgba(0, 128, 128, 0.03) 1px, transparent 1px);
    background-size: 50px 50px;
    pointer-events: none;
    z-index: 0;
}

/* Main container */
.main .block-container {
    padding: 2rem 3rem;
    max-width: 1400px;
}

/* Headers */
h1 {
    color: var(--teal-dark) !important;
    font-family: 'Inter', sans-serif !important;
    font-weight: 700 !important;
    text-shadow: 2px 2px 4px rgba(0, 77, 77, 0.1);
    border-bottom: 3px solid var(--teal-primary);
    padding-bottom: 0.5rem;
}

h2, h3, .stSubheader {
    color: var(--teal-dark) !important;
    font-family: 'Inter', sans-serif !important;
    font-weight: 600 !important;
}

/* Tabs styling */
.stTabs [data-baseweb="tab-list"] {
    background: linear-gradient(180deg, #ffffff 0%, var(--teal-bg) 100%);
    border-radius: 12px 12px 0 0;
    padding: 0.5rem;
    gap: 0.5rem;
    box-shadow: 0 2px 10px rgba(0, 128, 128, 0.15);
}

.stTabs [data-baseweb="tab"] {
    background: transparent;
    border-radius: 8px;
    color: var(--teal-dark);
    font-weight: 600;
    padding: 0.75rem 1.5rem;
    transition: all 0.3s ease;
}

.stTabs [data-baseweb="tab"]:hover {
    background: rgba(0, 128, 128, 0.1);
}

.stTabs [aria-selected="true"] {
    background: linear-gradient(135deg, var(--teal-primary) 0%, var(--teal-light) 100%) !important;
    color: white !important;
    box-shadow: 0 4px 15px rgba(0, 128, 128, 0.4);
}

.stTabs [data-baseweb="tab-panel"] {
    background: rgba(255, 255, 255, 0.85);
    border-radius: 0 0 12px 12px;
    padding: 1.5rem;
    box-shadow: 0 4px 20px rgba(0, 128, 128, 0.1);
    backdrop-filter: blur(10px);
}

/* Input fields */
.stTextInput > div > div > input,
.stSelectbox > div > div,
.stTextArea > div > div > textarea {
    border: 2px solid #b2dfdb !important;
    border-radius: 8px !important;
    background: white !important;
    transition: all 0.3s ease;
}

.stTextInput > div > div > input:focus,
.stTextArea > div > div > textarea:focus {
    border-color: var(--teal-primary) !important;
    box-shadow: 0 0 0 3px rgba(0, 128, 128, 0.2) !important;
}

/* Buttons */
.stButton > button {
    background: linear-gradient(135deg, var(--teal-primary) 0%, var(--teal-dark) 100%) !important;
    color: white !important;
    border: none !important;
    border-radius: 10px !important;
    padding: 0.75rem 2rem !important;
    font-weight: 600 !important;
    font-size: 1rem !important;
    transition: all 0.3s ease !important;
    box-shadow: 0 4px 15px rgba(0, 128, 128, 0.3) !important;
}

.stButton > button:hover {
    transform: translateY(-2px) !important;
    box-shadow: 0 6px 25px rgba(0, 128, 128, 0.4) !important;
    background: linear-gradient(135deg, var(--teal-light) 0%, var(--teal-primary) 100%) !important;
}

/* Metrics cards */
[data-testid="stMetric"] {
    background: linear-gradient(145deg, #ffffff 0%, var(--teal-card) 100%);
    border: 1px solid rgba(0, 128, 128, 0.2);
    border-radius: 12px;
    padding: 1.25rem;
    box-shadow: 0 4px 20px rgba(0, 128, 128, 0.1);
    transition: all 0.3s ease;
}

[data-testid="stMetric"]:hover {
    transform: translateY(-3px);
    box-shadow: 0 8px 30px rgba(0, 128, 128, 0.2);
}

[data-testid="stMetricLabel"] {
    color: var(--teal-dark) !important;
    font-weight: 600 !important;
    text-transform: uppercase;
    font-size: 0.85rem !important;
    letter-spacing: 0.5px;
}

[data-testid="stMetricValue"] {
    color: var(--teal-primary) !important;
    font-size: 2.2rem !important;
    font-weight: 700 !important;
}

/* Dataframe styling */
.stDataFrame {
    border: 1px solid rgba(0, 128, 128, 0.2);
    border-radius: 12px;
    overflow: hidden;
    box-shadow: 0 4px 20px rgba(0, 128, 128, 0.1);
}

/* Expander */
.streamlit-expanderHeader {
    background: linear-gradient(135deg, var(--teal-bg) 0%, white 100%);
    border-radius: 8px;
    border: 1px solid rgba(0, 128, 128, 0.2);
    color: var(--teal-dark) !important;
    font-weight: 600;
}

/* Checkbox */
.stCheckbox > label > span {
    color: var(--teal-dark) !important;
    font-weight: 500;
}

/* JSON display */
.stJson {
    background: linear-gradient(145deg, #f8ffff 0%, #e8f6f6 100%) !important;
    border: 1px solid rgba(0, 128, 128, 0.15) !important;
    border-radius: 10px !important;
}

/* Selectbox dropdown */
[data-baseweb="select"] > div {
    border-color: #b2dfdb !important;
    border-radius: 8px !important;
}

/* Info/Success/Error boxes */
.stAlert {
    border-radius: 10px;
    border-left: 4px solid var(--teal-primary);
}

/* Subheader styling */
.stSubheader {
    background: linear-gradient(90deg, var(--teal-primary) 0%, transparent 100%);
    -webkit-background-clip: text;
    background-clip: text;
    padding: 0.5rem 0;
    border-left: 4px solid var(--teal-accent);
    padding-left: 1rem;
    margin: 1.5rem 0 1rem 0;
}

/* Caption */
.stCaption {
    color: #5f9ea0 !important;
    font-style: italic;
}

/* Divider */
hr {
    border-color: rgba(0, 128, 128, 0.2) !important;
}

/* Column containers */
[data-testid="column"] {
    padding: 0.5rem;
}

/* Scrollbar */
::-webkit-scrollbar {
    width: 8px;
    height: 8px;
}

::-webkit-scrollbar-track {
    background: var(--teal-bg);
    border-radius: 4px;
}

::-webkit-scrollbar-thumb {
    background: var(--teal-primary);
    border-radius: 4px;
}

::-webkit-scrollbar-thumb:hover {
    background: var(--teal-dark);
}

/* Mobile responsive styles */
@media (max-width: 768px) {
    .main .block-container {
        padding: 1rem !important;
    }

    [data-testid="column"] {
        width: 100% !important;
        flex: 100% !important;
        min-width: 100% !important;
    }

    h1 {
        font-size: 1.5rem !important;
    }

    h2, h3 {
        font-size: 1.2rem !important;
    }

    [data-testid="stMetricValue"] {
        font-size: 1.5rem !important;
    }
}
</style>
""",
    unsafe_allow_html=True,
)

init_db()


def _render_agent_sections(d: dict):
    """Render 3-agent pipeline output as teal-themed expandable sections."""
    agent_1 = d.get("agent_1_output", {})
    agent_2 = d.get("agent_2_output", {})
    agent_3 = d.get("agent_3_output", {})
    is_pipeline = d.get("pipeline") == "3-agent"

    if not is_pipeline:
        with st.expander("Full Decision Details"):
            st.json(d)
        return

    # --- Agent 1: Policy Retrieval ---
    with st.expander("Agent 1: Policy Retrieval", expanded=False):
        st.markdown(
            f"""<div style="background: linear-gradient(135deg, #e0f7fa 0%, #fff 100%);
                border-radius: 10px; padding: 1rem; border-left: 4px solid #008080; margin-bottom: 0.75rem;">
                <span style="color: #004d4d; font-weight: 700;">Policies Found:</span>
                <span style="color: #008080; font-weight: 600; font-size: 1.1rem;"> {agent_1.get('policies_found', 0)}</span>
                &nbsp;&nbsp;|&nbsp;&nbsp;
                <span style="color: #004d4d; font-weight: 700;">Payer:</span> {agent_1.get('payer', 'N/A')}
                &nbsp;&nbsp;|&nbsp;&nbsp;
                <span style="color: #004d4d; font-weight: 700;">Procedure:</span> {agent_1.get('procedure_code', 'N/A')}
            </div>""",
            unsafe_allow_html=True,
        )
        checklist = agent_1.get("criteria_checklist", [])
        if checklist:
            st.markdown("**Extracted Criteria Checklist:**")
            for c in checklist:
                cid = c.get("criterion_id", "?")
                cat = c.get("category", "")
                crit = c.get("criterion", "")
                st.markdown(
                    f'<div style="background: #f0fffe; border-radius: 8px; padding: 0.5rem 0.75rem; '
                    f'margin-bottom: 0.4rem; border-left: 3px solid #20b2aa;">'
                    f'<span style="color: #008080; font-weight: 700;">#{cid}</span> '
                    f'<span style="background: #b2dfdb; color: #004d4d; padding: 0.1rem 0.5rem; '
                    f'border-radius: 10px; font-size: 0.75rem; font-weight: 600;">{cat}</span> '
                    f'<span style="color: #004d4d;">{crit}</span></div>',
                    unsafe_allow_html=True,
                )
    with st.expander("Raw Agent 1 Output"):
        st.json(agent_1)

    # --- Safety Gate & Citation Summary Bar ---
    sg_triggered = d.get("safety_gate_triggered", False)
    cite_summary = d.get("citation_summary", agent_2.get("citation_summary", {}))
    rollout_phase = d.get("rollout_phase", None)
    clinician_req = d.get("clinician_review_required", None)

    if cite_summary or sg_triggered or rollout_phase:
        cite_acc = cite_summary.get("citation_accuracy_pct", None)
        cite_ver = cite_summary.get("verified_count", 0)
        cite_tot = cite_summary.get("total_citations", 0)
        cite_color = "#10b981" if (cite_acc is not None and cite_acc >= 80) else "#f59e0b" if (cite_acc is not None and cite_acc >= 50) else "#ef4444"
        sg_badge = (f'<span style="background: #ef4444; color: white; padding: 0.15rem 0.5rem; '
                    f'border-radius: 8px; font-size: 0.75rem; font-weight: 600;">SAFETY GATE TRIGGERED</span>'
                    if sg_triggered else
                    '<span style="background: #10b981; color: white; padding: 0.15rem 0.5rem; '
                    'border-radius: 8px; font-size: 0.75rem; font-weight: 600;">SAFETY GATE OK</span>')
        phase_labels = {1: "Retrospective", 2: "Physician Queue", 3: "Auto"}
        phase_label = phase_labels.get(rollout_phase, "")
        phase_badge = (f'<span style="background: #6366f1; color: white; padding: 0.15rem 0.5rem; '
                       f'border-radius: 8px; font-size: 0.75rem; font-weight: 600;">Phase {rollout_phase}: {phase_label}</span>'
                       if rollout_phase else "")
        clinician_badge = ""
        if clinician_req is not None:
            cl_color = "#f59e0b" if clinician_req else "#10b981"
            cl_text = "CLINICIAN REVIEW REQUIRED" if clinician_req else "AUTO-ELIGIBLE"
            clinician_badge = (f'<span style="background: {cl_color}; color: white; padding: 0.15rem 0.5rem; '
                               f'border-radius: 8px; font-size: 0.75rem; font-weight: 600;">{cl_text}</span>')
        cite_str = f"{cite_acc:.0f}% ({cite_ver}/{cite_tot})" if cite_acc is not None else "N/A"
        st.markdown(
            f"""<div style="background: linear-gradient(135deg, #f0fffe 0%, #e8f5e9 100%);
                border-radius: 10px; padding: 0.75rem 1rem; margin-bottom: 0.75rem;
                border: 1px solid rgba(0,128,128,0.2); display: flex; flex-wrap: wrap; gap: 0.75rem; align-items: center;">
                {sg_badge} {phase_badge} {clinician_badge}
                <span style="color: #004d4d; font-weight: 600; margin-left: auto;">
                    Citation Accuracy: <span style="color: {cite_color}; font-weight: 700;">{cite_str}</span>
                </span>
            </div>""",
            unsafe_allow_html=True,
        )

    # --- Agent 2: Clinical Evaluation ---
    with st.expander("Agent 2: Clinical Evaluation", expanded=True):
        met_count = agent_2.get("criteria_met_count", 0)
        total = agent_2.get("criteria_total", 0)
        doc_q = agent_2.get("documentation_quality", "N/A")
        dq_color = {"COMPLETE": "#10b981", "PARTIAL": "#f59e0b", "INADEQUATE": "#ef4444"}.get(doc_q, "#008080")
        st.markdown(
            f"""<div style="background: linear-gradient(135deg, #e0f7fa 0%, #fff 100%);
                border-radius: 10px; padding: 1rem; border-left: 4px solid #008080; margin-bottom: 0.75rem;">
                <span style="color: #004d4d; font-weight: 700;">Criteria Met:</span>
                <span style="color: #008080; font-weight: 700; font-size: 1.1rem;"> {met_count} / {total}</span>
                &nbsp;&nbsp;|&nbsp;&nbsp;
                <span style="color: #004d4d; font-weight: 700;">Doc Quality:</span>
                <span style="background: {dq_color}; color: white; padding: 0.15rem 0.6rem;
                    border-radius: 10px; font-size: 0.8rem; font-weight: 600;">{doc_q}</span>
            </div>""",
            unsafe_allow_html=True,
        )
        criteria_results = agent_2.get("criteria_results", [])
        for c in criteria_results:
            status = c.get("status", "UNKNOWN")
            conf = c.get("confidence", 0)
            status_cfg = {
                "MET": ("#10b981", "#d1fae5", "PASS"),
                "NOT_MET": ("#ef4444", "#fee2e2", "FAIL"),
                "INSUFFICIENT_DOCUMENTATION": ("#f59e0b", "#fef3c7", "INCOMPLETE"),
            }.get(status, ("#6b7280", "#f3f4f6", "?"))
            s_color, s_bg, s_label = status_cfg
            evidence = c.get("evidence_found", "")
            gap = c.get("evidence_gap", "")
            crit_text = c.get("criterion", "")
            cid = c.get("criterion_id", "?")

            # Citation block
            citation = c.get("citation", {})
            exact_quote = citation.get("exact_quote", "")
            source_doc = citation.get("source_document", "")
            source_loc = citation.get("source_location", "")
            quote_verified = citation.get("quote_verified", None)
            match_score = citation.get("match_score", None)

            # Build verification badge
            cite_badge_html = ""
            if exact_quote:
                if quote_verified is True:
                    score_pct = f"{match_score*100:.0f}%" if match_score is not None else ""
                    cite_badge_html = (
                        f'<span style="background: #10b981; color: white; padding: 0.1rem 0.4rem; '
                        f'border-radius: 6px; font-size: 0.7rem; font-weight: 600;">'
                        f'VERIFIED {score_pct}</span>')
                elif quote_verified is False:
                    score_pct = f"{match_score*100:.0f}%" if match_score is not None else ""
                    cite_badge_html = (
                        f'<span style="background: #ef4444; color: white; padding: 0.1rem 0.4rem; '
                        f'border-radius: 6px; font-size: 0.7rem; font-weight: 600;">'
                        f'UNVERIFIED {score_pct}</span>')

            st.markdown(
                f"""<div style="background: {s_bg}; border-radius: 10px; padding: 0.75rem 1rem;
                    margin-bottom: 0.5rem; border-left: 4px solid {s_color};">
                    <div style="display: flex; justify-content: space-between; align-items: center; flex-wrap: wrap;">
                        <div>
                            <span style="color: {s_color}; font-weight: 700; font-size: 0.85rem;
                                background: white; padding: 0.15rem 0.5rem; border-radius: 8px;
                                border: 1px solid {s_color};">{s_label}</span>
                            &nbsp;<span style="color: #004d4d; font-weight: 600;">#{cid}: {crit_text}</span>
                        </div>
                        <span style="color: {s_color}; font-weight: 700; font-size: 0.9rem;">
                            {conf}% confidence
                        </span>
                    </div>"""
                + (f'<div style="color: #065f46; font-size: 0.85rem; margin-top: 0.4rem;">'
                   f'<b>Evidence:</b> {evidence}</div>' if evidence else "")
                + (f'<div style="background: rgba(0,128,128,0.05); border-left: 3px solid #008080; '
                   f'padding: 0.4rem 0.6rem; margin-top: 0.3rem; border-radius: 4px; font-style: italic; '
                   f'color: #004d4d; font-size: 0.82rem;">'
                   f'"{exact_quote}" '
                   f'<span style="font-style: normal; color: #6b7280; font-size: 0.75rem;">'
                   f'&mdash; {source_doc}{", " + source_loc if source_loc else ""}</span> '
                   f'{cite_badge_html}</div>' if exact_quote else "")
                + (f'<div style="color: #991b1b; font-size: 0.85rem; margin-top: 0.25rem;">'
                   f'<b>Gap:</b> {gap}</div>' if gap else "")
                + "</div>",
                unsafe_allow_html=True,
            )
        red_flags = agent_2.get("red_flags_detected", [])
        if red_flags:
            flags_html = "".join(
                f'<span style="background: #fee2e2; color: #991b1b; padding: 0.2rem 0.6rem; '
                f'border-radius: 10px; font-size: 0.8rem; margin-right: 0.4rem;">{f}</span>'
                for f in red_flags
            )
            st.markdown(
                f'<div style="margin-top: 0.5rem;"><b style="color: #ef4444;">Red Flags:</b> {flags_html}</div>',
                unsafe_allow_html=True,
            )
    with st.expander("Raw Agent 2 Output"):
        st.json(agent_2)

    # --- Agent 3: Decision ---
    with st.expander("Agent 3: Decision Rationale", expanded=False):
        reasoning = agent_3.get("clinical_reasoning", {})
        if reasoning:
            for key in ["indication_analysis", "medical_necessity", "documentation_quality"]:
                val = reasoning.get(key, "")
                if val:
                    label = key.replace("_", " ").title()
                    st.markdown(
                        f'<div style="background: #f0fffe; border-radius: 8px; padding: 0.6rem 0.75rem; '
                        f'margin-bottom: 0.4rem; border-left: 3px solid #008080;">'
                        f'<span style="color: #008080; font-weight: 700; font-size: 0.85rem;">{label}:</span> '
                        f'<span style="color: #004d4d;">{val}</span></div>',
                        unsafe_allow_html=True,
                    )
        rec = agent_3.get("recommendation", "")
        if rec:
            st.markdown(
                f'<div style="background: linear-gradient(135deg, #e0f7fa, #fff); border-radius: 10px; '
                f'padding: 0.75rem 1rem; border-left: 4px solid #008080; margin-top: 0.5rem;">'
                f'<b style="color: #004d4d;">Recommendation:</b> <span style="color: #008080;">{rec}</span></div>',
                unsafe_allow_html=True,
            )
        appeal = agent_3.get("appeal_guidance", "")
        if appeal:
            st.markdown(
                f'<div style="background: linear-gradient(135deg, #fef3c7, #fff); border-radius: 10px; '
                f'padding: 0.75rem 1rem; border-left: 4px solid #f59e0b; margin-top: 0.5rem;">'
                f'<b style="color: #92400e;">Appeal Guidance:</b> <span style="color: #92400e;">{appeal}</span></div>',
                unsafe_allow_html=True,
            )
    with st.expander("Raw Agent 3 Output"):
        st.json(agent_3)

    # Full combined JSON
    with st.expander("Full Pipeline Output (JSON)"):
        st.json(d)


# Initialize session state for form values (helps mobile browsers)
if "patient_mrn" not in st.session_state:
    st.session_state.patient_mrn = "MRN-10001"
if "diagnosis_code" not in st.session_state:
    st.session_state.diagnosis_code = "M54.5"
if "provider_npi" not in st.session_state:
    st.session_state.provider_npi = "1234567890"
if "key_findings" not in st.session_state:
    st.session_state.key_findings = "Documented 8 weeks conservative therapy; persistent pain; recent exam; no red flags."

# Header with icon
st.markdown(
    """
<div style="display: flex; align-items: center; gap: 0.75rem; margin-bottom: 0.5rem; margin-top: 0.5rem;">
    <div style="background: linear-gradient(135deg, #008080 0%, #004d4d 100%);
                padding: 0.5rem; border-radius: 10px; box-shadow: 0 4px 15px rgba(0,128,128,0.3);">
        <span style="font-size: 1.5rem;">🏥</span>
    </div>
    <div>
        <h1 style="margin: 0; border: none; padding: 0; font-size: 1.3rem !important;">Prior Authorization Decisioning</h1>
        <p style="margin: 0; color: #000000; font-size: 1rem; font-weight: 700;">
            Ingest request → Match policy → Decide (APPROVE / ESCALATE / DENY) → Audit trail
        </p>
    </div>
</div>
""",
    unsafe_allow_html=True,
)

st.markdown("<div style='height: 1rem;'></div>", unsafe_allow_html=True)

tab1, tab2, tab3, tab4, tab5 = st.tabs(["Create Request", "Dashboard", "Eval Dashboard", "ROI Comparison", "Early Access"])

with tab1:
    if is_mobile:
        # ============ MOBILE VIEW - Beautiful HTML Display ============
        st.markdown(
            """
        <div style="
            background: linear-gradient(135deg, #e0f7fa 0%, #b2dfdb 100%);
            border-radius: 16px;
            padding: 1.5rem;
            margin-bottom: 1rem;
            box-shadow: 0 4px 20px rgba(0, 128, 128, 0.15);
        ">
            <h3 style="color: #004d4d; margin: 0 0 1rem 0; font-size: 1.2rem;">
                📋 PA Request Details
            </h3>

            <div style="display: grid; gap: 0.75rem;">
                <div style="background: white; border-radius: 10px; padding: 0.75rem; border-left: 4px solid #008080;">
                    <div style="color: #666; font-size: 0.75rem; text-transform: uppercase;">Patient MRN</div>
                    <div style="color: #004d4d; font-size: 1.1rem; font-weight: 600;">MRN-10001</div>
                </div>

                <div style="background: white; border-radius: 10px; padding: 0.75rem; border-left: 4px solid #008080;">
                    <div style="color: #666; font-size: 0.75rem; text-transform: uppercase;">Payer</div>
                    <div style="color: #004d4d; font-size: 1.1rem; font-weight: 600;">Aetna</div>
                </div>

                <div style="background: white; border-radius: 10px; padding: 0.75rem; border-left: 4px solid #008080;">
                    <div style="color: #666; font-size: 0.75rem; text-transform: uppercase;">Procedure Code</div>
                    <div style="color: #004d4d; font-size: 1.1rem; font-weight: 600;">MRI_LUMBAR</div>
                </div>

                <div style="background: white; border-radius: 10px; padding: 0.75rem; border-left: 4px solid #008080;">
                    <div style="color: #666; font-size: 0.75rem; text-transform: uppercase;">Diagnosis Code (ICD-10)</div>
                    <div style="color: #004d4d; font-size: 1.1rem; font-weight: 600;">M54.5</div>
                </div>

                <div style="background: white; border-radius: 10px; padding: 0.75rem; border-left: 4px solid #008080;">
                    <div style="color: #666; font-size: 0.75rem; text-transform: uppercase;">Urgency</div>
                    <div style="color: #004d4d; font-size: 1.1rem; font-weight: 600;">Routine</div>
                </div>

                <div style="background: white; border-radius: 10px; padding: 0.75rem; border-left: 4px solid #008080;">
                    <div style="color: #666; font-size: 0.75rem; text-transform: uppercase;">Provider NPI</div>
                    <div style="color: #004d4d; font-size: 1.1rem; font-weight: 600;">1234567890</div>
                </div>
            </div>
        </div>

        <div style="
            background: linear-gradient(135deg, #fff8e1 0%, #ffecb3 100%);
            border-radius: 16px;
            padding: 1.5rem;
            margin-bottom: 1rem;
            box-shadow: 0 4px 20px rgba(245, 158, 11, 0.15);
        ">
            <h3 style="color: #92400e; margin: 0 0 1rem 0; font-size: 1.2rem;">
                🏥 Medical Record Evidence
            </h3>

            <div style="background: white; border-radius: 10px; padding: 0.75rem; border-left: 4px solid #f59e0b; margin-bottom: 0.75rem;">
                <div style="color: #666; font-size: 0.75rem; text-transform: uppercase;">Document Type</div>
                <div style="color: #92400e; font-size: 1.1rem; font-weight: 600;">Progress Note</div>
            </div>

            <div style="background: white; border-radius: 10px; padding: 0.75rem; border-left: 4px solid #f59e0b;">
                <div style="color: #666; font-size: 0.75rem; text-transform: uppercase;">Key Findings</div>
                <div style="color: #92400e; font-size: 0.95rem; font-weight: 500; line-height: 1.4;">
                    Documented 8 weeks conservative therapy; persistent pain; recent exam; no red flags.
                </div>
            </div>
        </div>
        """,
            unsafe_allow_html=True,
        )

        # Mobile submit button with pre-set values
        mobile_submitted = st.button(
            "🚀 Submit Demo Request", key="mobile_submit", use_container_width=True
        )

        if mobile_submitted:
            # Use default values for mobile demo
            patient_mrn = "MRN-10001"
            procedure_code = "MRI_LUMBAR"
            diagnosis_code = "M54.5"
            provider_npi = "1234567890"
            payer = "Aetna"
            urgency = "Routine"
            doc_type = "Progress Note"
            key_findings = "Documented 8 weeks conservative therapy; persistent pain; recent exam; no red flags."

            req_id = insert_request(
                {
                    "patient_mrn": patient_mrn,
                    "procedure_code": procedure_code,
                    "diagnosis_code": diagnosis_code,
                    "provider_npi": provider_npi,
                    "payer": payer,
                    "urgency": urgency,
                }
            )
            add_medical_record(
                req_id, doc_type, extracted_text="", key_findings=key_findings
            )
            req = fetch_request(req_id)
            recs = fetch_records(req_id)
            policies = match_policies(payer, procedure_code)
            d = decide(req, policies, recs)
            insert_decision(req_id, d)

            decision_val = d.get("decision", "UNKNOWN") if isinstance(d, dict) else d
            confidence = d.get("confidence", "N/A") if isinstance(d, dict) else "N/A"
            llm_used = (
                d.get("llm_provider", "Unknown") if isinstance(d, dict) else "Unknown"
            )

            color_map = {
                "APPROVE": ("#10b981", "#d1fae5"),
                "ESCALATE": ("#f59e0b", "#fef3c7"),
                "DENY": ("#ef4444", "#fee2e2"),
            }
            accent, bg = color_map.get(decision_val, ("#008080", "#e0f2f1"))

            st.markdown(
                f"""
            <div style="
                background: linear-gradient(135deg, {bg} 0%, white 100%);
                border-radius: 16px;
                padding: 1.5rem;
                border-left: 6px solid {accent};
                margin-top: 1rem;
                box-shadow: 0 4px 20px rgba(0, 128, 128, 0.15);
            ">
                <div style="display: flex; align-items: center; gap: 0.5rem; margin-bottom: 0.5rem;">
                    <span style="color: #004d4d; font-size: 0.9rem;">Request #{req_id}</span>
                    <span style="background: #6366f1; color: white; padding: 0.2rem 0.5rem; border-radius: 10px; font-size: 0.7rem;">{llm_used}</span>
                </div>
                <div style="
                    background: {accent};
                    color: white;
                    padding: 0.75rem 1.5rem;
                    border-radius: 12px;
                    font-size: 1.5rem;
                    font-weight: 700;
                    display: inline-block;
                    margin-bottom: 0.5rem;
                ">{decision_val}</div>
                <div style="color: #008080; font-size: 1.2rem; font-weight: 600;">
                    Confidence: {confidence}%
                </div>
            </div>
            """,
                unsafe_allow_html=True,
            )

            # ---------- 3-Agent Pipeline Details ----------
            _render_agent_sections(d)

    else:
        # ============ DESKTOP VIEW - Original Beautiful Form ============
        # Pre-filled values summary card (visible on all devices)
        st.markdown(
            """
        <div style="
            background: linear-gradient(135deg, #e8f5e9 0%, #e0f2f1 100%);
            border: 1px solid #80cbc4;
            border-radius: 12px;
            padding: 1rem;
            margin-bottom: 1rem;
        ">
            <div style="color: #004d4d; font-weight: 600; margin-bottom: 0.5rem;">
                📋 Pre-filled Sample Values (editable):
            </div>
            <div style="display: flex; flex-wrap: wrap; gap: 0.5rem; font-size: 0.85rem;">
                <span style="background: #008080; color: white; padding: 0.25rem 0.75rem; border-radius: 20px;">MRN-10001</span>
                <span style="background: #008080; color: white; padding: 0.25rem 0.75rem; border-radius: 20px;">Aetna</span>
                <span style="background: #008080; color: white; padding: 0.25rem 0.75rem; border-radius: 20px;">MRI_LUMBAR</span>
                <span style="background: #008080; color: white; padding: 0.25rem 0.75rem; border-radius: 20px;">M54.5</span>
                <span style="background: #008080; color: white; padding: 0.25rem 0.75rem; border-radius: 20px;">Routine</span>
            </div>
        </div>
        """,
            unsafe_allow_html=True,
        )

        st.markdown(
            """
        <h3 style="display: flex; align-items: center; gap: 0.5rem; color: #004d4d;">
            <span style="background: linear-gradient(135deg, #008080, #004d4d); color: white;
                         width: 28px; height: 28px; border-radius: 50%; display: flex;
                         align-items: center; justify-content: center; font-size: 0.9rem;">1</span>
            New PA Request Intake
        </h3>
        """,
            unsafe_allow_html=True,
        )

        # Mobile-friendly: 2 columns on larger screens, stacks on mobile
        col1, col2 = st.columns([1, 1])
        with col1:
            patient_mrn = st.text_input(
                "Patient MRN",
                value=st.session_state.patient_mrn,
                key="patient_mrn_input",
            )
            procedure_code = st.selectbox(
                "Procedure Code",
                ["MRI_LUMBAR", "PT_KNEE", "CT_HEAD", "SURG_ORTHO", "CARDIAC_CATH"],
                index=0,
                key="procedure_code_input",
            )
            urgency = st.selectbox(
                "Urgency",
                ["Routine", "Urgent", "Emergency"],
                index=0,
                key="urgency_input",
            )
        with col2:
            payer = st.selectbox(
                "Payer",
                ["Aetna", "United", "BCBS", "Cigna"],
                index=0,
                key="payer_input",
            )
            diagnosis_code = st.text_input(
                "Diagnosis Code (ICD-10)",
                value=st.session_state.diagnosis_code,
                key="diagnosis_code_input",
            )
            provider_npi = st.text_input(
                "Provider NPI",
                value=st.session_state.provider_npi,
                key="provider_npi_input",
            )

        st.markdown(
            """
        <h3 style="display: flex; align-items: center; gap: 0.5rem; color: #004d4d; margin-top: 1.5rem;">
            <span style="background: linear-gradient(135deg, #008080, #004d4d); color: white;
                         width: 28px; height: 28px; border-radius: 50%; display: flex;
                         align-items: center; justify-content: center; font-size: 0.9rem;">2</span>
            Attach Medical Record Evidence
        </h3>
        """,
            unsafe_allow_html=True,
        )
        doc_type = st.selectbox(
            "Document Type",
            ["H&P", "Progress Note", "Labs", "Imaging Report", "PT Notes"],
            index=1,
            key="doc_type_input",
        )
        key_findings = st.text_area(
            "Key Findings (what matters for policy criteria)",
            value=st.session_state.key_findings,
            height=120,
            key="key_findings_input",
        )

        col_btn, col_mode = st.columns([1, 2])
        with col_mode:
            use_api = st.checkbox(
                "Submit via FastAPI (http://127.0.0.1:8000)", value=False
            )

        with col_btn:
            submitted = st.button("🚀 Submit + Run Decisioning")

        if submitted:
            if use_api:
                # Submit via FastAPI
                payload = {
                    "patient_mrn": patient_mrn,
                    "procedure_code": procedure_code,
                    "diagnosis_code": diagnosis_code,
                    "provider_npi": provider_npi,
                    "payer": payer,
                    "urgency": urgency,
                    "doc_type": doc_type,
                    "key_findings": key_findings,
                }
                try:
                    resp = requests.post(
                        "http://127.0.0.1:8000/pa/ingest", json=payload, timeout=30
                    )
                    if resp.status_code == 200:
                        data = resp.json()
                        req_id = data["request_id"]
                        d = data["decision"]
                    elif resp.status_code == 422:
                        errors = resp.json().get("detail", [])
                        for err in errors:
                            field = err.get("loc", ["", ""])[-1]
                            msg = err.get("msg", "Invalid value")
                            st.error(f"Validation error on '{field}': {msg}")
                        st.stop()
                    else:
                        st.error(f"API Error {resp.status_code}: {resp.text}")
                        st.stop()
                except requests.exceptions.ConnectionError:
                    st.error(
                        "Cannot connect to FastAPI at http://127.0.0.1:8000. Is it running?"
                    )
                    st.stop()
            else:
                # Direct DB (existing logic)
                req_id = insert_request(
                    {
                        "patient_mrn": patient_mrn,
                        "procedure_code": procedure_code,
                        "diagnosis_code": diagnosis_code,
                        "provider_npi": provider_npi,
                        "payer": payer,
                        "urgency": urgency,
                    }
                )
                add_medical_record(
                    req_id, doc_type, extracted_text="", key_findings=key_findings
                )
                req = fetch_request(req_id)
                recs = fetch_records(req_id)
                policies = match_policies(payer, procedure_code)
                d = decide(req, policies, recs)
                insert_decision(req_id, d)

            # Nice decision display with teal theme
            decision_val = d.get("decision", "UNKNOWN") if isinstance(d, dict) else d
            confidence = d.get("confidence", "N/A") if isinstance(d, dict) else "N/A"
            llm_used = (
                d.get("llm_provider", "Unknown") if isinstance(d, dict) else "Unknown"
            )

            color_map = {
                "APPROVE": ("#10b981", "#d1fae5", "#065f46"),
                "ESCALATE": ("#f59e0b", "#fef3c7", "#92400e"),
                "DENY": ("#ef4444", "#fee2e2", "#991b1b"),
            }
            accent, bg, text = color_map.get(
                decision_val, ("#008080", "#e0f2f1", "#004d4d")
            )

            st.markdown(
                f"""
            <div style="
                padding: 1.5rem;
                border-radius: 16px;
                border-left: 6px solid {accent};
                background: linear-gradient(135deg, {bg} 0%, white 100%);
                box-shadow: 0 8px 30px rgba(0, 128, 128, 0.15);
                margin: 1rem 0;
            ">
                <div style="display: flex; align-items: center; gap: 0.75rem; margin-bottom: 0.75rem;">
                    <span style="
                        background: linear-gradient(135deg, #008080 0%, #004d4d 100%);
                        color: white;
                        padding: 0.4rem 1rem;
                        border-radius: 20px;
                        font-size: 0.85rem;
                        font-weight: 600;
                    ">Request #{req_id}</span>
                    <span style="
                        background: linear-gradient(135deg, #6366f1 0%, #4f46e5 100%);
                        color: white;
                        padding: 0.4rem 0.75rem;
                        border-radius: 20px;
                        font-size: 0.75rem;
                        font-weight: 500;
                    ">{llm_used}</span>
                </div>
                <div style="display: flex; align-items: center; gap: 1rem; flex-wrap: wrap;">
                    <span style="
                        background: {accent};
                        color: white;
                        padding: 0.75rem 1.5rem;
                        border-radius: 12px;
                        font-size: 1.4rem;
                        font-weight: 700;
                        box-shadow: 0 4px 15px {accent}40;
                    ">{decision_val}</span>
                    <div style="color: #004d4d;">
                        <span style="font-size: 0.9rem; opacity: 0.8;">Confidence Score</span>
                        <div style="font-size: 1.5rem; font-weight: 700; color: #008080;">{confidence}%</div>
                    </div>
                </div>
            </div>
            """,
                unsafe_allow_html=True,
            )

            # ---------- 3-Agent Pipeline Details ----------
            _render_agent_sections(d)

with tab2:
    st.markdown(
        """
    <h2 style="display: flex; align-items: center; gap: 0.5rem;">
        <span style="font-size: 1.5rem;">📊</span> Portfolio KPIs
    </h2>
    """,
        unsafe_allow_html=True,
    )

    rows = list_recent_decisions(200)
    df = pd.DataFrame(rows)

    if df.empty:
        st.info("No requests yet. Create one in the first tab.")
    else:
        total = len(df)
        auto_approved = int((df["decision"] == "APPROVE").sum())
        escalated = int((df["decision"] == "ESCALATE").sum())
        denied = int((df["decision"] == "DENY").sum())

        # Custom metric cards with teal theme
        st.markdown(
            """
        <div style="display: grid; grid-template-columns: repeat(4, 1fr); gap: 1rem; margin: 1rem 0;">
        """,
            unsafe_allow_html=True,
        )

        metrics = [
            ("Total Requests", total, "📋", "#008080"),
            ("Approved", auto_approved, "✅", "#10b981"),
            ("Escalated", escalated, "⚠️", "#f59e0b"),
            ("Denied", denied, "❌", "#ef4444"),
        ]

        # Mobile-friendly: 2x2 grid instead of 4 columns
        row1_col1, row1_col2 = st.columns(2)
        row2_col1, row2_col2 = st.columns(2)
        cols = [row1_col1, row1_col2, row2_col1, row2_col2]

        for col, (label, value, icon, color) in zip(cols, metrics):
            with col:
                st.markdown(
                    f"""
                <div style="
                    background: linear-gradient(145deg, white 0%, #f0fffe 100%);
                    border: 1px solid rgba(0, 128, 128, 0.15);
                    border-radius: 16px;
                    padding: 1rem;
                    text-align: center;
                    box-shadow: 0 4px 20px rgba(0, 128, 128, 0.1);
                    transition: all 0.3s ease;
                    margin-bottom: 0.5rem;
                ">
                    <div style="font-size: 1.5rem; margin-bottom: 0.25rem;">{icon}</div>
                    <div style="color: {color}; font-size: 1.8rem; font-weight: 700;">{value}</div>
                    <div style="color: #004d4d; font-size: 0.8rem; font-weight: 600; text-transform: uppercase; letter-spacing: 0.5px;">{label}</div>
                </div>
                """,
                    unsafe_allow_html=True,
                )

        st.markdown("<div style='height: 1.5rem;'></div>", unsafe_allow_html=True)

        st.markdown(
            """
        <h3 style="display: flex; align-items: center; gap: 0.5rem; color: #004d4d;">
            <span style="font-size: 1.25rem;">📜</span> Recent Decisions
        </h3>
        """,
            unsafe_allow_html=True,
        )
        st.dataframe(df.head(25), use_container_width=True, hide_index=True)

        st.markdown("<div style='height: 1rem;'></div>", unsafe_allow_html=True)

        st.markdown(
            """
        <h3 style="display: flex; align-items: center; gap: 0.5rem; color: #004d4d;">
            <span style="font-size: 1.25rem;">🔍</span> Decision Deep Dive
        </h3>
        """,
            unsafe_allow_html=True,
        )

        req_ids = [int(x) for x in df["request_id"].dropna().unique().tolist()]
        pick = st.selectbox("Select Request", req_ids, key="deep_dive_select")

        req = fetch_request(pick)
        dec = fetch_decision_detail(pick)
        recs = fetch_records(pick)
        policies = match_policies(req["payer"], req["procedure_code"]) if req else []

        c1, c2 = st.columns(2)
        with c1:
            st.markdown(
                """
            <div style="background: linear-gradient(135deg, #e0f7fa 0%, white 100%);
                        border-radius: 12px; padding: 1rem; margin-bottom: 1rem;
                        border: 1px solid rgba(0, 128, 128, 0.15);">
                <h4 style="color: #004d4d; margin: 0 0 0.5rem 0;">📄 Request Details</h4>
            </div>
            """,
                unsafe_allow_html=True,
            )
            st.json(req or {})

            st.markdown(
                """
            <div style="background: linear-gradient(135deg, #e0f7fa 0%, white 100%);
                        border-radius: 12px; padding: 1rem; margin: 1rem 0;
                        border: 1px solid rgba(0, 128, 128, 0.15);">
                <h4 style="color: #004d4d; margin: 0 0 0.5rem 0;">🏥 Medical Records</h4>
            </div>
            """,
                unsafe_allow_html=True,
            )
            st.json(recs)

        with c2:
            st.markdown(
                """
            <div style="background: linear-gradient(135deg, #fff7ed 0%, white 100%);
                        border-radius: 12px; padding: 1rem; margin-bottom: 1rem;
                        border: 1px solid rgba(245, 158, 11, 0.2);">
                <h4 style="color: #92400e; margin: 0 0 0.5rem 0;">📋 Matched Policies</h4>
            </div>
            """,
                unsafe_allow_html=True,
            )
            st.json(policies)

            st.markdown(
                """
            <div style="background: linear-gradient(135deg, #d1fae5 0%, white 100%);
                        border-radius: 12px; padding: 1rem; margin: 1rem 0;
                        border: 1px solid rgba(16, 185, 129, 0.2);">
                <h4 style="color: #065f46; margin: 0 0 0.5rem 0;">⚖️ Decision</h4>
            </div>
            """,
                unsafe_allow_html=True,
            )
            st.json(dec or {})

# ================================================================
#  TAB 3: EVAL DASHBOARD
# ================================================================

with tab3:
    st.markdown(
        """
    <h2 style="display: flex; align-items: center; gap: 0.5rem;">
        <span style="font-size: 1.5rem;">🧪</span> Pipeline Evaluation Dashboard
    </h2>
    <p style="color: #5f9ea0; margin-top: -0.5rem;">
        3-Agent pipeline accuracy, cost, latency, and hallucination analysis across all test cases.
        All data is synthetic -- no real PHI.
    </p>
    """,
        unsafe_allow_html=True,
    )

    # --- Load test results JSON files ---
    result_files = sorted(glob.glob("test_results_*.json"), reverse=True)

    if not result_files:
        st.markdown(
            """
        <div style="
            background: linear-gradient(135deg, #fef3c7 0%, #fff 100%);
            border-radius: 16px; padding: 2rem; text-align: center;
            border: 2px dashed #f59e0b; margin: 2rem 0;
        ">
            <div style="font-size: 2.5rem; margin-bottom: 0.5rem;">📂</div>
            <h3 style="color: #92400e; margin: 0 0 0.5rem 0;">No Evaluation Results Found</h3>
            <p style="color: #92400e; margin: 0;">
                Run the test suite first to generate results:<br>
                <code style="background: #92400e; color: white; padding: 0.25rem 0.75rem;
                    border-radius: 6px; font-size: 0.95rem;">python run_test_suite.py</code>
            </p>
        </div>
        """,
            unsafe_allow_html=True,
        )
    else:
        selected_file = st.selectbox(
            "Select Evaluation Run",
            result_files,
            format_func=lambda f: f.replace("test_results_", "Run ").replace(".json", ""),
            key="eval_file_select",
        )

        with open(selected_file, "r", encoding="utf-8") as fh:
            eval_data = json.load(fh)

        cases = eval_data.get("cases", [])
        summary = eval_data.get("summary", {})
        model = eval_data.get("model", "unknown")
        total_cases = eval_data.get("total_cases", len(cases))

        # ---- Hallucination detection ----
        def _detect_hallucinations(cases_list):
            from seed import TEST_CASES
            tc_findings = {}
            for i, tc in enumerate(TEST_CASES, 1):
                tc_findings[f"TC-{i}"] = tc["record"]["key_findings"].lower()

            hallucinations = []
            for case in cases_list:
                tc_id = case.get("tc_id", "")
                original = tc_findings.get(tc_id, "")
                if not original:
                    continue
                orig_words = set(re.findall(r"[a-z]{3,}", original))
                a2 = case.get("agent_2_output", {})
                for cr in a2.get("criteria_results", []):
                    evidence = cr.get("evidence_found", "")
                    if not evidence or len(evidence) < 10:
                        continue
                    ev_words = set(re.findall(r"[a-z]{3,}", evidence.lower()))
                    if not ev_words:
                        continue
                    overlap = len(ev_words & orig_words) / len(ev_words)
                    if overlap < 0.20:
                        hallucinations.append({
                            "tc_id": tc_id,
                            "criterion_id": cr.get("criterion_id", "?"),
                            "criterion": cr.get("criterion", ""),
                            "fabricated_evidence": evidence,
                            "overlap_pct": round(overlap * 100, 1),
                        })
            return hallucinations

        hallucinations = _detect_hallucinations(cases)
        hallucination_count = len(hallucinations)

        # ---- Computed metrics ----
        correct = summary.get("correct", sum(1 for c in cases if c.get("score") == "CORRECT"))
        acceptable = summary.get("acceptable", sum(1 for c in cases if c.get("score") == "ACCEPTABLE"))
        partial = sum(1 for c in cases if c.get("score") == "PARTIAL")
        incorrect = sum(1 for c in cases if c.get("score") == "INCORRECT")
        strict_acc = round(correct / total_cases * 100, 1) if total_cases else 0
        lenient_acc = round((correct + acceptable) / total_cases * 100, 1) if total_cases else 0
        avg_latency = round(summary.get("avg_latency_s", sum(c.get("latency_s", 0) for c in cases) / max(total_cases, 1)), 1)
        total_cost = round(summary.get("total_cost_usd", sum(c.get("cost_usd", 0) for c in cases)), 4)
        total_tokens = summary.get("total_tokens", sum(c.get("total_tokens", 0) for c in cases))

        # ================================================================
        #  SECTION 1: KPI HERO CARDS
        # ================================================================
        st.markdown(
            """
        <h3 style="display: flex; align-items: center; gap: 0.5rem; color: #004d4d;">
            <span style="background: linear-gradient(135deg, #008080, #004d4d); color: white;
                         width: 28px; height: 28px; border-radius: 50%; display: flex;
                         align-items: center; justify-content: center; font-size: 0.9rem;">1</span>
            Key Performance Indicators
        </h3>
        """,
            unsafe_allow_html=True,
        )

        def _kpi_card(icon, value, label, color):
            return f"""
            <div style="
                background: linear-gradient(145deg, white 0%, #f0fffe 100%);
                border: 1px solid rgba(0, 128, 128, 0.15);
                border-radius: 16px; padding: 1rem; text-align: center;
                box-shadow: 0 4px 20px rgba(0, 128, 128, 0.1);
                transition: all 0.3s ease; margin-bottom: 0.5rem;
            ">
                <div style="font-size: 1.5rem; margin-bottom: 0.25rem;">{icon}</div>
                <div style="color: {color}; font-size: 1.8rem; font-weight: 700;">{value}</div>
                <div style="color: #004d4d; font-size: 0.75rem; font-weight: 600;
                    text-transform: uppercase; letter-spacing: 0.5px;">{label}</div>
            </div>"""

        r1c1, r1c2, r1c3, r1c4 = st.columns(4)
        with r1c1:
            st.markdown(_kpi_card("🎯", f"{strict_acc}%", "Strict Accuracy", "#008080"), unsafe_allow_html=True)
        with r1c2:
            st.markdown(_kpi_card("✅", f"{lenient_acc}%", "Lenient Accuracy", "#10b981"), unsafe_allow_html=True)
        with r1c3:
            st.markdown(_kpi_card("⏱", f"{avg_latency}s", "Avg Latency", "#6366f1"), unsafe_allow_html=True)
        with r1c4:
            st.markdown(_kpi_card("💲", f"${total_cost:.4f}", "Total Cost", "#f59e0b"), unsafe_allow_html=True)

        r2c1, r2c2, r2c3, r2c4 = st.columns(4)
        with r2c1:
            st.markdown(_kpi_card("🔢", f"{total_tokens:,}", "Total Tokens", "#008080"), unsafe_allow_html=True)
        with r2c2:
            st.markdown(_kpi_card("🤖", model, "Model", "#6366f1"), unsafe_allow_html=True)
        with r2c3:
            h_color = "#ef4444" if hallucination_count > 0 else "#10b981"
            st.markdown(_kpi_card("⚠️", str(hallucination_count), "Hallucinations", h_color), unsafe_allow_html=True)
        with r2c4:
            st.markdown(_kpi_card("📋", str(total_cases), "Cases Run", "#004d4d"), unsafe_allow_html=True)

        st.markdown("<div style='height: 1.5rem;'></div>", unsafe_allow_html=True)

        # ================================================================
        #  SECTION 2: CONFUSION MATRIX
        # ================================================================
        st.markdown(
            """
        <h3 style="display: flex; align-items: center; gap: 0.5rem; color: #004d4d;">
            <span style="background: linear-gradient(135deg, #008080, #004d4d); color: white;
                         width: 28px; height: 28px; border-radius: 50%; display: flex;
                         align-items: center; justify-content: center; font-size: 0.9rem;">2</span>
            Decision Confusion Matrix
        </h3>
        """,
            unsafe_allow_html=True,
        )

        expected_labels = ["APPROVE", "DENY", "EDGE_CASE"]
        actual_labels = ["APPROVE", "ESCALATE", "DENY"]
        matrix = [[0] * 3 for _ in range(3)]
        for c in cases:
            exp = c.get("expected", "")
            act = c.get("actual", "")
            if exp in expected_labels and act in actual_labels:
                ri = expected_labels.index(exp)
                ci = actual_labels.index(act)
                matrix[ri][ci] += 1

        annotations = []
        for i in range(3):
            for j in range(3):
                annotations.append(
                    go.layout.Annotation(
                        text=str(matrix[i][j]),
                        x=actual_labels[j], y=expected_labels[i],
                        showarrow=False,
                        font=dict(size=20, color="white" if matrix[i][j] > 2 else "#004d4d"),
                    )
                )

        fig_cm = go.Figure(
            data=go.Heatmap(
                z=matrix,
                x=actual_labels,
                y=expected_labels,
                colorscale=[[0, "#e0f2f1"], [0.5, "#4db6ac"], [1, "#00695c"]],
                showscale=False,
                hovertemplate="Expected: %{y}<br>Actual: %{x}<br>Count: %{z}<extra></extra>",
            )
        )
        fig_cm.update_layout(
            xaxis_title="Actual Decision",
            yaxis_title="Expected Outcome",
            yaxis=dict(autorange="reversed"),
            height=350,
            margin=dict(l=20, r=20, t=30, b=20),
            paper_bgcolor="rgba(0,0,0,0)",
            plot_bgcolor="rgba(0,0,0,0)",
            font=dict(family="Inter, sans-serif", color="#004d4d"),
            annotations=annotations,
        )
        st.plotly_chart(fig_cm, use_container_width=True)

        st.markdown("<div style='height: 1rem;'></div>", unsafe_allow_html=True)

        # ================================================================
        #  SECTION 3: PER-CASE RESULTS TABLE
        # ================================================================
        st.markdown(
            """
        <h3 style="display: flex; align-items: center; gap: 0.5rem; color: #004d4d;">
            <span style="background: linear-gradient(135deg, #008080, #004d4d); color: white;
                         width: 28px; height: 28px; border-radius: 50%; display: flex;
                         align-items: center; justify-content: center; font-size: 0.9rem;">3</span>
            Per-Case Results
        </h3>
        """,
            unsafe_allow_html=True,
        )

        dec_badge_colors = {
            "APPROVE": ("#10b981", "#d1fae5", "#065f46"),
            "ESCALATE": ("#f59e0b", "#fef3c7", "#92400e"),
            "DENY": ("#ef4444", "#fee2e2", "#991b1b"),
        }
        score_badge_colors = {
            "CORRECT": ("#10b981", "#d1fae5", "#065f46"),
            "ACCEPTABLE": ("#008080", "#e0f2f1", "#004d4d"),
            "PARTIAL": ("#f59e0b", "#fef3c7", "#92400e"),
            "INCORRECT": ("#ef4444", "#fee2e2", "#991b1b"),
        }

        def _badge(text, colors):
            border, bg, fg = colors.get(text, ("#6b7280", "#f3f4f6", "#374151"))
            return (f'<span style="background:{bg}; color:{fg}; border:1px solid {border}; '
                    f'padding:0.15rem 0.5rem; border-radius:10px; font-size:0.75rem; '
                    f'font-weight:600;">{text}</span>')

        table_rows = ""
        for c in cases:
            table_rows += f"""<tr style="border-bottom: 1px solid #e0f2f1;">
                <td style="padding:0.5rem; font-weight:600; color:#004d4d;">{c['tc_id']}</td>
                <td style="padding:0.5rem; color:#004d4d;">{c.get('payer','')}</td>
                <td style="padding:0.5rem; color:#004d4d;">{c.get('procedure','')}</td>
                <td style="padding:0.5rem;">{_badge(c['expected'], dec_badge_colors)}</td>
                <td style="padding:0.5rem;">{_badge(c['actual'], dec_badge_colors)}</td>
                <td style="padding:0.5rem;">{_badge(c['score'], score_badge_colors)}</td>
                <td style="padding:0.5rem; text-align:center; color:#008080; font-weight:600;">{c.get('confidence',0)}%</td>
                <td style="padding:0.5rem; text-align:center; color:#6366f1;">{c.get('latency_s',0):.1f}s</td>
                <td style="padding:0.5rem; text-align:right; color:#f59e0b; font-weight:600;">${c.get('cost_usd',0):.4f}</td>
            </tr>"""

        st.markdown(
            f"""
        <div style="background: white; border-radius: 12px; overflow: hidden;
            box-shadow: 0 4px 20px rgba(0,128,128,0.1); border: 1px solid rgba(0,128,128,0.15);">
            <table style="width:100%; border-collapse: collapse; font-size: 0.85rem;">
                <thead>
                    <tr style="background: linear-gradient(135deg, #008080 0%, #004d4d 100%);">
                        <th style="padding:0.6rem; color:white; text-align:left;">TC</th>
                        <th style="padding:0.6rem; color:white; text-align:left;">Payer</th>
                        <th style="padding:0.6rem; color:white; text-align:left;">Procedure</th>
                        <th style="padding:0.6rem; color:white; text-align:left;">Expected</th>
                        <th style="padding:0.6rem; color:white; text-align:left;">Actual</th>
                        <th style="padding:0.6rem; color:white; text-align:left;">Score</th>
                        <th style="padding:0.6rem; color:white; text-align:center;">Conf</th>
                        <th style="padding:0.6rem; color:white; text-align:center;">Latency</th>
                        <th style="padding:0.6rem; color:white; text-align:right;">Cost</th>
                    </tr>
                </thead>
                <tbody>{table_rows}</tbody>
            </table>
        </div>
        """,
            unsafe_allow_html=True,
        )

        st.markdown("<div style='height: 1.5rem;'></div>", unsafe_allow_html=True)

        # ================================================================
        #  SECTION 4: CHARTS ROW
        # ================================================================
        st.markdown(
            """
        <h3 style="display: flex; align-items: center; gap: 0.5rem; color: #004d4d;">
            <span style="background: linear-gradient(135deg, #008080, #004d4d); color: white;
                         width: 28px; height: 28px; border-radius: 50%; display: flex;
                         align-items: center; justify-content: center; font-size: 0.9rem;">4</span>
            Analytics
        </h3>
        """,
            unsafe_allow_html=True,
        )

        chart_left, chart_right = st.columns(2)

        with chart_left:
            # Donut chart: Score Distribution
            score_counts = {"CORRECT": correct, "ACCEPTABLE": acceptable,
                            "PARTIAL": partial, "INCORRECT": incorrect}
            labels = [k for k, v in score_counts.items() if v > 0]
            values = [v for v in score_counts.values() if v > 0]
            donut_colors = {"CORRECT": "#10b981", "ACCEPTABLE": "#008080",
                            "PARTIAL": "#f59e0b", "INCORRECT": "#ef4444"}
            colors = [donut_colors[l] for l in labels]

            fig_donut = go.Figure(data=[go.Pie(
                labels=labels, values=values, hole=0.55,
                marker=dict(colors=colors, line=dict(color="white", width=2)),
                textinfo="label+value",
                textfont=dict(size=12),
                hovertemplate="%{label}: %{value} cases (%{percent})<extra></extra>",
            )])
            fig_donut.update_layout(
                title=dict(text="Score Distribution", font=dict(color="#004d4d", size=16)),
                height=350,
                margin=dict(l=20, r=20, t=50, b=20),
                paper_bgcolor="rgba(0,0,0,0)",
                font=dict(family="Inter, sans-serif", color="#004d4d"),
                showlegend=False,
            )
            st.plotly_chart(fig_donut, use_container_width=True)

        with chart_right:
            # Bar chart: Latency by Case
            tc_ids = [c["tc_id"] for c in cases]
            latencies = [c.get("latency_s", 0) for c in cases]
            bar_colors = []
            score_color_map = {"CORRECT": "#10b981", "ACCEPTABLE": "#008080",
                               "PARTIAL": "#f59e0b", "INCORRECT": "#ef4444"}
            for c in cases:
                bar_colors.append(score_color_map.get(c.get("score", ""), "#6b7280"))

            fig_bar = go.Figure(data=[go.Bar(
                x=tc_ids, y=latencies,
                marker_color=bar_colors,
                hovertemplate="<b>%{x}</b><br>Latency: %{y:.1f}s<extra></extra>",
            )])
            fig_bar.update_layout(
                title=dict(text="Latency by Test Case", font=dict(color="#004d4d", size=16)),
                xaxis_title="Test Case",
                yaxis_title="Latency (seconds)",
                height=350,
                margin=dict(l=20, r=20, t=50, b=20),
                paper_bgcolor="rgba(0,0,0,0)",
                plot_bgcolor="rgba(0,0,0,0)",
                font=dict(family="Inter, sans-serif", color="#004d4d"),
                xaxis=dict(tickangle=-45),
            )
            fig_bar.update_yaxes(gridcolor="rgba(0,128,128,0.1)")
            st.plotly_chart(fig_bar, use_container_width=True)

        st.markdown("<div style='height: 1.5rem;'></div>", unsafe_allow_html=True)

        # ================================================================
        #  SECTION 5: HALLUCINATION DETECTION
        # ================================================================
        st.markdown(
            """
        <h3 style="display: flex; align-items: center; gap: 0.5rem; color: #004d4d;">
            <span style="background: linear-gradient(135deg, #008080, #004d4d); color: white;
                         width: 28px; height: 28px; border-radius: 50%; display: flex;
                         align-items: center; justify-content: center; font-size: 0.9rem;">5</span>
            Hallucination Detection
        </h3>
        <p style="color: #5f9ea0; font-size: 0.85rem; margin-top: -0.25rem;">
            Flags cases where Agent 2 cited evidence with &lt;20% word overlap with the original clinical notes --
            indicating potentially fabricated or hallucinated evidence.
        </p>
        """,
            unsafe_allow_html=True,
        )

        if hallucination_count == 0:
            st.markdown(
                """
            <div style="
                background: linear-gradient(135deg, #d1fae5 0%, white 100%);
                border-radius: 12px; padding: 1.25rem;
                border-left: 4px solid #10b981;
                box-shadow: 0 4px 15px rgba(16,185,129,0.1);
            ">
                <div style="display: flex; align-items: center; gap: 0.5rem;">
                    <span style="font-size: 1.5rem;">✅</span>
                    <span style="color: #065f46; font-weight: 700; font-size: 1.1rem;">
                        No Hallucinations Detected
                    </span>
                </div>
                <p style="color: #065f46; margin: 0.25rem 0 0 2rem; font-size: 0.9rem;">
                    All Agent 2 evidence citations have sufficient overlap with the original clinical notes.
                </p>
            </div>
            """,
                unsafe_allow_html=True,
            )
        else:
            st.markdown(
                f"""
            <div style="
                background: linear-gradient(135deg, #fee2e2 0%, white 100%);
                border-radius: 12px; padding: 1rem;
                border-left: 4px solid #ef4444; margin-bottom: 1rem;
                box-shadow: 0 4px 15px rgba(239,68,68,0.1);
            ">
                <span style="font-size: 1.2rem;">⚠️</span>
                <span style="color: #991b1b; font-weight: 700;">
                    {hallucination_count} Potential Hallucination{'s' if hallucination_count != 1 else ''} Detected
                </span>
            </div>
            """,
                unsafe_allow_html=True,
            )
            for h in hallucinations:
                ev_text = h["fabricated_evidence"]
                if len(ev_text) > 200:
                    ev_text = ev_text[:197] + "..."
                st.markdown(
                    f"""
                <div style="
                    background: #fff5f5; border-radius: 10px; padding: 0.75rem 1rem;
                    margin-bottom: 0.5rem; border-left: 4px solid #ef4444;
                ">
                    <div style="display: flex; justify-content: space-between; flex-wrap: wrap;">
                        <span style="color: #991b1b; font-weight: 700;">{h['tc_id']} - Criterion #{h['criterion_id']}</span>
                        <span style="background: #fee2e2; color: #991b1b; padding: 0.1rem 0.5rem;
                            border-radius: 8px; font-size: 0.75rem; font-weight: 600;">
                            {h['overlap_pct']}% overlap
                        </span>
                    </div>
                    <div style="color: #004d4d; font-size: 0.85rem; margin-top: 0.25rem;">
                        <b>Criterion:</b> {h['criterion'][:100]}
                    </div>
                    <div style="color: #991b1b; font-size: 0.85rem; margin-top: 0.25rem;
                        background: #fee2e2; padding: 0.4rem 0.6rem; border-radius: 6px;">
                        <b>Cited Evidence:</b> "{ev_text}"
                    </div>
                </div>
                """,
                    unsafe_allow_html=True,
                )

        # ================================================================
        #  SECTION 6: CITATION ACCURACY ANALYSIS
        # ================================================================
        # Check if citation data exists in the results
        has_citations = any(c.get("citation_accuracy_pct") is not None for c in cases)

        if has_citations:
            st.markdown(
                """
            <h3 style="display: flex; align-items: center; gap: 0.5rem; color: #004d4d;">
                <span style="background: linear-gradient(135deg, #008080, #004d4d); color: white;
                             width: 28px; height: 28px; border-radius: 50%; display: flex;
                             align-items: center; justify-content: center; font-size: 0.9rem;">6</span>
                Citation Accuracy &amp; Safety Gate
            </h3>
            <p style="color: #5f9ea0; font-size: 0.85rem; margin-top: -0.25rem;">
                Verifies that Agent 2's evidence citations are grounded in actual clinical notes.
                Unverified citations trigger the safety gate, forcing escalation to human review.
            </p>
            """,
                unsafe_allow_html=True,
            )

            # Citation KPI cards
            cite_cases = [c for c in cases if c.get("citation_accuracy_pct") is not None]
            avg_cite_acc = round(sum(c["citation_accuracy_pct"] for c in cite_cases) / len(cite_cases), 1) if cite_cases else 0
            total_citations = summary.get("total_citations", sum(c.get("citations_total", 0) for c in cases))
            total_verified = summary.get("total_verified", sum(c.get("citations_verified", 0) for c in cases))
            sg_count = summary.get("safety_gate_trigger_count", sum(1 for c in cases if c.get("safety_gate_triggered")))
            rollout_ph = eval_data.get("rollout_phase", "N/A")

            cit_c1, cit_c2, cit_c3, cit_c4 = st.columns(4)
            cite_acc_color = "#10b981" if avg_cite_acc >= 80 else ("#f59e0b" if avg_cite_acc >= 50 else "#ef4444")
            with cit_c1:
                st.markdown(_kpi_card("\U0001f4ce", f"{avg_cite_acc}%", "Avg Citation Accuracy", cite_acc_color), unsafe_allow_html=True)
            with cit_c2:
                st.markdown(_kpi_card("\u2714", f"{total_verified}/{total_citations}", "Citations Verified", "#008080"), unsafe_allow_html=True)
            with cit_c3:
                sg_color = "#ef4444" if sg_count > 0 else "#10b981"
                st.markdown(_kpi_card("\U0001f6e1", str(sg_count), "Safety Gate Triggers", sg_color), unsafe_allow_html=True)
            with cit_c4:
                st.markdown(_kpi_card("\U0001f4cb", f"Phase {rollout_ph}", "Rollout Phase", "#6366f1"), unsafe_allow_html=True)

            st.markdown("<div style='height: 1rem;'></div>", unsafe_allow_html=True)

            # Per-case citation accuracy bar chart
            cite_tc_ids = [c["tc_id"] for c in cite_cases]
            cite_accs = [c["citation_accuracy_pct"] for c in cite_cases]
            cite_bar_colors = ["#10b981" if a >= 80 else ("#f59e0b" if a >= 50 else "#ef4444") for a in cite_accs]
            sg_markers = [c.get("safety_gate_triggered", False) for c in cite_cases]

            fig_cite = go.Figure(data=[go.Bar(
                x=cite_tc_ids, y=cite_accs,
                marker_color=cite_bar_colors,
                hovertemplate="<b>%{x}</b><br>Citation Accuracy: %{y:.1f}%<extra></extra>",
            )])
            # Add safety gate markers
            sg_x = [tc for tc, sg in zip(cite_tc_ids, sg_markers) if sg]
            sg_y = [acc for acc, sg in zip(cite_accs, sg_markers) if sg]
            if sg_x:
                fig_cite.add_trace(go.Scatter(
                    x=sg_x, y=sg_y, mode="markers",
                    marker=dict(symbol="x", size=14, color="#ef4444", line=dict(width=2, color="#991b1b")),
                    name="Safety Gate Triggered",
                    hovertemplate="<b>%{x}</b><br>SAFETY GATE TRIGGERED<extra></extra>",
                ))
            fig_cite.add_hline(y=75, line_dash="dash", line_color="#f59e0b", annotation_text="Threshold (75%)")
            fig_cite.update_layout(
                title=dict(text="Citation Accuracy by Test Case", font=dict(color="#004d4d", size=16)),
                xaxis_title="Test Case",
                yaxis_title="Citation Accuracy (%)",
                yaxis=dict(range=[0, 105]),
                height=350,
                margin=dict(l=20, r=20, t=50, b=20),
                paper_bgcolor="rgba(0,0,0,0)",
                plot_bgcolor="rgba(0,0,0,0)",
                font=dict(family="Inter, sans-serif", color="#004d4d"),
                xaxis=dict(tickangle=-45),
                showlegend=bool(sg_x),
            )
            fig_cite.update_yaxes(gridcolor="rgba(0,128,128,0.1)")
            st.plotly_chart(fig_cite, use_container_width=True)

            # Unverified citations detail table
            unverified_rows = []
            for c in cases:
                a2 = c.get("agent_2_output", {})
                for cr in a2.get("criteria_results", []):
                    citation = cr.get("citation", {})
                    if citation.get("quote_verified") is False:
                        unverified_rows.append({
                            "TC": c["tc_id"],
                            "Criterion": f"#{cr.get('criterion_id', '?')}: {cr.get('criterion', '')[:60]}",
                            "Exact Quote": (citation.get("exact_quote", "")[:80] + "...") if len(citation.get("exact_quote", "")) > 80 else citation.get("exact_quote", ""),
                            "Match Score": f"{citation.get('match_score', 0)*100:.0f}%",
                            "Source": citation.get("source_document", "N/A"),
                        })

            if unverified_rows:
                st.markdown(
                    f"""<div style="background: linear-gradient(135deg, #fee2e2 0%, white 100%);
                        border-radius: 12px; padding: 1rem; border-left: 4px solid #ef4444;
                        margin-bottom: 1rem;">
                        <span style="font-size: 1.1rem;">&#9888;</span>
                        <span style="color: #991b1b; font-weight: 700;">
                            {len(unverified_rows)} Unverified Citation{'s' if len(unverified_rows) != 1 else ''}
                        </span>
                        <span style="color: #991b1b; font-size: 0.85rem;">
                            -- these citations could not be matched to source clinical notes
                        </span>
                    </div>""",
                    unsafe_allow_html=True,
                )
                st.dataframe(pd.DataFrame(unverified_rows), use_container_width=True, hide_index=True)
            else:
                st.markdown(
                    """<div style="background: linear-gradient(135deg, #d1fae5 0%, white 100%);
                        border-radius: 12px; padding: 1rem; border-left: 4px solid #10b981;">
                        <span style="font-size: 1.1rem;">&#10004;</span>
                        <span style="color: #065f46; font-weight: 700;">
                            All citations verified against source clinical notes
                        </span>
                    </div>""",
                    unsafe_allow_html=True,
                )

        else:
            st.markdown(
                """
            <div style="background: linear-gradient(135deg, #fef3c7 0%, #fff 100%);
                border-radius: 12px; padding: 1rem; border: 1px dashed #f59e0b; margin: 1.5rem 0;">
                <span style="font-size: 1rem;">&#128196;</span>
                <span style="color: #92400e; font-weight: 600;">Citation Accuracy</span>
                <span style="color: #92400e; font-size: 0.85rem;">
                    -- Re-run the test suite to generate citation metrics:
                    <code style="background: #92400e; color: white; padding: 0.15rem 0.5rem;
                        border-radius: 4px;">python run_test_suite.py</code>
                </span>
            </div>
            """,
                unsafe_allow_html=True,
            )

        st.markdown("<div style='height: 1.5rem;'></div>", unsafe_allow_html=True)

        # --- Full JSON expander ---
        with st.expander("Full Evaluation Data (JSON)"):
            st.json(eval_data)

# =====================================================================
# TAB 4: ROI COMPARISON — Side-by-Side Manual vs AI Pipeline
# =====================================================================
with tab4:
    st.markdown("""
        <div style="background: linear-gradient(135deg, var(--teal-primary) 0%, var(--teal-dark) 100%);
            border-radius: 12px; padding: 1.5rem 2rem; margin-bottom: 1.5rem;">
            <h2 style="color: white; margin: 0; font-size: 1.6rem;">Manual Review vs AI Pipeline</h2>
            <p style="color: #b2dfdb; margin: 0.3rem 0 0 0; font-size: 1rem;">
                What takes hours manually — this pipeline does in seconds. Here's the math.</p>
        </div>
    """, unsafe_allow_html=True)

    col_manual, col_vs, col_ai = st.columns([5, 1, 5])

    with col_manual:
        st.markdown("""
            <div style="background: linear-gradient(145deg, #fff5f5 0%, #fee2e2 100%);
                border-radius: 12px; padding: 1.5rem; border: 2px solid #ef4444; min-height: 420px;">
                <h3 style="color: #991b1b; text-align: center; margin-bottom: 1.2rem;">
                    Manual PA Review</h3>
                <div style="text-align: center; font-size: 3rem; font-weight: 800; color: #ef4444;
                    margin-bottom: 0.5rem;">4-8 hrs</div>
                <div style="text-align: center; color: #991b1b; font-size: 0.9rem;
                    margin-bottom: 1.5rem;">Average time per case</div>
                <div style="background: white; border-radius: 8px; padding: 0.8rem;
                    margin-bottom: 0.5rem; border-left: 4px solid #ef4444;">
                    <b style="color: #991b1b;">Cost:</b>
                    <span style="color: #374151; float: right; font-weight: 600;">$15 - $25 per review</span></div>
                <div style="background: white; border-radius: 8px; padding: 0.8rem;
                    margin-bottom: 0.5rem; border-left: 4px solid #ef4444;">
                    <b style="color: #991b1b;">Audit Trail:</b>
                    <span style="color: #374151; float: right; font-weight: 600;">None or manual notes</span></div>
                <div style="background: white; border-radius: 8px; padding: 0.8rem;
                    margin-bottom: 0.5rem; border-left: 4px solid #ef4444;">
                    <b style="color: #991b1b;">Consistency:</b>
                    <span style="color: #374151; float: right; font-weight: 600;">Reviewer-dependent</span></div>
                <div style="background: white; border-radius: 8px; padding: 0.8rem;
                    margin-bottom: 0.5rem; border-left: 4px solid #ef4444;">
                    <b style="color: #991b1b;">Citation Trace:</b>
                    <span style="color: #374151; float: right; font-weight: 600;">Not available</span></div>
                <div style="background: white; border-radius: 8px; padding: 0.8rem;
                    border-left: 4px solid #ef4444;">
                    <b style="color: #991b1b;">Scalability:</b>
                    <span style="color: #374151; float: right; font-weight: 600;">Linear (more staff)</span></div>
            </div>
        """, unsafe_allow_html=True)

    with col_vs:
        st.markdown("""
            <div style="display: flex; align-items: center; justify-content: center;
                height: 420px; font-size: 2.5rem; font-weight: 800; color: #008080;">
                VS
            </div>
        """, unsafe_allow_html=True)

    with col_ai:
        st.markdown("""
            <div style="background: linear-gradient(145deg, #e0f7fa 0%, #b2dfdb 100%);
                border-radius: 12px; padding: 1.5rem; border: 2px solid #008080; min-height: 420px;">
                <h3 style="color: #004d4d; text-align: center; margin-bottom: 1.2rem;">
                    AI Pipeline (3-Agent)</h3>
                <div style="text-align: center; font-size: 3rem; font-weight: 800; color: #008080;
                    margin-bottom: 0.5rem;">47 sec</div>
                <div style="text-align: center; color: #004d4d; font-size: 0.9rem;
                    margin-bottom: 1.5rem;">Average time per case</div>
                <div style="background: white; border-radius: 8px; padding: 0.8rem;
                    margin-bottom: 0.5rem; border-left: 4px solid #008080;">
                    <b style="color: #004d4d;">Cost:</b>
                    <span style="color: #374151; float: right; font-weight: 600;">$0.04 per review</span></div>
                <div style="background: white; border-radius: 8px; padding: 0.8rem;
                    margin-bottom: 0.5rem; border-left: 4px solid #008080;">
                    <b style="color: #004d4d;">Audit Trail:</b>
                    <span style="color: #374151; float: right; font-weight: 600;">Full auto-generated</span></div>
                <div style="background: white; border-radius: 8px; padding: 0.8rem;
                    margin-bottom: 0.5rem; border-left: 4px solid #008080;">
                    <b style="color: #004d4d;">Consistency:</b>
                    <span style="color: #374151; float: right; font-weight: 600;">96.8% citation accuracy</span></div>
                <div style="background: white; border-radius: 8px; padding: 0.8rem;
                    margin-bottom: 0.5rem; border-left: 4px solid #008080;">
                    <b style="color: #004d4d;">Citation Trace:</b>
                    <span style="color: #374151; float: right; font-weight: 600;">Every quote verified</span></div>
                <div style="background: white; border-radius: 8px; padding: 0.8rem;
                    border-left: 4px solid #008080;">
                    <b style="color: #004d4d;">Scalability:</b>
                    <span style="color: #374151; float: right; font-weight: 600;">Infinite (API-driven)</span></div>
            </div>
        """, unsafe_allow_html=True)

    st.markdown("<div style='height: 1.5rem;'></div>", unsafe_allow_html=True)

    # --- Unit Economics ---
    st.markdown("""
        <div style="background: linear-gradient(145deg, #f0fffe 0%, #e0f2f1 100%);
            border-radius: 12px; padding: 1.5rem; border: 1px solid #b2dfdb; margin-bottom: 1rem;">
            <h3 style="color: #004d4d; margin-bottom: 1rem;">Unit Economics at Scale</h3>
        </div>
    """, unsafe_allow_html=True)

    ec1, ec2, ec3, ec4 = st.columns(4)
    economics = [
        ("35M+", "PA Requests / Year (US)", "#008080", "#e0f7fa"),
        ("$20B+", "Annual Manual Review Cost", "#ef4444", "#fee2e2"),
        ("$1.4M", "AI Cost for 35M Requests", "#008080", "#e0f7fa"),
        ("500x", "Cost Reduction", "#d4af37", "#fef3c7"),
    ]
    for col, (val, label, color, bg) in zip([ec1, ec2, ec3, ec4], economics):
        with col:
            st.markdown(f"""
                <div style="background: {bg}; border-radius: 10px; padding: 1rem;
                    text-align: center; border: 2px solid {color};">
                    <div style="font-size: 2rem; font-weight: 800; color: {color};">{val}</div>
                    <div style="font-size: 0.8rem; color: #475569; margin-top: 0.3rem;">{label}</div>
                </div>
            """, unsafe_allow_html=True)

    st.markdown("<div style='height: 1rem;'></div>", unsafe_allow_html=True)

    # Revenue projection
    st.markdown("""
        <div style="background: linear-gradient(135deg, #004d4d 0%, #008080 100%);
            border-radius: 12px; padding: 1.5rem; color: white;">
            <h4 style="color: #40e0d0; margin-bottom: 0.8rem;">Revenue Model</h4>
            <div style="display: flex; gap: 1rem; flex-wrap: wrap;">
                <div style="flex: 1; background: rgba(255,255,255,0.1); border-radius: 8px;
                    padding: 1rem; min-width: 200px;">
                    <div style="color: #b2dfdb; font-size: 0.8rem;">Even at $1/request</div>
                    <div style="font-size: 1.3rem; font-weight: 700; color: #40e0d0;">95% discount to manual</div>
                </div>
                <div style="flex: 1; background: rgba(255,255,255,0.1); border-radius: 8px;
                    padding: 1rem; min-width: 200px;">
                    <div style="color: #b2dfdb; font-size: 0.8rem;">1M requests at $1 each</div>
                    <div style="font-size: 1.3rem; font-weight: 700; color: #40e0d0;">$960K net revenue</div>
                </div>
                <div style="flex: 1; background: rgba(255,255,255,0.1); border-radius: 8px;
                    padding: 1rem; min-width: 200px;">
                    <div style="color: #b2dfdb; font-size: 0.8rem;">Gross margin per request</div>
                    <div style="font-size: 1.3rem; font-weight: 700; color: #40e0d0;">96% ($0.96 / $1.00)</div>
                </div>
            </div>
        </div>
    """, unsafe_allow_html=True)

    st.markdown("""
        <div style="text-align: center; margin-top: 1.5rem; padding: 1rem;
            background: #f0fffe; border-radius: 8px; border-left: 4px solid #008080;">
            <span style="color: #004d4d; font-weight: 700; font-size: 0.95rem;">
                Built with 100% synthetic data. No real PHI. But the architecture is production-grade.
                Because in healthcare, "it worked in the demo" doesn't count.</span>
        </div>
    """, unsafe_allow_html=True)

# =====================================================================
# TAB 5: EARLY ACCESS — Waitlist / Lead Capture
# =====================================================================
with tab5:
    st.markdown("""
        <div style="background: linear-gradient(135deg, var(--teal-primary) 0%, var(--teal-dark) 100%);
            border-radius: 12px; padding: 2rem; margin-bottom: 1.5rem; text-align: center;">
            <h2 style="color: white; margin: 0; font-size: 1.8rem;">Get Early Access</h2>
            <p style="color: #b2dfdb; margin: 0.5rem 0 0 0; font-size: 1.1rem;">
                Be among the first health systems to deploy AI-powered Prior Auth decisioning
                with full citation traceability and safety gating.</p>
        </div>
    """, unsafe_allow_html=True)

    col_form, col_info = st.columns([3, 2])

    with col_form:
        st.markdown("""
            <div style="background: linear-gradient(145deg, #f0fffe 0%, #e0f2f1 100%);
                border-radius: 12px; padding: 1.5rem; border: 1px solid #b2dfdb;">
                <h3 style="color: #004d4d; margin-bottom: 0.5rem;">Join the Waitlist</h3>
                <p style="color: #5f9ea0; font-size: 0.9rem; margin-bottom: 1rem;">
                    We'll reach out when we're ready for pilot partners.</p>
            </div>
        """, unsafe_allow_html=True)

        with st.form("waitlist_form"):
            wl_name = st.text_input("Your Name")
            wl_email = st.text_input("Email Address")
            wl_org = st.text_input("Organization / Health System")
            wl_role = st.selectbox("Your Role", [
                "Select...",
                "CIO / CTO / CMIO",
                "VP / Director of IT",
                "VP / Director of Clinical Operations",
                "Medical Director",
                "Product Manager",
                "Innovation Lead",
                "Investor / VC",
                "Other"
            ])
            wl_volume = st.selectbox("Monthly PA Volume (approx)", [
                "Select...",
                "Under 1,000",
                "1,000 - 10,000",
                "10,000 - 100,000",
                "100,000+",
                "Not sure"
            ])
            wl_interest = st.text_area("What interests you most about this pipeline?", height=80)
            submitted = st.form_submit_button("Join Early Access", type="primary")

            if submitted:
                if wl_name and wl_email and wl_org and wl_role != "Select...":
                    # Store in session state (in production, this goes to a database)
                    if "waitlist" not in st.session_state:
                        st.session_state.waitlist = []
                    st.session_state.waitlist.append({
                        "name": wl_name,
                        "email": wl_email,
                        "org": wl_org,
                        "role": wl_role,
                        "volume": wl_volume,
                        "interest": wl_interest,
                    })
                    st.success(f"Thank you {wl_name}! You're on the early access list. We'll be in touch.")
                    st.balloons()
                else:
                    st.warning("Please fill in all required fields (Name, Email, Organization, Role).")

    with col_info:
        st.markdown("""
            <div style="background: linear-gradient(145deg, #e0f7fa 0%, #b2dfdb 100%);
                border-radius: 12px; padding: 1.5rem; border: 2px solid #008080; margin-bottom: 1rem;">
                <h4 style="color: #004d4d; margin-bottom: 1rem;">What You Get</h4>
                <div style="background: white; border-radius: 8px; padding: 0.7rem;
                    margin-bottom: 0.5rem; border-left: 4px solid #008080;">
                    <b style="color: #004d4d;">Free 2-week pilot</b><br>
                    <span style="color: #5f9ea0; font-size: 0.85rem;">Run against your historical PA data</span></div>
                <div style="background: white; border-radius: 8px; padding: 0.7rem;
                    margin-bottom: 0.5rem; border-left: 4px solid #008080;">
                    <b style="color: #004d4d;">Custom policy configuration</b><br>
                    <span style="color: #5f9ea0; font-size: 0.85rem;">Your payer contracts, your criteria</span></div>
                <div style="background: white; border-radius: 8px; padding: 0.7rem;
                    margin-bottom: 0.5rem; border-left: 4px solid #008080;">
                    <b style="color: #004d4d;">Full eval report</b><br>
                    <span style="color: #5f9ea0; font-size: 0.85rem;">Citation accuracy, safety gate triggers, ROI analysis</span></div>
                <div style="background: white; border-radius: 8px; padding: 0.7rem;
                    border-left: 4px solid #008080;">
                    <b style="color: #004d4d;">Architecture walkthrough</b><br>
                    <span style="color: #5f9ea0; font-size: 0.85rem;">1-on-1 with the builder</span></div>
            </div>
        """, unsafe_allow_html=True)

        st.markdown("""
            <div style="background: linear-gradient(135deg, #004d4d 0%, #008080 100%);
                border-radius: 12px; padding: 1.2rem; color: white; text-align: center;">
                <div style="font-size: 0.8rem; color: #b2dfdb;">Pipeline Stats</div>
                <div style="font-size: 1.8rem; font-weight: 800; color: #40e0d0;">96.8%</div>
                <div style="font-size: 0.85rem; color: #b2dfdb;">Citation Accuracy</div>
                <div style="margin-top: 0.5rem; font-size: 1.8rem; font-weight: 800; color: #40e0d0;">$0.04</div>
                <div style="font-size: 0.85rem; color: #b2dfdb;">Per Decision</div>
                <div style="margin-top: 0.5rem; font-size: 1.8rem; font-weight: 800; color: #ef4444;">ZERO</div>
                <div style="font-size: 0.85rem; color: #b2dfdb;">Hallucinated Approvals</div>
            </div>
        """, unsafe_allow_html=True)

        # Show waitlist count if any
        wl_count = len(st.session_state.get("waitlist", []))
        if wl_count > 0:
            st.markdown(f"""
                <div style="background: #fef3c7; border-radius: 8px; padding: 0.8rem;
                    margin-top: 1rem; text-align: center; border: 1px solid #f59e0b;">
                    <span style="color: #92400e; font-weight: 700;">
                        {wl_count} {'person has' if wl_count == 1 else 'people have'} joined early access</span>
                </div>
            """, unsafe_allow_html=True)
