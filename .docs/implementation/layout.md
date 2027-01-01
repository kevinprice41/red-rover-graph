# Layout

Every tracked root in this repository and what it does.

```text
red-rover-graph/
  README.md
  pyproject.toml
  .dockerignore
  .gitignore
  .docs/
    README.md
    implementation/
  .github/workflows/
    ci.yaml
    release.yaml
    promote.yaml
  deploy/local/
    kustomization.yaml
    workloads.yaml
  docker/Dockerfile
  examples/
  scripts/
    local-build.sh
    promote-gitops.py
  src/redrover_graph/
  tests/
```

`.venv/`, caches, `examples/documentation/projections/`, and `examples/.hydration/` are local artifacts. `.gitignore` excludes them.

## Root files

| Path | Role |
| --- | --- |
| `README.md` | Entry point. Points at `.docs/implementation/` |
| `pyproject.toml` | Package `red-rover-graph` 0.1.0, Python `>=3.12`, script `red-rover-graph`, pytest `pythonpath=src`, ruff line length 160, select `E,F,I,UP,B` |
| `.dockerignore` | Excludes `.venv`, `.git`, caches, `.docs`, `tests`, `deploy`, `.github` from the image context |
| `.gitignore` | Python artifacts, `.env`, editor files, `scratch/`, `/tmp/`, example projections and hydration blobs |

There is no `.env.example`. Settings load from the environment and an optional `.env` file.

## Source

| File | Role |
| --- | --- |
| `__init__.py` | Package docstring and `__version__` `0.1.0` |
| `__main__.py` | `python -m redrover_graph` entry |
| `cli.py` | Argparse processes, projector and runtime daemon loops |
| `config.py` | `Settings` and `load_settings()` |
| `http.py` | FastAPI apps for projector, runtime, and gateway |
| `auth.py` | Gateway JWKS verify, RBAC access load, product scope, and label match |
| `lake.py` | Filesystem and S3 document lakes |
| `identity.py` | Path grammar, hub ids, views, store keys |
| `documents.py` | Markdown parse, tables, edges, labels, parse findings |
| `ontology.py` | Foundation load, product/client/industry merge, ontology view |
| `projector.py` | Projection, hold, publish, SQS consume |
| `published.py` | Published NDJSON view and generation manifest lookup |
| `runtime.py` | Hydration, SHACL, OWL-RL, reconcile, cluster and audit observe |
| `gateway.py` | Read tools, SPARQL gate, registry tools, label filters |
| `registry.py` | Knowledge registry listing and scope |
| `stages.py` | Discovery, design, architecture contracts and collection resolve |
| `store.py` | Memory and ClickHouse stores |
| `watch.py` | Filesystem watch for local projector |
| `metrics.py` | Prometheus counters and gauges |
| `telemetry.py` | OTLP traces, logs, FastAPI instrumentation |
| `py.typed` | PEP 561 marker. Empty file |

## Tests

| File | Role |
| --- | --- |
| `conftest.py` | Copies `examples/` into a temp lake, strips prior projections, builds a projected `product-b` fixture |
| `test_identity.py` | Path grammar, URNs, registry and world collections |
| `test_ontology.py` | Foundation load, product extension, version pins, `get_ontology` |
| `test_projector.py` | Publish, foundation resolve, hold, incremental edit, client design-system pin |
| `test_runtime.py` | Recompute validation, unauthenticated listener finding, hydration bound |
| `test_gateway.py` | Read tools, SPARQL reject, registry, stage, impact, provenance |
| `test_http.py` | Health on all three apps; REST after HTTP project |
| `test_access.py` | JWKS unsigned token, group reads, nested deny, SPARQL and neighborhood filters, ontology grant, stored labels |

## Deploy, image, scripts, workflows

| Path | Role |
| --- | --- |
| `docker/Dockerfile` | Python 3.12 slim, install package, copy `examples/`, user 65534, default command `gateway` |
| `deploy/local/kustomization.yaml` | Namespace `foundations`, resource `workloads.yaml` |
| `deploy/local/workloads.yaml` | Three ServiceAccounts, three Deployments, ClusterIP Services, host LoadBalancer Services, PodMonitor |
| `scripts/local-build.sh` | Build `red-rover/graph:local`, apply local kustomize, restart three Deployments |
| `scripts/promote-gitops.py` | Clone GitOps, pin three `image:` lines in `platform/instances/knowledge.yaml`, open a PR |
| `.github/workflows/ci.yaml` | Lint, pytest, linux/arm64 image build |
| `.github/workflows/release.yaml` | Test, assume AWS role, push `graph-<tag>` and `graph-<sha>` |
| `.github/workflows/promote.yaml` | Test, push digest, ECR scan gate, open GitOps PR |

This repository has no `scripts/check-manifests.py` and no review-profile Kubernetes manifests. Cluster desired state is in `red-rover-gitops`.

## Example corpus

Default `LAKE_ROOT` is `examples`. The image copies that tree to `/app/examples`.

| Path | Contents |
| --- | --- |
| `examples/documentation/foundation/2026.12/` | Factory ontology, decisions, stack, SDLC, design-system, registry |
| `examples/documentation/foundation/platform/env-184/` | Platform contracts and installed registry tools |
| `examples/documentation/products/product-a/` | Full chain from evidence through release. Pins factory `2026.12`, platform `env-184`, client `CLI-01`, industry `IND-01` |
| `examples/documentation/products/product-b/` | Smaller cancel-flow chain. Pins factory `2026.12`, platform `env-184`, client `CLI-02`, industry `IND-02` |
| `examples/documentation/clients/CLI-01/` and `CLI-02/` | Client ontology extensions |
| `examples/documentation/industries/IND-01/` and `IND-02/` | Industry ontology extensions |

Tests copy this tree, delete `documentation/projections` if present, and project from scratch.

## Package dependencies

Declared runtime dependencies: FastAPI, uvicorn, pydantic, pydantic-settings, PyYAML, rdflib, pyshacl, owlrl, clickhouse-connect, boto3, PyJWT, httpx, prometheus-client, kubernetes, OpenTelemetry API/SDK/OTLP/FastAPI/logging.

Declared dev dependencies: pytest, pytest-asyncio, ruff.

`watchfiles` is imported by `watch.py` and is not a direct dependency. `uvicorn[standard]` pulls it in on a normal install.
