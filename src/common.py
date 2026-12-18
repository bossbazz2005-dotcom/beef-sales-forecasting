"""Settings and Thai month words used by both cleaning files."""
import re

YEAR = 2026  # Thai year 2569
PERIOD_START = "2026-01-01"
PERIOD_END = "2026-11-30"  # December was not complete yet

# Thai month words as the shop types them.
# Longer words come first, and "มีค" comes before "มค",
# so the search in find_month() never picks the wrong month.
MONTH_WORDS = [
    ("มีนา", 3), ("มีค", 3), ("มกรา", 1), ("มค", 1), ("กุมภา", 2), ("กพ", 2),
    ("เมษา", 4), ("เม", 4), ("พฤษภา", 5), ("พค", 5), ("มิถุนา", 6), ("มิย", 6),
    ("กรกฎา", 7), ("กค", 7), ("สิงหา", 8), ("สค", 8), ("กันยา", 9), ("กย", 9),
    ("ตุลา", 10), ("ตค", 10), ("พฤศจิกา", 11), ("พย", 11), ("ธันวา", 12), ("ธค", 12),
]


def is_number(value):
    """Return True if an Excel cell holds a number."""
    # In Python True/False also count as numbers, but they are not amounts.
    if isinstance(value, bool):
        return False
    return isinstance(value, (int, float))


def remove_spaces_and_dots(text):
    """Remove spaces and dots, because the shop types dates like 'มี ค' or 'ม.ค'."""
    return re.sub(r"[\s.]", "", text)


def find_month(text):
    """Return the month number if the text starts with a Thai month word, else None."""
    text = remove_spaces_and_dots(text)
    for word, month in MONTH_WORDS:
        if text.startswith(word):
            return month
    return None
