"""
Password hashing (passlib/bcrypt) and JWT creation/verification
(python-jose) for the /auth routes. Kept separate from app.routers.auth
so the crypto logic is testable without spinning up FastAPI.
"""
import hashlib
from datetime import datetime, timedelta, timezone

from jose import JWTError, jwt
from passlib.context import CryptContext

from app.config import (
    ACCESS_TOKEN_EXPIRE_MINUTES,
    JWT_ALGORITHM,
    JWT_SECRET,
    PASSWORD_RESET_TOKEN_EXPIRE_MINUTES,
)

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")


def hash_password(password: str) -> str:
    return pwd_context.hash(password)


def verify_password(plain_password: str, hashed_password: str) -> bool:
    return pwd_context.verify(plain_password, hashed_password)


def create_access_token(subject: str) -> str:
    """subject is the user's email - it ends up as the JWT's `sub` claim."""
    expire = datetime.now(timezone.utc) + timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    payload = {"sub": subject, "exp": expire}
    return jwt.encode(payload, JWT_SECRET, algorithm=JWT_ALGORITHM)


def decode_access_token(token: str) -> str | None:
    """Returns the subject (email) if token is valid and unexpired, else None."""
    try:
        payload = jwt.decode(token, JWT_SECRET, algorithms=[JWT_ALGORITHM])
    except JWTError:
        return None
    return payload.get("sub")


def password_fingerprint(hashed_password: str) -> str:
    """
    A short, non-reversible fingerprint of a user's current password hash, embedded
    in reset tokens (see create_reset_token) so that resetting the password makes
    every reset token issued against the old password stop matching - including
    the one just used - without needing a "used tokens" table to track that.
    """
    return hashlib.sha256(hashed_password.encode()).hexdigest()[:16]


def create_reset_token(email: str, hashed_password: str) -> str:
    """
    A short-lived, purpose-scoped JWT for /auth/forgot-password + /auth/reset-password -
    the same pattern app.routers.connect uses for its OAuth state token. Being
    self-contained (email + expiry signed into the token itself) means there's no
    "pending reset" row to store or clean up in the database.
    """
    expire = datetime.now(timezone.utc) + timedelta(minutes=PASSWORD_RESET_TOKEN_EXPIRE_MINUTES)
    payload = {
        "sub": email,
        "purpose": "password_reset",
        "pwf": password_fingerprint(hashed_password),
        "exp": expire,
    }
    return jwt.encode(payload, JWT_SECRET, algorithm=JWT_ALGORITHM)


def decode_reset_token(token: str) -> dict | None:
    """
    Returns the token's payload if it's validly signed, unexpired, and scoped to
    password_reset, else None. Callers still need to check the `pwf` claim (via
    password_fingerprint) against the target user's *current* hashed_password
    before trusting `sub` - that's what makes the token single-use.
    """
    try:
        payload = jwt.decode(token, JWT_SECRET, algorithms=[JWT_ALGORITHM])
    except JWTError:
        return None
    if payload.get("purpose") != "password_reset":
        return None
    return payload
