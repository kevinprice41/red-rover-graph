---
id: USR-02
type: CancelOwnerUser
name: Blair Owner
status: approved
schemaVersion: '1.0'
belongsTo:
- ORG-02
memberOf:
- GRP-02
assumes:
- ROL-02
interactsWith:
- product-b
experiences:
- INT-02
prefers:
- PREF-02
---

# Blair Owner

## identity

Blair Owner is a cancel owner for Harbor Cancel.

## context

Blair owns records in Product B and cancels them from confirmation.

## belongsTo

- [ORG-02 · Harbor Cancel](../organizations/ORG-02.md)

## memberOf

- [GRP-02 · Cancel owners](../groups/GRP-02.md)

## assumes

- [ROL-02 · Cancel owner](../roles/ROL-02.md)

## interactsWith

- [product-b](../product.md)

## experiences

- [INT-02 · Cancel the record](../interactions/INT-02.md)

## prefers

- [PREF-02 · Confirm before cancel](../preferences/PREF-02.md)
