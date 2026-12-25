---
id: FLOW-02
type: DesignFlow
name: Cancel from confirmation
status: approved
schemaVersion: '1.0'
specifies:
- REQ-02
- REQ-03
uses:
- CMP-02
---

# Cancel from confirmation

## behavior

On the confirmation screen the owner can cancel an active record. Returning after the deadline shows expired. An unrelated caller sees the same unavailable page used for a missing record. The same screen covers owner cancel and expiry.

## states

| state | actor | screen | action |
| --- | --- | --- | --- |
| held | owner | confirmation | Cancel |
| cancelled | owner | confirmation | Show cancelled |
| expired | owner | confirmation | Show expired |
| denied | other | confirmation | Generic unavailable |

## specifies

- [REQ-02 · Cancel an owned record](../requirements/REQ-02.md)
- [REQ-03 · Release an expired record](../requirements/REQ-03.md)

## uses

- [CMP-02 · Record card](../registry/components/CMP-02.md)
