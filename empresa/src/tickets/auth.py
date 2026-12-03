import hashlib
import hmac
import os
import secrets

from fastapi import Depends, HTTPException
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from config import config


bearer_scheme = HTTPBearer(auto_error=False)


def _configured_api_tokens() -> set[str]:
    token_config = os.getenv("TICKET_API_TOKENS", config.ticket_api_tokens)
    return {
        token.strip()
        for token in token_config.split(",")
        if token.strip()
    }


def is_valid_api_token(supplied: str) -> bool:
    configured = _configured_api_tokens()
    return bool(configured) and any(
        secrets.compare_digest(supplied.strip(), token)
        for token in configured
    )


def create_ui_csrf_token(api_token: str) -> str:
    return hmac.new(
        api_token.encode("utf-8"),
        b"ticket-ui-csrf-v1",
        hashlib.sha256,
    ).hexdigest()


def is_valid_ui_csrf_token(supplied: str) -> bool:
    return any(
        secrets.compare_digest(create_ui_csrf_token(token), supplied)
        for token in _configured_api_tokens()
    )


async def require_bearer(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
) -> str:
    if credentials is None:
        raise HTTPException(
            status_code=401,
            detail="Missing or invalid bearer token",
        )

    supplied = credentials.credentials.strip()
    if not is_valid_api_token(supplied):
        raise HTTPException(status_code=401, detail="Missing or invalid bearer token")
    return supplied

