---
id: CLI-01
type: Client
name: Northwind Records
status: approved
schemaVersion: '1.0'
operatesIn:
- IND-01
represents:
- ORG-01
holds:
- WLD-01
---

# Northwind Records

## identity

Northwind Records is the client that operates this product. Callers of the product are owners of records held by that client.

## context

The client serves members who return to a saved record and expect the last step to restore. A foreign caller must not learn that a record exists.

## operatesIn

- [IND-01 · Consumer records](../industries/IND-01.md)

## holds

- [WLD-01 · Owner-only record access](../policies/WLD-01.md)

## represents

- [ORG-01 · Northwind Records](../organizations/ORG-01.md)
