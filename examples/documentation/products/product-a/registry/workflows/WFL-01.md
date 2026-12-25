---
id: WFL-01
type: RegistryWorkflow
name: Product review
status: approved
schemaVersion: '1.0'
harnessId: product.review
employs:
- foundation:SKL-CITE-GENERATION
- SKL-01
- foundation:SKL-QUERY-REGISTRY
permits:
- TOL-01
- foundation:TOL-GET-CONTEXT
- foundation:TOL-QUERY-REGISTRY
---

# Product review

## steps

Load the record, read context, query the registry, decide, then select CMP-01.

## employs

- foundation:SKL-CITE-GENERATION
- SKL-01
- foundation:SKL-QUERY-REGISTRY

## permits

- TOL-01
- foundation:TOL-GET-CONTEXT
- foundation:TOL-QUERY-REGISTRY
