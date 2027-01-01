# Flows

## Source project

```mermaid
sequenceDiagram
  participant Dev
  participant CLI as project CLI
  participant Lake as Filesystem lake
  participant Store as Memory store
  Dev->>CLI: python -m redrover_graph project
  CLI->>Lake: list foundation, platform, products
  CLI->>Store: write records, edges, chunks, code
  CLI->>Lake: write generation NDJSON and current.json
  CLI-->>Dev: print result
```

Default lake is `examples`. Default store is memory. The command exits after one `project_all`.

## Projector daemon, filesystem

1. `project_all` under the lock.
2. `watch_lake` inventories source files every watch timeout.
3. Dirty keys call `project_changes`. The first inventory calls `project_all`.

## Projector daemon, S3 with queue

1. `project_all` under the lock.
2. SQS long-poll.
3. Changed keys call `project_changes`.
4. Messages are deleted after a successful consume. Exceptions are logged and the messages become visible again after 60 seconds.

## Product publish

```mermaid
flowchart TD
  Pin["Read product.md pin"]
  Parse["Parse product, foundation, platform"]
  Design["Optional client design-system alias"]
  Resolve["Resolve edges"]
  Hold{"hold finding?"}
  Held["Write held.json"]
  Digest{"input digest unchanged?"}
  Unchanged["Return unchanged or restore rows"]
  Write["Write loom rows and generation files"]
  Pointer["Move current.json"]

  Pin --> Parse --> Design --> Resolve --> Hold
  Hold -->|yes| Held
  Hold -->|no| Digest
  Digest -->|yes| Unchanged
  Digest -->|no| Write --> Pointer
```

## Runtime recompute

```mermaid
sequenceDiagram
  participant Loop as Runtime loop
  participant Lake
  participant Store
  participant RDF as Hydrated graph
  Loop->>Loop: observe_once
  Loop->>Lake: current.json
  Loop->>Store: records, edges, observations
  Loop->>RDF: hydrate
  RDF->>RDF: SHACL and OWL-RL
  Loop->>Store: replace_derived
```

The gateway `query_sparql` path hydrates in the gateway process and does not call the runtime Service.

## Gateway read

```mermaid
sequenceDiagram
  participant Caller
  participant GW as Gateway
  participant JWKS
  participant RBAC
  participant Lake
  participant Store
  Caller->>GW: POST /v1/tools/get_document
  alt REQUIRE_AUTH=true
    GW->>JWKS: signing key
    GW->>GW: verify JWT
    GW->>RBAC: GET /v1/subjects/{sub}/access
    RBAC-->>GW: actions, grants, denies
  else REQUIRE_AUTH=false
    GW->>GW: local caller, grant rr
  end
  GW->>GW: authorize product
  GW->>Lake: published_manifest
  GW->>Store: record or PublishedView
  GW->>GW: require read on record labels
  GW-->>Caller: record and projectionVersion
```

A missing or invalid token returns 401. A product-scope or label miss returns 403. Local and test processes keep `REQUIRE_AUTH=false`.

## Local cluster deploy

`scripts/local-build.sh` builds `red-rover/graph:local`, imports it into `k3d-<CLUSTER_NAME>-server-0`, applies `deploy/local`, restarts the three Deployments, and waits up to 180 seconds each.

Local processes use ClickHouse and MinIO. Auth is off (`REQUIRE_AUTH=false`). NodePorts expose gateway 30081, projector 30082, runtime 30083. Projector and runtime stay unauthenticated in local and cluster profiles.

## Image promotion

```mermaid
sequenceDiagram
  participant GH as promote workflow
  participant ECR
  participant GitOps as red-rover-gitops
  GH->>GH: ruff and pytest
  GH->>ECR: push linux/arm64 graph-sha
  GH->>ECR: scan gate CRITICAL and HIGH
  GH->>GitOps: pin three image lines and open PR
```

Flux applies the merge. The workflow never receives a kubeconfig.

## Release

A `v*` tag runs pytest, assumes `AWS_ROLE_ARN`, and pushes `graph-<tag>` and `graph-<sha>` to the tenant ECR repository. Release does not open a GitOps PR. Promote also runs on `v*` tags.
