"""HTTP surfaces for the three processes."""

from __future__ import annotations

from typing import Any

from fastapi import FastAPI, Header, HTTPException, Request
from fastapi.responses import JSONResponse, Response
from pydantic import BaseModel, Field

from redrover_graph.auth import AccessError, AuthError
from redrover_graph.config import Settings, load_settings
from redrover_graph.gateway import READ_TOOLS, Gateway
from redrover_graph.metrics import READY, REQUESTS, metrics_payload
from redrover_graph.projector import Projector
from redrover_graph.runtime import SemanticRuntime
from redrover_graph.store import open_store
from redrover_graph.telemetry import instrument_app


class ToolCall(BaseModel):
    tool: str
    arguments: dict[str, Any] = Field(default_factory=dict)


class SparqlBody(BaseModel):
    productId: str
    query: str
    generation: int | None = None


def _health(app: FastAPI, process: str, ready_fn) -> None:
    @app.get("/healthz")
    def healthz() -> dict[str, str]:
        REQUESTS.labels(process, "/healthz", "200").inc()
        return {"status": "ok", "process": process}

    @app.get("/readyz")
    def readyz() -> JSONResponse:
        ready = bool(ready_fn())
        READY.labels(process).set(1 if ready else 0)
        status = 200 if ready else 503
        REQUESTS.labels(process, "/readyz", str(status)).inc()
        return JSONResponse({"status": "ready" if ready else "not-ready"}, status_code=status)

    @app.get("/metrics")
    def metrics() -> Response:
        payload, content_type = metrics_payload()
        return Response(payload, media_type=content_type)


def projector_app(settings: Settings | None = None, projector: Projector | None = None) -> FastAPI:
    settings = settings or load_settings()
    projector = projector or Projector(settings)
    store = projector.store
    app = FastAPI(title="Red Rover projector", docs_url=None, redoc_url=None)
    app.state.projector = projector
    _health(app, "projector", store.ping)

    @app.post("/project")
    def project(productId: str | None = None) -> dict[str, Any]:
        with projector.lock:
            if productId is not None:
                if productId in {"", ".", ".."} or "/" in productId:
                    raise HTTPException(400, "invalid productId")
                return projector.project_changes({f"documentation/products/{productId}/product.md"})
            return projector.project_all()

    @app.post("/rebuild")
    def rebuild() -> dict[str, Any]:
        with projector.lock:
            return projector.rebuild()

    instrument_app(app)
    return app


def runtime_app(settings: Settings | None = None) -> FastAPI:
    settings = settings or load_settings()
    store = open_store(settings)
    runtime = SemanticRuntime(settings, store=store)
    app = FastAPI(title="Red Rover semantic runtime", docs_url=None, redoc_url=None)
    app.state.runtime = runtime
    _health(app, "runtime", store.ping)

    @app.post("/recompute")
    def recompute(body: dict[str, Any]) -> dict[str, Any]:
        return runtime.recompute(body["productId"], body.get("generation"))

    @app.post("/sparql")
    def sparql(body: SparqlBody) -> dict[str, Any]:
        return runtime.query(body.productId, body.query, body.generation)

    @app.post("/observe")
    def observe() -> dict[str, Any]:
        return {"observations": runtime.observe_once()}

    instrument_app(app)
    return app


def gateway_app(settings: Settings | None = None) -> FastAPI:
    settings = settings or load_settings()
    store = open_store(settings)
    gateway = Gateway(settings, store=store)
    app = FastAPI(title="Red Rover semantic gateway", docs_url=None, redoc_url=None)
    app.state.gateway = gateway
    _health(app, "gateway", store.ping)

    def _call(tool: str, arguments: dict[str, Any], authorization: str | None) -> dict[str, Any]:
        try:
            return gateway.call(tool, arguments, authorization)
        except AuthError as exc:
            raise HTTPException(status_code=401, detail=str(exc)) from exc
        except AccessError as exc:
            raise HTTPException(status_code=403, detail=str(exc)) from exc
        except PermissionError as exc:
            raise HTTPException(status_code=403, detail=str(exc)) from exc
        except KeyError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @app.post("/v1/tools/{tool}")
    def rest_tool(tool: str, arguments: dict[str, Any], authorization: str | None = Header(default=None)) -> dict[str, Any]:
        return _call(tool, arguments, authorization)

    @app.post("/v1/sparql")
    def rest_sparql(body: SparqlBody, authorization: str | None = Header(default=None)) -> dict[str, Any]:
        return _call("query_sparql", body.model_dump(), authorization)

    @app.post("/mcp")
    async def mcp(request: Request, authorization: str | None = Header(default=None)) -> dict[str, Any]:
        payload = await request.json()
        method = payload.get("method")
        rpc_id = payload.get("id")
        if method == "tools/list":
            return {
                "jsonrpc": "2.0",
                "id": rpc_id,
                "result": {"tools": [{"name": name, "description": name} for name in sorted(READ_TOOLS)]},
            }
        if method == "tools/call":
            params = payload.get("params") or {}
            result = _call(params.get("name"), params.get("arguments") or {}, authorization)
            return {"jsonrpc": "2.0", "id": rpc_id, "result": result}
        return {"jsonrpc": "2.0", "id": rpc_id, "error": {"code": -32601, "message": "method not found"}}

    instrument_app(app)
    return app
