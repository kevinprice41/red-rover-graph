# Store

`open_store` returns `ClickHouseStore` when `STORE_BACKEND=clickhouse`, otherwise `MemoryStore`. Both implement the same protocol.

## Memory store

In-process maps protected by a lock:

| Map | Contents |
| --- | --- |
| `record_rows` | Records and child rows |
| `edge_rows` | Edges |
| `chunk_rows` | Document body text |
| `code_rows` | Implementation code index |
| `observation_rows` | Observations |
| `assertion_rows` | Derived assertions |
| `finding_rows` | Derived findings |
| `validation_rows` | Validation by `(product_id, generation)` |

`put_record` stores the record and each child under `child_key`. `records()` returns rows for the generation that have no `parent` field. With a product id, it keeps `doc:product:<id>:` and `doc:foundation:` ids.

`edges()` with a product id keeps edges whose subject is that product or foundation.

`search` is a lowercase substring match on chunk text or hub id. Hits are `{id, snippet}` with snippet length 240. Product filter keeps ids that contain the product id or start with `doc:foundation:`.

`replace_derived` drops prior assertions and findings for that product and generation, then inserts the new payload and validation.

`ping` always returns true. `ensure_schema` is a no-op.

## ClickHouse store

`ClickHouseStore` subclasses `MemoryStore`. Writes go to memory and ClickHouse. Reads hydrate ClickHouse into a fresh memory map, then use the memory readers.

Client: `clickhouse-connect` with host, port, user, password. Queries, inserts, and commands take a client lock.

### Schema gate

Users `loom_writer`, `knowledge_writer`, and `knowledge_reader` must see the four loom tables. Users `knowledge_writer` and `knowledge_reader` must also see the four knowledge tables. Missing tables raise `RuntimeError` naming the GitOps migrate Job.

This repository does not create tables. GitOps Job `clickhouse-migrate` applies `002_loom.sql` and `003_knowledge.sql`.

### Hydrate

Every read method calls `_hydrate_cache`. Hydrate:

1. Loads `SELECT payload FROM loom.records` and `loom.edges`.
2. Loads `loom.chunks` id, generation, text.
3. For knowledge users, loads observations, findings, assertions, and validations.
4. Replaces the in-memory maps.

`loom.code_index` is inserted by `put_code` and is not selected during hydrate. After a hydrate, `code_rows` is empty.

Observation hydrate assigns a new `observation_id` uuid on every load. The ClickHouse observation id is not kept.

Finding hydrate skips duplicate `finding_id` values. Validation hydrate keeps the newest `recorded_at` per product and generation.

### Writes

| Method | Table | Columns |
| --- | --- | --- |
| `put_record` | `loom.records` | key, id, generation, product_id, namespace, payload JSON, recorded_at |
| `put_edge` | `loom.edges` | key, subject, predicate, object, generation, product_id, payload JSON, recorded_at |
| `put_chunk` | `loom.chunks` | key, id, generation, text, recorded_at |
| `put_code` | `loom.code_index` | id, generation, revision, payload JSON, recorded_at |
| `replace_derived` | `knowledge.assertions`, `knowledge.findings`, `knowledge.validations` | ALTER DELETE by product and generation, then insert |
| `append_observation` | `knowledge.observations` | observation_id, environment_id, product_id, kind, subject, predicate, object, evidence_ref, observed_at |

Product id on loom rows is the third hub segment for product ids and empty for foundation ids.

`replace_derived` interpolates `product_id` into the ALTER DELETE SQL.

Decision observe queries `audit.otel_logs` through the same client.

## Process users

| Process | Cluster and local user | Tables required |
| --- | --- | --- |
| projector | `loom_writer` | loom |
| runtime | `knowledge_writer` | loom and knowledge |
| gateway | `knowledge_reader` | loom and knowledge |

GitOps grants: `loom_writer` can create and write `loom.*`; `knowledge_writer` can write `knowledge.*` and select `loom.*`; `knowledge_reader` can select loom and knowledge.

## Memory versus ClickHouse across processes

Separate source processes with `STORE_BACKEND=memory` do not share rows. A gateway started after a one-shot `project` sees an empty memory store. ClickHouse is the shared store for local Kubernetes and the cluster.
