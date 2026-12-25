"""Hydrate a generation, validate, infer, reconcile, and persist findings."""

from __future__ import annotations

import json
import shutil
import uuid
from copy import copy
from typing import Any

from rdflib import Graph, Literal, Namespace, URIRef
from rdflib.namespace import RDF, RDFS

from redrover_graph.config import Settings
from redrover_graph.identity import urn, view_for
from redrover_graph.lake import Lake, open_lake
from redrover_graph.ontology import (
    default_factory_release,
    load_ontology_from_lake,
    merge_product_ontology,
)
from redrover_graph.published import PublishedView, published_manifest
from redrover_graph.store import MemoryStore, open_store, utcnow
from redrover_graph.telemetry import emit_otlp_log

RR = Namespace("https://red-rover.local/vocab#")
PROV = Namespace("http://www.w3.org/ns/prov#")


class HydrationBound(RuntimeError):
    pass


class SemanticRuntime:
    def __init__(self, settings: Settings, lake: Lake | None = None, store: MemoryStore | None = None):
        self.settings = settings
        self.lake = lake or open_lake(settings)
        self.store = store or open_store(settings)
        self.ontology = load_ontology_from_lake(self.lake, default_factory_release(self.lake))

    def ontology_for(self, product_id: str, generation: int | None = None) -> dict[str, Any]:
        if generation:
            saved = self.lake.read_json(f"documentation/projections/product/{product_id}/{generation}/ontology.json")
            if saved is not None:
                return saved
        return merge_product_ontology(self.lake, product_id)

    def current_generation(self, product_id: str) -> dict[str, Any] | None:
        return self.lake.read_json(f"documentation/projections/product/{product_id}/current.json")

    def recompute(self, product_id: str, generation: int | None = None) -> dict[str, Any]:
        pointer = self.current_generation(product_id)
        if pointer is None:
            return {"status": "missing", "productId": product_id}
        generation = int(generation or pointer["generation"])
        pointer = published_manifest(self.lake, product_id, generation)
        if "upstream" in pointer:
            self = copy(self)
            self.store = PublishedView(self.store, self.lake, pointer)
        scratch = self.settings.scratch_dir / f"{product_id}-{generation}"
        if scratch.exists():
            shutil.rmtree(scratch)
        scratch.mkdir(parents=True, exist_ok=True)
        try:
            ontology = self.ontology_for(product_id, generation)
            graph, triples = self.hydrate(product_id, generation, ontology)
            if len(triples) > self.settings.hydration_max_triples:
                raise HydrationBound("hydration.bound")
            shacl = self._shacl(graph, ontology)
            inferred = self._owlrl(graph)
            findings, assertions = self._reconcile(product_id, generation, graph, pointer, shacl, inferred)
            recorded = utcnow()
            payload = {
                "assertions": assertions,
                "findings": findings,
                "validation": {
                    "environment_id": self.settings.environment_id,
                    "product_id": product_id,
                    "generation": generation,
                    "conforms": shacl["conforms"],
                    "report": shacl["report"],
                    "recorded_at": recorded,
                },
            }
            self.store.replace_derived(product_id, generation, payload)
            self._audit_policy(findings, pointer)
            return {
                "status": "ready",
                "productId": product_id,
                "generation": generation,
                "triples": len(triples),
                "findings": findings,
                "validation": payload["validation"],
            }
        except HydrationBound:
            return {
                "status": "hydration.bound",
                "productId": product_id,
                "generation": generation,
            }
        finally:
            if scratch.exists():
                shutil.rmtree(scratch, ignore_errors=True)

    def hydrate(
        self,
        product_id: str,
        generation: int,
        ontology: dict[str, Any] | None = None,
    ) -> tuple[Graph, list[tuple[str, str, str]]]:
        ontology = ontology or self.ontology_for(product_id, generation)
        graph = Graph()
        graph.bind("rr", RR)
        triples: list[tuple[str, str, str]] = []
        records = self.store.records(generation, product_id)
        edges = self.store.edges(generation, product_id)
        for record in records:
            subject = URIRef(urn(record["id"]))
            class_name = record.get("type") or "Thing"
            graph.add((subject, RDF.type, URIRef(urn(f"class:{class_name}"))))
            graph.add((subject, RDFS.label, Literal(record.get("name") or record["id"])))
            graph.add((subject, RR.view, Literal(record.get("view") or view_for(class_name))))
            if record.get("status"):
                graph.add((subject, RR.status, Literal(record["status"])))
            if record.get("archetype"):
                graph.add((subject, RR.archetype, Literal(record["archetype"])))
            triples.append((record["id"], "rdf:type", class_name))
        for edge in edges:
            if not edge.get("resolved", True):
                continue
            graph.add(
                (
                    URIRef(urn(edge["subject"])),
                    URIRef(urn(f"pred:{edge['relation']}")),
                    URIRef(urn(edge["object"])),
                )
            )
            triples.append((edge["subject"], edge["relation"], edge["object"]))
        for observation in self._latest_observations(product_id):
            graph.add(
                (
                    URIRef(urn(observation["subject"])),
                    URIRef(urn(observation["predicate"])),
                    Literal(observation["object"]),
                )
            )
            triples.append((observation["subject"], observation["predicate"], observation["object"]))
        vocab = (ontology.get("turtle") or {}).get("vocabulary.ttl")
        if vocab:
            graph.parse(data=vocab, format="turtle")
        return graph, triples

    def query(self, product_id: str, sparql: str, generation: int | None = None) -> dict[str, Any]:
        pointer = self.current_generation(product_id)
        if pointer is None:
            return {"error": "missing"}
        generation = int(generation or pointer["generation"])
        pointer = published_manifest(self.lake, product_id, generation)
        if "upstream" in pointer:
            self = copy(self)
            self.store = PublishedView(self.store, self.lake, pointer)
        graph, triples = self.hydrate(product_id, generation, self.ontology_for(product_id, generation))
        if len(triples) > self.settings.hydration_max_triples:
            return {"error": "hydration.bound"}
        result = graph.query(sparql)
        rows = []
        for index, row in enumerate(result):
            if index >= 1000:
                break
            if hasattr(row, "asdict"):
                rows.append({str(key): str(value) for key, value in row.asdict().items()})
            else:
                rows.append({"value": str(row)})
        return {"generation": generation, "results": rows, "ask": bool(result) if result.type == "ASK" else None}

    def observe_once(self) -> list[dict[str, Any]]:
        written = []
        written.extend(self._observe_cluster())
        written.extend(self._observe_decisions())
        return written

    def _shacl(self, graph: Graph, ontology: dict[str, Any] | None = None) -> dict[str, Any]:
        shapes = ((ontology or self.ontology).get("turtle") or {}).get("shapes.ttl")
        if not shapes:
            return {"conforms": True, "report": []}
        try:
            from pyshacl import validate

            conforms, report_graph, _text = validate(
                graph,
                shacl_graph=shapes,
                inference="none",
                abort_on_first=False,
                meta_shacl=False,
                advanced=True,
            )
        except Exception as exc:
            return {"conforms": False, "report": [{"message": str(exc)}]}
        report = []
        sh = Namespace("http://www.w3.org/ns/shacl#")
        for result in report_graph.subjects(RDF.type, sh.ValidationResult):
            focus = report_graph.value(result, sh.focusNode)
            source = report_graph.value(result, sh.sourceShape)
            severity = report_graph.value(result, sh.resultSeverity)
            report.append(
                {
                    "focusNode": str(focus) if focus else "",
                    "sourceShape": str(source) if source else "",
                    "severity": str(severity) if severity else "",
                }
            )
        return {"conforms": bool(conforms), "report": report}

    def _owlrl(self, graph: Graph) -> list[dict[str, Any]]:
        before = set(graph)
        try:
            from owlrl import DeductiveClosure, OWLRL_Semantics

            DeductiveClosure(OWLRL_Semantics).expand(graph)
        except Exception:
            return []
        inferred = []
        for triple in set(graph) - before:
            inferred.append(
                {
                    "subject": str(triple[0]),
                    "predicate": str(triple[1]),
                    "object": str(triple[2]),
                }
            )
        return inferred

    def _reconcile(
        self,
        product_id: str,
        generation: int,
        graph: Graph,
        pointer: dict[str, Any],
        shacl: dict[str, Any],
        inferred: list[dict[str, Any]],
    ) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
        findings: list[dict[str, Any]] = []
        assertions: list[dict[str, Any]] = []
        records = {row["id"]: row for row in self.store.records(generation, product_id)}
        edges = self.store.edges(generation, product_id)
        observations = self._latest_observations(product_id)

        for item in shacl.get("report") or []:
            shape = item.get("sourceShape", "")
            focus = item.get("focusNode", "")
            subject = focus.replace("urn:red-rover:", "")
            if "public-api-authentication" in shape or "PublicApi" in shape:
                findings.append(
                    self._finding(
                        product_id,
                        generation,
                        "reconciliation.policy",
                        subject,
                        "A public API is missing authentication required by ADR-PUBLIC-API.",
                        [subject, "doc:foundation:2026.12:ADR-PUBLIC-API"],
                    )
                )
            elif "acceptance-verified" in shape or "AcceptanceVerified" in shape:
                findings.append(
                    self._finding(
                        product_id,
                        generation,
                        "reconciliation.missing",
                        subject,
                        "An approved acceptance row has no verifies edge.",
                        [subject],
                    )
                )

        verifies = {
            edge["object"]
            for edge in edges
            if edge["relation"] == "verifies" and edge.get("resolved", True)
        }
        for record in records.values():
            if record.get("type") != "Requirement" or record.get("status") not in {"approved", "proposed"}:
                continue
            if record.get("status") != "approved":
                continue
            for row in record.get("acceptance") or []:
                child = f"{record['id']}.{row.get('id')}"
                if child not in verifies and record["id"] not in verifies:
                    findings.append(
                        self._finding(
                            product_id,
                            generation,
                            "reconciliation.missing",
                            record["id"],
                            f"Approved requirement {record['id']} has no verifies edge for {child}.",
                            [record["id"], child],
                        )
                    )

        listeners = {
            obs["subject"]: obs
            for obs in observations
            if obs["predicate"] in {"red-rover:observedListener", "darkfield:observedListener"}
        }
        public_rule = next((row for row in records.values() if row["id"].endswith(":ADR-PUBLIC-API")), None)
        for record in records.values():
            if record.get("type") != "Specification":
                continue
            observation = listeners.get(record["id"])
            if observation and observation["object"] == "unauthenticated":
                target = public_rule["id"] if public_rule else "doc:foundation:2026.12:ADR-PUBLIC-API"
                findings.append(
                    self._finding(
                        product_id,
                        generation,
                        "reconciliation.policy",
                        record["id"],
                        f"{record['id']} violates {target}: observed listener is unauthenticated.",
                        [record["id"], target, observation.get("evidence_ref", "")],
                    )
                )
                assertions.append(
                    self._assertion(
                        product_id,
                        generation,
                        record["id"],
                        "red-rover:violates",
                        target,
                        "reconciliation",
                        [record["id"], target, observation.get("observation_id", "")],
                    )
                )
            runs = [edge for edge in edges if edge["subject"] == record["id"] and edge["relation"] == "usesTechnology"]
            if runs and observation and observation["object"] == "authenticated":
                pass

        for record in records.values():
            design_auth = record.get("authentication") or record.get("auth")
            observation = listeners.get(record["id"])
            if design_auth and observation and observation["object"] != "authenticated" and design_auth:
                findings.append(
                    self._finding(
                        product_id,
                        generation,
                        "reconciliation.drift",
                        record["id"],
                        f"Design names authentication {design_auth} and the observation is {observation['object']}.",
                        [record["id"], observation.get("observation_id", "")],
                    )
                )

        for item in inferred:
            if "classifiedAs" in item["predicate"] or item["predicate"].endswith("type"):
                assertions.append(
                    self._assertion(
                        product_id,
                        generation,
                        item["subject"].replace("urn:red-rover:", ""),
                        "red-rover:classifiedAs",
                        item["object"].replace("urn:red-rover:", ""),
                        "owl-rl",
                        [item["subject"]],
                    )
                )

        # Deduplicate findings by code+subject+statement
        unique = []
        seen = set()
        for finding in findings:
            key = (finding["code"], finding["subject"], finding["statement"])
            if key in seen:
                continue
            seen.add(key)
            unique.append(finding)
        _ = graph, pointer
        return unique, assertions

    def _latest_observations(self, product_id: str) -> list[dict[str, Any]]:
        latest: dict[tuple[str, str], dict[str, Any]] = {}
        for row in self.store.observations(self.settings.environment_id):
            if row.get("product_id") and row["product_id"] != product_id:
                continue
            latest[(row["subject"], row["predicate"])] = row
        return list(latest.values())

    def _observe_cluster(self) -> list[dict[str, Any]]:
        if not self.settings.observe_cluster:
            return []
        try:
            from kubernetes import client, config

            try:
                config.load_incluster_config()
            except Exception:
                config.load_kube_config()
            apps = client.AppsV1Api()
            core = client.CoreV1Api()
            net = client.NetworkingV1Api()
            namespace = self.settings.observe_namespace
            written = []
            ingresses = {item.metadata.name: item for item in net.list_namespaced_ingress(namespace).items}
            services = {item.metadata.name: item for item in core.list_namespaced_service(namespace).items}
            for deploy in apps.list_namespaced_deployment(namespace).items:
                labels = deploy.metadata.labels or {}
                hub = labels.get("red-rover.io/knowledge-id")
                if not hub:
                    continue
                ingress = ingresses.get(deploy.metadata.name)
                annotations = (ingress.metadata.annotations or {}) if ingress else {}
                auth = annotations.get("red-rover.io/auth") or labels.get("red-rover.io/auth")
                listener = "authenticated" if auth and auth != "none" else "unauthenticated"
                row = {
                    "observation_id": str(uuid.uuid4()),
                    "environment_id": self.settings.environment_id,
                    "product_id": hub.split(":")[2] if hub.startswith("doc:product:") else "",
                    "kind": "ingress" if ingress else "workload",
                    "subject": hub,
                    "predicate": "red-rover:observedListener",
                    "object": listener,
                    "evidence_ref": f"{deploy.metadata.uid}:{deploy.metadata.resource_version}",
                    "observed_at": utcnow(),
                }
                self.store.append_observation(row)
                written.append(row)
            _ = services
            return written
        except Exception:
            return []

    def _observe_decisions(self) -> list[dict[str, Any]]:
        if self.settings.store_backend != "clickhouse":
            return []
        try:
            from redrover_graph.store import ClickHouseStore

            if not isinstance(self.store, ClickHouseStore):
                return []
            rows = self.store._query(
                """
                SELECT
                  LogAttributes['red-rover.resource'] AS resource,
                  LogAttributes['red-rover.decision'] AS decision,
                  LogAttributes['red-rover.action'] AS action,
                  TraceId
                FROM audit.otel_logs
                WHERE LogAttributes['red-rover.record'] = 'audit'
                LIMIT 500
                """
            ).result_rows
        except Exception:
            return []
        written = []
        for resource, decision, action, trace_id in rows:
            if action == "reconcile" or not str(resource).startswith("doc:"):
                continue
            row = {
                "observation_id": str(uuid.uuid4()),
                "environment_id": self.settings.environment_id,
                "product_id": str(resource).split(":")[2],
                "kind": "audit-decision",
                "subject": resource,
                "predicate": "red-rover:observedDecision",
                "object": decision,
                "evidence_ref": trace_id,
                "observed_at": utcnow(),
            }
            self.store.append_observation(row)
            written.append(row)
        return written

    def _audit_policy(self, findings: list[dict[str, Any]], pointer: dict[str, Any]) -> None:
        for finding in findings:
            if finding["code"] != "reconciliation.policy":
                continue
            line = {
                "red-rover.record": "audit",
                "red-rover.subject": "semantic-runtime",
                "red-rover.resource": finding["subject"],
                "red-rover.action": "reconcile",
                "red-rover.decision": "violation",
                "red-rover.policy_version": pointer.get("factoryRelease") or "",
            }
            print(json.dumps(line), flush=True)
            emit_otlp_log(line)

    def _finding(
        self,
        product_id: str,
        generation: int,
        code: str,
        subject: str,
        statement: str,
        evidence: list[str],
    ) -> dict[str, Any]:
        return {
            "finding_id": str(uuid.uuid4()),
            "environment_id": self.settings.environment_id,
            "product_id": product_id,
            "generation": generation,
            "code": code,
            "subject": subject,
            "statement": statement,
            "evidence": evidence,
            "status": "open",
            "recorded_at": utcnow(),
        }

    def _assertion(
        self,
        product_id: str,
        generation: int,
        subject: str,
        predicate: str,
        obj: str,
        derivation: str,
        evidence: list[str],
    ) -> dict[str, Any]:
        return {
            "assertion_id": str(uuid.uuid4()),
            "environment_id": self.settings.environment_id,
            "product_id": product_id,
            "generation": generation,
            "named_graph": f"derived:{product_id}:{generation}",
            "subject": subject,
            "predicate": predicate,
            "object": obj,
            "derivation": derivation,
            "evidence": evidence,
            "recorded_at": utcnow(),
        }
