# ============================================================
# utils_v41.py — Utilities for SEC + AI Engine v4.1
# ============================================================

from __future__ import annotations

import os
import time
import json
import traceback
import requests
from datetime import datetime
from concurrent.futures import ThreadPoolExecutor, as_completed

from typing import Any, Callable, Dict, List, Optional


# ------------------------------------------------------------
# Logging helpers
# ------------------------------------------------------------

def now() -> str:
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")


def log(module: str, msg: str):
    print(f"[{module.upper()}][{now()}] {msg}")


def log_dbg(module: str, msg: str, debug: bool):
    if debug:
        log(module, f"DEBUG: {msg}")


# ------------------------------------------------------------
# JSON caching helpers
# ------------------------------------------------------------

def cache_load(cache_dir, cik10: str):
    """Loads cached SEC JSON if exists."""
    path = cache_dir / f"{cik10}.json"
    if path.exists():
        try:
            with open(path, "r", encoding="utf-8") as f:
                return json.load(f)
        except:
            return None
    return None


def cache_save(cache_dir, cik10: str, obj: Dict):
    """Saves SEC JSON to cache."""
    try:
        path = cache_dir / f"{cik10}.json"
        path.parent.mkdir(parents=True, exist_ok=True)
        with open(path, "w", encoding="utf-8") as f:
            json.dump(obj, f)
    except:
        pass


# ------------------------------------------------------------
# Progress bar + ETA
# ------------------------------------------------------------

def progress_bar(i, total, valid, notfound, errors, start_time):
    pct = (i / total) * 100
    elapsed = time.time() - start_time
    eta = (elapsed / i) * (total - i) if i > 0 else 0

    bar_len = 30
    filled = int(pct / (100 / bar_len))
    bar = "█" * filled + "-" * (bar_len - filled)

    print(
        f"\r[SCREEN] {bar} {pct:5.1f}% "
        f"| {i}/{total} "
        f"| Valid: {valid} NotFound: {notfound} Errors: {errors} "
        f"| ETA: {eta:4.0f}s",
        end="",
        flush=True
    )


# ------------------------------------------------------------
# Safe HTTP with retry + silent 404
# ------------------------------------------------------------

def safe_get_json(url: str, headers: Dict[str, str],
                  retries: int = 3, backoff: float = 0.75,
                  clean_logs: bool = True):

    for attempt in range(1, retries + 1):
        try:
            r = requests.get(url, headers=headers, timeout=20)

            # 404 is normal → suppress
            if r.status_code == 404:
                return None

            # 200 OK
            if r.status_code == 200:
                return r.json()

            # For 429/503, retry
            if r.status_code in (429, 503):
                time.sleep(backoff * attempt)
                continue

            # For all other codes
            if not clean_logs:
                print(f"[HTTP][WARN] Status {r.status_code} for {url}")

        except Exception as e:
            if not clean_logs:
                print(f"[HTTP][ERROR] Attempt {attempt}: {e}")

        time.sleep(backoff * attempt)

    # All retries failed
    return None


# ------------------------------------------------------------
# SEC fact extraction helpers
# ------------------------------------------------------------

def extract_latest_usd(facts: Dict, tag: str) -> Optional[float]:
    """Most recent USD-valued SEC fact"""
    try:
        units = facts.get("facts", {}).get("us-gaap", {}).get(tag, {}).get("units", {})
        usd_items = units.get("USD", [])
        if not usd_items:
            return None

        valid = []
        from datetime import datetime

        for item in usd_items:
            value = item.get("val")
            date_str = item.get("end") or item.get("instant")
            if value is None or date_str is None:
                continue
            try:
                dt = datetime.fromisoformat(date_str)
                valid.append((dt, float(value)))
            except:
                pass

        if not valid:
            return None

        valid.sort(key=lambda x: x[0])
        return valid[-1][1]

    except:
        return None


def extract_quarterly_revenues(facts: Dict):
    """Extracts last 4 quarters of revenue with loose filters."""
    try:
        usgaap = facts.get("facts", {}).get("us-gaap", {})
        tags = [
            "Revenues",
            "SalesRevenueNet",
            "RevenueFromContractWithCustomerExcludingAssessedTax",
        ]

        series = None
        for t in tags:
            if t in usgaap and "USD" in usgaap[t].get("units", {}):
                series = usgaap[t]["units"]["USD"]
                break

        if not series:
            return None

        rows = []
        from datetime import datetime

        for item in series:
            date_str = item.get("end") or item.get("instant")
            value = item.get("val")
            if date_str is None or value is None:
                continue
            try:
                dt = datetime.fromisoformat(date_str)
                float_val = float(value)
            except:
                continue

            # SEC sometimes omits qtrs completely → allow
            if item.get("qtrs") not in (1, None):
                continue

            rows.append((dt, float_val))

        if len(rows) < 4:
            return None

        rows.sort(key=lambda x: x[0])
        return rows[-4:]

    except:
        return None


# ------------------------------------------------------------
# Threaded runner
# ------------------------------------------------------------

def run_threaded(func: Callable, items: List[Any], max_workers: int = 8):
    """Runs a function over items using ThreadPoolExecutor."""
    results = [None] * len(items)

    with ThreadPoolExecutor(max_workers=max_workers) as executor:
        futures = {executor.submit(func, idx, item): idx for idx, item in enumerate(items)}

        for future in as_completed(futures):
            idx = futures[future]
            try:
                results[idx] = future.result()
            except Exception:
                results[idx] = None

    return results
