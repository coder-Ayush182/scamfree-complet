from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, Request, Response
from fastapi.responses import RedirectResponse
from limits import parse
from limits.storage import MemoryStorage
from limits.strategies import MovingWindowRateLimiter
from pydantic import BaseModel, EmailStr, Field
from sqlalchemy import func
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.config import settings as cfg
from app.core.database import get_db
from app.core.security import (COOKIE, DUMMY, consume, get_current_user, get_optional_user, hash_password,
                               issue, revoke, sign_in, verify_password)
from app.models.auth import Grant
from app.models.user import User
from app.schemas.schemas import NewPassword, UserCreate, UserOut
from app.services.mail import send_link
from app.services.google import google, GoogleError, resolve_google
from app.models.auth import GoogleIdentity

router = APIRouter()
limiter = MovingWindowRateLimiter(MemoryStorage())


def limit(request, action, email=None):
    ip = request.client.host if request.client else "unknown"
    if not limiter.hit(parse("30/minute"), action, ip) or (
        email and not limiter.hit(parse("6/10 minutes"), action, email.lower())
    ):
        raise HTTPException(429, "Too many attempts. Please wait before trying again.")


def find_user(db, email):
    matches = db.query(User).filter(func.lower(User.email) == email.lower()).limit(2).all()
    if len(matches) > 1:
        raise HTTPException(409, "Contact support to resolve this account.")
    return matches[0] if matches else None


class Address(BaseModel):
    email: EmailStr


class Login(Address):
    password: str = Field(max_length=1024)
    remember: bool = False


class Link(BaseModel):
    token: str = Field(min_length=32, max_length=128)


class Reset(NewPassword, Link):
    pass


def require_mail():
    if not cfg.SMTP_HOST or not cfg.SMTP_FROM:
        raise HTTPException(503, "Email delivery is not configured. Contact the site administrator.")


@router.post("/register")
def register(data: UserCreate, request: Request, tasks: BackgroundTasks, db: Session = Depends(get_db)):
    limit(request, "register", data.email)
    require_mail()
    email = data.email.lower()
    password = hash_password(data.password)
    if not find_user(db, email):
        token = issue(db, "verify", 3600, email=email, name=data.full_name.strip(), pending_hash=password)
        db.commit()
        tasks.add_task(send_link, email, "verify", token)
    return {"message": "Check your inbox. If this address is available, use the link within 60 minutes to verify your email and open your dashboard."}


@router.post("/verify", response_model=UserOut)
def verify(data: Link, request: Request, response: Response, db: Session = Depends(get_db)):
    limit(request, "verify")
    if get_optional_user(request, db):
        raise HTTPException(409, "You’re already signed in. Sign out before verifying a different account.")
    grant = consume(db, "verify", data.token)
    if find_user(db, grant.email):
        raise HTTPException(400, "Invalid verification link.")
    user = User(email=grant.email, full_name=grant.name, password_hash=grant.pending_hash)
    try:
        db.add(user)
        db.flush()
        db.query(Grant).filter_by(email=grant.email, purpose="verify").delete()
        # Commit verification, account creation and the first session together.
        sign_in(request, response, db, user)
    except IntegrityError:
        db.rollback()
        raise HTTPException(400, "Invalid verification link.")
    return user


@router.post("/token", response_model=UserOut)
def login(data: Login, request: Request, response: Response, db: Session = Depends(get_db)):
    limit(request, "login", data.email)
    user = find_user(db, data.email)
    correct = verify_password(data.password, user.password_hash if user else DUMMY)
    if not correct or not user or not user.is_active:
        raise HTTPException(401, "Incorrect email or password.")
    sign_in(request, response, db, user, data.remember)
    return user


@router.post("/forgot")
def forgot(data: Address, request: Request, tasks: BackgroundTasks, db: Session = Depends(get_db)):
    limit(request, "forgot", data.email)
    require_mail()
    user = find_user(db, data.email)
    if user and user.is_active and user.password_hash != "!":
        token = issue(db, "reset", 1200, user_id=user.id)
        db.commit()
        tasks.add_task(send_link, user.email, "reset", token)
    return {"message": "If a password account matches, a reset link will arrive by email."}


@router.post("/reset")
def reset(data: Reset, request: Request, db: Session = Depends(get_db)):
    limit(request, "reset")
    grant = consume(db, "reset", data.token)
    user = db.get(User, grant.user_id)
    if not user or not user.is_active:
        raise HTTPException(400, "Invalid reset link.")
    user.password_hash = hash_password(data.password)
    db.query(Grant).filter_by(user_id=user.id).delete()
    db.commit()
    return {"message": "Password changed. Sign in with your new password."}


@router.get("/session", response_model=UserOut | None)
def session(user: User | None = Depends(get_optional_user)):
    """An anonymous visitor is a normal result when the app starts."""
    return user


@router.get("/me", response_model=UserOut)
def me(user: User = Depends(get_current_user)):
    return user


@router.post("/logout")
def logout(request: Request, response: Response, db: Session = Depends(get_db)):
    revoke(request, db)
    db.commit()
    request.session.clear()
    response.delete_cookie(COOKIE, secure=True, httponly=True, samesite="lax")
    return {"ok": True}


class GoogleStart(BaseModel):
    link: bool = False
    password: str = Field(default="", max_length=1024)
    remember: bool = False


@router.post("/google")
async def start(data: GoogleStart, request: Request, db: Session = Depends(get_db)):
    limit(request, "google")
    if not cfg.GOOGLE_CLIENT_ID or not cfg.GOOGLE_CLIENT_SECRET.get_secret_value():
        raise HTTPException(503, "Google sign-in is not configured yet.")
    user_id = None
    if data.link:
        user = get_current_user(request, get_optional_user(request, db))
        limit(request, "link", user.email)
        if not verify_password(data.password, user.password_hash):
            raise HTTPException(401, "Check your password and try again.")
        user_id = user.id
    request.session.clear()
    state = issue(db, "oauth", 600, user_id=user_id)
    db.commit()
    request.session["remember"] = data.remember
    try:
        redirect = await google.authorize_redirect(request, cfg.APP_ORIGIN + "/api/auth/google/callback",
                                                   state=state, prompt="select_account")
    except GoogleError:
        raise HTTPException(503, "Google is unavailable. Try again later.")
    return {"url": redirect.headers["location"]}


@router.get("/google/callback")
async def callback(request: Request, db: Session = Depends(get_db)):
    state = request.query_params.get("state")
    # A stale tab must not consume a different browser's grant or clear a newer flow.
    if not state or not await google.framework.get_state_data(request.session, state):
        return RedirectResponse("/login?error=expired", 303)
    destination = "/login"

    def failure(reason="google"):
        return RedirectResponse(f"{destination}?error={reason}", 303)

    try:
        grant = consume(db, "oauth", state)
        link_id = grant.user_id
        if link_id:
            destination = "/account"
        db.commit()
        if request.query_params.get("error") == "access_denied":
            return failure("cancelled")
        token = await google.authorize_access_token(request)
        claims = token.get("userinfo")
        if not token.get("id_token") or not claims or claims.get("email_verified") is not True:
            return failure()
        user = resolve_google(db, claims, link_id, request)
        if not user:
            return RedirectResponse("/login?error=link", 303)
        response = RedirectResponse("/account" if link_id else "/", 303)
        sign_in(request, response, db, user, request.session.get("remember", False))
        return response
    except HTTPException as exc:
        db.rollback()
        return failure("mismatch" if exc.status_code == 403 else "expired")
    except GoogleError + (IntegrityError, ValueError, KeyError, TypeError) as exc:
        db.rollback()
        if getattr(exc, "error", None) == "invalid_client":
            return failure("configuration")
        return failure()
    finally:
        request.session.clear()



@router.get("/account")
def account(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return {"linked": db.query(GoogleIdentity).filter_by(user_id=user.id).first() is not None}
