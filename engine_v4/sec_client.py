# ============================================================
# sec_client.py — SEC Fundamentals Client for v4.0 Engine
# ============================================================

from __future__ import annotations

import time
from typing import Dict, Any, List, Optional
from pathlib import Path
import pandas as pd

from utils import (
    extract_quarterly_revenues,
    extract_latest_usd,
    safe_execute,
    safe_get_json,
    log,
    log_dbg,
    run_threaded,
)

from config import EngineConfig


class SecClient:
    """
    Handles:
    - Downloading SEC master ticker list
    - Fetching companyfacts JSON
    - Extracting revenue, net income, equity
    - Calculating revenue flags, margins, ROE
    """

    def __init__(self, cfg: EngineConfig):
        self.cfg = cfg
        self.headers = {
            "User-Agent": cfg.user_agent,
            "Accept": "application/json"
        }

    # ============================================================
    # 1. LOAD MASTER TICKERS
    # ============================================================

    def load_master_tickers(self) -> pd.DataFrame:
        log("SEC", "Downloading SEC master ticker list...")

        j = safe_get_json(
            self.cfg.sec_company_tickers_url,
            headers=self.headers
        )
        if j is None:
            raise RuntimeError("Failed to load SEC company_tickers.json")

        rows = []
        for d in j.values():
            cik = int(d["cik_str"])
            ticker = d["ticker"].upper().strip()
            name = d["title"]

            rows.append({
                "cik": cik,
                "ticker": ticker,
                "name": name
            })

        df = pd.DataFrame(rows)

        # Respect config limit (None = full universe)
        if self.cfg.max_sec_tickers is not None:
            df = df.iloc[: self.cfg.max_sec_tickers].copy()

        output_path = self.cfg.output_dir / self.cfg.fn_all_tickers
        df.to_csv(output_path, index=False)

        log("SEC", f"Saved {len(df)} SEC tickers → {output_path}")
        return df

    # ============================================================
    # 2. FETCH COMPANYFACTS JSON
    # ============================================================

    def fetch_companyfacts(self, cik: int) -> Optional[Dict]:
        cik10 = f"{cik:010d}"
        url = self.cfg.sec_companyfacts_template.format(cik10=cik10)

        facts = safe_get_json(url, self.headers)
        time.sleep(self.cfg.sec_delay)
        return facts

    # ============================================================
    # 3. PROCESS A SINGLE SEC TICKER
    # ============================================================

    def process_one(self, idx: int, row: Dict[str, Any]) -> Optional[Dict]:
        """Processes SEC fundamentals for a single ticker (threaded)."""

        cik = row["cik"]
        ticker = row["ticker"]
        name = row["name"]

        facts = self.fetch_companyfacts(cik)
        if facts is None:
            return None

        # -----------------------------------------
        # Revenue extraction
        # -----------------------------------------
        rev_list = safe_execute(extract_quarterly_revenues, facts, default=None)

        if rev_list:
            # Sorted oldest → newest
            rev_list = sorted(rev_list, key=lambda x: x[0])
            dates = [d for d, v in rev_list]
            values = [v for d, v in rev_list]

            Q1, Q2, Q3, Q4 = values[::-1]  # latest first

            # Growth calculations
            qoq = (Q1 - Q2) / Q2 if Q2 else None
            yoy = (Q1 - Q4) / Q4 if Q4 else None

            # Revenue strength
            rev_flag = "strong" if (
                (qoq is not None and qoq >= self.cfg.min_qoq) or
                (yoy is not None and yoy >= self.cfg.min_yoy)
            ) else "weak"

        else:
            # No clean SEC revenue → fallback to neutral
            Q1 = Q2 = Q3 = Q4 = None
            qoq = yoy = None
            rev_flag = "neutral"

        # -----------------------------------------
        # Profitability extraction
        # -----------------------------------------
        net_income = safe_execute(extract_latest_usd, facts, "NetIncomeLoss", default=None)
        equity = safe_execute(extract_latest_usd, facts, "StockholdersEquity", default=None)

        profit_margin = None
        roe = None

        if net_income is not None and Q1:
            try:
                profit_margin = net_income / Q1
            except:
                profit_margin = None

        if net_income is not None and equity:
            try:
                roe = net_income / equity
            except:
                roe = None

        return {
            "cik": cik,
            "ticker": ticker,
            "name": name,
            "Q1": Q1,
            "Q2": Q2,
            "Q3": Q3,
            "Q4": Q4,
            "qoq_growth": qoq,
            "yoy_growth": yoy,
            "rev_flag": rev_flag,
            "net_income": net_income,
            "equity": equity,
            "profit_margin": profit_margin,
            "roe": roe,
        }

    # ============================================================
    # 4. RUN SEC FUNDAMENTAL EXTRACTION (MULTI-THREADED)
    # ============================================================

    def build_sec_screen(self, df_tickers: pd.DataFrame) -> pd.DataFrame:
        log("SCREEN", f"Extracting SEC data for {len(df_tickers)} tickers (v4.0)...")

        items = df_tickers.to_dict("records")

        results = run_threaded(
            func=self.process_one,
            items=items,
            max_workers=6
        )

        clean = [r for r in results if r is not None]
        df = pd.DataFrame(clean)

        output_path = self.cfg.output_dir / self.cfg.fn_rev_screen
        df.to_csv(output_path, index=False)

        log("SCREEN", f"Saved SEC revenue+quality screen → {output_path}")
        return df
