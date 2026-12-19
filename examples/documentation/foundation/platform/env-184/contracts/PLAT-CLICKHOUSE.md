---
id: PLAT-CLICKHOUSE
type: StackContract
name: Installed ClickHouse
status: approved
schemaVersion: "1.0"
dependsOn:
  - STACK-DATA-PLANE
---

# Installed ClickHouse

## boundary

The data-plane installation in namespace data.

## provides

| name | guarantee |
| --- | --- |
| loom | Asserted graph for a generation. |
