"""SQLAlchemy user model and authentication roles."""
from datetime import datetime
from enum import Enum

from pwdlib import PasswordHash
from sqlalchemy import DateTime, Integer, String
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


password_hasher = PasswordHash.recommended()


class Base(DeclarativeBase):
    pass


class Role(str, Enum):
    MANAGER = "manager"
    EMPLOYEE = "employee"


class User(Base):
    __tablename__ = "users"

    _id: Mapped[int] = mapped_column(
        "id", Integer, primary_key=True, autoincrement=True
    )
    _username: Mapped[str] = mapped_column("username", String(100), nullable=False)
    _name: Mapped[str] = mapped_column("name", String(100), nullable=False)
    _lastname: Mapped[str] = mapped_column("lastname", String(100), nullable=False)
    _emp_number: Mapped[str] = mapped_column("emp_number", String(50), nullable=False)
    _email: Mapped[str] = mapped_column(
        "email", String(255), unique=True, nullable=False
    )
    _password_hash: Mapped[str] = mapped_column(
        "password_hash", String(255), nullable=False
    )
    _role_value: Mapped[str] = mapped_column("role", String(20), nullable=False)
    _last_connected_at: Mapped[datetime | None] = mapped_column(
        "last_connected_at", DateTime(timezone=True), nullable=True
    )

    def __init__(self, _username, _name, _lastname, _emp_number, _email, role: Role):
        self._username = _username
        self._name = _name
        self._lastname = _lastname
        self._emp_number = _emp_number
        self._email = _email
        self._password_hash = ""
        self._role = role
        self._last_connected_at = None

    @property
    def _role(self) -> Role:
        return Role(self._role_value)

    @_role.setter
    def _role(self, value: Role | str) -> None:
        self._role_value = value.value if isinstance(value, Role) else value

    def set_password(self, password: str) -> None:
        if not isinstance(password, str) or not password:
            raise ValueError("Password must not be empty.")
        self._password_hash = password_hasher.hash(password)

    def verify_password(self, password: str) -> bool:
        """Verify a plaintext password against this user's stored hash.

        Args:
            password: The plaintext password to verify.

        Returns:
            True when the password matches; otherwise, False.
        """
        return password_hasher.verify(password, self._password_hash)

    def __str__(self) -> str:
        return f"{self._name} {self._lastname} ({self._emp_number})"