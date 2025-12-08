# ============================================================
# config.py — Configuration for SEC + AI Decision Engine v4.0
# ============================================================

from dataclasses import dataclass
from pathlib import Path


@dataclass
class EngineConfig:
    """
    Global configuration for the entire engine.
    """

    # -------------------------------------------
    # SEC API
    # -------------------------------------------
    sec_company_tickers_url: str = "https://www.sec.gov/files/company_tickers.json"
    sec_companyfacts_template: str = (
        "https://data.sec.gov/api/xbrl/companyfacts/CIK{cik10}.json"
    )

    user_agent: str = "Darshil Shah (darshilshah3008@gmail.com)"


    # Processing ALL SEC tickers
    max_sec_tickers: int | None = None     # ← FULL UNIVERSE (~10,000+)

    sec_delay: float = 0.30                # polite pacing

    # -------------------------------------------
    # Revenue extraction rules
    # -------------------------------------------
    min_quarters: int = 4
    min_qoq: float = 0.04                   # 4% QoQ threshold
    min_yoy: float = 0.05                   # 5% YoY threshold

    # -------------------------------------------
    # Yahoo Finance settings
    # -------------------------------------------
    yf_delay: float = 0.15

    # -------------------------------------------
    # Scoring Weights (v4.0)
    # -------------------------------------------
    w_revenue: float = 0.25
    w_valuation: float = 0.25
    w_quality: float = 0.25
    w_risk: float = 0.15
    w_analyst: float = 0.10

    # Classification thresholds (v4.0)
    buy_threshold: float = 63
    sell_threshold: float = 47

    # -------------------------------------------
    # Output files (BACKWARD COMPATIBLE)
    # -------------------------------------------
    fn_all_tickers: str = "sec_all_tickers.csv"
    fn_rev_screen: str = "sec_revenue_screened.csv"
    fn_rev_enriched: str = "sec_revenue_screened_with_pe.csv"
    fn_final: str = "final_screened_with_research.csv"
    fn_watch_snapshot: str = "watchlist_snapshot.csv"
    fn_watch_signals: str = "watchlist_signals.csv"

    # Where output files live:
    output_dir: Path = Path("output")

    # -------------------------------------------
    # Engine mode: "numeric" or "hybrid_ai"
    # -------------------------------------------
    mode: str = "numeric"        # default, can be switched in engine.py

    # Debug logging
    debug: bool = True
