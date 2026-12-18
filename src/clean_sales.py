"""Parse the main branch's daily sales workbooks into one row per bill.

Each workbook holds one month and each sheet roughly one day. One data row is
one bill (one customer). Dates are typed by hand, so they are read from the
sheet title with a few fixed corrections.
"""
import datetime as dt
import re

import openpyxl
import pandas as pd

from src.common import PERIOD_END, PERIOD_START, YEAR, is_number, month_from_text

FILE_MONTH = {
    "มค 69.xlsx": 1, "กพ 69.xlsx": 2, "มีค 69.xlsx": 3, "เม.ย 69.xlsx": 4,
    "พค 69.xlsx": 5, "มิ.ย 69.xlsx": 6, "กค 69.xlsx": 7, "สค 69.xlsx": 8,
    "กย 69.xlsx": 9, "ตค 69.xlsx": 10, "พ.ย 69.xlsx": 11, "ธ.ค 69.xlsx": 12,
}

# Cash, bank transfer and the government co-payment scheme; a bill is their sum.
MONEY_COLUMNS = ["เงินสด", "เงินโอน", "คนละครึ่ง"]

# Titled 2 Aug, but it is a broken copy of 23 Aug with a daily total typed into an item cell.
EXCLUDED_SHEETS = {("สค 69.xlsx", "Sheet23")}

# Obvious typos only. Words that may be different products are never merged.
TYPO_FIX = {
    "ร่องโครงง": "ร่องโครง",
    "เอนแก้ว": "เอ็นแก้ว",
    "เครืืองใน": "เครื่องใน", "เคริองใน": "เครื่องใน", "เครื่อใน": "เครื่องใน",
    "เคร่องใน": "เครื่องใน", "เครืองใน": "เครื่องใน", "ครื่องใน": "เครื่องใน",
    "สะโพค": "สะโพก",
    "เสืออ": "เสือ",
    "ชุดลา": "ชุดลาบ", "ชุบลาบ": "ชุดลาบ", "ชุกลาบ": "ชุดลาบ", "ชุดลบ": "ชุดลาบ",
    "ชุดลลาบ": "ชุดลาบ", "ชุดาบ": "ชุดลาบ", "ชุลาบ": "ชุดลาบ",
    "สามชั้ม": "สามชั้น", "สามช้น": "สามชั้น",
    "มะพร้าม": "มะพร้าว",
    "ปลายสน": "ปลายสัน", "ปลายสัน.": "ปลายสัน",
    "นิงลาย": "น่องลาย", "น่องลย": "น่องลาย",
    "เเดด": "แดด",
    "พิคานยา": "พิคานย่า",
    "เนื้แดง": "เนื้อแดง", "เนื้อดง": "เนื้อแดง",
}


def _strip(value):
    return value.strip() if isinstance(value, str) else value


def _to_amount(value):
    return value if is_number(value) else 0


def _find_header_row(rows):
    for i, row in enumerate(rows):
        cells = [_strip(v) for v in row]
        if "ลำดับ" in cells and "รายการ" in cells:
            return i
    return None


def _find_title(rows, header_row, start_col):
    """Return the 'วันที่ ...' cell above a table, looking only at that table's columns."""
    for row in rows[:header_row]:
        for j in range(start_col, min(start_col + 6, len(row))):
            if isinstance(row[j], str) and "วันที่" in row[j]:
                return row[j]
    return None


def _read_bill_rows(rows, header_row, start_col):
    """Return (row_no, product, amount) for every bill row of one table."""
    header = [_strip(v) for v in rows[header_row]]
    columns = {}
    for j in range(start_col, min(start_col + 7, len(header))):
        name = header[j]
        if isinstance(name, str) and name not in columns:
            columns[name] = j

    bills = []
    for row in rows[header_row + 1:]:
        row_no = row[start_col] if start_col < len(row) else None
        if _strip(row_no) == "รวม":
            break  # a daily expense block follows the total row
        if not is_number(row_no):
            continue
        amount = 0
        for name in MONEY_COLUMNS:
            if name in columns:
                amount += _to_amount(row[columns[name]])
        bills.append((int(row_no), row[columns["รายการ"]], amount))
    return bills


def read_tables(path, file_month):
    """Read every bill table in one workbook.

    A sheet can hold a second table far to the right, so each 'ลำดับ' header
    starts its own table.
    """
    workbook = openpyxl.load_workbook(path, data_only=True)
    tables = []
    for sheet in workbook.worksheets:
        rows = [list(r) for r in sheet.iter_rows(values_only=True)]
        header_row = _find_header_row(rows)
        if header_row is None:
            continue
        header = [_strip(v) for v in rows[header_row]]
        starts = [j for j, v in enumerate(header) if v == "ลำดับ"]
        for position, start_col in enumerate(starts):
            tables.append({
                "file": path.name,
                "file_month": file_month,
                "sheet": sheet.title,
                "position": position,
                "title": _find_title(rows, header_row, start_col),
                "bills": _read_bill_rows(rows, header_row, start_col),
            })
    return tables


def resolve_date(table, previous_day):
    """Work out the date of one table from its title, sheet name and file."""
    title = table["title"] or ""
    after_word = re.sub(r"^.*?วันที่", "", title)
    match = re.match(r"^\s*(\d{1,2})", after_word)
    day = int(match.group(1)) if match else None

    # The sheet name is more reliable than the hand-typed title,
    # but it only describes the left-most table.
    if table["position"] == 0:
        sheet_match = re.match(r"^\s*(\d{1,2})", table["sheet"])
        if sheet_match:
            day = int(sheet_match.group(1))

    # A month word in the title wins over the file, as some sheets sit in the wrong file.
    month = month_from_text(re.sub(r"^\s*\d*", "", after_word)) or table["file_month"]

    if day is None:
        day = previous_day + 1  # untitled sheets follow the previous day
    return dt.date(YEAR, month, day)


def date_tables(tables):
    """Drop the excluded sheet and empty templates, then date the remaining tables."""
    dated = []
    previous_day = {}
    for table in tables:
        if (table["file"], table["sheet"]) in EXCLUDED_SHEETS:
            continue
        if sum(amount for _, _, amount in table["bills"]) == 0:
            continue  # template prepared in advance
        date = resolve_date(table, previous_day.get(table["file"], 0))
        previous_day[table["file"]] = date.day
        dated.append({**table, "date": date})
    return dated


def drop_duplicate_days(tables):
    """Keep one table per date: the one with the most rows."""
    ordered = sorted(tables, key=lambda t: (t["date"], -len(t["bills"])))
    kept = []
    seen = set()
    for table in ordered:
        if table["date"] not in seen:
            seen.add(table["date"])
            kept.append(table)
    return kept


def load_bills(sales_dir):
    """Return one row per bill for the analysis period, with quality flags."""
    tables = []
    for file_name, file_month in FILE_MONTH.items():
        tables += read_tables(sales_dir / file_name, file_month)
    tables = drop_duplicate_days(date_tables(tables))

    rows = []
    for table in tables:
        for row_no, product, amount in table["bills"]:
            rows.append({
                "date": table["date"],
                "file": table["file"],
                "sheet": table["sheet"],
                "row_no": row_no,
                "product_raw": _strip(product),
                "amount": amount,
            })

    bills = pd.DataFrame(rows)
    bills["date"] = pd.to_datetime(bills["date"])
    bills["flag_zero_amount"] = bills["amount"] <= 0
    bills["flag_empty_product"] = (
        bills["product_raw"].isna() | (bills["product_raw"].astype(str).str.strip() == "")
    )
    bills["is_valid_bill"] = bills["amount"] > 0

    in_period = (bills["date"] >= PERIOD_START) & (bills["date"] <= PERIOD_END)
    return bills[in_period].sort_values(["date", "row_no"]).reset_index(drop=True)


def split_products(text):
    """Return the distinct products written in one bill cell."""
    if not isinstance(text, str):
        return []
    words = text.replace("/", " ").split()
    return sorted({TYPO_FIX.get(w, w) for w in words})
