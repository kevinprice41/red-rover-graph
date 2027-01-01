# Red Rover graph

Semantic knowledge engine for a Red Rover environment. Documents on the lake are the authority. The projector writes the asserted graph. The semantic runtime writes findings. The gateway is the read path. The published generation is also the registry of components, agents, skills, and solutions.

## Start here

| If you need to… | Open |
| --- | --- |
| Understand the current engine | [.docs/implementation/README.md](.docs/implementation/README.md) |
| Read the HTTP contract | [.docs/implementation/http.md](.docs/implementation/http.md) |
| Run the engine locally | [.docs/implementation/local.md](.docs/implementation/local.md) |
| Build and deploy on the local cluster | `./scripts/local-build.sh` |
| Build, promote, or inspect cluster profiles | [.docs/implementation/deploy.md](.docs/implementation/deploy.md) |

## What lives here

| Path | Contents |
| --- | --- |
| [`.docs/`](.docs/) | Current-state implementation documentation |
| [`src/redrover_graph/`](src/redrover_graph/) | Projector, runtime, and gateway |
| [`examples/`](examples/) | Store-pickup corpus used by the tests, including the seeded factory ontology |
| [`docker/`](docker/) | One `linux/arm64` image for all three processes |
| [`.github/workflows/`](.github/workflows/) | CI, release, and GitOps promotion |

Cluster manifests, ClickHouse migrations, and network policy live in `red-rover-gitops`. Buckets, the change queue, and Pod Identity live in `red-rover-platform`.

## Processes

| Process | Command | Writes |
| --- | --- | --- |
| Projector | `python -m redrover_graph projector` | `loom` and `current.json` |
| Semantic runtime | `python -m redrover_graph runtime` | `knowledge` |
| Semantic gateway | `python -m redrover_graph gateway` | Nothing in the graph |

The cluster service is `semantic-gateway.foundations.svc:8080`. There is no public ingress.

## Local

```sh
python -m venv .venv
.venv/bin/pip install -e ".[dev]"
.venv/bin/pytest -q
LAKE_ROOT=examples .venv/bin/python -m redrover_graph project
```

To build the image and deploy it on the local Rancher Desktop cluster:

```sh
./scripts/local-build.sh
```

## Deploy

Push to `main` or run **promote** in GitHub Actions. The workflow publishes a `linux/arm64` image to the tenant platform ECR repository and opens a GitOps pull request. Flux applies namespace `knowledge`. See [`.docs/implementation/deploy.md`](.docs/implementation/deploy.md).
