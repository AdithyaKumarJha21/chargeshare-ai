from dataclasses import dataclass
from functools import lru_cache
from typing import Any

import jwt
from fastapi import Depends, Header, HTTPException, status
from jwt import PyJWKClient
from jwt.exceptions import PyJWKClientError, PyJWTError

from app.config import Settings, get_settings


@dataclass(frozen=True)
class AuthenticatedUser:
    user_id: str
    claims: dict[str, Any]


@lru_cache
def _create_jwks_client(jwks_url: str) -> PyJWKClient:
    return PyJWKClient(jwks_url)


def get_jwks_client(settings: Settings = Depends(get_settings)) -> PyJWKClient:
    """Return the cached PyJWT JWKS client for this Supabase project."""
    return _create_jwks_client(settings.jwks_url)


def _unauthorized() -> HTTPException:
    return HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Invalid or missing bearer token",
        headers={"WWW-Authenticate": "Bearer"},
    )


def get_current_user(
    authorization: str | None = Header(default=None),
    settings: Settings = Depends(get_settings),
    jwks_client: PyJWKClient = Depends(get_jwks_client),
) -> AuthenticatedUser:
    """Validate a Supabase ES256 access token and return its subject and claims."""
    if authorization is None:
        raise _unauthorized()

    scheme, _, token = authorization.partition(" ")
    if scheme.lower() != "bearer" or not token or token.strip() != token:
        raise _unauthorized()

    try:
        header = jwt.get_unverified_header(token)
        if header.get("alg") != "ES256":
            raise _unauthorized()

        signing_key = jwks_client.get_signing_key_from_jwt(token).key
        claims = jwt.decode(
            token,
            signing_key,
            algorithms=["ES256"],
            audience="authenticated",
            issuer=settings.jwt_issuer,
            options={"require": ["exp", "sub"]},
        )
    except HTTPException:
        raise
    except (PyJWTError, PyJWKClientError, TypeError, ValueError):
        raise _unauthorized() from None

    user_id = claims.get("sub")
    if not isinstance(user_id, str) or not user_id:
        raise _unauthorized()

    return AuthenticatedUser(user_id=user_id, claims=claims)
