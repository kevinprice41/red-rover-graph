"""Local change detection for the same scope router used by queue and HTTP hints."""

import logging
from pathlib import Path

from watchfiles import watch

from redrover_graph.projector import Projector


def watch_lake(projector: Projector, on_result=None, *, stop_event=None) -> None:
    root = projector.settings.lake_root.resolve()
    source = root / "documentation"
    # Periodic inventory also detects missed notifications on a bind mount.
    from threading import Event

    stopped = stop_event or Event()
    previous = {}
    initial = True
    for _ in watch(source, stop_event=stopped, yield_on_timeout=True, rust_timeout=5000, debounce=500,
                   watch_filter=lambda _, name: _is_source(Path(name), source)):
        try:
            current = {}
            for band in ("foundation", "products", "industries", "clients"):
                for path in (source / band).rglob("*"):
                    if _is_source(path, source) and path.is_file():
                        stat = path.stat()
                        current[path.relative_to(root).as_posix()] = (stat.st_mtime_ns, stat.st_size, stat.st_ino)
            dirty = {key for key in previous.keys() | current.keys() if previous.get(key) != current.get(key)}
            if dirty or initial:
                with projector.lock:
                    result = projector.project_all() if initial else projector.project_changes(dirty)
                    if on_result:
                        on_result(result)
                previous = current
                initial = False
        except Exception:
            logging.getLogger(__name__).exception("Filesystem projection will retry")


def _is_source(path: Path, root: Path) -> bool:
    rel = path.relative_to(root).parts
    return bool(rel and rel[0] in {"foundation", "products", "industries", "clients"} and
                path.suffix in {".md", ".yaml", ".ttl"} and path.name != "README.md" and
                not any(p.startswith(".") for p in rel) and "reference" not in rel[2:5])
