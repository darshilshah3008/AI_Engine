# 📊 AI Investment Engine v4.1

A transparent, rule-based equity research platform that builds a full stock universe
using SEC fundamentals and Yahoo Finance market data, computes explainable
**BUY / HOLD / SELL** signals for every stock, and presents results via both:


- ✅ An interactive **Streamlit dashboard**
- ✅ A reusable **LLM Prompt Template** that reproduces dashboard-equivalent output

> ⚠️ Disclaimer  
> This project is for research and educational purposes only. It is **not financial advice**.

---

## 1. Project Overview

AI Investment Engine v4.1 is designed for **clarity, auditability, and reproducibility**.

Key principles:
- No black-box machine learning
- Fully deterministic, rule-based scoring
- Transparent thresholds and factor weights
- Identical logic across engine, dashboard, and prompt-based analysis

The project supports **two parallel workflows**:
1. Python Engine + Streamlit Dashboard
2. Prompt Template + CSV/Excel files (LLM-based analysis)

Both workflows produce **consistent BUY / HOLD / SELL outputs**.

---

## 2. Project Structure

```
AI_Engine/
├─ engine_v4/                 # Core scoring engine
├─ dashboard/                 # Streamlit dashboard UI
├─ prompt/
│  ├─ investing.txt
├  └─ PROMPT_README.md
├─ output/                    # Generated CSV files (not committed)
│  ├─ sec_revenue_screened.csv
│  ├─ final_screened_with_research.csv
│  └─ watchlist_signals.csv
└─ README.md
```

---

## 3. Installation

### 3.1 Prerequisites
- Python 3.9+
- Internet access (SEC + Yahoo Finance)

### 3.2 Environment Setup

```bash
conda create -n ai_engine python=3.9
conda activate ai_engine
```

or

```bash
python -m venv .venv

# Windows PowerShell
.\.venv\Scripts\Activate.ps1

# Windows CMD
.venv\Scripts\activate.bat

# Linux/macOS (bash/zsh)
source .venv/bin/activate
```

### 3.3 Install Dependencies

```bash
pip install pandas numpy requests yfinance streamlit fastapi uvicorn pydantic openai anthropic
```



### 3.4 PowerShell Activation Error (Common Fix)

If you get:

```
source : The term 'source' is not recognized
```

You are in **Windows PowerShell**. Use:

```powershell
.\.venv\Scripts\Activate.ps1
```

If script execution is blocked, run:

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
.\.venv\Scripts\Activate.ps1
```

---

## 4. Engine Usage

### FULL Mode (First Run)

```bash
python engine_v4/engine_v41.py --full
```

- Builds SEC fundamentals
- Enriches with Yahoo Finance data
- Scores **every stock**
- Generates all output CSVs

### FAST Mode (Daily Updates)

```bash
python engine_v4/engine_v41.py --fast
```

- Reuses SEC data
- Refreshes Yahoo metrics
- Recomputes scores efficiently

---

## 5. Scoring Methodology (Unified Logic)

Final Score Calculation:

```
Score =
0.25 × Revenue +
0.25 × Valuation +
0.25 × Quality +
0.15 × Risk +
0.10 × Analyst
```

Decision thresholds:
- BUY  ≥ 63
- SELL ≤ 47
- HOLD otherwise

Missing data is treated as **neutral**.

---

## 6. Dashboard Usage

```bash
streamlit run dashboard/dashboard_v41.py
```

Key tabs:
- Overview
- Signals by Category
- Stock Insights (search any stock)
- Transparency
- SEC Fundamentals
- Yahoo Metrics
- Data Diagnostics

### Portfolio Chat Portal (Streamlit)

```bash
streamlit run dashboard/portfolio_chat_app.py
```

This chat app connects to the FastAPI wrapper and uses the latest portfolio
context synced from Google Sheets through n8n.

---

## 7. API Wrapper for n8n + Chat

Start the API server from the repository root:

```bash
uvicorn api_main:app --host 0.0.0.0 --port 8000 --reload
```

Available endpoints:

- `GET /health`
- `POST /portfolio/sync`
- `GET /portfolio/context`
- `POST /chat`
- `GET /models/recommendation`

Example sync payload:

```json
{
  "portfolio": [
    {
      "ticker": "NVDA",
      "weightage": 24.5,
      "purchase_price": 812.3,
      "sector": "Technology"
    }
  ],
  "timestamp": "2026-01-13T09:10:00Z"
}
```

Portfolio context is persisted to `output/portfolio_context.json` and injected
into chat prompts so the assistant always knows user holdings.

---

## 8. n8n Workflow (Google Sheets → AI Engine)

Import workflow JSON:

```
integrations/n8n_portfolio_sync_workflow.json
```

Workflow nodes:

1. Google Sheets Trigger (row updates)
2. Code node to normalize `Ticker`, `Weightage`, `Purchase Price`, `Sector`
3. HTTP Request node to `POST /portfolio/sync`

Workflow environment variables:

- `GSHEET_DOCUMENT_ID`
- `GSHEET_TAB_NAME`
- `AI_ENGINE_API_URL` (example: `http://host.docker.internal:8000`)

---

## 9. Prompt Template Workflow

The prompt template allows dashboard-equivalent analysis via CSV/Excel files.

Location:
```
prompt/investing.txt
```

Workflow:
1. Run engine to generate CSV outputs
2. Upload CSV files to an LLM (e.g. ChatGPT)
3. Paste contents of `investing.txt`
4. Receive BUY / HOLD / SELL output with explanations

The prompt:
- Uses identical scoring logic
- Does not guess missing data
- Produces explainable results

---

## 10. AI Clarification

This project uses **AI-inspired rule-based logic (symbolic AI)**.
It does **not** use machine learning, neural networks, or predictive models.

This ensures transparency, compliance, and auditability.

---

## 11. Summary

- One scoring model
- Two analysis modes (Dashboard + Prompt)
- Fully explainable BUY / HOLD / SELL signals
- Designed for professional equity research

---

© AI Investment Engine v4.1

---

## 12. PwC Project 3 (Indian Dataset Graded Path)

For the PwC graded submission, use Indian market data only (Moneycontrol/NSE/Kaggle instructor dataset).

Quick start:

```bash
python submission_tools/project3_india_submission.py --dataset data/indian_market_dataset.csv --company "Infosys" --output-dir output/submission
```

Detailed submission flow:
- See `PROJECT3_INDIAN_SUBMISSION.md`

