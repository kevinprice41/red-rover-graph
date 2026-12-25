---
id: REQ-02
type: Requirement
name: Cancel an owned record
status: approved
schemaVersion: '1.0'
realizedBy:
- OP-02
---

# Cancel an owned record

## behavior

The owner can cancel an active record. Another caller cannot cancel it.

## acceptance

| id | given | when | then |
| --- | --- | --- | --- |
| AC-1 | Caller A owns the active record | Caller A cancels | The record is cancelled. |
| AC-2 | Caller A owns the active record | Caller B cancels | The record stays and Caller B sees unavailable. |
