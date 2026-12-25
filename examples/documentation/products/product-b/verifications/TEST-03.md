---
id: TEST-03
type: Verification
name: Expired record releases once
status: approved
schemaVersion: '1.0'
verifies:
- REQ-03.AC-1
---

# Expired record releases once

## procedure

Wait until the record deadline, then check the record as another caller.

## result

The record is available and the original owner sees the expired state.
