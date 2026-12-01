import os
import secrets

from fastapi import Depends, HTTPException
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer


bearer_scheme = HTTPBearer(auto_error=False)


async def require_bearer(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
) -> str:
    if credentials is None:
        raise HTTPException(
            status_code=401,
            detail="Missing or invalid bearer token",
        )

    supplied = credentials.credentials.strip()
    configured = {
        token.strip()
        for token in os.getenv("TICKET_API_TOKENS", "").split(",")
        if token.strip()
    }
    if not configured or not any(secrets.compare_digest(supplied, token) for token in configured):
        raise HTTPException(status_code=401, detail="Missing or invalid bearer token")
    return supplied

