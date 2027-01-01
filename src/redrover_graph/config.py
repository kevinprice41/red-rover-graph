"""Process configuration. Cluster values arrive as environment variables."""

from __future__ import annotations

from pathlib import Path

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore", populate_by_name=True)

    environment_id: str = Field(default="local", alias="ENVIRONMENT_ID")
    client_id: str = Field(default="local", alias="CLIENT_ID")
    lake_root: Path = Field(default=Path("examples"), alias="LAKE_ROOT")
    foundation_bucket: str = Field(default="", alias="FOUNDATION_BUCKET")
    product_bucket: str = Field(default="", alias="PRODUCT_BUCKET")
    projections_prefix: str = Field(default="documentation/projections/", alias="PROJECTIONS_PREFIX")
    queue_url: str = Field(default="", alias="QUEUE_URL")
    store_backend: str = Field(default="memory", alias="STORE_BACKEND")
    clickhouse_host: str = Field(default="localhost", alias="CLICKHOUSE_HOST")
    clickhouse_port: int = Field(default=8123, alias="CLICKHOUSE_PORT")
    clickhouse_user: str = Field(default="default", alias="CLICKHOUSE_USER")
    clickhouse_password: str = Field(default="", alias="CLICKHOUSE_PASSWORD")
    hydration_max_triples: int = Field(default=200_000, alias="HYDRATION_MAX_TRIPLES")
    reconcile_interval: str = Field(default="1m", alias="RECONCILE_INTERVAL")
    issuer_url: str = Field(default="", alias="ISSUER_URL")
    jwks_url: str = Field(default="", alias="JWKS_URL")
    rbac_url: str = Field(default="http://rbac.foundations.svc:8080", alias="RBAC_URL")
    audience: str = Field(default="semantic-gateway", alias="TOKEN_AUDIENCE")
    require_auth: bool = Field(default=False, alias="REQUIRE_AUTH")
    runtime_url: str = Field(default="http://127.0.0.1:8081", alias="RUNTIME_URL")
    embedding_model: str = Field(default="lexical-v1", alias="EMBEDDING_MODEL")
    listen_host: str = Field(default="0.0.0.0", alias="LISTEN_HOST")
    listen_port: int = Field(default=8080, alias="LISTEN_PORT")
    observe_cluster: bool = Field(default=False, alias="OBSERVE_CLUSTER")
    observe_namespace: str = Field(default="apps", alias="OBSERVE_NAMESPACE")
    scratch_dir: Path = Field(default=Path("/tmp/red-rover-graph"), alias="SCRATCH_DIR")

    @property
    def uses_s3(self) -> bool:
        return bool(self.foundation_bucket or self.product_bucket)

    def interval_seconds(self) -> float:
        raw = self.reconcile_interval.strip().lower()
        if raw.endswith("ms"):
            return float(raw[:-2]) / 1000
        if raw.endswith("s"):
            return float(raw[:-1])
        if raw.endswith("m"):
            return float(raw[:-1]) * 60
        return float(raw)


def load_settings() -> Settings:
    return Settings()
