from redrover_graph.identity import hub_id, parse_key, urn, view_for


def test_parse_product_requirement():
    address = parse_key("documentation/products/store-pickup/requirements/REQ-02.md")
    assert address is not None
    assert address.id == "doc:product:store-pickup:REQ-02"
    assert address.class_name == "Requirement"
    assert view_for(address.class_name) == "design"


def test_parse_platform_contract():
    address = parse_key("documentation/foundation/platform/env-184/contracts/PLAT-EKS.md")
    assert address is not None
    assert address.namespace == "platform-env-184"
    assert address.id == hub_id("foundation", "env-184", "PLAT-EKS")


def test_urn_round_trip():
    identifier = "doc:product:store-pickup:REQ-02"
    assert urn(identifier) == "urn:red-rover:doc:product:store-pickup:REQ-02"
