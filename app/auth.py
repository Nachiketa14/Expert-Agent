from __future__ import annotations

import json
import time
from dataclasses import dataclass
from typing import Any, Optional

import httpx
import jwt
from fastapi import HTTPException, Request

from app.config import RuntimeSettings


@dataclass(frozen=True)
class AuthenticatedIdentity:
    subject: str
    tenant_id: str
    display_name: str
    email: str
    username: str
    object_id: str
    audience: str
    issuer: str
    roles: tuple[str, ...]
    scopes: tuple[str, ...]
    claims: dict[str, Any]

    @property
    def actor_name(self) -> str:
        if self.display_name and self.email:
            return f"{self.display_name} ({self.email})"
        return self.display_name or self.email or self.username or self.subject


class EntraTokenValidator:
    def __init__(self, runtime: RuntimeSettings) -> None:
        self.runtime = runtime
        self._openid_config: dict[str, Any] | None = None
        self._jwks: dict[str, Any] | None = None
        self._jwks_expires_at = 0.0

    async def _fetch_json(self, url: str) -> dict[str, Any]:
        async with httpx.AsyncClient(timeout=10.0) as client:
            response = await client.get(url)
            response.raise_for_status()
        payload = response.json()
        if not isinstance(payload, dict):
            raise HTTPException(status_code=500, detail="Identity provider returned an unexpected payload.")
        return payload

    async def _openid(self) -> dict[str, Any]:
        if self._openid_config is None:
            authority = self.runtime.entra_authority.rstrip("/")
            self._openid_config = await self._fetch_json(f"{authority}/v2.0/.well-known/openid-configuration")
        return self._openid_config

    async def _signing_key(self, kid: str) -> Any:
        now = time.time()
        if self._jwks is None or now >= self._jwks_expires_at:
            openid = await self._openid()
            jwks_uri = str(openid.get("jwks_uri") or "").strip()
            if not jwks_uri:
                raise HTTPException(status_code=500, detail="Identity provider signing metadata is unavailable.")
            self._jwks = await self._fetch_json(jwks_uri)
            self._jwks_expires_at = now + 3600
        for key in self._jwks.get("keys", []):
            if isinstance(key, dict) and key.get("kid") == kid:
                return jwt.algorithms.RSAAlgorithm.from_jwk(json.dumps(key))
        raise HTTPException(status_code=401, detail="Token signing key could not be resolved.")

    async def validate_access_token(self, token: str) -> AuthenticatedIdentity:
        if not self.runtime.entra_enabled:
            raise HTTPException(status_code=500, detail="Microsoft Entra ID is not configured.")
        try:
            header = jwt.get_unverified_header(token)
        except jwt.PyJWTError as exc:
            raise HTTPException(status_code=401, detail="Bearer token is malformed.") from exc
        key = await self._signing_key(str(header.get("kid") or ""))
        openid = await self._openid()
        configured_issuer = str(openid.get("issuer") or "").strip()
        audiences = [self.runtime.entra_api_audience]
        if self.runtime.entra_client_id and self.runtime.entra_client_id not in audiences:
            audiences.append(self.runtime.entra_client_id)
        try:
            claims = jwt.decode(
                token,
                key=key,
                algorithms=[str(header.get("alg") or "RS256")],
                audience=audiences,
                options={"verify_iss": False},
            )
        except jwt.PyJWTError as exc:
            raise HTTPException(status_code=401, detail=f"Bearer token could not be validated: {exc}") from exc

        tenant_id = str(claims.get("tid") or self.runtime.entra_tenant_id or "").strip()
        actual_issuer = str(claims.get("iss") or "").strip()
        accepted_issuers = {
            configured_issuer,
            configured_issuer.rstrip("/"),
            configured_issuer.rstrip("/") + "/",
            f"https://login.microsoftonline.com/{tenant_id}/v2.0",
            f"https://login.microsoftonline.com/{tenant_id}/v2.0/",
            f"https://sts.windows.net/{tenant_id}/",
            f"https://sts.windows.net/{tenant_id}",
        }
        if actual_issuer not in {issuer for issuer in accepted_issuers if issuer}:
            raise HTTPException(
                status_code=401,
                detail=f"Bearer token could not be validated: Invalid issuer {actual_issuer}",
            )

        display_name = str(claims.get("name") or "").strip()
        email = str(claims.get("preferred_username") or claims.get("email") or claims.get("upn") or "").strip()
        username = str(claims.get("unique_name") or email or "").strip()
        scope_values = tuple(str(claims.get("scp") or "").split()) if claims.get("scp") else ()
        role_values = tuple(str(role).strip() for role in claims.get("roles", []) if str(role).strip())
        return AuthenticatedIdentity(
            subject=str(claims.get("sub") or "").strip(),
            tenant_id=tenant_id,
            display_name=display_name,
            email=email,
            username=username,
            object_id=str(claims.get("oid") or "").strip(),
            audience=str(claims.get("aud") or "").strip(),
            issuer=actual_issuer,
            roles=role_values,
            scopes=scope_values,
            claims=claims,
        )


def is_public_api_path(path: str) -> bool:
    return (
        path in {"/health", "/api/config", "/login"} 
        or path.startswith("/webhooks/")
        or path.startswith("/api/cognito/")
        or path.startswith("/api/session/")
    )


async def authenticate_request(request: Request, runtime: RuntimeSettings, validator: EntraTokenValidator) -> Optional[AuthenticatedIdentity]:
    if not runtime.entra_enabled:
        return None
    authorization = request.headers.get("Authorization", "").strip()
    scheme, _, credentials = authorization.partition(" ")
    if scheme.lower() != "bearer" or not credentials.strip():
        raise HTTPException(status_code=401, detail="Sign in with Microsoft Entra ID to use this application.")
    identity = await validator.validate_access_token(credentials.strip())
    request.state.identity = identity
    return identity


def actor_name_from_request(request: Request, fallback: str = "") -> str:
    identity = getattr(request.state, "identity", None)
    if isinstance(identity, AuthenticatedIdentity):
        return identity.actor_name
    return fallback.strip()


def identity_payload(identity: Optional[AuthenticatedIdentity]) -> dict[str, Any]:
    if identity is None:
        return {"authenticated": False, "provider": "local_operator"}
    return {
        "authenticated": True,
        "provider": "microsoft_entra_id",
        "display_name": identity.display_name,
        "email": identity.email,
        "username": identity.username,
        "actor_name": identity.actor_name,
        "tenant_id": identity.tenant_id,
        "object_id": identity.object_id,
        "subject": identity.subject,
        "roles": list(identity.roles),
        "scopes": list(identity.scopes),
    }
