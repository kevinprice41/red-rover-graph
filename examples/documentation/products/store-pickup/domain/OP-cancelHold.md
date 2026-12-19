---
id: OP-cancelHold
type: DomainOperation
name: Cancel hold
status: approved
schemaVersion: "1.0"
allocatedTo:
  - SVC-pickup
constrainedBy:
  - ADR-007
---

# Cancel hold

## entity

Hold

## operation

cancel

## effect

Release one unit when the owner cancels an active hold.
