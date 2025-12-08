# ============================================================
# engine_v41.py — SEC + AI Engine v4.1
# FAST / FULL Mode (Option C)
#
# Responsibilities:
#   - Decide mode (FAST vs FULL)
#   - Orchestrate SEC + Yahoo pipeline
#   - Generate watchlist signals using model
# ============================================================

from __future__ import annotations

import sys
import argparse
from typing import List, Literal, Dict, Any

import pandas as pd

from config_v41 import EngineConfig
from sec_client_v41 import SecClientV41
from yf_client_v41 import YFinanceClientV41
from scoring_model_v41 import ScoringModelV41
from utils_v41 import log


Mode = Literal["FAST", "FULL"]


class EngineV41:
    """
    Main orchestration class for SEC + Yahoo + Scoring pipeline.

    - FULL mode:
        1) Build SEC master & fundamentals
        2) Enrich with Yahoo Finance
        3) Persist intermediate + final outputs
        4) Score universe + watchlist

    - FAST mode:
        1) Reuse existing SEC screen CSV
        2) Re-enrich with Yahoo Finance
        3) Score universe + watchlist

    All file paths & naming are controlled by EngineConfig.
    """

    def __init__(self, cfg: EngineConfig) -> None:
        self.cfg = cfg
        self.sec = SecClientV41(cfg)
        self.yf = YFinanceClientV41(cfg)
        self.model = ScoringModelV41(cfg)

        # Ensure output directory exists
        cfg.output_dir.mkdir(exist_ok=True, parents=True)

    # --------------------------------------------------------
    # Watchlist (dashboard + signals)
    # --------------------------------------------------------
    def load_watchlist(self) -> List[str]:
        """
        Returns the static watchlist used for snapshot + scoring.

        If you later want this configurable, you can:
          - read from a CSV / JSON
          - expose via EngineConfig
        """
        return [
            "GOOGL", "TSM", "MSFT", "NVDA", "BABA", "JNJ", "SONY",
            "WMT", "AMZN", "JD", "SERV", "AMD", "EH", "NICE", "QBTS", "GE",
        ]

    # --------------------------------------------------------
    # MODE LOGIC (Option C)
    # --------------------------------------------------------
    def determine_mode(
        self,
        force_full: bool,
        force_fast: bool,
    ) -> Mode:
        """
        Decide whether to run in FAST or FULL mode.

        Priority:
          1. If --full is passed → FULL
          2. If --fast is passed → FAST
          3. Else:
             - If SEC CSV exists → FAST
             - Otherwise → FULL
        """
        sec_file = self.cfg.output_dir / self.cfg.fn_rev_screen

        if force_full and force_fast:
            # If both flags are passed, FULL wins (explicitly logged)
            log("ENGINE", "Both --full and --fast passed. Defaulting to FULL mode.")
            return "FULL"

        if force_full:
            return "FULL"

        if force_fast:
            return "FAST"

        # Auto-detect mode based on SEC CSV presence
        if sec_file.exists():
            return "FAST"

        return "FULL"

    # --------------------------------------------------------
    # FAST MODE — Yahoo only (re-use SEC file)
    # --------------------------------------------------------
    def run_fast(self) -> pd.DataFrame:
        """
        FAST mode assumes:
          - SEC screen CSV already exists (built by a previous FULL run)
          - Only re-runs Yahoo enrichment + scoring
        """
        log("ENGINE", "🚀 FAST MODE — Using existing SEC dataset")

        sec_path = self.cfg.output_dir / self.cfg.fn_rev_screen
        if not sec_path.exists():
            raise RuntimeError(
                "FAST mode requested/selected, but SEC screen file "
                f"'{self.cfg.fn_rev_screen}' is missing. Run with --full first."
            )

        # Load existing SEC screen
        df_sec = pd.read_csv(sec_path)
        if "ticker" not in df_sec.columns:
            raise ValueError(
                f"SEC screen file '{self.cfg.fn_rev_screen}' has no 'ticker' column."
            )

        log("ENGINE", f"Loaded SEC dataset: {len(df_sec)} tickers")

        # Enrich with Yahoo Finance
        df_enriched = self.yf.enrich(df_sec)

        # Score entire universe and persist
        df_scored = self._score_universe(df_enriched)

        # Build watchlist signals from scored universe
        return self._score_watchlist(df_scored)

    # --------------------------------------------------------
    # FULL MODE — SEC + Yahoo (slower, full rebuild)
    # --------------------------------------------------------
    def run_full(self) -> pd.DataFrame:
        """
        FULL mode pipeline:
          1) Build SEC master ticker list
          2) Build SEC revenue screen / fundamentals
          3) Enrich with Yahoo Finance
          4) Score universe + watchlist & save signals
        """
        log("ENGINE", "🔁 FULL MODE — Extracting SEC + Yahoo data")

        # Step 1: SEC master list
        df_tickers = self.sec.load_master_tickers()
        log("ENGINE", f"Loaded SEC master tickers: {len(df_tickers)} symbols")

        # Step 2: SEC revenue + fundamentals
        df_sec = self.sec.build_sec_screen(df_tickers)
        sec_screen_path = self.cfg.output_dir / self.cfg.fn_rev_screen
        df_sec.to_csv(sec_screen_path, index=False)
        log("ENGINE", f"Saved SEC screen → {self.cfg.fn_rev_screen}")

        # Step 3: Yahoo metrics enrichment
        df_enriched = self.yf.enrich(df_sec)

        # Step 4: Score entire universe and persist
        df_scored = self._score_universe(df_enriched)

        # Step 5: Watchlist scoring (subset of scored universe)
        return self._score_watchlist(df_scored)

    # --------------------------------------------------------
    # Universe Scoring
    # --------------------------------------------------------
    def _score_universe(self, df_enriched: pd.DataFrame) -> pd.DataFrame:
        """
        Compute model scores and recommendations for the entire
        enriched universe and save to the final universe CSV.

        The output includes:
            - all original enriched columns
            - score
            - valuation_bucket
            - final_recommendation
        """
        if df_enriched is None or df_enriched.empty:
            log("ENGINE", "Enriched dataframe is empty. Skipping universe scoring.")
            df_scored = pd.DataFrame()
        else:
            if "ticker" not in df_enriched.columns:
                raise ValueError("Enriched SEC dataset has no 'ticker' column.")

            df_local = df_enriched.copy()
            df_local["ticker"] = df_local["ticker"].astype(str).str.upper()

            scored_rows: List[Dict[str, Any]] = []

            for _, row in df_local.iterrows():
                features = row.to_dict()
                score, bucket = self.model.compute(features)
                rec = self.model.classify(score)

                scored_rows.append(
                    {
                        **features,
                        "score": round(float(score), 2),
                        "valuation_bucket": bucket,
                        "final_recommendation": rec,
                    }
                )

            df_scored = pd.DataFrame(scored_rows)

        final_path = self.cfg.output_dir / self.cfg.fn_final
        df_scored.to_csv(final_path, index=False)
        log("ENGINE", f"Saved enriched + scored universe → {self.cfg.fn_final}")

        return df_scored

    # --------------------------------------------------------
    # Scoring + Watchlist Output
    # --------------------------------------------------------
    def _score_watchlist(self, df_scored: pd.DataFrame) -> pd.DataFrame:
        """
        Build watchlist signals as a subset of the scored universe.

        No additional Yahoo calls are made here — this ensures that
        the scores in the watchlist and the universe are perfectly
        consistent.
        """
        watchlist = [t.upper() for t in self.load_watchlist()]

        if df_scored is None or df_scored.empty:
            log("ENGINE", "Scored universe is empty. No watchlist signals generated.")
            df_signals = pd.DataFrame()
            return df_signals

        if "ticker" not in df_scored.columns:
            raise ValueError("Scored universe has no 'ticker' column.")

        df_local = df_scored.copy()
        df_local["ticker"] = df_local["ticker"].astype(str).str.upper()

        df_signals = df_local[df_local["ticker"].isin(watchlist)].copy()

        # Persist signals
        signals_path = self.cfg.output_dir / self.cfg.fn_watch_signals
        df_signals.to_csv(signals_path, index=False)

        log("ENGINE", f"Saved watchlist signals → {self.cfg.fn_watch_signals}")
        log("ENGINE", "🎉 ENGINE v4.1 COMPLETE")

        return df_signals

    # --------------------------------------------------------
    # Entry Point wrapper
    # --------------------------------------------------------
    def run(self, force_full: bool = False, force_fast: bool = False) -> pd.DataFrame:
        """
        Public entry for the engine. Decides mode, logs, and dispatches.
        """
        mode = self.determine_mode(force_full=force_full, force_fast=force_fast)
        log("ENGINE", f"=== SEC ENGINE v4.1 START (Mode: {mode}) ===")

        if mode == "FAST":
            return self.run_fast()

        return self.run_full()


# ============================================================
# CLI Wrapper
# ============================================================
def main() -> None:
    parser = argparse.ArgumentParser(description="AI Engine v4.1 FAST/FULL Mode")
    parser.add_argument(
        "--fast",
        action="store_true",
        help="Skip SEC rebuild and run Yahoo enrichment + scoring only",
    )
    parser.add_argument(
        "--full",
        action="store_true",
        help="Run full SEC + Yahoo pipeline (slower, full rebuild)",
    )
    args = parser.parse_args()

    cfg = EngineConfig()
    engine = EngineV41(cfg)

    engine.run(force_full=args.full, force_fast=args.fast)


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        log("ENGINE", "Interrupted by user.")
        sys.exit(1)
    except Exception as e:
        # Log the error and re-raise so stack trace is still visible in logs
        log("ENGINE", f"FATAL ERROR: {e}")
        raise
