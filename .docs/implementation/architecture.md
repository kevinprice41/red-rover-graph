# Architecture

Three long-lived processes share one image. The process argument selects the role. Two one-shot CLI commands project without serving HTTP.

| Process | Command | HTTP | Writes |
| --- | --- | --- | --- |
| Projector | `python -m redrover_graph projector` | `/healthz`, `/readyz`, `/metrics`, `POST /project`, `POST /rebuild` | Loom rows and lake projection objects |
| Semantic runtime | `python -m redrover_graph runtime` | `/healthz`, `/readyz`, `/metrics`, `POST /recompute`, `POST /sparql`, `POST /observe` | Knowledge findings, assertions, validations, observations |
| Semantic gateway | `python -m redrover_graph gateway` | `/healthz`, `/readyz`, `/metrics`, `POST /v1/tools/{tool}`, `POST /v1/sparql`, `POST /mcp` | Nothing in the graph |
| Rebuild | `python -m redrover_graph rebuild` | none | Same as `project_all()` |
| Project | `python -m redrover_graph project` | none | Same as `project_all()` |

`rebuild()` on `Projector` calls `project_all()`. The two one-shot commands do the same work.

```mermaid
flowchart TB
  subgraph lake [Document lake]
    Found["documentation/foundation/"]
    Plat["documentation/foundation/platform/"]
    Prod["documentation/products/"]
    Scope["documentation/clients/ and industries/"]
    ProjKeys["documentation/projections/"]
  end

  subgraph projector [Projector process]
    Parse["parse_document"]
    Publish["_publish"]
  end

  subgraph store [Store]
    Loom["loom records, edges, chunks, code"]
    Know["knowledge findings, assertions, validations, observations"]
  end

  subgraph runtime [Runtime process]
    Hydrate["hydrate RDF"]
    Shacl["SHACL + OWL-RL"]
    Rec["reconcile"]
  end

  subgraph gateway [Gateway process]
    Tools["read tools"]
    InProc["in-process SemanticRuntime"]
  end

  Found --> Parse
  Plat --> Parse
  Prod --> Parse
  Scope --> Parse
  Parse --> Publish
  Publish --> Loom
  Publish --> ProjKeys
  Loom --> Hydrate
  ProjKeys --> Hydrate
  Hydrate --> Shacl --> Rec --> Know
  Tools --> Loom
  Tools --> Know
  Tools --> InProc
  InProc --> Hydrate
```

## In-process wiring

Each process constructs its own lake and store from `Settings`.

- `Projector` opens the lake, opens the store, and loads the default factory ontology.
- `SemanticRuntime` opens the lake, opens the store, and loads the default factory ontology.
- `Gateway` opens the lake, opens the store, and constructs `SemanticRuntime(settings, lake, store)` in the same process. `query_sparql` calls `self.runtime.query`.

HTTP apps construct a new store. The projector HTTP app reuses the projector instance passed from `cli.py`, so the HTTP handlers and the daemon loop share one `Projector` and one lock. The runtime HTTP app constructs its own `SemanticRuntime`. The runtime daemon loop constructs a second `SemanticRuntime`. With `STORE_BACKEND=memory`, those two runtime stores are separate. With ClickHouse, both hydrate from the same tables.

The gateway HTTP app constructs one `Gateway`. Tests that share a memory store pass the same store into projector, runtime, and gateway. Separate HTTP processes do not share memory stores. `tests/test_http.py` records that a gateway REST call after a projector HTTP project can return 200 or 404.

## Lake and store selection

`Settings.uses_s3` is true when `FOUNDATION_BUCKET` or `PRODUCT_BUCKET` is non-empty. `open_lake` then returns `S3Lake`. Otherwise it returns `FilesystemLake(settings.lake_root)`.

`open_store` returns `ClickHouseStore` when `STORE_BACKEND=clickhouse`. That constructor calls `ensure_schema()`, which requires the GitOps tables and hydrates them. Any other backend returns `MemoryStore`.

## What the projector publishes

For each factory release, platform revision, and product, `_publish` writes:

1. Loom records, chunks, edges, and Implementation `code_index` rows.
2. Lake objects under `documentation/projections/<corpus>/<scope>/<generation>/`: `records.ndjson`, `links.ndjson`, `chunks.ndjson`, optional `ontology.json`, `manifest.json`.
3. Pointer `documentation/projections/<corpus>/<scope>/current.json` when the generation is not held.

Product manifests record `upstream.foundation` and `upstream.platform` from the current pointers of the pinned factory release and platform revision. Runtime and gateway wrap the store in `PublishedView` when the product manifest has `upstream`, so reads come from those NDJSON partitions.

## What the runtime derives

`recompute` hydrates records, resolved edges, and latest observations into an RDF graph, runs SHACL against `shapes.ttl`, expands OWL-RL, reconciles findings, and calls `store.replace_derived`. Scratch lives under `SCRATCH_DIR/<product>-<generation>` and is deleted after the job.

## What the gateway reads

Every tool call authenticates, optionally authorizes a product, resolves the published generation, dispatches a method named after the tool, and filters by caller access. Unknown tools raise `PermissionError`. Token failures raise `AuthError`. Product-scope, RBAC, and label misses raise `AccessError`. Missing records raise `KeyError`. Bad arguments raise `ValueError`.

The cluster service is `semantic-gateway.foundations.svc:8080`. There is no public ingress in this repository or in the GitOps knowledge instance.

## Ownership

| Repository | Owns |
| --- | --- |
| `red-rover-graph` | Engine source, tests, example corpus, image, local Kubernetes profile |
| `red-rover-gitops` | Namespace `foundations`, Deployments, NetworkPolicy, ClickHouse, Job `clickhouse-migrate` |
| `red-rover-platform` | Document buckets, change queue, Pod Identity, ECR, cluster |

## Process isolation

Projector is the only writer that moves `current.json`. Cluster and local profiles keep it at one replica. Runtime and gateway are also one replica in both profiles. None of these pods take a persistent volume. Scratch is emptyDir.
