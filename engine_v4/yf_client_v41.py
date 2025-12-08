# ============================================================
# yf_client_v41.py — Yahoo Finance Client v4.1 (clean + safe)
# ============================================================

from __future__ import annotations

import time
from typing import Iterable, Dict, Any, Optional, List

import yfinance as yf
import pandas as pd

from utils_v41 import log


class YFinanceClientV41:
    """
    Thin wrapper around yfinance for:
      - Enriching SEC screen with market data
      - Taking watchlist snapshots

    Public methods used by engine_v41.py:
      * enrich(df_sec)
      * watchlist_snapshot(tickers)
    """

    def __init__(self, cfg):
        self.cfg = cfg

    # --------------------------------------------------------
    # Low-level helpers
    # --------------------------------------------------------
    def _download_history(
        self,
        ticker: str,
        period: str = "1y",
        interval: str = "1d",
    ) -> pd.DataFrame:
        """
        Safe wrapper around yf.download with explicit parameters so we
        don't get FutureWarnings and we handle errors gracefully.
        """
        try:
            df = yf.download(
                tickers=ticker,
                period=period,
                interval=interval,
                auto_adjust=False,   # explicitly set to avoid FutureWarning
                progress=False,
                threads=False,
            )
            # yf.download can return an empty frame if ticker is bad
            if isinstance(df, pd.DataFrame) and not df.empty:
                return df
            return pd.DataFrame()
        except Exception as e:
            log("YF", f"History download failed for {ticker}: {e}")
            return pd.DataFrame()

    def _get_fast_info(self, ticker: str) -> Dict[str, Any]:
        """
        Get basic quote/valuation fields using fast_info when possible.
        Falls back to .info if needed, but in a defensive way.
        """
        try:
            t = yf.Ticker(ticker)
            info = {}

            # Try fast_info first (much faster, minimal fields)
            try:
                fi = t.fast_info
                # fast_info might be a dict-like
                info["last_price"] = fi.get("last_price")
                info["market_cap"] = fi.get("market_cap")
                info["beta"] = fi.get("beta")
            except Exception:
                # fast_info is optional; ignore if unavailable
                pass

            # If key metrics missing, optionally peek into .info
            # (.info can be slow and less reliable)
            missing_core = (
                info.get("last_price") is None
                or info.get("market_cap") is None
            )
            if missing_core:
                try:
                    i = t.info or {}
                    info.setdefault("last_price", i.get("currentPrice"))
                    info.setdefault("market_cap", i.get("marketCap"))
                    info.setdefault("beta", i.get("beta"))
                    info["trailing_pe"] = i.get("trailingPE")
                    info["forward_pe"] = i.get("forwardPE")
                except Exception:
                    # Don't fail the whole engine if .info is broken
                    pass

            # Ensure keys exist even if None
            for k in ["last_price", "market_cap", "beta", "trailing_pe", "forward_pe"]:
                info.setdefault(k, None)

            return info
        except Exception as e:
            log("YF", f"Info fetch failed for {ticker}: {e}")
            return {
                "last_price": None,
                "market_cap": None,
                "beta": None,
                "trailing_pe": None,
                "forward_pe": None,
            }

    def _compute_daily_volatility(self, hist: pd.DataFrame) -> Optional[float]:
        """
        Compute simple daily volatility (std dev of daily returns) from
        'Adj Close' prices. Returns None if not enough data.
        """
        if hist is None or hist.empty:
            return None

        # Normalize column name possibilities
        price_col = None
        for candidate in ["Adj Close", "AdjClose", "Close"]:
            if candidate in hist.columns:
                price_col = candidate
                break

        if price_col is None:
            return None

        try:
            returns = hist[price_col].pct_change().dropna()
            if len(returns) <= 20:
                return None

            std = returns.std()

            # Pandas may return scalar or Series depending on object type.
            if isinstance(std, pd.Series):
                # Future-proof: avoid float(Series) warning.
                std_val = std.iloc[0]
            else:
                std_val = std

            if pd.isna(std_val):
                return None

            return float(std_val)
        except Exception as e:
            log("YF", f"Volatility computation failed: {e}")
            return None

    # --------------------------------------------------------
    # Public API used by engine_v41.py
    # --------------------------------------------------------
    def enrich(self, df_sec: pd.DataFrame) -> pd.DataFrame:
        """
        Enrich SEC screen with Yahoo Finance data.

        Expects df_sec to contain at least:
            - 'ticker' column

        Returns a new DataFrame with additional columns:
            - price
            - market_cap
            - pe_ratio (trailing PE where available)
            - forward_pe
            - beta
            - daily_volatility
        """
        if df_sec is None or df_sec.empty:
            log("YF", "enrich() called with empty SEC dataframe")
            return df_sec

        tickers = df_sec["ticker"].astype(str).tolist()
        n = len(tickers)
        log("YF", f"Fetching Yahoo data for {n} tickers...")

        rows: List[Dict[str, Any]] = []

        for idx, (_, row) in enumerate(df_sec.iterrows(), start=1):
            tkr = str(row["ticker"]).strip()

            # Basic progress logging every 200 names (tune as needed)
            if idx % 200 == 0 or idx == n:
                log("YF", f"Progress {idx}/{n} ({tkr})")

            info = self._get_fast_info(tkr)
            hist = self._download_history(tkr, period="1y", interval="1d")
            vol = self._compute_daily_volatility(hist)

            enriched = {
                **row.to_dict(),
                "price": info.get("last_price"),
                "market_cap": info.get("market_cap"),
                "pe_ratio": info.get("trailing_pe"),
                "forward_pe": info.get("forward_pe"),
                "beta": info.get("beta"),
                "daily_volatility": vol,
            }

            rows.append(enriched)

            # Small sleep to be nicer to Yahoo (optional, can tune/remove)
            time.sleep(0.01)

        df_out = pd.DataFrame(rows)
        log("YF", "Enrichment complete")
        return df_out

    def watchlist_snapshot(self, tickers: Iterable[str]) -> pd.DataFrame:
        """
        Build a snapshot DataFrame for a list of tickers for dashboard / signals.

        Columns:
            - ticker
            - price
            - market_cap
            - pe_ratio
            - forward_pe
            - beta
            - daily_volatility
        """
        tickers = [str(t).strip().upper() for t in tickers]
        log("YF", f"Building watchlist snapshot for {len(tickers)} tickers")

        rows: List[Dict[str, Any]] = []

        for tkr in tickers:
            info = self._get_fast_info(tkr)
            hist = self._download_history(tkr, period="1y", interval="1d")
            vol = self._compute_daily_volatility(hist)

            rows.append({
                "ticker": tkr,
                "price": info.get("last_price"),
                "market_cap": info.get("market_cap"),
                "pe_ratio": info.get("trailing_pe"),
                "forward_pe": info.get("forward_pe"),
                "beta": info.get("beta"),
                "daily_volatility": vol,
            })

            # Again, small delay to avoid hammering YF
            time.sleep(0.01)

        df = pd.DataFrame(rows)
        log("YF", "Watchlist snapshot complete")
        return df
