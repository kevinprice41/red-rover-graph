---
id: WFL-COVERAGE-PLAN
type: RegistryWorkflow
name: Factory coverage plan
status: approved
schemaVersion: '1.0'
harnessId: factory.coverage-plan
employs:
- SKL-CITE-GENERATION
- SKL-QUERY-REGISTRY
permits:
- TOL-QUERY-REGISTRY
---

# Factory coverage plan

## steps

Read coverage and validation, query the registry, then cite the hub ids the next factory step must repair.

## employs

- SKL-CITE-GENERATION
- SKL-QUERY-REGISTRY

## permits

- TOL-QUERY-REGISTRY
