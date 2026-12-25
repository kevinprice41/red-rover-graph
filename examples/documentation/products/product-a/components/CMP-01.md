---
id: CMP-01
type: Component
name: Record card
status: approved
schemaVersion: '1.0'
harnessId: CMP-01
extends:
- foundation:PRIM-STATUS
realizes:
- FEAT-01
- SPEC-01
---

# Record card

## experience

The card is the records-screen component FLOW-01 mounts. It extends the status primitive and keeps active, expired, and denied on one surface.

## states

| state | eligibility | renders |
| --- | --- | --- |
| active | signed-in owner of an active record | status, saved-step summary, and Continue |
| expired | signed-in owner of an expired record | expiry message and no continue action |
| denied | any caller who is not the owner | generic unavailable and no record fields |

## extends

- [PRIM-STATUS · Status](foundation:PRIM-STATUS)

## realizes

- [SPEC-01](../specifications/SPEC-01.md)
- [FEAT-01](../features/FEAT-01.md)
