# HTTP

Three FastAPI apps. Projector and runtime routes do not authenticate. Gateway tool and SPARQL routes authenticate. MCP `tools/list` does not authenticate. MCP `tools/call` authenticates through the same `_call` path as REST.

Error mapping on the gateway:

| Exception | Status |
| --- | --- |
| `AuthError` | 401 |
| `AccessError` | 403 |
| `PermissionError` | 403 |
| `KeyError` | 404 |
| `ValueError` | 400 |

Missing or invalid tokens, issuer mismatch, environment mismatch, empty issuer when auth is required, and an RBAC 401 raise `AuthError`, so they return 401. Product-scope misses, label misses, registry-scope misses, and RBAC access misses raise `AccessError`, so they return 403. Unknown tools raise `PermissionError`, so they return 403.

`AuthError` and `AccessError` are both `PermissionError` subclasses. The gateway handler catches `AuthError` and `AccessError` before the generic `PermissionError` branch.

## Shared routes

| Method | Path | Auth | Response |
| --- | --- | --- | --- |
| GET | `/healthz` | none | `{"status":"ok","process":"projector\|runtime\|gateway"}` |
| GET | `/readyz` | none | 200 `ready` or 503 `not-ready` |
| GET | `/metrics` | none | Prometheus text |

## Projector

| Method | Path | Body | Behavior |
| --- | --- | --- | --- |
| POST | `/project` | query `productId` optional | With `productId`, rejects empty, `.`, `..`, or `/` with 400, then `project_changes({documentation/products/<id>/product.md})`. Without it, `project_all()` |
| POST | `/rebuild` | none | `projector.rebuild()`, which is `project_all()` |

Both handlers take `projector.lock`. Projector HTTP does not authenticate.

## Runtime

| Method | Path | Body | Behavior |
| --- | --- | --- | --- |
| POST | `/recompute` | JSON `productId`, optional `generation` | `runtime.recompute`. Missing `productId` raises and becomes a 500 |
| POST | `/sparql` | `productId`, `query`, optional `generation` | `runtime.query`. No SPARQL write-keyword gate and no label filter |
| POST | `/observe` | none | `{"observations": runtime.observe_once()}` |

Runtime SPARQL returns `{"error":"missing"}` or `{"error":"hydration.bound"}` as 200 bodies. Runtime HTTP does not authenticate.

## Gateway REST

| Method | Path | Auth | Behavior |
| --- | --- | --- | --- |
| POST | `/v1/tools/{tool}` | bearer when `REQUIRE_AUTH=true` | Body is the tool arguments object. Dispatches `gateway.call` |
| POST | `/v1/sparql` | bearer when `REQUIRE_AUTH=true` | Body `productId`, `query`, optional `generation`. Calls tool `query_sparql` |

`Authorization` is read from the request header. A missing header is `None`.

## Gateway MCP

`POST /mcp` reads a JSON-RPC body.

| Method | Auth | Result |
| --- | --- | --- |
| `tools/list` | none | Sorted `READ_TOOLS` names. Description equals the name |
| `tools/call` | same as REST | `params.name` and `params.arguments` through `_call` |
| any other | none | JSON-RPC error `-32601` `method not found` |

`tools/call` errors use the HTTP exception mapping, so a missing token returns HTTP 401 rather than a JSON-RPC error object. A label miss returns HTTP 403.

## Read tools

`READ_TOOLS`:

`get_document`, `get_structure`, `get_neighborhood`, `traverse`, `continue_in_foundation`, `get_symbol`, `coverage`, `get_validation`, `get_context`, `query_sparql`, `search`, `query_registry`, `get_registry_entry`, `query_stage`, `get_ontology`, `analyze_impact`, `get_provenance`.

Every tool applies caller access. Tool behavior is documented in [gateway.md](gateway.md).

## Local host ports

| Service | Host port |
| --- | --- |
| `semantic-gateway-host` | 8081 |
| `projector-host` | 8082 |
| `semantic-runtime-host` | 8083 |

Cluster Services are ClusterIP on port 8080.
