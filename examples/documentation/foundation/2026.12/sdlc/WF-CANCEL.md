---
id: WF-CANCEL
type: Workflow
name: Cancel a hold
status: approved
schemaVersion: '1.0'
employs:
- SKL-CITE-GENERATION
- SKL-QUERY-REGISTRY
---

# Cancel a hold

## entry

The shopper asks to cancel an active hold.

## skills

cite-generation, query-registry

## tools

get_context, query_registry, coverage

## employs

- [SKL-CITE-GENERATION · Cite generation](../skills/SKL-CITE-GENERATION.md)
- [SKL-QUERY-REGISTRY · Query registry](../skills/SKL-QUERY-REGISTRY.md)
