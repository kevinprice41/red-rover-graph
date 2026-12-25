# Deploy

This repository builds the graph image. Cluster desired state lives in `red-rover-gitops`. AWS identity, the change queue, and the document buckets live in `red-rover-platform`. GitHub Actions never receives a kubeconfig.

![Deploy path](visuals/deploy-path.svg)

![Restricted namespace](visuals/namespace.svg)

## 1. What each repository owns

| Repository | Owns |
| --- | --- |
| `red-rover-graph` | Engine source, tests, and the `linux/arm64` image. The ontology is loaded from the hub lake |
| `red-rover-gitops` | Namespace `knowledge`, Deployments, NetworkPolicy, ClickHouse, and Job `clickhouse-migrate` |
| `red-rover-platform` | Document buckets, change queue, Pod Identity, ECR, and the private cluster |

The official cluster contract is restricted namespace `knowledge`. The gateway is `semantic-gateway.knowledge.svc:8080`. The projector is `projector.knowledge.svc:8080`.

## 2. Namespace contract

GitOps already creates namespace `knowledge` with restricted Pod Security. The knowledge instance keeps the same process controls:

| Control | Setting |
| --- | --- |
| Pod Security | `enforce`, `audit`, and `warn` = `restricted` |
| Network | Default deny. Named peers only |
| Exposure | ClusterIP. No Ingress, LoadBalancer, or NodePort |
| Volumes | No PersistentVolumeClaim. Scratch is emptyDir |
| Identity | Three ServiceAccounts. Only the runtime mounts a token |
| Process user | UID 65534, drop ALL, read-only root, RuntimeDefault seccomp |

The gateway accepts `apps` and `agents` on 8080. The runtime accepts the gateway. All three accept scrapes from `observability`. They call ClickHouse in `data`. The gateway calls Keycloak in `identity`. The runtime calls the API server to observe `apps`.

## 3. ClickHouse migrations

Job `clickhouse-migrate` in GitOps applies numbered SQL files when the `instances` wave reconciles. Applied versions are recorded in `default.schema_migrations`. The graph processes require those tables. They do not create schema on startup.

## 4. Workflows

| Workflow | When | What it does |
| --- | --- | --- |
| [ci.yaml](../.github/workflows/ci.yaml) | Pull request and `main` | Test, lint, build `linux/arm64` |
| [promote.yaml](../.github/workflows/promote.yaml) | `main`, tag `v*`, or manual dispatch | Test, push to tenant platform ECR, scan, open a GitOps pull request |
| [release.yaml](../.github/workflows/release.yaml) | Tag `v*` | Test and publish the release image |

The promotion pull request pins the digest on `platform/instances/knowledge.yaml`. Flux applies the merge.

## 5. GitHub Environment

Create a GitHub Environment named `<client>-<environment>` from the deployment record. The job reads:

| Name | Kind | Example shape |
| --- | --- | --- |
| `AWS_REGION` | variable | The environment Region |
| `AWS_ROLE_ARN` | variable | `RedRoverGitHubImage-<client>-<environment>` |
| `ECR_REGISTRY` | variable | `<account>.dkr.ecr.<region>.amazonaws.com` |
| `ECR_REPOSITORY` | variable | `red-rover/<client>/<environment>/platform` |
| `GITOPS_REPOSITORY` | variable | The GitOps repository |
| `CLIENT_ID` | variable | Deployment record `clientId` |
| `ENVIRONMENT_ID` | variable | Deployment record `environmentId` |
| `GITOPS_TOKEN` | secret | Token that can open a pull request on the GitOps repository |

The publisher role may push and describe images. It cannot call the EKS API. Long-lived AWS keys stay out of GitHub secrets.

## 6. AWS follow-ons

These stay in CloudFormation:

- SQS queue `red-rover-knowledge-<client>-<environment>` and its dead-letter queue
- S3 notifications on `documentation/foundation/` and `documentation/products/`
- Pod Identity for `projector`, `semantic-runtime`, and `semantic-gateway` in namespace `knowledge`
- Document buckets on the S3 gateway allow list

ClickHouse users and grants are applied by the GitOps migrate Job. Passwords stay in Secrets Manager.

## 7. Local run

```sh
python -m venv .venv
.venv/bin/pip install -e ".[dev]"
LAKE_ROOT=examples STORE_BACKEND=memory \
  .venv/bin/python -m redrover_graph project
```

Then start the three processes on ports 8080, 8081, and 8082, or run the tests:

```sh
.venv/bin/pytest -q
```

## 8. Local cluster

`scripts/local-build.sh` builds `red-rover/graph:local`, imports it into the k3d cluster named `red-rover`, and applies `deploy/local`. That overlay runs projector, runtime, and gateway in namespace `knowledge` against local ClickHouse and MinIO.

The full laptop environment, including the cluster, ClickHouse, and the document lake, is started from `red-rover-local`.
