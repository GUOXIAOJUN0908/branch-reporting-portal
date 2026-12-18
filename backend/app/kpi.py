"""Management figures for one report. SQL adds up each currency; the totals are then converted to SGD."""
from collections import defaultdict
from decimal import Decimal

from sqlalchemy import func, select

from .checks import NON_PERFORMING
from .db import Deposit, FxRate, Loan
from .files import GRADES


def ratio(part, whole):
    return round(float(part / whole), 6) if whole else None


def summary(db, report_id: int) -> dict:
    rates = {"SGD": Decimal(1)}
    rates.update((r.currency, Decimal(r.units_per_sgd))
                 for r in db.scalars(select(FxRate).where(FxRate.report_id == report_id)))

    def totals(table, *by, where=()):
        """Sum by currency and by the given columns, then add the currencies together in SGD."""
        rows = db.execute(select(table.currency, func.sum(table.balance_cents), *by)
                          .where(table.report_id == report_id, *where).group_by(table.currency, *by))
        out = defaultdict(Decimal)
        for currency, cents, *key in rows:
            out[key[0] if key else None] += Decimal(int(cents)) / 100 / rates[currency]
        return out

    loans = sum(totals(Loan).values(), Decimal(0))
    deposits = sum(totals(Deposit).values(), Decimal(0))
    non_performing = sum(totals(Loan, where=[Loan.grade.in_(NON_PERFORMING)]).values(), Decimal(0))
    overdue = sum(totals(Loan, where=[Loan.days_past_due >= 30]).values(), Decimal(0))
    customers = sorted(totals(Loan, Loan.customer).items(), key=lambda x: (-x[1], x[0]))[:10]
    grades = totals(Loan, Loan.grade)
    loans_by_currency, deposits_by_currency = totals(Loan, Loan.currency), totals(Deposit, Deposit.currency)
    money = lambda x: round(float(x), 2)  # noqa: E731

    return {
        "loans": money(loans), "deposits": money(deposits),
        "loan_to_deposit": ratio(loans, deposits),
        "npl": money(non_performing), "npl_ratio": ratio(non_performing, loans),
        "overdue": money(overdue), "overdue_ratio": ratio(overdue, loans),
        "top10_share": ratio(sum(v for _, v in customers), loans),
        "top10": [{"customer": c, "loans": money(v)} for c, v in customers],
        "by_industry": [{"name": k, "loans": money(v)}
                        for k, v in sorted(totals(Loan, Loan.industry).items(), key=lambda x: -x[1])],
        "by_grade": [{"name": g, "loans": money(grades.get(g, Decimal(0)))} for g in GRADES],
        "by_currency": [{"name": c, "loans": money(loans_by_currency.get(c, 0)),
                         "deposits": money(deposits_by_currency.get(c, 0))} for c in rates],
        "units_per_sgd": {c: float(r) for c, r in rates.items()},
    }
