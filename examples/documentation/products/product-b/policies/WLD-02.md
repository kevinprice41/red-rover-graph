---
id: WLD-02
type: Policy
name: Owner-only cancel
status: approved
schemaVersion: '1.0'
appliesTo:
- product-b
constrains:
- REQ-03
- REQ-02
---

# Owner-only cancel

## rule

The owner of an active record can cancel it. Another caller cannot cancel that record and cannot learn who owns it.

## rationale

The client operates in consumer records. Cancel follows the same owner-only practice as open.

## appliesTo

- [product-b · Product B](../product.md)

## constrains

- REQ-03
- REQ-02
