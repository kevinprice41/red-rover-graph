# Gateway

The gateway is the read path. `Gateway.call` rejects tools outside `READ_TOOLS` with `PermissionError`, authenticates, authorizes the product, resolves the published generation, and dispatches the method named by the tool. Every read tool then applies the caller access loaded during authentication.

When a product id is present, `published_manifest` supplies the generation. A future generation or an unpublished historical generation raises `KeyError`. If the manifest has `upstream`, the reader store becomes `PublishedView`. Successful product-scoped results include `projectionVersion` and `generation`.

`query_registry` and `get_registry_entry` receive the caller. Other tools read `reader._caller` for access.

The gateway constructs an in-process `SemanticRuntime`. `RUNTIME_URL` is unused.

```mermaid
sequenceDiagram
  participant Caller
  participant GW as Gateway
  participant Auth
  participant Store
  Caller->>GW: POST /v1/tools/{tool}
  GW->>Auth: authenticate, JWKS, RBAC access
  GW->>GW: authorize product
  GW->>Store: load candidate records
  GW->>GW: keep records allowed for query or read
  GW-->>Caller: filtered result
```

## Access helpers

`_access` returns the caller access. With auth off it returns local access (`grants=["rr"]`, every action). With auth on and no access, it raises `AccessError("access miss")`.

A record is query-visible when `query` or `read` covers every label. A record is read-visible when `read` covers every label. Missing stored labels are filled by `ensure_record_labels` from the hub id and lake key. See [documents.md](documents.md).

`_require_read` raises `AccessError("caller access does not cover the requested labels")` when the record is not read-visible.

`_require_query_hub` raises the same `AccessError` when the start hub is not query-visible.

`_filter_edges` keeps an edge only when both subject and object are query-visible. `_filter_findings` keeps a finding with an empty subject, or a subject that is query-visible. `_filter_sparql` drops a result row when any binding names a hub that is not query-visible.

## Scope helpers

Most tools require `productId`. Missing product id raises `ValueError("productId is required")`. Missing or retired current pointer without an explicit generation raises `KeyError`. A hub id that does not start with `doc:` becomes `doc:product:<productId>:<id>`.

`query_registry` and `get_registry_entry` may omit product id. Customer scopes then raise `ValueError`. Foundation listing uses generation `0` unless the caller passes one.

`get_ontology` may omit product id.

## Tools

### `get_document`

Returns the visible record. Requires `read` on that record. `includeBody` or `format=markdown` adds `body` from the lake object at the record anchor key and version. `format=jsonld` adds `jsonld`. JSON-LD edges omit objects the caller cannot query.

### `get_structure`

Requires `read` on the record. Returns `id` and every record field whose value is a list.

### `get_neighborhood`

Requires `predicates` or `vocabulary`. A denied start hub raises `AccessError`. Hops default to 2 and clamp to 1–3. Walks resolved edges in both directions. Returned edges omit any edge that touches a denied node.

### `traverse`

Requires `predicate`. A denied start hub raises `AccessError`. Transitive walk uses 8 hops only when `transitive` is true and the predicate is in `TRANSITIVE` (`dependsOn`). Otherwise 1 hop. Returned edges omit denied nodes.

### `continue_in_foundation`

A denied start hub raises `AccessError`. Requires a foundation-hop predicate. Returns edges from the hub with that predicate and the target record from the product generation or the latest foundation row. A target is omitted when the start hub or the target is not query-visible.

### `get_symbol`

Requires `read` on the record. Returns the record, resolved `implements` edges from that hub after edge filtering, and `revision`.

### `coverage`

Product-scoped. Lists approved requirements with no `specifies` object, approved requirements with no `verifies` object, and foundation Decision records that are not a `conformsTo` object. Each of those lists keeps only query-visible records. Pointer findings with code `code.digest` are returned as stored on the pointer.

### `get_validation`

Returns pointer findings and derived findings after `_filter_findings`. Derived findings and validation are included only when `derived` is `ready`: a validation row exists and either the pointer has no `publishedAt` or `validation.recorded_at >= publishedAt`. Otherwise `derived` is `pending` and derived lists are empty.

### `get_context`

Requires `read` on the record. Returns JSON-LD for the record. Edges omit objects the caller cannot query. `includeBody` adds markdown.

### `query_sparql`

The first token must be `SELECT`, `ASK`, `CONSTRUCT`, `PREFIX`, or `BASE`. PREFIX/BASE queries must still contain SELECT, ASK, or CONSTRUCT. Keywords `INSERT`, `DELETE`, `LOAD`, `CLEAR`, `DROP`, `SERVICE`, `CREATE`, `MOVE`, `COPY`, `ADD` are rejected when they appear as padded tokens. The query then runs on the in-process runtime. Result rows that bind a denied hub id are dropped. SPARQL has no start-hub argument.

### `search`

Lexical search on the store or published chunks. Hits whose hub is not query-visible are dropped. Optional `stage` filters remaining hits whose collection is in the stage read set or whose record `stage` matches. Optional `collection` filters by `record_collection`. A published product root resolves to collection `product`, so `collection=product` and a stage filter can return that root when the lexical query matches.

### `query_stage`

Returns the stage contract and documents in that stage's read collections, excluding child rows. Product and foundation ids are kept. The requested product root is included with collection `product`. Documents the caller cannot query are omitted. See [stages.md](stages.md).

### `get_ontology`

Requires `query` or `read` on `rr:class:product`, or `query` or `read` on `rr:foundation`. Otherwise raises `AccessError("caller access does not cover the requested labels")`. A grant that covers only a nested product hub label does not satisfy this check. See [ontology.md](ontology.md). Ontology errors become `ValueError`.

### `analyze_impact`

A denied start hub raises `AccessError`. Hops default to 4 and clamp to 1–8. Walks resolved edges in both directions. Denied nodes are removed from the affected set. Returned edges omit denied nodes. Returns affected records, grouping by view, and unique edges.

### `get_provenance`

Requires `read` on the record. Returns anchor, pointer ontology pins, factory release, platform revision, derived findings for that subject, and flattened evidence.

### `query_registry` and `get_registry_entry`

See [registry.md](registry.md). `query_registry` drops entries whose hub is not query-visible. `get_registry_entry` requires `read` on the record and filters returned edges.

## Published view

`PublishedView` reads `records.ndjson`, `links.ndjson`, and `chunks.ndjson` from the product generation prefix and each upstream band prefix. `records` and `edges` ignore the generation and product arguments and return every row from those files. `record` looks up by hub id. Search falls back to the underlying store when a chunks file is missing.

`published_manifest` rejects empty, `.`, `..`, or slash product ids. Current pointer status `retired` without an explicit generation is missing. Historical generations must be between 1 and the current generation and must have status `ready` or `ready_with_findings`.

## SPARQL helper

`sparql_allowed` checks only the padded forbidden keywords. The gateway tool uses the stricter first-token check plus that helper's keyword list.

## Visibility

A product hub that does not contain `:<productId>:` raises `AccessError`. Foundation records are visible through `lookup_record`, which falls back to the latest foundation row when the requested generation misses. After product visibility, label access still applies.
