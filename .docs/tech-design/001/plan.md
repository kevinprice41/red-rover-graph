# Implementation plan: 001 Query claim filtering

This plan executes [`design.md`](design.md). It does not replace that design.

Branch: `tech-design/001`

## Order

1. Store and default record labels.
2. Verify JWT, load RBAC access, and apply nested deny.
3. Filter every gateway read tool and SPARQL result.
4. Add settings and tests.

Start after RBAC resolve exists. Keep projector and runtime HTTP unauthenticated.

## Work

### Labels

In [`src/redrover_graph/documents.py`](../../../src/redrover_graph/documents.py), treat `labels` as envelope. During projection, write resolved labels onto the record. At read time, if `labels` is missing, compute the hub default set for that hub id.

### Auth

Update [`src/redrover_graph/auth.py`](../../../src/redrover_graph/auth.py):

- require `ISSUER_URL` when `REQUIRE_AUTH=true`
- read `JWKS_URL`
- load `{RBAC_URL}/v1/subjects/{sub}/access`
- implement `label_allowed` with longest grant and deny
- return 403 for access misses and 401 for missing or invalid tokens

Add `rbac_url` to [`src/redrover_graph/config.py`](../../../src/redrover_graph/config.py).

### Gateway

Update [`src/redrover_graph/gateway.py`](../../../src/redrover_graph/gateway.py) so `call` loads access once and every read tool filters as the design table specifies. SPARQL drops denied hub ids. Neighborhood and traverse omit denied nodes and touching edges.

### Cluster profile

Local Kubernetes stays `REQUIRE_AUTH=false`. Cluster values come from GitOps.

## Tests

Add the eight design tests. Keep the current 39 auth-off tests passing.

## Checks

- `ruff check src tests scripts`
- `pytest -q`

## Close-out

After implementation: grill, update `.docs/implementation/`, then open the pull request with sequence `001`, date `2027-01-01`, and title `Query claim filtering`.
