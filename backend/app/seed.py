"""Fill the database with simulated data: python -m app.seed

Creates the demo users, eleven months of reports and the files for November 2026 in sample_files/.
Every report goes through the same code as an upload on screen. Running it again starts from the beginning.
"""
import csv
import io
from collections import Counter
from random import Random

from .auth import hash_password
from .db import ROOT, Base, SessionLocal, User, engine
from .files import CURRENCIES, DEPOSIT_TYPES, INDUSTRIES, LAYOUT
from .workflow import decide, submit, upload

# Demo accounts for a program that runs on your own computer. Change them before using it anywhere else.
DEMO_PASSWORD = "branch-demo-2026"
DEMO_USERS = [("maker", "Mei Lin (maker)", "maker"), ("checker", "David Tan (checker)", "checker"),
              ("viewer", "Head Office (viewer)", "viewer")]
MONTHS = ["2025-12"] + [f"2026-{m:02d}" for m in range(1, 12)]
SAMPLES = ROOT / "sample_files"


def grade_for(days):
    for limit, grade in ((360, "Loss"), (180, "Doubtful"), (90, "Substandard"), (30, "Special mention")):
        if days >= limit:
            return grade
    return "Pass"


def simulate():
    """Yield (month, loans, deposits), with balances in cents. The same numbers come out every time."""
    rnd = Random(11)
    borrowers = [(f"Customer {i:03d}", rnd.choices(INDUSTRIES, (30, 20, 18, 12, 10, 10))[0]) for i in range(1, 71)]
    money = lambda mean, spread: int(rnd.lognormvariate(0, spread) * mean) * 100  # noqa: E731
    loans = []
    for i in range(1, 181):
        customer, industry = rnd.choice(borrowers)
        currency = rnd.choices(CURRENCIES, (45, 33, 14, 5, 3))[0]
        scale = {"CNY": 5.2, "HKD": 6.1}.get(currency, 1)
        loans.append({"loan_id": f"L{i:05d}", "customer": customer, "industry": industry, "currency": currency,
                      "balance_cents": money(5_000_000 * scale, 0.7), "days_past_due": 0})
    deposits = []
    for i in range(1, 281):
        currency = rnd.choices(CURRENCIES, (42, 36, 14, 6, 2))[0]
        scale = {"CNY": 5.2, "HKD": 6.1}.get(currency, 1)
        deposits.append({"account_id": f"D{i:05d}", "customer": f"Customer {rnd.randint(1, 160):03d}",
                         "type": rnd.choices(DEPOSIT_TYPES, (40, 20, 40))[0], "currency": currency,
                         "balance_cents": money(3_100_000 * scale, 1.0)})
    for month in [None] * 9 + MONTHS:  # nine months pass first, so the portfolio starts with some late payers
        for loan in loans:
            loan["balance_cents"] = int(loan["balance_cents"] * rnd.uniform(0.975, 1.035)) // 100 * 100
            days = loan["days_past_due"]
            if days:  # most late payers catch up, some fall further behind
                loan["days_past_due"] = 0 if rnd.random() < (0.55 if days < 60 else 0.08) else days + 30
            elif rnd.random() < 0.016:
                loan["days_past_due"] = rnd.randint(5, 35)
            loan["grade"] = grade_for(loan["days_past_due"])
        for account in deposits:
            account["balance_cents"] = int(account["balance_cents"] * rnd.uniform(0.94, 1.075)) // 100 * 100
        if month:
            yield month, [dict(x) for x in loans], [dict(x) for x in deposits]


def ledger_for(loans, deposits):
    totals = Counter()
    for item, rows in (("loans", loans), ("deposits", deposits)):
        for r in rows:
            totals[item, r["currency"]] += r["balance_cents"]
    return [{"item": i, "currency": c, "balance_cents": v} for (i, c), v in sorted(totals.items())]


def to_csv(name, rows) -> bytes:
    columns = list(LAYOUT[name][0])
    out = io.StringIO(newline="")
    writer = csv.writer(out, lineterminator="\n")
    writer.writerow(columns)
    for r in rows:
        writer.writerow([f"{r['balance_cents'] // 100}.{r['balance_cents'] % 100:02d}" if c == "balance" else r[c]
                         for c in columns])
    return out.getvalue().encode()


def shift_ledger(ledger, item, currency, cents):
    next(r for r in ledger if r["item"] == item and r["currency"] == currency)["balance_cents"] += cents


def main():
    Base.metadata.drop_all(engine)
    Base.metadata.create_all(engine)
    with SessionLocal() as db:
        users = {u: User(username=u, name=n, role=r, password_hash=hash_password(DEMO_PASSWORD))
                 for u, n, r in DEMO_USERS}
        db.add_all(users.values())
        db.commit()
        for n, (month, loans, deposits) in enumerate(simulate()):
            ledger = ledger_for(loans, deposits)
            notes = {}
            if month == "2026-06":
                shift_ledger(ledger, "loans", "USD", 12_500_000)
                notes["loans"] = "USD 125,000 repayment received on 30 June, posted to the ledger on 1 July."
            if month == "2026-10":
                shift_ledger(ledger, "deposits", "CNY", -48_000_000)
                notes["deposits"] = "CNY 480,000 deposit booked after the ledger closed on 30 October."
            files = {"loans": loans, "deposits": deposits, "ledger": ledger}
            if month == MONTHS[-1]:
                write_samples(files)
                continue
            year, next_month = (int(month[:4]), int(month[5:]) + 1) if month[5:] != "12" else (int(month[:4]) + 1, 1)
            day = f"{year}-{next_month:02d}-0"  # reported in the first days of the next month
            report = upload(db, users["maker"], month, {k: to_csv(k, v) for k, v in files.items()}, f"{day}3T02:10:00+00:00")
            for issue in report.issues:
                issue.note = notes[issue.data["item"]]
            db.commit()
            submit(db, users["maker"], report, f"{day}3T03:25:00+00:00")
            if month != MONTHS[-2]:  # October waits for approval
                decide(db, users["checker"], report, True, report.submission, at=f"{day}4T01:40:00+00:00")
    print(f"Ready: {len(MONTHS) - 1} months in the database, files for {MONTHS[-1]} in {SAMPLES}")


def write_samples(files):
    """November has two problems to explain. A second set of files has mistakes that stop the upload."""
    loans, deposits, ledger = (files[k] for k in ("loans", "deposits", "ledger"))
    shift_ledger(ledger, "deposits", "USD", -25_000_000)
    late = min((r for r in loans if r["days_past_due"] >= 90), key=lambda r: r["days_past_due"])
    late["grade"] = "Special mention"
    good, bad = SAMPLES / MONTHS[-1], SAMPLES / "with_errors"
    for folder in (good, bad):
        folder.mkdir(parents=True, exist_ok=True)
        for name, rows in files.items():
            (folder / f"{name}.csv").write_bytes(to_csv(name, rows))
    lines = (bad / "loans.csv").read_text().splitlines()
    lines[3] = lines[3].replace(lines[3].split(",")[4], "-5000.00")       # negative balance
    lines[7] = lines[7].replace(lines[7].split(",")[3], "SDG", 1)         # currency typed wrongly
    lines[12] = lines[11]                                                 # same loan twice
    (bad / "loans.csv").write_text("\n".join(lines) + "\n")


if __name__ == "__main__":
    main()
