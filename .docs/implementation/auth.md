# Auth

Only the gateway authenticates. Projector and runtime HTTP accept any caller that can reach the process.

`authenticate(settings, authorization)` in `src/redrover_graph/auth.py`:

1. If `REQUIRE_AUTH` is false, return caller `subject=local`, `environment=ENVIRONMENT_ID`, `products={"*"}`.
2. If the header is missing or does not start with `bearer ` (case-insensitive), raise `AuthError("missing bearer token")`.
3. Decode the token.
4. If `ISSUER_URL` is set and the `iss` claim is present and not equal to the issuer with a trailing slash stripped, raise `AuthError("issuer mismatch")`. When issuer is set, `jwt.decode` also verifies issuer.
5. Read environment from `environment` or `red-rover:environment`. If that value is non-empty and not equal to `ENVIRONMENT_ID`, raise `AuthError("environment mismatch")`.
6. Read products from `products` or `product_scope`. A string is split on commas.
7. Return `Caller` with `foundation_only=True` when the product set is empty.

## Token decode

| Condition | Behavior |
| --- | --- |
| `ISSUER_URL` empty | `jwt.decode` with signature and audience verification off |
| `ISSUER_URL` set | JWKS at `{issuer}/protocol/openid-connect/certs`, RS256, audience `TOKEN_AUDIENCE` (default `semantic-gateway`), issuer verified. Audience verification is on when audience is non-empty |

Cluster sets `REQUIRE_AUTH=true` and `ISSUER_URL` from ConfigMap `knowledge-storage`. Local Kubernetes sets `REQUIRE_AUTH=false`.

## Product scope

`authorize_product(caller, product_id)`:

- `product_id is None` returns.
- `*` in `caller.products` returns.
- `foundation_only` or product not in the set raises `AuthError("product scope does not include the requested product")`.

`Gateway.call` authorizes `arguments.productId` or `arguments.product_id`. Tools that omit product id, including foundation-scoped `query_registry` and `get_ontology`, skip this check.

Registry tools also reject a foundation-only caller that names a product: `AuthError("product scope does not include the requested product")`.

`get_document` and related record reads raise `AuthError("record is outside the requested product")` when the hub starts with `doc:product:` and does not contain `:<productId>:`.

`get_registry_entry` raises `AuthError("registry entry is outside the requested scope")` when `in_query_scope` fails.

HTTP maps every `AuthError` to 401.

## Local mode

With auth off, every gateway call is the local caller with products `*`. Tests use this mode.
