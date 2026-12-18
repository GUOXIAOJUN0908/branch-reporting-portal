from sqlalchemy import select

from app import fx, seed
from app.db import Report, SessionLocal
from app.files import read_file


def test_demo_data(monkeypatch, tmp_path):
    monkeypatch.setattr(fx, "month_end_rates", fx.saved)
    monkeypatch.setattr(seed, "SAMPLES", tmp_path)
    seed.main()
    with SessionLocal() as db:
        status = dict(db.execute(select(Report.period, Report.status)).all())
    assert len(status) == 11 and status["2026-10"] == "submitted" and status["2026-09"] == "approved"
    good = [read_file(n, (tmp_path / "2026-11" / f"{n}.csv").read_bytes()) for n in ("loans", "deposits", "ledger")]
    assert all(rows and not errors for rows, errors in good)
    _, errors = read_file("loans", (tmp_path / "with_errors" / "loans.csv").read_bytes())
    assert [(e["line"], e["code"]) for e in errors] == [(4, "negative"), (8, "unknown_value"), (13, "duplicate")]
