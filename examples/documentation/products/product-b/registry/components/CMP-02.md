---
id: CMP-02
type: Component
name: Record card
status: approved
schemaVersion: '1.0'
harnessId: CMP-02
extends:
- foundation:PRIM-STATUS
realizes:
- FEAT-02
- SPEC-02
---

# Record card

## states

| state | eligibility | renders |
| --- | --- | --- |
| held | owner | Cancel |
| cancelled | owner | Show cancelled |
| denied | other | Generic unavailable |

## extends

- foundation:PRIM-STATUS

## realizes

- [SPEC-02](../specifications/SPEC-02.md)
- [FEAT-02](../features/FEAT-02.md)
