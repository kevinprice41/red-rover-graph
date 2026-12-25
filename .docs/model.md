# Knowledge model

The model is the document hub’s model, rendered so a semantic runtime can validate it and so a reader can separate what was written from what was concluded.

## 1. Identity

The identifier the graph stores is the hub id.

```text
doc:{corpus}:{scope}:{localId}
doc:foundation:2026.12:ADR-OWNERSHIP
doc:product:{productId}:REQ-01
doc:product:{productId}:REQ-01.AC-1
```

Authors write the short form. The projector expands it. JSON-LD `@id` is the same string. SPARQL uses it as a URN:

```text
urn:red-rover:doc:product:{productId}:REQ-01
```

A child id (`REQ-01.AC-1`) has no file. Its fields are the parent table row. Display names live on the record. They are not entity keys.

## 2. Ontology source

The foundation ontology lives on the hub lake with the factory release. The graph loads it from `documentation/foundation/{factoryRelease}/ontology/`. Industry and client ontologies load from `documentation/industries/{industryId}/ontology/` and `documentation/clients/{clientId}/ontology/` when `product.md` pins those ids. Product objects load from `documentation/products/{productId}/ontology/`.

| File | Role |
| --- | --- |
| `manifest.yaml` | Factory release and foundation ontology version |
| `types.yaml` | Classes, required headings, table columns, envelope keys |
| `relations.yaml` | Predicates, domain, range, transitivity |
| `vocabulary.ttl` | RDFS and OWL rendering |
| `shapes.ttl` | SHACL shapes |
| `policy.ttl` | ODRL rendering of platform obligations |
| `objects/{kind}/{name}.yaml` | Versioned foundation ontology objects |

`types.yaml` and `relations.yaml` are the foundation contract. Those names are immutable. Foundation objects in a factory release are version 1. A later factory release is a new `{factoryRelease}` prefix with its own ontology version. A product pins that release in `product.md`.

A product, client, or industry may add versioned objects. An object version pins the versions of the objects it cites. A later layer cannot redefine, rename, or delete an earlier name. The projector merges the resolved object versions and pins them in the generation manifest. [ontology.md](ontology.md) is the load, merge, hydrate, and pin path.

## 3. Classes and views

| Class | Collection | View |
| --- | --- | --- |
| Decision | `decisions`, and product `architecture` | Foundation, or design when the document is in a product |
| Capability | `stack`, and `contracts` on a platform revision | Foundation |
| Workflow | `sdlc` | Foundation |
| Component | `design-system`, `components`, `registry/components` | Foundation, or design when the document is in a product |
| Skill | `registry/skills` | Foundation, or design when the document is in a product |
| Agent | `registry/agents` | Foundation, or design when the document is in a product |
| Tool | `registry/tools` | Foundation, or design when the document is in a product |
| Script | `registry/scripts` | Foundation, or design when the document is in a product |
| RegistryWorkflow | `registry/workflows` | Foundation, or design when the document is in a product |
| Client | `clients` | World |
| Industry | `industries` | World |
| Policy | `policies` | World |
| Organization | `organizations` | World |
| Group | `groups` | World |
| User | `users` | World |
| Role | `roles` | World |
| Permission | `permissions` | World |
| Product | `product.md` | Product |
| Feature | `features` | Product |
| Objective | `objectives` | Product |
| Journey | `journeys` | Product |
| Interaction | `interactions` | Product |
| Preference | `preferences` | Product |
| Outcome | `outcomes` | Product |
| Requirement | `requirements` | Product |
| DesignFlow | `product-design` | Product |
| Specification | `specifications` | Design |
| Interface | `interfaces` | Design |
| Implementation | `implementations` | Runtime |
| Verification | `verifications` | Runtime |
| Observation | `observations` | Runtime |

`product.md` pins `factoryRelease`, `platformRevision`, `clientId`, and `industryId`. Every other product document is `partOf` that product because of its path.

## 4. Predicates

Foundation asserted predicates are the closed list in `relations.yaml`. A later ontology layer may add predicates for that scope only. The projector rejects any other predicate in a document.

`dependsOn` is the one transitive predicate. Other predicates are one hop. A reader composes them (`implements`, then `realizes`, then `specifies`). Registry walks use `employs`, `enhances`, `maySelect`, `permits`, `extends`, and `uses`. See [registry.md](registry.md).

The concept chain is:

```text
Policy        constrains   Requirement
Specification specifies    Requirement
Component     realizes     Specification
User          belongsTo    Organization
User          assumes      Role
Role          grants       Permission
User          interactsWith Product
Product       provides     Feature
Feature       supports     Objective
Client        represents   Organization
Implementation implements  Component
Verification  verifies     Requirement
Decision      governs      Component
```

`constrainedBy` remains an authored inverse so a product document can still point at a foundation decision without writing a product id into the foundation corpus.

### Derived vocabulary

| Predicate | Meaning |
| --- | --- |
| `red-rover:violates` | The subject breaks the object rule |
| `red-rover:observedListener` | A workload or ingress was observed |
| `red-rover:observedDecision` | An audit decision was observed |
| `red-rover:classifiedAs` | An OWL-RL classification the document did not state |

## 5. Named graphs

| Named graph | Contents |
| --- | --- |
| `foundation:{factoryRelease}` | Foundation documents and the ontology |
| `foundation:{platformRevision}` | Installed capabilities |
| `world:{productId}:{generation}` | Client, industry, policy, organization, user, role, and permission documents |
| `product:{productId}:{generation}` | Product-view documents |
| `design:{productId}:{generation}` | Design-class documents |
| `runtime:{productId}:{generation}` | Runtime-class documents |
| `observed:{environmentId}` | Cluster and audit observations |
| `derived:{productId}:{generation}` | Inferred and reconciliation triples |

## 6. Asserted, observed, and derived

| Kind | Example | Durable form |
| --- | --- | --- |
| Asserted | `FLOW-01 specifies REQ-01` | One edge row per predicate |
| Structural | `REQ-01 partOf {productId}` | Same edge shape, `origin: structural` |
| Observed | Ingress has no authentication annotation | `knowledge.observations` |
| Derived | SPEC-01 violates ADR-PUBLIC-API | `knowledge.assertions` plus a finding |

## 7. Time

A generation is an immutable set of object version ids. Asserted rows are keyed by generation, so generation 1 stays readable while generation 2 is built.

## 8. Policy shapes

| Shape | Decision it cites | Fails when |
| --- | --- | --- |
| `public-api-authentication` | `ADR-PUBLIC-API` | A specification has an observed listener with no authentication |
| `ownership-archetype` | `ADR-OWNERSHIP` | A product decision’s archetype is absent from the decision’s table |
| `installed-contract` | the platform revision manifest | `usesTechnology` names a capability the revision did not write |
| `acceptance-verified` | the requirement’s status | An approved acceptance row has no `verifies` edge |
| `digest-matches` | the implementation record | `sourceSha256` differs from the blob at `revision` |

`public-api-authentication` and `acceptance-verified` are reconciliation findings. They do not hold the pointer.
