"""Read the three monthly CSV files and list every problem, with its line number."""
import csv
import io
from decimal import Decimal, InvalidOperation

CURRENCIES = ("SGD", "USD", "CNY", "HKD", "EUR")
GRADES = ("Pass", "Special mention", "Substandard", "Doubtful", "Loss")
INDUSTRIES = ("Trade", "Manufacturing", "Real estate", "Transport", "Construction", "Financial services")
DEPOSIT_TYPES = ("Current", "Savings", "Fixed")
MAX_CENTS = 10 ** 15  # 10 trillion; anything above is a typing error


def _text(value):
    return value


def _cents(value):
    try:
        amount = Decimal(value.replace(",", ""))
    except InvalidOperation:
        raise ValueError("not_a_number")
    if not amount.is_finite():
        raise ValueError("not_a_number")
    if amount < 0:
        raise ValueError("negative")
    cents = amount * 100
    if cents != cents.to_integral_value():
        raise ValueError("too_many_decimals")
    if cents > MAX_CENTS:
        raise ValueError("too_large")
    return int(cents)


def _days(value):
    if not value.isascii() or not value.isdigit():
        raise ValueError("not_a_whole_number")
    if len(value) > 5:
        raise ValueError("too_large")
    return int(value)


def _one_of(allowed):
    def read(value):
        if value not in allowed:
            raise ValueError("unknown_value")
        return value
    return read


# file -> (columns: how to read each one, key that must be unique)
LAYOUT = {
    "loans": ({"loan_id": _text, "customer": _text, "industry": _one_of(INDUSTRIES), "currency": _one_of(CURRENCIES),
               "balance": _cents, "days_past_due": _days, "grade": _one_of(GRADES)}, ("loan_id",)),
    "deposits": ({"account_id": _text, "customer": _text, "type": _one_of(DEPOSIT_TYPES),
                  "currency": _one_of(CURRENCIES), "balance": _cents}, ("account_id",)),
    "ledger": ({"item": _one_of(("loans", "deposits")), "currency": _one_of(CURRENCIES), "balance": _cents},
               ("item", "currency")),
}
MAX_LENGTH = {"loan_id": 20, "account_id": 20, "customer": 120}


def read_file(name: str, content: bytes):
    """Return (rows, errors). Rows have balance_cents in place of balance."""
    columns, key = LAYOUT[name]
    rows, errors, seen = [], [], set()

    def error(line, column, code, value=""):
        errors.append({"file": name, "line": line, "column": column, "code": code, "value": value[:60]})

    try:
        reader = csv.DictReader(io.StringIO(content.decode("utf-8-sig"), newline=""))
        header = [h.strip() for h in reader.fieldnames or []]
    except UnicodeDecodeError:
        error(0, "", "not_utf8")
        return rows, errors
    for column in columns:
        if column not in header:
            error(1, column, "missing_column")
    if errors:
        return rows, errors
    reader.fieldnames = header

    for raw in reader:
        line, row, ok = reader.line_num, {}, True
        for column, read in columns.items():
            value = (raw[column] or "").strip()
            if not value:
                error(line, column, "empty")
                ok = False
                continue
            if len(value) > MAX_LENGTH.get(column, 120):
                error(line, column, "too_long", value)
                ok = False
                continue
            try:
                row["balance_cents" if column == "balance" else column] = read(value)
            except ValueError as e:
                error(line, column, str(e), value)
                ok = False
        if not ok:
            continue
        identity = tuple(row[k] for k in key)
        if identity in seen:
            error(line, key[0], "duplicate", " ".join(identity))
            continue
        seen.add(identity)
        rows.append(row)
    if not rows and not errors:
        error(1, "", "no_rows")
    return rows, errors
