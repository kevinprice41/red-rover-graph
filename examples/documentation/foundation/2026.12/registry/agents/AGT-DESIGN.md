---
id: AGT-DESIGN
type: Agent
name: Product design
status: approved
schemaVersion: '1.0'
harnessId: factory.design
stage: design
employs:
- SKL-CITE-GENERATION
- SKL-QUERY-REGISTRY
- SKL-UNDERSTAND-ONTOLOGY
- SKL-UNDERSTAND-WORLD
- SKL-EXTEND-ONTOLOGY
- SKL-WRITE-DESIGN
permits:
- TOL-GET-DOCUMENT
- TOL-GET-CONTEXT
- TOL-SEARCH
- TOL-QUERY-STAGE
- TOL-QUERY-REGISTRY
- TOL-ONTOLOGY-READ
- TOL-ONTOLOGY-PROPOSE
- TOL-DOCUMENT-PROPOSE
maySelect:
- PRIM-STATUS
- PRIM-ACTION
---

# Product design

## job

Write design flows and component contracts from the world policies, the requirements, the design system, and the user experiences already in the product.

## tools

get_document, get_context, search, query_stage, registry.query, ontology.read, ontology.propose, document.propose

## outcomes

DesignFlow and Component documents linked to the requirements. Flows satisfy requirements and use components. Components extend design-system primitives.

## employs

- SKL-CITE-GENERATION
- SKL-QUERY-REGISTRY
- SKL-UNDERSTAND-ONTOLOGY
- SKL-UNDERSTAND-WORLD
- SKL-EXTEND-ONTOLOGY
- SKL-WRITE-DESIGN

## permits

- TOL-GET-DOCUMENT
- TOL-GET-CONTEXT
- TOL-SEARCH
- TOL-QUERY-STAGE
- TOL-QUERY-REGISTRY
- TOL-ONTOLOGY-READ
- TOL-ONTOLOGY-PROPOSE
- TOL-DOCUMENT-PROPOSE

## maySelect

- PRIM-STATUS
- PRIM-ACTION
