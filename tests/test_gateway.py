import pytest

from redrover_graph.gateway import Gateway


def test_get_document_and_neighborhood(projected):
    gateway: Gateway = projected["gateway"]
    document = gateway.call("get_document", {"productId": "store-pickup", "id": "FLOW-02"})
    assert document["record"]["name"] == "Cancel from confirmation"
    assert document["projectionVersion"] == 1
    neighborhood = gateway.call(
        "get_neighborhood",
        {"productId": "store-pickup", "id": "FLOW-02", "predicates": ["satisfies"], "hops": 2},
    )
    assert any(edge["relation"] == "satisfies" for edge in neighborhood["edges"])


def test_neighborhood_requires_vocabulary(projected):
    with pytest.raises(ValueError):
        projected["gateway"].call("get_neighborhood", {"productId": "store-pickup", "id": "FLOW-02"})


def test_write_tool_rejected(projected):
    with pytest.raises(PermissionError):
        projected["gateway"].call("assert_edge", {"productId": "store-pickup"})


def test_sparql_update_rejected(projected):
    with pytest.raises(ValueError):
        projected["gateway"].call(
            "query_sparql",
            {"productId": "store-pickup", "query": "INSERT DATA { <a> <b> <c> }"},
        )


def test_validation_pending_then_ready(projected):
    gateway = projected["gateway"]
    ready = gateway.call("get_validation", {"productId": "store-pickup"})
    assert ready["derived"] in {"ready", "pending"}
    context = gateway.call("get_context", {"productId": "store-pickup", "id": "SPEC-02"})
    assert context["@id"] == "doc:product:store-pickup:SPEC-02"
    assert "realizes" in context


def test_coverage_lists_unmet(projected):
    coverage = projected["gateway"].call("coverage", {"productId": "store-pickup"})
    assert "unmetRequirements" in coverage
