"""Firebase ID token verification (same approach as agent-lyra: Google public certs,
no service account; only the Firebase project id is needed)."""

from dataclasses import dataclass

import cachecontrol
import requests
from fastapi import Depends, HTTPException, status
from fastapi.concurrency import run_in_threadpool
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from google.auth.transport import requests as google_requests
from google.oauth2 import id_token

from .config import Settings, get_settings

_bearer = HTTPBearer(auto_error=False)
_transport: google_requests.Request | None = None


@dataclass(frozen=True)
class CurrentUser:
    uid: str
    email: str
    email_verified: bool
    name: str = ""


def _request() -> google_requests.Request:
    # Cache Google's public certificates between requests.
    global _transport
    if _transport is None:
        _transport = google_requests.Request(session=cachecontrol.CacheControl(requests.Session()))
    return _transport


def verify_firebase_id_token(token: str, project_id: str) -> dict:
    """Return verified claims or raise ValueError. Blocking: run in a threadpool."""
    if not project_id:
        raise ValueError("FIREBASE_PROJECT_ID is not configured")
    claims = id_token.verify_firebase_token(token, _request(), audience=project_id)
    if not claims or claims.get("iss") != f"https://securetoken.google.com/{project_id}":
        raise ValueError("Unexpected token issuer")
    if not claims.get("sub"):
        raise ValueError("Token has no subject")
    return claims


def _unauthorized(detail: str = "Authentication required") -> HTTPException:
    return HTTPException(status.HTTP_401_UNAUTHORIZED, detail, headers={"WWW-Authenticate": "Bearer"})


async def _user_from_credentials(
    credentials: HTTPAuthorizationCredentials | None, settings: Settings
) -> CurrentUser | None:
    if credentials is None:
        return None
    try:
        claims = await run_in_threadpool(verify_firebase_id_token, credentials.credentials, settings.firebase_project_id)
    except Exception as exc:  # signature, expiry, audience, network - all mean "not authenticated"
        raise _unauthorized("Invalid or expired token") from exc
    return CurrentUser(
        uid=claims["sub"],
        email=(claims.get("email") or "").lower(),
        email_verified=bool(claims.get("email_verified")),
        name=claims.get("name") or "",
    )


async def current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(_bearer),
    settings: Settings = Depends(get_settings),
) -> CurrentUser:
    user = await _user_from_credentials(credentials, settings)
    if user is None:
        raise _unauthorized()
    return user


async def optional_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(_bearer),
    settings: Settings = Depends(get_settings),
) -> CurrentUser | None:
    return await _user_from_credentials(credentials, settings)


async def verified_user(user: CurrentUser = Depends(current_user)) -> CurrentUser:
    if not user.email_verified:
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Verify your email address to use this feature")
    return user
