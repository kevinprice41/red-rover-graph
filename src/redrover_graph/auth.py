"""Bearer-token checks for the semantic gateway."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from redrover_graph.config import Settings


@dataclass
class Caller:
    subject: str
    environment: str
    products: set[str]
    foundation_only: bool = False


class AuthError(PermissionError):
    pass


def authenticate(settings: Settings, authorization: str | None) -> Caller:
    if not settings.require_auth:
        return Caller(subject="local", environment=settings.environment_id, products={"*"})
    if not authorization or not authorization.lower().startswith("bearer "):
        raise AuthError("missing bearer token")
    token = authorization.split(" ", 1)[1].strip()
    claims = _decode(settings, token)
    issuer_ok = not settings.issuer_url or claims.get("iss") == settings.issuer_url.rstrip("/")
    if not issuer_ok:
        raise AuthError("issuer mismatch")
    environment = str(claims.get("environment") or claims.get("red-rover:environment") or "")
    if environment and environment != settings.environment_id:
        raise AuthError("environment mismatch")
    products = claims.get("products") or claims.get("product_scope") or []
    if isinstance(products, str):
        products = [item for item in products.split(",") if item]
    product_set = set(products)
    return Caller(
        subject=str(claims.get("sub") or "unknown"),
        environment=environment or settings.environment_id,
        products=product_set,
        foundation_only=not product_set,
    )


def authorize_product(caller: Caller, product_id: str | None) -> None:
    if product_id is None:
        return
    if "*" in caller.products:
        return
    if caller.foundation_only or product_id not in caller.products:
        raise AuthError("product scope does not include the requested product")


def _decode(settings: Settings, token: str) -> dict[str, Any]:
    import jwt
    from jwt import PyJWKClient

    if not settings.issuer_url:
        return jwt.decode(token, options={"verify_signature": False, "verify_aud": False})
    jwks = PyJWKClient(settings.issuer_url.rstrip("/") + "/protocol/openid-connect/certs")
    key = jwks.get_signing_key_from_jwt(token)
    return jwt.decode(
        token,
        key.key,
        algorithms=["RS256"],
        audience=settings.audience,
        issuer=settings.issuer_url.rstrip("/"),
        options={"verify_aud": bool(settings.audience)},
    )
