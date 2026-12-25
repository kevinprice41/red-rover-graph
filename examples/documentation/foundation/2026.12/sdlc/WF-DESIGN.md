---
id: WF-DESIGN
type: Workflow
name: Product design workflow
status: approved
schemaVersion: '1.0'
stage: design
---

# Product design workflow

## entry

Start when approved requirements need a flow and component contracts. The run reads the requirements, existing flows, product components, and the design-system primitives.

## skills

The agent writes a DesignFlow that specifies the requirements and uses components, and a Component that extends a primitive. The documents name the experience and the states. It does not write a graph edge.

## tools

Graph reads, document reads, registry query dialed to design, and the document store for the product prefix.

## note

This workflow files documents in product-design and components. The factory file names the stage only.
