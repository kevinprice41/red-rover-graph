---
id: SPEC-01
type: Specification
name: Product API
status: approved
schemaVersion: '1.0'
usesTechnology:
- foundation:PLAT-EKS
specifies:
- REQ-01
---

# Product API

## interfaces

openRecord accepts the authenticated caller and the record id. It returns restored fields, expiry, or unavailable.

## data

The record holds owner, status, saved fields, and the last step. A foreign caller receives no record fields.

## outcomes

| state | result | effect |
| --- | --- | --- |
| active | restored | Return saved fields and the last step to the owner. |
| expired | expired | Return the expiry result. Do not restore fields. |
| denied | unavailable | Return the generic unavailable result. Reveal no record fields. |

## specifies

- [REQ-01 · Open the record from the list](../requirements/REQ-01.md)

## usesTechnology

- [PLAT-EKS · Installed EKS](foundation:PLAT-EKS)
