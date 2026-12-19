"""Prometheus metrics shared by the three processes."""

from prometheus_client import CONTENT_TYPE_LATEST, Counter, Gauge, generate_latest

REQUESTS = Counter("graph_http_requests_total", "HTTP requests", ["process", "path", "status"])
HYDRATION_BOUND = Counter("knowledge_hydration_bound_total", "Hydration jobs refused by the triple bound")
READY = Gauge("graph_ready", "Process readiness", ["process"])


def metrics_payload() -> tuple[bytes, str]:
    return generate_latest(), CONTENT_TYPE_LATEST
