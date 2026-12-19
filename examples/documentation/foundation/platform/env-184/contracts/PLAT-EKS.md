---
id: PLAT-EKS
type: StackContract
name: Installed EKS
status: approved
schemaVersion: "1.0"
dependsOn:
  - STACK-DATA-PLANE
---

# Installed EKS

## boundary

Private cluster for this environment.

## provides

| name | guarantee |
| --- | --- |
| api | Private Kubernetes API. |
