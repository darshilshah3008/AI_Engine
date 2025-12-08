# ============================================================
# yf_client.py — Yahoo Finance Market Data Client v4.0
# ============================================================

from __future__ import annotations

import time
import pandas as pd
import numpy as np
import yfinance as yf

from typing import Dict, Any, List, Optional

from utils import (
    safe_execute,
    log,
    log_dbg,
    run_threaded,
)

from config import EngineConfig


class YFinanceClient:
    """
    Handles all Yahoo Finance data needed for scoring:
    - Price
    - Trailing P/E
    - Forward P/E
    - Beta
    - Daily volatility (1-year window)
    """

    def __init__(self, cfg: EngineConfig):
        self.cfg = cfg

    # ============================================================
    # SAFE WRAPPERS
    # ============================================================

    def get_info(self, ticker: str) -> Dict:
        """Fetches ticker.info safely."""
        try:
            t = yf.Ticker(ticker)
            info = t.info or {}
            time.sleep(self.cfg.yf_delay)
            return info
        except Exception:
            return {}

    def get_history(self, ticker: str):
        """Fetches 1-year daily history safely."""
        try:
            t = yf.Ticker(ticker)
            hist = t.history(period="1y", interval="1d")
            time.sleep(self.cfg.yf_delay)
            return hist
        except Exception:
            return None

    # ============================================================
    # PROCESS A SINGLE TICKER
    # ============================================================

    def process_one(self, idx: int, row: Dict[str, Any]) -> Dict[str, Any]:
        tkr = row["ticker"]

        info = self.get_info(tkr)
        hist = self.get_history(tkr)

        price = info.get("currentPrice") or info.get("regularMarketPrice")

        trailing_pe = info.get("trailingPE")
        forward_pe = info.get("forwardPE")
        beta = info.get("beta")

        # ----------------------------------------------
        # Daily volatility (1-year)
        # ----------------------------------------------
        daily_vol = None
        if hist is not None and "Close" in hist:
            try:
                returns = hist["Close"].pct_change().dropna()
                if len(returns) > 1:
                    daily_vol = float(returns.std())
            except:
                daily_vol = None

        return {
            **row,
            "price": price,
            "trailing_PE": trailing_pe,
            "forward_PE": forward_pe,
            "beta": beta,
            "daily_volatility": daily_vol,
        }

    # ============================================================
    # ENRICH SEC FUNDAMENTALS WITH MARKET DATA
    # ============================================================

    def enrich(self, df_sec: pd.DataFrame) -> pd.DataFrame:
        log("YF", f"Fetching Yahoo Finance data for {len(df_sec)} tickers...")

        items = df_sec.to_dict("records")

        results = run_threaded(
            func=self.process_one,
            items=items,
            max_workers=12
        )

        df = pd.DataFrame(results)

        out_path = self.cfg.output_dir / self.cfg.fn_rev_enriched
        df.to_csv(out_path, index=False)

        log("YF", f"Saved enriched SEC dataset → {out_path}")
        return df

    # ============================================================
    # WATCHLIST SNAPSHOT (your dashboard)
    # ============================================================

    def watchlist_snapshot(self, watchlist: List[str]) -> pd.DataFrame:
        log("WATCH", f"Snapshotting {len(watchlist)} watchlist tickers...")

        rows = []

        def process_watch(idx, tkr):
            info = self.get_info(tkr)
            hist = self.get_history(tkr)

            price = info.get("currentPrice") or info.get("regularMarketPrice")
            trailing_pe = info.get("trailingPE")
            forward_pe = info.get("forwardPE")
            beta = info.get("beta")

            daily_vol = None
            if hist is not None and "Close" in hist:
                try:
                    returns = hist["Close"].pct_change().dropna()
                    if len(returns) > 1:
                        daily_vol = float(returns.std())
                except:
                    daily_vol = None

            return {
                "ticker": tkr,
                "name": info.get("shortName") or info.get("longName"),
                "sector": info.get("sector"),
                "industry": info.get("industry"),
                "price": price,
                "trailing_PE": trailing_pe,
                "forward_PE": forward_pe,
                "beta": beta,
                "daily_volatility": daily_vol,
            }

        # Multi-threaded watchlist processing
        items = watchlist
        results = run_threaded(
            func=process_watch,
            items=items,
            max_workers=12
        )

        df = pd.DataFrame(results)
        out_path = self.cfg.output_dir / self.cfg.fn_watch_snapshot
        df.to_csv(out_path, index=False)

        log("WATCH", f"Saved watchlist snapshot → {out_path}")
        return df
