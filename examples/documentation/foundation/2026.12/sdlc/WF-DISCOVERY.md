---
id: WF-DISCOVERY
type: Workflow
name: Discovery and requirements workflow
status: approved
schemaVersion: '1.0'
stage: discovery
---

# Discovery and requirements workflow

## entry

Start when a product question, a production signal, a refactor, or an industry gap needs evidence and approved requirements. The run reads existing discovery, evidence, requirements, and signals before anyone writes.

## skills

The agent searches the graph and the documents, researches public sources, evaluates the codebase when the goal is a refactor, and interviews the caller. It proposes DiscoveryRun, SourceEvidence, and Requirement documents. It does not write a graph edge.

## tools

Graph reads, document reads, web search and fetch, codebase evaluation, caller interview, registry query dialed to discovery, and the document store for the product prefix.

## note

This workflow files documents in discovery, evidence, and requirements. The factory file names the stage only, so the same bytes ship to every client.
