# Product B

Smaller document chain on purpose. Pin: factory `2026.12`, platform `env-184`. See [product.md](product.md).

| Collection | Documents |
| --- | --- |
| [clients/](clients/README.md) | CLI-02 |
| [industries/](industries/README.md) | IND-02 |
| [policies/](policies/README.md) | WLD-02 |
| [organizations/](organizations/README.md) | ORG-02 |
| [groups/](groups/README.md) | GRP-02 |
| [users/](users/README.md) | USR-02 |
| [roles/](roles/README.md) | ROL-02 |
| [permissions/](permissions/README.md) | PRM-02 |
| [features/](features/README.md) | FEAT-02 |
| [objectives/](objectives/README.md) | OBJ-02 |
| [journeys/](journeys/README.md) | JRN-02 |
| [interactions/](interactions/README.md) | INT-02 |
| [preferences/](preferences/README.md) | PREF-02 |
| [outcomes/](outcomes/README.md) | OUT-02 |
| [requirements/](requirements/README.md) | REQ-02, REQ-03 |
| [product-design/](product-design/README.md) | FLOW-02 |
| [architecture/](architecture/ADR-02.md) | ADR-02 |
| [specifications/](specifications/README.md) | SPEC-02 |
| [domain/](domain/OP-02.md) | OP-02 |
| [services/](services/SVC-02.md) | SVC-02 |
| [implementations/](implementations/README.md) | SYM-02 |
| [verifications/](verifications/TEST-02.md) | TEST-02, TEST-03 |
| [registry/](registry/README.md) | CMP-02, AGT-02, SKL-02, SCR-02 |

Walk: CLI-02 operates in IND-02, represents ORG-02, and holds WLD-02. USR-02 is a CancelOwnerUser who belongs to ORG-02, assumes ROL-02, and interacts with product-b. FEAT-02 supports OBJ-02. WLD-02 constrains REQ-02 and REQ-03. FLOW-02 and SPEC-02 specify those requirements. CMP-02 realizes FEAT-02 and SPEC-02. SYM-02 implements CMP-02.
