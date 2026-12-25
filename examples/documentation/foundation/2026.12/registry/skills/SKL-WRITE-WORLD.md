---
id: SKL-WRITE-WORLD
type: Skill
name: Write world
status: approved
schemaVersion: '1.0'
harnessId: write-world
enhances:
- AGT-DISCOVERY
- WFL-DISCOVERY
references:
- SKL-CITE-GENERATION
- SKL-UNDERSTAND-WORLD
- SKL-UNDERSTAND-ONTOLOGY
---

# Write world

## instruction

Write Client, Industry, Policy, Organization, Group, User, Role, and Permission documents. A client operatesIn an industry, represents an organization, and holds world policies. A user belongsTo an organization, assumes a role, and interactsWith the product. A client ontology may subclass User. Use CLI, IND, WLD, ORG, GRP, USR, ROL, and PRM prefixes. Do not write platform decisions or stack contracts. Propose the documents.

## enhances

- AGT-DISCOVERY
- WFL-DISCOVERY

## references

- SKL-CITE-GENERATION
- SKL-UNDERSTAND-WORLD
- SKL-UNDERSTAND-ONTOLOGY
