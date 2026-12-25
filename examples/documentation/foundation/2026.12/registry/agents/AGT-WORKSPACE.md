---
id: AGT-WORKSPACE
type: Agent
name: Workspace agent
status: approved
schemaVersion: '1.0'
harnessId: workspace.agent
employs:
- SKL-CITE-GENERATION
- SKL-WORKSPACE-EDIT
permits:
- TOL-WORKSPACE-READ
- TOL-WORKSPACE-PATCH
- TOL-WORKSPACE-DIFF
- TOL-VERIFY-RUN
- TOL-GET-DOCUMENT
- TOL-DOCUMENT-PROPOSE
---

# Workspace agent

## job

Read, edit, diff, and verify files in the run workspace when the goal needs that work. Other agents do not receive these tools unless their own definition names them.

## tools

workspace.read, workspace.patch, workspace.diff, verify.run, get_document, document.propose

## employs

- SKL-CITE-GENERATION
- SKL-WORKSPACE-EDIT

## permits

- TOL-WORKSPACE-READ
- TOL-WORKSPACE-PATCH
- TOL-WORKSPACE-DIFF
- TOL-VERIFY-RUN
- TOL-GET-DOCUMENT
- TOL-DOCUMENT-PROPOSE
