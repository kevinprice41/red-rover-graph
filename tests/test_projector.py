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
