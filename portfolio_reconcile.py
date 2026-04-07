"""
portfolio_reconcile.py
─────────────────────────────────────────────────────────────────────────────
Automated financial data reconciliation agent for PE portfolio monitoring.

WHAT IT DOES:
  Takes two data sources (reported figures vs. model/budget) and:
  1. Aligns them on company + period
  2. Calculates absolute and percentage variances for every metric
  3. Flags anything above your tolerance thresholds
  4. Outputs a colour-coded Excel report + a plain-text summary

HOW TO RUN:
  python portfolio_reconcile.py \
      --reported  sample_data/portfolio_reported.csv \
      --model     sample_data/portfolio_model.csv \
      --output    reconciliation_output.xlsx \
      --threshold 2.0

  --threshold is the % variance that triggers a FLAG (default: 2.0%)

BUILT WITH: Claude Code + Cursor
"""

import argparse
import sys
from datetime import datetime
from pathlib import Path

import pandas as pd
from openpyxl import Workbook
from openpyxl.styles import (
    PatternFill, Font, Alignment, Border, Side, numbers
)
from openpyxl.utils import get_column_letter

# ── COLOUR PALETTE (matches dashboard) ───────────────────────────────────────
DARK_BG    = "0A0C10"
GREEN      = "00E5A0"
GREEN_PALE = "0D2B22"
AMBER      = "FFAA00"
AMBER_PALE = "2B2200"
RED        = "FF6B35"
RED_PALE   = "2B1000"
WHITE      = "E8EDF5"
GREY       = "6B7591"
BORDER_CLR = "1E2433"
HEADER_BG  = "11141B"

# ── WHICH COLUMNS ARE NUMERIC METRICS (to reconcile) ─────────────────────────
METRIC_COLS = [
    "revenue_gbpm",
    "ebitda_gbpm",
    "headcount",
    "arr_gbpm",
    "churn_pct",
    "nrr_pct",
]

METRIC_LABELS = {
    "revenue_gbpm":  "Revenue (£m)",
    "ebitda_gbpm":   "EBITDA (£m)",
    "headcount":     "Headcount",
    "arr_gbpm":      "ARR (£m)",
    "churn_pct":     "Churn (%)",
    "nrr_pct":       "NRR (%)",
}


def load(path: str) -> pd.DataFrame:
    """Load CSV or Excel — auto-detects format."""
    p = Path(path)
    if not p.exists():
        sys.exit(f"ERROR: File not found → {path}")
    if p.suffix.lower() in (".xlsx", ".xls"):
        df = pd.read_excel(p)
    else:
        df = pd.read_csv(p)
    df.columns = [c.strip().lower().replace(" ", "_") for c in df.columns]
    return df


def reconcile(reported: pd.DataFrame,
              model: pd.DataFrame,
              threshold_pct: float) -> pd.DataFrame:
    """
    Core reconciliation logic.

    Merges both dataframes on [company, period], computes for each metric:
      - Reported value
      - Model value
      - Absolute variance  = Reported - Model
      - % variance         = (Reported - Model) / |Model| × 100
      - Flag               = True if |% variance| > threshold_pct
    """
    KEY_COLS = ["company", "period"]

    # Check keys exist
    for col in KEY_COLS:
        for name, df in [("reported", reported), ("model", model)]:
            if col not in df.columns:
                sys.exit(f"ERROR: Column '{col}' missing from {name} file.")

    merged = pd.merge(
        reported, model,
        on=KEY_COLS,
        suffixes=("_rep", "_mod"),
        how="outer",
        indicator=True,
    )

    rows = []
    for _, row in merged.iterrows():
        base = {
            "Company": row["company"],
            "Period":  row["period"],
            "Source":  row["_merge"].replace("left_only", "REPORTED ONLY")
                                    .replace("right_only", "MODEL ONLY")
                                    .replace("both", "MATCHED"),
        }

        any_flag = False
        for col in METRIC_COLS:
            label = METRIC_LABELS.get(col, col)
            rep_col = f"{col}_rep"
            mod_col = f"{col}_mod"

            rep_val = row.get(rep_col, None)
            mod_val = row.get(mod_col, None)

            if pd.isna(rep_val) and pd.isna(mod_val):
                continue

            rep_val = float(rep_val) if not pd.isna(rep_val) else None
            mod_val = float(mod_val) if not pd.isna(mod_val) else None

            if rep_val is not None and mod_val is not None and mod_val != 0:
                abs_var = rep_val - mod_val
                pct_var = (abs_var / abs(mod_val)) * 100
                flag    = abs(pct_var) > threshold_pct
            else:
                abs_var = None
                pct_var = None
                flag    = False

            if flag:
                any_flag = True

            base[f"{label} · Reported"] = rep_val
            base[f"{label} · Model"]    = mod_val
            base[f"{label} · Δ Abs"]    = round(abs_var, 3) if abs_var is not None else None
            base[f"{label} · Δ %"]      = round(pct_var, 2) if pct_var is not None else None
            base[f"{label} · FLAG"]     = "⚑ FLAG" if flag else ""

        base["Any Flag"] = "⚑" if any_flag else ""
        rows.append(base)

    return pd.DataFrame(rows)


def style_excel(wb: Workbook, df: pd.DataFrame, threshold_pct: float):
    """Write and style the reconciliation sheet."""
    ws = wb.active
    ws.title = "Reconciliation"

    thin = Side(style="thin", color=BORDER_CLR)
    border = Border(left=thin, right=thin, top=thin, bottom=thin)

    def fill(hex_color):
        return PatternFill("solid", fgColor=hex_color)

    def font(color=WHITE, bold=False, size=10):
        return Font(name="Consolas", color=color, bold=bold, size=size)

    # ── TITLE ROW ────────────────────────────────────────────────
    ws.append([])
    ws.append(["  AR CAPITAL · PORTFOLIO RECONCILIATION REPORT"])
    ws.append([f"  Generated: {datetime.now().strftime('%d %b %Y  %H:%M')}  ·  Threshold: {threshold_pct}%"])
    ws.append([])

    for row_num in [2, 3]:
        cell = ws.cell(row=row_num, column=1)
        cell.font = Font(name="Consolas", color=GREEN, bold=(row_num == 2), size=12 if row_num == 2 else 9)
        cell.fill = fill(DARK_BG)

    # ── HEADER ROW ────────────────────────────────────────────────
    header_row = 5
    cols = list(df.columns)
    ws.append(cols)

    header_cells = ws[header_row]
    for cell in header_cells:
        cell.fill = fill(HEADER_BG)
        cell.font = font(color=GREY, bold=True, size=9)
        cell.alignment = Alignment(horizontal="center", wrap_text=True)
        cell.border = border

    # ── DATA ROWS ─────────────────────────────────────────────────
    for _, row in df.iterrows():
        ws.append(list(row))
        current_row = ws.max_row

        # Base row styling
        for i, cell in enumerate(ws[current_row]):
            col_name = cols[i]
            value = cell.value

            # Default
            cell.fill = fill(DARK_BG)
            cell.font = font(size=9)
            cell.border = border
            cell.alignment = Alignment(horizontal="right")

            # Company + Period + Source cols → left-align
            if col_name in ("Company", "Period", "Source"):
                cell.alignment = Alignment(horizontal="left")
                cell.font = font(bold=(col_name == "Company"), size=9)

            # FLAG columns
            if col_name.endswith("· FLAG") and value == "⚑ FLAG":
                cell.fill = fill(AMBER_PALE)
                cell.font = font(color=AMBER, bold=True, size=9)

            # Δ % columns — colour by direction
            if col_name.endswith("· Δ %") and value is not None:
                try:
                    v = float(value)
                    if abs(v) > threshold_pct:
                        cell.fill   = fill(RED_PALE if v < 0 else GREEN_PALE)
                        cell.font   = font(color=RED if v < 0 else GREEN, bold=True, size=9)
                    else:
                        cell.font = font(color=GREY, size=9)
                except (ValueError, TypeError):
                    pass

            # Any Flag column
            if col_name == "Any Flag" and value == "⚑":
                cell.fill = fill(AMBER_PALE)
                cell.font = font(color=AMBER, bold=True, size=9)

    # ── FREEZE PANES + COLUMN WIDTHS ─────────────────────────────
    ws.freeze_panes = f"D{header_row + 1}"

    for i, col in enumerate(cols, 1):
        letter = get_column_letter(i)
        if col in ("Company",):
            ws.column_dimensions[letter].width = 22
        elif col in ("Period", "Source", "Any Flag"):
            ws.column_dimensions[letter].width = 14
        elif "FLAG" in col:
            ws.column_dimensions[letter].width = 10
        elif "· Δ" in col:
            ws.column_dimensions[letter].width = 10
        else:
            ws.column_dimensions[letter].width = 13

    # ── SUMMARY SHEET ─────────────────────────────────────────────
    ws2 = wb.create_sheet("Summary")
    ws2.sheet_properties.tabColor = "00E5A0"

    flagged_rows = df[df["Any Flag"] == "⚑"]
    clean_rows   = df[df["Any Flag"] != "⚑"]

    ws2.append(["AR CAPITAL · RECONCILIATION SUMMARY"])
    ws2["A1"].font = Font(name="Consolas", color=GREEN, bold=True, size=13)
    ws2["A1"].fill = fill(DARK_BG)

    ws2.append([])
    ws2.append(["Total companies reconciled", len(df)])
    ws2.append(["Companies with flags", len(flagged_rows)])
    ws2.append(["Companies clean", len(clean_rows)])
    ws2.append(["Variance threshold", f"{threshold_pct}%"])
    ws2.append(["Generated", datetime.now().strftime("%d %b %Y %H:%M")])

    for row in ws2.iter_rows(min_row=3, max_row=8):
        for cell in row:
            cell.font = Font(name="Consolas", color=WHITE, size=10)
            cell.fill = fill(DARK_BG)

    ws2.append([])
    ws2.append(["⚑ FLAGGED ITEMS"])
    ws2[f"A{ws2.max_row}"].font = Font(name="Consolas", color=AMBER, bold=True, size=11)
    ws2[f"A{ws2.max_row}"].fill = fill(DARK_BG)

    flag_cols = [c for c in df.columns if "FLAG" in c and c != "Any Flag"]
    for _, row in flagged_rows.iterrows():
        flags = [c.replace(" · FLAG", "") for c in flag_cols if row[c] == "⚑ FLAG"]
        ws2.append([f"  {row['Company']} ({row['Period']})", "→", ", ".join(flags)])
        for cell in ws2[ws2.max_row]:
            cell.font = Font(name="Consolas", color=WHITE, size=9)
            cell.fill = fill(DARK_BG)

    ws2.column_dimensions["A"].width = 35
    ws2.column_dimensions["B"].width = 5
    ws2.column_dimensions["C"].width = 50

    # Dark background for all empty cells in both sheets
    for sheet in [ws, ws2]:
        sheet.sheet_view.showGridLines = False


def print_summary(df: pd.DataFrame, threshold_pct: float):
    """Print a human-readable summary to the terminal."""
    flagged = df[df["Any Flag"] == "⚑"]
    clean   = df[df["Any Flag"] != "⚑"]

    print("\n" + "═" * 60)
    print("  AR CAPITAL · PORTFOLIO RECONCILIATION")
    print("═" * 60)
    print(f"  Companies reconciled : {len(df)}")
    print(f"  Threshold            : ±{threshold_pct}%")
    print(f"  ✓ Clean              : {len(clean)}")
    print(f"  ⚑ Flagged            : {len(flagged)}")
    print("─" * 60)

    if len(flagged) == 0:
        print("  ✓ All figures reconcile within tolerance. No flags raised.")
    else:
        print("  FLAGGED VARIANCES:\n")
        flag_cols = [c for c in df.columns if c.endswith("· FLAG")]
        for _, row in flagged.iterrows():
            print(f"  ⚑  {row['Company']}  [{row['Period']}]")
            for col in flag_cols:
                if row[col] == "⚑ FLAG":
                    metric = col.replace(" · FLAG", "")
                    rep_col = f"{metric} · Reported"
                    mod_col = f"{metric} · Model"
                    pct_col = f"{metric} · Δ %"
                    rep = row.get(rep_col, "n/a")
                    mod = row.get(mod_col, "n/a")
                    pct = row.get(pct_col, "n/a")
                    arrow = "↑" if (isinstance(pct, float) and pct > 0) else "↓"
                    print(f"     {arrow}  {metric}")
                    print(f"        Reported: {rep}  |  Model: {mod}  |  Δ: {pct}%")
            print()

    print("═" * 60 + "\n")


def main():
    parser = argparse.ArgumentParser(
        description="PE Portfolio Reconciliation Agent — compares reported figures vs. model/budget"
    )
    parser.add_argument("--reported",  required=True, help="Path to reported figures CSV/XLSX")
    parser.add_argument("--model",     required=True, help="Path to model/budget CSV/XLSX")
    parser.add_argument("--output",    default="reconciliation_output.xlsx", help="Output Excel file path")
    parser.add_argument("--threshold", type=float, default=2.0, help="% variance threshold for flags (default: 2.0)")
    args = parser.parse_args()

    print(f"\n  Loading reported data from: {args.reported}")
    reported = load(args.reported)

    print(f"  Loading model data from:    {args.model}")
    model = load(args.model)

    print(f"  Running reconciliation (threshold: ±{args.threshold}%)...")
    df = reconcile(reported, model, args.threshold)

    print_summary(df, args.threshold)

    print(f"  Writing Excel report → {args.output}")
    wb = Workbook()
    style_excel(wb, df, args.threshold)
    wb.save(args.output)
    print(f"  ✓ Done.\n")


if __name__ == "__main__":
    main()
