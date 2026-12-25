# Product A

Complete document chain for one product. Pin: factory `2026.12`, platform `env-184`. See [product.md](product.md).

| Collection | Documents |
| --- | --- |
| [clients/](clients/README.md) | CLI-01 |
| [industries/](industries/README.md) | IND-01 |
| [policies/](policies/README.md) | WLD-01 |
| [organizations/](organizations/README.md) | ORG-01 |
| [groups/](groups/README.md) | GRP-01 |
| [users/](users/README.md) | USR-01 |
| [roles/](roles/README.md) | ROL-01 |
| [permissions/](permissions/README.md) | PRM-01 |
| [features/](features/README.md) | FEAT-01 |
| [objectives/](objectives/README.md) | OBJ-01 |
| [journeys/](journeys/README.md) | JRN-01 |
| [interactions/](interactions/README.md) | INT-01 |
| [preferences/](preferences/README.md) | PREF-01 |
| [outcomes/](outcomes/README.md) | OUT-01 |
| [discovery/](discovery/README.md) | RUN-01 |
| [evidence/](evidence/README.md) | SRC-01 |
| [requirements/](requirements/README.md) | REQ-01 |
| [product-design/](product-design/README.md) | FLOW-01 |
| [components/](components/README.md) | CMP-01 |
| [domain/](domain/README.md) | OP-01 |
| [services/](services/README.md) | SVC-01 |
| [architecture/](architecture/README.md) | ADR-01 |
| [specifications/](specifications/README.md) | SPEC-01 |
| [work/](work/README.md) | TASK-01 |
| [implementations/](implementations/README.md) | SYM-01 |
| [verifications/](verifications/README.md) | TEST-01 |
| [changes/](changes/README.md) | CHG-01 |
| [releases/](releases/README.md) | REL-01 |
| [observations/](observations/README.md) | SIG-01 |
| [registry/](registry/README.md) | AGT-01, SKL-01, TOL-01, WFL-01 |

Walk: CLI-01 operates in IND-01, represents ORG-01, and holds WLD-01; USR-01 is a RecordOwnerUser who belongs to ORG-01, assumes ROL-01, and interacts with product-a; FEAT-01 supports OBJ-01; SRC-01 supports REQ-01 and WLD-01; FLOW-01 specifies REQ-01 and uses CMP-01; ADR-01 conforms to foundation ownership, domain API, public API, BFF, outbox rules, and WLD-01; OP-01 is allocated to SVC-01 and constrained by WLD-01; TEST-01 verifies REQ-01.AC-1; REL-01 is measured by SIG-01; RUN-01 cites SRC-01 and SIG-01.
