---
id: SKL-QUERY-REGISTRY
type: Skill
name: Query registry
status: approved
schemaVersion: '1.0'
harnessId: query-registry
enhances:
- AGT-RESEARCH
- WF-CANCEL
references:
- SKL-CITE-GENERATION
---

# Query registry

## instruction

Before selecting a component, agent, skill, or solution, call query_registry on the semantic gateway in the run's scope. A platform query returns factory and installed entries. A product query also returns that product's solution entries. Use the hub id. Pin the executable harness capability separately.

## enhances

- [AGT-RESEARCH · Research agent](../agents/AGT-RESEARCH.md)
- [WF-CANCEL · Cancel a hold](../../sdlc/WF-CANCEL.md)

## references

- [SKL-CITE-GENERATION · Cite generation](SKL-CITE-GENERATION.md)
