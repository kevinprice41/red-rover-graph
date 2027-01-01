# Observability

## Health

Each process serves `/healthz`, `/readyz`, and `/metrics`. Readiness is `store.ping()`. Local and cluster probes use those paths. Readiness period is 10 seconds with failure threshold 30. Liveness uses `/healthz`.

## Prometheus

| Metric | Type | Labels |
| --- | --- | --- |
| `graph_http_requests_total` | counter | process, path, status |
| `graph_ready` | gauge | process |
| `knowledge_hydration_bound_total` | counter | none |

Health handlers increment the request counter. Ready sets the gauge. `HYDRATION_BOUND` is declared and never incremented. Runtime recompute returns `hydration.bound` without touching that counter.

Local and cluster profiles mount PodMonitor `knowledge` in namespace `foundations`, selecting `app.kubernetes.io/part-of: knowledge`, port `http`, path `/metrics`.

## OTLP

Telemetry starts only when `OTEL_EXPORTER_OTLP_ENDPOINT` is set. Export is OTLP gRPC with `insecure=True`. Resource `service.name` is `OTEL_SERVICE_NAME` or the CLI default `graph-<process>`.

Setup installs a tracer provider, a logger provider, and a logging handler. FastAPI instrumentation excludes `healthz`, `readyz`, and `metrics`.

Local and cluster profiles set the endpoint to `http://collector-gateway.observability.svc:4317` and distinct service names `graph-projector`, `graph-runtime`, `graph-gateway`.

## Audit

Runtime policy findings print a JSON line to stdout and emit an OTLP log. Fields: `red-rover.record`, `red-rover.subject`, `red-rover.resource`, `red-rover.action`, `red-rover.decision`, `red-rover.policy_version`.

`emit_otlp_log` drops keys `token`, `authorization`, `prompt`, `completion`, `password`, and `body`.

Decision observe reads `audit.otel_logs` when the store is ClickHouse. That table is created by GitOps, not by this repository.

## Logs

Projector queue failures log `Projection failed; queued messages will be retried`. Filesystem watch failures log `Filesystem projection will retry`. uvicorn log level is `info`.
