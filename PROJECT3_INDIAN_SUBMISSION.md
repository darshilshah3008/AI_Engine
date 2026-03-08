# PwC Project 3 - Indian Dataset Submission Guide

This guide is the graded path for the PwC "GenAI-Powered Beginner Financial Analyst" project.

Use only the Indian-market dataset provided by your instructor (Moneycontrol/NSE/Kaggle source file).
Do not use SEC/US data in the graded deliverables.

## 1) Place your dataset

Put your file anywhere in the repo, for example:

`data/indian_market_dataset.csv`

Accepted formats:
- `.csv`
- `.xlsx`
- `.xls`

## 2) Generate Milestone artifacts from dataset only

Run:

```powershell
python submission_tools/project3_india_submission.py --dataset data/indian_market_dataset.csv --company "Infosys" --output-dir output/submission
```

Optional: choose peers explicitly for Milestone 2:

```powershell
python submission_tools/project3_india_submission.py --dataset data/indian_market_dataset.csv --company "Infosys" --peer-1 "TCS" --peer-2 "Wipro" --output-dir output/submission
```

If peers are not supplied, the script auto-selects two companies from the same sector.

## 3) Generated files

The script writes:
- `output/submission/Company_Insights.md` (Milestone 1 draft)
- `output/submission/Company_Comparison.md` (Milestone 2 draft)
- `output/submission/assistant_system_message.txt` (Milestone 3 system prompt)
- `output/submission/assistant_test_questions.txt` (Milestone 3 test questions)
- `output/submission/Reflection.txt`

## 4) Milestone 3 assistant setup

In Custom GPT or Google AI Studio:
1. Upload `Company_Insights.md` and `Company_Comparison.md`.
2. Paste system message from `assistant_system_message.txt`.
3. Ask the three questions from `assistant_test_questions.txt`.
4. Capture screenshots for submission.

## 5) Final submission mapping

Prepare these final files (PDF/screenshots):
- `Company_Insights.pdf` from `Company_Insights.md`
- `Company_Comparison.pdf` from `Company_Comparison.md`
- `Assistant_Screenshots.pdf` from Milestone 3 screenshots
- Optional `App_Snapshot.pdf` if you build Milestone 4
- `Reflection.txt`

## 6) Compliance checklist

- Analysis is based only on the uploaded Indian dataset.
- No made-up values or external assumptions.
- Comparison includes 3 companies and at least 5 metrics.
- Final recommendation is clearly justified with dataset evidence.

Educational disclaimer: This project is for learning only and not investment advice.
