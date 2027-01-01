import pytest

from redrover_graph.auth import AuthError
from redrover_graph.gateway import Gateway
from redrover_graph.stages import record_collection


def test_get_document_and_neighborhood(projected):
    gateway: Gateway = projected["gateway"]
    document = gateway.call("get_document", {"productId": "product-b", "id": "FLOW-02"})
    assert document["record"]["name"] == "Cancel from confirmation"
    assert document["projectionVersion"] == 1
    neighborhood = gateway.call(
        "get_neighborhood",
        {"productId": "product-b", "id": "FLOW-02", "predicates": ["specifies"], "hops": 2},
    )
    assert any(edge["relation"] == "specifies" for edge in neighborhood["edges"])


def test_neighborhood_requires_vocabulary(projected):
    with pytest.raises(ValueError):
        projected["gateway"].call("get_neighborhood", {"productId": "product-b", "id": "FLOW-02"})


def test_write_tool_rejected(projected):
    with pytest.raises(PermissionError):
        projected["gateway"].call("assert_edge", {"productId": "product-b"})


def test_sparql_update_rejected(projected):
    with pytest.raises(ValueError):
        projected["gateway"].call(
            "query_sparql",
            {"productId": "product-b", "query": "INSERT DATA { <a> <b> <c> }"},
        )


def test_validation_pending_then_ready(projected):
    gateway = projected["gateway"]
    ready = gateway.call("get_validation", {"productId": "product-b"})
    assert ready["derived"] in {"ready", "pending"}
    context = gateway.call("get_context", {"productId": "product-b", "id": "SPEC-02"})
    assert context["@id"] == "doc:product:product-b:SPEC-02"
    assert "specifies" in context


def test_coverage_lists_unmet(projected):
    coverage = projected["gateway"].call("coverage", {"productId": "product-b"})
    assert "unmetRequirements" in coverage


def test_query_registry_lists_four_kinds(projected):
    gateway = projected["gateway"]
    listed = gateway.call("query_registry", {"productId": "product-b"})
    kinds = {entry["kind"] for entry in listed["entries"]}
    assert {"component", "agent", "skill", "solution", "tool", "workflow"} <= kinds
    ids = {entry["id"] for entry in listed["entries"]}
    assert "doc:product:product-b:CMP-02" in ids
    assert "doc:foundation:2026.12:AGT-RESEARCH" in ids
    assert "doc:foundation:2026.12:SKL-QUERY-REGISTRY" in ids
    assert "doc:foundation:2026.12:TOL-QUERY-REGISTRY" in ids
    assert "doc:foundation:env-184:PLAT-EKS" in ids
    assert "doc:foundation:env-184:TOL-BEDROCK-INVOKE" in ids
    hold = next(entry for entry in listed["entries"] if entry["id"].endswith("CMP-02"))
    research = next(entry for entry in listed["entries"] if entry["id"].endswith("AGT-RESEARCH"))
    bedrock = next(entry for entry in listed["entries"] if entry["id"].endswith("TOL-BEDROCK-INVOKE"))
    assert hold["layer"] == "customer" and hold["band"] == "solution"
    assert research["layer"] == "foundation" and research["band"] == "factory"
    assert bedrock["layer"] == "foundation" and bedrock["band"] == "installed"


def test_query_registry_filters_layer_and_band(projected):
    platform = projected["gateway"].call("query_registry", {"productId": "product-b", "layer": "foundation"})
    customer = projected["gateway"].call("query_registry", {"productId": "product-b", "layer": "customer"})
    installed = projected["gateway"].call("query_registry", {"productId": "product-b", "band": "installed"})
    assert platform["entries"] and all(entry["layer"] == "foundation" for entry in platform["entries"])
    assert customer["entries"] and all(entry["layer"] == "customer" for entry in customer["entries"])
    assert any(entry["id"].endswith("TOL-BEDROCK-INVOKE") for entry in installed["entries"])
    assert all(entry["band"] == "installed" for entry in installed["entries"])


def test_query_registry_filters_stage(projected):
    discovery = projected["gateway"].call("query_registry", {"productId": "product-b", "stage": "discovery"})
    ids = {entry["id"] for entry in discovery["entries"]}
    assert "doc:foundation:2026.12:AGT-DISCOVERY" in ids
    assert "doc:foundation:2026.12:AGT-DESIGN" not in ids
    design = projected["gateway"].call("query_registry", {"productId": "product-b", "stage": "design", "kind": "agent"})
    design_ids = {entry["id"] for entry in design["entries"]}
    assert "doc:foundation:2026.12:AGT-DESIGN" in design_ids
    assert "doc:foundation:2026.12:AGT-DISCOVERY" not in design_ids


def test_record_collection_uses_parsed_product_root(projected):
    store = projected["store"]
    generation = projected["gateway"].call("query_stage", {"productId": "product-b", "stage": "discovery"})["generation"]
    root = store.record("doc:product:product-b:product-b", generation)
    requirement = store.record("doc:product:product-b:REQ-02", generation)
    component = store.record("doc:product:product-b:CMP-02", generation)
    assert record_collection(root) == "product"
    assert record_collection(requirement) == "requirements"
    assert record_collection(component) == "registry/components"


@pytest.mark.parametrize("stage", ["discovery", "design", "architecture"])
def test_query_stage_includes_only_the_requested_product_root(projected, stage):
    listed = projected["gateway"].call("query_stage", {"productId": "product-b", "stage": stage})
    roots = [(item["id"], item["collection"]) for item in listed["documents"] if item["type"] == "Product"]
    assert roots == [("doc:product:product-b:product-b", "product")]
    assert not any(str(item["id"]).startswith("doc:product:product-a:") for item in listed["documents"])


def test_search_filters_product_root_by_collection_and_stage(projected):
    gateway = projected["gateway"]
    by_collection = gateway.call("search", {"productId": "product-b", "query": "Product B", "collection": "product"})
    by_stage = gateway.call("search", {"productId": "product-b", "query": "Product B", "stage": "discovery"})
    collection_ids = {hit["id"] for hit in by_collection["hits"]}
    stage_ids = {hit["id"] for hit in by_stage["hits"]}
    assert "doc:product:product-b:product-b" in collection_ids
    assert "doc:product:product-b:product-b" in stage_ids
    assert all(hit_id != "doc:product:product-a:product-a" for hit_id in collection_ids | stage_ids)


def test_query_stage_lists_architecture_documents(projected):
    listed = projected["gateway"].call("query_stage", {"productId": "product-b", "stage": "architecture"})
    collections = {item["collection"] for item in listed["documents"]}
    assert "architecture" in collections or "specifications" in collections
    assert listed["stage"]["id"] == "architecture"


def test_query_registry_filters_kind_and_query(projected):
    skills = projected["gateway"].call("query_registry", {"productId": "product-b", "kind": "skill", "query": "registry"})
    assert skills["entries"]
    assert all(entry["kind"] == "skill" for entry in skills["entries"])
    assert any(entry["id"].endswith("SKL-QUERY-REGISTRY") for entry in skills["entries"])


def test_query_registry_platform_scope_hides_customer_entries(projected):
    listed = projected["gateway"].call("query_registry", {})
    ids = {entry["id"] for entry in listed["entries"]}
    assert listed["scope"] == "foundation"
    assert "doc:foundation:2026.12:AGT-RESEARCH" in ids
    assert "doc:foundation:env-184:TOL-BEDROCK-INVOKE" in ids
    assert "doc:product:product-b:CMP-02" not in ids
    assert all(entry["layer"] == "foundation" for entry in listed["entries"])


def test_query_registry_customer_scope_requires_product(projected):
    with pytest.raises(ValueError):
        projected["gateway"].call("query_registry", {"scope": "customer"})
    listed = projected["gateway"].call("query_registry", {"productId": "product-b", "scope": "customer"})
    assert listed["entries"]
    assert all(entry["layer"] == "customer" for entry in listed["entries"])
    assert any(entry["id"].endswith("CMP-02") for entry in listed["entries"])


def test_get_registry_entry_respects_scope(projected):
    platform = projected["gateway"].call("get_registry_entry", {"id": "AGT-RESEARCH"})
    assert platform["id"] == "doc:foundation:2026.12:AGT-RESEARCH"
    with pytest.raises((AuthError, KeyError, PermissionError)):
        projected["gateway"].call("get_registry_entry", {"id": "doc:product:product-b:CMP-02"})
    hold = projected["gateway"].call(
        "get_registry_entry",
        {"productId": "product-b", "id": "CMP-02"},
    )
    assert hold["layer"] == "customer"


def test_analyze_impact_and_provenance(projected):
    gateway = projected["gateway"]
    impact = gateway.call("analyze_impact", {"productId": "product-b", "id": "REQ-02"})
    ids = {item["id"] for item in impact["affected"]}
    assert "doc:product:product-b:REQ-02" in ids
    assert "doc:product:product-b:FLOW-02" in ids or "doc:product:product-b:SPEC-02" in ids
    assert impact["byView"]
    provenance = gateway.call("get_provenance", {"productId": "product-b", "id": "REQ-02"})
    assert provenance["id"] == "doc:product:product-b:REQ-02"
    assert "anchor" in provenance
    assert provenance["factoryRelease"] == "2026.12"


def test_get_registry_entry_returns_harness_id(projected):
    entry = projected["gateway"].call(
        "get_registry_entry",
        {"productId": "product-b", "id": "AGT-02"},
    )
    assert entry["kind"] == "agent"
    assert entry["harnessId"] == "product.analyst"
    skill = projected["gateway"].call(
        "get_registry_entry",
        {"productId": "product-b", "id": "SKL-QUERY-REGISTRY"},
    )
    assert skill["id"] == "doc:foundation:2026.12:SKL-QUERY-REGISTRY"
    assert skill["harnessId"] == "query-registry"
