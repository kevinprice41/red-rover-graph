---
id: FLOW-01
type: DesignFlow
name: Open the record from the list
status: approved
schemaVersion: '1.0'
specifies:
- REQ-01
uses:
- CMP-01
---

# Open the record from the list

## behavior

The caller opens the record list, sees the component for a record they own, and continues an active record at the last saved step. Expired and denied states stay on the same component.

## experience

The owner stays on the records screen. Active shows Continue. Expired shows the expiry message and no continue action. A different caller sees generic unavailable and no record fields.

## states

| state | actor | screen | action |
| --- | --- | --- | --- |
| active | owner | records | Continue |
| expired | owner | records | Read the expiry message |
| denied | other | records | See generic unavailable |

## specifies

- [REQ-01 · Record the required behavior](../requirements/REQ-01.md)

## uses

- [CMP-01 · Record card](../components/CMP-01.md)
