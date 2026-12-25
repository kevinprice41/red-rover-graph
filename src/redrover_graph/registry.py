"""Knowledge registry over projected hub documents.

The harness executable registry pins versions a run may dispatch. This module
lists the components, agents, skills, and solutions the published generation
says exist, so an agent can discover them through the gateway.
"""

from __future__ import annotations

from typing import Any

from redrover_graph.identity import REGISTRY_CLASSES, REGISTRY_KINDS, registry_kind
from redrover_graph.stages import STAGE_IDS, stage_contract
from redrover_graph.store import MemoryStore

REGISTRY_PREDICATES = {"enhances", "employs", "maySelect", "permits", "extends", "uses", "dependsOn", "references", "targets"}
REGISTRY_LAYERS = {"foundation", "customer"}
REGISTRY_BANDS = {"factory", "installed", "solution"}
REGISTRY_SCOPES = {"foundation", "platform", "customer", "factory", "installed", "solution", "product"}


def latest_foundation_records(store: MemoryStore) -> list[dict[str, Any]]:
    latest: dict[str, dict[str, Any]] = {}
    rows = getattr(store, "record_rows", {})
    for row in rows.values():
        identifier = str(row.get("id") or "")
        if not identifier.startswith("doc:foundation:") or "parent" in row:
            continue
        previous = latest.get(identifier)
        if previous is None or int(row.get("generation") or 0) >= int(previous.get("generation") or 0):
            latest[identifier] = row
    return list(latest.values())


def record_scope(record: dict[str, Any]) -> str:
    identifier = str(record.get("id") or "")
    parts = identifier.split(":")
    return parts[2] if len(parts) >= 4 else ""


def in_query_scope(
    record: dict[str, Any],
    *,
    product_id: str | None,
    pin: dict[str, str] | None,
) -> bool:
    identifier = str(record.get("id") or "")
    layer, band = registry_band(record)
    scope = record_scope(record)
    if layer == "customer" or band == "solution":
        return bool(product_id) and identifier.startswith(f"doc:product:{product_id}:")
    if pin:
        if band == "factory":
            return scope == pin.get("factoryRelease")
        if band == "installed":
            return scope == pin.get("platformRevision")
    return identifier.startswith("doc:foundation:")


def registry_records(
    store: MemoryStore,
    product_id: str | None,
    generation: int,
    pin: dict[str, str] | None = None,
) -> list[dict[str, Any]]:
    product = []
    if product_id:
        product = [
            row
            for row in store.records(generation, product_id)
            if str(row.get("id") or "").startswith(f"doc:product:{product_id}:")
        ]
    combined = product + latest_foundation_records(store)
    return [
        row
        for row in combined
        if row.get("type") in REGISTRY_CLASSES and in_query_scope(row, product_id=product_id, pin=pin)
    ]


def registry_band(record: dict[str, Any]) -> tuple[str, str]:
    identifier = str(record.get("id") or "")
    key = str((record.get("anchor") or {}).get("key") or "")
    if identifier.startswith("doc:product:"):
        return "customer", "solution"
    scope = identifier.split(":")[2] if identifier.count(":") >= 3 else ""
    if "/platform/" in key or scope.startswith("env-") or str(record.get("id") or "").split(":")[-1].startswith("PLAT-"):
        return "foundation", "installed"
    return "foundation", "factory"


def public_entry(record: dict[str, Any]) -> dict[str, Any]:
    kind = registry_kind(str(record.get("type") or ""))
    layer, band = registry_band(record)
    return {
        "id": record["id"],
        "kind": kind,
        "layer": layer,
        "band": band,
        "type": record.get("type"),
        "name": record.get("name"),
        "status": record.get("status"),
        "view": record.get("view"),
        "harnessId": record.get("harnessId"),
        "stage": record.get("stage"),
        "generation": record.get("generation"),
    }


def matches_query(record: dict[str, Any], query: str) -> bool:
    if not query:
        return True
    hay = " ".join(
        [
            str(record.get("id") or ""),
            str(record.get("name") or ""),
            str(record.get("type") or ""),
            str(record.get("harnessId") or ""),
            str(record.get("job") or ""),
            str(record.get("instruction") or ""),
            str(record.get("stage") or ""),
        ]
    ).lower()
    return query.lower() in hay


def resolve_query_scope(
    *,
    product_id: str | None,
    scope: str | None,
    layer: str | None,
    band: str | None,
) -> tuple[str | None, str | None]:
    if scope and scope not in REGISTRY_SCOPES:
        raise ValueError(f"scope must be one of {sorted(REGISTRY_SCOPES)}")
    if scope in {"customer", "solution", "product"} and not product_id:
        raise ValueError("customer registry scope requires productId")
    if (layer == "customer" or band == "solution") and not product_id:
        raise ValueError("customer registry scope requires productId")
    if scope in {"platform", "foundation"}:
        layer = layer or "foundation"
    elif scope == "customer":
        layer = layer or "customer"
    elif scope in REGISTRY_BANDS:
        band = band or scope
    elif scope == "product" and not layer and not band:
        pass
    if not product_id:
        layer = layer or "foundation"
    if layer == "platform":
        layer = "foundation"
    return layer, band


def list_registry(
    store: MemoryStore,
    product_id: str | None,
    generation: int,
    *,
    kind: str | None = None,
    query: str = "",
    layer: str | None = None,
    band: str | None = None,
    scope: str | None = None,
    pin: dict[str, str] | None = None,
    stage: str | None = None,
) -> list[dict[str, Any]]:
    if kind and kind not in REGISTRY_KINDS:
        raise ValueError(f"kind must be one of {sorted(REGISTRY_KINDS)}")
    if layer and layer not in REGISTRY_LAYERS:
        raise ValueError(f"layer must be one of {sorted(REGISTRY_LAYERS)}")
    if band and band not in REGISTRY_BANDS:
        raise ValueError(f"band must be one of {sorted(REGISTRY_BANDS)}")
    if stage and stage not in STAGE_IDS:
        raise ValueError(f"stage must be one of {sorted(STAGE_IDS)}")
    layer, band = resolve_query_scope(product_id=product_id, scope=scope, layer=layer, band=band)
    allowed = REGISTRY_KINDS[kind] if kind else REGISTRY_CLASSES
    stage_kinds = set(stage_contract(stage)["registryKinds"]) if stage else None
    entries = []
    for record in registry_records(store, product_id, generation, pin=pin):
        if record.get("type") not in allowed:
            continue
        if record.get("status") == "superseded":
            continue
        if not matches_query(record, query):
            continue
        entry = public_entry(record)
        if layer and entry["layer"] != layer:
            continue
        if band and entry["band"] != band:
            continue
        if stage:
            record_stage = str(record.get("stage") or "")
            if record_stage and record_stage != stage:
                continue
            if not record_stage and stage_kinds and entry["kind"] not in stage_kinds:
                continue
        entries.append(entry)
    return sorted(entries, key=lambda item: (str(item["layer"]), str(item["band"]), str(item["kind"]), str(item["id"])))


def lookup_record(store: MemoryStore, hub: str, generation: int) -> dict[str, Any] | None:
    record = store.record(hub, generation)
    if record:
        return record
    if hub.startswith("doc:foundation:"):
        for row in latest_foundation_records(store):
            if row.get("id") == hub:
                return row
    return None
