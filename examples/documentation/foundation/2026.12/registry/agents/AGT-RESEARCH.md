---
id: AGT-RESEARCH
type: Agent
name: Research agent
status: approved
schemaVersion: '1.0'
harnessId: research.agent
stage: discovery
employs:
- SKL-CITE-GENERATION
- SKL-QUERY-REGISTRY
maySelect:
- PRIM-STATUS
---

# Research agent

## job

Cite sources for a discovery question and name the registry entries the next step may use.

## tools

get_context, query_registry, document.propose

## employs

- [SKL-CITE-GENERATION · Cite generation](../skills/SKL-CITE-GENERATION.md)
- [SKL-QUERY-REGISTRY · Query registry](../skills/SKL-QUERY-REGISTRY.md)

## maySelect

- [PRIM-STATUS · Status primitive](../../design-system/PRIM-STATUS.md)
