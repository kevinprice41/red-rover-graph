---
id: STACK-USER-MGMT
type: Capability
name: User management
status: approved
schemaVersion: '1.0'
dependsOn:
- STACK-DATA-PLANE
---

# User management

## boundary

Identity, profile, and user records the platform already provides.

## provides

| name | guarantee |
| --- | --- |
| identity | A product reuses platform user management instead of inventing a second user model. |

## dependsOn

- [STACK-DATA-PLANE](STACK-DATA-PLANE.md)
