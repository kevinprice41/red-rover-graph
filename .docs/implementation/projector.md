# Projector

`Projector` turns lake documents into loom rows and moves the generation pointer. `rebuild()` calls `project_all()`.

## Full projection

`project_all`:

1. For each factory release, `project_foundation(release)`.
2. For each platform revision, `project_platform(revision)`.
3. For each product id, `project_product(product_id)`.

Factory releases are the third path segment under `documentation/foundation/` except `platform`. Platform revisions are the fourth segment under `documentation/foundation/platform/`. Product ids are scopes of keys whose collection is `product`.

## Incremental projection

`project_changes(keys)` classifies each key:

- Skip keys with fewer than four segments, keys whose first segment is not `documentation`, keys whose second segment is not `products`, `foundation`, `platform`, `clients`, or `industries`, keys with empty, `.`, or `..` segments, `README.md`, and `/ontology/reference/`.
- `documentation/foundation/platform/<revision>/...` marks that platform revision.
- Other keys mark `parts[2]` on `parts[1]`.

Then it reprojects marked foundation releases and platform revisions. If any foundation, platform, client, or industry scope changed, every product whose pin matches that scope is marked. Marked products with a pin are reprojected. A marked product with no pin whose current pointer is not already `retired` has `current.json` rewritten with `status: retired`.

HTTP `POST /project?productId=` synthesizes the single key `documentation/products/<id>/product.md`.

## Foundation and platform

`project_foundation` loads that release ontology and parses `documentation/foundation/<release>/`. Documents whose collection is `contracts` are dropped. Those contracts belong to platform projection.

`project_platform` parses `documentation/foundation/platform/<revision>/` with the projector's default foundation ontology.

## Product

`project_product`:

1. Reads the product pin from `product.md`: `factoryRelease`, `platformRevision`, `designSystem`, `clientId`, `industryId`.
2. Loads foundation ontology for the pin release and the merged product ontology.
3. Parses product prefix, pinned foundation prefix, and pinned platform prefix when `platformRevision` is set.
4. Keeps documents whose scope is the product or whose corpus is `foundation`.
5. If `designSystem` is set, loads `documentation/clients/<client>/design-system/<system>.md`, parses it as `documentation/products/<product>/design-system/<system>.md`, then restores `address.key` to the client source key. Missing source raises `KeyError`. Invalid or duplicate address raises `ValueError`. Client and system ids must match `[A-Za-z0-9_-]+`.
6. Publishes only product-corpus documents for that product. The catalog used for edge resolution is the full parsed set, including foundation.

## Publish

`_publish` lists foreign markdown keys under the corpus prefix and records `path.foreign`.

For each document it writes a record, including `labels` copied from the parsed document, structural `partOf` edges (product documents to the product hub, children to the parent), resolved asserted edges, and Implementation `code_index` rows. Published `records.ndjson` includes those labels.

Implementation digest check runs when `sourceSha256` is set, is not `pending` or `local`, and `lake_root` is truthy. The default `LAKE_ROOT` is `examples`, so the check runs on a normal process. It reads `LAKE_ROOT / path` from the local filesystem and compares content hashes. A mismatch records hold finding `code.digest`. The check does not read the S3 lake.

Hold codes: `reference.foundation`, `conformance.platform`, `conformance.archetype`, `code.digest`.

| Status | Condition |
| --- | --- |
| `held` | any hold finding |
| `ready_with_findings` | other findings |
| `ready` | no findings |

A held publish writes `held.json` and returns `published: false` with the previous pointer.

Input digest is SHA-256 of format 2, upstream pins, product pin, ontology, embedding model, sorted source key/hash pairs, and findings.

If the previous pointer is not retired and the digest matches, and every document id already exists in the store for that generation, publish returns `unchanged`. If the digest matches but store rows are missing, the same generation is rewritten and the result is `restored`.

A new generation writes `attempt.json` before table writes so a crash cannot recycle row keys. Next generation is `max(current.generation, attempt.generation) + 1`.

Successful publish writes generation NDJSON, optional ontology JSON, `manifest.json`, and `current.json`. The pointer omits `sources` and keeps `findings`.

## Edge resolution

Targets expand as:

| Token | Result |
| --- | --- |
| `doc:...` | used as-is. Foundation namespace is `platform-<scope>` when the pin platform revision matches, otherwise `foundation-<scope>` |
| `foundation:<local>` | `PLAT-` locals resolve to the platform revision. Otherwise factory id, unless the factory id is missing from the index and the platform id is present |
| `Class.local` with uppercase first character | hub id in the document corpus and scope |
| product token `product` | product hub |
| other | hub id in the document corpus and scope |

Unresolved targets become `<docPrefix>:unresolved:<token>` and record `reference.unresolved`. A foundation-hop predicate with a pin and an unresolved target also records hold `reference.foundation`.

`usesTechnology` or `deployedTo` with a pin records hold `conformance.platform` when platform contract ids exist, the target is not one of those ids, and the target contains `PLAT-`.

`conformsTo` records hold `conformance.archetype` when the target document has an `archetypes` table and the source envelope `archetype` is absent from that table.

## Queue consume

`consume_queue_once` returns 0 when `QUEUE_URL` is empty. Otherwise it long-polls SQS for up to 5 messages, wait 10 seconds, visibility 60 seconds. It accepts S3 event records (`Records[].s3.object.key`, URL-decoded) or a bare `key`. It calls `project_changes` under the projector lock, then deletes each message. The return value is the number of keys, not the number of messages.

## Parse cache

`_parse_cached` is an LRU of 2048 entries keyed by key, body, version, bucket, and a JSON contract of classes and predicates. `_contract` caches 16 contracts.
