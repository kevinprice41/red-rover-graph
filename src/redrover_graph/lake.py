"""Document lake: local directory or versioned S3 buckets."""

from __future__ import annotations

import json
from collections.abc import Iterable
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from redrover_graph.config import Settings
from redrover_graph.identity import is_foreign_key, parse_key


@dataclass
class LakeObject:
    key: str
    body: str
    version_id: str
    bucket: str


class Lake:
    def list_keys(self, prefix: str) -> list[str]:
        raise NotImplementedError

    def get(self, key: str, version_id: str | None = None) -> LakeObject | None:
        raise NotImplementedError

    def put(self, key: str, body: str, bucket: str | None = None) -> str:
        raise NotImplementedError

    def documents(self) -> Iterable[LakeObject]:
        for prefix in ("documentation/foundation/", "documentation/products/"):
            for key in self.list_keys(prefix):
                if parse_key(key) is None:
                    continue
                obj = self.get(key)
                if obj is not None:
                    yield obj

    def foreign_keys(self) -> list[str]:
        found: list[str] = []
        for prefix in ("documentation/foundation/", "documentation/products/"):
            for key in self.list_keys(prefix):
                if is_foreign_key(key):
                    found.append(key)
        return found

    def read_json(self, key: str) -> dict[str, Any] | None:
        obj = self.get(key)
        if obj is None:
            return None
        return json.loads(obj.body)

    def write_json(self, key: str, payload: dict[str, Any]) -> None:
        self.put(key, json.dumps(payload, indent=2, sort_keys=True) + "\n")


class FilesystemLake(Lake):
    def __init__(self, root: Path):
        self.root = root

    def _path(self, key: str) -> Path:
        return self.root / key

    def list_keys(self, prefix: str) -> list[str]:
        keys: list[str] = []
        search_root = self.root / "documentation" if (self.root / "documentation").exists() else self.root
        for path in search_root.rglob("*"):
            if not path.is_file():
                continue
            rel = str(path.relative_to(self.root))
            if not rel.startswith("documentation/") and search_root != self.root:
                rel = f"documentation/{path.relative_to(search_root)}"
            if rel.startswith(prefix):
                keys.append(rel)
        return sorted(set(keys))

    def get(self, key: str, version_id: str | None = None) -> LakeObject | None:
        path = self._path(key)
        if not path.exists():
            return None
        return LakeObject(key=key, body=path.read_text(encoding="utf-8"), version_id=version_id or "local", bucket="local")

    def put(self, key: str, body: str, bucket: str | None = None) -> str:
        path = self._path(key)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(body, encoding="utf-8")
        return "local"


def s3_client():
    """S3 client. Local MinIO sets AWS_ENDPOINT_URL and path-style addressing."""
    import os

    import boto3
    from botocore.config import Config

    endpoint = os.environ.get("AWS_ENDPOINT_URL") or os.environ.get("S3_ENDPOINT_URL") or ""
    kwargs: dict[str, Any] = {}
    if endpoint:
        kwargs["endpoint_url"] = endpoint
        kwargs["config"] = Config(s3={"addressing_style": "path"})
    return boto3.client("s3", **kwargs)


class S3Lake(Lake):
    def __init__(self, settings: Settings):
        self.settings = settings
        self.client = s3_client()
        self.foundation_bucket = settings.foundation_bucket or settings.product_bucket
        self.product_bucket = settings.product_bucket or settings.foundation_bucket

    def _bucket_for(self, key: str) -> str:
        if key.startswith("documentation/products/"):
            return self.product_bucket
        return self.foundation_bucket

    def list_keys(self, prefix: str) -> list[str]:
        bucket = self._bucket_for(prefix)
        keys: list[str] = []
        token = None
        while True:
            kwargs: dict[str, Any] = {"Bucket": bucket, "Prefix": prefix}
            if token:
                kwargs["ContinuationToken"] = token
            response = self.client.list_objects_v2(**kwargs)
            for item in response.get("Contents") or []:
                keys.append(item["Key"])
            if not response.get("IsTruncated"):
                break
            token = response.get("NextContinuationToken")
        return keys

    def get(self, key: str, version_id: str | None = None) -> LakeObject | None:
        bucket = self._bucket_for(key)
        kwargs: dict[str, Any] = {"Bucket": bucket, "Key": key}
        if version_id:
            kwargs["VersionId"] = version_id
        try:
            response = self.client.get_object(**kwargs)
        except self.client.exceptions.NoSuchKey:
            return None
        except Exception as exc:  # botocore raises ClientError
            if getattr(exc, "response", {}).get("Error", {}).get("Code") in {"NoSuchKey", "404"}:
                return None
            raise
        body = response["Body"].read().decode("utf-8")
        return LakeObject(
            key=key,
            body=body,
            version_id=response.get("VersionId") or "null",
            bucket=bucket,
        )

    def put(self, key: str, body: str, bucket: str | None = None) -> str:
        target = bucket or self._bucket_for(key)
        response = self.client.put_object(
            Bucket=target,
            Key=key,
            Body=body.encode("utf-8"),
            ContentType="application/json" if key.endswith(".json") else "text/plain",
        )
        return response.get("VersionId") or "null"


def open_lake(settings: Settings) -> Lake:
    if settings.uses_s3:
        return S3Lake(settings)
    return FilesystemLake(settings.lake_root)
