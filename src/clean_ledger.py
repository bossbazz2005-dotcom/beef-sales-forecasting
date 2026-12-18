"""Read daily sales per branch from the shop's accounting book.

The book also has expenses, names and other income. I only keep lines that
start with 'รายได้จากการขาย' (sales income). Other lines are never stored.
"""
import datetime
import re

import openpyxl
import pandas as pd

from src.common import PERIOD_END, PERIOD_START, YEAR, find_month, is_number, remove_spaces_and_dots

SHEET_NAME = "บัญชีรับ-จ่าย"
FIRST_DATA_ROW = 5

# A sales line looks like: รายได้จากการขาย เงินสด (สระบุรี)
# Group 1 = payment channel, group 2 = branch.
SALES_LINE = re.compile(r"รายได้จากการขาย\s*(เงินโอน|เงินสด)\s*\((.+?)\)")

BRANCH_NAMES = {"สระบุรี": "main", "แก่งคอย": "kaeng_khoi", "หนองแค": "nong_khae"}


def parse_date_cell(value, file_month):
    """Return (day, month) from a date cell, or None if the cell is not a date.

    The date column has three formats:
    - Thai text, for example '2 กย 69'
    - an Excel date with a wrong year (1969), so I use only the day and month
    - only a day number, so I use the month of the file
    """
    if isinstance(value, str):
        match = re.match(r"(\d{1,2})(.*)", remove_spaces_and_dots(value))
        if match is None:
            return None
        month = find_month(match.group(2))
        if month is None:
            return None
        return (int(match.group(1)), month)

    if isinstance(value, datetime.datetime):
        return (value.day, value.month)

    if isinstance(value, int) and not isinstance(value, bool) and 1 <= value <= 31:
        return (value, file_month)

    return None


def read_sales_lines(path):
    """Return the sales lines of one workbook as a list of dictionaries."""
    sheet = openpyxl.load_workbook(path, data_only=True, read_only=True)[SHEET_NAME]

    # The month of the file = the month of the first text date in column A.
    # It is needed for cells that only have a day number.
    file_month = None
    for (cell,) in sheet.iter_rows(min_row=FIRST_DATA_ROW, max_col=1, values_only=True):
        if isinstance(cell, str):
            parsed = parse_date_cell(cell, None)
            if parsed is not None:
                file_month = parsed[1]
                break

    lines = []
    current_date = None
    # I read only columns A-D: date, description, income, and D to find the total row.
    for a, b, c, d in sheet.iter_rows(min_row=FIRST_DATA_ROW, max_col=4, values_only=True):
        # The row with 'รวม' is the month total. The rows below it are not data.
        is_total_row = False
        for cell in [a, b, c, d]:
            if isinstance(cell, str) and cell.strip() == "รวม":
                is_total_row = True
        if is_total_row:
            break

        # The date is written only on the first line of each day.
        parsed = parse_date_cell(a, file_month)
        if parsed is not None:
            current_date = parsed

        if not isinstance(b, str):
            continue
        match = SALES_LINE.search(b)
        if match is None:
            continue  # not a sales line, so I skip it

        amount = 0  # an empty amount cell means 0
        if is_number(c):
            amount = c
        lines.append({
            "file": path.name,
            "day": current_date[0],
            "month": current_date[1],
            "branch": BRANCH_NAMES[match.group(2).strip()],
            "amount": amount,
        })
    return lines


def load_sales_lines(ledger_dir):
    """Read all workbooks and keep, for each month, the file with the most sales lines.

    Some months appear in two files. One file named like August is really an
    old draft of September, and this rule leaves it out.
    """
    all_lines = []
    for path in sorted(ledger_dir.glob("*.xlsx")):
        all_lines = all_lines + read_sales_lines(path)
    lines = pd.DataFrame(all_lines)

    counts = lines.groupby(["month", "file"]).size().reset_index(name="n_lines")
    best_file = {}
    best_count = {}
    for i in range(len(counts)):
        month = counts.loc[i, "month"]
        if month not in best_file or counts.loc[i, "n_lines"] > best_count[month]:
            best_file[month] = counts.loc[i, "file"]
            best_count[month] = counts.loc[i, "n_lines"]

    keep = lines["file"] == lines["month"].map(best_file)
    return lines[keep].copy()


def daily_sales(lines):
    """Add cash and transfer together, and return sales per branch per day."""
    lines = lines.copy()
    lines["date"] = pd.to_datetime(dict(year=YEAR, month=lines["month"], day=lines["day"]))
    daily = lines.groupby(["date", "branch"], as_index=False)["amount"].sum()
    daily = daily.rename(columns={"amount": "sales"})

    in_period = (daily["date"] >= PERIOD_START) & (daily["date"] <= PERIOD_END)
    daily = daily[in_period]
    daily = daily.sort_values(["date", "branch"]).reset_index(drop=True)
    return daily


def model_table(daily):
    """Return the main branch's daily sales with calendar columns for the R models."""
    table = daily[daily["branch"] == "main"][["date", "sales"]].reset_index(drop=True)
    date = table["date"]

    table["weekday"] = date.dt.day_name().str[:3]
    table["month"] = date.dt.month
    table["day_of_month"] = date.dt.day
    table["dom_bucket"] = pd.cut(
        date.dt.day,
        bins=[0, 5, 10, 15, 20, 25, 31],
        labels=["01-05", "06-10", "11-15", "16-20", "21-25", "26-31"],
    )

    # 1 = the day is inside the period, 0 = not.
    table["new_year"] = date.between("2026-01-01", "2026-01-02").astype(int)
    table["pre_songkran"] = date.between("2026-04-10", "2026-04-12").astype(int)
    table["songkran"] = date.between("2026-04-13", "2026-04-18").astype(int)
    # November is 0: the scheme was almost over (about 5% of sales).
    table["copayment"] = date.between("2026-06-01", "2026-10-31").astype(int)
    # Not used in the forecast together with copayment: the two flags are almost the same.
    table["nong_khae_closed"] = date.between("2026-05-31", PERIOD_END).astype(int)
    return table


def reconcile(bills, daily):
    """Compare the daily total of the bills with the accounting book (main branch).

    I compare only days that are in both sources. A difference of 0.5 THB or
    less counts as a match, because Excel can add small decimals.
    """
    valid = bills[bills["is_valid_bill"]]
    bill_total = valid.groupby("date", as_index=False)["amount"].sum()
    bill_total = bill_total.rename(columns={"amount": "bills_total"})

    book = daily[daily["branch"] == "main"][["date", "sales"]]
    book = book.rename(columns={"sales": "ledger_total"})

    recon = book.merge(bill_total, on="date", how="inner")
    recon["diff"] = recon["bills_total"] - recon["ledger_total"]
    recon["diff_pct"] = recon["diff"] / recon["ledger_total"] * 100
    recon["match"] = recon["diff"].abs() <= 0.5
    return recon
