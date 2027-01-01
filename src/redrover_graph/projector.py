"""Project hub documents into loom rows and move the generation pointer."""

from __future__ import annotations

import hashlib
import json
import re
import threading
from dataclasses import replace
from functools import lru_cache
from typing import Any
from urllib.parse import unquote_plus

from redrover_graph.config import Settings
from redrover_graph.documents import Document, Finding, parse_document
from redrover_graph.identity import FOUNDATION_HOPS, hub_id, is_foreign_key, parse_key, view_for
from redrover_graph.lake import Lake, open_lake
from redrover_graph.ontology import (
    default_factory_release,
    load_ontology_from_lake,
    merge_product_ontology,
)
from redrover_graph.store import MemoryStore, open_store, utcnow

HOLD_CODES = {"reference.foundation", "conformance.platform", "conformance.archetype", "code.digest"}


class Projector:
    def __init__(self, settings: Settings, lake: Lake | None = None, store: MemoryStore | None = None):
        self.lock = threading.RLock()
        self.settings = settings
        self.lake = lake or open_lake(settings)
        self.store = store or open_store(settings)
        self.ontology = self.foundation_ontology(self._default_release())

    def _default_release(self) -> str:
        return default_factory_release(self.lake)

    def foundation_ontology(self, release: str) -> dict[str, Any]:
        return load_ontology_from_lake(self.lake, release)

    def ontology_for_product(self, product_id: str) -> dict[str, Any]:
        pin = self._pin(product_id)
        release = (pin or {}).get("factoryRelease") or self._default_release()
        return merge_product_ontology(self.lake, product_id, release)

    def rebuild(self) -> dict[str, Any]:
        return self.project_all()

    def project_all(self) -> dict[str, Any]:
        products = self._product_ids()
        results = {"foundation": [], "products": []}
        for release in self._factory_releases():
            results["foundation"].append(self.project_foundation(release))
        for revision in self._platform_revisions():
            results["foundation"].append(self.project_platform(revision))
        for product_id in products:
            results["products"].append(self.project_product(product_id))
        return results

    def project_changes(self, keys: set[str]) -> dict[str, Any]:
        affected: dict[str, set[str]] = {k: set() for k in ("products", "foundation", "platform", "clients", "industries")}
        for key in keys:
            parts = key.split("/")
            if len(parts) < 4 or parts[0] != "documentation" or parts[1] not in affected:
                continue
            if any(segment in {"", ".", ".."} for segment in parts):
                continue
            if key.endswith("/README.md") or "/ontology/reference/" in key:
                continue
            if parts[1:3] == ["foundation", "platform"]:
                affected["platform"].add(parts[3])
            else:
                affected[parts[1]].add(parts[2])
        result = {"foundation": [], "products": []}
        for release in sorted(affected["foundation"]):
            result["foundation"].append(self.project_foundation(release))
        for revision in sorted(affected["platform"]):
            result["foundation"].append(self.project_platform(revision))
        shared = {"foundation": "factoryRelease", "platform": "platformRevision", "clients": "clientId", "industries": "industryId"}
        if any(affected[layer] for layer in shared):
            for product in self._product_ids():
                pins = self._pin(product) or {}
                if any(pins.get(pin) in affected[layer] for layer, pin in shared.items()):
                    affected["products"].add(product)
        for product in sorted(affected["products"]):
            if self._pin(product):
                result["products"].append(self.project_product(product))
            else:
                previous = self.current("product", product)
                if previous and previous.get("status") != "retired":
                    self.lake.write_json(f"documentation/projections/product/{product}/current.json", {**previous, "status": "retired"})
        return result

    def project_foundation(self, release: str) -> dict[str, Any]:
        ontology = self.foundation_ontology(release)
        docs = [
            doc
            for doc in self._parse_all([f"documentation/foundation/{release}/"], ontology=ontology, foundation=ontology)
            if doc.address.corpus == "foundation" and doc.address.scope == release and doc.address.collection != "contracts"
        ]
        generation = self._next_generation("foundation", release)
        return self._publish("foundation", release, generation, docs, pin=None, ontology=ontology)

    def project_platform(self, revision: str) -> dict[str, Any]:
        docs = [
            doc
            for doc in self._parse_all([f"documentation/foundation/platform/{revision}/"])
            if doc.address.corpus == "foundation" and doc.address.scope == revision
        ]
        generation = self._next_generation("platform", revision)
        return self._publish("platform", revision, generation, docs, pin=None)

    def project_product(self, product_id: str) -> dict[str, Any]:
        pin = self._pin(product_id)
        release = (pin or {}).get("factoryRelease") or self._default_release()
        foundation = self.foundation_ontology(release)
        ontology = self.ontology_for_product(product_id)
        prefixes = [f"documentation/products/{product_id}/", f"documentation/foundation/{release}/"]
        if pin and pin["platformRevision"]:
            prefixes.append(f"documentation/foundation/platform/{pin['platformRevision']}/")
        docs = [
            doc
            for doc in self._parse_all(prefixes, product_id=product_id, ontology=ontology, foundation=foundation)
            if doc.address.scope == product_id or doc.address.corpus == "foundation"
        ]
        if pin and pin["designSystem"]:
            client, system = pin["clientId"], pin["designSystem"]
            if not all(re.fullmatch(r"[A-Za-z0-9_-]+", part) for part in (client, system)):
                raise ValueError("Invalid client design-system pin")
            key = f"documentation/clients/{client}/design-system/{system}.md"
            source = self.lake.get(key)
            if source is None:
                raise KeyError(f"Missing pinned client design system {key}")
            alias = f"documentation/products/{product_id}/design-system/{system}.md"
            document = parse_document(alias, source.body, version_id=source.version_id, bucket=source.bucket, ontology=ontology)
            if document is None or any(item.id == document.id for item in docs):
                raise ValueError(f"Invalid or duplicate design-system address {alias}")
            document.address = replace(document.address, key=key)
            docs.append(document)
        product_docs = [doc for doc in docs if doc.address.corpus == "product" and doc.address.scope == product_id]
        generation = self._next_generation("product", product_id)
        return self._publish("product", product_id, generation, product_docs, pin=pin, catalog=docs, ontology=ontology)

    def _publish(
        self,
        corpus: str,
        scope: str,
        generation: int,
        docs: list[Document],
        pin: dict[str, str] | None,
        catalog: list[Document] | None = None,
        ontology: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        catalog = catalog or docs
        index = {doc.id: doc for doc in catalog}
        child_index = {}
        for doc in catalog:
            for child in doc.children:
                child_index[child["id"]] = child
        findings: list[Finding] = []
        prefix = {"foundation": "foundation", "platform": "foundation/platform", "product": "products"}[corpus]
        for key in self.lake.list_keys(f"documentation/{prefix}/{scope}/"):
            if is_foreign_key(key):
                findings.append(Finding("path.foreign", key, f"Foreign object {key} is not a hub document."))

        code_rows = []
        resolved_edges = []
        records = []
        for doc in docs:
            findings.extend(doc.findings)
            record = doc.record(generation)
            record["labels"] = list(doc.labels)
            record["namespace"] = doc.address.namespace
            record["children"] = doc.children
            if doc.address.class_name == "Product":
                record["factoryRelease"] = doc.envelope.get("factoryRelease")
                record["platformRevision"] = doc.envelope.get("platformRevision")
            records.append(record)
            if doc.address.corpus == "product":
                part = {
                    "subject": doc.id,
                    "relation": "partOf",
                    "object": hub_id("product", doc.address.scope, doc.address.scope),
                    "origin": "structural",
                    "site": "path",
                    "alsoFrom": [],
                    "resolved": True,
                    "generation": generation,
                    "anchor": record["anchor"],
                }
                if doc.address.collection != "product":
                    resolved_edges.append(part)
            for child in doc.children:
                child_edge = {
                    "subject": child["id"],
                    "relation": "partOf",
                    "object": doc.id,
                    "origin": "structural",
                    "site": f"table.{child['table']}",
                    "alsoFrom": [],
                    "resolved": True,
                    "generation": generation,
                    "anchor": record["anchor"],
                }
                resolved_edges.append(child_edge)
            for edge in doc.edges:
                resolved = self._resolve_edge(doc, edge, generation, index, child_index, pin, findings)
                resolved_edges.append(resolved)
            if doc.address.class_name == "Implementation":
                code_rows.append(
                    {
                        "id": doc.id,
                        "generation": generation,
                        "revision": doc.envelope.get("revision", ""),
                        "path": doc.envelope.get("path", ""),
                        "symbol": doc.envelope.get("symbol", ""),
                        "sourceSha256": doc.envelope.get("sourceSha256", ""),
                    }
                )
                digest = str(doc.envelope.get("sourceSha256") or "")
                if digest and digest not in {"pending", "local"} and self.settings.lake_root:
                    source = self.settings.lake_root / str(doc.envelope.get("path") or "")
                    if source.exists():
                        from redrover_graph.documents import content_hash

                        actual = content_hash(source.read_text(encoding="utf-8")).removeprefix("sha256:")
                        if actual != digest and f"sha256:{actual}" != digest:
                            findings.append(
                                Finding(
                                    "code.digest",
                                    doc.id,
                                    "sourceSha256 does not match the blob at revision.",
                                    evidence=[str(doc.envelope.get("path"))],
                                )
                            )

        hold = [item for item in findings if item.code in HOLD_CODES]
        pointer_key = f"documentation/projections/{corpus}/{scope}/current.json"
        previous = self.lake.read_json(pointer_key)
        status = "held" if hold else ("ready_with_findings" if findings else "ready")
        manifest = {
            "corpus": corpus,
            "scope": scope,
            "generation": generation,
            "status": status,
            "factoryRelease": (pin or {}).get("factoryRelease"),
            "platformRevision": (pin or {}).get("platformRevision"),
            "publishedAt": utcnow(),
            "documentCount": len(records),
            "edgeCount": len(resolved_edges),
            "unresolvedCount": sum(1 for edge in resolved_edges if not edge.get("resolved")),
            "findingCount": len(findings),
            "findings": [item.as_dict() for item in findings],
            "embeddingModel": self.settings.embedding_model,
            "ontology": self._ontology_pin(corpus, scope, pin, ontology),
            "sources": [
                {
                    "key": doc.address.key,
                    "versionId": doc.version_id,
                    "contentHash": doc.content_hash,
                }
                for doc in docs
            ],
        }
        upstream = {}
        for band, field in (("foundation", "factoryRelease"), ("platform", "platformRevision")):
            target = (pin or {}).get(field)
            head = self.current(band, target) if target else None
            if head:
                upstream[band] = {"scope": target, "generation": head["generation"]}
        manifest["upstream"] = upstream
        inputs = {
            "format": 2, "upstream": upstream, "pin": pin, "ontology": ontology, "embedding": self.settings.embedding_model,
            "sources": sorted((doc.address.key, doc.content_hash) for doc in catalog),
            "findings": manifest["findings"],
        }
        digest = hashlib.sha256(json.dumps(inputs, sort_keys=True, default=sorted).encode()).hexdigest()
        manifest["inputDigest"] = digest
        if hold:
            self.lake.write_json(f"documentation/projections/{corpus}/{scope}/held.json", manifest)
            return {"published": False, "pointer": previous, "manifest": manifest, "held": manifest["findings"]}
        unchanged = previous and previous.get("status") != "retired" and previous.get("inputDigest") == digest
        if unchanged:
            previous_generation = previous["generation"]
            existing = {row["id"] for row in self.store.records(previous_generation, scope if corpus == "product" else None)}
            if all(doc.id in existing for doc in docs):
                return {"published": False, "unchanged": True, "pointer": previous}
            # Repopulate the same generation in a fresh local memory store.
            generation = previous_generation
            for row in [*records, *resolved_edges, *code_rows]:
                row["generation"] = generation
        if not unchanged:
            # A crash between table writes and publication must never recycle those row keys.
            self.lake.write_json(f"documentation/projections/{corpus}/{scope}/attempt.json", {"generation": generation})
        for doc, record in zip(docs, records, strict=True):
            self.store.put_record(record)
            self.store.put_chunk({"id": doc.id, "generation": generation, "text": doc.body})
        for row in resolved_edges:
            self.store.put_edge(row)
        for row in code_rows:
            self.store.put_code(row)
        if unchanged:
            return {"published": False, "restored": True, "pointer": previous}
        prefix = f"documentation/projections/{corpus}/{scope}/{generation}"
        self.lake.put(f"{prefix}/records.ndjson", "".join(json.dumps(row) + "\n" for row in records))
        self.lake.put(f"{prefix}/links.ndjson", "".join(json.dumps(row) + "\n" for row in resolved_edges))
        chunks = [json.dumps({"id": doc.id, "text": doc.body}) for doc in docs]
        self.lake.put(f"{prefix}/chunks.ndjson", "".join(row + "\n" for row in chunks))
        if ontology is not None:
            self.lake.put(f"{prefix}/ontology.json", json.dumps(ontology, sort_keys=True, default=sorted))
        self.lake.write_json(f"{prefix}/manifest.json", manifest)
        pointer = {key: manifest[key] for key in manifest if key not in {"sources", "findings"}}
        pointer["findings"] = manifest["findings"]
        self.lake.write_json(pointer_key, pointer)
        return {"published": True, "pointer": pointer, "manifest": manifest}

    def _resolve_edge(
        self,
        doc: Document,
        edge: Any,
        generation: int,
        index: dict[str, Document],
        child_index: dict[str, Any],
        pin: dict[str, str] | None,
        findings: list[Finding],
    ) -> dict[str, Any]:
        target, namespace = self._expand_target(doc, edge.object, pin, index)
        resolved = target in index or target in child_index
        if not resolved:
            findings.append(
                Finding("reference.unresolved", doc.id, f"{edge.predicate} target {edge.object} is unresolved.", [edge.site])
            )
        if edge.predicate in FOUNDATION_HOPS and pin and not resolved:
            findings.append(
                Finding(
                    "reference.foundation",
                    doc.id,
                    f"{edge.predicate} target {target} is missing from the pinned foundation.",
                    [target],
                )
            )
        if edge.predicate in {"usesTechnology", "deployedTo"} and pin:
            revision = pin.get("platformRevision")
            if revision and f":{revision}:" not in target and target.startswith("doc:foundation:"):
                # Platform contracts live under the revision scope.
                pass
            platform_ids = {
                item.id
                for item in index.values()
                if item.address.collection == "contracts"
            }
            if platform_ids and target not in platform_ids and "PLAT-" in target:
                findings.append(
                    Finding(
                        "conformance.platform",
                        doc.id,
                        f"{edge.predicate} names {target}, which the platform revision did not write.",
                        [target],
                    )
                )
        if edge.predicate == "conformsTo" and resolved:
            target_doc = index.get(target)
            archetype = doc.envelope.get("archetype")
            if target_doc and archetype:
                rows = target_doc.tables.get("archetypes") or []
                names = {row.get("archetype") for row in rows}
                if names and archetype not in names:
                    findings.append(
                        Finding(
                            "conformance.archetype",
                            doc.id,
                            f"Archetype {archetype} is absent from {target}.",
                            [target],
                        )
                    )
        payload = edge.as_dict()
        payload["object"] = target if resolved else f"{doc.id.rsplit(':', 1)[0]}:unresolved:{edge.object}"
        payload["resolved"] = resolved
        payload["generation"] = generation
        payload["anchor"] = {
            "key": doc.address.key,
            "versionId": doc.version_id,
        }
        if namespace:
            payload["targetNamespace"] = namespace
        payload["view"] = view_for(doc.address.class_name, doc.address.corpus)
        return payload

    def _expand_target(
        self,
        doc: Document,
        token: str,
        pin: dict[str, str] | None,
        index: dict[str, Document] | None = None,
    ) -> tuple[str, str | None]:
        token = token.strip()
        if token.startswith("doc:"):
            parts = token.split(":")
            namespace = None
            if parts[1] == "foundation":
                namespace = (
                    f"platform-{parts[2]}"
                    if pin and parts[2] == pin.get("platformRevision")
                    else f"foundation-{parts[2]}"
                )
            return token, namespace
        if token.startswith("foundation:"):
            local = token.split(":", 1)[1]
            revision = (pin or {}).get("platformRevision")
            release = (pin or {}).get("factoryRelease") or doc.address.scope
            factory_id = hub_id("foundation", release, local)
            platform_id = hub_id("foundation", revision, local) if revision else None
            if local.startswith("PLAT-") and revision:
                return platform_id or factory_id, f"platform-{revision}"
            if index is not None and platform_id and factory_id not in index and platform_id in index:
                return platform_id, f"platform-{revision}"
            return factory_id, f"foundation-{release}"
        if "." in token and token.split(".", 1)[0][:1].isupper():
            return hub_id(doc.address.corpus, doc.address.scope, token), None
        if doc.address.corpus == "product" and token == "product":
            return hub_id("product", doc.address.scope, doc.address.scope), None
        return hub_id(doc.address.corpus, doc.address.scope, token), None

    def _ontology_pin(
        self,
        corpus: str,
        scope: str,
        pin: dict[str, str] | None,
        ontology: dict[str, Any] | None,
    ) -> dict[str, Any] | None:
        if ontology is None:
            return None
        payload = {
            "factoryRelease": ontology.get("factoryRelease") or (pin or {}).get("factoryRelease") or (scope if corpus == "foundation" else None),
            "foundationVersion": ontology.get("ontologyVersion"),
            "foundationVersions": ontology.get("foundationVersions") or {},
            "foundationObjectPins": ontology.get("foundationObjectPins") or {},
            "source": ontology.get("source"),
        }
        if corpus == "product":
            info = ontology.get("productOntology") or {}
            payload["productObjects"] = info.get("objects") or {}
            payload["productKey"] = info.get("key")
            payload["scopeOntologies"] = ontology.get("scopeOntologies", {})
        return payload

    def _parse_all(
        self,
        prefixes: list[str],
        product_id: str | None = None,
        ontology: dict[str, Any] | None = None,
        foundation: dict[str, Any] | None = None,
    ) -> list[Document]:
        docs = []
        foundation_ontology = foundation or self.ontology
        product_ontology = ontology or foundation_ontology
        for prefix in prefixes:
            use = product_ontology if product_id and prefix == f"documentation/products/{product_id}/" else foundation_ontology
            contract = json.dumps({"classes": use.get("classes"), "predicates": use.get("predicates")}, sort_keys=True, default=sorted)
            for key in self.lake.list_keys(prefix):
                if parse_key(key) is None:
                    continue
                obj = self.lake.get(key)
                if obj:
                    parsed = _parse_cached(key, obj.body, obj.version_id, obj.bucket, contract)
                    if parsed:
                        docs.append(parsed)
        return docs

    def _product_ids(self) -> list[str]:
        ids = []
        for key in self.lake.list_keys("documentation/products/"):
            address = parse_key(key)
            if address and address.collection == "product":
                ids.append(address.scope)
        return sorted(set(ids))

    def _factory_releases(self) -> list[str]:
        releases = set()
        for key in self.lake.list_keys("documentation/foundation/"):
            parts = key.split("/")
            if len(parts) >= 3 and parts[2] != "platform":
                releases.add(parts[2])
        return sorted(releases)

    def _platform_revisions(self) -> list[str]:
        revisions = set()
        for key in self.lake.list_keys("documentation/foundation/platform/"):
            parts = key.split("/")
            if len(parts) >= 4:
                revisions.add(parts[3])
        return sorted(revisions)

    def _pin(self, product_id: str) -> dict[str, str] | None:
        obj = self.lake.get(f"documentation/products/{product_id}/product.md")
        if obj is None:
            return None
        parsed = parse_document(obj.key, obj.body, ontology=self.ontology)
        if parsed is None:
            return None
        return {
            "factoryRelease": str(parsed.envelope.get("factoryRelease") or ""),
            "platformRevision": str(parsed.envelope.get("platformRevision") or ""),
            "designSystem": str(parsed.envelope.get("designSystem") or ""),
            "clientId": str(parsed.envelope.get("clientId") or ""),
            "industryId": str(parsed.envelope.get("industryId") or ""),
        }

    def _next_generation(self, corpus: str, scope: str) -> int:
        current = self.lake.read_json(f"documentation/projections/{corpus}/{scope}/current.json")
        attempt = self.lake.read_json(f"documentation/projections/{corpus}/{scope}/attempt.json")
        return max(int((current or {}).get("generation", 0)), int((attempt or {}).get("generation", 0))) + 1

    def current(self, corpus: str, scope: str) -> dict[str, Any] | None:
        return self.lake.read_json(f"documentation/projections/{corpus}/{scope}/current.json")


@lru_cache(maxsize=16)
def _contract(raw: str):
    return json.loads(raw)


@lru_cache(maxsize=2048)
def _parse_cached(key: str, body: str, version: str, bucket: str, contract: str):
    return parse_document(key, body, version_id=version, bucket=bucket, ontology=_contract(contract))


def consume_queue_once(projector: Projector) -> int:
    """SQS long-poll is optional. Without a queue, projection stays on demand."""
    if not projector.settings.queue_url:
        return 0
    import boto3

    client = boto3.client("sqs")
    response = client.receive_message(
        QueueUrl=projector.settings.queue_url,
        MaxNumberOfMessages=5,
        WaitTimeSeconds=10,
        VisibilityTimeout=60,
    )
    messages = response.get("Messages") or []
    keys = set()
    for message in messages:
        body = json.loads(message["Body"])
        for record in body.get("Records") or [body]:
            key = ((record.get("s3") or {}).get("object") or {}).get("key")
            if key:
                keys.add(unquote_plus(key))
            elif record.get("key"):
                keys.add(record["key"])
    with projector.lock:
        projector.project_changes(keys)
    for message in messages:
        client.delete_message(QueueUrl=projector.settings.queue_url, ReceiptHandle=message["ReceiptHandle"])
    return len(keys)
