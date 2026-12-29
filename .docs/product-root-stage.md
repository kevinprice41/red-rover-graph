# Returning the product root in stage queries

## Problem

Discovery, Design and Architecture all include `product` in their [read lists](../src/redrover_graph/stages.py). On Graph `76c150e`, a published product's `product.md` is available by ID but missing from all three [stage queries](gateway.md). A consumer relying on that list can miss the product's foundation release, platform revision and client references. We have not established that an agent made a wrong decision as a result.

## Reproduce

Use the bundled Product B example and a filesystem lake with a memory store, as in the [projected fixture](../tests/conftest.py).

1. Project the examples and confirm that Product B has a published generation. Read `doc:product:product-b:product-b` with `get_document`.
2. Call `query_stage` with `{"productId": "product-b", "stage": "discovery"}`. Repeat with `design` and `architecture` against the same generation.
3. Collect the ID and collection of every returned document whose type is `Product`. The original result is an empty list in each case. Each list should contain exactly one pair, `doc:product:product-b:product-b` and `product`.

The [gateway regression test](../tests/test_gateway.py) exercises the three stage calls. Run it with development dependencies installed.

```sh
pytest -q tests/test_gateway.py -k only_the_requested_product_root
```

The bundled Product A example was held during projection because of unresolved foundation references. The regression test uses the published B example. The separate comparison below uses Hub's corpus, where both products publish.

## Cause and correction

For `documentation/products/product-b/requirements/REQ-02.md`, the parent directory names the collection. For `documentation/products/product-b/product.md`, the parent directory names the product. Inferring the collection from that directory returns `product-b`, which no stage requests.

[Identity](../src/redrover_graph/identity.py) already parses the key into an immutable `Address` with separate `scope` and `collection` fields. Use `parse_key(key)` and return the recognized address's collection. This keeps path depth and filename rules in the existing parser. Preserve the directory, registry and ID fallbacks when the parser returns no address. Search filters also use this collection lookup.

## Verification

The three gateway cases failed before the correction and passed afterward. We also projected the same [Hub corpus at 559f38b](https://github.com/kevinprice41/red-rover-hub/tree/559f38b40892d7f2ff0d05f52a4c655963be687e/corpus) into fresh memory stores with the original and corrected Graph code. The table counts product documents only.

| Product | Discovery | Design | Architecture |
| --- | --- | --- | --- |
| A | 8 → 9 | 9 → 10 | 10 → 11 |
| B | 6 → 7 | 7 → 8 | 10 → 11 |

For each of the six responses we compared all returned IDs, including foundation records. The sole addition was the requested product's root, exactly once. No other product's documents appeared. Of 139 distinct projected IDs checked, only the two roots changed collection.

The eleven other Hub-only records in each view remain outside this change. Deciding which of those records belong in a stage requires a separate review of the read lists.
