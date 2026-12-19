# Knowledge data plane

ClickHouse is the store for the projection and for the engine’s conclusions. One installation in namespace `data` holds the databases below. Document bytes stay in the document buckets.

![Data plane](visuals/data-plane.svg)

## 1. Databases

| Database | Contents | Writer | Readers |
| --- | --- | --- | --- |
| `loom` | Records, asserted edges, chunks, code-index registrations | `loom_writer` | `knowledge_writer`, `knowledge_reader` |
| `loom_telemetry` | Projector operational telemetry | `loom_writer` | `knowledge_reader` |
| `knowledge` | Observations, validation reports, inferred triples, findings | `knowledge_writer` | `knowledge_reader` |
| `audit` | Decision logs, including the runtime’s violation line | `audit_writer` | `knowledge_writer` (select) |

`grafana` and `exporter` have no grant on `loom` or `knowledge`. User `backup` is the only user that can `BACKUP` or `RESTORE`.

GitOps Job `clickhouse-migrate` creates `loom` and `knowledge` on deployment. The processes require those tables. They do not create schema on startup. The numbered SQL files live in `red-rover-gitops` under `platform/instances/clickhouse/migrations/`.

## 2. Engine tables

Engine tables are MergeTree. The replace procedure is a delete of that generation’s rows and an insert of the new set. Consistency is the validation row written last.

### `knowledge.assertions`

Order key: `(environment_id, product_id, generation, named_graph, subject, predicate)`.

### `knowledge.observations`

Order key: `(environment_id, kind, subject, observed_at)`. Retention is 90 days.

### `knowledge.findings`

Order key: `(environment_id, product_id, generation, code, subject)`.

### `knowledge.validations`

Order key: `(environment_id, product_id, generation)`. Derived tools are ready when `recorded_at` is at or after `publishedAt`.

## 3. Pointer and cache

```text
documentation/projections/product/{productId}/current.json
```

The generation directory holds the manifest of source version ids and hashes, plus `records.ndjson` and `links.ndjson`. Those files are a cache. Rebuilding `loom` reads the source versions named in the manifest.

## 4. Hydration scratch

The runtime scratch directory is an empty volume, capped at 2Gi. The job deletes it before exit. The pod has no persistent claim for the graph.

`HYDRATION_MAX_TRIPLES` defaults to 200000.

## 5. Backup and rebuild

```mermaid
flowchart LR
  buckets["foundation/ and products/"] --> pins["Read each product.md pin"]
  pins --> factory["Project factory releases"]
  factory --> plat["Project platform revisions"]
  plat --> products["Project products"]
  products --> pointer["Write the generation pointer"]
  pointer --> derive["Recompute the derived set"]
```

When `loom` is empty, rebuild from the lake:

1. Read `documentation/foundation/` and `documentation/products/`.
2. Load each product’s pin.
3. Project foundation releases, then platform revisions, then products.
4. Write the pointer only when foundation targets still resolve.
5. Let the runtime recompute the derived set.

```sh
python -m redrover_graph rebuild
```

## 6. What stays out

| Data | Where it stays |
| --- | --- |
| Markdown, ontology YAML and Turtle | Document buckets |
| Source code | The repository named on the service |
| Product event streams | `product` |
| Prompts and completions | Outside this plane |
