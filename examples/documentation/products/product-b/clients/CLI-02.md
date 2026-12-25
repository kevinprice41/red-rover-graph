---
id: CLI-02
type: Client
name: Harbor Cancel
status: approved
schemaVersion: '1.0'
operatesIn:
- IND-02
represents:
- ORG-02
holds:
- WLD-02
---

# Harbor Cancel

## identity

Harbor Cancel is the client that operates this product. Owners cancel their own records. Another caller cannot cancel a record and cannot learn who owns it.

## context

The client needs cancel and expiry to stay inside the same owner-only practice as the rest of the record product.

## operatesIn

- [IND-02 · Consumer records](../industries/IND-02.md)

## holds

- [WLD-02 · Owner-only cancel](../policies/WLD-02.md)

## represents

- [ORG-02 · Harbor Cancel](../organizations/ORG-02.md)
