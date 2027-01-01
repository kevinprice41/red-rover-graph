# Registry

`src/redrover_graph/registry.py` lists components, agents, skills, solutions, tools, workflows, and scripts from the published generation. The harness executable catalog is a separate registry in `red-rover-agent-harness`. This module is the knowledge listing the gateway serves.

## Classes and kinds

Registry classes are the union of `REGISTRY_KINDS`. See [identity.md](identity.md).

## Bands and layers

| Record | Layer | Band |
| --- | --- | --- |
| `doc:product:...` | `customer` | `solution` |
| foundation id whose anchor key contains `/platform/`, or whose scope starts with `env-`, or whose local id starts with `PLAT-` | `foundation` | `installed` |
| other foundation ids | `foundation` | `factory` |

## Query scope

`in_query_scope`:

- Customer or solution records require a product id and a hub prefix `doc:product:<productId>:`.
- With a pin, factory band requires scope equal to `factoryRelease`. Installed band requires scope equal to `platformRevision`.
- Otherwise foundation ids are in scope.

`resolve_query_scope` accepts scopes `foundation`, `platform`, `customer`, `factory`, `installed`, `solution`, `product`. Customer, solution, and product scopes require `productId`. Scope `platform` or `foundation` defaults layer to `foundation`. Scope `customer` defaults layer to `customer`. A band scope defaults the band. Without a product id, layer defaults to `foundation`. Layer `platform` becomes `foundation`.

Allowed layers: `foundation`, `customer`. Allowed bands: `factory`, `installed`, `solution`.

## Listing

`list_registry` filters:

- type in the kind's class set, or any registry class
- status not `superseded`
- lexical match on id, name, type, harnessId, job, instruction, stage
- layer and band after scope resolve
- stage: if the record has `stage`, it must match; if it has no stage, the kind must be in the stage `registryKinds`

Results sort by layer, band, kind, id. Each entry is `public_entry`: id, kind, layer, band, type, name, status, view, harnessId, stage, generation.

## Record sources

Product records come from `store.records(generation, product_id)` with prefix `doc:product:<productId>:`. Foundation records come from `latest_foundation_records`, which walks `store.record_rows` and keeps the highest generation per foundation id, skipping child rows.

`PublishedView.record_rows` is keyed by hub id from the published NDJSON files, so registry listing on a published product read uses those rows.

`lookup_record` reads the store at the requested generation, then falls back to the latest foundation row.

## Gateway tools

`query_registry` returns product id, generation, scope (default `product` when a product id is set, otherwise `foundation`), filters, pin, and entries.

`get_registry_entry` requires `id` or `hubId`. A bare local id with a product becomes `doc:product:<productId>:<id>`. Lookup tries the store, then product, pinned factory, and pinned platform candidates, then any latest foundation id ending in `:<local>`. The record must be in query scope and must be a registry class. Edges are resolved registry predicates `enhances`, `employs`, `maySelect`, `permits`, `extends`, `uses`, `dependsOn`, `references`, `targets` that touch the hub. Foundation entries also collect matching edges from `store.edge_rows`, skipping other products.

A foundation-only caller that names a product is rejected with `AccessError`. Customer scope without a product id is rejected. `query_registry` omits entries the caller cannot query. `get_registry_entry` raises `AccessError` when the record is outside query scope or the caller cannot `read` it.
