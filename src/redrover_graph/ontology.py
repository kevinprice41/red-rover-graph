"""Load the factory ontology the projector enforces."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import yaml

from redrover_graph.identity import ASSERTED_PREDICATES, DERIVED_PREDICATES


class OntologyError(RuntimeError):
    pass


def load_yaml(path: Path) -> dict[str, Any]:
    if not path.exists():
        raise OntologyError(f"Missing ontology file {path}")
    data = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
    if not isinstance(data, dict):
        raise OntologyError(f"{path} is not a mapping")
    return data


def load_ontology(directory: Path) -> dict[str, Any]:
    types = load_yaml(directory / "types.yaml")
    relations = load_yaml(directory / "relations.yaml")
    classes = types.get("classes") or {}
    predicates = relations.get("predicates") or {}
    if not classes or not predicates:
        raise OntologyError("Ontology is missing classes or predicates")
    declared = set(predicates)
    unknown = declared - ASSERTED_PREDICATES
    if unknown:
        raise OntologyError(f"relations.yaml declares unknown predicates: {sorted(unknown)}")
    missing = (ASSERTED_PREDICATES - {"supportedBy", "informedBy"}) - declared
    if missing:
        raise OntologyError(f"relations.yaml is missing predicates: {sorted(missing)}")
    derived = set((relations.get("derived") or {}).keys()) or DERIVED_PREDICATES
    turtle = {}
    for name in ("vocabulary.ttl", "shapes.ttl", "policy.ttl"):
        path = directory / name
        turtle[name] = path.read_text(encoding="utf-8") if path.exists() else ""
    return {
        "types": types,
        "relations": relations,
        "classes": classes,
        "predicates": declared,
        "derived": derived,
        "turtle": turtle,
        "directory": str(directory),
    }


def class_contract(ontology: dict[str, Any], class_name: str) -> dict[str, Any]:
    return dict((ontology.get("classes") or {}).get(class_name) or {})
