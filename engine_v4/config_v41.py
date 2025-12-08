# ============================================================
# config_v41.py — Configuration for SEC + AI Engine v4.1
# ============================================================

from dataclasses import dataclass
from pathlib import Path


@dataclass
class EngineConfig:
    """
    Configuration for the v4.1 engine.
    Includes: caching, clean logs, retry logic, progress bar.
    """

    # -------------------------------------------
    # SEC API
    # -------------------------------------------
    sec_company_tickers_url: str = "https://www.sec.gov/files/company_tickers.json"
    sec_companyfacts_template: str = (
        "https://data.sec.gov/api/xbrl/companyfacts/CIK{cik10}.json"
    )

    # REQUIRED — SEC requires your email for API use
    user_agent: str = "Darshil Shah (darshilshah3008@gmail.com)"

    # -------------------------------------------
    # Full SEC Universe Scan
    # -------------------------------------------
    max_sec_tickers: int | None = None  # None = ~10,193 tickers

    # Delay between SEC requests
    sec_delay: float = 0.30  

    # Number of worker threads (safe for SEC)
    max_workers: int = 6

    # -------------------------------------------
    # Retry logic
    # -------------------------------------------
    retry_attempts: int = 3
    retry_backoff: float = 0.75   # seconds after failed attempt

    # -------------------------------------------
    # Caching
    # -------------------------------------------
    cache_dir: Path = Path("cache/sec")
    enable_caching: bool = True

    # -------------------------------------------
    # Revenue extraction rules
    # -------------------------------------------
    min_quarters: int = 4
    min_qoq: float = 0.04
    min_yoy: float = 0.05

    # -------------------------------------------
    # Yahoo Finance settings
    # -------------------------------------------
    yf_delay: float = 0.15

    # -------------------------------------------
    # Scoring weights (same as v4.0)
    # -------------------------------------------
    w_revenue: float = 0.25
    w_valuation: float = 0.25
    w_quality: float = 0.25
    w_risk: float = 0.15
    w_analyst: float = 0.10

    # Classification thresholds (same as v4.0)
    buy_threshold: float = 63
    sell_threshold: float = 47

    # -------------------------------------------
    # Output files (backward-compatible)
    # -------------------------------------------
    fn_all_tickers: str = "sec_all_tickers.csv"
    fn_rev_screen: str = "sec_revenue_screened.csv"
    fn_rev_enriched: str = "sec_revenue_screened_with_pe.csv"
    fn_final: str = "final_screened_with_research.csv"
    fn_watch_snapshot: str = "watchlist_snapshot.csv"
    fn_watch_signals: str = "watchlist_signals.csv"

    # Where CSVs are saved
    output_dir: Path = Path("output")

    # -------------------------------------------
    # Engine mode
    # -------------------------------------------
    mode: str = "numeric"  # or "hybrid_ai"

    # -------------------------------------------
    # Logging
    # -------------------------------------------
    clean_logs: bool = True  # hides non-critical messages
    debug: bool = False      # set True for verbose debugging

    # -------------------------------------------
    # Progress bar update frequency
    # -------------------------------------------
    progress_update_every: int = 50  # update every 50 tickers
