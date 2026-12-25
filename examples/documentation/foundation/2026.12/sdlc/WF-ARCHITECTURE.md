---
id: WF-ARCHITECTURE
type: Workflow
name: Product architecture workflow
status: approved
schemaVersion: '1.0'
stage: architecture
---

# Product architecture workflow

## entry

Start when approved flows need a technical design. The run reads the flows, requirements, existing decisions, specifications, domain operations, services, and the pinned stack and platform decisions.

## skills

The agent writes an Decision that conforms to the foundation decisions, then the Specification, DomainOperation, and Service that decision guides. The documents name stack, interfaces, and data. It does not write a graph edge.

## tools

Graph reads, document reads, coverage, validation, registry query dialed to architecture, and the document store for the product prefix.

## note

This workflow files documents in architecture, specifications, domain, and services. The factory file names the stage only.
