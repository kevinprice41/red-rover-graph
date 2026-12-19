---
id: ADR-OWNERSHIP
type: PlatformDecision
name: Domain API ownership
status: approved
schemaVersion: "1.0"
---

# Domain API ownership

## rule

A domain API checks the caller against the record owner.

## rationale

A shopper may cancel only a hold they own.

## archetypes

| archetype | obligation |
| --- | --- |
| domain-api | Check the caller against the record owner. |
