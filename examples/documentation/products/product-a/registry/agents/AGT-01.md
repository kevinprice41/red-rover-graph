---
id: AGT-01
type: Agent
name: Product assistant
status: approved
schemaVersion: '1.0'
harnessId: product.assistant
employs:
- foundation:SKL-CITE-GENERATION
- foundation:SKL-QUERY-REGISTRY
- SKL-01
permits:
- TOL-01
- foundation:TOL-GET-CONTEXT
- foundation:TOL-QUERY-REGISTRY
- foundation:TOL-BEDROCK-INVOKE
maySelect:
- CMP-01
---

# Product assistant

## job

Say where the caller left off, under ownership rules, and select CMP-01.

## tools

record.read, get_context, registry.query

## employs

- foundation:SKL-CITE-GENERATION
- foundation:SKL-QUERY-REGISTRY
- SKL-01

## permits

- TOL-01
- foundation:TOL-GET-CONTEXT
- foundation:TOL-QUERY-REGISTRY
- foundation:TOL-BEDROCK-INVOKE

## maySelect

- CMP-01
