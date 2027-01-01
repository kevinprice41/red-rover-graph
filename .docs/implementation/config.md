# Config

`Settings` in `src/redrover_graph/config.py` loads from environment variables and an optional `.env` file. Extra keys are ignored. Field names populate by alias.

| Setting | Env | Default | Read by |
| --- | --- | --- | --- |
| `environment_id` | `ENVIRONMENT_ID` | `local` | Auth environment check, observations, derived rows, local caller |
| `client_id` | `CLIENT_ID` | `local` | Declared. No run-path read |
| `lake_root` | `LAKE_ROOT` | `examples` | Filesystem lake, filesystem watch, Implementation digest check |
| `foundation_bucket` | `FOUNDATION_BUCKET` | empty | `uses_s3`, S3 lake foundation bucket |
| `product_bucket` | `PRODUCT_BUCKET` | empty | `uses_s3`, S3 lake product bucket |
| `projections_prefix` | `PROJECTIONS_PREFIX` | `documentation/projections/` | Declared. Projection keys are hardcoded |
| `queue_url` | `QUEUE_URL` | empty | Projector loop and `consume_queue_once` |
| `store_backend` | `STORE_BACKEND` | `memory` | `open_store`. Runtime decision observe requires `clickhouse` |
| `clickhouse_host` | `CLICKHOUSE_HOST` | `localhost` | ClickHouse client |
| `clickhouse_port` | `CLICKHOUSE_PORT` | `8123` | ClickHouse client |
| `clickhouse_user` | `CLICKHOUSE_USER` | `default` | ClickHouse client and table gate |
| `clickhouse_password` | `CLICKHOUSE_PASSWORD` | empty | ClickHouse client |
| `hydration_max_triples` | `HYDRATION_MAX_TRIPLES` | `200000` | Runtime hydrate bound |
| `reconcile_interval` | `RECONCILE_INTERVAL` | `1m` | Runtime daemon sleep |
| `issuer_url` | `ISSUER_URL` | empty | Gateway JWT issuer. Required when `REQUIRE_AUTH=true` |
| `jwks_url` | `JWKS_URL` | empty | Gateway JWKS. Empty uses `{ISSUER_URL}/protocol/openid-connect/certs` |
| `rbac_url` | `RBAC_URL` | `http://rbac.foundations.svc:8080` | Gateway RBAC access load |
| `audience` | `TOKEN_AUDIENCE` | `semantic-gateway` | JWT audience when verifying |
| `require_auth` | `REQUIRE_AUTH` | `false` | Gateway authenticate |
| `runtime_url` | `RUNTIME_URL` | `http://127.0.0.1:8081` | Declared. Gateway uses in-process runtime |
| `embedding_model` | `EMBEDDING_MODEL` | `lexical-v1` | Projection manifest and input digest |
| `listen_host` | `LISTEN_HOST` | `0.0.0.0` | uvicorn bind. CLI `--host` overrides |
| `listen_port` | `LISTEN_PORT` | `8080` | uvicorn bind. CLI `--port` overrides |
| `observe_cluster` | `OBSERVE_CLUSTER` | `false` | Runtime cluster observe |
| `observe_namespace` | `OBSERVE_NAMESPACE` | `apps` | Runtime cluster observe namespace |
| `scratch_dir` | `SCRATCH_DIR` | `/tmp/red-rover-graph` | Runtime recompute scratch |

`uses_s3` is true when either bucket env is non-empty. `interval_seconds()` parses `ms`, `s`, `m`, or a raw float.

## Process env that is not a Settings field

| Env | Read by |
| --- | --- |
| `AWS_ENDPOINT_URL` or `S3_ENDPOINT_URL` | `s3_client()`. Path-style addressing when set |
| `OTEL_EXPORTER_OTLP_ENDPOINT` | Telemetry setup and FastAPI instrumentation |
| `OTEL_SERVICE_NAME` | OTLP resource `service.name`. CLI default is `graph-<process>` |

SQS consume uses `boto3.client("sqs")` with the default credential and endpoint chain. It does not read `AWS_ENDPOINT_URL`.

## Local source defaults

A source process with no env uses the filesystem lake at `examples`, memory store, auth off, listen `0.0.0.0:8080`, and projector filesystem watch.

## Local Kubernetes profile

`deploy/local/workloads.yaml` sets:

| Process | Distinct env |
| --- | --- |
| projector | `STORE_BACKEND=clickhouse`, S3 buckets `red-rover-local-foundation` and `red-rover-local-products`, `PROJECTIONS_PREFIX`, ClickHouse user `loom_writer`, `REQUIRE_AUTH=false`, MinIO at `http://host.rancher-desktop.internal:9000` |
| semantic-runtime | Same lake and ClickHouse host, user `knowledge_writer`, `OBSERVE_CLUSTER=false`, `SCRATCH_DIR=/tmp/oxigraph`, `HYDRATION_MAX_TRIPLES=200000`, `RECONCILE_INTERVAL=1m` |
| semantic-gateway | Same lake and ClickHouse host, user `knowledge_reader`, `RUNTIME_URL=http://semantic-runtime.foundations.svc:8080` |

All three set `ENVIRONMENT_ID=acme-primary`, `CLIENT_ID=acme`, OTLP endpoint `http://collector-gateway.observability.svc:4317`, and local AWS keys `local-access` / `local-secret`. Local projector does not set `QUEUE_URL`. `red-rover-local/scripts/up.sh` later sets `REQUIRE_AUTH=true` plus issuer, JWKS, RBAC URL, and audience `semantic-gateway` on the gateway.

## Cluster profile

GitOps `platform/instances/knowledge.yaml` sets `STORE_BACKEND=clickhouse` on all three processes. Gateway sets `REQUIRE_AUTH=true`. Projector and runtime set `REQUIRE_AUTH=false`. Remaining lake, queue, issuer, JWKS, RBAC, embedding, environment, and client values come from ConfigMap `knowledge-storage`. ClickHouse passwords come from Secret `clickhouse-users`.

| Process | ClickHouse user | Extra env |
| --- | --- | --- |
| projector | `loom_writer` | `REQUIRE_AUTH=false`, `ISSUER_URL` from ConfigMap |
| semantic-runtime | `knowledge_writer` | `REQUIRE_AUTH=false`, `ISSUER_URL` from ConfigMap, `SCRATCH_DIR=/var/lib/oxigraph`, `HYDRATION_MAX_TRIPLES=200000`, `RECONCILE_INTERVAL=1m`, `OBSERVE_CLUSTER=true` |
| semantic-gateway | `knowledge_reader` | `REQUIRE_AUTH=true`, `ISSUER_URL`, `JWKS_URL`, `RBAC_URL` from ConfigMap, `RUNTIME_URL=http://semantic-runtime.foundations.svc:8080` |

`acme-primary` ConfigMap values currently include `REPLACE_WITH_FOUNDATION_DOCS_BUCKET`, `REPLACE_WITH_PRODUCT_DOCS_BUCKET`, queue URL with `REPLACE_ACCOUNT`, issuer `https://auth.primary.acme.platform.example/realms/red-rover`, JWKS `http://keycloak.identity.svc:8080/realms/red-rover/protocol/openid-connect/certs`, RBAC `http://rbac.foundations.svc:8080`, `embeddingModel: pin-at-release`, `environmentId: acme-primary`, `clientId: acme`.

## ClickHouse user gate

`ClickHouseStore._require_schema` checks tables by user name:

| User | Required tables |
| --- | --- |
| `loom_writer` | `loom.records`, `loom.edges`, `loom.chunks`, `loom.code_index` |
| `knowledge_writer` | loom tables plus `knowledge.assertions`, `knowledge.observations`, `knowledge.findings`, `knowledge.validations` |
| `knowledge_reader` | same as `knowledge_writer` |
| any other user, including default `default` | no table check |

A missing table raises `RuntimeError` naming the GitOps migrate Job. Readiness is `store.ping()`, so a missing table makes `/readyz` return 503.
