"""
bruno

FastAPI routes and authentication dependencies for the login service."""

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from jwt import InvalidTokenError
from sqlalchemy.orm import Session

from src.services.login.db_connection import get_db
from .repository import SqlAlchemyDatabase
from .schemas import (
    CurrentUserResponse,
    LoginRequest,
    LoginResponse,
    RecentUsersResponse,
)
from .security import create_access_token, decode_access_token
from .service import InvalidCredentials, get_recent_users, login


router = APIRouter(prefix="/api/v1/login", tags=["login"])
bearer_scheme = HTTPBearer(auto_error=False)


def get_database(session: Session = Depends(get_db)) -> SqlAlchemyDatabase:
    return SqlAlchemyDatabase(session)


def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(bearer_scheme),
    database: SqlAlchemyDatabase = Depends(get_database),
):
    """Resolve and validate the current user from a bearer access token.

    Args:
        credentials: Bearer credentials extracted from the request.

    Returns:
        The authenticated user instance.

    Raises:
        HTTPException: 401 if credentials are missing or the token/user is invalid.
    """
    if credentials is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Bearer token required.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    try:
        payload = decode_access_token(credentials.credentials)
    except InvalidTokenError as error:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired token.",
            headers={"WWW-Authenticate": "Bearer"},
        ) from error

    user_id = payload.get("sub")
    user = None
    if isinstance(user_id, str) and user_id.isdigit():
        user = database.get_by_id(int(user_id))
    if user is None or payload.get("role") != user._role.value:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired token.",
            headers={"WWW-Authenticate": "Bearer"},
        )
    return user


@router.post("", response_model=LoginResponse)
def login_route(
    request: LoginRequest,
    database: SqlAlchemyDatabase = Depends(get_database),
    db: Session=Depends(get_db)
):
    """Authenticate credentials and return an access token.

    Args:
        request: Email and password credentials supplied by the client.

    Returns:
        A LoginResponse containing user details and an access token.

    Raises:
        HTTPException: 401 if the credentials are invalid.
    """
    try:
        user = login(request.email, request.password, database)
    except InvalidCredentials as error:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Email or password is incorrect.",
        ) from error

    return LoginResponse(
        authenticated=True,
        id=user._id,
        email=user._email,
        username=user._username,
        name=f"{user._name} {user._lastname}",
        role=user._role.value,
        access_token=create_access_token(user),
    )


@router.get("/recent-users", response_model=RecentUsersResponse)
def recent_users_route(database: SqlAlchemyDatabase = Depends(get_database)):
    """Return the users with the most recent successful logins.

    Returns:
        A RecentUsersResponse containing up to four recent users.
    """
    return get_recent_users(database)


@router.get("/me", response_model=CurrentUserResponse)
def current_user_route(user=Depends(get_current_user)):
    """Return public profile information for the current authenticated user.

    Args:
        user: The authenticated user resolved by get_current_user.

    Returns:
        A CurrentUserResponse containing id, email, name, and role.
    """
    return CurrentUserResponse(
        id=user._id,
        email=user._email,
        name=f"{user._name} {user._lastname}",
        role=user._role.value,
    )