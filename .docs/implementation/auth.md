# Auth

Only the gateway authenticates. Projector and runtime HTTP accept any caller that can reach the process.

`authenticate(settings, authorization)` in `src/redrover_graph/auth.py`:

1. If `REQUIRE_AUTH` is false, return caller `subject=local`, `environment=ENVIRONMENT_ID`, `products={"*"}`, and `access=local_access()`. Local access has every action in `ALL_ACTIONS`, grant `rr`, and no denies.
2. If `ISSUER_URL` is empty, raise `AuthError("issuer is required")`.
3. If the header is missing or does not start with `bearer ` (case-insensitive), raise `AuthError("missing bearer token")`.
4. Decode the token against JWKS. Any decode failure raises `AuthError("invalid bearer token")`.
5. If `iss` is not equal to `ISSUER_URL` with a trailing slash stripped, raise `AuthError("issuer mismatch")`.
6. Read environment from `environment` or `red-rover:environment`. If that value is non-empty and not equal to `ENVIRONMENT_ID`, raise `AuthError("environment mismatch")`.
7. Read products from `products` or `product_scope`. A string is split on commas.
8. Load RBAC access for `sub`.
9. Return `Caller` with `foundation_only=True` when the product set is empty, plus the loaded `Access` and the raw token.

```mermaid
sequenceDiagram
  participant Caller
  participant GW as Gateway
  participant JWKS
  participant RBAC
  Caller->>GW: Authorization Bearer
  GW->>JWKS: signing key
  GW->>GW: verify RS256, issuer, audience
  GW->>RBAC: GET /v1/subjects/{sub}/access
  RBAC-->>GW: actions, grants, denies
  GW->>GW: authorize product and labels
```

## Token decode

`_decode` always verifies the signature. There is no unsigned-decode path.

| Condition | Behavior |
| --- | --- |
| `JWKS_URL` set | JWKS at `JWKS_URL` |
| `JWKS_URL` empty | JWKS at `{issuer}/protocol/openid-connect/certs` |
| Decode | `PyJWKClient` signing key, RS256, issuer `ISSUER_URL` with trailing slash stripped, audience `TOKEN_AUDIENCE` (default `semantic-gateway`). Audience verification is on when audience is non-empty |

Cluster gateway sets `REQUIRE_AUTH=true`, `ISSUER_URL`, `JWKS_URL`, and `RBAC_URL` from ConfigMap `knowledge-storage`. Cluster projector and runtime set `REQUIRE_AUTH=false`. Local Kubernetes sets `REQUIRE_AUTH=false` on all three processes.

## RBAC load

`load_access` GETs `{RBAC_URL}/v1/subjects/{subject}/access` with `Authorization: Bearer <token>` and timeout 5 seconds. Default `RBAC_URL` is `http://rbac.foundations.svc:8080`.

| RBAC result | Raised | HTTP |
| --- | --- | --- |
| transport error | `AccessError("access miss")` | 403 |
| 401 | `AuthError("invalid bearer token")` | 401 |
| any other non-200, empty body, or non-object JSON | `AccessError("access miss")` | 403 |
| 200 object | `Access` with `sub`, `actions`, `grants`, `denies` | continue |

Missing lists become empty. The stored `sub` falls back to the JWT subject.

## Label match

A grant or deny covers a label when the label equals the rule or starts with `rule:`.

`label_allowed`:

1. `grant_for` takes the longest covering grant, or a nested grant that equals the label or starts with `label:`.
2. No grant means deny.
3. A deny whose length is greater than or equal to the grant length means deny.

`allowed(access, action, labels)` requires the action in `access.actions` and every label allowed.

Gateway query visibility is true when `query` is allowed for every record label, or when `read` is allowed for every record label. Record reads require `read`.

## Product scope

`authorize_product(caller, product_id)`:

- `product_id is None` returns.
- `*` in `caller.products` returns.
- `foundation_only` or product not in the set raises `AccessError("product scope does not include the requested product")`.

`Gateway.call` authorizes `arguments.productId` or `arguments.product_id`. Tools that omit product id, including foundation-scoped `query_registry` and `get_ontology`, skip this check.

Registry tools also reject a foundation-only caller that names a product: `AccessError("product scope does not include the requested product")`.

`get_document` and related record reads raise `AccessError("record is outside the requested product")` when the hub starts with `doc:product:` and does not contain `:<productId>:`.

`get_registry_entry` raises `AccessError("registry entry is outside the requested scope")` when `in_query_scope` fails. A denied registry record raises `AccessError("caller access does not cover the requested labels")`.

HTTP maps `AuthError` to 401 and `AccessError` to 403.

## Local mode

With auth off, every gateway call is the local caller with products `*` and grant `rr`. Tests use this mode. Access tests stub `authenticate` with a fixture `Access`.
