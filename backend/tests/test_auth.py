from datetime import datetime, timedelta, timezone
from types import SimpleNamespace

import jwt
import pytest
from cryptography.hazmat.primitives.asymmetric import ec
from fastapi import Depends, FastAPI
from fastapi.testclient import TestClient

from app.auth import AuthenticatedUser, get_current_user, get_jwks_client
from app.config import Settings, get_settings

ISSUER = "https://project.supabase.co/auth/v1"
USER_ID = "4fae8a1a-5c65-4a2f-9c8b-51b6e4060e1b"


class LocalJwksClient:
    """Test double that avoids network access while matching PyJWKClient's API."""

    def __init__(self, public_key):
        self.public_key = public_key

    def get_signing_key_from_jwt(self, token: str):
        return SimpleNamespace(key=self.public_key)


@pytest.fixture
def client():
    private_key = ec.generate_private_key(ec.SECP256R1())
    settings = Settings(
        supabase_url="https://project.supabase.co",
        supabase_anon_key="test-anon-key",
        database_url="postgresql://unused",
    )
    auth_app = FastAPI()

    @auth_app.get("/protected")
    def protected(user: AuthenticatedUser = Depends(get_current_user)):
        return {"user_id": user.user_id, "claims": user.claims}

    auth_app.dependency_overrides[get_settings] = lambda: settings
    auth_app.dependency_overrides[get_jwks_client] = lambda: LocalJwksClient(private_key.public_key())

    with TestClient(auth_app) as test_client:
        yield test_client, private_key

    auth_app.dependency_overrides.clear()


def make_token(private_key, **overrides) -> str:
    claims = {
        "sub": USER_ID,
        "aud": "authenticated",
        "iss": ISSUER,
        "exp": datetime.now(timezone.utc) + timedelta(minutes=5),
    }
    claims.update(overrides)
    return jwt.encode(claims, private_key, algorithm="ES256")


def authenticated_request(client: TestClient, token: str):
    return client.get("/protected", headers={"Authorization": f"Bearer {token}"})


def test_missing_token_returns_401(client):
    test_client, _ = client
    response = test_client.get("/protected")
    assert response.status_code == 401


def test_malformed_token_returns_401(client):
    test_client, _ = client
    response = authenticated_request(test_client, "not.a.jwt")
    assert response.status_code == 401


def test_expired_token_returns_401(client):
    test_client, private_key = client
    token = make_token(private_key, exp=datetime.now(timezone.utc) - timedelta(minutes=1))
    response = authenticated_request(test_client, token)
    assert response.status_code == 401


def test_bad_signature_returns_401(client):
    test_client, _ = client
    another_private_key = ec.generate_private_key(ec.SECP256R1())
    response = authenticated_request(test_client, make_token(another_private_key))
    assert response.status_code == 401


def test_hs256_token_is_rejected(client):
    test_client, _ = client
    token = jwt.encode(
        {
            "sub": USER_ID,
            "aud": "authenticated",
            "iss": ISSUER,
            "exp": datetime.now(timezone.utc) + timedelta(minutes=5),
        },
        "test-secret-with-at-least-thirty-two-bytes",
        algorithm="HS256",
    )
    response = authenticated_request(test_client, token)
    assert response.status_code == 401


def test_wrong_audience_returns_401(client):
    test_client, private_key = client
    response = authenticated_request(test_client, make_token(private_key, aud="not-authenticated"))
    assert response.status_code == 401


def test_valid_es256_token_is_accepted(client):
    test_client, private_key = client
    response = authenticated_request(test_client, make_token(private_key))
    assert response.status_code == 200
    assert response.json()["user_id"] == USER_ID
