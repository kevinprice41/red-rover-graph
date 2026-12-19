# Semantic knowledge engine

The engine constructs, validates, reconciles, and serves the knowledge in the Red Rover document hub. Documents on the lake are the authority. The graph a reader walks is a projection of those documents. Derived conclusions sit beside the projection and cite it.

![Three views of one environment](visuals/three-views.svg)

```mermaid
flowchart LR
  hub["Document hub"] --> projector["Projector"]
  cluster["Cluster and audit evidence"] --> runtime["Semantic runtime"]
  projector --> loom["ClickHouse · loom"]
  runtime --> knowledge["ClickHouse · knowledge"]
  loom --> runtime
  loom --> gateway["Semantic gateway"]
  knowledge --> gateway
  readers["Workbenches and agents"] --> gateway
```

Read in this order:

| Document | What it settles |
| --- | --- |
| [concept.md](concept.md) | The concept: three views, a shared ontology, an embedded semantic runtime, ClickHouse as the store |
| [architecture.md](architecture.md) | How that concept is hosted, which process owns which write, and what stays outside the engine |
| [model.md](model.md) | Identity, the factory ontology, the three views, and the derived vocabulary |
| [engine.md](engine.md) | The projector, the observers, validation, OWL-RL, reconciliation, and how a generation moves |
| [data-plane.md](data-plane.md) | Databases, tables, users, hydration, backup, and rebuild from the lake |
| [gateway.md](gateway.md) | The tools a workbench or an agent may call, and the checks on every call |
| [deploy.md](deploy.md) | Image promotion, GitOps namespace `knowledge`, and ClickHouse migrations |

The cluster that runs these processes is the tenant EKS cluster. GitOps namespace `knowledge` holds the projector, the semantic runtime, and the gateway. They share the ClickHouse installation in namespace `data`.
