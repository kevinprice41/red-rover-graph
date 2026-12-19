# Architecture

The engine maintains three views of one environment. The World view is what the factory release says is true for every client. The Design view is what a product’s documents say should exist. The Runtime view is what the same product’s observation documents, and the cluster’s own evidence, say exists now.

All three use the hub’s identity, classes, and predicates. This document is the contract for the processes that project, check, and serve that edge.

![Processes](visuals/processes.svg)

## 1. Authority

| Store | Holds | Written by | A reader treats it as |
| --- | --- | --- | --- |
| Document lake | Hub files, generations, `current.json` | Platform publisher, product document service, projector | The bytes a generation cited |
| ClickHouse `loom` | Records, asserted edges, prose chunks, code-index registrations | Projector | The asserted graph for a generation |
| ClickHouse `knowledge` | Observations, SHACL reports, inferred triples, findings | Semantic runtime | A conclusion about a generation, with evidence |
| ClickHouse `product`, `telemetry`, `audit` | Product measures, sampled signals, decision logs | Domain services and the collector | Evidence a finding may cite |

An asserted edge exists because a hub document says so. The projector is the only writer of those edges. An agent that wants a new `satisfies` link writes the flow document. The queue projects it.

A derived triple exists because the runtime inferred it or reconciled it. It is stored in `knowledge`. It is not written back into Markdown.

## 2. Three views, one hub

![Three views](visuals/three-views.svg)

| View | Classes | Corpus |
| --- | --- | --- |
| World | `PlatformDecision`, `StackContract`, `Workflow`, `Primitive`, and the ontology files | `documentation/foundation/{factoryRelease}/` and `documentation/foundation/platform/{platformRevision}/` |
| Design | Product intention classes | `documentation/products/{productId}/` |
| Runtime | `CodeSymbol`, `TestEvidence`, `Change`, `Release`, `ProductionSignal` | The same product prefix |
| Runtime, observed | Workload, ingress, and audit-decision observations | ClickHouse `knowledge.observations` |

A rule that ships to every client is a `PlatformDecision`. A rule that is true because this environment installed a solution is a contract in the platform revision. A rule that is true for one product is an `ArchitectureDecision`.

## 3. Processes

| Process | Reads | Writes |
| --- | --- | --- |
| Projector | Foundation and product prefixes, the change queue | `loom`, `loom_telemetry`, `documentation/projections/` |
| Semantic runtime | `loom`, `audit`, `current.json`, Deployments, Services, and Ingresses in `apps` | `knowledge` |
| Semantic gateway | `loom`, `knowledge`, document bytes at the cited version, the caller’s token | Nothing in the graph |

The gateway is the only supported read path. It is cluster DNS only: `semantic-gateway.knowledge.svc:8080`.

The gateway is not on the request path of a domain API. A domain service authorizes with the policy engine it already uses. The engine explains a discrepancy. It does not allow or deny the request that produced an audit row.

## 4. Boundaries

| Boundary | What the platform does |
| --- | --- |
| Asserted edges | Only the projector writes them |
| Prose | Indexed for search. A chunk is not an edge |
| Inverses | Computed when a reader asks |
| Transitive closure | `dependsOn` is walked at read time |
| Derived triples | Stored in `knowledge` with provenance |
| Graph database | This install uses ClickHouse. It does not install a second graph store |
| Policy enforcement | ODRL represents an obligation. Cedar enforces a request |
| Models | The engine does not call a foundation model to assert an edge |

## 5. Tenancy

One environment has one ClickHouse installation. Namespaces follow the hub:

| Namespace | Named graphs |
| --- | --- |
| `foundation-{factoryRelease}` | `world:{factoryRelease}` |
| `platform-{platformRevision}` | `world:platform:{platformRevision}` |
| `product-{productId}` | `design:{productId}:{generation}` and `runtime:{productId}:{generation}` |

A gateway call names one product and one generation. A query cannot name another product’s namespace.

## 6. First install

The review profile recomputes the derived set for a whole published generation. Hydration loads one product generation, the foundation documents that generation’s edges name, and the latest observations for those subjects. The bound is `HYDRATION_MAX_TRIPLES`. A job that would exceed it fails, leaves the previous derived set in place, and records the failure.

The projector’s hold on `reference.foundation` and `conformance.*` stays the publication gate. The runtime does not move `current.json`.

## 7. Where it runs

Namespace `knowledge` is restricted. See [deploy.md](deploy.md) and [namespace.svg](visuals/namespace.svg).
