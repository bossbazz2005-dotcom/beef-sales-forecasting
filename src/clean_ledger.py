"""Extract daily sales per branch from the company's income ledger.

Only lines that start with 'รายได้จากการขาย' (sales income) are kept. Every
other line (expenses, names, other income) is skipped without being stored.
"""
import datetime as dt
import re

import openpyxl
import pandas as pd

from src.common import PERIOD_END, PERIOD_START, YEAR, is_number, parse_day_month

SHEET_NAME = "บัญชีรับ-จ่าย"
FIRST_DATA_ROW = 5
SALES_LINE = re.compile(r"รายได้จากการขาย\s*(เงินโอน|เงินสด)\s*\((.+?)\)")
BRANCHES = {"สระบุรี": "main", "แก่งคอย": "kaeng_khoi", "หนองแค": "nong_khae"}

WEEKDAYS = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]
DOM_BUCKETS = ["01-05", "06-10", "11-15", "16-20", "21-25", "26-31"]


def _parse_date_cell(value, file_month):
    """Return (day, month) from a date cell, or None if the cell is not a date.

    The column mixes Thai text, Excel dates read as year 1969, and bare day numbers.
    """
    if isinstance(value, str):
        return parse_day_month(value)
    if isinstance(value, dt.datetime):
        return value.day, value.month  # the year is wrong, so it is ignored
    if isinstance(value, int) and not isinstance(value, bool) and 1 <= value <= 31:
        return value, file_month
    return None


def _file_month(sheet):
    # Bare day numbers take the month of the first text date in the sheet.
    for (cell,) in sheet.iter_rows(min_row=FIRST_DATA_ROW, max_col=1, values_only=True):
        if isinstance(cell, str):
            parsed = parse_day_month(cell)
            if parsed is not None:
                return parsed[1]
    return None


def read_sales_lines(path):
    """Return the sales lines of one ledger workbook (columns A-D only)."""
    sheet = openpyxl.load_workbook(path, data_only=True, read_only=True)[SHEET_NAME]
    file_month = _file_month(sheet)

    lines = []
    current = None
    for a, b, c, d in sheet.iter_rows(min_row=FIRST_DATA_ROW, max_col=4, values_only=True):
        if any(isinstance(x, str) and x.strip() == "รวม" for x in (a, b, c, d)):
            break  # monthly total; side calculations follow
        parsed = _parse_date_cell(a, file_month)
        if parsed is not None:
            current = parsed  # the date is written only on the first line of each day
        if not isinstance(b, str):
            continue
        match = SALES_LINE.search(b)
        if match is None:
            continue
        lines.append({
            "file": path.name,
            "day": current[0],
            "month": current[1],
            "branch": BRANCHES[match.group(2).strip()],
            "amount": c if is_number(c) else 0,
        })
    return lines


def load_sales_lines(ledger_dir):
    """Read all ledger workbooks and keep, for each month, the file with the most lines.

    One file named like August is in fact an old draft of September.
    """
    lines = []
    for path in sorted(ledger_dir.glob("*.xlsx")):
        lines += read_sales_lines(path)
    lines = pd.DataFrame(lines)

    counts = lines.groupby(["month", "file"]).size()
    best_file = counts.groupby(level="month").idxmax().str[1]
    return lines[lines["file"] == lines["month"].map(best_file)].copy()


def daily_sales(lines):
    """Sum cash and transfer sales per branch per day within the analysis period."""
    lines = lines.copy()
    lines["date"] = pd.to_datetime(dict(year=YEAR, month=lines["month"], day=lines["day"]))
    daily = lines.groupby(["date", "branch"], as_index=False)["amount"].sum()
    daily = daily.rename(columns={"amount": "sales"})
    in_period = (daily["date"] >= PERIOD_START) & (daily["date"] <= PERIOD_END)
    return daily[in_period].sort_values(["date", "branch"]).reset_index(drop=True)


def model_table(daily):
    """Return the main branch's daily sales with calendar features for the R models."""
    table = daily[daily["branch"] == "main"][["date", "sales"]].reset_index(drop=True)
    date = table["date"]

    def between(start, end):
        return ((date >= start) & (date <= end)).astype(int)

    table["weekday"] = date.dt.day_name().str[:3]
    table["month"] = date.dt.month
    table["day_of_month"] = date.dt.day
    table["dom_bucket"] = pd.cut(date.dt.day, bins=[0, 5, 10, 15, 20, 25, 31], labels=DOM_BUCKETS)
    table["new_year"] = between("2026-01-01", "2026-01-02")
    table["pre_songkran"] = between("2026-04-10", "2026-04-12")
    table["songkran"] = between("2026-04-13", "2026-04-18")
    # November is 0: the scheme was nearly over (about 5% of sales).
    table["copayment"] = between("2026-06-01", "2026-10-31")
    # Never used with `copayment` in a forecast: the two flags are almost collinear.
    table["nong_khae_closed"] = between("2026-05-31", PERIOD_END)
    return table


def reconcile(bills, daily):
    """Compare the daily bill total with the ledger for the main branch.

    Only days present in both sources are compared. A match allows 0.5 THB of
    rounding from Excel.
    """
    bill_total = (
        bills[bills["is_valid_bill"]]
        .groupby("date", as_index=False)["amount"].sum()
        .rename(columns={"amount": "bills_total"})
    )
    ledger = daily[daily["branch"] == "main"][["date", "sales"]]
    ledger = ledger.rename(columns={"sales": "ledger_total"})
    recon = ledger.merge(bill_total, on="date", how="inner")
    recon["diff"] = recon["bills_total"] - recon["ledger_total"]
    recon["diff_pct"] = recon["diff"] / recon["ledger_total"] * 100
    recon["match"] = recon["diff"].abs() <= 0.5
    return recon
