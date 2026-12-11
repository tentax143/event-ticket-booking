"""The require_admin dependency on its own (PLAN §6.1): no HTTP, no database."""

import pytest

from app.api.deps import require_admin
from app.models import Role, User
from app.services.errors import AdminRequiredError


def make_user(role: Role) -> User:
    """An in-memory user with ``role``; require_admin only looks at the role."""
    return User(id=1, name="Someone", email="someone@example.com", password_hash="-", role=role)


def test_require_admin_returns_an_admin_unchanged() -> None:
    """ROLE-01: an admin passes the guard and the route receives that same user."""
    admin = make_user(Role.ADMIN)

    assert require_admin(admin) is admin


def test_require_admin_refuses_a_normal_user() -> None:
    """ROLE-01: a normal user is refused with ADMIN_REQUIRED."""
    with pytest.raises(AdminRequiredError) as refused:
        require_admin(make_user(Role.USER))

    assert refused.value.code == "ADMIN_REQUIRED"
