---
id: ADR-PUBLIC-API
type: PlatformDecision
name: Public API authentication
status: approved
schemaVersion: "1.0"
---

# Public API authentication

## rule

All public APIs must require authentication.

## rationale

An unauthenticated public listener is a policy violation even when the documents resolved.

## archetypes

| archetype | obligation |
| --- | --- |
| domain-api | Require authentication on every public path. |
