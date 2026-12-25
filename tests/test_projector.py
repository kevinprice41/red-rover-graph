def test_project_publishes_product_b(projected):
    pointer = projected["lake"].read_json("documentation/projections/product/product-b/current.json")
    assert pointer is not None
    assert pointer["generation"] == 1
    assert pointer["status"] in {"ready", "ready_with_findings"}
    record = projected["store"].record("doc:product:product-b:FLOW-02", 1)
    assert record["type"] == "DesignFlow"
    user = projected["store"].record("doc:product:product-b:USR-02", 1)
    assert user is not None
    assert user["type"] == "User"
    assert user["view"] == "world"
    edges = projected["store"].edges(1, "product-b")
    specifies = [edge for edge in edges if edge["relation"] == "specifies"]
    assert any(edge["object"] == "doc:product:product-b:REQ-02" for edge in specifies)


def test_foundation_target_resolves(projected):
    edges = projected["store"].edges(1, "product-b")
    conforms = [edge for edge in edges if edge["relation"] == "conformsTo"]
    assert any(edge["object"] == "doc:foundation:2026.12:ADR-OWNERSHIP" and edge["resolved"] for edge in conforms)
    runs = [edge for edge in edges if edge["relation"] == "usesTechnology"]
    assert any(edge["object"] == "doc:foundation:env-184:PLAT-EKS" and edge["resolved"] for edge in runs)


def test_missing_foundation_holds_pointer(settings):
    from redrover_graph.lake import FilesystemLake
    from redrover_graph.projector import Projector
    from redrover_graph.store import MemoryStore

    path = settings.lake_root / "documentation/products/product-b/architecture/ADR-02.md"
    text = path.read_text(encoding="utf-8").replace("foundation:ADR-OWNERSHIP", "foundation:ADR-MISSING")
    path.write_text(text, encoding="utf-8")
    lake = FilesystemLake(settings.lake_root)
    projector = Projector(settings, lake=lake, store=MemoryStore())
    result = projector.project_product("product-b")
    assert result["published"] is False
    assert lake.read_json("documentation/projections/product/product-b/current.json") is None


def test_direct_edit_keeps_other_product_and_published_bytes(projected):
    projector = projected["projector"]
    lake = projected["lake"]
    args = {"productId": "product-b", "id": "REQ-02", "includeBody": True}
    old = projected["gateway"].call("get_document", args)
    other = projector.current("product", "product-a")
    key = old["record"]["anchor"]["key"]
    lake.put(key, lake.get(key).body + "\nPilot revision.\n")
    result = projector.project_changes({key})
    assert [item["pointer"]["scope"] for item in result["products"]] == ["product-b"]
    assert projector.project_changes({key})["products"][0]["unchanged"]
    assert projector.current("product", "product-a") == other
    assert projected["gateway"].call("get_document", {**args, "generation": old["generation"]})["body"] == old["body"]
    assert "Pilot revision." in projected["gateway"].call("get_document", args)["body"]


def test_client_design_system_follows_product_pin(settings):
    from redrover_graph.gateway import Gateway
    from redrover_graph.lake import FilesystemLake
    from redrover_graph.projector import Projector
    from redrover_graph.store import MemoryStore

    lake = FilesystemLake(settings.lake_root)
    key = "documentation/products/guide-pilot/product.md"
    lake.put(key, "---\nid: guide-pilot\ntype: Product\nname: Pilot\nfactoryRelease: '2026.12'\nclientId: CLI-01\ndesignSystem: DS-01\n---\n")
    source = "documentation/clients/CLI-01/design-system/DS-01.md"
    lake.put(source, "---\nid: DS-01\ntype: DesignSystem\nname: Client guide\n---\n\n## tokens\ncolor.action.primary")
    store = MemoryStore()
    projector = Projector(settings, lake=lake, store=store)
    projector.project_all()
    gateway = Gateway(settings, lake=lake, store=store)
    rows = gateway.call("query_stage", {"productId": "guide-pilot", "stage": "design"})["documents"]
    assert any(row["type"] == "DesignSystem" for row in rows)
    doc = gateway.call("get_document", {"productId": "guide-pilot", "hubId": "DS-01", "includeBody": True})
    assert "color.action.primary" in doc["body"]
    assert doc["record"]["anchor"]["key"] == source
    other = gateway.call("query_stage", {"productId": "product-b", "stage": "design"})["documents"]
    assert all(row["type"] != "DesignSystem" for row in other)
