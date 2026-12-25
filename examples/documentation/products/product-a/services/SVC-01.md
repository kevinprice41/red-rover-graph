---
id: SVC-01
type: Service
name: Product service
status: approved
schemaVersion: '1.0'
constrainedBy:
- ADR-01
usesTechnology:
- foundation:PLAT-EKS
---

# Product service

## archetype

domain-api

## repository

red-rover/product-a

## constrainedBy

- [ADR-01 · Record ownership](../architecture/ADR-01.md)

## usesTechnology

- [PLAT-EKS · Installed EKS](foundation:PLAT-EKS)
