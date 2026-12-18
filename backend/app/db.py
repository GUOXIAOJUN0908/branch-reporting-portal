"""Database tables. SQLite by default; set DATABASE_URL to use PostgreSQL.

Money is stored as whole cents, so totals are exact.
"""
import os
from datetime import datetime, timezone
from pathlib import Path
from typing import Optional

from sqlalchemy import JSON, BigInteger, ForeignKey, String, Text, UniqueConstraint, create_engine, event
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship, sessionmaker

ROOT = Path(__file__).resolve().parents[2]
DATABASE_URL = os.environ.get("DATABASE_URL", f"sqlite:///{ROOT / 'data' / 'portal.db'}")


def make_engine(url: str = DATABASE_URL):
    engine = create_engine(url, connect_args={"check_same_thread": False} if url.startswith("sqlite") else {})
    if url.startswith("sqlite"):
        # SQLite ignores foreign keys unless each connection asks for them
        event.listen(engine, "connect", lambda conn, _: conn.execute("PRAGMA foreign_keys = ON"))
    return engine


engine = make_engine()
SessionLocal = sessionmaker(engine, expire_on_commit=False)


def now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


class Base(DeclarativeBase):
    pass


class User(Base):
    __tablename__ = "users"
    id: Mapped[int] = mapped_column(primary_key=True)
    username: Mapped[str] = mapped_column(String(40), unique=True)
    name: Mapped[str] = mapped_column(String(80))
    role: Mapped[str] = mapped_column(String(10))  # maker, checker or viewer
    password_hash: Mapped[str] = mapped_column(String(200))


class LoginSession(Base):
    __tablename__ = "login_sessions"
    token_hash: Mapped[str] = mapped_column(String(64), primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"))
    expires_at: Mapped[str] = mapped_column(String(32))


class Report(Base):
    """One month. Status goes draft -> submitted -> approved, or back to the maker as returned."""
    __tablename__ = "reports"
    id: Mapped[int] = mapped_column(primary_key=True)
    period: Mapped[str] = mapped_column(String(7), unique=True)  # 2026-11
    status: Mapped[str] = mapped_column(String(10), index=True)
    submission: Mapped[int] = mapped_column(default=0)  # goes up with each submit, see workflow.decide
    comment: Mapped[Optional[str]] = mapped_column(Text)
    submitted_by: Mapped[Optional[int]] = mapped_column(ForeignKey("users.id"))
    decided_by: Mapped[Optional[int]] = mapped_column(ForeignKey("users.id"))
    updated_at: Mapped[str] = mapped_column(String(32))
    fx_date: Mapped[str] = mapped_column(String(10))

    loans: Mapped[list["Loan"]] = relationship(cascade="all, delete-orphan")
    deposits: Mapped[list["Deposit"]] = relationship(cascade="all, delete-orphan")
    ledger: Mapped[list["LedgerTotal"]] = relationship(cascade="all, delete-orphan")
    rates: Mapped[list["FxRate"]] = relationship(cascade="all, delete-orphan")
    issues: Mapped[list["Issue"]] = relationship(cascade="all, delete-orphan", order_by="Issue.id")


class Loan(Base):
    __tablename__ = "loans"
    __table_args__ = (UniqueConstraint("report_id", "loan_id"),)
    id: Mapped[int] = mapped_column(primary_key=True)
    report_id: Mapped[int] = mapped_column(ForeignKey("reports.id"), index=True)
    loan_id: Mapped[str] = mapped_column(String(20))
    customer: Mapped[str] = mapped_column(String(120))
    industry: Mapped[str] = mapped_column(String(40))
    currency: Mapped[str] = mapped_column(String(3))
    balance_cents: Mapped[int] = mapped_column(BigInteger)
    days_past_due: Mapped[int]
    grade: Mapped[str] = mapped_column(String(20))


class Deposit(Base):
    __tablename__ = "deposits"
    __table_args__ = (UniqueConstraint("report_id", "account_id"),)
    id: Mapped[int] = mapped_column(primary_key=True)
    report_id: Mapped[int] = mapped_column(ForeignKey("reports.id"), index=True)
    account_id: Mapped[str] = mapped_column(String(20))
    customer: Mapped[str] = mapped_column(String(120))
    type: Mapped[str] = mapped_column(String(20))
    currency: Mapped[str] = mapped_column(String(3))
    balance_cents: Mapped[int] = mapped_column(BigInteger)


class LedgerTotal(Base):
    """What the general ledger says each total should be."""
    __tablename__ = "ledger_totals"
    __table_args__ = (UniqueConstraint("report_id", "item", "currency"),)
    id: Mapped[int] = mapped_column(primary_key=True)
    report_id: Mapped[int] = mapped_column(ForeignKey("reports.id"), index=True)
    item: Mapped[str] = mapped_column(String(10))  # loans or deposits
    currency: Mapped[str] = mapped_column(String(3))
    balance_cents: Mapped[int] = mapped_column(BigInteger)


class FxRate(Base):
    """Month-end rate, kept with the report so that an approved figure never changes."""
    __tablename__ = "fx_rates"
    __table_args__ = (UniqueConstraint("report_id", "currency"),)
    id: Mapped[int] = mapped_column(primary_key=True)
    report_id: Mapped[int] = mapped_column(ForeignKey("reports.id"), index=True)
    currency: Mapped[str] = mapped_column(String(3))
    units_per_sgd: Mapped[str] = mapped_column(String(20))  # text, read back as an exact Decimal


class Issue(Base):
    """A check that failed. The maker has to explain each one before submitting."""
    __tablename__ = "issues"
    id: Mapped[int] = mapped_column(primary_key=True)
    report_id: Mapped[int] = mapped_column(ForeignKey("reports.id"), index=True)
    kind: Mapped[str] = mapped_column(String(20))  # ledger_break or grade_mismatch
    data: Mapped[dict] = mapped_column(JSON)
    note: Mapped[str] = mapped_column(Text, default="")


class AuditLog(Base):
    __tablename__ = "audit_log"
    id: Mapped[int] = mapped_column(primary_key=True)
    at: Mapped[str] = mapped_column(String(32))
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"))
    action: Mapped[str] = mapped_column(String(20))
    period: Mapped[str] = mapped_column(String(7))
    detail: Mapped[str] = mapped_column(Text, default="")
