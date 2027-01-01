"""Opinionated SDLC stages. Collections, foundation hops, and registry kinds."""

from __future__ import annotations

from typing import Any

from redrover_graph.identity import parse_key

STAGES: dict[str, dict[str, Any]] = {
    "discovery": {
        "id": "discovery",
        "name": "Product discovery and requirements",
        "agent": "AGT-DISCOVERY",
        "harnessId": "factory.discovery",
        "workflow": "WFL-DISCOVERY",
        "reads": ["product", "clients", "industries", "policies", "discovery", "evidence", "requirements", "observations", "implementations"],
        "writes": ["clients", "industries", "policies", "discovery", "evidence", "requirements"],
        "foundation": [],
        "registryKinds": ["agent", "skill", "tool"],
        "predicates": ["operatesIn", "holds", "appliesTo", "derivedFrom", "constrains", "informs"],
    },
    "design": {
        "id": "design",
        "name": "Product design",
        "agent": "AGT-DESIGN",
        "harnessId": "factory.design",
        "workflow": "WFL-DESIGN",
        "reads": [
            "product",
            "clients",
            "industries",
            "policies",
            "requirements",
            "discovery",
            "evidence",
            "design-system",
            "product-design",
            "components",
            "registry/components",
        ],
        "writes": ["product-design", "components"],
        "foundation": ["design-system"],
        "registryKinds": ["agent", "skill", "tool", "component"],
        "predicates": ["specifies", "uses", "extends", "realizes"],
    },
    "architecture": {
        "id": "architecture",
        "name": "Product architecture",
        "agent": "AGT-ARCHITECTURE",
        "harnessId": "factory.architecture",
        "workflow": "WFL-ARCHITECTURE",
        "reads": [
            "product",
            "clients",
            "industries",
            "policies",
            "requirements",
            "product-design",
            "components",
            "architecture",
            "specifications",
            "interfaces",
            "domain",
            "services",
        ],
        "writes": ["architecture", "specifications", "interfaces", "domain", "services"],
        "foundation": ["decisions", "stack", "contracts"],
        "registryKinds": ["agent", "skill", "tool", "solution"],
        "predicates": [
            "informedBy",
            "conformsTo",
            "governs",
            "constrains",
            "constrainedBy",
            "allocatedTo",
            "usesTechnology",
            "realizes",
            "realizedBy",
            "specifies",
        ],
    },
}

STAGE_IDS = set(STAGES)


def stage_contract(stage: str) -> dict[str, Any]:
    if stage not in STAGES:
        raise ValueError(f"stage must be one of {sorted(STAGE_IDS)}")
    return dict(STAGES[stage])


def collections_for(stage: str, *, write: bool = False) -> set[str]:
    contract = stage_contract(stage)
    names = set(contract["writes"] if write else contract["reads"])
    if not write:
        names.update(contract["foundation"])
    return names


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
    identifier = str(record.get("id") or "")
    local = identifier.split(":")[-1]
    prefixes = {
        "CLI-": "clients",
        "IND-": "industries",
        "WLD-": "policies",
        "RUN-": "discovery",
        "SRC-": "evidence",
        "REQ-": "requirements",
        "FLOW-": "product-design",
        "CMP-": "components",
        "ADR-": "architecture",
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
    }
    for prefix, collection in prefixes.items():
        if local.startswith(prefix):
            return collection
    return ""


def in_stage(record: dict[str, Any], stage: str) -> bool:
    collection = record_collection(record)
    allowed = collections_for(stage)
    if collection in allowed:
        return True
    record_stage = str(record.get("stage") or "")
    return bool(record_stage) and record_stage == stage
