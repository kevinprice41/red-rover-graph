# Knowledge registry

The graph is the ontology and the knowledge graph for design and build. It is also the registry of components, agents, skills, and solutions that agents in the harness may discover. Documents on the lake remain the authority. The projector writes the registry as ordinary hub records. The gateway is the read path.

The harness keeps a second registry: the executable working set a run may pin and dispatch. The two registries share names through `harnessId`. They do not share a write path.

![Three views](visuals/three-views.svg)

## 1. What the registry holds

The authority is the hub `registry/` section. The folder layout matches the harness registry. The projector reads those Markdown documents and writes the graph. Existing `components/`, `design-system/`, `stack/`, and `contracts/` documents still project as registry entries.

The registry is organized in the same three bands as the hub:

| Band | Layer | Path | True when |
| --- | --- | --- | --- |
| Factory | `foundation` | `foundation/{factoryRelease}/registry/` | The product pins that factory release |
| Installed | `foundation` | `foundation/platform/{platformRevision}/registry/` | This environment installed that solution |
| Solution | `customer` | `products/{productId}/registry/` | The entry was built for that customer solution |

| Kind | Classes | Where the documents live |
| --- | --- | --- |
| `component` | `Component` | `registry/components/`, and the older `design-system/` and `components/` collections |
| `agent` | `Agent` | `registry/agents/` |
| `skill` | `Skill` | `registry/skills/` |
| `tool` | `Tool` | `registry/tools/`. An agent names the tools it may use. Publishing a tool does not give it to every agent |
| `workflow` | `RegistryWorkflow` | `registry/workflows/` |
| `script` | `Script` | `registry/scripts/` |
| `solution` | `Capability` | `registry/solutions/`, factory `stack/`, platform revision `contracts/` |

A factory entry is true for every product pinned to that release. A customer entry is true for that product. An installed entry is true when this environment installed that contract or platform tool. An environment without EKS has no `PLAT-EKS`. An environment without Bedrock has no `TOL-BEDROCK-INVOKE`.

`harnessId` on the record names the executable capability, when one exists. `AGT-RESEARCH` carries `harnessId: research.agent`. A product component carries the harness id the run may select. The gateway returns that field. The planner still pins `research.agent@1.0.0` from the harness registry before dispatch.

## 2. Weave

| Predicate | From | To | Read as |
| --- | --- | --- | --- |
| `extends` | Component | Component | the product component uses this design-system component |
| `uses` | DesignFlow | Component | the flow mounts this component |
| `realizes` | Component | Specification | the component realizes this specification |
| `employs` | Agent, Workflow, RegistryWorkflow | Skill | the agent or workflow loads this skill |
| `enhances` | Skill | Agent, Workflow, RegistryWorkflow | the skill attaches instruction to that capability |
| `maySelect` | Agent | Component | the agent may name this component |
| `permits` | Agent, RegistryWorkflow, Script | Tool, Script | the capability may call this tool or script |
| `references` | Skill | Skill | the skill imports another skill |
| `dependsOn` | Capability | Capability | the capability needs the other capability |
| `usesTechnology` | Service, Specification, Component | Capability | the work uses this installed capability |

A skill document holds the instruction text. The harness skill of the same `harnessId` is the copy loaded into a `think` or `agent` step. The gateway read is what retrieves the hub instruction and the citations.

## 3. Reads

The registry bands are the query scope. A caller sees the bands that scope allows.

| Query scope | How it is named | What it may return |
| --- | --- | --- |
| Foundation | No `productId`, or `scope=foundation` | Factory and installed entries for this environment |
| Factory | `scope=factory` | Factory entries. With `productId`, only the pinned factory release |
| Installed | `scope=installed` | Installed entries. With `productId`, only the pinned platform revision |
| Product | `productId` | Factory and installed entries for that product’s pin, plus that product’s solution entries |
| Customer | `productId` and `scope=customer` | That product’s solution entries |

A token whose product scope omits the named product is rejected. A foundation-only token may query the platform scope. It may not name a product. Customer entries stay invisible until the query names that product.

| Need | Tool |
| --- | --- |
| List or search registry entries | `query_registry` with optional `scope`, `kind`, `layer`, `band`, `stage`, and `query` |
| One entry, its record, and registry edges | `get_registry_entry` in the same scope |
| The Markdown instruction | `get_document` with `includeBody` |
| A foundation skill or primitive named by a product agent | `continue_in_foundation` on `employs`, `enhances`, `maySelect`, or `extends` |

Each entry carries `layer` (`platform` or `customer`) and `band` (`factory`, `installed`, or `solution`). A factory agent also carries `stage` (`discovery`, `design`, or `architecture`). A query that names a stage returns entries for that stage and unstaged entries whose kind the stage may use. A superseded entry is omitted. Search hits are discovery. A run still pins a harness version before it executes.

```json
{
  "productId": "{productId}",
  "scope": "customer",
  "kind": "component",
  "query": "status"
}
```

## 4. Authority

| Object | Writer | A reader treats it as |
| --- | --- | --- |
| Registry hub document | Platform publisher or product document service | The bytes a generation cited |
| Projected registry record | Projector | The asserted registry for that generation |
| Harness capability document | Registry publisher in namespace `agents` | The version a run may dispatch |
| Session selection | Session service | What this caller chose in this run |

An author writes a hub document under `registry/`. The projector publishes it. The next `query_registry` call sees it. The harness JSON registry is the executable copy a run pins. It is not the source of the graph.

## 5. What this registry refuses

| Request | Response |
| --- | --- |
| Treat a harness search hit as a hub registry entry | The planner pins a harness version. The citation stays the hub id |
| Write a registry row through the gateway | Rejected. The gateway is read-only |
| List another product’s agents or components | Rejected by product scope |
| Query customer entries with no product | Rejected. Platform scope returns factory and installed entries only |
| Read a customer entry outside the named product | Rejected. The entry is outside the requested scope |
| Select a component the registry does not contain | The agent queries again, or the step fails closed |
