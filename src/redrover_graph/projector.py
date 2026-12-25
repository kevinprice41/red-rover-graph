"""Project hub documents into loom rows and move the generation pointer."""

from __future__ import annotations

import json
from typing import Any

from redrover_graph.config import Settings
from redrover_graph.documents import Document, Finding, parse_document
from redrover_graph.identity import FOUNDATION_HOPS, hub_id, parse_key, view_for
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

    def project_foundation(self, release: str) -> dict[str, Any]:
        ontology = self.foundation_ontology(release)
        docs = [
            doc
            for doc in self._parse_all(ontology=ontology, foundation=ontology)
            if doc.address.corpus == "foundation" and doc.address.scope == release and doc.address.collection != "contracts"
        ]
        generation = self._next_generation("foundation", release)
        return self._publish("foundation", release, generation, docs, pin=None, ontology=ontology)

    def project_platform(self, revision: str) -> dict[str, Any]:
        docs = [
            doc
            for doc in self._parse_all()
            if doc.address.corpus == "foundation" and doc.address.scope == revision
        ]
        generation = self._next_generation("platform", revision)
        return self._publish("platform", revision, generation, docs, pin=None)

    def project_product(self, product_id: str) -> dict[str, Any]:
        pin = self._pin(product_id)
        release = (pin or {}).get("factoryRelease") or self._default_release()
        foundation = self.foundation_ontology(release)
        ontology = self.ontology_for_product(product_id)
        docs = [
            doc
            for doc in self._parse_all(product_id=product_id, ontology=ontology, foundation=foundation)
            if doc.address.scope == product_id or doc.address.corpus == "foundation"
        ]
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
        for key in self.lake.foreign_keys():
            findings.append(Finding("path.foreign", key, f"Foreign object {key} is not a hub document."))

        resolved_edges = []
        records = []
        for doc in docs:
            findings.extend(doc.findings)
            record = doc.record(generation)
            record["namespace"] = doc.address.namespace
            record["children"] = doc.children
            if doc.address.class_name == "Product":
                record["factoryRelease"] = doc.envelope.get("factoryRelease")
                record["platformRevision"] = doc.envelope.get("platformRevision")
            records.append(record)
            self.store.put_record(record)
            self.store.put_chunk({"id": doc.id, "generation": generation, "text": doc.body})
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
                    self.store.put_edge(part)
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
                self.store.put_edge(child_edge)
            for edge in doc.edges:
                resolved = self._resolve_edge(doc, edge, generation, index, child_index, pin, findings)
                resolved_edges.append(resolved)
                self.store.put_edge(resolved)
            if doc.address.class_name == "Implementation":
                self.store.put_code(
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
        prefix = f"documentation/projections/{corpus}/{scope}/{generation}"
        self.lake.put(f"{prefix}/manifest.json", json.dumps(manifest, indent=2) + "\n")
        self.lake.put(
            f"{prefix}/records.ndjson",
            "".join(json.dumps(row) + "\n" for row in records),
        )
        self.lake.put(
            f"{prefix}/links.ndjson",
            "".join(json.dumps(row) + "\n" for row in resolved_edges),
        )
        if hold:
            return {"published": False, "pointer": previous, "manifest": manifest, "held": [item.as_dict() for item in hold]}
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
        return payload

    def _parse_all(
        self,
        product_id: str | None = None,
        ontology: dict[str, Any] | None = None,
        foundation: dict[str, Any] | None = None,
    ) -> list[Document]:
        docs = []
        foundation_ontology = foundation or self.ontology
        product_ontology = ontology or foundation_ontology
        for obj in self.lake.documents():
            use = product_ontology if product_id and f"/products/{product_id}/" in obj.key else foundation_ontology
            parsed = parse_document(
                obj.key,
                obj.body,
                version_id=obj.version_id,
                bucket=obj.bucket,
                ontology=use,
            )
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
            "clientId": str(parsed.envelope.get("clientId") or ""),
            "industryId": str(parsed.envelope.get("industryId") or ""),
        }

    def _next_generation(self, corpus: str, scope: str) -> int:
        current = self.lake.read_json(f"documentation/projections/{corpus}/{scope}/current.json")
        if not current:
            return 1
        return int(current.get("generation") or 0) + 1

    def current(self, corpus: str, scope: str) -> dict[str, Any] | None:
        return self.lake.read_json(f"documentation/projections/{corpus}/{scope}/current.json")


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
    handled = 0
    for message in response.get("Messages") or []:
        body = json.loads(message["Body"])
        records = body.get("Records") or [body]
        for record in records:
            key = (((record.get("s3") or {}).get("object") or {}).get("key")) or record.get("key")
            if not key or str(key).startswith("documentation/projections/"):
                continue
            projector.project_all()
            handled += 1
        client.delete_message(QueueUrl=projector.settings.queue_url, ReceiptHandle=message["ReceiptHandle"])
    return handled
