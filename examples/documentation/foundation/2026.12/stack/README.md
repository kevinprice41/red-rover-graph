# Factory stack contracts

The opinionated stack a factory release describes, independent of what one environment installed.

| Id | Name | Depends on |
| --- | --- | --- |
| [STACK-DATA-PLANE](STACK-DATA-PLANE.md) | Data plane | — |
| [STACK-USER-MGMT](STACK-USER-MGMT.md) | User management | STACK-DATA-PLANE |
| [STACK-ORG-MGMT](STACK-ORG-MGMT.md) | Organization management | STACK-USER-MGMT |
| [STACK-ACCESS-MGMT](STACK-ACCESS-MGMT.md) | Access management | STACK-USER-MGMT |
