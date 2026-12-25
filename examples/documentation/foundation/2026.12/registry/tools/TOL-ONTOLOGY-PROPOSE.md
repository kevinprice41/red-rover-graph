---
id: TOL-ONTOLOGY-PROPOSE
type: Tool
name: Propose ontology extension
status: approved
schemaVersion: '1.0'
harnessId: ontology.propose
---

# Propose ontology extension

## contract

Write a new version of a product ontology object on the hub. The service stores `documentation/products/{productId}/ontology/objects/{kind}/{name}.yaml` and `versions/{kind}/{name}/{n}.yaml`, then advances that object's pin in `manifest.yaml`. The object version pins the versions it cites. It refuses a foundation ontology write and a name that collides with the foundation.
