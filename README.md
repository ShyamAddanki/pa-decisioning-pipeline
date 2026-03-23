---
title: PA Decisioning Pipeline
emoji: 🏥
colorFrom: teal
colorTo: blue
sdk: streamlit
sdk_version: 1.36.0
app_file: app_streamlit.py
pinned: true
---

# Prior Authorization AI Decisioning Pipeline

**3 Agents | 18 Orchestration Nodes | 6 Automation Layers | Zero Hallucinated Approvals**

A production-architected AI pipeline that automates Prior Authorization decisions with full citation traceability, safety gating, and human-in-the-loop escalation. Built to prove one thing: **healthcare AI must show its work or stay out of the workflow.**

> **Live Demo:** [Try it on HuggingFace Spaces](https://huggingface.co/spaces/ShyamAddanki/pa-decisioning-poc)

---

## The Problem

Prior auth reviewers spend **4-8 hours per case**. Most AI solutions make fast decisions but can't explain _which clinical note_, _which paragraph_, _which sentence_ led to the decision. That's not automation — it's a liability.

## The Solution

A 3-agent pipeline where every decision is traceable to the exact source note:

```
Agent 1: Policy Retrieval     → Pulls payer criteria, required docs, exclusions
Agent 2: Clinical Evaluation  → Matches evidence to criteria with exact citations
Agent 3: Decision Rendering   → APPROVE, DENY, or ESCALATE with full audit trail
```

**When it's unsure — it ESCALATES. Never fabricates. Never guesses.**

---

## Architecture

```
                    ┌─────────────────────────────────────────┐
                    │         LAYER 1: INTAKE                 │
                    │  Webhook → Extract Fields → Validate    │
                    └──────────────┬──────────────────────────┘
                                   │
                    ┌──────────────▼──────────────────────────┐
                    │       LAYER 2: PRE-PROCESS              │
                    │   Duplicate Detection | Urgency Router  │
                    └──────────────┬──────────────────────────┘
                                   │
                    ┌──────────────▼──────────────────────────┐
                    │        LAYER 3: ENRICH                  │
                    │  Policy │ Clinical │ Eligibility → Merge│
                    └──────────────┬──────────────────────────┘
                                   │
              ┌────────────────────▼────────────────────────────┐
              │              LAYER 4: AI AGENTS                 │
              │                                                 │
              │  Agent 1 ──→ Agent 2 ──→ verify_citations()    │
              │                    ──→ safety_gate()            │
              │                    ──→ Agent 3                  │
              │                                    (gpt-5.2)   │
              └────────────────────┬────────────────────────────┘
                                   │
                    ┌──────────────▼──────────────────────────┐
                    │       LAYER 5: GUARDRAILS               │
                    │  Confidence Gate (>=70%) → Human Review  │
                    │  Timeout Escalation (24hr)               │
                    └──────────────┬──────────────────────────┘
                                   │
                    ┌──────────────▼──────────────────────────┐
                    │        LAYER 6: OUTPUT                   │
                    │  Letter Gen │ Audit Log │ Anomaly Alert  │
                    └─────────────────────────────────────────┘
```

---

## Results (20 Synthetic Test Cases)

| Metric | Value |
|--------|-------|
| Citation Accuracy | **96.8%** (311/323 verified) |
| Hallucinated Approvals | **Zero** |
| Cost Per Decision | **$0.04** |
| Avg Latency | **54.9s** |
| Safety Gates Triggered | **7** (forced human review) |
| Unverified Citations Flagged | **12** (potential hallucinations blocked) |

---

## Key Features

### Citation Verification (the differentiator)
Every evidence citation from Agent 2 is programmatically verified against the original clinical notes using fuzzy matching. Unverified citations trigger the safety gate — **no auto-approval with unverified evidence.**

```python
# pa_agents.py - Line 360
verify_citations()      # Fuzzy-match every quote to source notes
agent_citation_judge()  # Optional LLM-as-judge verification pass
safety_gate()           # Blocks unverified auto-approvals
```

### Safety Gate
If ANY citation cannot be verified → the system forces **ESCALATE**, regardless of the agent's decision. Zero tolerance for hallucinated evidence in clinical decisions.

### 18-Node n8n Orchestration
The `n8n_pa_workflow.json` is a production-ready workflow handling:
- Intake validation & duplicate detection
- Urgency routing (Urgent/Emergency fast-track)
- Parallel data enrichment (3 sources)
- Sequential agent chain (Agent 1 → 2 → 3)
- Confidence gating with human-in-the-loop
- 24-hour timeout escalation
- Auto-generated determination letters
- Audit logging & anomaly detection

### Eval Dashboard
Tab 3 in the Streamlit UI provides:
- KPI cards (accuracy, cost, latency, hallucinations)
- Decision confusion matrix
- Per-case citation accuracy bar charts
- Unverified citation drill-down table
- Hallucination detection with source overlap analysis

---

## Quick Start

### Prerequisites
- Python 3.10+
- OpenAI API key (GPT-5.2 or GPT-4o)

### Install & Run

```bash
git clone https://github.com/YOUR_USERNAME/pa-decisioning-pipeline.git
cd pa-decisioning-pipeline

python -m venv venv
source venv/Scripts/activate  # Windows
# source venv/bin/activate    # Mac/Linux

pip install -r requirements.txt

# Set your API key
echo "OPENAI_API_KEY=sk-your-key-here" > .env

# Seed the database (5 policies + 20 test cases)
python seed.py

# Run the app
streamlit run app_streamlit.py
```

### Run the Eval Suite

```bash
python run_test_suite.py
```

### Start the FastAPI Server (for n8n integration)

```bash
uvicorn app_server:app --host 0.0.0.0 --port 8000
```

### Import the n8n Workflow

```bash
n8n import:workflow --input=n8n_pa_workflow.json
n8n start
# Open http://localhost:5678
```

---

## Project Structure

```
├── pa_agents.py           # 3-agent pipeline + citation verification + safety gate
├── app_streamlit.py       # Streamlit UI (Create Request | Dashboard | Eval Dashboard)
├── decisioning.py         # Wires pa_agents into the application
├── app_server.py          # FastAPI endpoints (/agent1, /agent2, /agent3, /pipeline/run)
├── seed.py                # 5 payer policies + 20 test cases (synthetic)
├── run_test_suite.py      # CLI test runner with eval metrics
├── n8n_pa_workflow.json   # 18-node orchestration workflow
├── requirements.txt       # Python dependencies
└── .gitignore
```

---

## Safety & Compliance

- **100% synthetic data** — no real PHI. HIPAA-safe POC architecture.
- **Citation verification** — every evidence reference checked against source notes
- **Safety gate** — unverified citations force escalation, never auto-approve
- **Human-in-the-loop** — low-confidence decisions routed to human review with timeout escalation
- **Audit trail** — every decision logged with full reasoning chain

---

## Tech Stack

| Component | Technology |
|-----------|-----------|
| AI/LLM | OpenAI GPT-5.2 |
| Frontend | Streamlit |
| Backend | FastAPI |
| Orchestration | n8n (18 nodes, 6 layers) |
| Database | SQLite |
| Eval | Custom (confusion matrix, citation verification, hallucination detection) |
| Deployment | HuggingFace Spaces |

---

## License

MIT License. See [LICENSE](LICENSE) for details.

---

## Author

**Shyam Addanki** — AI Product Strategy Lead | Builder
- [LinkedIn](https://linkedin.com/in/shyamaddanki/)
- [Live Demo](https://huggingface.co/spaces/ShyamAddanki/pa-decisioning-poc)

> _"Safety isn't a feature. It's the architecture."_
