"""Command line for the projector, runtime, gateway, and rebuild."""

from __future__ import annotations

import argparse
import logging
import sys
import time

import uvicorn

from redrover_graph.config import load_settings
from redrover_graph.http import gateway_app, projector_app, runtime_app
from redrover_graph.projector import Projector, consume_queue_once
from redrover_graph.runtime import SemanticRuntime
from redrover_graph.telemetry import setup_telemetry


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="red-rover-graph")
    parser.add_argument("process", choices=["projector", "runtime", "gateway", "rebuild", "project"])
    parser.add_argument("--host", default=None)
    parser.add_argument("--port", type=int, default=None)
    args = parser.parse_args(argv)
    settings = load_settings()
    setup_telemetry(f"graph-{args.process}")
    host = args.host or settings.listen_host
    port = args.port or settings.listen_port

    if args.process in {"rebuild", "project"}:
        projector = Projector(settings)
        result = projector.rebuild() if args.process == "rebuild" else projector.project_all()
        print(result)
        return 0

    if args.process == "projector":
        # Serve health while also draining the lake or queue.
        import threading

        projector = Projector(settings)

        def loop() -> None:
            with projector.lock:
                projector.project_all()
            if not settings.uses_s3 and not settings.queue_url:
                from redrover_graph.watch import watch_lake

                watch_lake(projector)
                return
            while True:
                try:
                    consume_queue_once(projector)
                except Exception:
                    logging.exception("Projection failed; queued messages will be retried")
                time.sleep(2 if settings.queue_url else 30)

        threading.Thread(target=loop, daemon=True).start()
        uvicorn.run(projector_app(settings, projector), host=host, port=port, log_level="info")
        return 0

    if args.process == "runtime":
        import threading

        def loop() -> None:
            runtime = SemanticRuntime(settings)
            completed = {}
            while True:
                runtime.observe_once()
                for product in _products(settings):
                    pointer = runtime.current_generation(product) or {}
                    observations = sorted((row["subject"], row["predicate"], row["object"], row.get("evidence_ref", ""))
                                          for row in runtime._latest_observations(product))
                    inputs = (pointer.get("generation"), observations)
                    if inputs != completed.get(product) and runtime.recompute(product).get("status") == "ready":
                        completed[product] = inputs
                time.sleep(settings.interval_seconds())

        threading.Thread(target=loop, daemon=True).start()
        uvicorn.run(runtime_app(settings), host=host, port=port, log_level="info")
        return 0

    uvicorn.run(gateway_app(settings), host=host, port=port, log_level="info")
    return 0


def _products(settings) -> list[str]:
    from redrover_graph.identity import parse_key
    from redrover_graph.lake import open_lake

    lake = open_lake(settings)
    ids = []
    for key in lake.list_keys("documentation/products/"):
        address = parse_key(key)
        if address and address.collection == "product":
            ids.append(address.scope)
    return sorted(set(ids))


if __name__ == "__main__":
    sys.exit(main())
