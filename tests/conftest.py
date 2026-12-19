from __future__ import annotations

from pathlib import Path

import pytest

from redrover_graph.config import Settings
from redrover_graph.gateway import Gateway
from redrover_graph.lake import FilesystemLake
from redrover_graph.projector import Projector
from redrover_graph.runtime import SemanticRuntime
from redrover_graph.store import MemoryStore

ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture
def settings(tmp_path: Path) -> Settings:
    lake = tmp_path / "lake"
    _copy_tree(ROOT / "examples", lake)
    projections = lake / "documentation" / "projections"
    if projections.exists():
        import shutil

        shutil.rmtree(projections)
    return Settings(
        ENVIRONMENT_ID="local",
        LAKE_ROOT=lake,
        STORE_BACKEND="memory",
        ONTOLOGY_DIR=ROOT / "ontology",
        REQUIRE_AUTH=False,
        SCRATCH_DIR=tmp_path / "scratch",
        HYDRATION_MAX_TRIPLES=200000,
    )


@pytest.fixture
def projected(settings: Settings):
    lake = FilesystemLake(settings.lake_root)
    store = MemoryStore()
    projector = Projector(settings, lake=lake, store=store)
    result = projector.project_all()
    runtime = SemanticRuntime(settings, lake=lake, store=store)
    derived = runtime.recompute("store-pickup")
    gateway = Gateway(settings, lake=lake, store=store, runtime=runtime)
    return {
        "settings": settings,
        "lake": lake,
        "store": store,
        "projector": projector,
        "runtime": runtime,
        "gateway": gateway,
        "result": result,
        "derived": derived,
    }


def _copy_tree(src: Path, dest: Path) -> None:
    import shutil

    shutil.copytree(src, dest)
