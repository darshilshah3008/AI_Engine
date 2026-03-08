from __future__ import annotations

import json
import os
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Literal, Optional

import pandas as pd
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field

# Allow direct execution from repository root.
ROOT_DIR = Path(__file__).resolve().parent
ENGINE_DIR = ROOT_DIR / "engine_v4"
if str(ENGINE_DIR) not in sys.path:
    sys.path.insert(0, str(ENGINE_DIR))

from config_v41 import EngineConfig  # noqa: E402
from scoring_model_v41 import ScoringModelV41  # noqa: E402
from yf_client_v41 import YFinanceClientV41  # noqa: E402


class PortfolioRow(BaseModel):
    ticker: str = Field(..., description="Stock ticker symbol")
    weightage: float = Field(..., ge=0)
    purchase_price: float = Field(..., gt=0)
    sector: str = Field(...)


class PortfolioIngestRequest(BaseModel):
    portfolio: List[PortfolioRow]
    timestamp: Optional[str] = None


class ChatRequest(BaseModel):
    question: str = Field(..., min_length=3)
    model: Literal["gpt-4o", "claude-3-5-sonnet"] = "gpt-4o"
    temperature: float = Field(0.2, ge=0, le=1)


class PortfolioStore:
    def __init__(self, store_path: Path):
        self.store_path = store_path
        self.store_path.parent.mkdir(parents=True, exist_ok=True)

    def save(self, payload: Dict[str, Any]) -> None:
        self.store_path.write_text(json.dumps(payload, indent=2), encoding="utf-8")

    def load(self) -> Optional[Dict[str, Any]]:
        if not self.store_path.exists():
            return None
        return json.loads(self.store_path.read_text(encoding="utf-8"))


class PortfolioAnalyzer:
    def __init__(self) -> None:
        self.cfg = EngineConfig()
        self.model = ScoringModelV41(self.cfg)
        self.yf = YFinanceClientV41(self.cfg)

    def analyze(self, portfolio_rows: List[PortfolioRow]) -> List[Dict[str, Any]]:
        tickers = [row.ticker.upper().strip() for row in portfolio_rows]
        df_snapshot = self.yf.watchlist_snapshot(tickers)
        yf_lookup = {
            str(row["ticker"]).upper(): row for _, row in df_snapshot.iterrows()
        }

        out: List[Dict[str, Any]] = []
        for row in portfolio_rows:
            ticker = row.ticker.upper().strip()
            yf_row = yf_lookup.get(ticker, {})
            features = {
                "trailing_PE": yf_row.get("pe_ratio"),
                "forward_PE": yf_row.get("forward_pe"),
                "beta": yf_row.get("beta"),
                "daily_volatility": yf_row.get("daily_volatility"),
                "rev_flag": None,
                "qoq_growth": None,
                "yoy_growth": None,
                "roe": None,
                "profit_margin": None,
            }
            score, valuation_bucket = self.model.compute(features)
            recommendation = self.model.classify(score)

            out.append(
                {
                    "ticker": ticker,
                    "weightage": row.weightage,
                    "purchase_price": row.purchase_price,
                    "sector": row.sector,
                    "current_price": yf_row.get("price"),
                    "market_cap": yf_row.get("market_cap"),
                    "trailing_pe": yf_row.get("pe_ratio"),
                    "forward_pe": yf_row.get("forward_pe"),
                    "beta": yf_row.get("beta"),
                    "daily_volatility": yf_row.get("daily_volatility"),
                    "score": round(float(score), 2),
                    "valuation_bucket": valuation_bucket,
                    "recommendation": recommendation,
                }
            )
        return out


def _call_llm(model: str, prompt: str, temperature: float) -> str:
    if model == "gpt-4o":
        from openai import OpenAI

        api_key = os.getenv("OPENAI_API_KEY")
        if not api_key:
            raise HTTPException(status_code=400, detail="OPENAI_API_KEY is not configured.")

        client = OpenAI(api_key=api_key)
        response = client.responses.create(
            model="gpt-4o",
            temperature=temperature,
            input=prompt,
        )
        return response.output_text

    if model == "claude-3-5-sonnet":
        import anthropic

        api_key = os.getenv("ANTHROPIC_API_KEY")
        if not api_key:
            raise HTTPException(status_code=400, detail="ANTHROPIC_API_KEY is not configured.")

        client = anthropic.Anthropic(api_key=api_key)
        response = client.messages.create(
            model="claude-3-5-sonnet-20241022",
            temperature=temperature,
            max_tokens=900,
            messages=[{"role": "user", "content": prompt}],
        )
        return "\n".join(
            block.text for block in response.content if getattr(block, "type", "") == "text"
        )

    raise HTTPException(status_code=400, detail=f"Unsupported model: {model}")


def _build_rag_prompt(question: str, state: Dict[str, Any]) -> str:
    portfolio_rows = state.get("portfolio", [])
    analysis_rows = state.get("analysis", [])
    synced_at = state.get("synced_at")

    return f"""
You are a financial copilot. Use only the supplied portfolio context.
If required data is missing, explicitly say so instead of inventing values.

Last portfolio sync time: {synced_at}

Portfolio holdings:
{json.dumps(portfolio_rows, indent=2)}

Portfolio analysis snapshot:
{json.dumps(analysis_rows, indent=2)}

User question:
{question}

Output requirements:
1) Give a direct answer first.
2) Mention impacted holdings explicitly by ticker.
3) Provide a concise risk note.
4) Keep the response under 220 words.
""".strip()


app = FastAPI(title="AI Engine Portfolio API", version="0.1.0")
store = PortfolioStore(ROOT_DIR / "output" / "portfolio_context.json")
analyzer = PortfolioAnalyzer()


@app.get("/health")
def health() -> Dict[str, str]:
    return {"status": "ok"}


@app.post("/portfolio/sync")
def sync_portfolio(request: PortfolioIngestRequest) -> Dict[str, Any]:
    if not request.portfolio:
        raise HTTPException(status_code=400, detail="Portfolio payload is empty.")

    analysis = analyzer.analyze(request.portfolio)
    synced_at = request.timestamp or datetime.now(timezone.utc).isoformat()

    payload = {
        "synced_at": synced_at,
        "portfolio": [item.model_dump() for item in request.portfolio],
        "analysis": analysis,
    }
    store.save(payload)

    return {
        "message": "Portfolio synced successfully.",
        "synced_at": synced_at,
        "positions": len(request.portfolio),
        "analysis": analysis,
    }


@app.get("/portfolio/context")
def get_portfolio_context() -> Dict[str, Any]:
    state = store.load()
    if not state:
        raise HTTPException(status_code=404, detail="No portfolio synced yet.")
    return state


@app.post("/chat")
def chat(request: ChatRequest) -> Dict[str, Any]:
    state = store.load()
    if not state:
        raise HTTPException(status_code=404, detail="No portfolio context found. Sync first.")

    prompt = _build_rag_prompt(request.question, state)
    answer = _call_llm(request.model, prompt, request.temperature)
    return {
        "model": request.model,
        "answer": answer,
        "context_synced_at": state.get("synced_at"),
    }


@app.get("/models/recommendation")
def model_recommendation() -> Dict[str, Any]:
    return {
        "recommended": "gpt-4o",
        "alternatives": ["claude-3-5-sonnet"],
        "rationale": {
            "gpt-4o": "Strong tool use, structured extraction, and finance-friendly instruction following.",
            "claude-3-5-sonnet": "Excellent long-context reasoning and careful narrative explanations.",
        },
    }
