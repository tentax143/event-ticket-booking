"""ORM models. Importing this package registers every table on ``Base.metadata``."""

from app.models.user import Role, User

__all__ = ["Role", "User"]
