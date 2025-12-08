# ============================================================
# scoring_model_v41.py — Scoring Model (v4.1)
# ============================================================

from __future__ import annotations
from typing import Dict, Any

from config_v41 import EngineConfig


class ScoringModelV41:

    def __init__(self, cfg: EngineConfig):
        self.cfg = cfg

    # Revenue
    def score_revenue(self, r):
        flag = r.get("rev_flag")
        if flag == "strong": base = 75
        elif flag == "weak": base = 45
        else: base = 55

        qoq = r.get("qoq_growth")
        yoy = r.get("yoy_growth")

        if qoq:
            if qoq > 0.20: base += 8
            elif qoq > 0.10: base += 4
            elif qoq < 0: base -= 6

        if yoy:
            if yoy > 0.20: base += 8
            elif yoy > 0.10: base += 4
            elif yoy < 0: base -= 6

        return max(0, min(100, base))

    # Valuation
    def score_valuation(self, r):
        pe = r.get("trailing_PE")
        if pe is None or pe <= 0: return 55, "unknown"
        if pe < 10: return 80, "deep_value"
        if pe <= 18: return 75, "value"
        if pe <= 30: return 65, "fair"
        if pe <= 50: return 50, "expensive"
        return 40, "very_expensive"

    # Quality
    def score_quality(self, r):
        roe = r.get("roe")
        pm = r.get("profit_margin")
        s = 50
        if pm:
            if pm > 0.20: s += 15
            elif pm > 0.10: s += 8
            elif pm < 0: s -= 12
        if roe:
            if roe > 0.25: s += 15
            elif roe > 0.10: s += 8
            elif roe < 0: s -= 12
        return max(0, min(100, s))

    # Risk
    def score_risk(self, r):
        s = 50
        b = r.get("beta")
        v = r.get("daily_volatility")
        if b:
            if b < 0.8: s += 10
            elif b > 1.8: s -= 10
        if v:
            if v < 0.015: s += 10
            elif v > 0.04: s -= 10
        return max(0, min(100, s))

    # Analyst
    def score_analyst(self, r):
        fwd = r.get("forward_PE")
        trl = r.get("trailing_PE")
        if fwd and trl and fwd < trl:
            return 60
        return 50

    # Combine
    def compute(self, r):
        rev = self.score_revenue(r)
        val, bucket = self.score_valuation(r)
        qual = self.score_quality(r)
        risk = self.score_risk(r)
        anal = self.score_analyst(r)

        score = (
            self.cfg.w_revenue * rev +
            self.cfg.w_valuation * val +
            self.cfg.w_quality * qual +
            self.cfg.w_risk * risk +
            self.cfg.w_analyst * anal
        )

        return score, bucket

    # Classification
    def classify(self, score):
        if score >= self.cfg.buy_threshold: return "BUY"
        if score <= self.cfg.sell_threshold: return "SELL"
        return "HOLD"
