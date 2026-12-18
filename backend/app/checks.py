"""Checks on a month that was read without errors. Each failure becomes an issue that the maker has to explain."""
from collections import Counter

PERFORMING = ("Pass", "Special mention")
NON_PERFORMING = ("Substandard", "Doubtful", "Loss")


def ledger_breaks(loans, deposits, ledger):
    """Compare the total of each file with the general ledger, by currency."""
    in_files, in_ledger = Counter(), Counter()
    for item, rows in (("loans", loans), ("deposits", deposits)):
        for r in rows:
            in_files[item, r["currency"]] += r["balance_cents"]
    for r in ledger:
        in_ledger[r["item"], r["currency"]] += r["balance_cents"]
    for item, currency in sorted(set(in_files) | set(in_ledger)):
        file_total, ledger_total = in_files[item, currency], in_ledger[item, currency]
        if file_total != ledger_total:
            yield {"item": item, "currency": currency, "file_cents": file_total, "ledger_cents": ledger_total}


def grade_mismatches(loans):
    """Loans at least 90 days past due that are still graded as performing."""
    for r in loans:
        if r["days_past_due"] >= 90 and r["grade"] in PERFORMING:
            yield {k: r[k] for k in ("loan_id", "customer", "days_past_due", "grade")}


def run(loans, deposits, ledger):
    return ([("ledger_break", d) for d in ledger_breaks(loans, deposits, ledger)]
            + [("grade_mismatch", d) for d in grade_mismatches(loans)])
