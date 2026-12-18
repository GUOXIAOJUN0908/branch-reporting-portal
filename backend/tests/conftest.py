import os
import tempfile

os.environ.setdefault("DATABASE_URL", f"sqlite:///{tempfile.mkdtemp()}/test.db")
os.environ["PASSWORD_ITERATIONS"] = "1000"  # fast hashing for tests only

from decimal import Decimal  # noqa: E402

import pytest  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402

from app import fx  # noqa: E402
from app.auth import hash_password  # noqa: E402
from app.db import Base, SessionLocal, User, engine  # noqa: E402
from app.main import app  # noqa: E402

LOANS = """loan_id,customer,industry,currency,balance,days_past_due,grade
L1,Alpha,Trade,SGD,1000.00,0,Pass
L2,Alpha,Trade,USD,400.00,45,Special mention
L3,Beta,Construction,CNY,2500.00,120,Substandard
"""
DEPOSITS = """account_id,customer,type,currency,balance
D1,Alpha,Current,SGD,3000.00
D2,Gamma,Fixed,USD,800.00
"""
LEDGER = """item,currency,balance
loans,SGD,1000.00
loans,USD,400.00
loans,CNY,2500.00
deposits,SGD,3000.00
deposits,USD,800.00
"""


@pytest.fixture(autouse=True)
def database(monkeypatch):
    """A new database for each test, and fixed rates so that no test needs the internet."""
    Base.metadata.drop_all(engine)
    Base.metadata.create_all(engine)
    with SessionLocal() as db:
        for username, role in (("maker", "maker"), ("checker", "checker"), ("viewer", "viewer")):
            db.add(User(username=username, name=username.title(), role=role, password_hash=hash_password("secret")))
        db.commit()
    rates = {"USD": Decimal("0.8"), "CNY": Decimal("5"), "HKD": Decimal("6"), "EUR": Decimal("0.7")}
    monkeypatch.setattr(fx, "month_end_rates", lambda period: (f"{period}-28", rates))


def client_for(username=None):
    client = TestClient(app)
    if username:
        assert client.post("/api/login", json={"username": username, "password": "secret"}).status_code == 200
    return client


@pytest.fixture
def maker():
    return client_for("maker")


@pytest.fixture
def checker():
    return client_for("checker")


@pytest.fixture
def viewer():
    return client_for("viewer")


def send(client, period="2026-10", loans=LOANS, deposits=DEPOSITS, ledger=LEDGER):
    files = {"loans": ("loans.csv", loans), "deposits": ("deposits.csv", deposits), "ledger": ("ledger.csv", ledger)}
    return client.post("/api/reports", data={"period": period}, files=files)


def approved(maker, checker, period="2026-10", **files):
    report_id = send(maker, period, **files).json()["id"]
    assert maker.post(f"/api/reports/{report_id}/submit").status_code == 204
    assert checker.post(f"/api/reports/{report_id}/approve", json={"submission": 1}).status_code == 204
    return report_id
