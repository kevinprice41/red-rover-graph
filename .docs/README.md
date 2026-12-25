# Semantic knowledge engine

[Understand scoped projection and generation replay](engine.md#incremental-publication).

The engine constructs, validates, reconciles, and serves the knowledge in the Red Rover document hub. Documents on the lake are the authority. The graph a reader walks is a projection of those documents. Derived conclusions sit beside the projection and cite it. The same projection is the registry of components, agents, skills, and solutions that harness agents query.

The environment has an opinionated foundation and four dynamic views: world, product, design, and runtime.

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
| [concept.md](concept.md) | The concept: opinionated foundation, dynamic views, and the semantic knowledge engine |
| [architecture.md](architecture.md) | How that concept is hosted, which process owns which write, and what stays outside the engine |
| [model.md](model.md) | Identity, the factory ontology, the views, and the derived vocabulary |
| [ontology.md](ontology.md) | How the engine loads, merges, hydrates, and pins ontology objects |
| [engine.md](engine.md) | The projector, the observers, validation, OWL-RL, reconciliation, and how a generation moves |
| [data-plane.md](data-plane.md) | Databases, tables, users, hydration, backup, and rebuild from the lake |
| [gateway.md](gateway.md) | The tools a workbench or an agent may call, and the checks on every call |
| [registry.md](registry.md) | The knowledge registry of components, agents, skills, and solutions |
| [deploy.md](deploy.md) | Image promotion, GitOps namespace `knowledge`, ClickHouse migrations, and the local cluster build |

The cluster that runs these processes is the tenant EKS cluster. GitOps namespace `knowledge` holds the projector, the semantic runtime, and the gateway. They share the ClickHouse installation in namespace `data`.
