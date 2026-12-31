# Graph implementation

Current state of `red-rover-graph`, taken from source, tests, the example corpus, deploy manifests, workflows, and scripts in this working tree. Prior design documents were not used as the source of truth.

The engine projects hub documents into a generation, hydrates that generation into RDF, and serves read tools. One image starts one process: `projector`, `runtime`, `gateway`, `rebuild`, or `project`.

Cluster GitOps lives in `red-rover-gitops`. Document buckets, the change queue, and Pod Identity live in `red-rover-platform`. This repository owns the process image, the lake grammar, the `/v1` read contract, the example corpus, and the local Kubernetes profile.

## Pages

| Page | Contents |
| --- | --- |
| [architecture.md](architecture.md) | Process roles, in-process wiring, lake, store, and what each process writes |
| [layout.md](layout.md) | Every root in the repository and what each file does |
| [config.md](config.md) | Every setting, default, and whether the run path reads it |
| [processes.md](processes.md) | CLI, daemon loops, health, and readiness |
| [http.md](http.md) | Every HTTP route, status code, and auth requirement |
| [auth.md](auth.md) | Gateway bearer tokens, product scope, and current verification |
| [lake.md](lake.md) | Filesystem and S3 lakes, keys, versions, and snapshots |
| [identity.md](identity.md) | Path grammar, hub ids, views, and store keys |
| [documents.md](documents.md) | Frontmatter, tables, edges, and parse findings |
| [ontology.md](ontology.md) | Foundation files, product/client/industry merge, and pins |
| [projector.md](projector.md) | Projection, hold codes, generation pointer, and queue consume |
| [runtime.md](runtime.md) | Hydration, SHACL, OWL-RL, reconcile, and observations |
| [gateway.md](gateway.md) | Every read tool, SPARQL gate, MCP wrapper, and published view |
| [registry.md](registry.md) | Knowledge registry query, bands, layers, and scope |
| [stages.md](stages.md) | Discovery, design, and architecture contracts |
| [store.md](store.md) | Memory and ClickHouse stores, tables, and hydrate behavior |
| [data.md](data.md) | Record, edge, manifest, finding, assertion, and observation shapes |
| [flows.md](flows.md) | Project, recompute, read, image build, and promotion flows |
| [local.md](local.md) | Source process, local cluster, example corpus, and checks |
| [deploy.md](deploy.md) | Image, local profile, cluster contract, CI, release, and GitOps promotion |
| [observability.md](observability.md) | Prometheus, OTLP, audit lines, and health |
| [tests.md](tests.md) | What the pytest suite covers and the current check results |

## Logical breakdown

| Path | What it is |
| --- | --- |
| `src/redrover_graph/` | Projector, runtime, gateway, lake, store, ontology, identity, and HTTP |
| `examples/` | Seed lake used by tests and the default `LAKE_ROOT`. Factory `2026.12`, platform `env-184`, products `product-a` and `product-b` |
| `deploy/local/` | Local Kubernetes profile: three processes in namespace `knowledge`, NodePorts `30081`–`30083` |
| `docker/Dockerfile` | `python:3.12-slim-bookworm` image. Example corpus copied to `/app/examples` |
| `tests/` | Pytest suite. Current run: 39 passed |
| `.github/workflows/` | CI, release image publish, and GitOps promotion |
| `scripts/` | Local image build and GitOps pin script |

`open_lake()` returns `S3Lake` when `FOUNDATION_BUCKET` or `PRODUCT_BUCKET` is set, otherwise `FilesystemLake` on `LAKE_ROOT`. `open_store()` returns `ClickHouseStore` when `STORE_BACKEND=clickhouse`, otherwise `MemoryStore`.

## How it works

Documents on the lake are the authority. The projector parses them, writes loom rows, and moves `documentation/projections/<corpus>/<scope>/current.json`. The runtime hydrates the published generation, validates, infers, and writes findings. The gateway is the read path.

```mermaid
flowchart LR
  Lake["Document lake"]
  Proj["projector"]
  Loom["loom rows"]
  Rt["runtime"]
  Know["knowledge rows"]
  GW["gateway"]
  Caller["apps / agents / harness"]

  Lake --> Proj
  Proj --> Loom
  Loom --> Rt
  Rt --> Know
  Caller --> GW
  GW --> Loom
  GW --> Know
```

A product generation is held when findings include `reference.foundation`, `conformance.platform`, `conformance.archetype`, or `code.digest`. Held generations write `held.json` and leave `current.json` unchanged.

Gateway SPARQL hydrates RDF inside the gateway process through an in-process `SemanticRuntime`. `RUNTIME_URL` is declared and unused. Projection keys are hardcoded under `documentation/projections/`. `PROJECTIONS_PREFIX` is declared and unused.

## Data and dependencies

| Store | Current behavior |
| --- | --- |
| Documents and projections | Filesystem lake at `LAKE_ROOT` (default `examples/`), or S3 when a bucket env is set |
| Asserted graph | Memory by default. ClickHouse `loom.records`, `loom.edges`, `loom.chunks`, `loom.code_index` when `STORE_BACKEND=clickhouse` |
| Derived graph | Memory, or ClickHouse `knowledge.assertions`, `knowledge.observations`, `knowledge.findings`, `knowledge.validations` |
| Ontology | Lake files under `documentation/foundation/<release>/ontology/` plus product, client, and industry extensions |
| Search | Lexical substring match on chunk text and hub id. `EMBEDDING_MODEL` is recorded on the projection manifest |
| Auth | Gateway only. Local mode caller `local` with products `*`. Cluster sets `REQUIRE_AUTH=true` and `ISSUER_URL` |

ClickHouse schema is migrated outside this repository by GitOps Job `clickhouse-migrate`. Graph processes require those tables and do not create them.

## Checks

Current working tree:

- `ruff check src tests scripts` fails with three `E501` lines over 160 characters: `src/redrover_graph/stages.py:26`, `src/redrover_graph/stages.py:55`, `src/redrover_graph/store.py:350`
- `pytest -q` passes 39 tests
- CI also builds the `linux/arm64` image
- Release publishes to ECR on `v*` tags
- Promote opens a GitOps pull request that pins three `image:` lines in `platform/instances/knowledge.yaml`

## Current limits

- Gateway constructs an in-process runtime. Cluster and local profiles still set `RUNTIME_URL`.
- `watch.py` imports `watchfiles`. `pyproject.toml` does not declare it. The current `.venv` has it as a transitive install from `uvicorn[standard]`.
- ClickHouse reads hydrate every required table into process memory. `loom.code_index` is written and not hydrated. Observations receive a new uuid on every hydrate.
- `policy.ttl` is loaded with the ontology and is not passed to SHACL or reconcile.
- `HYDRATION_BOUND` is declared and never incremented.
- `CLIENT_ID` is declared and unused.
- Projector, runtime, and one-shot CLI commands do not authenticate. Runtime HTTP `/sparql` does not apply the gateway SPARQL write-keyword gate.
- Local projector uses S3 buckets and has no `QUEUE_URL`, so it sleeps 30 seconds between empty queue polls.
- Local runtime sets `OBSERVE_CLUSTER=false`.
- Image copies `examples/` and the default lake root is `examples`, so a container without bucket env projects the seed corpus.
