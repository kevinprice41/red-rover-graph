---
id: ADR-01
type: Decision
name: Record ownership
status: approved
schemaVersion: '1.0'
archetype: domain-api
informedBy:
- FLOW-01
conformsTo:
- foundation:ADR-OWNERSHIP
- foundation:ADR-DOMAIN-API
- foundation:ADR-PUBLIC-API
- foundation:ADR-BFF
- foundation:ADR-OUTBOX
- WLD-01
governs:
- SPEC-01
constrains:
- OP-01
- SVC-01
---

# Record ownership

## decision

Open of a product record is a domain API operation. The product service checks the authenticated caller against the record owner before it returns fields or restores the last step. The list BFF forwards the caller and does not keep a second copy of the record.

## rationale

FLOW-01 shows active, expired, and denied on one component. Those states only hold if the API withholds another caller's fields and treats a missing record like a foreign record. ADR-OWNERSHIP, ADR-DOMAIN-API, ADR-PUBLIC-API, ADR-BFF, and ADR-OUTBOX already require that check.

## consequences

An unauthenticated open path is a policy break. A BFF that accepts an owner id from the query string is a policy break. SPEC-01 must encode the three outcomes FLOW-01 named.

## stack

The domain API runs on the installed EKS contract. The list BFF forwards the caller. The record stays in the product service.

## informedBy

- [FLOW-01 · Open the record from the list](../product-design/FLOW-01.md)

## conformsTo

- [ADR-OWNERSHIP · Record ownership on domain APIs](foundation:ADR-OWNERSHIP)
- [ADR-DOMAIN-API · Domain API contract](foundation:ADR-DOMAIN-API)
- [ADR-PUBLIC-API · Public API authentication](foundation:ADR-PUBLIC-API)
- [ADR-BFF · Browser-facing backend](foundation:ADR-BFF)
- [ADR-OUTBOX · Transactional outbox](foundation:ADR-OUTBOX)
- [WLD-01 · Owner-only record access](../policies/WLD-01.md)

## governs

- [SPEC-01 · Product API](../specifications/SPEC-01.md)

## constrains

- OP-01
- SVC-01
