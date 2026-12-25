---
id: WLD-01
type: Policy
name: Owner-only record access
status: approved
schemaVersion: '1.0'
appliesTo:
- product-a
derivedFrom:
- SRC-01
constrains:
- REQ-01
---

# Owner-only record access

## rule

A caller may open a record only when that caller is the owner. Another caller sees a generic unavailable result and no record fields.

## rationale

The client operates in consumer records. The industry practice is owner-only access. The discovery interview filed that practice as evidence.

## appliesTo

- [product-a · Product A](../product.md)

## derivedFrom

- [SRC-01 · Source interview on the required behavior](../evidence/SRC-01.md)

## constrains

- REQ-01
