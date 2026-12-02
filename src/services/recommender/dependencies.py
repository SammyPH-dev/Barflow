from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer


# Enable Swagger's Authorize button for endpoints using this dependency.
bearer_scheme = HTTPBearer(auto_error=False)


def get_authorization(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
) -> str:
    """Read the caller's bearer token for forwarding to the gateway."""

    if credentials is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="A bearer token is required.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    return f"Bearer {credentials.credentials}"