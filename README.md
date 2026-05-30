---
title: PA Decisioning Pipeline
emoji: 🏥
colorFrom: green
colorTo: blue
sdk: streamlit
sdk_version: 1.36.0
app_file: app_streamlit.py
pinned: true
---

<div align="center">

# Prior Authorization AI Decisioning Pipeline

**3 Agents · 18 Orchestration Nodes · 6 Automation Layers · Zero Hallucinated Approvals**

[![Python](https://img.shields.io/badge/Python-3.10+-3776AB?style=flat-square&logo=python&logoColor=white)](https://python.org)
[![Streamlit](https://img.shields.io/badge/Streamlit-UI-FF4B4B?style=flat-square&logo=streamlit&logoColor=white)](https://streamlit.io)
[![FastAPI](https://img.shields.io/badge/FastAPI-Backend-009688?style=flat-square&logo=fastapi&logoColor=white)](https://fastapi.tiangolo.com)
[![n8n](https://img.shields.io/badge/n8n-18_Nodes-EA4B71?style=flat-square&logo=n8n&logoColor=white)](https://n8n.io)
[![Built with Claude Code](https://img.shields.io/badge/Built_with-Claude_Code-00D4AA?style=flat-square)](https://claude.ai)
[![HuggingFace](https://img.shields.io/badge/🤗_Live_Demo-HuggingFace-FFD21E?style=flat-square)](https://huggingface.co/spaces/ShyamAddanki/pa-decisioning-poc)

![PA Decisioning Pipeline Demo](assets/demo.gif)

</div>

---

## The Problem

Prior auth reviewers spend **4–8 hours per case**. Most AI solutions make fast decisions but can't tell you *which clinical note*, *which paragraph*, *which sentence* justified the decision.

That's not automation. That's a liability waiting to happen.

## What This Builds

A 3-agent pipeline where every decision is traceable to the exact source — built the way healthcare AI should be built.

```
Agent 1: Policy Retrieval     → Pulls payer criteria, required docs, exclusions
Agent 2: Clinical Evaluation  → Matches evidence to criteria with exact citations
Agent 3: Decision Rendering   → APPROVE / DENY / ESCALATE with full audit trail
```

**When it's unsure — it ESCALATES. It never fabricates. It never guesses.**

---

## Results — 20 Synthetic Test Cases

| Metric | Value |
|--------|-------|
| Citation Accuracy | **96.8%** (311 / 323 verified) |
| Hallucinated Approvals | **Zero** |
| Cost Per Decision | **$0.04** (vs $15–25 manual) |
| Avg Decision Latency | **54.9s** |
| Safety Gates Triggered | **7** cases escalated to human review |
| Unverified Citations Blocked | **12** potential hallucinations caught |

---

## Architecture

![System Architecture](assets/architecture.png)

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
┌──────────────▼──────────────────────────┐
│        LAYER 4: AI AGENTS               │
│                                         │
│  Agent 1 ──→ Agent 2 ──→ citations()   │
│                    ──→ safety_gate()    │
│                    ──→ Agent 3          │
└──────────────┬──────────────────────────┘
               │
┌──────────────▼──────────────────────────┐
│       LAYER 5: GUARDRAILS               │
│  Confidence Gate (≥70%) → Human Review  │
│  Timeout Escalation (24hr)              │
└──────────────┬──────────────────────────┘
               │
┌──────────────▼──────────────────────────┐
│        LAYER 6: OUTPUT                  │
│  Letter Gen │ Audit Log │ Anomaly Alert │
└─────────────────────────────────────────┘
```

---

## What Makes This Different

### Citation Verification
Every evidence citation from Agent 2 is programmatically verified against the original clinical notes using fuzzy string matching. Unverified citations trigger the safety gate — **no auto-approval without verified evidence.**

```python
verify_citations()      # Fuzzy-match every quote to source notes
agent_citation_judge()  # LLM-as-judge secondary verification pass
safety_gate()           # Blocks unverified auto-approvals
```

### Safety Gate
If ANY citation cannot be verified → system forces **ESCALATE**, regardless of agent confidence. Zero tolerance for hallucinated evidence in clinical decisions.

### Eval Dashboard (Tab 3)
Not just outputs — a full evaluation layer:
- KPI cards: accuracy, cost, latency, hallucination rate
- Decision confusion matrix (APPROVE / DENY / ESCALATE)
- Per-case citation accuracy charts
- Unverified citation drill-down table

### 18-Node n8n Orchestration
Production-ready workflow handling intake → enrichment → AI chain → guardrails → output in a single automated pipeline.

---

## Quick Start

```bash
git clone https://github.com/ShyamAddanki/pa-decisioning-pipeline.git
cd pa-decisioning-pipeline

python -m venv venv
source venv/Scripts/activate   # Windows
# source venv/bin/activate     # Mac/Linux

pip install -r requirements.txt

# Add your API key
echo "OPENAI_API_KEY=sk-your-key" > .env

# Seed database (5 payer policies + 20 test cases)
python seed.py

# Launch
streamlit run app_streamlit.py
```

### Run the Eval Suite
```bash
python run_test_suite.py
```

### FastAPI Server (for n8n integration)
```bash
uvicorn app_server:app --host 0.0.0.0 --port 8000
```

### Import the n8n Workflow
```bash
n8n import:workflow --input=n8n_pa_workflow.json
n8n start   # Open http://localhost:5678
```

---

## Project Structure

```
├── pa_agents.py           # 3-agent pipeline + citation verification + safety gate
├── app_streamlit.py       # Streamlit UI (Create Request | Dashboard | Eval Dashboard)
├── decisioning.py         # Wires pa_agents into the application
├── app_server.py          # FastAPI endpoints (/agent1, /agent2, /agent3, /pipeline/run)
├── seed.py                # 5 payer policies + 20 test cases (synthetic data)
├── run_test_suite.py      # CLI test runner with full eval metrics
├── n8n_pa_workflow.json   # 18-node production orchestration workflow
├── assets/                # Demo GIF + architecture diagram
└── .gitignore
```

---

## Tech Stack

| Component | Technology |
|-----------|-----------|
| AI / LLM | GPT-5.2 · Built with Claude Code |
| Frontend | Streamlit |
| Backend | FastAPI |
| Orchestration | n8n (18 nodes, 6 layers) |
| Database | SQLite |
| Eval | Custom confusion matrix · citation verification · hallucination detection |
| Deployment | HuggingFace Spaces |

---

## Safety & Compliance

- **100% synthetic data** — no real PHI. HIPAA-safe POC architecture.
- **Citation verification** — every evidence reference checked against source notes
- **Safety gate** — unverified citations force escalation, never auto-approve
- **Human-in-the-loop** — low-confidence decisions routed to human review with 24hr timeout
- **Audit trail** — every decision logged with full reasoning chain

> *"Safety isn't a feature. It's the architecture."*

---

## Author

**Shyam Addanki** — AI Product Strategy Lead · Builder

[![Portfolio](https://img.shields.io/badge/Portfolio-hirereadypm.ai-00D4AA?style=flat-square)](https://hirereadypm.ai)
[![LinkedIn](https://img.shields.io/badge/LinkedIn-Connect-0A66C2?style=flat-square&logo=linkedin&logoColor=white)](https://linkedin.com/in/shyamaddanki)
[![Live Demo](https://img.shields.io/badge/🤗_Try_Live_Demo-HuggingFace-FFD21E?style=flat-square)](https://huggingface.co/spaces/ShyamAddanki/pa-decisioning-poc)
