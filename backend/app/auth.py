"""Passwords, login sessions and roles.

The browser only holds a random token in a cookie that JavaScript cannot read. The database holds a hash of that token.
"""
import hashlib
import hmac
import os
import secrets
from datetime import datetime, timedelta, timezone

from fastapi import Cookie, Depends, HTTPException
from sqlalchemy import delete

from .db import LoginSession, SessionLocal, User, now

COOKIE = "portal_session"
HOURS = 8
ITERATIONS = int(os.environ.get("PASSWORD_ITERATIONS", "600000"))


def hash_password(password: str, iterations: int = ITERATIONS) -> str:
    salt = secrets.token_hex(16)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode(), bytes.fromhex(salt), iterations).hex()
    return f"{iterations}${salt}${digest}"


def password_matches(password: str, stored: str) -> bool:
    iterations, salt, digest = stored.split("$")
    given = hashlib.pbkdf2_hmac("sha256", password.encode(), bytes.fromhex(salt), int(iterations)).hex()
    return hmac.compare_digest(given, digest)


def _hash(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()


def start_session(db, user: User) -> str:
    token = secrets.token_urlsafe(32)
    expires = datetime.now(timezone.utc) + timedelta(hours=HOURS)
    db.execute(delete(LoginSession).where(LoginSession.expires_at < now()))
    db.add(LoginSession(token_hash=_hash(token), user_id=user.id, expires_at=expires.isoformat(timespec="seconds")))
    return token


def end_session(db, token: str) -> None:
    db.execute(delete(LoginSession).where(LoginSession.token_hash == _hash(token)))


def get_db():
    with SessionLocal() as db:
        yield db


def current_user(portal_session: str = Cookie(default=""), db=Depends(get_db)) -> User:
    session = db.get(LoginSession, _hash(portal_session)) if portal_session else None
    if session is None or session.expires_at < now():
        raise HTTPException(401, {"code": "not_signed_in"})
    return db.get(User, session.user_id)


def require(*roles):
    def check(user: User = Depends(current_user)) -> User:
        if user.role not in roles:
            raise HTTPException(403, {"code": "not_allowed"})
        return user
    return check
