"""
bruno

This module defines the base user type and role-specific user types used by
Barflow authentication. Passwords are hashed when a user is created and can
be verified without exposing the plaintext password.
"""

from pwdlib import PasswordHash
from enum import Enum

password_hasher = PasswordHash.recommended()

class Role(str,Enum):
    MANAGER = "manager"
    EMPLOYEE = "employee"

class User:
    """Represent a Barflow user with securely hashed credentials.

    Args:
        name: The user's first name.
        lastName: The user's last name.
        password: The plaintext password used to create the password hash.
        empNumber: The user's employee number.
        email: The user's email address.
        last_connected_at: The user's previous connection timestamp, or None.

    Raises:
        ValueError: If password is not a non-empty string.
    """

    def __init__(self, _username, _name, _lastname, _emp_number, _email):
        self._id = None
        self._username = _username
        self._name = _name
        self._lastname = _lastname
        self._emp_number = _emp_number
        self._email = _email
        self._password_hash = ""
        self._role = None
        self._last_connected_at = None

    def set_password(self, password):
        if not isinstance(password, str) or not password:
            raise ValueError("Password must not be empty.")
        self._password_hash = password_hasher.hash(password)

    def verify_password(self, password):
        """Verify a plaintext password against this user's stored hash.

        Args:
            password: The plaintext password to verify.

        Returns:
            True when the password matches; otherwise, False.
        """
        return password_hasher.verify(password, self._password_hash)

    def __str__(self):
        """Return a readable summary of the user."""
        return f"{self._name} {self._lastname} ({self._emp_number})"

class Manager(User):
    def __init__(self, _username, _name, _lastname, _emp_number, _email):
        super().__init__(_username, _name, _lastname, _emp_number, _email)
        self._role = Role.MANAGER


class Employee(User):
    def __init__(self, _username, _name, _lastname, _emp_number, _email):
        super().__init__(_username, _name, _lastname, _emp_number, _email)
        self._role = Role.EMPLOYEE