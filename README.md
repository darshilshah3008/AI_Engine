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
.venv\Scripts\activate
```

### 3.3 Install Dependencies

```bash
pip install pandas numpy requests yfinance streamlit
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

---

## 7. Prompt Template Workflow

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

## 8. AI Clarification

This project uses **AI-inspired rule-based logic (symbolic AI)**.
It does **not** use machine learning, neural networks, or predictive models.

This ensures transparency, compliance, and auditability.

---

## 9. Summary

- One scoring model
- Two analysis modes (Dashboard + Prompt)
- Fully explainable BUY / HOLD / SELL signals
- Designed for professional equity research

---

© AI Investment Engine v4.1
