# ============================================================
# scoring_model.py — v4.0 Multi-Factor + Hybrid AI Scoring
# ============================================================

from __future__ import annotations

from typing import Dict, Any
from config import EngineConfig
from utils import safe_execute

# Optional — AI scoring mode
try:
    import openai
    AI_ENABLED = True
except ImportError:
    AI_ENABLED = False


class ScoringModel:
    """
    v4.0 Scoring Model
    Supports:
    - Pure Numeric Mode ("numeric")
    - Hybrid AI Mode ("hybrid_ai")
    """

    def __init__(self, cfg: EngineConfig):
        self.cfg = cfg

        if AI_ENABLED and cfg.mode == "hybrid_ai":
            openai.api_key = "YOUR_OPENAI_API_KEY_HERE"

    # ============================================================
    # NUMERIC SCORING COMPONENTS
    # ============================================================

    # ------------ Revenue Score ------------

    def score_revenue(self, row: Dict[str, Any]) -> float:
        flag = row.get("rev_flag")

        if flag == "strong":
            base = 75
        elif flag == "weak":
            base = 45
        else:  # neutral or missing
            base = 55

        # Add QoQ / YoY contributions
        qoq = row.get("qoq_growth")
        yoy = row.get("yoy_growth")

        if qoq:
            if qoq > 0.20: base += 8
            elif qoq > 0.10: base += 4
            elif qoq < 0: base -= 6

        if yoy:
            if yoy > 0.20: base += 8
            elif yoy > 0.10: base += 4
            elif yoy < 0: base -= 6

        return max(0, min(100, base))

    # ------------ Valuation Score ------------

    def score_valuation(self, row: Dict[str, Any]) -> tuple[float, str]:
        pe = row.get("trailing_PE")

        if pe is None or pe <= 0:
            return 55, "unknown"

        if pe < 10:
            return 80, "deep_value"
        if pe <= 18:
            return 75, "value"
        if pe <= 30:
            return 65, "fair"
        if pe <= 50:
            return 50, "expensive"
        return 40, "very_expensive"

    # ------------ Quality Score (ROE + Profit Margin) ------------

    def score_quality(self, row: Dict[str, Any]) -> float:
        roe = row.get("roe")
        pm = row.get("profit_margin")

        score = 50

        # Profit margin
        if pm is not None:
            if pm > 0.20: score += 15
            elif pm > 0.10: score += 8
            elif pm < 0: score -= 12

        # ROE
        if roe is not None:
            if roe > 0.25: score += 15
            elif roe > 0.10: score += 8
            elif roe < 0: score -= 12

        return max(0, min(100, score))

    # ------------ Risk (beta + vol) ------------

    def score_risk(self, row: Dict[str, Any]) -> float:
        score = 50
        beta = row.get("beta")
        vol = row.get("daily_volatility")

        if beta is not None:
            if beta < 0.8: score += 10
            elif beta > 1.8: score -= 10

        if vol is not None:
            if vol < 0.015: score += 10
            elif vol > 0.04: score -= 10

        return max(0, min(100, score))

    # ------------ Analyst Score ------------

    def score_analyst(self, row: Dict[str, Any]) -> float:
        """
        Placeholder for now. v4.1 can include:
        - analyst consensus rating
        - price target upside
        - EPS growth expectations
        """

        fwd = row.get("forward_PE")
        trl = row.get("trailing_PE")

        if fwd and trl and fwd < trl:
            return 60  # Earnings expected to improve
        return 50  # Neutral

    # ============================================================
    # COMBINE NUMERIC FACTORS
    # ============================================================

    def numeric_score(self, row: Dict[str, Any]) -> tuple[float, str]:
        rev = safe_execute(self.score_revenue, row, default=50)
        val, bucket = safe_execute(self.score_valuation, row, default=(55, "unknown"))
        qual = safe_execute(self.score_quality, row, default=50)
        risk = safe_execute(self.score_risk, row, default=50)
        analyst = safe_execute(self.score_analyst, row, default=50)

        score = (
            self.cfg.w_revenue * rev +
            self.cfg.w_valuation * val +
            self.cfg.w_quality * qual +
            self.cfg.w_risk * risk +
            self.cfg.w_analyst * analyst
        )

        return score, bucket

    # ============================================================
    # CLASSIFICATION (BUY / HOLD / SELL)
    # ============================================================

    def classify(self, score: float) -> str:
        if score >= self.cfg.buy_threshold:
            return "BUY"
        if score <= self.cfg.sell_threshold:
            return "SELL"
        return "HOLD"

    # ============================================================
    # HYBRID AI SCORING (OPTIONAL)
    # ============================================================

    def hybrid_adjustment(self, row: Dict[str, Any], score: float) -> float:
        """
        Uses ChatGPT/Large Model to adjust numeric score based on qualitative signals.
        """

        if not AI_ENABLED:
            return score  # fallback to numeric only

        prompt = f"""
        Evaluate the following stock using qualitative reasoning.
        Provide a suggested adjustment (-5 to +5) to the numerical score.

        Data:
        Ticker: {row.get("ticker")}
        Sector: {row.get("sector")}
        Revenue flag: {row.get("rev_flag")}
        Profit margin: {row.get("profit_margin")}
        ROE: {row.get("roe")}
        Beta: {row.get("beta")}
        Trailing PE: {row.get("trailing_PE")}
        Forward PE: {row.get("forward_PE")}

        Consider:
        - growth potential
        - competitive moat
        - fundamental risks
        - industry tailwinds/headwinds

        Respond ONLY with an integer between -5 and 5.
        """

        try:
            response = openai.chat.completions.create(
                model="gpt-4o-mini",
                messages=[{"role": "user", "content": prompt}],
                max_tokens=5
            )

            adj = int(response.choices[0].message["content"])
            return score + adj

        except:
            return score  # fallback

    # ============================================================
    # MASTER SCORE FUNCTION
    # ============================================================

    def compute(self, row: Dict[str, Any]) -> tuple[float, str]:
        score, bucket = self.numeric_score(row)

        if self.cfg.mode == "hybrid_ai":
            score = self.hybrid_adjustment(row, score)

        return score, bucket
