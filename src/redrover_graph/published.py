"""Resolve each member of a product generation at its own published generation."""

import json
from functools import lru_cache

from redrover_graph.lake import Lake


@lru_cache(maxsize=128)
def _rows(lake: Lake, prefix: str, filename: str):
    obj = lake.get(f"{prefix}/{filename}.ndjson")
    if obj is None:
        raise KeyError(f"Missing published projection {prefix}/{filename}")
    return tuple(json.loads(line) for line in obj.body.splitlines() if line)


class PublishedView:
    """Read immutable asserted partitions; observations and derived rows live in the store."""

    def __init__(self, store, lake: Lake, manifest: dict):
        self.store = store
        self.lake = lake
        self.prefixes = [f"documentation/projections/product/{manifest['scope']}/{manifest['generation']}"]
        for band, pin in manifest["upstream"].items():
            self.prefixes.append(f"documentation/projections/{band}/{pin['scope']}/{pin['generation']}")

    def __getattr__(self, name):
        return getattr(self.store, name)

    def records(self, generation, product_id=None):
        return [row for prefix in self.prefixes for row in _rows(self.lake, prefix, "records")]

    def edges(self, generation, product_id=None):
        return [row for prefix in self.prefixes for row in _rows(self.lake, prefix, "links")]

    @property
    def record_rows(self):
        return {row["id"]: row for row in self.records(0)}

    @property
    def edge_rows(self):
        return {i: row for i, row in enumerate(self.edges(0))}

    def record(self, hub, generation):
        return self.record_rows.get(hub)

    def search(self, query, generation, product_id):
        hits = []
        for prefix in self.prefixes:
            try:
                chunks = _rows(self.lake, prefix, "chunks")
            except KeyError:
                return self.store.search(query, generation, product_id)
            for row in chunks:
                if query.lower() in row["text"].lower() or query.lower() in row["id"].lower():
                    hits.append({"id": row["id"], "snippet": row["text"][:240]})
        return hits


def published_manifest(lake: Lake, product: str, generation=None):
    if not product or product in {".", ".."} or "/" in product:
        raise ValueError("invalid productId")
    prefix = f"documentation/projections/product/{product}"
    head = lake.read_json(f"{prefix}/current.json")
    if not head or (head.get("status") == "retired" and not generation):
        raise KeyError(f"No published generation for {product}")
    if not generation or int(generation) == head["generation"]:
        return head
    if int(generation) < 1 or int(generation) > head["generation"]:
        raise KeyError("Generation is outside the published history")
    manifest = lake.read_json(f"{prefix}/{int(generation)}/manifest.json")
    if not manifest or manifest.get("status") not in {"ready", "ready_with_findings"}:
        raise KeyError("Generation was not published")
    return manifest
