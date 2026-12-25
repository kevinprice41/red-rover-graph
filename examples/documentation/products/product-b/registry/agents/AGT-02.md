---
id: AGT-02
type: Agent
name: Product analyst
status: approved
schemaVersion: '1.0'
harnessId: product.analyst
employs:
- foundation:SKL-CITE-GENERATION
- foundation:SKL-QUERY-REGISTRY
maySelect:
- CMP-02
permits:
- foundation:TOL-QUERY-REGISTRY
---

# Product analyst

## job

Explain a record or availability gap and select the record card.

## tools

item.read, inventory.read, registry.query, get_context

## employs

- foundation:SKL-CITE-GENERATION
- foundation:SKL-QUERY-REGISTRY

## maySelect

- CMP-02
