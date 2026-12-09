"""Declarative base shared by order database models."""

from sqlalchemy.orm import DeclarativeBase


class Base(DeclarativeBase):
    """Base for order service database models."""

    pass
