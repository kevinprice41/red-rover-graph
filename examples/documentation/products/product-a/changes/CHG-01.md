---
id: CHG-01
type: Change
name: Open handler ownership check
status: approved
schemaVersion: '1.0'
guidedBy:
- ADR-01
shipsIn:
- REL-01
---

# Open handler ownership check

## revision

abc1234

## summary

Add the openRecord handler that checks the caller against the record owner and restores an active record at the last saved step.

## guidedBy

- [ADR-01 · Record ownership](../architecture/ADR-01.md)

## shipsIn

- [REL-01 · Product A 1.0](../releases/REL-01.md)
