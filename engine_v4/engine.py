# ============================================================
# engine.py — SEC + AI Multi-Factor Engine v4.0 (Main Runner)
# ============================================================

from __future__ import annotations

import sys
import time
import pandas as pd
from pathlib import Path

from config import EngineConfig
from sec_client import SecClient
from yf_client import YFinanceClient
from scoring_model import ScoringModel
from utils import log, log_dbg


class Engine:
    """
    Orchestrates the full workflow:
    - Load SEC tickers
    - Extract SEC revenue + fundamentals
    - Enrich with Yahoo Finance
    - Score using numeric or hybrid AI mode
    - Save all backward-compatible CSV outputs
    """

    def __init__(self, cfg: EngineConfig):
        self.cfg = cfg
        self.sec = SecClient(cfg)
        self.yf = YFinanceClient(cfg)
        self.model = ScoringModel(cfg)

        # Ensure output directory exists
        self.cfg.output_dir.mkdir(exist_ok=True)

    # ------------------------------------------------------------
    # OPTIONAL: Watchlist loader
    # ------------------------------------------------------------

    def load_watchlist(self):
        """
        Looks for watchlist.csv next to the script.
        If not present, defaults to your 16-stock list.
        """

        default_watch = [
            "GOOGL","TSM","MSFT","NVDA","BABA","JNJ","SONY",
            "WMT","AMZN","JD","SERV","AMD","EH","NICE","QBTS","GE"
        ]

        candidate = Path("watchlist.csv")
        if candidate.exists():
            df = pd.read_csv(candidate)
            if "ticker" in df.columns:
                return [x.upper() for x in df["ticker"].dropna().tolist()]

        return default_watch

    # ------------------------------------------------------------
    # MAIN RUNNER
    # ------------------------------------------------------------

    def run(self):
        log("ENGINE", "=== SEC + AI DECISION ENGINE v4.0 STARTED ===")
        log("ENGINE", f"Mode: {self.cfg.mode.upper()}")

        # --------------------------------------------------------
        # 1. Load SEC tickers (~10,000 if full universe)
        # --------------------------------------------------------
        df_tickers = self.sec.load_master_tickers()

        # --------------------------------------------------------
        # 2. SEC fundamental extraction (multi-threaded)
        # --------------------------------------------------------
        df_sec_screen = self.sec.build_sec_screen(df_tickers)

        # --------------------------------------------------------
        # 3. Enrich with Yahoo Finance fundamentals
        # --------------------------------------------------------
        df_enriched = self.yf.enrich(df_sec_screen)

        # Save final fundamental set (backwards compatible)
        df_enriched.to_csv(
            self.cfg.output_dir / self.cfg.fn_final,
            index=False
        )

        log("ENGINE", f"Saved final SEC dataset → {self.cfg.fn_final}")

        # --------------------------------------------------------
        # 4. Process watchlist snapshot
        # --------------------------------------------------------
        watchlist = self.load_watchlist()
        df_watch = self.yf.watchlist_snapshot(watchlist)

        # --------------------------------------------------------
        # 5. Score watchlist + SEC fundamentals
        # --------------------------------------------------------
        signals = []

        for _, r in df_watch.iterrows():
            ticker = r["ticker"]

            # Merge SEC fundamentals if available
            sec_row = df_enriched[df_enriched["ticker"] == ticker]
            merged = r.to_dict()

            if not sec_row.empty:
                merged = {**sec_row.iloc[0].to_dict(), **merged}

            # Compute score
            score, bucket = self.model.compute(merged)

            rec = self.model.classify(score)

            signals.append({
                **merged,
                "valuation_bucket": bucket,
                "score": round(score, 2),
                "final_recommendation": rec,
                "pure_spec": (
                    True
                    if bucket == "very_expensive" and merged.get("beta", 0) > 1.8
                    else False
                ),
            })

        df_signals = pd.DataFrame(signals)

        # Save signals file
        df_signals.to_csv(
            self.cfg.output_dir / self.cfg.fn_watch_signals,
            index=False
        )

        log("ENGINE", f"Saved watchlist signals → {self.cfg.fn_watch_signals}")

        log("ENGINE", "=== ENGINE v4.0 COMPLETE ===")


# ============================================================
# MAIN ENTRYPOINT
# ============================================================

if __name__ == "__main__":
    cfg = EngineConfig(
        mode="numeric",     # or "hybrid_ai"
        debug=True
    )

    try:
        Engine(cfg).run()
    except KeyboardInterrupt:
        log("ENGINE", "Interrupted by user.")
        sys.exit(1)
    except Exception as e:
        log("ENGINE", f"FATAL ERROR: {e}")
        raise
