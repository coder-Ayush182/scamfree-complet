import httpx
from authlib.integrations.starlette_client import OAuth
from authlib.integrations.base_client.errors import OAuthError
from authlib.oauth2.rfc6749.errors import OAuth2Error
from fastapi import HTTPException
from joserfc.errors import JoseError
from pydantic import EmailStr, TypeAdapter
from sqlalchemy import func

from app.core.config import settings as cfg
from app.core.security import get_optional_user
from app.models.auth import GoogleIdentity
from app.models.user import GooglePhoto, User
from urllib.parse import urlsplit

GoogleError = (OAuthError, OAuth2Error, JoseError, httpx.HTTPError)
google = OAuth().register(
    "google", client_id=cfg.GOOGLE_CLIENT_ID, client_secret=cfg.GOOGLE_CLIENT_SECRET.get_secret_value(),
    server_metadata_url="https://accounts.google.com/.well-known/openid-configuration",
    client_kwargs={"scope": "openid email profile", "code_challenge_method": "S256"},
)


def resolve_google(db, claims, link_id, request):
    email = TypeAdapter(EmailStr).validate_python(claims["email"]).lower()
    subject = claims["sub"]
    if not isinstance(subject, str) or not 0 < len(subject) <= 255:
        raise ValueError()
    identity = db.get(GoogleIdentity, subject)
    if link_id:
        user = get_optional_user(request, db)
        if not user or user.id != link_id or user.email.lower() != email:
            raise HTTPException(403)
        if identity and identity.user_id != user.id:
            raise HTTPException(403)
    elif identity:
        user = db.get(User, identity.user_id)
        if not user or not user.is_active:
            raise HTTPException(403)
    else:
        if db.query(User).filter(func.lower(User.email) == email).first():
            return None
        user = User(email=email, full_name=str(claims.get("name") or "")[:100], password_hash="!")
        db.add(user)
        db.flush()
    if not identity:
        db.add(GoogleIdentity(subject=subject, user_id=user.id))
    # Only accept pictures from the verified Google ID token.
    picture = claims.get("picture")
    if isinstance(picture, str) and len(picture) <= 2048:
        try:
            url = urlsplit(picture)
            if (url.scheme == "https" and url.netloc.endswith(".googleusercontent.com")
                    and not url.username and not url.password and "\\" not in url.netloc):
                if user.photo:
                    user.photo.url = picture
                else:
                    user.photo = GooglePhoto(url=picture)
        except ValueError:
            pass
    elif picture is None:
        user.photo = None
    return user

