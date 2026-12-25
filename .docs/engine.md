# Dynamic knowledge engine

The engine constructs the asserted graph from hub documents, records observations from the cluster, validates a generation, derives the triples the ontology allows, and reconciles foundation, world, product, design, and runtime.

## 1. Construction

### Projector

The projector parses the address, the envelope, and the registered sections. It leaves prose extraction off. The hub `registry/` section projects as ordinary documents. A file under `registry/agents/` becomes an `Agent` record. The same walk publishes skills, tools, workflows, scripts, components, and solutions. Before that parse, the projector loads the foundation ontology for the product pin, merges the pinned industry and client ontology objects, then merges the current product ontology object versions, and later writes those pins into the generation manifest. [ontology.md](ontology.md) is that load path.

The review profile runs one projector replica. Publishing a generation is one pointer move. An empty-database rebuild uses the same image with argument `rebuild`, and it runs only while the Deployment is scaled to zero.

![Generation pointer](visuals/generation.svg)

| Event | Action |
| --- | --- |
| Product document created or updated | Reuse cached parses, resolve the scoped candidate, and publish its complete row set when the hold checks pass |
| Product document removed | Drop its rows. Incoming edges become unresolved |
| `product.md` pin changed | Reconcile the product against the new foundation generation |
| Factory prefix written | Project that release, then products pinned to it |
| Platform revision written | Project that revision. A dropped `usesTechnology` capability holds the product generation |
| Foreign key | Record `path.foreign`. Leave documents in place |

Row keys for one document:

```text
{hubId}#record#{generation}
{hubId}#edge#{predicate}#{objectId}#{generation}
{hubId}#child#{childId}#{generation}
{hubId}#knowledge#{generation}
```

### Observers

Two observers run inside the semantic runtime. They write `knowledge.observations`. They do not move the pointer.

| Observer | Evidence | Observation |
| --- | --- | --- |
| Cluster | Deployments, Services, and Ingresses in `apps` | `red-rover:observedListener` on the hub id named by `red-rover.io/knowledge-id` |
| Decision | `audit.otel_logs` rows with `red-rover.record=audit` | `red-rover:observedDecision` on the resource attribute |

A workload without `red-rover.io/knowledge-id` produces no observation. The decision observer ignores lines whose action is `reconcile`.

## 2. Validation

The projector decides whether a generation may become current. `reference.foundation` and `conformance.*` hold the generation.

The runtime evaluates `shapes.ttl` on the hydrated generation after the pointer has moved. A shape that fails with `public-api-authentication` or `acceptance-verified` becomes a finding on the current generation.

## 3. Reasoning

OWL-RL runs on the hydrated subgraph after SHACL. The runtime does not materialize inverse predicates or the transitive closure of `dependsOn`.

The review profile recomputes the whole generation’s derived set. The validation row is inserted last. The gateway treats derived data as ready when that row’s `recorded_at` is at or after the pointer’s `publishedAt`.

### When a recompute runs

| Trigger | Scope |
| --- | --- |
| Pointer move for a product | That product’s new generation, in full |
| New observation | The current generation, in full |
| Schedule | `RECONCILE_INTERVAL`, one minute in this profile |

`HYDRATION_MAX_TRIPLES` bounds the load. A generation that exceeds it fails the job and keeps the previous derived set.

## 4. Reconciliation

![Reconciliation](visuals/reconciliation.svg)

| Code | Written when |
| --- | --- |
| `reconciliation.policy` | A shape tied to a platform decision fails |
| `reconciliation.drift` | Design and a runtime observation name different values |
| `reconciliation.conflict` | Two asserted triples contradict a shape |
| `reconciliation.missing` | An approved requirement has no required runtime edge |
| `inference.classification` | OWL-RL added `red-rover:classifiedAs` |

### Worked policy discrepancy

| Layer | Assertion |
| --- | --- |
| Foundation | `ADR-PUBLIC-API`. A public API requires authentication. |
| Design | `SPEC-01` names OAuth and `usesTechnology` `PLAT-EKS`. |
| Runtime | Cluster observation on `SPEC-01`: `unauthenticated`. |
| Derived | Finding `reconciliation.policy`, predicate `red-rover:violates`. |

### Worked design chain

```text
WLD-01     constrains      REQ-01
SPEC-01    specifies       REQ-01
CMP-01     realizes        SPEC-01
SYM-01     implements      CMP-01
TEST-01    verifies        REQ-01.AC-1
ADR-01     conformsTo      doc:foundation:2026.12:ADR-OWNERSHIP
ADR-01     conformsTo      WLD-01
SPEC-01    usesTechnology  doc:foundation:env-184:PLAT-EKS
```

That walk is asserted data. The example corpus is under [examples/documentation](../examples/documentation/).

## 5. Hydration

1. Read the generation the job names.
2. Load asserted triples and the foundation records those triples cite.
3. Load observations for those subjects.
4. Refuse the job when the triple count would exceed `HYDRATION_MAX_TRIPLES`.
5. Run SHACL, then OWL-RL, then reconciliation.
6. Replace the derived set. Insert the validation row last.
7. Delete the scratch store.

## 6. Failure

| Failure | Pointer | Derived set | Caller sees |
| --- | --- | --- | --- |
| Projector retrying | Stays | Stays | Previous generation |
| Foundation target missing | Stays | Stays | Previous generation |
| Runtime job failed | Already moved | Previous derived set | Asserted tools work. Derived tools return pending |
| Hydration bound | Already moved | Previous derived set | `hydration.bound` |

## Incremental publication

A filesystem projector watches the documentation tree. The queue consumer coalesces keys from each receive batch and acknowledges after processing. Both route product changes to the owning product. Factory, platform, industry and client changes select products by their pins. README files, generated ontology reference pages and projection artifacts do not schedule a graph write. HTTP callers may use `POST /project?productId=product-b` for a scoped reconciliation. The parameterless route walks all scopes.

Each candidate is a complete scoped generation. Parsing is cached by document contents, version and ontology contract. The input digest includes the pinned upstream generations and effective ontology. A duplicate event leaves the generation unchanged. Validation holds write `held.json` before any asserted rows are inserted. A successful publication stores records, links, search chunks, ontology and source manifest before advancing `current.json`. A retired product stops serving its implicit current generation. Explicit historical generations remain addressable.

The local lake retains source bytes under `.hydration/blobs/` by key and SHA-256. New product manifests record their factory/platform generations and client/industry object pins. Gateway reads use those published partitions. A product generation number can differ from either upstream generation number. Earlier manifests use the previous lookup behavior. The runtime checks the published product generation and observed values/evidence before scheduling another derived computation. A derived failure does not roll back the asserted publication.

For a direct-save smoke test, run the Hub local graph runner, record both product pointers, edit a Product B document and wait for the next Product B pointer. Product A should keep its generation. Request the original Product B generation with `get_document` and `includeBody` to check its cited bytes. For repair, keep a single projector writer while running an explicit rebuild.
