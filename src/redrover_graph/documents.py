"""Parse a hub document: address, envelope, body, and typed links."""

from __future__ import annotations

import hashlib
import re
from dataclasses import dataclass, field
from typing import Any

import yaml

from redrover_graph.identity import ASSERTED_PREDICATES, Address, parse_key, registry_kind, view_for

FRONTMATTER = re.compile(r"^---\n(.*?)\n---\n?(.*)$", re.DOTALL)
HEADING = re.compile(r"^(#{1,6})\s+(.+?)\s*$")
WIKILINK = re.compile(r"\[\[([^\]]+)\]\]")
MDLINK = re.compile(r"\[([^\]]*)\]\(([^)]+)\)")
TABLE_ROW = re.compile(r"^\|(.+)\|$")


@dataclass
class Finding:
    code: str
    subject: str
    statement: str
    evidence: list[str] = field(default_factory=list)

    def as_dict(self) -> dict[str, Any]:
        return {
            "code": self.code,
            "subject": self.subject,
            "statement": self.statement,
            "evidence": self.evidence,
        }


@dataclass
class Edge:
    subject: str
    predicate: str
    object: str
    origin: str
    site: str
    also_from: list[str] = field(default_factory=list)
    resolved: bool = True
    target_namespace: str | None = None
    generation: int = 0
    anchor: dict[str, str] = field(default_factory=dict)

    def as_dict(self) -> dict[str, Any]:
        payload = {
            "subject": self.subject,
            "relation": self.predicate,
            "object": self.object,
            "origin": self.origin,
            "site": self.site,
            "alsoFrom": self.also_from,
            "resolved": self.resolved,
            "generation": self.generation,
            "anchor": self.anchor,
        }
        if self.target_namespace:
            payload["targetNamespace"] = self.target_namespace
        return payload


@dataclass
class Document:
    address: Address
    envelope: dict[str, Any]
    body: str
    sections: dict[str, str]
    tables: dict[str, list[dict[str, str]]]
    children: list[dict[str, Any]]
    edges: list[Edge]
    findings: list[Finding]
    raw: str
    content_hash: str
    version_id: str
    bucket: str
    labels: list[str] = field(default_factory=list)

    @property
    def id(self) -> str:
        return self.address.id

    def record(self, generation: int) -> dict[str, Any]:
        scalars = {
            key: value
            for key, value in self.envelope.items()
            if not isinstance(value, list)
        }
        record = {
            **scalars,
            "id": self.id,
            "type": self.address.class_name,
            "view": view_for(self.address.class_name, self.address.corpus),
            "generation": generation,
            "anchor": {
                "bucket": self.bucket,
                "key": self.address.key,
                "versionId": self.version_id,
                "contentHash": self.content_hash,
            },
        }
        for name, rows in self.tables.items():
            record[name] = rows
        record["labels"] = list(self.labels)
        return record


def content_hash(raw: str) -> str:
    digest = hashlib.sha256(raw.encode("utf-8")).hexdigest()
    return f"sha256:{digest}"


def type_matches_collection(declared: str, class_name: str, ontology: dict[str, Any] | None) -> bool:
    if not declared or declared == class_name:
        return True
    classes = (ontology or {}).get("classes") or {}
    current = declared
    seen: set[str] = set()
    while current and current not in seen:
        seen.add(current)
        spec = classes.get(current) or {}
        parent = spec.get("subclassOf")
        if isinstance(parent, dict):
            parent = parent.get("id")
        if parent == class_name:
            return True
        current = str(parent or "")
    return False


def parse_document(
    key: str,
    raw: str,
    *,
    version_id: str = "local",
    bucket: str = "local",
    ontology: dict[str, Any] | None = None,
) -> Document | None:
    address = parse_key(key)
    if address is None:
        return None
    match = FRONTMATTER.match(raw)
    findings: list[Finding] = []
    if not match:
        envelope: dict[str, Any] = {}
        body = raw
        findings.append(
            Finding("schema.envelope", address.id, "Document is missing YAML frontmatter.")
        )
    else:
        loaded = yaml.safe_load(match.group(1)) or {}
        envelope = loaded if isinstance(loaded, dict) else {}
        body = match.group(2)

    local = str(envelope.get("id", address.local_id))
    if address.collection != "product" and local != address.local_id:
        findings.append(
            Finding(
                "schema.identity",
                address.id,
                f"Frontmatter id {local} does not match filename {address.local_id}.",
            )
        )
    declared_type = envelope.get("type")
    if declared_type and not type_matches_collection(str(declared_type), address.class_name, ontology):
        findings.append(
            Finding(
                "schema.type",
                address.id,
                f"Frontmatter type {declared_type} does not match collection class {address.class_name}.",
            )
        )

    sections, tables = split_body(body)
    children = child_records(address, tables)
    edges = extract_edges(address, envelope, sections, body, findings, ontology)
    labels = resolve_labels(address, envelope)
    return Document(
        address=address,
        envelope=envelope,
        body=body,
        sections=sections,
        tables=tables,
        children=children,
        edges=edges,
        findings=findings,
        raw=raw,
        content_hash=content_hash(raw),
        version_id=version_id,
        bucket=bucket,
        labels=labels,
    )


def split_body(body: str) -> tuple[dict[str, str], dict[str, list[dict[str, str]]]]:
    sections: dict[str, list[str]] = {}
    current = "_preamble"
    sections[current] = []
    for line in body.splitlines():
        heading = HEADING.match(line)
        if heading and len(heading.group(1)) == 2:
            current = heading.group(2).strip()
            sections.setdefault(current, [])
            continue
        sections.setdefault(current, []).append(line)
    rendered = {name: "\n".join(lines).strip() for name, lines in sections.items()}
    tables = {name: parse_table(text) for name, text in rendered.items() if parse_table(text)}
    return rendered, tables


def parse_table(text: str) -> list[dict[str, str]]:
    rows = [line.strip() for line in text.splitlines() if TABLE_ROW.match(line.strip())]
    if len(rows) < 2:
        return []
    headers = [cell.strip() for cell in rows[0].strip("|").split("|")]
    if all(set(cell) <= {"-", ":", " "} for cell in rows[1].strip("|").split("|")):
        data_rows = rows[2:]
    else:
        data_rows = rows[1:]
    parsed: list[dict[str, str]] = []
    for row in data_rows:
        cells = [cell.strip() for cell in row.strip("|").split("|")]
        if len(cells) != len(headers):
            continue
        parsed.append(dict(zip(headers, cells, strict=True)))
    return parsed


def child_records(address: Address, tables: dict[str, list[dict[str, str]]]) -> list[dict[str, Any]]:
    children: list[dict[str, Any]] = []
    for name, rows in tables.items():
        for index, row in enumerate(rows, start=1):
            row_id = row.get("id") or str(index)
            child_id = f"{address.local_id}.{row_id}"
            children.append(
                {
                    "id": hub_child(address, child_id),
                    "parent": address.id,
                    "table": name,
                    "fields": row,
                }
            )
    return children


def hub_child(address: Address, child_id: str) -> str:
    return f"doc:{address.corpus}:{address.scope}:{child_id}"


def extract_edges(
    address: Address,
    envelope: dict[str, Any],
    sections: dict[str, str],
    body: str,
    findings: list[Finding],
    ontology: dict[str, Any] | None,
) -> list[Edge]:
    allowed = set(ASSERTED_PREDICATES)
    if ontology:
        allowed = set(ontology.get("predicates", allowed)) | {"partOf", "references"}
    envelope_edges: dict[tuple[str, str], Edge] = {}
    section_edges: dict[tuple[str, str], Edge] = {}

    for key, value in envelope.items():
        if key in {"id", "type", "name", "status", "schemaVersion", "labels"}:
            continue
        if not isinstance(value, list):
            continue
        if key not in allowed and key not in ASSERTED_PREDICATES:
            findings.append(
                Finding("schema.closed", address.id, f"Envelope key {key} is not a declared predicate.")
            )
            continue
        if key not in allowed:
            findings.append(
                Finding("ontology.predicate", address.id, f"Predicate {key} is outside the ontology vocabulary.")
            )
            continue
        for index, token in enumerate(value):
            target = str(token)
            envelope_edges[(key, target)] = Edge(
                subject=address.id,
                predicate=key,
                object=target,
                origin="frontmatter",
                site=f"frontmatter.{key}[{index}]",
            )

    for heading, text in sections.items():
        if heading not in allowed:
            continue
        for index, token in enumerate(link_targets(text)):
            section_edges[(heading, token)] = Edge(
                subject=address.id,
                predicate=heading,
                object=token,
                origin="body",
                site=f"body.{heading}[{index}]",
            )

    merged: dict[tuple[str, str], Edge] = {}
    for key, edge in envelope_edges.items():
        other = section_edges.get(key)
        if other:
            edge.also_from.append(other.site)
        merged[key] = edge
    for key, edge in section_edges.items():
        if key not in merged:
            # Envelope wins when the two sites name different targets for one predicate.
            envelope_targets = {item[1] for item in envelope_edges if item[0] == key[0]}
            if envelope_targets and key[1] not in envelope_targets:
                findings.append(
                    Finding(
                        "schema.conflict",
                        address.id,
                        f"Body {key[0]} names {key[1]} and the envelope does not.",
                        evidence=[edge.site],
                    )
                )
                continue
            merged[key] = edge

    prose = "\n".join(
        text for name, text in sections.items() if name not in allowed and name != "_preamble"
    )
    for index, token in enumerate(WIKILINK.findall(body)):
        pair = ("references", token)
        if pair not in merged:
            merged[pair] = Edge(
                subject=address.id,
                predicate="references",
                object=token,
                origin="wikilink",
                site=f"body.wikilink[{index}]",
            )
    _ = prose
    return list(merged.values())


def link_targets(text: str) -> list[str]:
    targets: list[str] = []
    for match in MDLINK.finditer(text):
        href = match.group(2).strip()
        targets.append(token_from_href(href) or match.group(1).split("·")[0].strip())
    for line in text.splitlines():
        stripped = line.strip()
        if stripped.startswith("- ") and "](" not in stripped:
            token = stripped[2:].strip()
            if token:
                targets.append(token.split()[0])
    return [item for item in targets if item]


def default_labels(address: Address) -> list[str]:
    collection = address.collection
    labels: list[str]
    if address.corpus == "foundation":
        labels = [
            "rr:foundation",
            "rr:foundation:hub",
            f"rr:foundation:hub:{collection}",
            "rr:class:internal",
        ]
        kind = registry_kind(address.class_name) if collection.startswith("registry/") else None
        if kind:
            labels.append(f"rr:foundation:registry:{kind}")
        return labels
    product_id = address.scope
    labels = [
        f"rr:product:{product_id}",
        f"rr:product:{product_id}:hub",
        f"rr:product:{product_id}:hub:{collection}",
        "rr:class:product",
    ]
    kind = registry_kind(address.class_name) if collection.startswith("registry/") else None
    if kind:
        labels.append(f"rr:product:{product_id}:registry:{kind}")
    return labels


def frontmatter_labels(envelope: dict[str, Any]) -> list[str]:
    raw = envelope.get("labels") or []
    if isinstance(raw, str):
        raw = [raw]
    if not isinstance(raw, list):
        return []
    return [str(item) for item in raw if str(item)]


def resolve_labels(address: Address, envelope: dict[str, Any] | None = None) -> list[str]:
    labels: list[str] = []
    for item in [*default_labels(address), *frontmatter_labels(envelope or {})]:
        if item not in labels:
            labels.append(item)
    return labels


def labels_for_hub(hub: str, record: dict[str, Any] | None = None) -> list[str]:
    record = record or {}
    stored = record.get("labels")
    if isinstance(stored, list) and stored:
        return [str(item) for item in stored]
    key = str((record.get("anchor") or {}).get("key") or "")
    address = parse_key(key) if key else None
    if address is not None:
        return resolve_labels(address, {"labels": stored or []})
    return default_labels_from_hub(hub, record)


def default_labels_from_hub(hub: str, record: dict[str, Any] | None = None) -> list[str]:
    record = record or {}
    parts = hub.split(":")
    if len(parts) < 4 or parts[0] != "doc" or parts[1] not in {"foundation", "product"}:
        return []
    corpus, scope = parts[1], parts[2]
    collection = _collection_from_record(hub, record)
    class_name = str(record.get("type") or "")
    address = Address(
        corpus=corpus,
        scope=scope,
        collection=collection or "document",
        local_id=parts[-1],
        class_name=class_name,
        key="",
        namespace="",
    )
    return resolve_labels(address, {"labels": record.get("labels") or []})


def ensure_record_labels(record: dict[str, Any]) -> dict[str, Any]:
    labels = labels_for_hub(str(record.get("id") or ""), record)
    if labels:
        record["labels"] = labels
    return record


def _collection_from_record(hub: str, record: dict[str, Any]) -> str:
    key = str((record.get("anchor") or {}).get("key") or "")
    address = parse_key(key) if key else None
    if address is not None:
        return address.collection
    parts = key.split("/")
    if "registry" in parts:
        index = parts.index("registry")
        if index + 1 < len(parts):
            return f"registry/{parts[index + 1]}"
    if len(parts) >= 2 and parts[-1].endswith(".md"):
        return parts[-2]
    local = hub.split(":")[-1]
    prefixes = {
        "CLI-": "clients",
        "IND-": "industries",
        "WLD-": "policies",
        "RUN-": "discovery",
        "SRC-": "evidence",
        "REQ-": "requirements",
        "FLOW-": "product-design",
        "CMP-": "components",
        "SPEC-": "specifications",
        "OP-": "domain",
        "SVC-": "services",
        "SYM-": "implementations",
        "SIG-": "observations",
        "TEST-": "verifications",
        "IF-": "interfaces",
        "PRIM-": "design-system",
        "STACK-": "stack",
        "PLAT-": "contracts",
        "AGT-": "registry/agents",
        "SKL-": "registry/skills",
        "TOL-": "registry/tools",
        "WFL-": "registry/workflows",
        "SCR-": "registry/scripts",
    }
    if local.startswith("ADR-"):
        return "decisions" if hub.startswith("doc:foundation:") else "architecture"
    for prefix, collection in prefixes.items():
        if local.startswith(prefix):
            return collection
    return ""


def token_from_href(href: str) -> str | None:
    href = href.split("#", 1)[0]
    if href.startswith("foundation:"):
        return href
    name = href.rsplit("/", 1)[-1]
    if name == "product.md":
        return None
    if name.endswith(".md"):
        return name[:-3]
    return name or None
