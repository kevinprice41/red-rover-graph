# Knowledge model

The model is the document hub’s model, rendered so a semantic runtime can validate it and so a reader can separate what was written from what was concluded.

## 1. Identity

The identifier the graph stores is the hub id.

```text
doc:{corpus}:{scope}:{localId}
doc:foundation:2026.12:ADR-OWNERSHIP
doc:product:store-pickup:REQ-02
doc:product:store-pickup:REQ-02.AC-1
```

Authors write the short form. The projector expands it. JSON-LD `@id` is the same string. SPARQL uses it as a URN:

```text
urn:red-rover:doc:product:store-pickup:REQ-02
```

A child id (`REQ-02.AC-1`) has no file. Its fields are the parent table row. Display names live on the record. They are not entity keys.

## 2. Ontology source

| File | Role |
| --- | --- |
| [ontology/types.yaml](../ontology/types.yaml) | Classes, required headings, table columns, envelope keys |
| [ontology/relations.yaml](../ontology/relations.yaml) | Predicates, domain, range, transitivity |
| [ontology/vocabulary.ttl](../ontology/vocabulary.ttl) | RDFS and OWL rendering |
| [ontology/shapes.ttl](../ontology/shapes.ttl) | SHACL shapes |
| [ontology/policy.ttl](../ontology/policy.ttl) | ODRL rendering of platform obligations |

`types.yaml` and `relations.yaml` are the contract. A verb outside that set is refused while the file is being read.

## 3. Classes and views

![Three views](visuals/three-views.svg)

| Class | Collection | View |
| --- | --- | --- |
| PlatformDecision | `decisions` | World |
| StackContract | `stack`, and `contracts` on a platform revision | World |
| Workflow | `sdlc` | World |
| Primitive | `design-system` | World |
| Product | `product.md` | Design / world pin |
| Requirement | `requirements` | Design |
| DesignFlow | `product-design` | Design |
| Specification | `specifications` | Design |
| ArchitectureDecision | `architecture` | Design |
| CodeSymbol | `code-symbols` | Runtime |
| TestEvidence | `tests` | Runtime |

`product.md` pins `factoryRelease` and `platformRevision`. Every other product document is `partOf` that product because of its path.

## 4. Predicates

Asserted predicates are the closed list in `relations.yaml`. The projector rejects any other predicate in a document.

`dependsOn` is the one transitive predicate. Other predicates are one hop. A reader composes them (`implementsSpec`, then `realizes`, then `satisfies`).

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
| `world:{factoryRelease}` | Foundation documents and the ontology |
| `world:platform:{platformRevision}` | Installed contracts |
| `design:{productId}:{generation}` | Design-class documents |
| `runtime:{productId}:{generation}` | Runtime-class documents |
| `observed:{environmentId}` | Cluster and audit observations |
| `derived:{productId}:{generation}` | Inferred and reconciliation triples |

## 6. Asserted, observed, and derived

| Kind | Example | Durable form |
| --- | --- | --- |
| Asserted | `FLOW-02 satisfies REQ-02` | One edge row per predicate |
| Structural | `REQ-02 partOf store-pickup` | Same edge shape, `origin: structural` |
| Observed | Ingress has no authentication annotation | `knowledge.observations` |
| Derived | SPEC-02 violates ADR-PUBLIC-API | `knowledge.assertions` plus a finding |

## 7. Time

A generation is an immutable set of object version ids. Asserted rows are keyed by generation, so generation 1 stays readable while generation 2 is built.

![Generation pointer](visuals/generation.svg)

## 8. Policy shapes

| Shape | Decision it cites | Fails when |
| --- | --- | --- |
| `public-api-authentication` | `ADR-PUBLIC-API` | A specification has an observed listener with no authentication |
| `ownership-archetype` | `ADR-OWNERSHIP` | A product decision’s archetype is absent from the decision’s table |
| `installed-contract` | the platform revision manifest | `runsOn` names a contract the revision did not write |
| `acceptance-verified` | the requirement’s status | An approved acceptance row has no `verifies` edge |
| `digest-matches` | the code-symbol record | `sourceSha256` differs from the blob at `revision` |

`public-api-authentication` and `acceptance-verified` are reconciliation findings. They do not hold the pointer.
