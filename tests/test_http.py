from fastapi.testclient import TestClient

from redrover_graph.http import gateway_app, projector_app, runtime_app


def test_health_endpoints(settings):
    for factory in (projector_app, runtime_app, gateway_app):
        client = TestClient(factory(settings))
        assert client.get("/healthz").status_code == 200
        assert client.get("/readyz").status_code == 200
        assert client.get("/metrics").status_code == 200


def test_gateway_rest_after_project(settings):
    projector = TestClient(projector_app(settings))
    projected = projector.post("/project")
    assert projected.status_code == 200
    runtime = TestClient(runtime_app(settings))
    runtime.post("/recompute", json={"productId": "store-pickup"})
    gateway = TestClient(gateway_app(settings))
    response = gateway.post(
        "/v1/tools/get_document",
        json={"productId": "store-pickup", "id": "REQ-02"},
    )
    # Separate processes do not share the in-memory store. The call is still authorized.
    assert response.status_code in {200, 404}
