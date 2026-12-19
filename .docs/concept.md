# Semantic knowledge engine

**Concept note.** The documents in this directory are the ones to build. Where this note and a later document disagree, the later document wins.

## 1. What the engine is

The engine is a lightweight, ontology-driven platform that constructs, maintains, and reasons over evolving knowledge.

It combines open semantic-web standards with ClickHouse as the persistence layer. It does not introduce a second graph database. An embedded semantic runtime hydrates a subgraph, validates it, infers what the ontology allows, and writes the conclusions back to ClickHouse.

The platform keeps three views of one environment:

| View | Question it answers |
| --- | --- |
| World | What is true for every client, and what this environment installed |
| Design | What this product says should exist |
| Runtime | What the product recorded, and what the cluster observed |

![Three views](visuals/three-views.svg)

## 2. Objectives

- Keep a standards-based semantic foundation.
- Share one ontology across the three views.
- Construct knowledge continuously from documents.
- Validate and reason deterministically.
- Reconcile intended behavior against observed reality.
- Persist temporal history.
- Retrieve by graph walk, lexical search, and SPARQL.
- Stay independent of a specific model or agent framework.
- Keep the operational surface small.

## 3. Conceptual architecture

```mermaid
flowchart TB
  callers["Agents, applications, workbenches"]
  gateway["Semantic gateway<br/>MCP · REST · SPARQL · JSON-LD"]
  subgraph views["Semantic layer"]
    ont["Shared ontology"]
    world["World view"]
    design["Design view"]
    runtime["Runtime view"]
  end
  subgraph engine["Knowledge engine"]
    construct["Construction"]
    validate["Validation and reasoning"]
    reconcile["Reconciliation"]
    retrieve["Retrieval"]
  end
  ch["ClickHouse"]
  lake["Document lake"]

  callers --> gateway --> views --> engine --> ch
  lake --> engine
```

## 4. Semantic layer

All three views use the hub’s identity, classes, and predicates. RDF named graphs separate the views. Cross-view edges stay on the product document that wrote them.

World examples: platform decisions, stack contracts, workflows, primitives.

Design examples: requirements, flows, specifications, architecture decisions.

Runtime examples: code symbols, tests, releases, cluster observations.

## 5. Dynamic knowledge engine

| Job | What it does |
| --- | --- |
| Construction | Parse the address, envelope, and registered sections. Leave prose extraction off. |
| Validation | Projector gates publication. Runtime SHACL reports on the published generation. |
| Reasoning | OWL-RL classification. Inverses and `dependsOn` closure stay read-time walks. |
| Reconciliation | Compare the three views. Write findings. Do not rewrite Markdown. |
| Evolution | New generation keys. Previous generation stays readable. |
| Retrieval | Typed walks, coverage SQL, SPARQL on a hydrated generation. |

## 6. Embedded runtime

| Technology | Responsibility |
| --- | --- |
| RDFLib / SPARQL | Embedded graph for one job |
| pySHACL | Shape validation |
| OWL-RL | Rule-based inference |

The first install uses RDFLib as the embedded store. The job still hydrates from ClickHouse, runs the same stages, and deletes the scratch graph. ClickHouse remains the system of record.

## 7. Data plane

ClickHouse holds asserted edges, observations, inferred triples, findings, and validation reports. Document bytes stay in the versioned buckets.

## 8. Gateway

Workbenches and agents call the gateway. The gateway does not write an edge, a document, or a finding.

## 9. Standards

RDF, OWL, RDFS, SHACL, ODRL, PROV-O, SKOS, SPARQL, JSON-LD, OWL-Time.

## 10. Worked discrepancy

| View | Assertion |
| --- | --- |
| World | All public APIs must require authentication. |
| Design | SPEC-02 names OAuth. |
| Runtime | The listener is observed unauthenticated. |
| Derived | SPEC-02 violates ADR-PUBLIC-API. |

![Reconciliation](visuals/reconciliation.svg)

## 11. Principles

Ontology-first. Standards-based. Dynamic. Unified persistence. Lightweight infrastructure. Explainable knowledge. Agent independence. Governed access.

## 12. Boundaries

The engine does not call a foundation model to assert an edge. ODRL represents an obligation. Cedar in the domain service enforces a request. The reconciler evaluates the closed shapes that correspond to those obligations.
