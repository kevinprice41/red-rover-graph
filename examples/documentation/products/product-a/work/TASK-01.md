---
id: TASK-01
type: BuildTask
name: Implement open record
status: approved
schemaVersion: '1.0'
implements:
- SPEC-01
---

# Implement open record

## doneWhen

`openRecord` restores an active record for its owner, returns expiry without fields, and returns unavailable for any other caller. TEST-01 covers REQ-01.AC-1 against that handler.

## order

This is the first build task for the product API. There is no earlier task in this product seed.

## implements

- [SPEC-01 · Product API](../specifications/SPEC-01.md)
