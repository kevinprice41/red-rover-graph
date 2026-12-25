# Semantic gateway

The gateway is the read API for the engine. Workbenches, product MCP servers, and agents call it on the cluster network. It serves governed knowledge for one environment, one product, and one generation. It does not write an edge, a document, or a finding.

## 1. Callers

| Caller | Where it runs | What it uses the gateway for |
| --- | --- | --- |
| Product MCP server and the workbench | Namespace `apps` | Records, typed walks, findings, document bytes |
| Agent worker | Namespace `agents` | The same tools, including `query_registry` and `get_registry_entry` |
| Domain service | Namespace `apps` | A finding or a record when a workflow needs design context |

There is no public ingress. The service is `semantic-gateway.knowledge.svc:8080`.

A caller presents a bearer token from realm `red-rover`. The gateway checks the issuer, the environment claim, and that the token’s product scope includes the product in the request. Tokens are not written to logs.

## 2. Interfaces

| Interface | Role |
| --- | --- |
| MCP | `POST /mcp` with `tools/list` and `tools/call` |
| REST | `POST /v1/tools/{tool}` |
| SPARQL | `POST /v1/sparql` |
| JSON-LD | The body of `get_context` |

The four interfaces enforce the same scope.

## 3. Tools

| Tool | Returns |
| --- | --- |
| `get_document` | Record plus, on request, the Markdown bytes |
| `get_structure` | The record’s tables only |
| `get_neighborhood` | Typed traverse, default 2 hops, vocabulary filter |
| `traverse` | One predicate, optional transitive walk for `dependsOn` |
| `continue_in_foundation` | The foundation or platform record at a cross-view edge |
| `get_symbol` | Implementation record and `implements` edges |
| `coverage` | Unmet requirements, unapplied decisions, digest mismatches |
| `get_validation` | Manifest findings plus derived findings when ready |
| `get_context` | JSON-LD of the document, its one-hop neighborhood, and findings |
| `query_sparql` | Read-only query on the hydrated generation |
| `search` | Lexical hits on projected chunks. Optional `stage` and `collection` limit the hits |
| `query_registry` | Registry entries visible in the requested scope. Platform scope needs no product. Customer scope needs `productId`. Optional `stage` keeps the kinds that stage may use |
| `get_registry_entry` | One registry record in that same scope, with `harnessId` and registry edges |
| `query_stage` | Hub documents in one SDLC stage: `discovery`, `design`, or `architecture` |
| `get_ontology` | Foundation ontology for the pinned factory release plus industry, client, and product ontology object versions and the versions those objects cite. Foundation terms are marked immutable. See [ontology.md](ontology.md) |
| `analyze_impact` | Connected entities and edges reachable from one hub id, grouped by view |
| `get_provenance` | Document anchor, generation ontology pins, and finding evidence for one hub id |

`get_validation` returns `derived: pending` when the validation row is missing or older than `publishedAt`. Asserted tools do not wait on the runtime.

`projectionVersion` is on every response.

## 4. SPARQL

`query_sparql` accepts `SELECT`, `ASK`, and `CONSTRUCT`. `INSERT`, `DELETE`, `LOAD`, `CLEAR`, `DROP`, and `SERVICE` are rejected.

The result is capped at 1000 solutions. CONSTRUCT returns triples. It does not write them.

## 5. JSON-LD

```json
{
  "@id": "doc:product:{productId}:FLOW-01",
  "@type": "DesignFlow",
  "name": "Carry out the required behavior",
  "view": "product",
  "generation": 1,
  "projectionVersion": 1,
  "specifies": ["doc:product:{productId}:REQ-01"],
  "findings": []
}
```

## 6. Authorization

| Check | Effect |
| --- | --- |
| Token audience and issuer | Reject the call |
| Environment claim matches this cluster | Reject the call |
| Product scope includes the requested product | Reject the call |
| Registry query scope matches the bands the caller may read | Customer entries stay hidden until `productId` is in scope |
| Generation is current or an older named generation | A future generation is invisible |
| Tool is one of the read tools | Any other method is rejected |

Local runs set `REQUIRE_AUTH=false`. The cluster sets `REQUIRE_AUTH=true`.

## 7. What the gateway refuses

| Request | Response |
| --- | --- |
| Assert an edge or write a document | Rejected |
| Traverse without a vocabulary filter | Rejected |
| SPARQL update or federated `SERVICE` | Rejected |
| A product id the token cannot read | Rejected |
| Derived triples as if they were asserted edges | They appear under `findings`. They are absent from `get_neighborhood` |
