# Stages

`src/redrover_graph/stages.py` defines three SDLC stages used by `query_stage`, `search`, and registry stage filters.

| Stage | Name | Agent | Harness id | Workflow |
| --- | --- | --- | --- | --- |
| `discovery` | Product discovery and requirements | `AGT-DISCOVERY` | `factory.discovery` | `WFL-DISCOVERY` |
| `design` | Product design | `AGT-DESIGN` | `factory.design` | `WFL-DESIGN` |
| `architecture` | Product architecture | `AGT-ARCHITECTURE` | `factory.architecture` | `WFL-ARCHITECTURE` |

Unknown stage ids raise `ValueError` listing the three ids.

## Discovery

Reads: product, clients, industries, policies, discovery, evidence, requirements, observations, implementations.

Writes: clients, industries, policies, discovery, evidence, requirements.

Foundation collections: none.

Registry kinds: agent, skill, tool.

Predicates: operatesIn, holds, appliesTo, derivedFrom, constrains, informs.

## Design

Reads: product, clients, industries, policies, requirements, discovery, evidence, design-system, product-design, components, registry/components.

Writes: product-design, components.

Foundation collections: design-system.

Registry kinds: agent, skill, tool, component.

Predicates: specifies, uses, extends, realizes.

## Architecture

Reads: product, clients, industries, policies, requirements, product-design, components, architecture, specifications, interfaces, domain, services.

Writes: architecture, specifications, interfaces, domain, services.

Foundation collections: decisions, stack, contracts.

Registry kinds: agent, skill, tool, solution.

Predicates: informedBy, conformsTo, governs, constrains, constrainedBy, allocatedTo, usesTechnology, realizes, realizedBy, specifies.

## Collection resolve

`record_collection` asks `parse_key` first. A recognized lake key returns `Address.collection`. That maps `documentation/products/<product>/product.md` to `product`, a requirements page to `requirements`, and a product registry component to `registry/components`.

When `parse_key` returns no address, the helper keeps the earlier fallbacks: registry collections become `registry/<kind>`; otherwise the parent directory of a `.md` file. Client design-system pages such as `documentation/clients/CLI-01/design-system/DS-01.md` stay on that parent-directory fallback and resolve to `design-system`. When the key is missing, local-id prefixes map to collections (`CLI-`, `IND-`, `WLD-`, `RUN-`, `SRC-`, `REQ-`, `FLOW-`, `CMP-`, `ADR-`, `SPEC-`, `OP-`, `SVC-`, `SYM-`, `SIG-`, `TEST-`, `IF-`, `PRIM-`, `STACK-`, `PLAT-`, `AGT-`, `SKL-`, `TOL-`, `WFL-`).

```mermaid
flowchart TB
  Record["published record"]
  Key["anchor.key"]
  Parse{"parse_key(key)"}
  Collection["Address.collection"]
  Fallback["registry, parent directory, local-id prefixes"]
  StageSet["stage read set"]

  Record --> Key --> Parse
  Parse -->|address| Collection
  Parse -->|none| Fallback
  Collection --> StageSet
  Fallback --> StageSet
```

`in_stage` is true when the collection is in the stage read set, including foundation collections, or when the record `stage` field equals the stage id.

`collections_for(stage, write=False)` returns reads plus foundation. `write=True` returns writes only.

The gateway stage tools use the read set. Discovery, Design, and Architecture all read `product`, so a published product root appears in those stage lists with collection `product`. This repository does not write documents.
