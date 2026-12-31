# Gateway

The gateway is the read path. `Gateway.call` rejects tools outside `READ_TOOLS` with `PermissionError`, authenticates, authorizes the product, resolves the published generation, and dispatches the method named by the tool.

When a product id is present, `published_manifest` supplies the generation. A future generation or an unpublished historical generation raises `KeyError`. If the manifest has `upstream`, the reader store becomes `PublishedView`. Successful product-scoped results include `projectionVersion` and `generation`.

`query_registry` and `get_registry_entry` receive the caller. Other tools do not.

The gateway constructs an in-process `SemanticRuntime`. `RUNTIME_URL` is unused.

## Scope helpers

Most tools require `productId`. Missing product id raises `ValueError("productId is required")`. Missing or retired current pointer without an explicit generation raises `KeyError`. A hub id that does not start with `doc:` becomes `doc:product:<productId>:<id>`.

`query_registry` and `get_registry_entry` may omit product id. Customer scopes then raise `ValueError`. Foundation listing uses generation `0` unless the caller passes one.

`get_ontology` may omit product id.

## Tools

### `get_document`

Returns the visible record. `includeBody` or `format=markdown` adds `body` from the lake object at the record anchor key and version. `format=jsonld` adds `jsonld`.

### `get_structure`

Returns `id` and every record field whose value is a list.

### `get_neighborhood`

Requires `predicates` or `vocabulary`. Hops default to 2 and clamp to 1–3. Walks resolved edges in both directions.

### `traverse`

Requires `predicate`. Transitive walk uses 8 hops only when `transitive` is true and the predicate is in `TRANSITIVE` (`dependsOn`). Otherwise 1 hop.

### `continue_in_foundation`

Requires a foundation-hop predicate. Returns edges from the hub with that predicate and the target record from the product generation or the latest foundation row.

### `get_symbol`

Returns the record, resolved `implements` edges from that hub, and `revision`.

### `coverage`

Product-scoped. Lists approved requirements with no `specifies` object, approved requirements with no `verifies` object, foundation Decision records that are not a `conformsTo` object, and pointer findings with code `code.digest`.

### `get_validation`

Returns pointer findings always. Derived findings and validation are included only when `derived` is `ready`: a validation row exists and either the pointer has no `publishedAt` or `validation.recorded_at >= publishedAt`. Otherwise `derived` is `pending` and derived lists are empty.

### `get_context`

Returns JSON-LD for the record. `includeBody` adds markdown.

### `query_sparql`

The first token must be `SELECT`, `ASK`, `CONSTRUCT`, `PREFIX`, or `BASE`. PREFIX/BASE queries must still contain SELECT, ASK, or CONSTRUCT. Keywords `INSERT`, `DELETE`, `LOAD`, `CLEAR`, `DROP`, `SERVICE`, `CREATE`, `MOVE`, `COPY`, `ADD` are rejected when they appear as padded tokens. The query then runs on the in-process runtime.

### `search`

Lexical search on the store or published chunks. Optional `stage` filters hits whose collection is in the stage read set or whose record `stage` matches. Optional `collection` filters by `record_collection`.

### `query_stage`

Returns the stage contract and documents in that stage's read collections, excluding child rows. Product and foundation ids are kept. See [stages.md](stages.md).

### `get_ontology`

See [ontology.md](ontology.md). Ontology errors become `ValueError`.

### `analyze_impact`

Hops default to 4 and clamp to 1–8. Walks resolved edges in both directions. Returns affected records, grouping by view, and unique edges.

### `get_provenance`

Returns anchor, pointer ontology pins, factory release, platform revision, derived findings for that subject, and flattened evidence.

### `query_registry` and `get_registry_entry`

See [registry.md](registry.md).

## Published view

`PublishedView` reads `records.ndjson`, `links.ndjson`, and `chunks.ndjson` from the product generation prefix and each upstream band prefix. `records` and `edges` ignore the generation and product arguments and return every row from those files. `record` looks up by hub id. Search falls back to the underlying store when a chunks file is missing.

`published_manifest` rejects empty, `.`, `..`, or slash product ids. Current pointer status `retired` without an explicit generation is missing. Historical generations must be between 1 and the current generation and must have status `ready` or `ready_with_findings`.

## SPARQL helper

`sparql_allowed` checks only the padded forbidden keywords. The gateway tool uses the stricter first-token check plus that helper's keyword list.

## Visibility

A product hub that does not contain `:<productId>:` raises `AuthError`. Foundation records are visible through `lookup_record`, which falls back to the latest foundation row when the requested generation misses.
