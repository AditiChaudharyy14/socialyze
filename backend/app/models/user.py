"""
One row per registered account. Passwords are never stored directly -
only the bcrypt hash produced by app.services.auth.hash_password - so a
database leak alone can't expose usable credentials.
"""
from datetime import datetime, timezone

from sqlalchemy import DateTime, Integer, String
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base


class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    email: Mapped[str] = mapped_column(String, unique=True, index=True)
    hashed_password: Mapped[str] = mapped_column(String)
    created_at: Mapped[datetime] = mapped_column(
        DateTime, default=lambda: datetime.now(timezone.utc)
    )

    # Set once this user completes /connect/instagram - a long-lived Graph
    # API token scoped to their own Business/Creator account. Nullable
    # because most users haven't connected yet (or ever, if the app falls
    # back to the shared IG_ACCESS_TOKEN in .env - see app.services.instagram_client).
    ig_user_id: Mapped[str | None] = mapped_column(String, nullable=True, default=None)
    ig_username: Mapped[str | None] = mapped_column(String, nullable=True, default=None)
    ig_access_token: Mapped[str | None] = mapped_column(String, nullable=True, default=None)
