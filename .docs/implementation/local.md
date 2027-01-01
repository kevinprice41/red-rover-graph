# Local

## Source process

```sh
python -m venv .venv
.venv/bin/pip install -e ".[dev]"
.venv/bin/pytest -q
LAKE_ROOT=examples .venv/bin/python -m redrover_graph project
```

Defaults: filesystem lake `examples`, memory store, auth off, listen `0.0.0.0:8080`.

Start the three processes in separate terminals when using memory:

```sh
.venv/bin/python -m redrover_graph projector
.venv/bin/python -m redrover_graph runtime --port 8081
.venv/bin/python -m redrover_graph gateway --port 8082
```

Memory stores are per process. A gateway started against memory does not see rows written by a separate projector process. Use ClickHouse, or call the in-process test fixture path, when the read must see projected rows.

Filesystem projector watch requires `watchfiles`. A normal `uvicorn[standard]` install provides it. `pyproject.toml` does not declare it directly.

## Checks

```sh
.venv/bin/ruff check src tests scripts
.venv/bin/pytest -q
```

Current working tree: ruff passes; pytest passes 54 tests.

## Example corpus

`examples/` is the default lake. Tests copy it to a temp directory and delete any prior `documentation/projections`.

Seed scopes: factory `2026.12`, platform `env-184`, products `product-a` and `product-b`, clients `CLI-01` and `CLI-02`, industries `IND-01` and `IND-02`.

`product-b` is the fixture product used by projector, runtime, and gateway tests.

## Local Kubernetes

`scripts/local-build.sh` expects Docker, a k3d cluster named `red-rover` (override `CLUSTER_NAME`), and kubectl context for that cluster. It builds `red-rover/graph:local` (override `IMAGE`), imports the image into the k3d server container, applies `deploy/local`, and restarts projector, semantic-runtime, and semantic-gateway.

Local profile facts:

| Item | Value |
| --- | --- |
| Namespace | `foundations` |
| Image | `red-rover/graph:local`, pull IfNotPresent |
| Store | ClickHouse `clickhouse-data.data.svc.cluster.local` |
| Lake | S3 buckets `red-rover-local-foundation` and `red-rover-local-products` at `http://host.k3d.internal:9000` |
| Client and environment | `CLIENT_ID=acme`, `ENVIRONMENT_ID=acme-primary` |
| Auth | `REQUIRE_AUTH=false` in the manifest. `red-rover-local/scripts/up.sh` later sets gateway `REQUIRE_AUTH=true` |
| Observe | `OBSERVE_CLUSTER=false` |
| Gateway NodePort | 30081 |
| Projector NodePort | 30082 |
| Runtime NodePort | 30083 |
| Queue | unset. Projector sleeps 30 seconds between empty polls |
| Scratch | `/tmp/oxigraph` |
| User | 65534, read-only root, drop ALL |

Local projector and gateway set `automountServiceAccountToken: false`. Local runtime leaves the default token mount.

This repository does not install ClickHouse, MinIO, or the collector. Those come from the local platform and GitOps stack.

## Host ports after local deploy

| Process | URL |
| --- | --- |
| Gateway | `http://127.0.0.1:30081` |
| Projector | `http://127.0.0.1:30082` |
| Runtime | `http://127.0.0.1:30083` |

Health: `GET /healthz`. Ready: `GET /readyz`.
