# Tests

Pytest suite under `tests/`. `pythonpath` is `src`. Current run: **39 passed**.

`conftest.py` copies `examples/` into a temp lake, deletes prior projections, and builds a `projected` fixture: memory store, `project_all()`, `recompute("product-b")`, and a gateway that shares that store.

## Coverage

| File | Tests | What they prove |
| --- | --- | --- |
| `test_identity.py` | 5 | Product requirement parse, platform contract namespace, URN round trip, registry collections, world collections and views |
| `test_ontology.py` | 8 | Foundation load from the lake, product extension merge, redefine rejection, versioned seed pins, `get_ontology` for product-b including client and industry concepts, product predicate accepted only after extension, client subclass type, generation manifest ontology pins |
| `test_projector.py` | 5 | product-b generation 1 publish, foundation and platform target resolve, missing foundation holds the pointer, incremental edit leaves the other product and prior generation bytes, client design-system pin |
| `test_runtime.py` | 3 | Recompute writes validation, unauthenticated listener is `reconciliation.policy`, hydration bound keeps previous derived rows |
| `test_gateway.py` | 16 | Document and neighborhood, neighborhood vocabulary required, write tool rejected, SPARQL update rejected, validation pending then ready, coverage keys, registry kinds and bands, layer/band/stage/kind/query filters, foundation scope hides customer entries, customer scope requires product, registry entry scope, impact and provenance, harnessId on registry entries |
| `test_http.py` | 2 | Health, ready, and metrics on all three apps. REST after HTTP project may return 200 or 404 because separate apps do not share memory |

## Gaps

The suite does not cover:

- S3 lake or SQS consume
- ClickHouse store hydrate
- JWT verify against JWKS
- Filesystem watch
- Cluster observe
- MCP routes
- Runtime HTTP SPARQL keyword gate
- `CLIENT_ID`, `RUNTIME_URL`, `PROJECTIONS_PREFIX` unused-path behavior

## Current check results

```text
ruff check src tests scripts
  E501 src/redrover_graph/stages.py:26
  E501 src/redrover_graph/stages.py:55
  E501 src/redrover_graph/store.py:350

pytest -q
  39 passed
```

CI runs the same ruff and pytest commands, then builds the linux/arm64 image.
