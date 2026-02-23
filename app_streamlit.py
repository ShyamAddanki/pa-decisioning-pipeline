# app_streamlit.py

import streamlit as st
import pandas as pd
import requests
import streamlit.components.v1 as components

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

tab1, tab2 = st.tabs(["Create Request", "Dashboard"])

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

            with st.expander("Full Decision Details"):
                st.json(d)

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
                ["MRI_LUMBAR", "PT_KNEE", "CT_HEAD", "SURG_ORTHO"],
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

            with st.expander("Full Decision Details"):
                st.json(d)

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
