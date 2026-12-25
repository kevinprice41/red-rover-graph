---
id: ADR-02
type: Decision
name: Record ownership on cancel
status: approved
schemaVersion: '1.0'
archetype: domain-api
informedBy:
- FLOW-02
conformsTo:
- foundation:ADR-OWNERSHIP
- foundation:ADR-PUBLIC-API
- WLD-02
governs:
- SPEC-02
constrains:
- OP-02
---

# Record ownership on cancel

## decision

Cancel checks the authenticated caller against the record owner. The public product API requires authentication.

## rationale

ADR-OWNERSHIP and ADR-PUBLIC-API apply to this product.

## consequences

An unauthenticated listener is a runtime finding. The documents stay unchanged until an author edits them.

## constrains

- OP-02
