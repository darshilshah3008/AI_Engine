# ============================================================
# utils.py — Shared Utilities for SEC + AI Engine v4.0
# ============================================================

from __future__ import annotations

import time
import json
import traceback
import requests
from datetime import datetime
from concurrent.futures import ThreadPoolExecutor, as_completed

from typing import Any, Callable, Dict, List, Optional

# ------------------------------------------------------------
# Logging
# ------------------------------------------------------------

def now() -> str:
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")


def log(module: str, msg: str):
    print(f"[{module.upper()}][{now()}] {msg}")


def log_dbg(module: str, msg: str, debug: bool):
    if debug:
        log(module, f"DEBUG: {msg}")


# ------------------------------------------------------------
# Thread Pool Wrapper for Multi-Threaded Execution
# ------------------------------------------------------------

def run_threaded(func: Callable, items: List[Any], max_workers: int = 12):
    """
    Applies func(item) across a list using multi-threading.
    Returns list of results in original order.
    """
    results = [None] * len(items)

    with ThreadPoolExecutor(max_workers=max_workers) as executor:
        futures = {
            executor.submit(func, idx, item): idx
            for idx, item in enumerate(items)
        }

        for future in as_completed(futures):
            idx = futures[future]
            try:
                results[idx] = future.result()
            except Exception as ex:
                results[idx] = None
                print(f"[THREAD][ERROR] {ex}")

    return results


# ------------------------------------------------------------
# Safe HTTP Request Wrapper (with retries)
# ------------------------------------------------------------

def safe_get_json(url: str, headers: Dict[str, str], retries: int = 3, delay: float = 0.5):
    """
    Attempts to GET JSON from URL with retries and safe fallback.
    """
    for attempt in range(1, retries + 1):
        try:
            r = requests.get(url, headers=headers, timeout=20)
            if r.status_code == 200:
                return r.json()
            else:
                print(f"[HTTP][WARN] Status {r.status_code} for {url}")
        except Exception as e:
            print(f"[HTTP][ERROR] Attempt {attempt}/{retries} for {url}: {e}")

        time.sleep(delay)

    print(f"[HTTP][FAIL] Giving up on {url}")
    return None


# ------------------------------------------------------------
# Safe Value Helpers
# ------------------------------------------------------------

def safe_float(x: Any, default: float | None = None):
    try:
        return float(x)
    except:
        return default


def safe_int(x: Any, default: int | None = None):
    try:
        return int(x)
    except:
        return default


def fallback(value, default):
    return value if value is not None else default


# ------------------------------------------------------------
# SEC fact extraction helpers
# ------------------------------------------------------------

def extract_latest_usd(facts: Dict, tag: str) -> Optional[float]:
    """
    Finds the most recent USD-valued SEC fact for a given GAAP tag.
    Returns None if missing.
    """
    try:
        units = facts.get("facts", {}).get("us-gaap", {}).get(tag, {}).get("units", {})
        usd_items = units.get("USD", [])
        if not usd_items:
            return None

        valid = []
        for item in usd_items:
            date_str = item.get("end") or item.get("instant")
            value = item.get("val")
            if date_str and value is not None:
                try:
                    dt = datetime.fromisoformat(date_str)
                    valid.append((dt, float(value)))
                except:
                    pass

        if not valid:
            return None

        valid.sort(key=lambda x: x[0])
        return valid[-1][1]

    except Exception:
        return None


def extract_quarterly_revenues(facts: Dict) -> Optional[List[tuple]]:
    """
    Extract quarterly revenues from SEC facts.
    Looser than v3.0 — more fallbacks allowed.
    Returns list of (date, value) pairs.
    """

    usgaap = facts.get("facts", {}).get("us-gaap", {})

    tags = [
        "Revenues",
        "RevenueFromContractWithCustomerExcludingAssessedTax",
        "SalesRevenueNet",
    ]

    series = None
    for t in tags:
        if t in usgaap and "USD" in usgaap[t].get("units", {}):
            series = usgaap[t]["units"]["USD"]
            break

    if not series:
        return None

    rows = []
    for item in series:
        date_str = item.get("end") or item.get("instant")
        value = item.get("val")

        if date_str is None or value is None:
            continue

        try:
            dt = datetime.fromisoformat(date_str)
            value = float(value)
        except:
            continue

        # SEC sometimes marks quarterly data with qtrs=1 but not always
        if item.get("qtrs") not in (1, None):
            continue

        rows.append((dt, value))

    # Need at least 4 quarters
    if len(rows) < 4:
        return None

    rows.sort(key=lambda x: x[0])
    return rows[-4:]  # last 4 quarters


# ------------------------------------------------------------
# Exception-Proof Wrapper for Scoring Functions
# ------------------------------------------------------------

def safe_execute(func: Callable, *args, default=None, **kwargs):
    """
    Runs a scoring sub-function without crashing the engine.
    """
    try:
        return func(*args, **kwargs)
    except Exception:
        traceback.print_exc()
        return default
