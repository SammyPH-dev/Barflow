from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer


# Tell Swagger that these endpoints use bearer authentication.
bearer_scheme = HTTPBearer(auto_error=False)


def get_authorization(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
) -> str:
    """Read the bearer token and prepare its header for forwarding."""

    if credentials is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="A bearer token is required.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    return f"Bearer {credentials.credentials}"