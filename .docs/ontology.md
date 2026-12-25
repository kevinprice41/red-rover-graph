# Ontology load, merge, and pin

The graph does not ship an ontology folder. The projector, the semantic runtime, and the gateway load the factory ontology from the hub lake, merge the pinned industry and client object pins, then merge the product object pins, and publish one composed ontology. The hub contract for those objects is the document hub ontology page. This page is how the engine uses that contract.

![Projector loads and pins ontology objects](visuals/ontology-publish.svg)

## 1. Source

For a product, the engine reads `product.md` and takes `factoryRelease`. It then loads:

```text
documentation/foundation/{factoryRelease}/ontology/manifest.yaml
documentation/foundation/{factoryRelease}/ontology/types.yaml
documentation/foundation/{factoryRelease}/ontology/relations.yaml
documentation/foundation/{factoryRelease}/ontology/vocabulary.ttl
documentation/foundation/{factoryRelease}/ontology/shapes.ttl
documentation/foundation/{factoryRelease}/ontology/policy.ttl
documentation/foundation/{factoryRelease}/ontology/objects/{kind}/{name}.yaml
documentation/industries/{industryId}/ontology/manifest.yaml
documentation/clients/{clientId}/ontology/manifest.yaml
documentation/products/{productId}/ontology/manifest.yaml
documentation/products/{productId}/ontology/versions/{kind}/{name}/{n}.yaml
```

`types.yaml` and `relations.yaml` must agree. A release whose predicate table names a verb the identity module does not know is unloadable. Foundation objects in that release are version 1.

If a product has no object pins, the engine still accepts a composed `extension.yaml`. Seed products pin objects. The object files are the authority.

## 2. Merge

The loader composes each pinned product object into a stable-name extension, then merges that extension onto the foundation.

| Product object | Merge rule |
| --- | --- |
| Concept | Added as a product term. Documents do not become that concept unless a class uses it as a predicate end |
| Class | Must subclass a known class. Inherits the parent collection, view, and envelope. A document in that collection may declare the subclass as its type |
| Predicate | Needs domain and range from foundation classes, product classes, product concepts, `Any`, or `Child` |
| Shape | Stored on the composed ontology and returned to readers |

A product name that collides with a foundation class or predicate is refused. `ownedBy` on product-a is accepted because it is a product predicate whose composed domain is `Requirement` and whose composed range is `RecordOwner`.

The composed class and predicate keep `ontologyVersion` and `cites`. Documents still write `Requirement` and `ownedBy`.

## 3. Parse and hydrate

The projector parses each product document against the merged ontology. A verb outside that set is a finding. Foundation documents parse against the foundation ontology only.

The runtime hydrates the published generation, then parses foundation `vocabulary.ttl` and the product class and predicate triples. Those triples use stable IRIs:

```turtle
rr:OwnedRequirement a owl:Class ;
  rdfs:subClassOf rr:Requirement .
rr:ownedBy a owl:ObjectProperty ;
  rdfs:domain rr:Requirement ;
  rdfs:range rr:RecordOwner .
```

SHACL still evaluates `shapes.ttl` from the factory release. Policy still evaluates `policy.ttl`. The generation pin records which object versions produced that published set.

## 4. Generation pin

The generation manifest records the resolved object set. It does not invent citation targets. Each object version already pinned the versions it cites.

```json
{
  "ontology": {
    "factoryRelease": "2026.12",
    "foundationVersion": "1",
    "foundationVersions": {
      "vocabulary.ttl": "…"
    },
    "foundationObjectPins": {
      "classes": { "Requirement": 1 },
      "predicates": { "specifies": 1 }
    },
    "productObjects": {
      "concepts": { "CancelFlow": 1 },
      "classes": { "CancelDesignFlow": 1 },
      "predicates": {},
      "shapes": {}
    },
    "productKey": "documentation/products/product-b/ontology/manifest.yaml"
  }
}
```

A rebuild of that generation uses those pins. A later product write publishes a new generation with a new pin set. The previous generation stays readable.

## 5. `get_ontology`

`get_ontology` returns the composed view for a product or for a factory release alone.

| Field | Meaning |
| --- | --- |
| `factoryRelease` | Release loaded from `product.md` or the request |
| `ontologyVersion` | Foundation ontology version for that release |
| `foundationObjectPins` | Foundation object versions, all 1 for the seed release |
| `productOntology.objects` | Current product object pins |
| `classes`, `predicates`, `concepts` | Composed terms with `layer`, `ontologyVersion`, and `cites` |
| `immutable` | `foundation` |
| `writable` | `concepts`, `classes`, `predicates`, `shapes` |

Example product-a predicate in that payload:

```json
{
  "name": "ownedBy",
  "layer": "product",
  "domain": ["Requirement"],
  "range": ["RecordOwner"],
  "ontologyVersion": 1,
  "cites": {
    "domain": [{ "id": "Requirement", "ontologyVersion": 1, "layer": "foundation" }],
    "range": [{ "id": "RecordOwner", "ontologyVersion": 1, "layer": "product" }]
  }
}
```

The harness tool `ontology.read` calls this gateway tool. See [gateway.md](gateway.md) and [model.md](model.md).
