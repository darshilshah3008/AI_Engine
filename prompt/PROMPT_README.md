
# 🧠 Prompt-Based Investment Analysis (LLM Usage Guide)

This document explains how to use the **Prompt Template** included in this project
to generate **BUY / HOLD / SELL** stock recommendations using Large Language Models
(LLMs) such as ChatGPT.

The prompt is designed to reproduce the **same logic and output** as the
AI Investment Engine dashboard using structured CSV / Excel inputs.

> ⚠️ Disclaimer  
> This workflow is for **research and educational purposes only**.
> It does **not** provide financial or investment advice.

---

## 1. Purpose of the Prompt

The prompt enables you to:

- Reproduce dashboard-equivalent BUY / HOLD / SELL results
- Analyze engine outputs without running Python code
- Validate scoring logic independently
- Generate concise explanations per stock
- Work with Excel / CSV data directly in an LLM

The prompt **does not introduce new logic** — it strictly mirrors the engine’s
deterministic, rule-based scoring model.

---

## 2. Location

```
prompt/
└─ investing.txt
```

This file contains the **complete deterministic scoring specification**.

---

## 3. Required Input Files

Before using the prompt, generate outputs by running the engine:

```bash
python engine_v4/engine_v41.py --full
```

You will need the following files from the `output/` folder:

1. **sec_revenue_screened.csv**
   - SEC-derived revenue and fundamentals

2. **final_screened_with_research.csv**
   - Yahoo Finance enrichment and scoring inputs

3. **watchlist_signals.csv** (optional)
   - Subset view only (does not limit scoring)

---

## 4. How to Use the Prompt

### Step-by-Step

1. Upload the required CSV / Excel files to your LLM interface
2. Copy the full contents of:
   ```
   prompt/investing.txt
   ```
3. Paste the prompt into the chat
4. Ask the model to apply the logic to the uploaded files

The model will produce:
- A table with BUY / HOLD / SELL for every stock
- Final scores per stock
- Brief explanations for each classification
- Summary counts by category

---

## 5. Scoring Guarantees

The prompt enforces the following rules:

- ✅ No machine learning
- ✅ No forecasting or price prediction
- ✅ Deterministic, weighted scoring model
- ✅ Fixed BUY / HOLD / SELL thresholds
- ✅ Neutral handling of missing data
- ✅ Explainable per-stock decisions

This ensures **consistency with the Streamlit dashboard**.

---

## 6. Expected Output Format

| Ticker | Name | Score | Recommendation | Explanation |
|------|------|------|----------------|-------------|
| NICE | NICE Ltd | 68.4 | BUY | Strong revenue growth and reasonable valuation |
| AMD | AMD | 61.2 | HOLD | Growth strong but valuation elevated |

Summary:
- BUY: X
- HOLD: Y
- SELL: Z

---

## 7. Data Integrity Notes

- Missing values are treated as **neutral**
- Stocks are never penalized for incomplete data
- The prompt will not hallucinate missing fields
- All assumptions are explicitly stated in output

---

## 8. AI Clarification

This prompt uses **symbolic, rule-based reasoning** (often described as
*AI-assisted analysis*).

It does **not** use:
- Machine learning
- Neural networks
- Reinforcement learning
- Predictive trading algorithms

This design prioritizes:
- Transparency
- Auditability
- Regulatory clarity
- Reproducibility

---

## 9. When to Use This Prompt

✅ Validate dashboard results  
✅ Share analysis without Python environment  
✅ Review outputs in Excel-centric workflows  
✅ Demonstrate explainable investment logic  

---

© AI Investment Engine – Prompt Workflow
