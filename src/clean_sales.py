"""Read the daily sales workbooks of the main branch into one table of bills.

Each workbook is one month. Each sheet is about one day. One row is one bill.
The workbooks are typed by hand, so the date of each sheet needs some fixes.
"""
import datetime
import re

import openpyxl
import pandas as pd

from src.common import PERIOD_END, PERIOD_START, YEAR, find_month, is_number

# Each file name and its month.
FILE_MONTH = {
    "มค 69.xlsx": 1, "กพ 69.xlsx": 2, "มีค 69.xlsx": 3, "เม.ย 69.xlsx": 4,
    "พค 69.xlsx": 5, "มิ.ย 69.xlsx": 6, "กค 69.xlsx": 7, "สค 69.xlsx": 8,
    "กย 69.xlsx": 9, "ตค 69.xlsx": 10, "พ.ย 69.xlsx": 11, "ธ.ค 69.xlsx": 12,
}

# Payment columns: cash, bank transfer and the government co-payment scheme.
# The amount of a bill is the sum of these columns.
MONEY_COLUMNS = ["เงินสด", "เงินโอน", "คนละครึ่ง"]

# This sheet is a broken copy of 23 August, so I do not use it.
EXCLUDED_SHEETS = [("สค 69.xlsx", "Sheet23")]

# Clear typing mistakes in product names. I only fix words that are surely the same product.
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


def clean_cell(value):
    """Remove extra spaces from text cells (some headers are typed as 'รายการ ')."""
    if isinstance(value, str):
        return value.strip()
    return value


def find_header_row(rows):
    """Return the number of the header row (it has 'ลำดับ' and 'รายการ'), or None."""
    for i in range(len(rows)):
        cells = []
        for value in rows[i]:
            cells.append(clean_cell(value))
        if "ลำดับ" in cells and "รายการ" in cells:
            return i
    return None


def find_title(rows, header_row, start_col):
    """Return the title cell with 'วันที่' above a table, or None.

    I only look at the 6 columns of this table, because another table on the
    same sheet has its own title.
    """
    for row in rows[:header_row]:
        last_col = min(start_col + 6, len(row))
        for col in range(start_col, last_col):
            if isinstance(row[col], str) and "วันที่" in row[col]:
                return row[col]
    return None


def read_bills(rows, header_row, start_col):
    """Return a list of (row number, product, amount) for one table."""
    # Find each column by its name, because the column order is not the same in every sheet.
    columns = {}
    header = rows[header_row]
    last_col = min(start_col + 7, len(header))
    for col in range(start_col, last_col):
        name = clean_cell(header[col])
        if isinstance(name, str) and name not in columns:
            columns[name] = col

    bills = []
    for row in rows[header_row + 1:]:
        row_no = None
        if start_col < len(row):
            row_no = row[start_col]

        # The total row ends the bills. Below it are daily expenses, which I must not read.
        if clean_cell(row_no) == "รวม":
            break
        # A bill row always has a row number.
        if not is_number(row_no):
            continue

        amount = 0
        for name in MONEY_COLUMNS:
            if name in columns and is_number(row[columns[name]]):
                amount = amount + row[columns[name]]
        product = row[columns["รายการ"]]
        bills.append((int(row_no), product, amount))
    return bills


def read_workbook(path, file_month):
    """Return every table of bills in one workbook, with its sheet and title."""
    workbook = openpyxl.load_workbook(path, data_only=True)
    tables = []
    for sheet in workbook.worksheets:
        rows = []
        for row in sheet.iter_rows(values_only=True):
            rows.append(list(row))

        header_row = find_header_row(rows)
        if header_row is None:
            continue

        # Some sheets have a second table far to the right.
        # Every 'ลำดับ' in the header row is the start of one table.
        position = 0
        for col in range(len(rows[header_row])):
            if clean_cell(rows[header_row][col]) == "ลำดับ":
                tables.append({
                    "file": path.name,
                    "file_month": file_month,
                    "sheet": sheet.title,
                    "position": position,
                    "title": find_title(rows, header_row, col),
                    "bills": read_bills(rows, header_row, col),
                })
                position = position + 1
    return tables


def find_date(table, previous_day):
    """Return the date of one table, using its title, sheet name and file month."""
    title = table["title"]
    if title is None:
        title = ""

    # The text after the word 'วันที่', for example ' 5ตค69'.
    after_word = ""
    if "วันที่" in title:
        after_word = title.split("วันที่", 1)[1]

    # Day: the first number after 'วันที่'.
    day = None
    match = re.match(r"\s*(\d{1,2})", after_word)
    if match:
        day = int(match.group(1))

    # If the sheet name starts with a number, I trust it more than the typed title.
    # This is only for the first table, because a second table is a different day.
    if table["position"] == 0:
        match = re.match(r"\s*(\d{1,2})", table["sheet"])
        if match:
            day = int(match.group(1))

    # Month: the month word in the title. Some sheets are saved in the wrong
    # month's file, so the title is more reliable than the file.
    month = find_month(re.sub(r"^\s*\d*", "", after_word))
    if month is None:
        month = table["file_month"]

    # No day at all: the sheet comes right after the previous day.
    if day is None:
        day = previous_day + 1

    return datetime.date(YEAR, month, day)


def load_bills(sales_dir):
    """Read all workbooks and return one row per bill for January-November."""
    tables = []
    for file_name in FILE_MONTH:
        tables = tables + read_workbook(sales_dir / file_name, FILE_MONTH[file_name])

    # Step 1: give each table a date, and skip the tables I should not use.
    dated_tables = []
    previous_day = {}
    for table in tables:
        if (table["file"], table["sheet"]) in EXCLUDED_SHEETS:
            continue

        total = 0
        for row_no, product, amount in table["bills"]:
            total = total + amount
        if total == 0:
            continue  # an empty template that the shop prepared for a later day

        day_before = previous_day.get(table["file"], 0)
        table["date"] = find_date(table, day_before)
        previous_day[table["file"]] = table["date"].day
        dated_tables.append(table)

    # Step 2: if two tables have the same date, keep the one with more rows.
    best_table = {}
    for table in dated_tables:
        date = table["date"]
        if date not in best_table or len(table["bills"]) > len(best_table[date]["bills"]):
            best_table[date] = table

    # Step 3: one row per bill.
    rows = []
    for date in sorted(best_table):
        table = best_table[date]
        for row_no, product, amount in table["bills"]:
            rows.append({
                "date": date,
                "file": table["file"],
                "sheet": table["sheet"],
                "row_no": row_no,
                "product_raw": clean_cell(product),
                "amount": amount,
            })
    bills = pd.DataFrame(rows)
    bills["date"] = pd.to_datetime(bills["date"])

    # Step 4: flags. I keep the rows with problems, but mark them.
    product_text = bills["product_raw"].astype(str).str.strip()
    bills["flag_zero_amount"] = bills["amount"] <= 0
    bills["flag_empty_product"] = bills["product_raw"].isna() | (product_text == "")
    bills["is_valid_bill"] = bills["amount"] > 0

    # Step 5: keep January-November only.
    in_period = (bills["date"] >= PERIOD_START) & (bills["date"] <= PERIOD_END)
    bills = bills[in_period]
    bills = bills.sort_values(["date", "row_no"]).reset_index(drop=True)
    return bills


def split_products(text):
    """Return the list of products in one bill cell, for example 'ชุดลาบ/เศษ'."""
    if not isinstance(text, str):
        return []
    products = []
    for word in text.replace("/", " ").split():
        word = TYPO_FIX.get(word, word)
        if word not in products:  # a bill counts each product once
            products.append(word)
    return sorted(products)
