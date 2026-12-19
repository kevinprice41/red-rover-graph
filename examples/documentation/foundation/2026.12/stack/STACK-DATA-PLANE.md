---
id: STACK-DATA-PLANE
type: StackContract
name: Data plane
status: approved
schemaVersion: "1.0"
---

# Data plane

## boundary

ClickHouse, NATS, and the document store.

## provides

| name | guarantee |
| --- | --- |
| clickhouse | One installation holds product, audit, loom, and knowledge. |
