# =====================================================================
# AI Investment Dashboard v4.1 — Professional MULTI-TAB UI
# Premium FinTech-Style Streamlit Dashboard
# Author: Your AI Investment Assistant
# =====================================================================

from __future__ import annotations
import numpy as np
import pandas as pd
import streamlit as st
from pathlib import Path


# =====================================================================
# CONFIGURATION
# =====================================================================

BASE_DIR = Path(__file__).resolve().parent
OUTPUT_DIR = BASE_DIR.parent / "output"

WATCHLIST = OUTPUT_DIR / "watchlist_signals.csv"
UNIVERSE = OUTPUT_DIR / "final_screened_with_research.csv"
SEC_SCREEN = OUTPUT_DIR / "sec_revenue_screened.csv"

# Match engine thresholds (EngineConfig.buy_threshold / sell_threshold)
BUY_THRESHOLD = 63
SELL_THRESHOLD = 47


# =====================================================================
# UTILS
# =====================================================================

@st.cache_data(show_spinner=False)
def load_csv(path: Path):
    if not path.exists():
        return pd.DataFrame()
    df = pd.read_csv(path)
    df.columns = [c.lower().strip() for c in df.columns]
    return df.convert_dtypes()   # keep Arrow-friendly dtypes


def classify(score: float) -> str:
    if score >= BUY_THRESHOLD:
        return "BUY"
    if score <= SELL_THRESHOLD:
        return "SELL"
    return "HOLD"


# Transparent explanation model (still used for future extensions)
def explain_row(row: pd.Series):
    score = float(row.get("score", np.nan))
    rec = classify(score)

    factors = {}
    explanation = {}

    # ---------------- Revenue ----------------
    rev = row.get("rev_cagr_5y")
    if pd.notna(rev):
        if rev > 0.15:
            factors["Revenue"] = 20
            explanation["Revenue"] = f"Strong 5yr revenue CAGR **{rev:.1%}**."
        elif rev > 0.05:
            factors["Revenue"] = 10
            explanation["Revenue"] = f"Healthy 5yr revenue CAGR **{rev:.1%}**."
        else:
            factors["Revenue"] = -5
            explanation["Revenue"] = f"Weak revenue CAGR **{rev:.1%}**."
    else:
        factors["Revenue"] = 0
        explanation["Revenue"] = "Missing revenue CAGR data."

    # ---------------- Valuation ----------------
    pe = row.get("pe")
    pb = row.get("pb")
    vscore = 0
    vnotes = []

    if pd.notna(pe):
        if pe < 15:
            vscore += 15
            vnotes.append(f"PE **{pe:.1f}** (cheap).")
        elif pe < 25:
            vscore += 5
            vnotes.append(f"PE **{pe:.1f}** (fair).")
        else:
            vscore -= 10
            vnotes.append(f"PE **{pe:.1f}** expensive.")

    if pd.notna(pb):
        if pb < 3:
            vscore += 5
            vnotes.append(f"PB **{pb:.1f}** reasonable.")
        else:
            vscore -= 5
            vnotes.append(f"PB **{pb:.1f}** high.")

    factors["Valuation"] = vscore
    explanation["Valuation"] = " ".join(vnotes) if vnotes else "Valuation data missing."

    # ---------------- Quality ----------------
    gm = row.get("gross_margin")
    nm = row.get("net_margin")
    roe = row.get("roe")
    qscore = 0
    qnotes = []

    if pd.notna(gm):
        if gm > 0.5:
            qscore += 10
            qnotes.append(f"Gross margin **{gm:.1%}** strong.")
        elif gm > 0.3:
            qscore += 5
            qnotes.append(f"Gross margin **{gm:.1%}** healthy.")

    if pd.notna(nm):
        if nm > 0.15:
            qscore += 10
            qnotes.append(f"Net margin **{nm:.1%}** strong.")
        elif nm > 0.05:
            qscore += 5
            qnotes.append(f"Net margin **{nm:.1%}** decent.")
        elif nm < 0:
            qscore -= 10
            qnotes.append(f"Net margin **{nm:.1%}** negative.")

    if pd.notna(roe):
        if roe > 0.18:
            qscore += 10
            qnotes.append(f"Strong ROE **{roe:.1%}**.")
        elif roe > 0.08:
            qscore += 5
            qnotes.append(f"Moderate ROE **{roe:.1%}**.")

    factors["Quality"] = qscore
    explanation["Quality"] = " ".join(qnotes) if qnotes else "Missing profitability data."

    # ---------------- Risk ----------------
    beta = row.get("beta")
    vol = row.get("vol_90d")
    de = row.get("debt_to_equity")
    rscore = 0
    rnotes = []

    if pd.notna(beta):
        if beta < 0.9:
            rscore += 5
            rnotes.append(f"Low beta **{beta:.2f}**.")
        elif beta > 1.3:
            rscore -= 5
            rnotes.append(f"High beta **{beta:.2f}**.")

    if pd.notna(vol):
        if vol < 0.02:
            rscore += 5
            rnotes.append("Low volatility.")
        elif vol > 0.05:
            rscore -= 5
            rnotes.append("High volatility.")

    if pd.notna(de):
        if de < 0.5:
            rscore += 5
            rnotes.append("Low leverage.")
        elif de > 1.5:
            rscore -= 5
            rnotes.append("High leverage.")

    factors["Risk"] = rscore
    explanation["Risk"] = " ".join(rnotes) if rnotes else "Missing risk data."

    return score, rec, factors, explanation


# =====================================================================
# STREAMLIT UI CONFIG
# =====================================================================

st.set_page_config(page_title="AI Investment Dashboard v4.1", layout="wide")
st.title("📊 AI Investment Dashboard v4.1")
st.caption("SEC fundamentals · Yahoo Finance metrics · Transparent scoring model")

st.markdown(f"📁 **Output Directory:** `{OUTPUT_DIR}`")
st.markdown("---")


# =====================================================================
# LOAD DATA
# =====================================================================

df_signals = load_csv(WATCHLIST)
df_universe = load_csv(UNIVERSE)
df_sec = load_csv(SEC_SCREEN)


# =====================================================================
# TABS
# =====================================================================

tabs = st.tabs([
    "Overview",
    "Signals by Category",
    "Stock Insights",
    "Transparency",
    "SEC Fundamentals",
    "Yahoo Metrics",
    "Data Files (Debug Mode)"
])


# =====================================================================
# TAB 1 — OVERVIEW
# =====================================================================

with tabs[0]:
    st.subheader("📈 Watchlist Summary")

    if df_signals.empty:
        st.warning("No watchlist_signals.csv found. Run engine first.")
    else:
        df = df_signals.copy()
        df["final_recommendation"] = df["final_recommendation"].str.upper()

        col1, col2, col3 = st.columns(3)
        col1.metric("BUY", int((df["final_recommendation"] == "BUY").sum()))
        col2.metric("HOLD", int((df["final_recommendation"] == "HOLD").sum()))
        col3.metric("SELL", int((df["final_recommendation"] == "SELL").sum()))

        st.markdown("### Ranked Watchlist")
        st.dataframe(
            df[["ticker", "name", "price", "score", "final_recommendation"]]
            .sort_values("score", ascending=False),
            use_container_width=True,
            height=420
        )


# =====================================================================
# TAB 2 — SIGNALS BY CATEGORY
# =====================================================================

with tabs[1]:
    st.subheader("📊 Buy/Hold/Sell Categories")

    if df_signals.empty:
        st.info("No signals available.")
    else:
        df = df_signals.copy()

        cols = st.columns(3)

        with cols[0]:
            st.markdown("### 🟩 BUY")
            st.dataframe(df[df["final_recommendation"] == "BUY"], use_container_width=True)

        with cols[1]:
            st.markdown("### 🟨 HOLD")
            st.dataframe(df[df["final_recommendation"] == "HOLD"], use_container_width=True)

        with cols[2]:
            st.markdown("### 🟥 SELL")
            st.dataframe(df[df["final_recommendation"] == "SELL"], use_container_width=True)


# =====================================================================
# TAB 3 — STOCK INSIGHTS
# =====================================================================

with tabs[2]:
    st.subheader("🔍 Stock Insights & Factor Breakdown")

    if df_universe.empty:
        st.info("Universe file missing.")
    else:
        # All scored tickers in the universe
        tickers = df_universe["ticker"].dropna().unique().tolist()
        tickers.sort()

        ticker = st.selectbox("Choose ticker", tickers)

        # Select row for chosen ticker
        row = df_universe[df_universe["ticker"] == ticker].iloc[0]

        # Snapshot
        snapshot_cols = ["ticker", "name", "price", "score", "final_recommendation"]
        snapshot_cols = [c for c in snapshot_cols if c in row.index]

        st.markdown("### Snapshot")
        st.table(row[snapshot_cols])

        # Score & Decision (use engine outputs)
        score = float(row["score"]) if "score" in row.index else float("nan")
        rec = row.get("final_recommendation", None)
        if rec is None and pd.notna(score):
            rec = classify(score)
        if rec is None:
            rec = "HOLD"

        st.markdown("### Score & Decision")
        c1, c2, c3 = st.columns(3)
        c1.metric("Model Score", f"{score:.1f}" if pd.notna(score) else "N/A")
        c2.metric("Signal", rec)
        c3.metric(
            "Bias",
            "Positive" if rec == "BUY"
            else "Negative" if rec == "SELL"
            else "Neutral"
        )


# =====================================================================
# TAB 4 — TRANSPARENCY
# =====================================================================

with tabs[3]:
    st.subheader("📘 Transparency — How Ratings Are Derived")

    st.markdown(
        f"""
### Decision Rules

- **BUY** if score ≥ **{BUY_THRESHOLD}**
- **HOLD** if score between **{SELL_THRESHOLD} and {BUY_THRESHOLD}**
- **SELL** if score ≤ **{SELL_THRESHOLD}**

### Model Factors

1. **Revenue Growth**  
   5-year CAGR from SEC filings.

2. **Valuation**  
   PE, PB from Yahoo Finance.

3. **Quality**  
   Margins, ROE, profitability.

4. **Risk**  
   Beta, 90-day volatility, leverage.

5. **Analyst Sentiment**  
   Rating scale: 1 (Strong Buy) → 5 (Sell).

### Missing Data Handling
Missing metrics are treated as **neutral**, never penalized.
"""
    )


# =====================================================================
# TAB 5 — SEC FUNDAMENTALS
# =====================================================================

with tabs[4]:
    st.subheader("🏛 SEC Fundamental Metrics")

    if df_sec.empty:
        st.warning("SEC screen file missing.")
    else:
        st.dataframe(df_sec, use_container_width=True, height=600)


# =====================================================================
# TAB 6 — YAHOO FINANCE METRICS
# =====================================================================

with tabs[5]:
    st.subheader("📡 Yahoo Finance Metrics")

    if df_universe.empty:
        st.warning("Universe file missing.")
    else:
        cols = ["ticker", "pe", "pb", "beta", "vol_90d", "analyst_rating"]
        existing = [c for c in cols if c in df_universe.columns]

        if existing:
            df_show = df_universe[existing].copy()
            sort_col = "pe" if "pe" in df_show.columns else existing[0]

            st.dataframe(
                df_show.sort_values(sort_col, na_position="last"),
                use_container_width=True,
                height=600
            )
        else:
            st.info("No Yahoo metrics columns available in universe file.")


# =====================================================================
# TAB 7 — DATA FILES (DEBUG)
# =====================================================================

with tabs[6]:
    st.subheader("🗂 Source File Diagnostics")

    def show_file(path):
        exists = path.exists()
        st.write(f"**{path.name}** — {'FOUND ✅' if exists else '❌ MISSING'}")
        if exists:
            df = load_csv(path)
            st.write(f"Rows: {len(df)}")

    show_file(WATCHLIST)
    show_file(UNIVERSE)
    show_file(SEC_SCREEN)
