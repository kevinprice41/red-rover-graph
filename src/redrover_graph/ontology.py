"""Load the factory ontology the projector enforces."""

from __future__ import annotations

import re
from pathlib import Path
from typing import Any

import yaml

from redrover_graph.identity import ASSERTED_PREDICATES, DERIVED_PREDICATES

NAME = re.compile(r"^[A-Za-z][A-Za-z0-9]*$")
OPEN_ENDS = {"Any", "Child"}
FACTORY_RELEASE = re.compile(r"""^factoryRelease:\s*['"]?([^'"\n]+)['"]?\s*$""", re.MULTILINE)
CLIENT_ID = re.compile(r"""^clientId:\s*['"]?([^'"\n]+)['"]?\s*$""", re.MULTILINE)
INDUSTRY_ID = re.compile(r"""^industryId:\s*['"]?([^'"\n]+)['"]?\s*$""", re.MULTILINE)
FOUNDATION_FILES = (
    "manifest.yaml",
    "types.yaml",
    "relations.yaml",
    "vocabulary.ttl",
    "shapes.ttl",
    "policy.ttl",
)
OBJECT_KINDS = ("concepts", "classes", "predicates", "shapes")
EXTENSION_KEY = "documentation/products/{product_id}/ontology/extension.yaml"
PRODUCT_MANIFEST_KEY = "documentation/products/{product_id}/ontology/manifest.yaml"


class OntologyError(RuntimeError):
    pass


def load_yaml(path: Path) -> dict[str, Any]:
    if not path.exists():
        raise OntologyError(f"Missing ontology file {path}")
    return parse_yaml_text(path.read_text(encoding="utf-8"), str(path))


def parse_yaml_text(text: str, label: str) -> dict[str, Any]:
    data = yaml.safe_load(text) or {}
    if not isinstance(data, dict):
        raise OntologyError(f"{label} is not a mapping")
    return data


def foundation_ontology_key(release: str, name: str) -> str:
    return f"documentation/foundation/{release}/ontology/{name}"


def foundation_object_key(release: str, kind: str, name: str) -> str:
    return f"documentation/foundation/{release}/ontology/objects/{kind}/{name}.yaml"


def product_extension_key(product_id: str) -> str:
    return EXTENSION_KEY.format(product_id=product_id)


def product_manifest_key(product_id: str) -> str:
    return PRODUCT_MANIFEST_KEY.format(product_id=product_id)


def product_object_key(product_id: str, kind: str, name: str) -> str:
    return f"documentation/products/{product_id}/ontology/objects/{kind}/{name}.yaml"


def product_object_version_key(product_id: str, kind: str, name: str, version: int) -> str:
    return f"documentation/products/{product_id}/ontology/versions/{kind}/{name}/{version}.yaml"


def factory_releases(lake: Any) -> list[str]:
    releases = set()
    for key in lake.list_keys("documentation/foundation/"):
        parts = key.split("/")
        if len(parts) >= 3 and parts[2] != "platform":
            releases.add(parts[2])
    return sorted(releases)


def default_factory_release(lake: Any) -> str:
    releases = factory_releases(lake)
    if not releases:
        raise OntologyError("No factory release ontology is on the lake")
    return releases[-1]


def product_factory_release(lake: Any, product_id: str, fallback: str | None = None) -> str:
    obj = lake.get(f"documentation/products/{product_id}/product.md")
    if obj is not None:
        match = FACTORY_RELEASE.search(obj.body)
        if match:
            return match.group(1).strip()
    pointer = None
    if hasattr(lake, "read_json"):
        pointer = lake.read_json(f"documentation/projections/product/{product_id}/current.json")
    if pointer and pointer.get("factoryRelease"):
        return str(pointer["factoryRelease"])
    return fallback or default_factory_release(lake)


def parse_ontology_files(files: dict[str, str], source: str = "") -> dict[str, Any]:
    if not files.get("types.yaml") or not files.get("relations.yaml"):
        raise OntologyError(f"Ontology at {source or 'lake'} is missing types.yaml or relations.yaml")
    types = parse_yaml_text(files["types.yaml"], "types.yaml")
    relations = parse_yaml_text(files["relations.yaml"], "relations.yaml")
    classes = types.get("classes") or {}
    predicates = relations.get("predicates") or {}
    if not classes or not predicates:
        raise OntologyError("Ontology is missing classes or predicates")
    declared = set(predicates)
    unknown = declared - ASSERTED_PREDICATES
    if unknown:
        raise OntologyError(f"relations.yaml declares unknown predicates: {sorted(unknown)}")
    missing = ASSERTED_PREDICATES - declared
    if missing:
        raise OntologyError(f"relations.yaml is missing predicates: {sorted(missing)}")
    derived = set((relations.get("derived") or {}).keys()) or DERIVED_PREDICATES
    turtle = {name: files.get(name) or "" for name in ("vocabulary.ttl", "shapes.ttl", "policy.ttl")}
    manifest = parse_yaml_text(files["manifest.yaml"], "manifest.yaml") if files.get("manifest.yaml") else {}
    release = str(manifest.get("factoryRelease") or "")
    version = str(manifest.get("ontologyVersion") or release or "")
    return {
        "types": types,
        "relations": relations,
        "classes": classes,
        "predicates": declared,
        "derived": derived,
        "turtle": turtle,
        "files": files,
        "manifest": manifest,
        "source": source,
        "directory": source,
        "factoryRelease": release,
        "ontologyVersion": version,
    }


def load_ontology(directory: Path) -> dict[str, Any]:
    files = {}
    for name in FOUNDATION_FILES:
        path = directory / name
        files[name] = path.read_text(encoding="utf-8") if path.exists() else ""
    return parse_ontology_files(files, source=str(directory))


def parse_ref(value: Any) -> dict[str, Any]:
    if isinstance(value, dict):
        name = str(value.get("id") or value.get("name") or "")
        version = value.get("ontologyVersion")
        ref = {"id": name}
        if version not in (None, ""):
            ref["ontologyVersion"] = int(version)
        if value.get("layer"):
            ref["layer"] = str(value["layer"])
        return ref
    return {"id": str(value or "")}


def ref_id(value: Any) -> str:
    return parse_ref(value)["id"]


def _as_refs(value: Any) -> list[dict[str, Any]]:
    if value in (None, ""):
        return []
    if isinstance(value, list):
        return [parse_ref(item) for item in value]
    return [parse_ref(value)]


def empty_pins() -> dict[str, dict[str, int]]:
    return {kind: {} for kind in OBJECT_KINDS}


def load_foundation_objects(lake: Any, release: str) -> dict[str, Any]:
    objects: dict[str, dict[str, Any]] = {kind: {} for kind in OBJECT_KINDS}
    pins = empty_pins()
    prefix = f"documentation/foundation/{release}/ontology/objects/"
    for key in lake.list_keys(prefix):
        parts = key.split("/")
        if len(parts) < 7 or not parts[-1].endswith(".yaml"):
            continue
        kind = parts[-2]
        name = parts[-1][:-5]
        if kind not in objects:
            continue
        obj = lake.get(key)
        if obj is None:
            continue
        body = parse_yaml_text(obj.body, key)
        objects[kind][name] = body
        pins[kind][name] = int(body.get("ontologyVersion") or 1)
    return {"objects": objects, "pins": pins}


def load_ontology_from_lake(lake: Any, release: str) -> dict[str, Any]:
    files: dict[str, str] = {}
    versions: dict[str, str] = {}
    for name in FOUNDATION_FILES:
        obj = lake.get(foundation_ontology_key(release, name))
        files[name] = obj.body if obj is not None else ""
        if obj is not None:
            versions[name] = obj.version_id
    ontology = parse_ontology_files(files, source=f"documentation/foundation/{release}/ontology")
    ontology["factoryRelease"] = ontology.get("factoryRelease") or release
    ontology["foundationVersions"] = versions
    foundation_objects = load_foundation_objects(lake, release)
    ontology["foundationObjects"] = foundation_objects["objects"]
    ontology["foundationObjectPins"] = foundation_objects["pins"]
    return ontology


def _load_product_object(lake: Any, product_id: str, kind: str, name: str, version: int) -> dict[str, Any] | None:
    obj = lake.get(product_object_version_key(product_id, kind, name, version))
    if obj is None:
        current = lake.get(product_object_key(product_id, kind, name))
        if current is None:
            return None
        body = parse_yaml_text(current.body, current.key)
        if int(body.get("ontologyVersion") or 1) != version:
            return None
        return body
    return parse_yaml_text(obj.body, obj.key)


def compose_extension(objects: dict[str, dict[str, Any]]) -> dict[str, Any]:
    extension = empty_extension()
    for name, spec in (objects.get("concepts") or {}).items():
        extension["concepts"][name] = {
            key: value
            for key, value in spec.items()
            if key not in {"id", "kind", "layer", "ontologyVersion"}
        }
        extension["concepts"][name]["ontologyVersion"] = int(spec.get("ontologyVersion") or 1)
    for name, spec in (objects.get("classes") or {}).items():
        parent = parse_ref(spec.get("subclassOf"))
        extension["classes"][name] = {
            key: value
            for key, value in spec.items()
            if key not in {"id", "kind", "layer", "ontologyVersion", "subclassOf"}
        }
        extension["classes"][name]["subclassOf"] = parent["id"]
        extension["classes"][name]["subclassOfVersion"] = parent.get("ontologyVersion")
        extension["classes"][name]["ontologyVersion"] = int(spec.get("ontologyVersion") or 1)
        extension["classes"][name]["cites"] = {"subclassOf": parent}
    for name, spec in (objects.get("predicates") or {}).items():
        domain = _as_refs(spec.get("domain"))
        range_ = _as_refs(spec.get("range"))
        extension["predicates"][name] = {
            key: value
            for key, value in spec.items()
            if key not in {"id", "kind", "layer", "ontologyVersion", "domain", "range"}
        }
        extension["predicates"][name]["domain"] = [item["id"] for item in domain]
        extension["predicates"][name]["range"] = [item["id"] for item in range_]
        extension["predicates"][name]["ontologyVersion"] = int(spec.get("ontologyVersion") or 1)
        extension["predicates"][name]["cites"] = {"domain": domain, "range": range_}
    for name, spec in (objects.get("shapes") or {}).items():
        target = parse_ref(spec.get("targetClass"))
        extension["shapes"][name] = {
            key: value
            for key, value in spec.items()
            if key not in {"id", "kind", "layer", "ontologyVersion", "targetClass"}
        }
        if target["id"]:
            extension["shapes"][name]["targetClass"] = target["id"]
            extension["shapes"][name]["cites"] = {"targetClass": target}
        extension["shapes"][name]["ontologyVersion"] = int(spec.get("ontologyVersion") or 1)
    return extension


def load_product_extension(lake: Any, product_id: str) -> tuple[dict[str, Any], dict[str, Any]]:
    manifest_obj = lake.get(product_manifest_key(product_id))
    manifest = parse_yaml_text(manifest_obj.body, "ontology/manifest.yaml") if manifest_obj is not None else {}
    pins = empty_pins()
    raw_pins = manifest.get("objects") or {}
    objects: dict[str, dict[str, Any]] = {kind: {} for kind in OBJECT_KINDS}
    if raw_pins:
        for kind in OBJECT_KINDS:
            for name, version in (raw_pins.get(kind) or {}).items():
                version = int(version)
                body = _load_product_object(lake, product_id, kind, str(name), version)
                if body is None:
                    raise OntologyError(f"Product ontology object {kind}/{name}@{version} is missing")
                objects[kind][str(name)] = body
                pins[kind][str(name)] = version
        extension = compose_extension(objects)
    else:
        obj = lake.get(product_extension_key(product_id))
        extension = parse_extension(obj.body if obj is not None else None)
        pins = empty_pins()
    info = {
        "objects": pins,
        "citations": {
            kind: {
                name: (objects.get(kind) or {}).get(name)
                for name in pins[kind]
            }
            for kind in OBJECT_KINDS
        },
        "factoryRelease": manifest.get("factoryRelease"),
        "key": product_manifest_key(product_id),
        "currentKey": product_extension_key(product_id),
    }
    return extension, info


def class_contract(ontology: dict[str, Any], class_name: str) -> dict[str, Any]:
    return dict((ontology.get("classes") or {}).get(class_name) or {})


def empty_extension() -> dict[str, Any]:
    return {"schemaVersion": "1.0", "concepts": {}, "classes": {}, "predicates": {}, "shapes": {}}


def parse_extension(data: Any) -> dict[str, Any]:
    if data in (None, ""):
        return empty_extension()
    if isinstance(data, str):
        loaded = yaml.safe_load(data) or {}
    else:
        loaded = data
    if not isinstance(loaded, dict):
        raise OntologyError("Product ontology extension is not a mapping")
    extension = empty_extension()
    extension["schemaVersion"] = str(loaded.get("schemaVersion") or "1.0")
    for key in OBJECT_KINDS:
        value = loaded.get(key) or {}
        if not isinstance(value, dict):
            raise OntologyError(f"Product ontology {key} is not a mapping")
        extension[key] = value
    return extension


def _as_list(value: Any) -> list[str]:
    if value in (None, ""):
        return []
    if isinstance(value, list):
        return [ref_id(item) for item in value]
    return [ref_id(value)]


def merge_ontology(foundation: dict[str, Any], extension: dict[str, Any] | None = None) -> dict[str, Any]:
    extension = parse_extension(extension or empty_extension())
    foundation_classes = dict(foundation.get("classes") or {})
    foundation_predicates = set(foundation.get("predicates") or [])
    reserved = set(foundation_classes) | foundation_predicates | set(DERIVED_PREDICATES) | {
        name.split(":")[-1] for name in DERIVED_PREDICATES
    } | set((foundation.get("concepts") or {}).keys()) | set((foundation.get("productShapes") or {}).keys())
    concepts = dict(extension.get("concepts") or {})
    classes = dict(extension.get("classes") or {})
    predicates = dict(extension.get("predicates") or {})
    shapes = dict(extension.get("shapes") or {})

    for name in [*concepts, *classes, *predicates, *shapes]:
        if not NAME.match(str(name)):
            raise OntologyError(f"Ontology name {name} is not an identifier")
        if name in reserved:
            raise OntologyError(f"Product ontology cannot redefine foundation name {name}")

    known_classes = set(foundation_classes) | set(classes)
    known_ends = known_classes | set(concepts) | OPEN_ENDS
    for name, spec in classes.items():
        if not isinstance(spec, dict):
            raise OntologyError(f"Product class {name} is not a mapping")
        parent = ref_id(spec.get("subclassOf"))
        if parent not in foundation_classes and parent not in classes:
            raise OntologyError(f"Product class {name} must subclass a known class")
        if parent == name:
            raise OntologyError(f"Product class {name} cannot subclass itself")

    for name, spec in predicates.items():
        if not isinstance(spec, dict):
            raise OntologyError(f"Product predicate {name} is not a mapping")
        domain = _as_list(spec.get("domain"))
        range_ = _as_list(spec.get("range"))
        if not domain or not range_:
            raise OntologyError(f"Product predicate {name} needs domain and range")
        unknown = [item for item in [*domain, *range_] if item not in known_ends]
        if unknown:
            raise OntologyError(f"Product predicate {name} names unknown ends: {unknown}")

    merged_classes = dict(foundation_classes)
    for name, spec in classes.items():
        parent_name = ref_id(spec.get("subclassOf"))
        parent = foundation_classes.get(parent_name) or classes.get(parent_name) or {}
        merged_classes[name] = {
            **parent,
            **spec,
            "layer": "product",
            "subclassOf": parent_name,
        }

    merged = dict(foundation)
    merged["classes"] = merged_classes
    merged["predicates"] = foundation_predicates | set(predicates)
    merged["concepts"] = {**(foundation.get("concepts") or {}), **concepts}
    merged["extension"] = extension
    merged["productPredicates"] = {**(foundation.get("productPredicates") or {}), **predicates}
    merged["productClasses"] = {**(foundation.get("productClasses") or {}), **classes}
    merged["productShapes"] = {**(foundation.get("productShapes") or {}), **shapes}
    return merged


def product_turtle(ontology: dict[str, Any]) -> str:
    lines = [
        "@prefix rr: <https://red-rover.local/vocab#> .",
        "@prefix owl: <http://www.w3.org/2002/07/owl#> .",
        "@prefix rdfs: <http://www.w3.org/2000/01/rdf-schema#> .",
        "",
    ]
    for name, spec in (ontology.get("productClasses") or {}).items():
        parent = ref_id((spec or {}).get("subclassOf"))
        lines.append(f"rr:{name} a owl:Class .")
        if parent:
            lines.append(f"rr:{name} rdfs:subClassOf rr:{parent} .")
    for name, spec in (ontology.get("productPredicates") or {}).items():
        kinds = "owl:ObjectProperty, owl:TransitiveProperty" if (spec or {}).get("transitive") else "owl:ObjectProperty"
        lines.append(f"rr:{name} a {kinds} .")
        for domain in _as_list((spec or {}).get("domain")):
            if domain not in OPEN_ENDS:
                lines.append(f"rr:{name} rdfs:domain rr:{domain} .")
        for range_ in _as_list((spec or {}).get("range")):
            if range_ not in OPEN_ENDS:
                lines.append(f"rr:{name} rdfs:range rr:{range_} .")
    return "\n".join(lines) + "\n"


def product_scope_pins(lake: Any, product_id: str) -> dict[str, str]:
    obj = lake.get(f"documentation/products/{product_id}/product.md")
    pins = {"clientId": "", "industryId": ""}
    if obj is None:
        return pins
    client = CLIENT_ID.search(obj.body)
    industry = INDUSTRY_ID.search(obj.body)
    if client:
        pins["clientId"] = client.group(1).strip()
    if industry:
        pins["industryId"] = industry.group(1).strip()
    return pins


def scope_ontology_prefix(kind: str, scope_id: str) -> str:
    return f"documentation/{kind}/{scope_id}/ontology"


def load_scope_extension(lake: Any, kind: str, scope_id: str) -> tuple[dict[str, Any], dict[str, Any]]:
    prefix = scope_ontology_prefix(kind, scope_id)
    manifest_obj = lake.get(f"{prefix}/manifest.yaml")
    manifest = parse_yaml_text(manifest_obj.body, f"{kind}/ontology/manifest.yaml") if manifest_obj is not None else {}
    pins = empty_pins()
    raw_pins = manifest.get("objects") or {}
    objects: dict[str, dict[str, Any]] = {item: {} for item in OBJECT_KINDS}
    if raw_pins:
        for object_kind in OBJECT_KINDS:
            for name, version in (raw_pins.get(object_kind) or {}).items():
                version = int(version)
                version_obj = lake.get(f"{prefix}/versions/{object_kind}/{name}/{version}.yaml")
                current = version_obj or lake.get(f"{prefix}/objects/{object_kind}/{name}.yaml")
                if current is None:
                    raise OntologyError(f"{kind} ontology object {object_kind}/{name}@{version} is missing")
                objects[object_kind][str(name)] = parse_yaml_text(current.body, current.key)
                pins[object_kind][str(name)] = version
        extension = compose_extension(objects)
    else:
        obj = lake.get(f"{prefix}/extension.yaml")
        extension = parse_extension(obj.body if obj is not None else None)
    info = {
        "objects": pins,
        "key": f"{prefix}/manifest.yaml",
        "scopeId": scope_id,
        "kind": kind,
    }
    return extension, info


def merge_product_ontology(lake: Any, product_id: str, release: str | None = None) -> dict[str, Any]:
    release = release or product_factory_release(lake, product_id)
    foundation = load_ontology_from_lake(lake, release)
    pins = product_scope_pins(lake, product_id)
    merged = foundation
    layers: dict[str, Any] = {}
    if pins.get("industryId"):
        industry_ext, industry_info = load_scope_extension(lake, "industries", pins["industryId"])
        merged = merge_ontology(merged, industry_ext)
        layers["industry"] = industry_info
    if pins.get("clientId"):
        client_ext, client_info = load_scope_extension(lake, "clients", pins["clientId"])
        merged = merge_ontology(merged, client_ext)
        layers["client"] = client_info
    extension, info = load_product_extension(lake, product_id)
    merged = merge_ontology(merged, extension)
    merged["productOntology"] = info
    merged["scopeOntologies"] = layers
    merged["clientId"] = pins.get("clientId")
    merged["industryId"] = pins.get("industryId")
    turtle = dict(merged.get("turtle") or {})
    extra = product_turtle(merged)
    if extra.strip():
        turtle["vocabulary.ttl"] = f"{turtle.get('vocabulary.ttl') or ''}\n{extra}"
    merged["turtle"] = turtle
    return merged


def ontology_view(ontology: dict[str, Any], product_id: str | None = None) -> dict[str, Any]:
    classes = []
    product_classes = set((ontology.get("productClasses") or {}).keys())
    for name, spec in (ontology.get("classes") or {}).items():
        classes.append(
            {
                "name": name,
                "layer": "product" if name in product_classes else "foundation",
                "collection": spec.get("collection") or "",
                "view": spec.get("view") or "",
                "subclassOf": ref_id(spec.get("subclassOf")),
                "ontologyVersion": spec.get("ontologyVersion")
                or ((ontology.get("foundationObjectPins") or {}).get("classes") or {}).get(name),
                "cites": spec.get("cites") or {},
                "envelope": list(spec.get("envelope") or spec.get("envelopeKeys") or []),
            }
        )
    predicates = []
    relations = ((ontology.get("relations") or {}).get("predicates") or {})
    product_predicates = ontology.get("productPredicates") or {}
    for name in sorted(ontology.get("predicates") or []):
        spec = product_predicates.get(name) or relations.get(name) or {}
        predicates.append(
            {
                "name": name,
                "layer": "product" if name in product_predicates else "foundation",
                "domain": _as_list(spec.get("domain")),
                "range": _as_list(spec.get("range")),
                "transitive": bool(spec.get("transitive")),
                "ontologyVersion": spec.get("ontologyVersion")
                or ((ontology.get("foundationObjectPins") or {}).get("predicates") or {}).get(name),
                "cites": spec.get("cites") or {},
            }
        )
    concepts = [
        {
            "name": name,
            "layer": "product",
            **(spec if isinstance(spec, dict) else {"definition": str(spec)}),
        }
        for name, spec in (ontology.get("concepts") or {}).items()
    ]
    product_ontology = ontology.get("productOntology") or {}
    return {
        "productId": product_id,
        "factoryRelease": ontology.get("factoryRelease"),
        "ontologyVersion": ontology.get("ontologyVersion"),
        "foundationVersions": ontology.get("foundationVersions") or {},
        "foundationObjectPins": ontology.get("foundationObjectPins") or {},
        "productOntology": product_ontology,
        "scopeOntologies": ontology.get("scopeOntologies") or {},
        "clientId": ontology.get("clientId"),
        "industryId": ontology.get("industryId"),
        "source": ontology.get("source"),
        "foundation": {
            "classes": sorted((ontology.get("classes") or {}).keys() - product_classes)
            if product_classes
            else sorted((ontology.get("classes") or {}).keys()),
            "predicates": sorted(set(ontology.get("predicates") or []) - set(product_predicates)),
        },
        "extension": ontology.get("extension") or empty_extension(),
        "classes": classes,
        "predicates": predicates,
        "concepts": concepts,
        "shapes": ontology.get("productShapes") or {},
        "writable": ["concepts", "classes", "predicates", "shapes"],
        "immutable": ["foundation"],
    }
