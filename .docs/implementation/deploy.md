# Deploy

This repository builds the graph image and the local Kubernetes profile. Cluster desired state lives in `red-rover-gitops`. AWS identity, the change queue, and the document buckets live in `red-rover-platform`. GitHub Actions never receives a kubeconfig.

## Image

`docker/Dockerfile`:

- Base `python:3.12-slim-bookworm`
- `LISTEN_HOST=0.0.0.0`, `LISTEN_PORT=8080`
- User 65534. Creates that user only if Debian slim is missing `nobody`
- Copies `pyproject.toml`, `README.md`, `src/`, and `examples/`
- `pip install --no-cache-dir .`
- Entrypoint `python -m redrover_graph`, default command `gateway`

CI and release build `linux/arm64`.

## Local profile

`deploy/local` applies namespace `foundations` with three ServiceAccounts, three Deployments, ClusterIP Services, host LoadBalancer Services, and PodMonitor `knowledge`. Details are in [local.md](local.md).

## Cluster contract

GitOps `platform/instances/knowledge.yaml` is the review profile. This repository does not vendor those manifests. Current cluster facts that the image and promote script depend on:

| Item | Value |
| --- | --- |
| Namespace | `foundations` |
| Processes | projector, semantic-runtime, semantic-gateway |
| Image | `red-rover/graph:pin-at-release` until promotion pins a digest |
| Replicas | 1 each |
| Services | ClusterIP 8080 |
| Gateway callers | namespace `foundations` |
| Exposure | no Ingress, LoadBalancer, or NodePort |
| Volumes | emptyDir only. Runtime scratch `/var/lib/oxigraph` 2Gi |
| Auth | Gateway `REQUIRE_AUTH=true`. Projector and runtime `REQUIRE_AUTH=false` |
| Store | ClickHouse, schema from Job `clickhouse-migrate` |

Promote script `scripts/promote-gitops.py` rewrites every `image:` line in `platform/instances/knowledge.yaml` and requires exactly three replacements.

## CI

`.github/workflows/ci.yaml` runs on pull request and push to `main`:

1. Python 3.12, `pip install -e ".[dev]"`
2. `ruff check src tests scripts`
3. `pytest -q`
4. Build `linux/arm64` image `red-rover/graph:ci` without push

Current ruff run passes on this working tree.

## Release

`.github/workflows/release.yaml` runs on `v*` tags. Environment name is `<CLIENT_ID>-<ENVIRONMENT_ID>`. It runs pytest, assumes `AWS_ROLE_ARN`, logs into ECR, and pushes:

- `<ECR_REGISTRY>/<ECR_REPOSITORY>:graph-<tag>`
- `<ECR_REGISTRY>/<ECR_REPOSITORY>:graph-<sha>`

Release does not open a GitOps pull request.

## Promote

`.github/workflows/promote.yaml` runs on push to `main`, `v*` tags, and `workflow_dispatch` with an environment input.

Steps: ruff, pytest, assume AWS role, ECR login, build and push `linux/arm64` tag `graph-<sha>`, resolve the digest, scan gate, open GitOps PR.

Scan gate reads `imageScanFindings.findingSeverityCounts`. CRITICAL or HIGH fails the job. A missing scan result is treated as zero counts.

Promote env: `GITOPS_TOKEN`, `GITOPS_REPOSITORY`, `CLIENT_ID`, `ENVIRONMENT_ID`, `AWS_ROLE_ARN`, `AWS_REGION`, `ECR_REPOSITORY`.

The script clones the GitOps repository, creates branch `promote-graph-<digest prefix>`, commits `Promote graph <digest> for <client>-<environment>`, pushes, and opens a PR against `main`. If the pin produces no diff, it prints `no gitops changes` and exits.

## Workflow permissions

Release and promote request `id-token: write` for AWS OIDC. Promote also requests `pull-requests: write`. CI uses default contents read.
