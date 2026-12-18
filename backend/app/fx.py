"""Month-end exchange rates: European Central Bank reference rates through the Frankfurter API."""
import calendar
import csv
from decimal import Decimal

import httpx

from .db import ROOT

API = "https://api.frankfurter.dev/v1"
SYMBOLS = ("USD", "CNY", "HKD", "EUR")
SAVED = ROOT / "data" / "fx_month_end.csv"  # rates already looked up, so the demo works offline


class RatesUnavailable(Exception):
    pass


def month_end(period: str) -> str:
    year, month = int(period[:4]), int(period[5:])
    return f"{period}-{calendar.monthrange(year, month)[1]:02d}"


def fetch(period: str):
    """Ask the API. On a weekend or holiday it answers with the last business day, whose date is returned too."""
    try:
        answer = httpx.get(f"{API}/{month_end(period)}", params={"base": "SGD", "symbols": ",".join(SYMBOLS)},
                           timeout=10, follow_redirects=True)
        answer.raise_for_status()
        data = answer.json(parse_float=Decimal)
        rates = {c: Decimal(data["rates"][c]) for c in SYMBOLS}
        date = data["date"]
    except (httpx.HTTPError, KeyError, TypeError, ValueError) as e:
        raise RatesUnavailable(str(e)) from e
    if not date.startswith(period) or any(r <= 0 for r in rates.values()):
        raise RatesUnavailable(f"unexpected answer for {period}: {date}")
    return date, rates


def saved(period: str):
    with open(SAVED, newline="") as f:
        for row in csv.DictReader(f):
            if row["period"] == period:
                return row["date"], {c: Decimal(row[c]) for c in SYMBOLS}
    return None


def month_end_rates(period: str):
    """(date, {currency: units for 1 SGD}), from the saved file if it is there, otherwise from the API."""
    return saved(period) or fetch(period)
