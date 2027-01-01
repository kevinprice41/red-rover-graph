# Product root stage collection

## Requirements overview

Discovery, Design, and Architecture each include `product` in their stage read lists. A published product root lives at `documentation/products/<product>/product.md`. Callers can already read that hub by id. Stage listing and collection-filtered search omit it, because collection resolve treats the parent directory as the collection. For `product.md` that parent directory is the product id.

Pull request 1 records the miss on Product B and proposes using the existing identity parser. This design takes that requirement onto current `main` after [`001`](../001/design.md):

1. A recognized lake key resolves to `Address.collection` from `parse_key`.
2. `query_stage` returns the requested product root once, with collection `product`.
3. `search` with `stage` or `collection=product` uses the same resolve.
4. Unrecognized keys keep the current directory, registry, and local-id fallbacks.
5. `001` claim filtering still decides whether the caller may see that root.
6. Stage read lists stay unchanged. Records that are absent for other reasons stay a separate review.

The product root carries factory release, platform revision, and client references. A stage consumer that trusts `query_stage` needs that hub in the list.

## Current state

Baseline is `main` at `30a4b24`, after Query claim filtering. Implementation pages under [`.docs/implementation/`](../../implementation/README.md) describe that tree.

[`parse_key`](../../../src/redrover_graph/identity.py) already maps `documentation/products/<product>/product.md` to collection `product`, class `Product`, and local id equal to the product id. Projection stores labels from that address, including `rr:product:<productId>:hub:product`.

[`record_collection`](../../../src/redrover_graph/stages.py) does not call `parse_key`. For a `.md` key it returns the parent directory, except registry keys which become `registry/<kind>`. For `documentation/products/product-b/product.md` that value is `product-b`. No stage read list contains `product-b`. The Product record has no `stage` field, so `in_stage` is also false.

[`query_stage`](../../../src/redrover_graph/gateway.py) keeps a record when `record_collection` is in the stage read set or `in_stage` is true, then drops records the caller cannot query. [`search`](../../../src/redrover_graph/gateway.py) applies the same collection lookup for optional `stage` and `collection` filters.

On the bundled Product B fixture, current `main` behaves as follows:

| Call | Result |
| --- | --- |
| `get_document` for `doc:product:product-b:product-b` | Record is present. Stored labels include `rr:product:product-b:hub:product` |
| `query_stage` discovery, design, architecture | Product-typed documents: empty list |
| `search` with `collection=product` | No hits |
| `record_collection` on the stored root | `product-b` |

Product A in the bundled examples is held on unresolved foundation references. Stage checks use published Product B, matching the current `projected` fixture.

[`_collection_from_record`](../../../src/redrover_graph/documents.py) uses the same parent-directory rule. `labels_for_hub` prefers stored labels, then `parse_key` on the anchor key. The live Product B root therefore already has the correct labels. The parent-directory fallback still matters when labels are missing and `parse_key` returns no address.

Pull request 1 is open against an older `main`. GitHub reports it conflicting. Its `store.py` line wrap and the Design and Architecture list wraps are already on current `main`. Its extra page `.docs/product-root-stage.md` sits outside the sequence history. This enhancement records the requirement in `.docs/tech-design/002/` and leaves current-state pages for the implementation close-out.

```mermaid
flowchart TB
  Key["documentation/products/product-b/product.md"]
  Parse["parse_key"]
  Addr["Address.collection = product"]
  Labels["stored labels hub:product"]
  Resolve["record_collection"]
  Parent["parent directory = product-b"]
  Stage["query_stage / search"]
  Miss["root omitted"]

  Key --> Parse --> Addr --> Labels
  Key --> Resolve --> Parent --> Stage --> Miss
```

## Target collection resolve

Identity remains the path grammar. Collection resolve asks that grammar first.

```mermaid
flowchart TB
  Record["published record"]
  Key["anchor.key"]
  Parse{"parse_key(key)"}
  Collection["Address.collection"]
  Fallback["registry, parent directory, local-id prefixes"]
  StageSet["stage read set includes product"]
  Visible{"caller may query labels"}
  Include["include root once"]
  Omit["omit"]

  Record --> Key --> Parse
  Parse -->|address| Collection
  Parse -->|none| Fallback
  Collection --> StageSet
  Fallback --> StageSet
  StageSet -->|in set or in_stage| Visible
  StageSet -->|otherwise| Omit
  Visible -->|yes| Include
  Visible -->|no| Omit
```

```mermaid
sequenceDiagram
  participant Caller as Hub harness or client
  participant GW as semantic-gateway
  participant Store as published records
  participant Stages as record_collection
  participant Id as parse_key

  Caller->>GW: query_stage product-b discovery
  GW->>Store: records for generation
  loop each product or foundation record
    GW->>Stages: collection for record
    Stages->>Id: parse_key(anchor.key)
    Id-->>Stages: collection product
    Stages-->>GW: product
    GW->>GW: keep if product is in discovery reads
    GW->>GW: keep if caller may query labels
  end
  GW-->>Caller: documents including doc:product:product-b:product-b
```

Recognized keys and the collection they must resolve to:

| Key | Collection |
| --- | --- |
| `documentation/products/product-b/product.md` | `product` |
| `documentation/products/product-b/requirements/REQ-02.md` | `requirements` |
| `documentation/products/product-b/registry/components/CMP-02.md` | `registry/components` |
| `documentation/foundation/2026.12/decisions/ADR-DOMAIN-API.md` | `decisions` |
| `documentation/foundation/platform/env-184/contracts/PLAT-EKS.md` | `contracts` |

Unrecognized keys keep the current fallback. Client design-system pages such as `documentation/clients/CLI-01/design-system/DS-01.md` do not parse as hub addresses. Their collection stays the parent directory `design-system`, which Design already reads.

A `query_stage` response for Product B includes exactly one Product row:

```text
("doc:product:product-b:product-b", "product")
```

No other product's root appears. Foundation documents already allowed by the stage stay as they are.

## Required changes

### `src/redrover_graph/stages.py`

Import `parse_key`. In `record_collection`, return `address.collection` when `parse_key` recognizes the anchor key. Keep the registry, parent-directory, and local-id fallbacks for keys the parser rejects and for records with no key.

```python
from redrover_graph.identity import parse_key


def record_collection(record: dict[str, Any]) -> str:
    anchor = record.get("anchor") or {}
    key = str(anchor.get("key") or "")
    address = parse_key(key) if key else None
    if address is not None:
        return address.collection
    parts = key.split("/")
    if "registry" in parts:
        index = parts.index("registry")
        if index + 1 < len(parts):
            return f"registry/{parts[index + 1]}"
    if len(parts) >= 2:
        return parts[-2] if parts[-1].endswith(".md") else parts[-1]
    # local-id prefix fallback stays
```

Leave `STAGES`, `collections_for`, and `in_stage` unchanged. `in_stage` already calls `record_collection`, so the product root enters a stage through the read set.

### `src/redrover_graph/documents.py`

`_collection_from_record` is the label fallback when a record has no stored labels and `parse_key` does not recognize the key. Align that helper with the same parse-first rule so a later missing-label path cannot revive `product-b` as a collection. Prefer calling `record_collection` from this helper, or repeat the `parse_key` check before the parent-directory return. Do not change default label construction for a parsed address: projection already writes `hub:product`.

### Gateway tools

`query_stage` and `search` already call `record_collection`. They need no tool-signature change. After the resolve fix:

- `query_stage` lists the requested product root in discovery, design, and architecture.
- `search` with `stage` set to one of those ids can return the root when the lexical query matches.
- `search` with `collection=product` returns the root and does not treat `product-b` as the collection.

Keep `001` visibility checks. A caller who cannot query `rr:product:product-b:hub:product` still does not receive the root.

### Documentation after implementation

Do not add `.docs/product-root-stage.md`. After the code lands, update current-state pages:

- [`.docs/implementation/stages.md`](../../implementation/stages.md): collection resolve uses `parse_key` first
- [`.docs/implementation/gateway.md`](../../implementation/gateway.md): stage and collection filters see the product root
- [`.docs/implementation/tests.md`](../../implementation/tests.md): new coverage and the new pytest count

Pull request 1 can close after this enhancement is implemented on current `main`. The close comment should point at this design and at the replacement change.

## New and enhanced

### New

- Parse-first collection resolve for recognized lake keys
- Regression coverage that Discovery, Design, and Architecture return the requested product root
- Search coverage for `collection=product` and stage-filtered search of that root

### Enhanced

- `record_collection`
- `_collection_from_record` label fallback
- `query_stage` and `search` results for the product root
- Stage and gateway current-state pages after implementation

### Unchanged

- Hub id grammar and `parse_key` skip rules
- Stage read and write lists
- Record JSON shape and store keys
- `001` JWT verification, RBAC load, and nested deny
- Product A hold on unresolved foundation references
- Local-id prefix fallback when the key is missing

## Data model

No record, edge, pointer, or label schema change. Stored Product B labels already contain `rr:product:product-b:hub:product`. The change is how readers derive `collection` from the existing anchor key.

```mermaid
erDiagram
  RECORD {
    string id
    string type
    string[] labels
    object anchor
  }
  ANCHOR {
    string key
    string versionId
  }
  ADDRESS {
    string collection
    string scope
    string local_id
  }
  RECORD ||--|| ANCHOR : stores
  ANCHOR ||--o| ADDRESS : parse_key
```

`query_stage` continues to return `collection` on each document. After this change that field is `product` for the root.

## References needed for implementation

| Artifact | Why |
| --- | --- |
| [Pull request 1](https://github.com/kevinprice41/red-rover-graph/pull/1) | Reported miss, proposed parse-first resolve, Product B reproduction |
| [`src/redrover_graph/identity.py`](../../../src/redrover_graph/identity.py) | `parse_key` and `Address.collection` |
| [`src/redrover_graph/stages.py`](../../../src/redrover_graph/stages.py) | Current parent-directory resolve and stage read sets |
| [`src/redrover_graph/gateway.py`](../../../src/redrover_graph/gateway.py) | `query_stage` and `search` filters |
| [`src/redrover_graph/documents.py`](../../../src/redrover_graph/documents.py) | Label fallback collection |
| [`tests/conftest.py`](../../../tests/conftest.py) | Published Product B fixture |
| [`tests/test_gateway.py`](../../../tests/test_gateway.py) | Current stage listing test |
| [`tests/test_projector.py`](../../../tests/test_projector.py) | Client design-system page listed through Design |
| [`.docs/implementation/identity.md`](../../implementation/identity.md) | Product root grammar |
| [`.docs/implementation/stages.md`](../../implementation/stages.md) | Current collection resolve |
| [`001` design](../001/design.md) | Query filtering that still applies to the root |

## Tests

Keep the current 48 tests passing in auth-off mode.

1. `record_collection` on the published Product B root returns `product`. A requirements record still returns `requirements`. A registry component still returns `registry/components`.
2. Parametrize `query_stage` for `discovery`, `design`, and `architecture` on Product B. Product-typed rows equal `[("doc:product:product-b:product-b", "product")]`.
3. Those three lists contain no `doc:product:product-a:` id.
4. `search` with `collection=product` returns the Product B root when the query matches that document.
5. `search` with `stage=discovery` can return the Product B root when the query matches that document.
6. The existing client design-system Design listing still returns the `DesignSystem` row. That key stays on the parent-directory fallback.
7. With auth on, a caller whose grants omit `rr:product:product-b:hub:product` does not receive the root from `query_stage`. A caller who holds that label, or a covering product grant, does receive it.

Use the published Product B fixture. Leave the Product A hold in place.

## Lint and related checks

- `ruff check src tests scripts`
- `pytest -q`

The useful check is that every recognized hub key resolves through `parse_key`, and that the product root then appears in stage reads and collection-filtered search. Keep line length within the existing Ruff limit of 160. Do not wrap unrelated files as part of this enhancement.
