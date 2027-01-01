# Runtime

`SemanticRuntime` hydrates a published product generation, validates it, infers, reconciles, and writes derived rows.

## Recompute

`recompute(product_id, generation=None)`:

1. Load `documentation/projections/product/<id>/current.json`. Missing pointer returns `{"status":"missing","productId":...}`.
2. Resolve `published_manifest` for that generation.
3. If the manifest has `upstream`, copy the runtime and wrap the store in `PublishedView`.
4. Recreate scratch directory `SCRATCH_DIR/<product>-<generation>`.
5. Load ontology for that generation, hydrate, and refuse when triple count exceeds `HYDRATION_MAX_TRIPLES` with `{"status":"hydration.bound",...}`. Previous derived rows stay in place.
6. Run SHACL and OWL-RL, reconcile, `replace_derived`, and emit policy audit lines.
7. Delete the scratch directory.

Success returns `status: ready` plus product, generation, triple count, findings, and validation.

The daemon loop calls `recompute` when generation or latest observations change. HTTP `POST /recompute` calls the same method.

## Hydration

`hydrate` builds an RDF graph:

- Each record: `rdf:type` class URN, `rdfs:label`, `rr:view`, optional `rr:status` and `rr:archetype`.
- Each resolved edge: subject URN, predicate URN `pred:<relation>`, object URN.
- Each latest observation: subject URN, predicate URN, literal object.
- Foundation or merged `vocabulary.ttl` parsed as Turtle.

Unresolved edges are skipped. Triple count is the Python list of asserted record, edge, and observation triples, not the RDF graph size after Turtle parse.

URNs are `urn:red-rover:<id>`. Class and predicate URNs use `class:` and `pred:` prefixes inside that namespace. Vocabulary file prefix is `https://red-rover.local/vocab#`.

## SPARQL

`query` hydrates the same way, runs the query, and returns at most 1000 rows. ASK queries set `ask`. Missing generation returns `{"error":"missing"}`. Bound overflow returns `{"error":"hydration.bound"}`.

Gateway `query_sparql` applies the write-keyword gate, then calls this method. Runtime HTTP `POST /sparql` calls this method with no keyword gate.

## SHACL

Shapes come from ontology `shapes.ttl`. Empty shapes return `conforms: true`. Validation uses pyshacl with `inference=none`, `abort_on_first=False`, `meta_shacl=False`, `advanced=True`. Exceptions become `conforms: false` with the exception message. Report rows keep `focusNode`, `sourceShape`, and `severity`.

## OWL-RL

`DeductiveClosure(OWLRL_Semantics).expand` runs on the graph. Exceptions return an empty inferred list. New triples become inferred rows.

## Reconcile

Findings:

| Code | Source |
| --- | --- |
| `reconciliation.policy` | SHACL shape name contains `public-api-authentication` or `PublicApi` |
| `reconciliation.missing` | SHACL shape name contains `acceptance-verified` or `AcceptanceVerified` |
| `reconciliation.missing` | Approved requirement whose acceptance child and parent are both absent from resolved `verifies` objects |
| `reconciliation.policy` | Observation `red-rover:observedListener` or `darkfield:observedListener` is `unauthenticated` on a Specification |
| `reconciliation.drift` | Record `authentication` or `auth` is set and the latest listener observation is not `authenticated` |

An unauthenticated listener also writes assertion `red-rover:violates` targeting the product record whose id ends with `:ADR-PUBLIC-API`, or `doc:foundation:2026.12:ADR-PUBLIC-API`.

OWL-RL triples whose predicate contains `classifiedAs` or ends with `type` become assertions `red-rover:classifiedAs` with derivation `owl-rl`.

Findings are deduplicated by `(code, subject, statement)`. The hydrated graph and pointer are unused after that except for the policy audit, which reads `factoryRelease` from the pointer.

## Observations

Latest observation per `(subject, predicate)` for `ENVIRONMENT_ID`, skipping rows whose `product_id` is set and differs from the product.

`observe_once` runs cluster observe then decision observe.

Cluster observe runs only when `OBSERVE_CLUSTER` is true. It loads in-cluster config, then kubeconfig. It lists Deployments, Services, and Ingresses in `OBSERVE_NAMESPACE` (default `apps`). A Deployment is observed only when label `red-rover.io/knowledge-id` is set. Listener is `authenticated` when Ingress annotation or Deployment label `red-rover.io/auth` is set and not `none`; otherwise `unauthenticated`. Predicate is `red-rover:observedListener`. Product id is the third hub segment when the label starts with `doc:product:`. Any exception returns no rows.

Decision observe runs only when `STORE_BACKEND=clickhouse` and the store is `ClickHouseStore`. It reads up to 500 `audit.otel_logs` rows with `red-rover.record=audit`. Rows whose action is `reconcile` or whose resource does not start with `doc:` are skipped. Written predicate is `red-rover:observedDecision`. Any exception returns no rows.

Local Kubernetes sets `OBSERVE_CLUSTER=false`. Cluster sets `true` and mounts a ServiceAccount token on the runtime. Role `knowledge-runtime-observe` in namespace `acme` allows get, list, and watch on Deployments, Services, and Ingresses. `OBSERVE_NAMESPACE` is unset, so the process default remains `apps`.

## Policy audit

Each `reconciliation.policy` finding prints a JSON line and calls `emit_otlp_log` with:

- `red-rover.record=audit`
- `red-rover.subject=semantic-runtime`
- `red-rover.resource=<finding subject>`
- `red-rover.action=reconcile`
- `red-rover.decision=violation`
- `red-rover.policy_version=<factoryRelease>`

## Scratch

Default scratch is `/tmp/red-rover-graph`. Local profile uses `/tmp/oxigraph`. Cluster uses `/var/lib/oxigraph` on a 2Gi emptyDir. The runtime does not start an Oxigraph server. Scratch is a directory that is created and deleted around each recompute.
