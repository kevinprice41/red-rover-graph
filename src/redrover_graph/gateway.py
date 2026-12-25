"""Read API: REST tools, SPARQL, JSON-LD, and a thin MCP wrapper."""

from __future__ import annotations

from copy import copy
from typing import Any

from redrover_graph.auth import AuthError, Caller, authenticate, authorize_product
from redrover_graph.config import Settings
from redrover_graph.identity import FOUNDATION_HOPS, TRANSITIVE, registry_kind
from redrover_graph.lake import Lake, open_lake
from redrover_graph.ontology import (
    OntologyError,
    default_factory_release,
    load_ontology_from_lake,
    merge_ontology,
    ontology_view,
    product_factory_release,
)
from redrover_graph.published import PublishedView, published_manifest
from redrover_graph.registry import (
    REGISTRY_PREDICATES,
    in_query_scope,
    latest_foundation_records,
    list_registry,
    lookup_record,
    registry_band,
)
from redrover_graph.runtime import SemanticRuntime
from redrover_graph.stages import STAGE_IDS, collections_for, in_stage, record_collection, stage_contract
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
    "query_registry",
    "get_registry_entry",
    "query_stage",
    "get_ontology",
    "analyze_impact",
    "get_provenance",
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
        self.ontology = load_ontology_from_lake(self.lake, default_factory_release(self.lake))

    def call(self, tool: str, arguments: dict[str, Any], authorization: str | None = None) -> dict[str, Any]:
        if tool not in READ_TOOLS:
            raise PermissionError(f"Tool {tool} is not a read tool")
        caller = authenticate(self.settings, authorization)
        product_id = arguments.get("productId") or arguments.get("product_id")
        authorize_product(caller, product_id)
        reader = self
        pointer = None
        if product_id:
            pointer = published_manifest(self.lake, product_id, arguments.get("generation"))
            arguments = {**arguments, "generation": pointer["generation"]}
            reader = copy(self)
            reader._read_manifest = pointer
            if "upstream" in pointer:
                reader.store = PublishedView(self.store, self.lake, pointer)
        handler = getattr(reader, tool)
        if tool in {"query_registry", "get_registry_entry"}:
            result = handler(arguments, caller)
        else:
            result = handler(arguments)
        if pointer:
            result["projectionVersion"] = int(arguments.get("generation") or pointer["generation"])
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
            raise ValueError(
                "continue_in_foundation requires conformsTo, usesTechnology, extends, constrainedBy, "
                "constrains, deployedTo, employs, enhances, maySelect, or permits"
            )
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
            if edge["subject"] == hub and edge["relation"] == "implements"
        ]
        return {"record": record, "implements": edges, "revision": record.get("revision")}

    def coverage(self, arguments: dict[str, Any]) -> dict[str, Any]:
        product_id, generation, _hub = self._scope(arguments, require_id=False)
        records = [row for row in self.store.records(generation, product_id) if row["id"].startswith(f"doc:product:{product_id}:")]
        edges = self.store.edges(generation, product_id)
        specifies = {edge["object"] for edge in edges if edge["relation"] == "specifies"}
        verifies = {edge["object"] for edge in edges if edge["relation"] == "verifies"}
        conforms = {edge["object"] for edge in edges if edge["relation"] == "conformsTo"}
        unmet = [
            row["id"]
            for row in records
            if row.get("type") == "Requirement" and row.get("status") == "approved" and row["id"] not in specifies
        ]
        unverified = [
            row["id"]
            for row in records
            if row.get("type") == "Requirement" and row.get("status") == "approved" and row["id"] not in verifies
        ]
        decisions = [
            row["id"]
            for row in self.store.records(generation)
            if row.get("type") == "Decision" and row["id"].startswith("doc:foundation:") and row["id"] not in conforms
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
        hits = self.store.search(str(arguments.get("query") or ""), generation, product_id)
        stage = arguments.get("stage")
        collection = arguments.get("collection")
        if stage:
            if str(stage) not in STAGE_IDS:
                raise ValueError(f"stage must be one of {sorted(STAGE_IDS)}")
            allowed = collections_for(str(stage))
            filtered = []
            for hit in hits:
                record = self.store.record(str(hit.get("id") or ""), generation) or {}
                if record_collection(record) in allowed or in_stage(record, str(stage)):
                    filtered.append(hit)
            hits = filtered
        if collection:
            hits = [
                hit
                for hit in hits
                if record_collection(self.store.record(str(hit.get("id") or ""), generation) or {}) == str(collection)
            ]
        return {"hits": hits, "stage": stage, "collection": collection}

    def query_stage(self, arguments: dict[str, Any]) -> dict[str, Any]:
        product_id, generation, _hub = self._scope(arguments, require_id=False)
        stage = str(arguments.get("stage") or "")
        contract = stage_contract(stage)
        allowed = collections_for(stage)
        documents = []
        for record in self.store.records(generation, product_id):
            identifier = str(record.get("id") or "")
            if product_id and not (
                identifier.startswith(f"doc:product:{product_id}:") or identifier.startswith("doc:foundation:")
            ):
                continue
            if record.get("parent"):
                continue
            if record_collection(record) not in allowed and not in_stage(record, stage):
                continue
            documents.append(
                {
                    "id": identifier,
                    "type": record.get("type"),
                    "name": record.get("name"),
                    "status": record.get("status"),
                    "collection": record_collection(record),
                    "stage": record.get("stage") or stage,
                    "kind": record.get("kind"),
                }
            )
        return {
            "productId": product_id,
            "generation": generation,
            "stage": contract,
            "documents": sorted(documents, key=lambda item: str(item["id"])),
        }

    def get_ontology(self, arguments: dict[str, Any]) -> dict[str, Any]:
        product_id = arguments.get("productId") or arguments.get("product_id")
        release = str(arguments.get("factoryRelease") or arguments.get("release") or "")
        if product_id:
            release = product_factory_release(self.lake, str(product_id), release or None)
        if not release:
            release = default_factory_release(self.lake)
        try:
            if product_id:
                merged = self.runtime.ontology_for(str(product_id), arguments.get("generation"))
            else:
                merged = merge_ontology(load_ontology_from_lake(self.lake, release), None)
        except OntologyError as exc:
            raise ValueError(str(exc)) from exc
        payload = ontology_view(merged, str(product_id) if product_id else None)
        payload["productId"] = product_id
        return payload

    def analyze_impact(self, arguments: dict[str, Any]) -> dict[str, Any]:
        product_id, generation, hub = self._scope(arguments)
        hops = int(arguments.get("hops") or 4)
        hops = max(1, min(hops, 8))
        edges = [
            edge
            for edge in self.store.edges(generation, product_id)
            if edge.get("resolved", True)
        ]
        frontier = {hub}
        seen = {hub}
        collected: list[dict[str, Any]] = []
        for _ in range(hops):
            nxt = set()
            for edge in edges:
                if edge["subject"] in frontier or edge["object"] in frontier:
                    collected.append(edge)
                    for node in (edge["subject"], edge["object"]):
                        if node not in seen:
                            seen.add(node)
                            nxt.add(node)
            frontier = nxt
            if not frontier:
                break
        affected = []
        by_view: dict[str, list[str]] = {}
        for identifier in sorted(seen):
            record = self.store.record(identifier, generation) or self._foundation_record(identifier) or {}
            view = str(record.get("view") or "")
            affected.append(
                {
                    "id": identifier,
                    "type": record.get("type"),
                    "name": record.get("name"),
                    "view": view,
                }
            )
            if view:
                by_view.setdefault(view, []).append(identifier)
        unique_edges = []
        keys = set()
        for edge in collected:
            key = (edge["subject"], edge["relation"], edge["object"])
            if key in keys:
                continue
            keys.add(key)
            unique_edges.append(edge)
        return {
            "id": hub,
            "generation": generation,
            "hops": hops,
            "affected": affected,
            "byView": by_view,
            "edges": unique_edges,
        }

    def get_provenance(self, arguments: dict[str, Any]) -> dict[str, Any]:
        product_id, generation, hub = self._scope(arguments)
        record = self._visible_record(hub, generation, product_id)
        pointer = self._pointer(product_id) or {}
        findings = [
            finding
            for finding in self.store.findings(product_id, generation)
            if finding.get("subject") == hub
        ]
        return {
            "id": hub,
            "generation": generation,
            "anchor": record.get("anchor") or {},
            "ontology": pointer.get("ontology") or {},
            "factoryRelease": pointer.get("factoryRelease"),
            "platformRevision": pointer.get("platformRevision"),
            "findings": findings,
            "evidence": [item for finding in findings for item in (finding.get("evidence") or [])],
        }

    def query_registry(self, arguments: dict[str, Any], caller: Caller | None = None) -> dict[str, Any]:
        product_id, generation, pin = self._registry_scope(arguments, caller)
        kind = arguments.get("kind")
        query = str(arguments.get("query") or arguments.get("q") or "")
        layer = arguments.get("layer")
        band = arguments.get("band")
        scope = arguments.get("scope")
        stage = arguments.get("stage")
        entries = list_registry(
            self.store,
            product_id,
            generation,
            kind=str(kind) if kind else None,
            query=query,
            layer=str(layer) if layer else None,
            band=str(band) if band else None,
            scope=str(scope) if scope else None,
            pin=pin,
            stage=str(stage) if stage else None,
        )
        return {
            "productId": product_id,
            "generation": generation,
            "scope": scope or ("product" if product_id else "foundation"),
            "kind": kind,
            "layer": layer,
            "band": band,
            "stage": stage,
            "pin": pin,
            "entries": entries,
        }

    def get_registry_entry(self, arguments: dict[str, Any], caller: Caller | None = None) -> dict[str, Any]:
        product_id, generation, pin = self._registry_scope(arguments, caller, require_id=True)
        hub = str(arguments.get("id") or arguments.get("hubId") or "")
        if hub and product_id and not hub.startswith("doc:"):
            hub = f"doc:product:{product_id}:{hub}"
        record = lookup_record(self.store, hub, generation) if hub.startswith("doc:") else None
        if record is None:
            record, hub = self._resolve_registry_id(arguments, product_id, hub, pin)
        if record is None:
            raise KeyError(hub)
        if not in_query_scope(record, product_id=product_id, pin=pin):
            raise AuthError("registry entry is outside the requested scope")
        kind = registry_kind(str(record.get("type") or ""))
        if kind is None:
            raise ValueError(f"{hub} is not a registry entry")
        edges = []
        if product_id:
            edges = [
                edge
                for edge in self.store.edges(generation, product_id)
                if edge.get("resolved", True)
                and edge["relation"] in REGISTRY_PREDICATES
                and (edge["subject"] == hub or edge["object"] == hub)
            ]
        if hub.startswith("doc:foundation:"):
            edges.extend(self._foundation_registry_edges(hub, generation, product_id or "", edges))
        layer, band = registry_band(record)
        return {
            "id": hub,
            "kind": kind,
            "layer": layer,
            "band": band,
            "record": record,
            "harnessId": record.get("harnessId"),
            "edges": edges,
        }

    def _registry_scope(
        self,
        arguments: dict[str, Any],
        caller: Caller | None,
        require_id: bool = False,
    ) -> tuple[str | None, int, dict[str, str] | None]:
        product_id = arguments.get("productId") or arguments.get("product_id")
        scope = str(arguments.get("scope") or "")
        if caller and caller.foundation_only and product_id:
            raise AuthError("product scope does not include the requested product")
        if scope in {"customer", "solution", "product"} and not product_id:
            raise ValueError("customer registry scope requires productId")
        if require_id and not (arguments.get("id") or arguments.get("hubId")):
            raise ValueError("id is required")
        if product_id:
            pointer = self._pointer(str(product_id))
            if pointer is None or (pointer.get("status") == "retired" and not arguments.get("generation")):
                raise KeyError(f"No published generation for {product_id}")
            generation = int(arguments.get("generation") or pointer["generation"])
            if generation > int(pointer["generation"]):
                raise KeyError("A future generation is invisible")
            if generation != pointer["generation"]:
                pointer = self.lake.read_json(f"documentation/projections/product/{product_id}/{generation}/manifest.json") or {}
            pin = {
                "factoryRelease": str(pointer.get("factoryRelease") or ""),
                "platformRevision": str(pointer.get("platformRevision") or ""),
            }
            return str(product_id), generation, pin
        generation = int(arguments.get("generation") or 0)
        return None, generation, None

    def _scope(self, arguments: dict[str, Any], require_id: bool = True) -> tuple[str, int, str]:
        product_id = arguments.get("productId")
        if not product_id:
            raise ValueError("productId is required")
        pointer = self._pointer(product_id)
        if pointer is None or (pointer.get("status") == "retired" and not arguments.get("generation")):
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
        return getattr(self, "_read_manifest", None) or self.lake.read_json(f"documentation/projections/product/{product_id}/current.json")

    def _visible_record(self, hub: str, generation: int, product_id: str) -> dict[str, Any]:
        record = lookup_record(self.store, hub, generation)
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
        return lookup_record(self.store, hub, 0) if hub.startswith("doc:foundation:") else self.store.record(hub, 0)

    def _foundation_registry_edges(
        self,
        hub: str,
        generation: int,
        product_id: str,
        existing: list[dict[str, Any]],
    ) -> list[dict[str, Any]]:
        seen = {(edge["subject"], edge["relation"], edge["object"]) for edge in existing}
        extra = []
        rows = getattr(self.store, "edge_rows", {})
        for edge in rows.values():
            if edge.get("relation") not in REGISTRY_PREDICATES:
                continue
            if edge.get("subject") != hub and edge.get("object") != hub:
                continue
            key = (edge["subject"], edge["relation"], edge["object"])
            if key in seen:
                continue
            subject = str(edge.get("subject") or "")
            if subject.startswith("doc:product:") and (not product_id or f":{product_id}:" not in subject):
                continue
            extra.append(edge)
            seen.add(key)
        _ = generation
        return extra

    def _resolve_registry_id(
        self,
        arguments: dict[str, Any],
        product_id: str | None,
        hub: str,
        pin: dict[str, str] | None,
    ) -> tuple[dict[str, Any] | None, str]:
        token = str(arguments.get("id") or arguments.get("hubId") or "")
        local = token.split(":")[-1] if token else hub.rsplit(":", 1)[-1]
        candidates = []
        if product_id:
            candidates.append(f"doc:product:{product_id}:{local}")
        if pin and pin.get("factoryRelease"):
            candidates.append(f"doc:foundation:{pin['factoryRelease']}:{local}")
        if pin and pin.get("platformRevision"):
            candidates.append(f"doc:foundation:{pin['platformRevision']}:{local}")
        if not pin:
            for row in latest_foundation_records(self.store):
                identifier = str(row.get("id") or "")
                if identifier.endswith(f":{local}"):
                    candidates.append(identifier)
        for candidate in candidates:
            record = lookup_record(self.store, candidate, 0)
            if record:
                return record, candidate
        return None, hub


def sparql_allowed(query: str) -> bool:
    upper = f" {query.upper()} "
    return not any(f" {banned} " in upper for banned in SPARQL_FORBIDDEN)
