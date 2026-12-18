"""Count checks that the cleaned data must pass before any analysis."""
import pandas as pd

from src.common import PERIOD_END, PERIOD_START

EXPECTED = {
    "days with bill data": 315,
    "valid bills (amount > 0)": 18296,
    "days without bill data": 19,
    "ledger days, main branch": 334,
    "ledger days, Kaeng Khoi": 331,
    "ledger days, Nong Khae": 147,
    "days compared (bills vs ledger)": 315,
    "days that match exactly": 294,
}


def check_counts(bills, daily, recon):
    """Compare key counts with the values verified by hand; stop if any differs."""
    all_days = pd.date_range(PERIOD_START, PERIOD_END)
    ledger_days = daily.groupby("branch")["date"].nunique()
    actual = {
        "days with bill data": bills["date"].nunique(),
        "valid bills (amount > 0)": int(bills["is_valid_bill"].sum()),
        "days without bill data": len(all_days.difference(bills["date"].unique())),
        "ledger days, main branch": ledger_days["main"],
        "ledger days, Kaeng Khoi": ledger_days["kaeng_khoi"],
        "ledger days, Nong Khae": ledger_days["nong_khae"],
        "days compared (bills vs ledger)": len(recon),
        "days that match exactly": int(recon["match"].sum()),
    }
    result = pd.DataFrame({"expected": EXPECTED, "actual": actual})
    result["ok"] = result["expected"] == result["actual"]
    assert result["ok"].all(), f"count check failed:\n{result[~result['ok']]}"
    return result
