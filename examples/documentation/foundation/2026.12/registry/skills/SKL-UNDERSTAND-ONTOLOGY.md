---
id: SKL-UNDERSTAND-ONTOLOGY
type: Skill
name: Understand ontology
status: approved
schemaVersion: '1.0'
harnessId: understand-ontology
enhances:
- AGT-DISCOVERY
- AGT-DESIGN
- AGT-ARCHITECTURE
- WFL-DISCOVERY
- WFL-DESIGN
- WFL-ARCHITECTURE
references:
- SKL-CITE-GENERATION
---

# Understand ontology

## instruction

Read the hub foundation ontology for the pinned factory release and the current product ontology objects before writing documents. Foundation classes, predicates, shapes, and views are the platform contract and stay at version 1 for that release. Views are foundation, world, product, design, and runtime. World classes are Client, Industry, Policy, Organization, Group, User, Role, and Permission. A client ontology may subclass User. Product concepts, subclasses, predicates, and shapes are versioned objects. An object version pins the versions it cites. Use only declared predicates.

## enhances

- AGT-DISCOVERY
- AGT-DESIGN
- AGT-ARCHITECTURE
- WFL-DISCOVERY
- WFL-DESIGN
- WFL-ARCHITECTURE

## references

- SKL-CITE-GENERATION
