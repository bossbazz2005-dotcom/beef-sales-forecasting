"""Shared constants and helpers for the hand-typed Thai workbooks."""
import re

YEAR = 2026  # Thai year 2569
PERIOD_START = "2026-01-01"
PERIOD_END = "2026-11-30"  # December was incomplete at the time of analysis

# Longer words first, and "มีค" before "มค", so a prefix never matches the wrong month.
MONTH_WORDS = [
    ("มีนา", 3), ("มีค", 3), ("มกรา", 1), ("มค", 1), ("กุมภา", 2), ("กพ", 2),
    ("เมษา", 4), ("เม", 4), ("พฤษภา", 5), ("พค", 5), ("มิถุนา", 6), ("มิย", 6),
    ("กรกฎา", 7), ("กค", 7), ("สิงหา", 8), ("สค", 8), ("กันยา", 9), ("กย", 9),
    ("ตุลา", 10), ("ตค", 10), ("พฤศจิกา", 11), ("พย", 11), ("ธันวา", 12), ("ธค", 12),
]


def is_number(value):
    # bool is a subclass of int, but a True/False cell is not an amount
    return isinstance(value, (int, float)) and not isinstance(value, bool)


def month_from_text(text):
    """Return the month of the Thai month word that `text` starts with, or None."""
    compact = re.sub(r"[\s.]", "", text)
    for word, month in MONTH_WORDS:
        if compact.startswith(word):
            return month
    return None


def parse_day_month(text):
    """Parse text such as '2  กย  69' into (day, month), or return None."""
    compact = re.sub(r"[\s.]", "", text)
    match = re.match(r"^(\d{1,2})(.*)$", compact)
    if match is None:
        return None
    month = month_from_text(match.group(2))
    if month is None:
        return None
    return int(match.group(1)), month
