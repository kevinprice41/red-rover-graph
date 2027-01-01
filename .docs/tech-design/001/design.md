# Query claim filtering

## Requirements overview

Graph queries are a foundation entry point. After this enhancement, the semantic gateway verifies the Keycloak JWT from `Authorization`, loads the caller’s grants, denies, and actions from the RBAC service, and returns only records the caller may query.

RBAC companion [`red-rover-rbac/.docs/tech-design/001/design.md`](/Users/kevinprice41/Development/RedRover/red-rover-rbac/.docs/tech-design/001/design.md) is the access authority. Hub companion [`red-rover-hub/.docs/tech-design/001/design.md`](/Users/kevinprice41/Development/RedRover/red-rover-hub/.docs/tech-design/001/design.md) defines document labels. This repository implements that contract on projection and on every gateway read tool.

A query result is the intersection of the tool filters and the caller’s RBAC access. Access is deny by default. Nested deny can close a granted tree.

## Current state

[`src/redrover_graph/auth.py`](../../../src/redrover_graph/auth.py) verifies JWKS, issuer, and audience when `ISSUER_URL` is set. Cluster ConfigMap `knowledge-storage` still sets issuer `https://auth.REPLACE_WITH_ENVIRONMENT_DOMAIN/realms/red-rover`. Audience defaults to `semantic-gateway`.

`Gateway.call` authenticates, authorizes `productId`, and then runs the tool. Only `query_registry` and `get_registry_entry` receive the caller. `get_document`, `search`, `query_sparql`, neighborhood, traverse, coverage, and stage queries do not filter by label.

Projector and runtime HTTP stay cluster-internal and unauthenticated. They are not query entry points.

Parse copies frontmatter onto the record. Records have no `labels` field. There is no RBAC client.

## Target query contract

```mermaid
sequenceDiagram
  participant Caller as Hub harness or client
  participant GW as semantic-gateway
  participant KC as Keycloak JWKS
  participant RBAC as rbac
  participant Store as published records

  Caller->>GW: POST /v1/tools/{tool} Authorization Bearer
  GW->>KC: signing key
  GW->>GW: verify JWT
  GW->>RBAC: GET /v1/subjects/{sub}/access
  RBAC-->>GW: actions, grants, denies
  GW->>Store: load candidate records
  GW->>GW: keep records allowed for query or read
  GW-->>Caller: filtered result
```

Default record labels match the hub defaults for that hub id. Projection writes `labels` onto the record from the parsed document. A record with no stored labels receives the defaults at read time.

```text
visible records =
    records matching product, generation, stage, search, or SPARQL
  ∩ records allowed by caller RBAC access
```

SPARQL is a query entry point. After the keyword gate, the gateway drops bindings whose hub ids the caller cannot query. Runtime `POST /sparql` remains internal.

MCP `tools/call` uses the same `_call` path. MCP `tools/list` stays a name list.

## Required changes

### `src/redrover_graph/auth.py`

Keep JWKS verification. Require `ISSUER_URL` when `REQUIRE_AUTH` is true. Read `JWKS_URL` when set. Load RBAC access for `sub`. Apply the same longest-prefix grant and deny rule as the RBAC service.

```python
def label_allowed(access: Access, label: str) -> bool:
    grant = longest_match(access.grants, label)
    deny = longest_match(access.denies, label)
    if not grant:
        return False
    if deny and len(deny) >= len(grant):
        return False
    return True
```

Map access misses to 403. Keep missing or invalid tokens at 401. Change current product-scope misses from 401 to 403.

### Projection and documents

When the projector parses a document, resolve labels the same way the hub does and store them on the record. [`documents.py`](../../../src/redrover_graph/documents.py) treats `labels` as envelope, not as a predicate.

### Gateway tools

Pass caller access into every read tool.

| Tool | Filter |
| --- | --- |
| `get_document`, `get_structure`, `get_symbol`, `get_context`, `get_provenance` | 403 when the record is not allowed for `read` |
| `search`, `query_stage`, `coverage`, `get_validation`, `query_registry` | omit denied records |
| `get_neighborhood`, `traverse`, `continue_in_foundation`, `analyze_impact` | omit denied nodes and edges that touch them |
| `get_registry_entry` | 403 when denied |
| `query_sparql` | drop denied hub ids |
| `get_ontology` | require `query` or `read` on the ontology labels the caller holds |

### Config and cluster profile

Add `jwks_url` / `JWKS_URL` and `rbac_url` / `RBAC_URL`. Local Kubernetes keeps `REQUIRE_AUTH=false`. Cluster gateway keeps `REQUIRE_AUTH=true` and receives issuer and RBAC URL from GitOps.

## New and enhanced

### New

- Record `labels`
- RBAC access load
- Nested grant and deny filtering on every read tool and on SPARQL results

### Enhanced

- `authenticate`, `Caller`, gateway `call`
- Document parse envelope
- HTTP status for authorization misses
- Tests for JWT, group-specific reads, and nested deny

### Unchanged

- Read-tool set
- Projector as the generation writer
- Local auth-off mode

## Data model

Record JSON gains `labels: string[]`. Store keys stay the same. Published NDJSON includes `labels`. Caller access is request-scoped and is not stored on the record.

## References needed for implementation

| Artifact | Why |
| --- | --- |
| RBAC `001` design | Resolve contract and evaluation rule |
| Hub `001` design | Document label defaults |
| [`src/redrover_graph/auth.py`](../../../src/redrover_graph/auth.py) | Current verifier |
| [`src/redrover_graph/gateway.py`](../../../src/redrover_graph/gateway.py) | Tool dispatch |
| [`src/redrover_graph/documents.py`](../../../src/redrover_graph/documents.py) | Parse |
| [`.docs/implementation/gateway.md`](../../implementation/gateway.md) | Tool behavior |

## Tests

1. With `REQUIRE_AUTH=true` and a JWKS fixture, an unsigned token is 401.
2. Alex can `get_document` a product-a requirement and cannot `get_document` architecture.
3. Blair can `get_document` architecture and cannot `get_document` requirements.
4. `search` returns only records allowed by the caller access.
5. A nested deny hides architecture under a product-a grant.
6. SPARQL results omit denied hub ids.
7. Neighborhood omits an edge to a denied node.
8. `labels` frontmatter is stored on the record and is not an asserted predicate.

Keep the current 39 tests passing in auth-off mode.

## Lint and related checks

- `ruff check src tests scripts`
- `pytest -q`
- Confirm `PyJWT` remains the verifier already declared in `pyproject.toml`

The useful check is that every gateway tool applies RBAC access, including nested deny.
