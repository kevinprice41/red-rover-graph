# Processes

`python -m redrover_graph` and the installed script `red-rover-graph` both call `cli.main`. The first argument is required: `projector`, `runtime`, `gateway`, `rebuild`, or `project`. Optional `--host` and `--port` override listen settings.

Every process calls `setup_telemetry(f"graph-{process}")` before work starts. Telemetry stays off unless `OTEL_EXPORTER_OTLP_ENDPOINT` is set.

## One-shot commands

`rebuild` and `project` both construct a `Projector` and call `project_all()`. `Projector.rebuild()` is an alias of `project_all()`. The command prints the result dict and exits 0.

## Projector daemon

`projector` constructs one `Projector`, starts a daemon thread, then serves `projector_app` with uvicorn.

The daemon thread:

1. Takes `projector.lock` and runs `project_all()`.
2. If the lake is filesystem and `QUEUE_URL` is empty, calls `watch_lake(projector)` and stays in that watch.
3. Otherwise loops: `consume_queue_once(projector)`, log and continue on exception, then sleep 2 seconds when a queue URL is set or 30 seconds when it is not.

```mermaid
flowchart TD
  Start["projector start"]
  All["project_all under lock"]
  Watch{"filesystem lake and no QUEUE_URL?"}
  FS["watch_lake"]
  Loop["consume_queue_once"]
  Sleep["sleep 2s or 30s"]

  Start --> All --> Watch
  Watch -->|yes| FS
  Watch -->|no| Loop --> Sleep --> Loop
```

Local Kubernetes sets S3 buckets and leaves `QUEUE_URL` empty, so the local projector takes the queue loop and sleeps 30 seconds. Cluster sets both buckets and `QUEUE_URL`, so it long-polls SQS and sleeps 2 seconds after each receive.

HTTP `POST /project` and `POST /rebuild` take the same lock as the daemon thread.

## Runtime daemon

`runtime` starts a daemon thread, then serves `runtime_app`. The HTTP app and the daemon each construct their own `SemanticRuntime`.

The daemon loop:

1. `observe_once()` writes cluster and audit observations when those paths are enabled.
2. Lists product ids from `documentation/products/*/product.md`.
3. For each product, builds `(generation, latest observations)` and calls `recompute` when that pair differs from the last successful pair.
4. Records the pair only when `recompute` returns `status: ready`.
5. Sleeps `interval_seconds()`.

A `hydration.bound` or `missing` result leaves the previous completed pair in place, so the next interval retries.

## Gateway daemon

`gateway` serves `gateway_app` and has no background loop.

## Health and readiness

All three HTTP apps mount:

| Route | Behavior |
| --- | --- |
| `GET /healthz` | `{"status":"ok","process":"<name>"}`. Increments `graph_http_requests_total` |
| `GET /readyz` | Calls `store.ping()`. 200 `ready` or 503 `not-ready`. Sets `graph_ready` |
| `GET /metrics` | Prometheus text |

Memory store `ping()` always returns true. ClickHouse `ping()` runs `SELECT 1`, requires schema, and hydrates the cache. Any exception returns false.

FastAPI docs and ReDoc are disabled (`docs_url=None`, `redoc_url=None`).

## Image default

The image entrypoint is `python -m redrover_graph`. The default command is `gateway`. Deployments override the argument to `projector`, `runtime`, or `gateway`. The image sets `LISTEN_HOST=0.0.0.0` and `LISTEN_PORT=8080`.
