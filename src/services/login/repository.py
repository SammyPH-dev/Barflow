"""
Repository implementations for login users.
"""

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from src.services.login.models import Role, User


class SqlAlchemyDatabase:
    """Persist and query users using the request's SQLAlchemy session."""

    def __init__(self, session: Session):
        self.session = session

    def add_user(self, user: User) -> None:
        self.session.add(user)
        self.session.commit()
        self.session.refresh(user)

    def get_by_email(self, email: str) -> User | None:
        statement = select(User).where(
            func.lower(User._email) == email.strip().casefold()
        )
        return self.session.scalar(statement)

    def get_by_id(self, user_id: int) -> User | None:
        return self.session.get(User, user_id)

    def save(self, user: User) -> None:
        self.session.add(user)
        self.session.commit()

    def get_recent_users(self, limit: int) -> list[User]:
        if limit < 0:
            raise ValueError("Limit must not be negative.")

        statement = (
            select(User)
            .where(User._last_connected_at.is_not(None))
            .order_by(User._last_connected_at.desc())
            .limit(limit)
        )
        return list(self.session.scalars(statement))


class MockDatabase:
    """Store and retrieve users in memory using email addresses as keys."""

    def __init__(self):
        self._users = {}
        self._next_id = 1  # like the AUTO_INCREMENT of a real table

    def add_user(self, user):
        email = user._email.casefold()
        if email in self._users:
            raise ValueError(f"A user with email {user._email} already exists.")
        user._id = self._next_id
        self._next_id += 1
        self._users[email] = user

    def get_by_email(self, email):
        return self._users.get(email.casefold())

    def get_by_id(self, user_id):
        for user in self._users.values():
            if user._id == user_id:
                return user
        return None

    def save(self, user):
        self._users[user._email.casefold()] = user

    def get_recent_users(self, limit):
        if limit < 0:
            raise ValueError("Limit must not be negative.")

        users_with_login = []
        for user in self._users.values():
            if user._last_connected_at is not None:
                users_with_login.append(user)

        return sorted(
            users_with_login,
            key=lambda user: user._last_connected_at,
            reverse=True,
        )[:limit]


def create_user(role, username, name, lastname, password, emp_number, email):
    user = User(
        _username=username,
        _name=name,
        _lastname=lastname,
        _emp_number=emp_number,
        _email=email,
        role=role,
    )
    user.set_password(password)
    return user


mock_database = MockDatabase()

mock_database.add_user(
    create_user(
        Role.MANAGER, "Sam P.-H.", "Sammy", "Panthaleon-Hernandez",
        "1234", "MGR001", "sammy@barflow.com",
    )
)
mock_database.add_user(
    create_user(
        Role.EMPLOYEE, "Bruno M.", "Bruno", "Mcnicoll",
        "1234", "EMP001", "bruno@barflow.com",
    )
)
mock_database.add_user(
    create_user(
        Role.EMPLOYEE, "Zac B.-C.", "Zacchary", "Bedard-Chenier",
        "1234", "EMP002", "Zacchary@barflow.com",
    )
)
mock_database.add_user(
    create_user(
        Role.EMPLOYEE, "Jason B.", "Jason", "Bussiere",
        "1234", "EMP003", "jason@barflow.com",
    )
)