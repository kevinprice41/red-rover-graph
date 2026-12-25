---
id: REQ-03
type: Requirement
name: Release an expired record
status: approved
schemaVersion: '1.0'
---

# Release an expired record

## behavior

A record lasts for a fixed window. At the deadline the record becomes available without action by the original owner. Releasing an already expired record must not apply the effect twice.

## acceptance

| id | given | when | then |
| --- | --- | --- | --- |
| AC-1 | Caller A owns the record until the deadline | Caller B checks at the deadline | The record is available and Caller A's record is expired. |
| AC-2 | Caller A's record already expired | The product reconciles the same record again | The effect stays applied once. |
