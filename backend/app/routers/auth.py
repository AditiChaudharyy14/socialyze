"""
POST /auth/signup and /auth/login both return a JWT the frontend stores
and sends back as `Authorization: Bearer <token>`. get_current_user is
the dependency other routers will add once per-user data scoping lands -
it decodes that header and loads the matching User row.

POST /auth/forgot-password and /auth/reset-password round out the flow for
users who forget their password. This project has no email delivery set
up, so forgot-password can't actually send anything - it logs the reset
token server-side and also returns it directly in the response body so the
frontend can build a working reset link without a mail server. That's a
simplification for this project's scope only: a real deployment must never
return a reset token over the API - it should only ever reach the user via
a channel they control (email/SMS), otherwise anyone who knows an account's
email address could reset its password themselves.
"""
import logging

from fastapi import APIRouter, Depends, HTTPException
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import User
from app.services.auth import (
    create_access_token,
    create_reset_token,
    decode_access_token,
    decode_reset_token,
    hash_password,
    password_fingerprint,
    verify_password,
)

router = APIRouter(prefix="/auth", tags=["auth"])
bearer_scheme = HTTPBearer()
optional_bearer_scheme = HTTPBearer(auto_error=False)
logger = logging.getLogger(__name__)


class AuthRequest(BaseModel):
    email: str
    password: str


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"


class ForgotPasswordRequest(BaseModel):
    email: str


class ForgotPasswordResponse(BaseModel):
    message: str
    # Only populated because this project has no real email delivery - see
    # the module docstring. Never do this in production.
    reset_token: str | None = None


class ResetPasswordRequest(BaseModel):
    token: str
    new_password: str


class MessageResponse(BaseModel):
    message: str


@router.post("/signup", response_model=TokenResponse)
def signup(body: AuthRequest, db: Session = Depends(get_db)):
    existing = db.execute(select(User).where(User.email == body.email)).scalar_one_or_none()
    if existing is not None:
        raise HTTPException(status_code=409, detail="Email already registered")

    user = User(email=body.email, hashed_password=hash_password(body.password))
    db.add(user)
    db.commit()

    return TokenResponse(access_token=create_access_token(user.email))


@router.post("/login", response_model=TokenResponse)
def login(body: AuthRequest, db: Session = Depends(get_db)):
    user = db.execute(select(User).where(User.email == body.email)).scalar_one_or_none()
    if user is None or not verify_password(body.password, user.hashed_password):
        raise HTTPException(status_code=401, detail="Incorrect email or password")

    return TokenResponse(access_token=create_access_token(user.email))


@router.post("/forgot-password", response_model=ForgotPasswordResponse)
def forgot_password(body: ForgotPasswordRequest, db: Session = Depends(get_db)):
    user = db.execute(select(User).where(User.email == body.email)).scalar_one_or_none()

    # Same message whether or not the email is registered, so this endpoint
    # can't be used to enumerate accounts.
    message = "If that email is registered, a password reset link has been sent."
    if user is None:
        return ForgotPasswordResponse(message=message)

    token = create_reset_token(user.email, user.hashed_password)
    logger.info("Password reset requested for %s - reset token: %s", user.email, token)

    return ForgotPasswordResponse(message=message, reset_token=token)


@router.post("/reset-password", response_model=MessageResponse)
def reset_password(body: ResetPasswordRequest, db: Session = Depends(get_db)):
    payload = decode_reset_token(body.token)
    email = payload.get("sub") if payload else None
    user = db.execute(select(User).where(User.email == email)).scalar_one_or_none() if email else None

    # The `pwf` check is what makes a token single-use: it was computed from
    # the password hash at the moment the token was issued, so it no longer
    # matches once this endpoint updates that hash - even on a valid, unexpired token.
    if user is None or payload.get("pwf") != password_fingerprint(user.hashed_password):
        raise HTTPException(status_code=400, detail="Invalid or expired reset token")

    user.hashed_password = hash_password(body.new_password)
    db.commit()

    return MessageResponse(message="Password updated successfully")


def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(bearer_scheme),
    db: Session = Depends(get_db),
) -> User:
    email = decode_access_token(credentials.credentials)
    if email is None:
        raise HTTPException(status_code=401, detail="Invalid or expired token")

    user = db.execute(select(User).where(User.email == email)).scalar_one_or_none()
    if user is None:
        raise HTTPException(status_code=401, detail="User no longer exists")

    return user


def get_current_user_optional(
    credentials: HTTPAuthorizationCredentials | None = Depends(optional_bearer_scheme),
    db: Session = Depends(get_db),
) -> User | None:
    """
    Same as get_current_user but never raises - returns None when no
    Authorization header is present or it doesn't resolve to a real user.
    Used by routes that should personalize for a logged-in user (e.g. use
    their connected Instagram token) but still need to work when called
    without auth, like the /instagram test routes.
    """
    if credentials is None:
        return None
    email = decode_access_token(credentials.credentials)
    if email is None:
        return None
    return db.execute(select(User).where(User.email == email)).scalar_one_or_none()
