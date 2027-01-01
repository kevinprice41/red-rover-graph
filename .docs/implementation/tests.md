# Tests

Pytest suite under `tests/`. `pythonpath` is `src`. Current run: **54 passed**.

`conftest.py` copies `examples/` into a temp lake, deletes prior projections, and builds a `projected` fixture: memory store, `project_all()`, `recompute("product-b")`, and a gateway that shares that store. Fixture settings set `REQUIRE_AUTH=False`.

## Coverage

| File | Tests | What they prove |
| --- | --- | --- |
| `test_identity.py` | 5 | Product requirement parse, platform contract namespace, URN round trip, registry collections, world collections and views |
| `test_ontology.py` | 8 | Foundation load from the lake, product extension merge, redefine rejection, versioned seed pins, `get_ontology` for product-b including client and industry concepts, product predicate accepted only after extension, client subclass type, generation manifest ontology pins |
| `test_projector.py` | 5 | product-b generation 1 publish, foundation and platform target resolve, missing foundation holds the pointer, incremental edit leaves the other product and prior generation bytes, client design-system pin |
| `test_runtime.py` | 3 | Recompute writes validation, unauthenticated listener is `reconciliation.policy`, hydration bound keeps previous derived rows |
| `test_gateway.py` | 21 | Document and neighborhood, neighborhood vocabulary required, write tool rejected, SPARQL update rejected, validation pending then ready, coverage keys, registry kinds and bands, layer/band/stage/kind/query filters, foundation scope hides customer entries, customer scope requires product, registry entry scope, impact and provenance, harnessId on registry entries, product-root collection resolve, Discovery/Design/Architecture include only the requested product root, search returns that root for `collection=product` and `stage=discovery` |
| `test_http.py` | 2 | Health, ready, and metrics on all three apps. REST after HTTP project may return 200 or 404 because separate apps do not share memory |
| `test_access.py` | 10 | Unsigned token is 401 against a JWKS fixture, Alex reads requirements and not architecture, Blair reads architecture and not requirements, search returns only allowed records, nested deny hides architecture, SPARQL omits denied hub ids, neighborhood omits an edge to a denied node and raises `PermissionError` for a denied start hub, `get_ontology` allows `rr:class:product` and denies a nested hub-only grant, `query_stage` omits the product root unless the caller holds `hub:product` or a covering product grant, frontmatter labels stored on the record and not treated as a predicate |

## Gaps

The suite does not cover:

- S3 lake or SQS consume
- ClickHouse store hydrate
- Live RBAC HTTP load
- Filesystem watch
- Cluster observe
- MCP routes
- Runtime HTTP SPARQL keyword gate
- `CLIENT_ID`, `RUNTIME_URL`, `PROJECTIONS_PREFIX` unused-path behavior
- HTTP 403 mapping for product-scope or label misses

## Current check results

```text
ruff check src tests scripts
  All checks passed!

pytest -q
  54 passed
```

CI runs the same ruff and pytest commands, then builds the linux/arm64 image.
