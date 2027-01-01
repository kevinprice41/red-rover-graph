# 001 Query claim filtering

| Field | Value |
| --- | --- |
| sequence | `001` |
| date | 2027-01-01 |
| title | Query claim filtering |
| supersedes | none |
| baseline | [`.docs/implementation/`](../../implementation/README.md) |
| repository | `red-rover-graph` |
| status | implemented |

Repository history: [`../README.md`](../README.md).

## Requirements artifacts

- User request, 2027-01-01: limit graph queries with labels and JWT claims
- User clarification, 2027-01-01: resolve user-specific grants from the RBAC service; deny by default with nested deny
- Hub companion design [`red-rover-hub/.docs/tech-design/001/`](/Users/kevinprice41/Development/RedRover/red-rover-hub/.docs/tech-design/001/design.md)
- RBAC companion design [`red-rover-rbac/.docs/tech-design/001/`](/Users/kevinprice41/Development/RedRover/red-rover-rbac/.docs/tech-design/001/design.md)
- Reference Architecture and Foundation Structure tabs of [`red-rover-foundation/.docs/red-rover-foundation.drawio`](/Users/kevinprice41/Development/RedRover/red-rover-foundation/.docs/red-rover-foundation.drawio)
- Current gateway auth and tool pages under [`.docs/implementation/`](../../implementation/README.md)

## Documents

| Document | Contents |
| --- | --- |
| [design.md](design.md) | Gateway JWT verification, record labels, RBAC query filtering, tests, lint |
| [plan.md](plan.md) | Execution order for this design |

Companion enhancements for the same change:

- `red-rover-rbac/.docs/tech-design/001/`
- `red-rover-hub/.docs/tech-design/001/`
- `red-rover-agent-harness/.docs/tech-design/001/`
- `red-rover-gitops/.docs/tech-design/003/`
- `red-rover-local/.docs/tech-design/003/`

This repository owns gateway token verification and RBAC-filtered graph reads.
