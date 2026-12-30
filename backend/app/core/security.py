import hashlib
import secrets
import time

import bcrypt
from fastapi import Depends, HTTPException, Request, Response
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.models.auth import Grant
from app.models.user import User

COOKIE = "__Host-fradec"


def hash_password(password: str) -> str:
    return bcrypt.hashpw(password.encode(), bcrypt.gensalt()).decode()


DUMMY = hash_password(secrets.token_urlsafe())


def verify_password(password: str, stored: str) -> bool:
    valid = "\x00" not in password and len(password.encode()) <= 72
    return bcrypt.checkpw(password.encode() if valid else b"", (stored if stored != "!" else DUMMY).encode()) and valid


def digest(raw: str) -> str:
    return hashlib.sha256(raw.encode()).hexdigest()


def issue(db, purpose, seconds, **fields):
    raw = secrets.token_urlsafe(32)
    now = int(time.time())
    db.query(Grant).filter(Grant.expires <= now).delete(synchronize_session=False)
    db.add(Grant(digest=digest(raw), purpose=purpose, expires=now + seconds, **fields))
    return raw


def consume(db, purpose, raw):
    match = db.query(Grant).filter(Grant.digest == digest(raw), Grant.purpose == purpose,
                                   Grant.expires > int(time.time()))
    grant = match.first()
    if not grant or match.delete(synchronize_session=False) != 1:
        raise HTTPException(400, "This link has expired or was already used. Request a new one.")
    return grant


def revoke(request, db):
    db.query(Grant).filter_by(digest=digest(request.cookies.get(COOKIE, "")), purpose="session").delete()


def sign_in(request: Request, response: Response, db, user, remember=False):
    revoke(request, db)
    ttl = 30 * 86400 if remember else 12 * 3600
    raw = issue(db, "session", ttl, user_id=user.id)
    db.commit()
    response.set_cookie(COOKIE, raw, max_age=ttl if remember else None,
                        httponly=True, secure=True, samesite="lax")


def get_optional_user(request: Request, db: Session = Depends(get_db)):
    raw = request.cookies.get(COOKIE)
    if not raw:
        if request.headers.get("authorization"):
            raise HTTPException(401, "Please sign in again.")
        return None
    return db.query(User).join(Grant, Grant.user_id == User.id).filter(
        Grant.digest == digest(raw), Grant.purpose == "session",
        Grant.expires > int(time.time()), User.is_active.is_(True)).first()


def get_current_user(request: Request, user=Depends(get_optional_user)) -> User:
    expected = request.headers.get("x-fradec-account")
    if not user or (expected is not None and expected != str(user.id)):
        raise HTTPException(401, "Your session changed. Please sign in again.")
    return user


def get_scan_user(request: Request, user=Depends(get_optional_user)):
    # The standalone browser extension scans without an account. A signed-in
    # website request must never silently become an anonymous scan.
    if COOKIE in request.cookies or "x-fradec-account" in request.headers:
        return get_current_user(request, user)
    return user

