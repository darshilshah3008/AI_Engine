<<<<<<< HEAD
# AI_Engine
Built a fully transparent equity research engine that scores the entire stock universe using SEC financial data and Yahoo Finance metrics, producing explainable BUY / HOLD / SELL ratings and an interactive Streamlit analytics dashboard.
=======

# AI Investment Engine v4.1

A research-grade pipeline that:
- Pulls fundamentals from the SEC
- Enriches them with Yahoo Finance market data
- Computes transparent BUY / HOLD / SELL ratings for **every stock**
- Presents everything in a professional Streamlit dashboard

> ⚠️ Disclaimer  
> This project is for research and educational purposes only. It is **not financial advice**.

---

## 1. Project Overview

The AI Investment Engine v4.1 is designed with **full transparency**:
- No black-box machine learning
- Fully deterministic, rule-based scoring
- Every score and rating can be traced back to raw inputs

The system consists of:
1. An **engine** that builds and scores the stock universe
2. A **dashboard** for interactive analysis and exploration

---

## 2. Project Structure

```
AI_Engine/
├─ engine_v41.py              # Main orchestration engine (FAST / FULL modes)
├─ config_v41.py              # Configuration (weights, thresholds, paths)
├─ sec_client_v41.py          # SEC data extraction
├─ yf_client_v41.py           # Yahoo Finance enrichment
├─ scoring_model_v41.py       # Transparent scoring logic
├─ utils_v41.py               # Logging utilities
├─ dashboard/
│  └─ dashboard_v41.py        # Streamlit UI (multi-tab)
└─ output/
   ├─ sec_all_tickers.csv
   ├─ sec_revenue_screened.csv
   ├─ final_screened_with_research.csv
   └─ watchlist_signals.csv
```

---

## 3. Installation

### 3.1 Prerequisites
- Python 3.9 or higher
- Internet access (SEC + Yahoo Finance)

### 3.2 Environment Setup

Using Anaconda:
```bash
conda create -n ai_engine python=3.9
conda activate ai_engine
```

Or using venv:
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

### 4.1 FULL Mode (Required First Run)

```bash
python engine_v41.py --full
```

FULL mode:
- Downloads SEC master tickers
- Extracts revenue & fundamentals
- Enriches with Yahoo Finance data
- Scores **every stock**
- Saves:
  - final_screened_with_research.csv (entire scored universe)
  - watchlist_signals.csv (subset view)

✅ REQUIRED once after installing or modifying engine logic.

---

### 4.2 FAST Mode (Daily Updates)

```bash
python engine_v41.py --fast
```

FAST mode:
- Reuses SEC data
- Refreshes Yahoo metrics
- Re-scores all stocks

Use FAST after the initial FULL run.

---

## 5. Scoring Methodology

### 5.1 Final Score Formula

```
Score =
0.25 × Revenue +
0.25 × Valuation +
0.25 × Quality +
0.15 × Risk +
0.10 × Analyst
```

### 5.2 Decision Thresholds

- BUY  → score ≥ 63
- SELL → score ≤ 47
- HOLD → otherwise

### 5.3 Factors Explained

**Revenue**
- SEC-reported quarterly revenue
- QoQ and YoY growth analysis

**Valuation**
- Trailing PE from Yahoo Finance

**Quality**
- Profit margin
- Return on equity

**Risk**
- Beta
- Daily volatility

**Analyst**
- Forward vs trailing PE comparison

### 5.4 Missing Data Handling

Missing data is:
- Never penalized
- Treated as neutral
- Clearly disclosed

This prevents misleading scores for companies with incomplete data.

---

## 6. Dashboard Usage

Start the dashboard:

```bash
streamlit run dashboard/dashboard_v41.py
```

### 6.1 Dashboard Tabs

#### 📊 Overview
- Watchlist summary
- BUY / HOLD / SELL counts
- Ranked watchlist table

#### 📊 Signals by Category
- Watchlist stocks grouped by BUY / HOLD / SELL

#### 🔍 Stock Insights
- Search **any stock in the universe**
- Shows:
  - Price
  - Score
  - BUY / HOLD / SELL
- NICE and all stocks are consistent across tabs

#### 📘 Transparency
- Exact scoring rules
- Thresholds
- Missing data policy

#### 🏛 SEC Fundamentals
- Raw revenue and profitability data

#### 📡 Yahoo Metrics
- PE, PB, Beta, Volatility

#### 🗂 Data Files
- Confirms output files exist
- Displays row counts

---

## 7. Data Integrity & Transparency

✔ Every stock is scored  
✔ Watchlist does not limit scoring  
✔ No recalculation in dashboard  
✔ One single source of truth  
✔ All decisions are reproducible  

---

## 8. Common Notes

- Yahoo Finance errors for delisted or OTC stocks are normal
- Engine handles missing data safely
- Dashboard reflects engine output exactly

---

## 9. Summary

- Run FULL once
- Use FAST for updates
- Dashboard always shows consistent BUY / HOLD / SELL
- Designed for clarity, auditability, and extensibility

---

© AI Investment Engine v4.1
>>>>>>> a0ba77c (Initial commit: AI Investment Engine v4.1)
