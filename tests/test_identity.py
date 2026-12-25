from redrover_graph.identity import hub_id, parse_key, urn, view_for


def test_parse_product_requirement():
    address = parse_key("documentation/products/product-b/requirements/REQ-02.md")
    assert address is not None
    assert address.id == "doc:product:product-b:REQ-02"
    assert address.class_name == "Requirement"
    assert view_for(address.class_name) == "product"


def test_parse_platform_contract():
    address = parse_key("documentation/foundation/platform/env-184/contracts/PLAT-EKS.md")
    assert address is not None
    assert address.namespace == "platform-env-184"
    assert address.id == hub_id("foundation", "env-184", "PLAT-EKS")


def test_urn_round_trip():
    identifier = "doc:product:product-b:REQ-02"
    assert urn(identifier) == "urn:red-rover:doc:product:product-b:REQ-02"


def test_parse_registry_collections():
    skill = parse_key("documentation/foundation/2026.12/registry/skills/SKL-QUERY-REGISTRY.md")
    agent = parse_key("documentation/products/product-b/registry/agents/AGT-02.md")
    component = parse_key("documentation/products/product-b/registry/components/CMP-02.md")
    tool = parse_key("documentation/foundation/2026.12/registry/tools/TOL-QUERY-REGISTRY.md")
    installed = parse_key("documentation/foundation/platform/env-184/registry/tools/TOL-BEDROCK-INVOKE.md")
    assert skill is not None and skill.class_name == "Skill"
    assert skill.collection == "registry/skills"
    assert agent is not None and agent.class_name == "Agent"
    assert view_for(agent.class_name, agent.corpus) == "design"
    assert component is not None and component.class_name == "Component"
    assert tool is not None and tool.class_name == "Tool"
    assert installed is not None and installed.class_name == "Tool"
    assert installed.namespace == "platform-env-184"
    assert view_for(skill.class_name, skill.corpus) == "foundation"


def test_parse_world_collections():
    user = parse_key("documentation/products/product-b/users/USR-02.md")
    assert user is not None and user.class_name == "User"
    assert view_for(user.class_name, user.corpus) == "world"
    client = parse_key("documentation/products/product-a/clients/CLI-01.md")
    industry = parse_key("documentation/products/product-a/industries/IND-01.md")
    constraint = parse_key("documentation/products/product-a/policies/WLD-01.md")
    decision = parse_key("documentation/foundation/2026.12/decisions/ADR-OWNERSHIP.md")
    assert client is not None and client.class_name == "Client"
    assert view_for(client.class_name, client.corpus) == "world"
    assert industry is not None and industry.class_name == "Industry"
    assert view_for(industry.class_name) == "world"
    assert constraint is not None and constraint.class_name == "Policy"
    assert view_for(constraint.class_name) == "world"
    assert decision is not None and view_for(decision.class_name, decision.corpus) == "foundation"
