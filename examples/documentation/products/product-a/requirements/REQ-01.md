---
id: REQ-01
type: Requirement
name: Record the required behavior
status: approved
schemaVersion: '1.0'
derivedFrom:
- SRC-01
realizedBy:
- OP-01
---

# Record the required behavior

## problem

Owners lose the saved state when they return, and a foreign caller can learn that a record exists if the open path is not closed.

## behavior

The signed-in owner of an active record can open it and continue from the last saved state. An expired record explains that the window closed. A different caller sees a generic unavailable result and no record fields.

## acceptance

| id | given | when | then |
| --- | --- | --- | --- |
| AC-1 | The owner has an active record saved at the last step | The owner opens the record | The saved fields restore and the owner continues at that step. |
| AC-2 | The owner's record expired after the allowed window | The owner opens the record | The screen explains expiry and offers no continue action. |
| AC-3 | Caller B owns an active record | Caller A opens that record id | A sees the generic unavailable result and no record fields. |

## derivedFrom

- [SRC-01 · Source interview on the required behavior](../evidence/SRC-01.md)

## realizedBy

- [OP-01 · Open the record](../domain/OP-01.md)
