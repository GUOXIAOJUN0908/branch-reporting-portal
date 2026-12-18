from decimal import Decimal

import httpx
import pytest

from app import checks, fx
from app.files import read_file
from conftest import DEPOSITS, LOANS

HEAD = LOANS.splitlines()[0]
saved_rates, fetch = fx.saved, fx.fetch


def codes(name, text):
    data = text if isinstance(text, bytes) else text.encode()
    return [(e["line"], e["column"], e["code"]) for e in read_file(name, data)[1]]


def test_good_file_is_read_in_cents():
    rows, errors = read_file("loans", LOANS.encode())
    assert errors == [] and len(rows) == 3
    assert rows[1]["balance_cents"] == 40000 and rows[1]["days_past_due"] == 45


def test_excel_byte_order_mark_and_thousands_separators_are_accepted():
    text = '\ufeffaccount_id,customer,type,currency,balance\nD1,Alpha,Current,SGD,"1,234.50"\n'
    rows, errors = read_file("deposits", text.encode())
    assert errors == [] and rows[0]["balance_cents"] == 123450


@pytest.mark.parametrize("row, column, code", [
    ("L1,A,Trade,SGD,-5,0,Pass", "balance", "negative"),
    ("L1,A,Trade,SGD,abc,0,Pass", "balance", "not_a_number"),
    ("L1,A,Trade,SGD,NaN,0,Pass", "balance", "not_a_number"),
    ("L1,A,Trade,SGD,1.005,0,Pass", "balance", "too_many_decimals"),
    ("L1,A,Trade,SGD,1e20,0,Pass", "balance", "too_large"),
    ("L1,A,Trade,SDG,5,0,Pass", "currency", "unknown_value"),
    ("L1,A,Trade,SGD,5,1.5,Pass", "days_past_due", "not_a_whole_number"),
    ("L1,A,Trade,SGD,5,0,", "grade", "empty"),
    ("L1,A,Trade,SGD,5,0", "grade", "empty"),
    (f"L1,{'A' * 121},Trade,SGD,5,0,Pass", "customer", "too_long"),
])
def test_each_mistake_is_reported_with_its_line(row, column, code):
    assert codes("loans", f"{HEAD}\n{row}\n") == [(2, column, code)]


def test_all_mistakes_are_listed_not_just_the_first():
    assert codes("loans", f"{HEAD}\nL1,A,Trade,SDG,-1,0,Pass\nL2,A,Trade,SGD,5,x,Pass\n") == [
        (2, "currency", "unknown_value"), (2, "balance", "negative"), (3, "days_past_due", "not_a_whole_number")]


def test_duplicates_missing_columns_empty_files_and_wrong_encoding():
    assert codes("loans", f"{HEAD}\nL1,A,Trade,SGD,5,0,Pass\nL1,A,Trade,SGD,5,0,Pass\n") == [(3, "loan_id", "duplicate")]
    assert codes("deposits", "account_id,customer,type,currency\nD1,A,Fixed,SGD\n") == [(1, "balance", "missing_column")]
    assert codes("loans", HEAD + "\n") == [(1, "", "no_rows")]
    assert codes("loans", "客户".encode("gbk")) == [(0, "", "not_utf8")]


def test_ledger_break_by_currency():
    loans, deposits = read_file("loans", LOANS.encode())[0], read_file("deposits", DEPOSITS.encode())[0]
    ledger = [{"item": "loans", "currency": "SGD", "balance_cents": 100000},
              {"item": "loans", "currency": "USD", "balance_cents": 39999},
              {"item": "loans", "currency": "CNY", "balance_cents": 250000},
              {"item": "deposits", "currency": "SGD", "balance_cents": 300000}]
    assert list(checks.ledger_breaks(loans, deposits, ledger)) == [
        {"item": "deposits", "currency": "USD", "file_cents": 80000, "ledger_cents": 0},
        {"item": "loans", "currency": "USD", "file_cents": 40000, "ledger_cents": 39999}]


@pytest.mark.parametrize("days, grade, found", [(89, "Pass", 0), (90, "Pass", 1), (90, "Special mention", 1),
                                                (90, "Substandard", 0)])
def test_late_loans_must_not_be_graded_as_performing(days, grade, found):
    loan = {"loan_id": "L1", "customer": "A", "days_past_due": days, "grade": grade}
    assert len(list(checks.grade_mismatches([loan]))) == found


def test_rates_from_the_api(monkeypatch):
    def answer(url, **kwargs):
        assert url.endswith("/2026-02-28")
        return httpx.Response(200, request=httpx.Request("GET", url), json={
            "date": "2026-02-27", "rates": {"USD": 0.79, "CNY": 5.4184, "HKD": 6.18, "EUR": 0.669}})
    monkeypatch.setattr(httpx, "get", answer)
    assert fetch("2026-02") == ("2026-02-27", {"USD": Decimal("0.79"), "CNY": Decimal("5.4184"), "HKD": Decimal("6.18"),
                                               "EUR": Decimal("0.669")})


@pytest.mark.parametrize("status, body", [
    (500, {}), (200, {"date": "2026-02-27", "rates": {"USD": 0.79}}),
    (200, {"date": "2025-12-31", "rates": {"USD": 1, "CNY": 5, "HKD": 6, "EUR": 1}}),
    (200, {"date": "2026-02-27", "rates": {"USD": 0, "CNY": 5, "HKD": 6, "EUR": 1}})])
def test_bad_answers_from_the_api_are_refused(monkeypatch, status, body):
    monkeypatch.setattr(httpx, "get",
                        lambda url, **k: httpx.Response(status, json=body, request=httpx.Request("GET", url)))
    with pytest.raises(fx.RatesUnavailable):
        fetch("2026-02")


def test_saved_rates_are_used_first():
    assert saved_rates("2026-11")[0] == "2026-11-30"
    assert saved_rates("2019-01") is None
