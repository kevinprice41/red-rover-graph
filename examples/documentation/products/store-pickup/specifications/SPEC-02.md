---
id: SPEC-02
type: Specification
name: Authorize cancellation
status: approved
schemaVersion: "1.0"
authentication: oauth2
realizes:
  - FLOW-02
runsOn:
  - foundation:PLAT-EKS
---

# Authorize cancellation

## outcomes

| state | result | effect |
| --- | --- | --- |
| held | cancelled | Return one unit |
| foreign | unavailable | No inventory change |

## realizes

- [FLOW-02 · Cancel from confirmation](../product-design/FLOW-02.md)
