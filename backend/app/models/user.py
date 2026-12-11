"""User accounts."""

from enum import StrEnum

from sqlalchemy import String
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


class Role(StrEnum):
    """What a user may do: admins also manage events (stored as the plain string value)."""

    USER = "user"
    ADMIN = "admin"


class User(Base):
    """A registered person. Role is ``user`` unless provisioned as ``admin`` by the seed command."""

    __tablename__ = "users"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(100))
    email: Mapped[str] = mapped_column(String(320), unique=True)
    password_hash: Mapped[str] = mapped_column(String(255))
    role: Mapped[str] = mapped_column(String(16), default=Role.USER)
