# Architecture

The engine maintains one knowledge environment with an opinionated foundation and four dynamic views. Foundation is what the factory release says is true for every client, and what this environment installed. World is client and industry knowledge. Product is intended behavior. Design is how that behavior is realized. Runtime is what the product recorded and what the cluster observed.

All views use the hub’s identity, classes, and predicates. This document is the contract for the processes that project, check, and serve that edge.

## 1. Authority

| Store | Holds | Written by | A reader treats it as |
| --- | --- | --- | --- |
| Document lake | Hub files, generations, `current.json` | Platform publisher, product document service, projector | The bytes a generation cited |
| ClickHouse `loom` | Records, asserted edges, prose chunks, code-index registrations | Projector | The asserted graph for a generation |
| ClickHouse `knowledge` | Observations, SHACL reports, inferred triples, findings | Semantic runtime | A conclusion about a generation, with evidence |
| ClickHouse `product`, `telemetry`, `audit` | Product measures, sampled signals, decision logs | Domain services and the collector | Evidence a finding may cite |

An asserted edge exists because a hub document says so. The projector is the only writer of those edges. An agent that wants a new `specifies` link writes the flow document. The queue projects it.

A derived triple exists because the runtime inferred it or reconciled it. It is stored in `knowledge`. It is not written back into Markdown.

## 2. Foundation and views

| View | Classes | Corpus |
| --- | --- | --- |
| Foundation | `Decision`, `Capability`, `Workflow`, foundation `Component`, foundation `Agent`, foundation `Skill`, foundation `Tool`, and the ontology files | `documentation/foundation/{factoryRelease}/` and `documentation/foundation/platform/{platformRevision}/` |
| World | `Client`, `Industry`, `Policy`, `Organization`, `Group`, `User`, `Role`, `Permission` | `documentation/products/{productId}/clients`, `industries`, `policies`, `organizations`, `groups`, `users`, `roles`, and `permissions` |
| Product | `Product`, `Feature`, `Objective`, `Journey`, `Interaction`, `Preference`, `Outcome`, `DiscoveryRun`, `SourceEvidence`, `Requirement`, `DesignFlow` | `documentation/products/{productId}/` |
| Design | `Component`, `Decision`, `Specification`, `Interface`, `DomainOperation`, `Service`, `BuildTask`, product registry classes | `documentation/products/{productId}/` |
| Runtime | `Implementation`, `Verification`, `Change`, `Release`, `Observation` | The same product prefix |
| Runtime, observed | Workload, ingress, and audit-decision observations | ClickHouse `knowledge.observations` |

A rule that ships to every client is a foundation `Decision`. A rule that is true because this environment installed a solution is a `Capability` in the platform revision. A rule that is true because of the client or the industry is a `Policy`. A rule that is true for one product’s design is a product `Decision`. The same corpora publish the registry in [registry.md](registry.md).

Ontology composition loads the factory release, then the pinned industry ontology, then the pinned client ontology, then the product objects. [ontology.md](ontology.md) is that path.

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
| Persistence | ClickHouse remains the system of record. The runtime hydrates a scratch graph for one job |
| Policy enforcement | ODRL represents an obligation. Cedar enforces a request |
| Models | The engine does not call a foundation model to assert an edge |

## 5. Tenancy

One environment has one ClickHouse installation. Namespaces follow the hub:

| Namespace | Named graphs |
| --- | --- |
| `foundation-{factoryRelease}` | `foundation:{factoryRelease}` |
| `platform-{platformRevision}` | `foundation:{platformRevision}` |
| `product-{productId}` | `world:{productId}:{generation}`, `product:{productId}:{generation}`, `design:{productId}:{generation}`, and `runtime:{productId}:{generation}` |

A gateway call names one product and one generation. A query cannot name another product’s namespace.

## 6. First install

The review profile recomputes the derived set for a whole published generation. Hydration loads one product generation, the foundation documents that generation’s edges name, and the latest observations for those subjects. The bound is `HYDRATION_MAX_TRIPLES`. A job that would exceed it fails, leaves the previous derived set in place, and records the failure.

The projector’s hold on `reference.foundation` and `conformance.*` stays the publication gate. The runtime does not move `current.json`.

## 7. Where it runs

Namespace `knowledge` is restricted. See [deploy.md](deploy.md) and [namespace.svg](visuals/namespace.svg).
