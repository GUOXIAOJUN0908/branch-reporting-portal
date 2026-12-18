"""The life of a monthly report: upload, explain, submit, then approve or return. Every step is logged."""
import json
import re
from datetime import datetime, timedelta, timezone
from typing import Optional

from sqlalchemy import delete, insert, select, update
from sqlalchemy.exc import IntegrityError

from . import checks, fx
from .db import AuditLog, Deposit, FxRate, Issue, LedgerTotal, Loan, Report, User, now
from .files import LAYOUT, read_file

OPEN = ("draft", "returned")  # the maker can still change these
SINGAPORE = timezone(timedelta(hours=8))


class Problem(Exception):
    """A rule was broken. The code is translated on screen."""

    def __init__(self, status: int, code: str, **info):
        super().__init__(code)
        self.status, self.code, self.info = status, code, info


def log(db, user: User, action: str, period: str, detail: str = "", at: Optional[str] = None):
    db.add(AuditLog(at=at or now(), user_id=user.id, action=action, period=period, detail=detail))


def check_period(period: str) -> None:
    if not re.fullmatch(r"20\d\d-(0[1-9]|1[0-2])", period, re.ASCII):
        raise Problem(422, "bad_period")
    if fx.month_end(period) >= datetime.now(SINGAPORE).date().isoformat():
        raise Problem(422, "month_not_over")


def upload(db, user: User, period: str, contents: dict, at: Optional[str] = None) -> Report:
    """Create the month, or replace it while it is still open. Nothing is saved if any file has an error."""
    check_period(period)
    report = db.scalar(select(Report).where(Report.period == period).with_for_update())
    if report and report.status not in OPEN:
        raise Problem(409, "locked")

    rows, errors = {}, []
    for name in LAYOUT:
        rows[name], found = read_file(name, contents[name])
        errors += found
    if errors:
        raise Problem(422, "file_errors", errors=errors[:200], total=len(errors))
    try:
        fx_date, rates = fx.month_end_rates(period)
    except fx.RatesUnavailable:
        raise Problem(503, "rates_unavailable")

    notes = {}
    if report:
        notes = {(i.kind, json.dumps(i.data, sort_keys=True)): i.note for i in report.issues}
        for table in (Loan, Deposit, LedgerTotal, FxRate, Issue):
            db.execute(delete(table).where(table.report_id == report.id))
        report.status, report.updated_at, report.fx_date = "draft", at or now(), fx_date
    else:
        report = Report(period=period, status="draft", updated_at=at or now(), fx_date=fx_date)
        db.add(report)
    try:
        db.flush()
    except IntegrityError:  # somebody else created the same month a moment ago
        db.rollback()
        raise Problem(409, "locked")

    for table, name in ((Loan, "loans"), (Deposit, "deposits"), (LedgerTotal, "ledger")):
        db.execute(insert(table), [{**r, "report_id": report.id} for r in rows[name]])
    db.add_all(FxRate(report_id=report.id, currency=c, units_per_sgd=str(r)) for c, r in rates.items())
    for kind, data in checks.run(rows["loans"], rows["deposits"], rows["ledger"]):
        # an explanation is kept if exactly the same issue is still there after a new upload
        db.add(Issue(report_id=report.id, kind=kind, data=data,
                     note=notes.get((kind, json.dumps(data, sort_keys=True)), "")))
    log(db, user, "upload", period, f"{len(rows['loans'])} loans, {len(rows['deposits'])} deposits", at)
    db.commit()
    db.refresh(report)
    return report


def explain(db, user: User, report: Report, issue_id: int, note: str) -> None:
    db.refresh(report, with_for_update=True)  # wait for a submit that is running right now
    if report.status not in OPEN:
        raise Problem(409, "locked")
    issue = db.scalar(select(Issue).where(Issue.id == issue_id, Issue.report_id == report.id))
    if issue is None:
        raise Problem(404, "not_found")
    if issue.note != note.strip():
        issue.note = note.strip()
        log(db, user, "explain", report.period, issue.note)
    db.commit()


def _move(db, report: Report, allowed, seen: int, **values) -> None:
    """Change the status only if nobody else changed the report first."""
    same = (Report.id == report.id, Report.status.in_(allowed), Report.submission == seen)
    done = db.execute(update(Report).where(*same).values(**values))
    if done.rowcount != 1:
        db.rollback()
        raise Problem(409, "status_changed")


def submit(db, user: User, report: Report, at: Optional[str] = None) -> None:
    db.refresh(report, with_for_update=True)
    if any(not i.note for i in report.issues):
        raise Problem(409, "issues_not_explained")
    _move(db, report, OPEN, report.submission, status="submitted", submission=report.submission + 1,
          submitted_by=user.id, decided_by=None, comment=None, updated_at=at or now())
    log(db, user, "submit", report.period, at=at)
    db.commit()
    db.refresh(report)


def decide(db, user: User, report: Report, approve: bool, submission: int, comment: str = "",
           at: Optional[str] = None) -> None:
    """submission says which version the checker had on screen, so nobody approves figures they have not seen."""
    comment = comment.strip()
    if report.submitted_by == user.id:
        raise Problem(403, "own_report")
    if not approve and not comment:
        raise Problem(422, "comment_needed")
    _move(db, report, ("submitted",), submission, status="approved" if approve else "returned", decided_by=user.id,
          comment=comment or None, updated_at=at or now())
    log(db, user, "approve" if approve else "return", report.period, comment, at)
    db.commit()
    db.refresh(report)
