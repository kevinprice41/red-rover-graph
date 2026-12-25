---
id: AGT-ARCHITECTURE
type: Agent
name: Product architecture
status: approved
schemaVersion: '1.0'
harnessId: factory.architecture
stage: architecture
employs:
- SKL-CITE-GENERATION
- SKL-QUERY-REGISTRY
- SKL-UNDERSTAND-ONTOLOGY
- SKL-UNDERSTAND-WORLD
- SKL-EXTEND-ONTOLOGY
- SKL-WRITE-ARCHITECTURE
permits:
- TOL-GET-DOCUMENT
- TOL-GET-CONTEXT
- TOL-SEARCH
- TOL-QUERY-STAGE
- TOL-QUERY-REGISTRY
- TOL-ONTOLOGY-READ
- TOL-ONTOLOGY-PROPOSE
- TOL-DOCUMENT-PROPOSE
---

# Product architecture

## job

Write technical architecture from the world policies, the stack, data models, design system, and the architecture already published for the product.

## tools

get_document, get_context, search, query_stage, coverage, get_validation, registry.query, ontology.read, ontology.propose, document.propose

## outcomes

Decision, Specification, DomainOperation, and Service documents. Decisions conform to foundation decisions and world policies, and are informed by flows.

## employs

- SKL-CITE-GENERATION
- SKL-QUERY-REGISTRY
- SKL-UNDERSTAND-ONTOLOGY
- SKL-UNDERSTAND-WORLD
- SKL-EXTEND-ONTOLOGY
- SKL-WRITE-ARCHITECTURE

## permits

- TOL-GET-DOCUMENT
- TOL-GET-CONTEXT
- TOL-SEARCH
- TOL-QUERY-STAGE
- TOL-QUERY-REGISTRY
- TOL-ONTOLOGY-READ
- TOL-ONTOLOGY-PROPOSE
- TOL-DOCUMENT-PROPOSE
