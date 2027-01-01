"""Bearer-token checks for the semantic gateway."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from redrover_graph.config import Settings

ALL_ACTIONS = {"read", "query", "write", "run", "admin"}


@dataclass
class Access:
    sub: str
    actions: set[str] = field(default_factory=set)
    grants: list[str] = field(default_factory=list)
    denies: list[str] = field(default_factory=list)


@dataclass
class Caller:
    subject: str
    environment: str
    products: set[str]
    foundation_only: bool = False
    access: Access | None = None
    token: str = ""


class AuthError(PermissionError):
    pass


class AccessError(PermissionError):
    pass


def covers(rule: str, label: str) -> bool:
    return label == rule or label.startswith(rule + ":")


def longest_match(rules, label):
    matched = [rule for rule in rules if covers(rule, label)]
    return max(matched, key=len) if matched else None


def grant_for(grants, label):
    covering = longest_match(grants, label)
    nested = [g for g in grants if g == label or g.startswith(label + ":")]
    nested_grant = max(nested, key=len) if nested else None
    if covering and nested_grant:
        return covering if len(covering) >= len(nested_grant) else nested_grant
    return covering or nested_grant


def label_allowed(access, label):
    grant = grant_for(access.grants, label)
    deny = longest_match(access.denies, label)
    if not grant:
        return False
    if deny and len(deny) >= len(grant):
        return False
    return True


def allowed(access, action, labels):
    if action not in access.actions:
        return False
    return all(label_allowed(access, label) for label in labels)


def local_access() -> Access:
    return Access(sub="local", actions=set(ALL_ACTIONS), grants=["rr"], denies=[])


def authenticate(settings: Settings, authorization: str | None) -> Caller:
    if not settings.require_auth:
        return Caller(
            subject="local",
            environment=settings.environment_id,
            products={"*"},
            access=local_access(),
        )
    if not settings.issuer_url:
        raise AuthError("issuer is required")
    if not authorization or not authorization.lower().startswith("bearer "):
        raise AuthError("missing bearer token")
    token = authorization.split(" ", 1)[1].strip()
    claims = _decode(settings, token)
    issuer_ok = claims.get("iss") == settings.issuer_url.rstrip("/")
    if not issuer_ok:
        raise AuthError("issuer mismatch")
    environment = str(claims.get("environment") or claims.get("red-rover:environment") or "")
    if environment and environment != settings.environment_id:
        raise AuthError("environment mismatch")
    products = claims.get("products") or claims.get("product_scope") or []
    if isinstance(products, str):
        products = [item for item in products.split(",") if item]
    product_set = set(products)
    subject = str(claims.get("sub") or "unknown")
    access = load_access(settings, subject, token)
    return Caller(
        subject=subject,
        environment=environment or settings.environment_id,
        products=product_set,
        foundation_only=not product_set,
        access=access,
        token=token,
    )


def authorize_product(caller: Caller, product_id: str | None) -> None:
    if product_id is None:
        return
    if "*" in caller.products:
        return
    if caller.foundation_only or product_id not in caller.products:
        raise AccessError("product scope does not include the requested product")


def load_access(settings: Settings, subject: str, token: str) -> Access:
    import httpx

    url = settings.rbac_url.rstrip("/") + f"/v1/subjects/{subject}/access"
    try:
        response = httpx.get(url, headers={"Authorization": f"Bearer {token}"}, timeout=5.0)
    except httpx.HTTPError as exc:
        raise AccessError("access miss") from exc
    if response.status_code == 401:
        raise AuthError("invalid bearer token")
    if response.status_code != 200:
        raise AccessError("access miss")
    payload = response.json() if response.content else {}
    if not isinstance(payload, dict):
        raise AccessError("access miss")
    actions = payload.get("actions") or []
    grants = payload.get("grants") or []
    denies = payload.get("denies") or []
    return Access(
        sub=str(payload.get("sub") or subject),
        actions={str(item) for item in actions},
        grants=[str(item) for item in grants],
        denies=[str(item) for item in denies],
    )


def _decode(settings: Settings, token: str) -> dict[str, Any]:
    import jwt
    from jwt import PyJWKClient

    jwks_url = settings.jwks_url or (settings.issuer_url.rstrip("/") + "/protocol/openid-connect/certs")
    try:
        jwks = PyJWKClient(jwks_url)
        key = jwks.get_signing_key_from_jwt(token)
        return jwt.decode(
            token,
            key.key,
            algorithms=["RS256"],
            audience=settings.audience,
            issuer=settings.issuer_url.rstrip("/"),
            options={"verify_aud": bool(settings.audience)},
        )
    except AuthError:
        raise
    except Exception as exc:
        raise AuthError("invalid bearer token") from exc
