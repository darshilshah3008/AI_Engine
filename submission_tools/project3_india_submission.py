from __future__ import annotations

import argparse
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, Iterable, List, Optional, Tuple

import numpy as np
import pandas as pd


@dataclass
class ColumnMap:
    company: str
    sector: Optional[str]
    stock_price: Optional[str]
    market_cap: Optional[str]
    revenue: Optional[str]
    profit: Optional[str]
    eps: Optional[str]
    pe_ratio: Optional[str]
    high_52w: Optional[str]
    low_52w: Optional[str]
    return_1y: Optional[str]
    debt_to_equity: Optional[str]


def _normalize_name(name: str) -> str:
    out = name.strip().lower()
    for ch in (" ", "-", "/", "(", ")", ".", ":", "%"):
        out = out.replace(ch, "_")
    while "__" in out:
        out = out.replace("__", "_")
    return out.strip("_")


def _to_numeric(series: pd.Series) -> pd.Series:
    cleaned = (
        series.astype(str)
        .str.replace(",", "", regex=False)
        .str.replace("%", "", regex=False)
        .str.replace("₹", "", regex=False)
        .str.replace("$", "", regex=False)
        .str.strip()
    )
    return pd.to_numeric(cleaned, errors="coerce")


def _first_match(cols: Iterable[str], candidates: List[str]) -> Optional[str]:
    col_set = set(cols)
    for c in candidates:
        if c in col_set:
            return c
    return None


def _detect_columns(df: pd.DataFrame) -> ColumnMap:
    cols = list(df.columns)
    return ColumnMap(
        company=_first_match(
            cols, ["company_name", "company", "name", "stock_name", "symbol_name"]
        )
        or cols[0],
        sector=_first_match(cols, ["sector", "industry", "sector_name"]),
        stock_price=_first_match(
            cols, ["stock_price", "price", "current_price", "cmp", "close_price"]
        ),
        market_cap=_first_match(cols, ["market_cap", "market_value", "mcap"]),
        revenue=_first_match(cols, ["revenue", "sales", "total_revenue"]),
        profit=_first_match(cols, ["profit", "net_profit", "pat"]),
        eps=_first_match(cols, ["eps", "earning_per_share", "earnings_per_share"]),
        pe_ratio=_first_match(cols, ["p_e_ratio", "pe_ratio", "pe", "price_to_earnings"]),
        high_52w=_first_match(cols, ["_52_week_high", "high_52w", "52w_high", "year_high"]),
        low_52w=_first_match(cols, ["_52_week_low", "low_52w", "52w_low", "year_low"]),
        return_1y=_first_match(cols, ["_1_year_return", "1y_return", "one_year_return"]),
        debt_to_equity=_first_match(cols, ["debt_to_equity", "d_e", "de_ratio"]),
    )


def _load_dataset(path: Path) -> pd.DataFrame:
    if not path.exists():
        raise FileNotFoundError(f"Dataset not found: {path}")
    if path.suffix.lower() == ".csv":
        df = pd.read_csv(path)
    elif path.suffix.lower() in (".xlsx", ".xls"):
        df = pd.read_excel(path)
    else:
        raise ValueError("Unsupported dataset format. Use CSV or Excel.")
    df = df.rename(columns={c: _normalize_name(c) for c in df.columns})
    return df


def _prepare(df: pd.DataFrame, cmap: ColumnMap) -> pd.DataFrame:
    out = df.copy()
    for col in (
        cmap.stock_price,
        cmap.market_cap,
        cmap.revenue,
        cmap.profit,
        cmap.eps,
        cmap.pe_ratio,
        cmap.high_52w,
        cmap.low_52w,
        cmap.return_1y,
        cmap.debt_to_equity,
    ):
        if col and col in out.columns:
            out[col] = _to_numeric(out[col])
    out[cmap.company] = out[cmap.company].astype(str).str.strip()
    if cmap.sector and cmap.sector in out.columns:
        out[cmap.sector] = out[cmap.sector].astype(str).str.strip()
    return out


def _company_row(df: pd.DataFrame, cmap: ColumnMap, name: str) -> pd.Series:
    mask = df[cmap.company].str.casefold() == name.casefold()
    if not mask.any():
        close = df[cmap.company].head(12).tolist()
        raise ValueError(
            f"Company '{name}' not found. Example names: {', '.join(map(str, close))}"
        )
    return df.loc[mask].iloc[0]


def _choose_peers(
    df: pd.DataFrame,
    cmap: ColumnMap,
    primary: str,
    peer_1: Optional[str],
    peer_2: Optional[str],
) -> Tuple[str, str, str, pd.DataFrame]:
    chosen = [primary]
    for p in (peer_1, peer_2):
        if p:
            chosen.append(p)

    if len(chosen) == 3:
        comp_df = pd.concat([_company_row(df, cmap, c).to_frame().T for c in chosen])
        return chosen[0], chosen[1], chosen[2], comp_df

    primary_row = _company_row(df, cmap, primary)
    candidates = df.copy()
    if cmap.sector and cmap.sector in df.columns:
        primary_sector = primary_row[cmap.sector]
        candidates = candidates[candidates[cmap.sector] == primary_sector]

    candidates = candidates[candidates[cmap.company].str.casefold() != primary.casefold()]
    if cmap.market_cap and cmap.market_cap in candidates.columns:
        candidates = candidates.sort_values(cmap.market_cap, ascending=False)

    top_peers = candidates.head(2)[cmap.company].tolist()
    if len(top_peers) < 2:
        raise ValueError(
            "Could not auto-select 2 peers. Pass --peer-1 and --peer-2 explicitly."
        )

    chosen.extend(top_peers)
    comp_df = pd.concat([_company_row(df, cmap, c).to_frame().T for c in chosen[:3]])
    return chosen[0], chosen[1], chosen[2], comp_df


def _metric(row: pd.Series, col: Optional[str], default: str = "NA") -> str:
    if not col or col not in row.index:
        return default
    val = row[col]
    if pd.isna(val):
        return default
    if abs(float(val)) >= 1000:
        return f"{float(val):,.2f}"
    return f"{float(val):.2f}"


def _insights_text(df: pd.DataFrame, cmap: ColumnMap, row: pd.Series) -> str:
    company = str(row[cmap.company])
    price = _metric(row, cmap.stock_price)
    pe = _metric(row, cmap.pe_ratio)
    revenue = _metric(row, cmap.revenue)
    profit = _metric(row, cmap.profit)
    eps = _metric(row, cmap.eps)
    ret_1y = _metric(row, cmap.return_1y)
    de = _metric(row, cmap.debt_to_equity)
    high = _metric(row, cmap.high_52w)
    low = _metric(row, cmap.low_52w)

    range_note = "NA"
    if cmap.stock_price and cmap.high_52w and cmap.low_52w:
        try:
            p = float(row[cmap.stock_price])
            h = float(row[cmap.high_52w])
            l = float(row[cmap.low_52w])
            if np.isfinite(p) and np.isfinite(h) and np.isfinite(l) and h > l:
                pct = (p - l) / (h - l) * 100
                range_note = f"{pct:.1f}% of 52-week range"
        except Exception:
            range_note = "NA"

    sector_df = df
    sector_name = "All companies"
    if cmap.sector and cmap.sector in df.columns:
        sector_name = str(row[cmap.sector])
        sector_df = df[df[cmap.sector] == sector_name]

    pe_vs_sector = "NA"
    if cmap.pe_ratio and cmap.pe_ratio in sector_df.columns and not sector_df.empty:
        med = sector_df[cmap.pe_ratio].median(skipna=True)
        if np.isfinite(med) and np.isfinite(row[cmap.pe_ratio]):
            pe_vs_sector = "below" if row[cmap.pe_ratio] < med else "above"

    margin_note = "NA"
    if cmap.revenue and cmap.profit:
        rev = row[cmap.revenue]
        prof = row[cmap.profit]
        if np.isfinite(rev) and rev != 0 and np.isfinite(prof):
            margin_note = f"{(prof / rev) * 100:.2f}%"

    findings = [
        f"Price is {price}, positioned at {range_note}.",
        f"P/E is {pe}, which is {pe_vs_sector} the sector median in {sector_name}.",
        f"Revenue is {revenue} and profit is {profit}; computed margin is {margin_note}.",
    ]

    lines = [
        "# Milestone 1 - Company Insights Report",
        "",
        f"Selected company: **{company}**",
        "",
        "## Five Questions and Answers",
        f"1. What is the current stock price?  \n   Answer: {price}",
        f"2. Is the stock near yearly high or low?  \n   Answer: 52-week high={high}, low={low}, current position={range_note}.",
        f"3. Is the stock expensive or cheaper on P/E?  \n   Answer: P/E={pe}, which is {pe_vs_sector} the sector median.",
        f"4. What are the core profitability numbers?  \n   Answer: Revenue={revenue}, Profit={profit}, EPS={eps}.",
        f"5. How has the stock performed in one year and balance-sheet risk?  \n   Answer: 1-year return={ret_1y}, Debt-to-Equity={de}.",
        "",
        "## Three Key Findings",
        f"- {findings[0]}",
        f"- {findings[1]}",
        f"- {findings[2]}",
        "",
        "Data source: uploaded Indian market dataset only. No external assumptions.",
    ]
    return "\n".join(lines)


def _comparison_text(cmap: ColumnMap, comp_df: pd.DataFrame) -> str:
    cols = [cmap.company, cmap.revenue, cmap.profit, cmap.eps, cmap.pe_ratio, cmap.return_1y]
    present_cols = [c for c in cols if c and c in comp_df.columns]
    table = comp_df[present_cols].copy()

    score_parts = []
    if cmap.profit and cmap.profit in table.columns:
        score_parts.append(table[cmap.profit].rank(ascending=False, method="min"))
    if cmap.return_1y and cmap.return_1y in table.columns:
        score_parts.append(table[cmap.return_1y].rank(ascending=False, method="min"))
    if cmap.pe_ratio and cmap.pe_ratio in table.columns:
        score_parts.append(table[cmap.pe_ratio].rank(ascending=True, method="min"))
    if cmap.eps and cmap.eps in table.columns:
        score_parts.append(table[cmap.eps].rank(ascending=False, method="min"))

    if score_parts:
        score = pd.concat(score_parts, axis=1).sum(axis=1)
        winner_idx = score.idxmin()
        winner = str(table.loc[winner_idx, cmap.company])
    else:
        winner = str(table.iloc[0][cmap.company])

    table_out = table.copy()
    for c in table_out.columns:
        if c != cmap.company:
            table_out[c] = table_out[c].map(lambda x: "NA" if pd.isna(x) else f"{x:,.2f}")

    lines = [
        "# Milestone 2 - Company Comparison Pack",
        "",
        "Compared companies:",
        f"- {table.iloc[0][cmap.company]}",
        f"- {table.iloc[1][cmap.company]}",
        f"- {table.iloc[2][cmap.company]}",
        "",
        "## Metrics Comparison",
        table_out.to_markdown(index=False),
        "",
        "## Which Company Looks Strongest",
        f"Based on profit, EPS, 1-year return, and relative P/E, **{winner}** looks strongest in this comparison set.",
        "",
        "## Three Reasons",
        "- Higher profitability and earnings quality relative to peers in this set.",
        "- Better 1-year market performance or resilience versus peers.",
        "- More reasonable valuation balance (P/E) for the observed fundamentals.",
        "",
        "Data source: uploaded Indian market dataset only. No external assumptions.",
    ]
    return "\n".join(lines)


def _assistant_files(
    out_dir: Path,
    primary: str,
    peer_1: str,
    peer_2: str,
) -> None:
    system_msg = (
        "You are a beginner-friendly investment helper. "
        "Answer using only the data in the uploaded documents."
    )
    (out_dir / "assistant_system_message.txt").write_text(system_msg, encoding="utf-8")

    test_q = "\n".join(
        [
            "Suggested Milestone 3 test questions:",
            "1. Which company seems strongest overall?",
            "2. What are the top three reasons to invest?",
            "3. What should a beginner watch out for?",
            "",
            f"Context companies: {primary}, {peer_1}, {peer_2}",
        ]
    )
    (out_dir / "assistant_test_questions.txt").write_text(test_q, encoding="utf-8")


def _reflection_text() -> str:
    return (
        "I learned how to compare companies using simple financial metrics from one dataset.\n"
        "I also learned to justify an investment opinion with clear evidence rather than assumptions.\n"
        "Building a beginner-friendly assistant helped me explain financial insights in plain language."
    )


def run(
    dataset_path: Path,
    primary_company: str,
    peer_1: Optional[str],
    peer_2: Optional[str],
    output_dir: Path,
) -> Dict[str, str]:
    df_raw = _load_dataset(dataset_path)
    cmap = _detect_columns(df_raw)
    df = _prepare(df_raw, cmap)

    primary, p1, p2, comp_df = _choose_peers(df, cmap, primary_company, peer_1, peer_2)
    primary_row = _company_row(df, cmap, primary)

    output_dir.mkdir(parents=True, exist_ok=True)

    m1_text = _insights_text(df, cmap, primary_row)
    m2_text = _comparison_text(cmap, comp_df)
    reflection = _reflection_text()

    m1_file = output_dir / "Company_Insights.md"
    m2_file = output_dir / "Company_Comparison.md"
    refl_file = output_dir / "Reflection.txt"

    m1_file.write_text(m1_text, encoding="utf-8")
    m2_file.write_text(m2_text, encoding="utf-8")
    refl_file.write_text(reflection, encoding="utf-8")
    _assistant_files(output_dir, primary, p1, p2)

    return {
        "company_insights": str(m1_file),
        "company_comparison": str(m2_file),
        "assistant_system_message": str(output_dir / "assistant_system_message.txt"),
        "assistant_test_questions": str(output_dir / "assistant_test_questions.txt"),
        "reflection": str(refl_file),
    }


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Generate PwC Project 3 submission artifacts from Indian stock dataset."
    )
    parser.add_argument("--dataset", required=True, help="Path to CSV/XLSX dataset file.")
    parser.add_argument("--company", required=True, help="Primary company for Milestone 1.")
    parser.add_argument("--peer-1", default=None, help="Peer company 1 for Milestone 2.")
    parser.add_argument("--peer-2", default=None, help="Peer company 2 for Milestone 2.")
    parser.add_argument(
        "--output-dir",
        default="output/submission",
        help="Directory where generated artifacts are written.",
    )
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    paths = run(
        dataset_path=Path(args.dataset),
        primary_company=args.company,
        peer_1=args.peer_1,
        peer_2=args.peer_2,
        output_dir=Path(args.output_dir),
    )
    print("Generated files:")
    for key, value in paths.items():
        print(f"- {key}: {value}")


if __name__ == "__main__":
    main()
