import pytest

from redrover_graph.documents import parse_document
from redrover_graph.lake import FilesystemLake
from redrover_graph.ontology import (
    OntologyError,
    load_ontology_from_lake,
    load_product_extension,
    merge_ontology,
    ontology_view,
    parse_extension,
)


def _foundation(settings):
    return load_ontology_from_lake(FilesystemLake(settings.lake_root), "2026.12")


def test_foundation_ontology_loads_from_the_lake(settings):
    foundation = _foundation(settings)
    assert foundation["factoryRelease"] == "2026.12"
    assert foundation["ontologyVersion"] == "1"
    assert foundation["source"] == "documentation/foundation/2026.12/ontology"
    assert "Requirement" in foundation["classes"]
    assert foundation["classes"]["Client"]["view"] == "world"
    assert foundation["classes"]["Decision"]["view"] == "foundation"
    assert foundation["classes"]["Product"]["view"] == "product"
    assert "operatesIn" in foundation["predicates"]
    assert foundation["turtle"]["vocabulary.ttl"]
    assert foundation["turtle"]["shapes.ttl"]


def test_product_extension_adds_concept_and_predicate(settings):
    foundation = _foundation(settings)
    extension = parse_extension(
        """
schemaVersion: "1.0"
concepts:
  RecordOwner:
    definition: The caller who owns a product record
    stage: discovery
predicates:
  ownedBy:
    domain: Requirement
    range: RecordOwner
    stage: discovery
"""
    )
    merged = merge_ontology(foundation, extension)
    assert "ownedBy" in merged["predicates"]
    assert "specifies" in merged["predicates"]
    view = ontology_view(merged, "product-a")
    assert any(item["name"] == "RecordOwner" for item in view["concepts"])
    assert any(item["name"] == "ownedBy" and item["layer"] == "product" for item in view["predicates"])
    assert any(item["name"] == "Requirement" and item["layer"] == "foundation" for item in view["classes"])


def test_product_extension_cannot_redefine_foundation(settings):
    foundation = _foundation(settings)
    with pytest.raises(OntologyError, match="cannot redefine foundation"):
        merge_ontology(foundation, parse_extension({"predicates": {"specifies": {"domain": "Requirement", "range": "Requirement"}}}))
    with pytest.raises(OntologyError, match="cannot redefine foundation"):
        merge_ontology(foundation, parse_extension({"classes": {"Requirement": {"subclassOf": "Specification"}}}))


def test_seed_product_ontology_is_versioned(settings):
    lake = FilesystemLake(settings.lake_root)
    extension, info = load_product_extension(lake, "product-a")
    assert info["objects"]["concepts"]["RecordOwner"] == 1
    assert info["objects"]["predicates"]["ownedBy"] == 1
    assert info["key"].endswith("ontology/manifest.yaml")
    assert "RecordOwner" in extension["concepts"]
    owned = extension["predicates"]["ownedBy"]
    assert owned["cites"]["domain"][0]["id"] == "Requirement"
    assert owned["cites"]["domain"][0]["ontologyVersion"] == 1
    assert owned["cites"]["range"][0]["id"] == "RecordOwner"
    foundation = _foundation(settings)
    assert foundation["foundationObjectPins"]["classes"]["Requirement"] == 1


def test_get_ontology_reads_product_extension(projected):
    payload = projected["gateway"].call("get_ontology", {"productId": "product-b"})
    assert payload["productId"] == "product-b"
    assert payload["factoryRelease"] == "2026.12"
    assert any(item["name"] == "CancelFlow" for item in payload["concepts"])
    assert "Requirement" in payload["foundation"]["classes"]
    assert payload["immutable"] == ["foundation"]
    assert any(item["name"] == "CancelDesignFlow" and item["layer"] == "product" for item in payload["classes"])
    assert payload["productOntology"]["objects"]["concepts"]["CancelFlow"] == 1
    assert payload["productOntology"]["objects"]["classes"]["CancelDesignFlow"] == 1
    assert payload["clientId"] == "CLI-02"
    assert payload["industryId"] == "IND-02"
    assert any(item["name"] == "CLI02Term" for item in payload["concepts"])
    assert any(item["name"] == "IND02Practice" for item in payload["concepts"])
    assert any(item["name"] == "User" for item in payload["classes"])
    assert any(item["name"] == "CancelOwnerUser" for item in payload["classes"])


def test_product_predicate_is_accepted_only_when_extended(settings):
    foundation = _foundation(settings)
    merged = merge_ontology(
        foundation,
        parse_extension(
            """
predicates:
  ownedBy:
    domain: Requirement
    range: Requirement
"""
        ),
    )
    raw = """---
id: REQ-99
type: Requirement
name: Owned
status: draft
schemaVersion: "1.0"
ownedBy:
  - REQ-01
---

# Owned
"""
    closed = parse_document(
        "documentation/products/product-a/requirements/REQ-99.md",
        raw,
        ontology=foundation,
    )
    opened = parse_document(
        "documentation/products/product-a/requirements/REQ-99.md",
        raw,
        ontology=merged,
    )
    assert closed is not None and opened is not None
    assert any(item.code in {"schema.closed", "ontology.predicate"} for item in closed.findings)
    assert any(edge.predicate == "ownedBy" for edge in opened.edges)


def test_client_subclass_type_is_accepted(settings):
    from redrover_graph.lake import FilesystemLake
    from redrover_graph.ontology import merge_product_ontology

    lake = FilesystemLake(settings.lake_root)
    ontology = merge_product_ontology(lake, "product-b")
    raw = (settings.lake_root / "documentation/products/product-b/users/USR-02.md").read_text(encoding="utf-8")
    parsed = parse_document("documentation/products/product-b/users/USR-02.md", raw, ontology=ontology)
    assert parsed is not None
    assert parsed.envelope["type"] == "CancelOwnerUser"
    assert not any(item.code == "schema.type" for item in parsed.findings)


def test_generation_manifest_pins_ontology_versions(projected):
    manifest = projected["lake"].read_json("documentation/projections/product/product-b/1/manifest.json")
    assert manifest is not None
    ontology = manifest.get("ontology") or {}
    assert ontology.get("factoryRelease") == "2026.12"
    assert ontology.get("foundationVersion") == "1"
    assert (ontology.get("productObjects") or {}).get("concepts", {}).get("CancelFlow") == 1
    assert (ontology.get("foundationObjectPins") or {}).get("classes", {}).get("Requirement") == 1
    assert "vocabulary.ttl" in (ontology.get("foundationVersions") or {})
