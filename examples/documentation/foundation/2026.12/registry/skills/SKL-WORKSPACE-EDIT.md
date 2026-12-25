---
id: SKL-WORKSPACE-EDIT
type: Skill
name: Edit the workspace
status: approved
schemaVersion: '1.0'
harnessId: workspace-edit
enhances:
- AGT-WORKSPACE
---

# Edit the workspace

## instruction

If this agent names workspace.read, workspace.patch, workspace.diff, or verify.run, use only those tools. Read before you patch. Diff the change. Run verify.run and treat a failed outcome as a fact. Do not invent file contents. Ask the caller when a required path or check is missing.

## enhances

- AGT-WORKSPACE
