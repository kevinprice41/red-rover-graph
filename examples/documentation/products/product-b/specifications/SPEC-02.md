---
id: SPEC-02
type: Specification
name: Authorize cancellation and expiry
status: approved
schemaVersion: '1.0'
usesTechnology:
- foundation:PLAT-EKS
specifies:
- REQ-02
- REQ-03
---

# Authorize cancellation and expiry

## outcomes

| state | result | effect |
| --- | --- | --- |
| held | cancelled | Apply the cancel effect when the owner cancels. |
| held | expired | Apply the expiry effect when the deadline has passed. |
| foreign | unavailable | Leave the record unchanged. |

## specifies

- [REQ-02 · Cancel from confirmation](../requirements/REQ-02.md)
- [REQ-03 · Release an expired record](../requirements/REQ-03.md)

## usesTechnology

- [PLAT-EKS · Installed EKS](foundation:PLAT-EKS)
