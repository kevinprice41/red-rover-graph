---
id: USR-01
type: RecordOwnerUser
name: Alex Owner
status: approved
schemaVersion: '1.0'
belongsTo:
- ORG-01
memberOf:
- GRP-01
assumes:
- ROL-01
interactsWith:
- product-a
experiences:
- INT-01
prefers:
- PREF-01
---

# Alex Owner

## identity

Alex Owner is a record owner for Northwind Records.

## context

Alex owns records in Product A and returns to the last saved step.

## belongsTo

- [ORG-01 · Northwind Records](../organizations/ORG-01.md)

## memberOf

- [GRP-01 · Record owners](../groups/GRP-01.md)

## assumes

- [ROL-01 · Record owner](../roles/ROL-01.md)

## interactsWith

- [product-a](../product.md)

## experiences

- [INT-01 · Open the record](../interactions/INT-01.md)

## prefers

- [PREF-01 · Restore the last step](../preferences/PREF-01.md)
