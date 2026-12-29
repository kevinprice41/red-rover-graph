"""Projection and knowledge store. Memory for tests; ClickHouse in the cluster."""

from __future__ import annotations

import json
import threading
import uuid
from copy import deepcopy
from datetime import UTC, datetime
from typing import Any, Protocol

from redrover_graph.config import Settings
from redrover_graph.identity import child_key, edge_key, knowledge_key, record_key


def utcnow() -> str:
    return datetime.now(UTC).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def _stamp(value: Any) -> str:
    if hasattr(value, "isoformat"):
        text = value.isoformat()
        if text.endswith("+00:00"):
            return text.replace("+00:00", "Z")
        if "T" not in text:
            return text.replace(" ", "T") + "Z"
        if not text.endswith("Z"):
            return text + "Z"
        return text
    text = str(value)
    if "T" not in text and " " in text:
        return text.replace(" ", "T") + "Z"
    return text


def _json_field(value: Any, fallback: Any) -> Any:
    if value in (None, ""):
        return fallback
    if isinstance(value, (dict, list)):
        return value
    try:
        return json.loads(value)
    except (TypeError, json.JSONDecodeError):
        return fallback


class Store(Protocol):
    def ensure_schema(self) -> None: ...
    def put_record(self, row: dict[str, Any]) -> None: ...
    def put_edge(self, row: dict[str, Any]) -> None: ...
    def put_chunk(self, row: dict[str, Any]) -> None: ...
    def put_code(self, row: dict[str, Any]) -> None: ...
    def records(self, generation: int, product_id: str | None = None) -> list[dict[str, Any]]: ...
    def edges(self, generation: int, product_id: str | None = None) -> list[dict[str, Any]]: ...
    def record(self, hub: str, generation: int) -> dict[str, Any] | None: ...
    def replace_derived(self, product_id: str, generation: int, payload: dict[str, Any]) -> None: ...
    def append_observation(self, row: dict[str, Any]) -> None: ...
    def observations(self, environment_id: str) -> list[dict[str, Any]]: ...
    def findings(self, product_id: str, generation: int) -> list[dict[str, Any]]: ...
    def assertions(self, product_id: str, generation: int) -> list[dict[str, Any]]: ...
    def validation(self, product_id: str, generation: int) -> dict[str, Any] | None: ...
    def search(self, query: str, generation: int, product_id: str) -> list[dict[str, Any]]: ...
    def ping(self) -> bool: ...


class MemoryStore:
    def __init__(self) -> None:
        self._lock = threading.Lock()
        self.record_rows: dict[str, dict[str, Any]] = {}
        self.edge_rows: dict[str, dict[str, Any]] = {}
        self.chunk_rows: dict[str, dict[str, Any]] = {}
        self.code_rows: dict[str, dict[str, Any]] = {}
        self.observation_rows: list[dict[str, Any]] = []
        self.assertion_rows: list[dict[str, Any]] = []
        self.finding_rows: list[dict[str, Any]] = []
        self.validation_rows: dict[tuple[str, int], dict[str, Any]] = {}

    def ensure_schema(self) -> None:
        return None

    def ping(self) -> bool:
        return True

    def put_record(self, row: dict[str, Any]) -> None:
        key = record_key(row["id"], int(row["generation"]))
        with self._lock:
            self.record_rows[key] = deepcopy(row)
            for child in row.get("children") or []:
                self.record_rows[child_key(row["id"], child["id"], int(row["generation"]))] = child

    def put_edge(self, row: dict[str, Any]) -> None:
        key = edge_key(row["subject"], row["relation"], row["object"], int(row["generation"]))
        with self._lock:
            self.edge_rows[key] = deepcopy(row)

    def put_chunk(self, row: dict[str, Any]) -> None:
        key = knowledge_key(row["id"], int(row["generation"]))
        with self._lock:
            self.chunk_rows[key] = deepcopy(row)

    def put_code(self, row: dict[str, Any]) -> None:
        with self._lock:
            self.code_rows[f"{row['id']}#{row['generation']}"] = deepcopy(row)

    def records(self, generation: int, product_id: str | None = None) -> list[dict[str, Any]]:
        rows = [row for row in self.record_rows.values() if int(row.get("generation", generation)) == generation and "parent" not in row]
        if product_id:
            rows = [
                row
                for row in rows
                if row["id"].startswith(f"doc:product:{product_id}:")
                or row["id"].startswith("doc:foundation:")
            ]
        return deepcopy(rows)

    def edges(self, generation: int, product_id: str | None = None) -> list[dict[str, Any]]:
        rows = [row for row in self.edge_rows.values() if int(row["generation"]) == generation]
        if product_id:
            rows = [
                row
                for row in rows
                if row["subject"].startswith(f"doc:product:{product_id}:")
                or row["subject"].startswith("doc:foundation:")
            ]
        return deepcopy(rows)

    def record(self, hub: str, generation: int) -> dict[str, Any] | None:
        row = self.record_rows.get(record_key(hub, generation))
        return deepcopy(row) if row else None

    def replace_derived(self, product_id: str, generation: int, payload: dict[str, Any]) -> None:
        with self._lock:
            self.assertion_rows = [
                row
                for row in self.assertion_rows
                if not (row["product_id"] == product_id and int(row["generation"]) == generation)
            ]
            self.finding_rows = [
                row
                for row in self.finding_rows
                if not (row["product_id"] == product_id and int(row["generation"]) == generation)
            ]
            self.assertion_rows.extend(deepcopy(payload.get("assertions") or []))
            self.finding_rows.extend(deepcopy(payload.get("findings") or []))
            if payload.get("validation"):
                self.validation_rows[(product_id, generation)] = deepcopy(payload["validation"])

    def append_observation(self, row: dict[str, Any]) -> None:
        with self._lock:
            self.observation_rows.append(deepcopy(row))

    def observations(self, environment_id: str) -> list[dict[str, Any]]:
        return deepcopy([row for row in self.observation_rows if row["environment_id"] == environment_id])

    def findings(self, product_id: str, generation: int) -> list[dict[str, Any]]:
        return deepcopy(
            [
                row
                for row in self.finding_rows
                if row["product_id"] == product_id and int(row["generation"]) == generation
            ]
        )

    def assertions(self, product_id: str, generation: int) -> list[dict[str, Any]]:
        return deepcopy(
            [
                row
                for row in self.assertion_rows
                if row["product_id"] == product_id and int(row["generation"]) == generation
            ]
        )

    def validation(self, product_id: str, generation: int) -> dict[str, Any] | None:
        row = self.validation_rows.get((product_id, generation))
        return deepcopy(row) if row else None

    def search(self, query: str, generation: int, product_id: str) -> list[dict[str, Any]]:
        needle = query.lower()
        hits = []
        for row in self.chunk_rows.values():
            if int(row["generation"]) != generation:
                continue
            if product_id and product_id not in row["id"] and not row["id"].startswith("doc:foundation:"):
                continue
            if needle in row.get("text", "").lower() or needle in row["id"].lower():
                hits.append({"id": row["id"], "snippet": row.get("text", "")[:240]})
        return hits


class ClickHouseStore(MemoryStore):
    """ClickHouse-backed store. Memory maps stay as a write-through cache for one process."""

    def __init__(self, settings: Settings):
        super().__init__()
        import clickhouse_connect

        self.settings = settings
        self._client_lock = threading.RLock()
        self.client = clickhouse_connect.get_client(
            host=settings.clickhouse_host,
            port=settings.clickhouse_port,
            username=settings.clickhouse_user,
            password=settings.clickhouse_password,
        )

    def _query(self, sql: str):
        with self._client_lock:
            return self.client.query(sql)

    def _insert(self, *args, **kwargs) -> None:
        with self._client_lock:
            self.client.insert(*args, **kwargs)

    def _command(self, sql: str) -> None:
        with self._client_lock:
            self.client.command(sql)

    def ping(self) -> bool:
        try:
            self._query("SELECT 1")
            self._require_schema()
            self._hydrate_cache()
            return True
        except Exception:
            return False

    def ensure_schema(self) -> None:
        self._require_schema()
        self._hydrate_cache()

    def records(self, generation: int, product_id: str | None = None) -> list[dict[str, Any]]:
        self._hydrate_cache()
        return super().records(generation, product_id)

    def edges(self, generation: int, product_id: str | None = None) -> list[dict[str, Any]]:
        self._hydrate_cache()
        return super().edges(generation, product_id)

    def record(self, hub: str, generation: int) -> dict[str, Any] | None:
        self._hydrate_cache()
        return super().record(hub, generation)

    def findings(self, product_id: str, generation: int) -> list[dict[str, Any]]:
        self._hydrate_cache()
        return super().findings(product_id, generation)

    def assertions(self, product_id: str, generation: int) -> list[dict[str, Any]]:
        self._hydrate_cache()
        return super().assertions(product_id, generation)

    def validation(self, product_id: str, generation: int) -> dict[str, Any] | None:
        self._hydrate_cache()
        return super().validation(product_id, generation)

    def observations(self, environment_id: str) -> list[dict[str, Any]]:
        self._hydrate_cache()
        return super().observations(environment_id)

    def search(self, query: str, generation: int, product_id: str) -> list[dict[str, Any]]:
        self._hydrate_cache()
        return super().search(query, generation, product_id)

    def _require_schema(self) -> None:
        user = self.settings.clickhouse_user
        tables: list[tuple[str, str]] = []
        if user in {"loom_writer", "knowledge_writer", "knowledge_reader"}:
            tables.extend(
                [
                    ("loom", "records"),
                    ("loom", "edges"),
                    ("loom", "chunks"),
                    ("loom", "code_index"),
                ]
            )
        if user in {"knowledge_writer", "knowledge_reader"}:
            tables.extend(
                [
                    ("knowledge", "assertions"),
                    ("knowledge", "observations"),
                    ("knowledge", "findings"),
                    ("knowledge", "validations"),
                ]
            )
        for database, table in tables:
            rows = self._query(f"EXISTS TABLE {database}.{table}").result_rows
            if not rows or int(rows[0][0]) != 1:
                raise RuntimeError(f"ClickHouse table {database}.{table} is missing; run the GitOps migrate Job")

    def _hydrate_cache(self) -> None:
        fresh = MemoryStore()
        with self._client_lock:
            self._hydrate_from_clickhouse(fresh)
        with self._lock:
            self.record_rows = fresh.record_rows
            self.edge_rows = fresh.edge_rows
            self.chunk_rows = fresh.chunk_rows
            self.observation_rows = fresh.observation_rows
            self.assertion_rows = fresh.assertion_rows
            self.finding_rows = fresh.finding_rows
            self.validation_rows = fresh.validation_rows

    def _hydrate_from_clickhouse(self, fresh: MemoryStore) -> None:
        if self.settings.clickhouse_user in {"loom_writer", "knowledge_writer", "knowledge_reader"}:
            for row in self.client.query("SELECT payload FROM loom.records").result_rows:
                MemoryStore.put_record(fresh, json.loads(row[0]))
            for row in self.client.query("SELECT payload FROM loom.edges").result_rows:
                MemoryStore.put_edge(fresh, json.loads(row[0]))
            for row in self.client.query("SELECT id, generation, text FROM loom.chunks").result_rows:
                MemoryStore.put_chunk(fresh, {"id": row[0], "generation": row[1], "text": row[2]})
        if self.settings.clickhouse_user in {"knowledge_writer", "knowledge_reader"}:
            for row in self.client.query(
                "SELECT environment_id, product_id, kind, subject, predicate, object, evidence_ref, observed_at FROM knowledge.observations"
            ).result_rows:
                MemoryStore.append_observation(
                    fresh,
                    {
                        "observation_id": str(uuid.uuid4()),
                        "environment_id": row[0],
                        "product_id": row[1],
                        "kind": row[2],
                        "subject": row[3],
                        "predicate": row[4],
                        "object": row[5],
                        "evidence_ref": row[6],
                        "observed_at": _stamp(row[7]),
                    },
                )
            seen_findings: set[str] = set()
            for row in self.client.query(
                "SELECT finding_id, product_id, generation, code, subject, statement, evidence, status, recorded_at FROM knowledge.findings"
            ).result_rows:
                finding_id = str(row[0])
                if finding_id in seen_findings:
                    continue
                seen_findings.add(finding_id)
                fresh.finding_rows.append(
                    {
                        "finding_id": finding_id,
                        "product_id": row[1],
                        "generation": int(row[2]),
                        "code": row[3],
                        "subject": row[4],
                        "statement": row[5],
                        "evidence": _json_field(row[6], []),
                        "status": row[7],
                        "recorded_at": _stamp(row[8]),
                    }
                )
            for row in self.client.query(
                "SELECT assertion_id, product_id, generation, named_graph, subject, predicate, object, derivation, evidence, recorded_at "
                "FROM knowledge.assertions"
            ).result_rows:
                fresh.assertion_rows.append(
                    {
                        "assertion_id": str(row[0]),
                        "product_id": row[1],
                        "generation": int(row[2]),
                        "named_graph": row[3],
                        "subject": row[4],
                        "predicate": row[5],
                        "object": row[6],
                        "derivation": row[7],
                        "evidence": _json_field(row[8], []),
                        "recorded_at": _stamp(row[9]),
                    }
                )
            for row in self.client.query(
                "SELECT environment_id, product_id, generation, conforms, report, recorded_at FROM knowledge.validations"
            ).result_rows:
                key = (str(row[1]), int(row[2]))
                current = fresh.validation_rows.get(key)
                stamped = _stamp(row[5])
                if current and str(current.get("recorded_at") or "") > stamped:
                    continue
                fresh.validation_rows[key] = {
                    "environment_id": row[0],
                    "product_id": row[1],
                    "generation": int(row[2]),
                    "conforms": bool(int(row[3])),
                    "report": _json_field(row[4], []),
                    "recorded_at": stamped,
                }

    def put_record(self, row: dict[str, Any]) -> None:
        super().put_record(row)
        key = record_key(row["id"], int(row["generation"]))
        product_id = row["id"].split(":")[2] if row["id"].startswith("doc:product:") else ""
        self._insert(
            "loom.records",
            [[key, row["id"], int(row["generation"]), product_id, row.get("namespace", ""), json.dumps(row), datetime.now(UTC)]],
            column_names=["key", "id", "generation", "product_id", "namespace", "payload", "recorded_at"],
        )

    def put_edge(self, row: dict[str, Any]) -> None:
        super().put_edge(row)
        key = edge_key(row["subject"], row["relation"], row["object"], int(row["generation"]))
        product_id = row["subject"].split(":")[2] if row["subject"].startswith("doc:product:") else ""
        self._insert(
            "loom.edges",
            [[key, row["subject"], row["relation"], row["object"], int(row["generation"]), product_id, json.dumps(row), datetime.now(UTC)]],
            column_names=["key", "subject", "predicate", "object", "generation", "product_id", "payload", "recorded_at"],
        )

    def put_chunk(self, row: dict[str, Any]) -> None:
        super().put_chunk(row)
        key = knowledge_key(row["id"], int(row["generation"]))
        self._insert(
            "loom.chunks",
            [[key, row["id"], int(row["generation"]), row.get("text", ""), datetime.now(UTC)]],
            column_names=["key", "id", "generation", "text", "recorded_at"],
        )

    def put_code(self, row: dict[str, Any]) -> None:
        super().put_code(row)
        self._insert(
            "loom.code_index",
            [[row["id"], int(row["generation"]), row.get("revision", ""), json.dumps(row), datetime.now(UTC)]],
            column_names=["id", "generation", "revision", "payload", "recorded_at"],
        )

    def replace_derived(self, product_id: str, generation: int, payload: dict[str, Any]) -> None:
        super().replace_derived(product_id, generation, payload)
        env = self.settings.environment_id
        self._command(
            f"ALTER TABLE knowledge.assertions DELETE WHERE product_id = '{product_id}' AND generation = {generation}"
        )
        self._command(
            f"ALTER TABLE knowledge.findings DELETE WHERE product_id = '{product_id}' AND generation = {generation}"
        )
        assertions = payload.get("assertions") or []
        if assertions:
            self._insert(
                "knowledge.assertions",
                [
                    [
                        row.get("assertion_id") or str(uuid.uuid4()),
                        env,
                        product_id,
                        generation,
                        row["named_graph"],
                        row["subject"],
                        row["predicate"],
                        row["object"],
                        row["derivation"],
                        json.dumps(row.get("evidence") or []),
                        datetime.now(UTC),
                    ]
                    for row in assertions
                ],
                column_names=[
                    "assertion_id",
                    "environment_id",
                    "product_id",
                    "generation",
                    "named_graph",
                    "subject",
                    "predicate",
                    "object",
                    "derivation",
                    "evidence",
                    "recorded_at",
                ],
            )
        findings = payload.get("findings") or []
        if findings:
            self._insert(
                "knowledge.findings",
                [
                    [
                        row.get("finding_id") or str(uuid.uuid4()),
                        env,
                        product_id,
                        generation,
                        row["code"],
                        row["subject"],
                        row["statement"],
                        json.dumps(row.get("evidence") or []),
                        row.get("status", "open"),
                        datetime.now(UTC),
                    ]
                    for row in findings
                ],
                column_names=[
                    "finding_id",
                    "environment_id",
                    "product_id",
                    "generation",
                    "code",
                    "subject",
                    "statement",
                    "evidence",
                    "status",
                    "recorded_at",
                ],
            )
        validation = payload.get("validation")
        if validation:
            self._insert(
                "knowledge.validations",
                [[
                    env,
                    product_id,
                    generation,
                    1 if validation.get("conforms") else 0,
                    json.dumps(validation.get("report") or []),
                    datetime.now(UTC),
                ]],
                column_names=["environment_id", "product_id", "generation", "conforms", "report", "recorded_at"],
            )

    def append_observation(self, row: dict[str, Any]) -> None:
        super().append_observation(row)
        self._insert(
            "knowledge.observations",
            [[
                row.get("observation_id") or str(uuid.uuid4()),
                row["environment_id"],
                row.get("product_id", ""),
                row["kind"],
                row["subject"],
                row["predicate"],
                row["object"],
                row.get("evidence_ref", ""),
                datetime.now(UTC),
            ]],
            column_names=[
                "observation_id",
                "environment_id",
                "product_id",
                "kind",
                "subject",
                "predicate",
                "object",
                "evidence_ref",
                "observed_at",
            ],
        )


def open_store(settings: Settings) -> MemoryStore:
    if settings.store_backend == "clickhouse":
        store = ClickHouseStore(settings)
        store.ensure_schema()
        return store
    store = MemoryStore()
    store.ensure_schema()
    return store
