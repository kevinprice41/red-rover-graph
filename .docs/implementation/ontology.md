# Ontology

The projector enforces a factory ontology loaded from the lake. Product documents are parsed against the merged product ontology. Foundation and platform documents are parsed against the foundation ontology for that release.

## Foundation files

Required load set under `documentation/foundation/<release>/ontology/`:

| File | Use |
| --- | --- |
| `manifest.yaml` | `factoryRelease`, `ontologyVersion` |
| `types.yaml` | `classes` |
| `relations.yaml` | `predicates` and optional `derived` |
| `vocabulary.ttl` | Parsed into the runtime graph |
| `shapes.ttl` | SHACL shapes |
| `policy.ttl` | Loaded into `turtle["policy.ttl"]`. Runtime SHACL and reconcile do not read it |

`types.yaml` and `relations.yaml` must be present and non-empty. Declared predicates must equal `ASSERTED_PREDICATES`. Unknown or missing predicates raise `OntologyError`.

Foundation object pins live under `ontology/objects/{concepts,classes,predicates,shapes}/<name>.yaml`. Each object's `ontologyVersion` defaults to 1.

Default factory release is the last sorted release directory under `documentation/foundation/` whose name is not `platform`. An empty lake raises `OntologyError("No factory release ontology is on the lake")`.

## Product merge

`merge_product_ontology(lake, product_id, release)`:

1. Load foundation for the release, or the product pin, or the default release.
2. If `product.md` names `industryId`, merge `documentation/industries/<id>/ontology`.
3. If `product.md` names `clientId`, merge `documentation/clients/<id>/ontology`.
4. Merge the product extension.
5. Append product class and predicate Turtle to `vocabulary.ttl`.

A scope or product extension loads from `ontology/manifest.yaml` object pins when that map is present. Each pin loads `versions/<kind>/<name>/<version>.yaml`, falling back to `objects/<kind>/<name>.yaml` when the version file is missing and the current object's version matches. A missing pinned object raises `OntologyError`.

When the manifest has no object pins, the loader reads `ontology/extension.yaml`. A missing extension is empty.

## Merge rules

Product, client, and industry names must match `^[A-Za-z][A-Za-z0-9]*$`. A name that already exists as a foundation class, asserted predicate, derived predicate, concept, or product shape raises `OntologyError("Product ontology cannot redefine foundation name ...")`.

A product class must subclass a known class and cannot subclass itself. A product predicate needs domain and range. Ends must be known classes, concepts, or the open ends `Any` and `Child`.

Merged product classes inherit the parent spec, then overlay the product spec, and set `layer: product`.

## Ontology view

`get_ontology` requires `query` or `read` on `rr:class:product` or on `rr:foundation`. It then returns `ontology_view`: classes, predicates, concepts, product shapes, foundation name lists, pins, client and industry ids, `writable: [concepts, classes, predicates, shapes]`, `immutable: [foundation]`.

When a generation is requested, runtime `ontology_for` prefers `documentation/projections/product/<id>/<generation>/ontology.json` and otherwise merges from the lake.

## Product factory pin

`product_factory_release` reads `factoryRelease` from `product.md`, then the current projection pointer, then the caller fallback, then the default release.
