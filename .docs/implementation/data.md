# Data

Record shapes written and read by the current processes.

## Hub record

```json
{
  "id": "doc:product:product-b:REQ-02",
  "type": "Requirement",
  "view": "product",
  "generation": 1,
  "namespace": "product-product-b",
  "name": "...",
  "status": "approved",
  "anchor": {
    "bucket": "local",
    "key": "documentation/products/product-b/requirements/REQ-02.md",
    "versionId": "sha256:...",
    "contentHash": "sha256:..."
  },
  "children": [],
  "acceptance": [],
  "labels": [
    "rr:product:product-b",
    "rr:product:product-b:hub",
    "rr:product:product-b:hub:requirements",
    "rr:class:product"
  ]
}
```

Scalar envelope fields are copied onto the record. Table sections become list fields. Product records also store `factoryRelease` and `platformRevision` when the class is `Product`. Projection writes resolved `labels`. A record with no stored labels receives hub defaults at gateway read time.

Child rows stored beside records have `id`, `parent`, `table`, and `fields`. `records()` excludes them.

## Edge

```json
{
  "subject": "doc:product:product-b:FLOW-02",
  "relation": "specifies",
  "object": "doc:product:product-b:REQ-02",
  "origin": "frontmatter",
  "site": "frontmatter.specifies[0]",
  "alsoFrom": [],
  "resolved": true,
  "generation": 1,
  "anchor": {"key": "...", "versionId": "..."},
  "view": "product"
}
```

Unresolved objects are rewritten to `<docPrefix>:unresolved:<token>`. Structural edges use origin `structural` and site `path` or `table.<name>`.

## Chunk

`{"id": "<hub>", "generation": 1, "text": "<body>"}`. Published `chunks.ndjson` stores `id` and `text` without generation.

## Code index

`{"id", "generation", "revision", "path", "symbol", "sourceSha256"}` for Implementation documents.

## Projection manifest and pointer

Manifest fields: corpus, scope, generation, status, factoryRelease, platformRevision, publishedAt, documentCount, edgeCount, unresolvedCount, findingCount, findings, embeddingModel, ontology pin, sources, upstream, inputDigest.

Pointer is the manifest without `sources`, and it keeps `findings`.

Ontology pin: factoryRelease, foundationVersion, foundationVersions, foundationObjectPins, source. Product pins also store productObjects, productKey, scopeOntologies.

Upstream: `{"foundation": {"scope", "generation"}, "platform": {"scope", "generation"}}` when those pointers exist.

Statuses: `ready`, `ready_with_findings`, `held`, `retired`.

## Finding

Parse and projection findings: `code`, `subject`, `statement`, `evidence`.

Derived findings add `finding_id`, `environment_id`, `product_id`, `generation`, `status` (`open`), `recorded_at`.

## Assertion

`assertion_id`, `environment_id`, `product_id`, `generation`, `named_graph` (`derived:<product>:<generation>`), `subject`, `predicate`, `object`, `derivation`, `evidence`, `recorded_at`.

## Validation

`environment_id`, `product_id`, `generation`, `conforms`, `report`, `recorded_at`.

## Observation

`observation_id`, `environment_id`, `product_id`, `kind`, `subject`, `predicate`, `object`, `evidence_ref`, `observed_at`.

Cluster kind is `ingress` or `workload`. Audit kind is `audit-decision`.

## ClickHouse tables

Created by GitOps, not by this repository:

| Table | Engine order |
| --- | --- |
| `loom.records` | `(generation, id)` |
| `loom.edges` | `(generation, subject, predicate)` |
| `loom.chunks` | `(generation, id)` |
| `loom.code_index` | `(generation, id)` |
| `knowledge.assertions` | environment, product, generation, named graph, subject, predicate |
| `knowledge.observations` | environment, kind, subject, observed_at. TTL 90 days |
| `knowledge.findings` | environment, product, generation, code, subject |
| `knowledge.validations` | environment, product, generation |

## Product pin

Read from `product.md` envelope: `factoryRelease`, `platformRevision`, `designSystem`, `clientId`, `industryId`.

## Example products

| Product | Factory | Platform | Client | Industry |
| --- | --- | --- | --- | --- |
| `product-a` | `2026.12` | `env-184` | `CLI-01` | `IND-01` |
| `product-b` | `2026.12` | `env-184` | `CLI-02` | `IND-02` |
