---
id: REQ-02
type: Requirement
name: Cancel my reservation
status: approved
schemaVersion: "1.0"
realizedBy:
  - OP-cancelHold
---

# Cancel my reservation

## behavior

The owner can cancel an active hold. Another shopper cannot cancel it.

## acceptance

| id | given | when | then |
| --- | --- | --- | --- |
| AC-1 | Alice holds the last jacket | Alice cancels | The hold is cancelled and stock returns. |
| AC-2 | Alice holds the last jacket | Ben cancels | The hold stays and Ben sees unavailable. |
