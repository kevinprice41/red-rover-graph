"""Read API: REST tools, SPARQL, JSON-LD, and a thin MCP wrapper."""

from __future__ import annotations

from typing import Any

from redrover_graph.auth import AuthError, authenticate, authorize_product
from redrover_graph.config import Settings
from redrover_graph.identity import FOUNDATION_HOPS, TRANSITIVE
from redrover_graph.lake import Lake, open_lake
from redrover_graph.runtime import SemanticRuntime
from redrover_graph.store import MemoryStore, open_store

READ_TOOLS = {
    "get_document",
    "get_structure",
    "get_neighborhood",
    "traverse",
    "continue_in_foundation",
    "get_symbol",
    "coverage",
    "get_validation",
    "get_context",
    "query_sparql",
    "search",
}
SPARQL_FORBIDDEN = ("INSERT", "DELETE", "LOAD", "CLEAR", "DROP", "SERVICE", "CREATE", "MOVE", "COPY", "ADD")


class Gateway:
    def __init__(
        self,
        settings: Settings,
        lake: Lake | None = None,
        store: MemoryStore | None = None,
        runtime: SemanticRuntime | None = None,
    ):
        self.settings = settings
        self.lake = lake or open_lake(settings)
        self.store = store or open_store(settings)
        self.runtime = runtime or SemanticRuntime(settings, self.lake, self.store)

    def call(self, tool: str, arguments: dict[str, Any], authorization: str | None = None) -> dict[str, Any]:
        if tool not in READ_TOOLS:
            raise PermissionError(f"Tool {tool} is not a read tool")
        caller = authenticate(self.settings, authorization)
        product_id = arguments.get("productId") or arguments.get("product_id")
        authorize_product(caller, product_id)
        handler = getattr(self, tool)
        result = handler(arguments)
        pointer = self._pointer(product_id) if product_id else None
        if pointer:
            result["projectionVersion"] = pointer["generation"]
            result.setdefault("generation", arguments.get("generation") or pointer["generation"])
        return result

    def get_document(self, arguments: dict[str, Any]) -> dict[str, Any]:
        product_id, generation, hub = self._scope(arguments)
        record = self._visible_record(hub, generation, product_id)
        payload: dict[str, Any] = {"record": record}
        if arguments.get("includeBody") or arguments.get("format") == "markdown":
            payload["body"] = self._markdown(record, generation)
        if arguments.get("format") == "jsonld":
            payload["jsonld"] = self._jsonld(record, generation, product_id)
        return payload

    def get_structure(self, arguments: dict[str, Any]) -> dict[str, Any]:
        product_id, generation, hub = self._scope(arguments)
        record = self._visible_record(hub, generation, product_id)
        tables = {key: value for key, value in record.items() if isinstance(value, list)}
        return {"id": hub, "tables": tables}

    def get_neighborhood(self, arguments: dict[str, Any]) -> dict[str, Any]:
        if not arguments.get("predicates") and not arguments.get("vocabulary"):
            raise ValueError("traverse without a vocabulary filter is rejected")
        product_id, generation, hub = self._scope(arguments)
        hops = int(arguments.get("hops") or 2)
        hops = max(1, min(hops, 3))
        predicates = set(arguments.get("predicates") or arguments.get("vocabulary") or [])
        return {"id": hub, "hops": hops, "edges": self._walk(hub, generation, product_id, predicates, hops)}

    def traverse(self, arguments: dict[str, Any]) -> dict[str, Any]:
        predicate = arguments.get("predicate")
        if not predicate:
            raise ValueError("traverse requires a predicate")
        product_id, generation, hub = self._scope(arguments)
        transitive = bool(arguments.get("transitive")) and predicate in TRANSITIVE
        hops = 8 if transitive else 1
        return {
            "id": hub,
            "predicate": predicate,
            "edges": self._walk(hub, generation, product_id, {predicate}, hops),
        }

    def continue_in_foundation(self, arguments: dict[str, Any]) -> dict[str, Any]:
        product_id, generation, hub = self._scope(arguments)
        predicate = arguments.get("predicate")
        if predicate not in FOUNDATION_HOPS:
            raise ValueError("continue_in_foundation requires conformsTo, runsOn, extends, or constrainedBy")
        edges = [
            edge
            for edge in self.store.edges(generation, product_id)
            if edge["subject"] == hub and edge["relation"] == predicate
        ]
        targets = []
        for edge in edges:
            record = self.store.record(edge["object"], generation) or self._foundation_record(edge["object"])
            targets.append({"edge": edge, "record": record})
        return {"id": hub, "targets": targets}

    def get_symbol(self, arguments: dict[str, Any]) -> dict[str, Any]:
        product_id, generation, hub = self._scope(arguments)
        record = self._visible_record(hub, generation, product_id)
        edges = [
            edge
            for edge in self.store.edges(generation, product_id)
            if edge["subject"] == hub and edge["relation"] == "implementsSpec"
        ]
        return {"record": record, "implementsSpec": edges, "revision": record.get("revision")}

    def coverage(self, arguments: dict[str, Any]) -> dict[str, Any]:
        product_id, generation, _hub = self._scope(arguments, require_id=False)
        records = [row for row in self.store.records(generation, product_id) if row["id"].startswith(f"doc:product:{product_id}:")]
        edges = self.store.edges(generation, product_id)
        satisfies = {edge["object"] for edge in edges if edge["relation"] == "satisfies"}
        verifies = {edge["object"] for edge in edges if edge["relation"] == "verifies"}
        conforms = {edge["object"] for edge in edges if edge["relation"] == "conformsTo"}
        unmet = [
            row["id"]
            for row in records
            if row.get("type") == "Requirement" and row.get("status") == "approved" and row["id"] not in satisfies
        ]
        unverified = [
            row["id"]
            for row in records
            if row.get("type") == "Requirement" and row.get("status") == "approved" and row["id"] not in verifies
        ]
        decisions = [
            row["id"]
            for row in self.store.records(generation)
            if row.get("type") == "PlatformDecision" and row["id"] not in conforms
        ]
        digest = []
        for finding in (self._pointer(product_id) or {}).get("findings") or []:
            if finding.get("code") == "code.digest":
                digest.append(finding)
        return {
            "unmetRequirements": unmet,
            "unverifiedRequirements": unverified,
            "unappliedDecisions": decisions,
            "digestMismatches": digest,
        }

    def get_validation(self, arguments: dict[str, Any]) -> dict[str, Any]:
        product_id, generation, _hub = self._scope(arguments, require_id=False)
        pointer = self._pointer(product_id) or {}
        validation = self.store.validation(product_id, generation)
        derived = "pending"
        if validation and pointer.get("publishedAt") and validation.get("recorded_at", "") >= pointer["publishedAt"]:
            derived = "ready"
        elif validation and not pointer.get("publishedAt"):
            derived = "ready"
        return {
            "manifestFindings": pointer.get("findings") or [],
            "findings": self.store.findings(product_id, generation) if derived == "ready" else [],
            "validation": validation if derived == "ready" else None,
            "derived": derived,
        }

    def get_context(self, arguments: dict[str, Any]) -> dict[str, Any]:
        product_id, generation, hub = self._scope(arguments)
        record = self._visible_record(hub, generation, product_id)
        context = self._jsonld(record, generation, product_id)
        if arguments.get("includeBody"):
            context["body"] = self._markdown(record, generation)
        return context

    def query_sparql(self, arguments: dict[str, Any]) -> dict[str, Any]:
        query = str(arguments.get("query") or "")
        head = query.lstrip().split(None, 1)[0].upper() if query.strip() else ""
        if head not in {"SELECT", "ASK", "CONSTRUCT", "PREFIX", "BASE"}:
            # PREFIX queries still start with PREFIX; inspect the body.
            upper = query.upper()
            if not any(token in upper for token in ("SELECT", "ASK", "CONSTRUCT")):
                raise ValueError("SPARQL must be SELECT, ASK, or CONSTRUCT")
        upper = f" {query.upper()} "
        for banned in SPARQL_FORBIDDEN:
            if f" {banned} " in upper or upper.strip().startswith(banned):
                raise ValueError(f"SPARQL {banned} is rejected")
        product_id = arguments.get("productId")
        generation = arguments.get("generation")
        return self.runtime.query(product_id, query, generation)

    def search(self, arguments: dict[str, Any]) -> dict[str, Any]:
        product_id, generation, _hub = self._scope(arguments, require_id=False)
        return {"hits": self.store.search(str(arguments.get("query") or ""), generation, product_id)}

    def _scope(self, arguments: dict[str, Any], require_id: bool = True) -> tuple[str, int, str]:
        product_id = arguments.get("productId")
        if not product_id:
            raise ValueError("productId is required")
        pointer = self._pointer(product_id)
        if pointer is None:
            raise KeyError(f"No published generation for {product_id}")
        generation = int(arguments.get("generation") or pointer["generation"])
        if generation > int(pointer["generation"]):
            raise KeyError("A future generation is invisible")
        hub = arguments.get("id") or arguments.get("hubId") or ""
        if require_id and not hub:
            raise ValueError("id is required")
        if hub and not hub.startswith("doc:"):
            hub = f"doc:product:{product_id}:{hub}"
        return product_id, generation, hub

    def _pointer(self, product_id: str | None) -> dict[str, Any] | None:
        if not product_id:
            return None
        return self.lake.read_json(f"documentation/projections/product/{product_id}/current.json")

    def _visible_record(self, hub: str, generation: int, product_id: str) -> dict[str, Any]:
        record = self.store.record(hub, generation)
        if record is None:
            raise KeyError(hub)
        if hub.startswith("doc:product:") and f":{product_id}:" not in hub:
            raise AuthError("record is outside the requested product")
        return record

    def _markdown(self, record: dict[str, Any], generation: int) -> str:
        anchor = record.get("anchor") or {}
        key = anchor.get("key")
        version = anchor.get("versionId")
        if not key:
            return ""
        obj = self.lake.get(key, version if version != "local" else None)
        return obj.body if obj else ""

    def _jsonld(self, record: dict[str, Any], generation: int, product_id: str) -> dict[str, Any]:
        hub = record["id"]
        payload: dict[str, Any] = {
            "@id": hub,
            "@type": record.get("type"),
            "name": record.get("name"),
            "view": record.get("view"),
            "generation": generation,
            "projectionVersion": generation,
            "anchor": record.get("anchor"),
            "findings": [
                finding
                for finding in self.store.findings(product_id, generation)
                if finding.get("subject") == hub
            ],
        }
        for edge in self.store.edges(generation, product_id):
            if edge["subject"] != hub:
                continue
            payload.setdefault(edge["relation"], []).append(edge["object"])
        return payload

    def _walk(
        self,
        start: str,
        generation: int,
        product_id: str,
        predicates: set[str],
        hops: int,
    ) -> list[dict[str, Any]]:
        edges = [
            edge
            for edge in self.store.edges(generation, product_id)
            if edge.get("resolved", True) and (not predicates or edge["relation"] in predicates)
        ]
        frontier = {start}
        seen_nodes = {start}
        collected: list[dict[str, Any]] = []
        for _ in range(hops):
            nxt = set()
            for edge in edges:
                if edge["subject"] in frontier or edge["object"] in frontier:
                    collected.append(edge)
                    for node in (edge["subject"], edge["object"]):
                        if node not in seen_nodes:
                            seen_nodes.add(node)
                            nxt.add(node)
            frontier = nxt
            if not frontier:
                break
        # unique
        unique = []
        keys = set()
        for edge in collected:
            key = (edge["subject"], edge["relation"], edge["object"])
            if key in keys:
                continue
            keys.add(key)
            unique.append(edge)
        return unique

    def _foundation_record(self, hub: str) -> dict[str, Any] | None:
        # Foundation generations may differ from the product generation. Search any cached row.
        if hasattr(self.store, "record_rows"):
            for row in self.store.record_rows.values():
                if row.get("id") == hub:
                    return row
        return None


def sparql_allowed(query: str) -> bool:
    upper = f" {query.upper()} "
    return not any(f" {banned} " in upper for banned in SPARQL_FORBIDDEN)
