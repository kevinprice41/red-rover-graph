from __future__ import annotations

import json
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer

import pytest
from cryptography.hazmat.primitives.asymmetric import rsa
from fastapi.testclient import TestClient
from jwt.algorithms import RSAAlgorithm

from redrover_graph.auth import Access, Caller
from redrover_graph.documents import parse_document
from redrover_graph.gateway import Gateway
from redrover_graph.http import gateway_app
from redrover_graph.lake import FilesystemLake
from redrover_graph.projector import Projector
from redrover_graph.store import MemoryStore

ISSUER = "https://auth.example/realms/red-rover"
AUDIENCE = "semantic-gateway"

ALEX = Access(
    sub="user-184",
    actions={"read", "query"},
    grants=[
        "rr:product:product-a:hub:requirements",
        "rr:product:product-a:hub:evidence",
        "rr:class:product",
    ],
    denies=[],
)
BLAIR = Access(
    sub="user-185",
    actions={"read", "query"},
    grants=[
        "rr:product:product-a:hub:architecture",
        "rr:class:product",
    ],
    denies=[],
)
NESTED = Access(
    sub="user-184",
    actions={"read", "query"},
    grants=["rr:product:product-a", "rr:class:product"],
    denies=["rr:product:product-a:hub:architecture"],
)
ROOT_DENIED = Access(
    sub="user-186",
    actions={"read", "query"},
    grants=["rr:product:product-b:hub:requirements", "rr:class:product"],
    denies=[],
)
ROOT_LABEL = Access(
    sub="user-187",
    actions={"read", "query"},
    grants=["rr:product:product-b:hub:product", "rr:class:product"],
    denies=[],
)
ROOT_PRODUCT = Access(
    sub="user-188",
    actions={"read", "query"},
    grants=["rr:product:product-b", "rr:class:product"],
    denies=[],
)

MISSING_FOUNDATION = {
    "documentation/foundation/2026.12/decisions/ADR-DOMAIN-API.md": (
        "---\nid: ADR-DOMAIN-API\ntype: Decision\nname: Domain API\nstatus: approved\nschemaVersion: '1.0'\n---\n\n# Domain API\n"
    ),
    "documentation/foundation/2026.12/decisions/ADR-BFF.md": (
        "---\nid: ADR-BFF\ntype: Decision\nname: BFF\nstatus: approved\nschemaVersion: '1.0'\n---\n\n# BFF\n"
    ),
    "documentation/foundation/2026.12/decisions/ADR-OUTBOX.md": (
        "---\nid: ADR-OUTBOX\ntype: Decision\nname: Outbox\nstatus: approved\nschemaVersion: '1.0'\n---\n\n# Outbox\n"
    ),
    "documentation/foundation/2026.12/registry/tools/TOL-GET-CONTEXT.md": (
        "---\nid: TOL-GET-CONTEXT\ntype: Tool\nname: Get context\nstatus: approved\nschemaVersion: '1.0'\nharnessId: get_context\n---\n\n# Get context\n"
    ),
}


def _stub_caller(monkeypatch, access: Access) -> None:
    def fake_authenticate(settings, authorization):
        return Caller(
            subject=access.sub,
            environment="local",
            products={"*"},
            access=access,
        )

    monkeypatch.setattr("redrover_graph.gateway.authenticate", fake_authenticate)


@pytest.fixture
def jwks_settings(settings):
    key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    public = json.loads(RSAAlgorithm.to_jwk(key.public_key()))
    public.update({"kid": "test", "use": "sig", "alg": "RS256"})
    payload = json.dumps({"keys": [public]}).encode()

    class Handler(BaseHTTPRequestHandler):
        def do_GET(self):
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.end_headers()
            self.wfile.write(payload)

        def log_message(self, format, *args):
            return

    server = HTTPServer(("127.0.0.1", 0), Handler)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    host, port = server.server_address
    settings.require_auth = True
    settings.issuer_url = ISSUER
    settings.jwks_url = f"http://{host}:{port}/certs"
    settings.audience = AUDIENCE
    yield settings, key
    server.shutdown()


@pytest.fixture
def published_a(projected):
    lake = projected["lake"]
    for key, body in MISSING_FOUNDATION.items():
        lake.put(key, body)
    projector = projected["projector"]
    projector.project_foundation("2026.12")
    result = projector.project_product("product-a")
    pointer = projector.current("product", "product-a")
    assert pointer is not None, result
    return projected


def _unsigned_token() -> str:
    import base64

    def b64(data: bytes) -> str:
        return base64.urlsafe_b64encode(data).rstrip(b"=").decode()

    header = b64(json.dumps({"alg": "none", "typ": "JWT"}).encode())
    body = b64(json.dumps({"sub": "user-184", "iss": ISSUER, "aud": AUDIENCE}).encode())
    return f"{header}.{body}."


def test_unsigned_token_is_401(jwks_settings):
    settings, _key = jwks_settings
    client = TestClient(gateway_app(settings))
    response = client.post(
        "/v1/tools/get_document",
        json={"productId": "product-a", "id": "REQ-01"},
        headers={"Authorization": f"Bearer {_unsigned_token()}"},
    )
    assert response.status_code == 401


def test_alex_reads_requirement_not_architecture(published_a, monkeypatch):
    _stub_caller(monkeypatch, ALEX)
    gateway: Gateway = published_a["gateway"]
    document = gateway.call("get_document", {"productId": "product-a", "id": "REQ-01"})
    assert document["record"]["id"] == "doc:product:product-a:REQ-01"
    with pytest.raises(PermissionError):
        gateway.call("get_document", {"productId": "product-a", "id": "ADR-01"})


def test_blair_reads_architecture_not_requirement(published_a, monkeypatch):
    _stub_caller(monkeypatch, BLAIR)
    gateway: Gateway = published_a["gateway"]
    document = gateway.call("get_document", {"productId": "product-a", "id": "ADR-01"})
    assert document["record"]["id"] == "doc:product:product-a:ADR-01"
    with pytest.raises(PermissionError):
        gateway.call("get_document", {"productId": "product-a", "id": "REQ-01"})


def test_search_returns_only_allowed_records(published_a, monkeypatch):
    gateway: Gateway = published_a["gateway"]
    _stub_caller(monkeypatch, ALEX)
    alex_hits = {hit["id"] for hit in gateway.call("search", {"productId": "product-a", "query": "Record"})["hits"]}
    assert "doc:product:product-a:REQ-01" in alex_hits
    assert "doc:product:product-a:ADR-01" not in alex_hits
    _stub_caller(monkeypatch, BLAIR)
    blair_hits = {hit["id"] for hit in gateway.call("search", {"productId": "product-a", "query": "Record"})["hits"]}
    assert "doc:product:product-a:ADR-01" in blair_hits
    assert "doc:product:product-a:REQ-01" not in blair_hits


def test_nested_deny_hides_architecture(published_a, monkeypatch):
    _stub_caller(monkeypatch, NESTED)
    gateway: Gateway = published_a["gateway"]
    document = gateway.call("get_document", {"productId": "product-a", "id": "REQ-01"})
    assert document["record"]["id"] == "doc:product:product-a:REQ-01"
    with pytest.raises(PermissionError):
        gateway.call("get_document", {"productId": "product-a", "id": "ADR-01"})


def test_sparql_omits_denied_hub_ids(published_a, monkeypatch):
    _stub_caller(monkeypatch, ALEX)
    gateway: Gateway = published_a["gateway"]
    result = gateway.call(
        "query_sparql",
        {
            "productId": "product-a",
            "query": "SELECT ?s WHERE { ?s <http://www.w3.org/1999/02/22-rdf-syntax-ns#type> ?t }",
        },
    )
    ids = {row.get("s", "") for row in result["results"]}
    assert any(item.endswith("REQ-01") for item in ids)
    assert not any(item.endswith("ADR-01") for item in ids)


def test_neighborhood_omits_edge_to_denied_node(published_a, monkeypatch):
    _stub_caller(monkeypatch, ALEX)
    gateway: Gateway = published_a["gateway"]
    neighborhood = gateway.call(
        "get_neighborhood",
        {"productId": "product-a", "id": "REQ-01", "predicates": ["realizedBy", "derivedFrom"], "hops": 1},
    )
    objects = {(edge["relation"], edge["object"]) for edge in neighborhood["edges"]}
    assert ("derivedFrom", "doc:product:product-a:SRC-01") in objects
    assert ("realizedBy", "doc:product:product-a:OP-01") not in objects
    with pytest.raises(PermissionError):
        gateway.call(
            "get_neighborhood",
            {"productId": "product-a", "id": "ADR-01", "predicates": ["realizedBy", "derivedFrom"], "hops": 1},
        )


def test_ontology_allows_product_class_grant(published_a, monkeypatch):
    _stub_caller(monkeypatch, ALEX)
    gateway: Gateway = published_a["gateway"]
    payload = gateway.call("get_ontology", {"productId": "product-a"})
    assert payload["productId"] == "product-a"
    denied = Access(sub="user-184", actions={"read", "query"}, grants=["rr:product:product-a:hub:requirements"], denies=[])
    _stub_caller(monkeypatch, denied)
    with pytest.raises(PermissionError):
        gateway.call("get_ontology", {"productId": "product-a"})


def test_query_stage_filters_product_root_by_label(projected, monkeypatch):
    gateway: Gateway = projected["gateway"]
    arguments = {"productId": "product-b", "stage": "discovery"}
    root_id = "doc:product:product-b:product-b"

    _stub_caller(monkeypatch, ROOT_DENIED)
    denied = {item["id"] for item in gateway.call("query_stage", arguments)["documents"]}
    assert root_id not in denied

    _stub_caller(monkeypatch, ROOT_LABEL)
    labeled = {item["id"] for item in gateway.call("query_stage", arguments)["documents"]}
    assert root_id in labeled

    _stub_caller(monkeypatch, ROOT_PRODUCT)
    covered = {item["id"] for item in gateway.call("query_stage", arguments)["documents"]}
    assert root_id in covered


def test_labels_frontmatter_stored_and_not_a_predicate(settings):
    lake = FilesystemLake(settings.lake_root)
    for key, body in MISSING_FOUNDATION.items():
        lake.put(key, body)
    key = "documentation/products/product-a/requirements/REQ-01.md"
    raw = lake.get(key).body.replace("schemaVersion: '1.0'\n", "schemaVersion: '1.0'\nlabels:\n- rr:product:product-a:custom\n")
    lake.put(key, raw)
    parsed = parse_document(key, raw)
    assert parsed is not None
    assert "rr:product:product-a:custom" in parsed.labels
    assert all(edge.predicate != "labels" for edge in parsed.edges)
    store = MemoryStore()
    projector = Projector(settings, lake=lake, store=store)
    projector.project_all()
    pointer = projector.current("product", "product-a")
    assert pointer is not None
    record = store.record("doc:product:product-a:REQ-01", int(pointer["generation"]))
    assert "rr:product:product-a:custom" in record["labels"]
    assert "rr:product:product-a:hub:requirements" in record["labels"]
    edges = store.edges(int(pointer["generation"]), "product-a")
    assert all(edge["relation"] != "labels" for edge in edges)
    assert not any(item.code == "schema.closed" and "labels" in item.statement for item in parsed.findings)
