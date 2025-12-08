# ============================================================
# sec_client_v41.py — SEC Client with Caching + Progress v4.1
# ============================================================

from __future__ import annotations

import time
import pandas as pd

from pathlib import Path
from typing import Dict, Any, Optional

from config_v41 import EngineConfig
from utils_v41 import (
    log, log_dbg, safe_get_json,
    cache_load, cache_save,
    extract_quarterly_revenues, extract_latest_usd,
    progress_bar, run_threaded
)


class SecClientV41:

    def __init__(self, cfg: EngineConfig):
        self.cfg = cfg
        self.headers = {
            "User-Agent": cfg.user_agent,
            "Accept": "application/json"
        }
        self.cfg.cache_dir.mkdir(parents=True, exist_ok=True)

    # --------------------------------------------
    # Load master SEC tickers
    # --------------------------------------------

    def load_master_tickers(self):
        log("SEC", "Downloading SEC master ticker list...")

        data = safe_get_json(
            self.cfg.sec_company_tickers_url,
            headers=self.headers,
            retries=3,
            clean_logs=self.cfg.clean_logs
        )

        rows = []
        for d in data.values():
            rows.append({
                "cik": int(d["cik_str"]),
                "ticker": d["ticker"].upper().strip(),
                "name": d["title"]
            })

        df = pd.DataFrame(rows)

        if self.cfg.max_sec_tickers is not None:
            df = df.iloc[: self.cfg.max_sec_tickers]

        df.to_csv(self.cfg.output_dir / self.cfg.fn_all_tickers, index=False)

        log("SEC", f"Saved {len(df)} SEC tickers → {self.cfg.fn_all_tickers}")
        return df

    # --------------------------------------------
    # Fetch SEC JSON (with caching)
    # --------------------------------------------

    def fetch_companyfacts(self, cik: int):
        cik10 = f"{cik:010d}"

        # Check cache
        if self.cfg.enable_caching:
            cached = cache_load(self.cfg.cache_dir, cik10)
            if cached is not None:
                return cached

        # Fetch from SEC
        url = self.cfg.sec_companyfacts_template.format(cik10=cik10)

        data = safe_get_json(
            url,
            headers=self.headers,
            retries=self.cfg.retry_attempts,
            backoff=self.cfg.retry_backoff,
            clean_logs=self.cfg.clean_logs
        )

        # Cache results (even None)
        cache_save(self.cfg.cache_dir, cik10, data if data else {})

        return data

    # --------------------------------------------
    # Process a single ticker
    # --------------------------------------------

    def process_one(self, idx: int, row: Dict[str, Any]) -> Optional[Dict]:
        cik = row["cik"]
        ticker = row["ticker"]
        name = row["name"]

        facts = self.fetch_companyfacts(cik)

        if not facts:
            return None

        # Revenue
        rev_list = extract_quarterly_revenues(facts)

        if rev_list:
            rev_list = sorted(rev_list, key=lambda x: x[0])
            vals = [v for _, v in rev_list]
            Q1, Q2, Q3, Q4 = vals[::-1]

            qoq = (Q1 - Q2) / Q2 if Q2 else None
            yoy = (Q1 - Q4) / Q4 if Q4 else None

            rev_flag = "strong" if (
                (qoq is not None and qoq >= self.cfg.min_qoq) or
                (yoy is not None and yoy >= self.cfg.min_yoy)
            ) else "weak"

        else:
            Q1 = Q2 = Q3 = Q4 = None
            qoq = yoy = None
            rev_flag = "neutral"

        # Profitability
        net_income = extract_latest_usd(facts, "NetIncomeLoss")
        equity = extract_latest_usd(facts, "StockholdersEquity")

        profit_margin = None
        roe = None

        if net_income and Q1:
            try: profit_margin = net_income / Q1
            except: pass

        if net_income and equity:
            try: roe = net_income / equity
            except: pass

        return {
            "cik": cik,
            "ticker": ticker,
            "name": name,
            "Q1": Q1, "Q2": Q2, "Q3": Q3, "Q4": Q4,
            "qoq_growth": qoq,
            "yoy_growth": yoy,
            "rev_flag": rev_flag,
            "net_income": net_income,
            "equity": equity,
            "profit_margin": profit_margin,
            "roe": roe
        }

    # --------------------------------------------
    # Extract ALL SEC fundamentals (with progress bar)
    # --------------------------------------------

    def build_sec_screen(self, df_tickers):
        log("SCREEN", f"Starting SEC extraction for {len(df_tickers)} tickers...")

        total = len(df_tickers)
        valid = notfound = errors = 0
        start = time.time()

        results = []
        items = df_tickers.to_dict("records")

        for i, row in enumerate(items):

            try:
                res = self.process_one(i, row)
                if res:
                    valid += 1
                    results.append(res)
                else:
                    notfound += 1
            except:
                errors += 1

            # Update progress
            if i % self.cfg.progress_update_every == 0:
                progress_bar(i, total, valid, notfound, errors, start)

        print()  # newline

        df = pd.DataFrame(results)
        df.to_csv(self.cfg.output_dir / self.cfg.fn_rev_screen, index=False)

        log("SCREEN", f"Saved SEC revenue screen → {self.cfg.fn_rev_screen}")
        return df
