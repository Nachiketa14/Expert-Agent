from __future__ import annotations

from types import SimpleNamespace

import pytest
from fastapi import HTTPException

from app.auth import (
    AuthenticatedIdentity,
    EntraTokenValidator,
    actor_name_from_request,
    authenticate_request,
    identity_payload,
    is_public_api_path,
)
from app.config import RuntimeSettings


class DummyRequest:
    def __init__(self, authorization: str = ""):
        self.headers = {"Authorization": authorization} if authorization else {}
        self.state = SimpleNamespace()


@pytest.mark.anyio
async def test_entra_token_validator_caches_openid_and_validates_identity(monkeypatch: pytest.MonkeyPatch):
    runtime = RuntimeSettings(
        entra_tenant_id="tenant-id",
        entra_client_id="client-id",
        entra_authority="https://login.microsoftonline.com/tenant-id",
        entra_api_audience="api://client-id",
    )
    validator = EntraTokenValidator(runtime)

    fetch_calls: list[str] = []

    async def fake_fetch(url: str):
        fetch_calls.append(url)
        if url.endswith("openid-configuration"):
            return {"issuer": "https://login.microsoftonline.com/tenant-id/v2.0", "jwks_uri": "https://jwks.example.com"}
        return {"keys": [{"kid": "kid-1", "kty": "RSA"}]}

    monkeypatch.setattr(validator, "_fetch_json", fake_fetch)
    monkeypatch.setattr("app.auth.jwt.get_unverified_header", lambda token: {"kid": "kid-1", "alg": "RS256"})
    monkeypatch.setattr("app.auth.jwt.algorithms.RSAAlgorithm.from_jwk", lambda value: "signing-key")
    monkeypatch.setattr(
        "app.auth.jwt.decode",
        lambda token, key, algorithms, audience, options: {
            "sub": "subject-1",
            "tid": "tenant-id",
            "iss": "https://login.microsoftonline.com/tenant-id/v2.0",
            "name": "Pat Example",
            "preferred_username": "pat@example.com",
            "oid": "object-1",
            "aud": "api://client-id",
            "roles": ["Admin"],
            "scp": "Scope.Read Scope.Write",
        },
    )

    identity = await validator.validate_access_token("token-value")

    assert identity.actor_name == "Pat Example (pat@example.com)"
    assert identity.roles == ("Admin",)
    assert identity.scopes == ("Scope.Read", "Scope.Write")
    assert len(fetch_calls) == 2


@pytest.mark.anyio
async def test_entra_token_validator_rejects_bad_issuer(monkeypatch: pytest.MonkeyPatch):
    runtime = RuntimeSettings(
        entra_tenant_id="tenant-id",
        entra_client_id="client-id",
        entra_authority="https://login.microsoftonline.com/tenant-id",
        entra_api_audience="api://client-id",
    )
    validator = EntraTokenValidator(runtime)

    async def fake_fetch(url: str):
        if url.endswith("openid-configuration"):
            return {"issuer": "https://login.microsoftonline.com/tenant-id/v2.0", "jwks_uri": "https://jwks.example.com"}
        return {"keys": [{"kid": "kid-1", "kty": "RSA"}]}

    monkeypatch.setattr(validator, "_fetch_json", fake_fetch)
    monkeypatch.setattr("app.auth.jwt.get_unverified_header", lambda token: {"kid": "kid-1", "alg": "RS256"})
    monkeypatch.setattr("app.auth.jwt.algorithms.RSAAlgorithm.from_jwk", lambda value: "signing-key")
    monkeypatch.setattr(
        "app.auth.jwt.decode",
        lambda token, key, algorithms, audience, options: {"sub": "subject-1", "tid": "tenant-id", "iss": "https://bad.example.com", "aud": "api://client-id"},
    )

    with pytest.raises(HTTPException):
        await validator.validate_access_token("token-value")


@pytest.mark.anyio
async def test_authenticate_request_and_identity_helpers(monkeypatch: pytest.MonkeyPatch):
    identity = AuthenticatedIdentity(
        subject="sub",
        tenant_id="tenant",
        display_name="Pat Example",
        email="pat@example.com",
        username="pat",
        object_id="obj",
        audience="aud",
        issuer="iss",
        roles=("Admin",),
        scopes=("Scope.Read",),
        claims={},
    )
    runtime = RuntimeSettings(
        entra_tenant_id="tenant-id",
        entra_client_id="client-id",
        entra_authority="https://login.microsoftonline.com/tenant-id",
        entra_api_audience="api://client-id",
    )

    class FakeValidator:
        async def validate_access_token(self, token: str):
            assert token == "token-value"
            return identity

    request = DummyRequest("Bearer token-value")
    resolved = await authenticate_request(request, runtime, FakeValidator())
    assert resolved == identity
    assert actor_name_from_request(request, "fallback") == "Pat Example (pat@example.com)"
    assert identity_payload(identity)["authenticated"] is True
    assert identity_payload(None)["authenticated"] is False
    assert is_public_api_path("/api/config") is True
    assert is_public_api_path("/webhooks/teams/messages") is True

    with pytest.raises(HTTPException):
        await authenticate_request(DummyRequest(""), runtime, FakeValidator())
