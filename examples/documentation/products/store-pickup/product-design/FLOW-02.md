---
id: FLOW-02
type: DesignFlow
name: Cancel from confirmation
status: approved
schemaVersion: "1.0"
satisfies:
  - REQ-02
---

# Cancel from confirmation

## behavior

On the confirmation screen, the owner can cancel an active hold.

## states

| state | actor | screen | action |
| --- | --- | --- | --- |
| held | owner | confirmation | Cancel reservation |
| cancelled | owner | confirmation | Show cancelled |
| denied | other | confirmation | Generic unavailable |

## satisfies

- [REQ-02 · Cancel my reservation](../requirements/REQ-02.md)
