# Identity

Hub documents are addressed by lake key. `parse_key` returns an `Address` or `None` for a skippable object.

Hub id: `doc:<corpus>:<scope>:<localId>`.

URN: `urn:red-rover:<hubId>`.

## Skip rules

- Any `README.md` whose filename is `README.md` returns `None`.
- Keys under `documentation/projections/` return `None`.
- Foundation ontology paths and `manifest.yaml` return `None`.
- Unknown collections return `None`.

`is_foreign_key` is true for a `.md` key under `documentation/` that is not a projection, README, `manifest.yaml`, ontology path, and does not parse.

## Foundation grammar

| Key | Class | Scope | Namespace |
| --- | --- | --- | --- |
| `documentation/foundation/<release>/<collection>/<id>.md` | see foundation collections | release | `foundation-<release>` |
| `documentation/foundation/<release>/registry/<kind>/<id>.md` | registry class | release | `foundation-<release>` |
| `documentation/foundation/platform/<revision>/contracts/<id>.md` | `Capability` | revision | `platform-<revision>` |
| `documentation/foundation/platform/<revision>/registry/<kind>/<id>.md` | registry class | revision | `platform-<revision>` |

Foundation collections:

| Collection | Class |
| --- | --- |
| `decisions` | `Decision` |
| `stack` | `Capability` |
| `sdlc` | `Workflow` |
| `design-system` | `Component` |
| `contracts` | `Capability` |

Foundation registry collections: `components` Component, `agents` Agent, `skills` Skill, `solutions` Capability, `tools` Tool, `workflows` RegistryWorkflow, `scripts` Script.

## Product grammar

| Key | Class | Scope | Namespace |
| --- | --- | --- | --- |
| `documentation/products/<product>/product.md` | `Product` | product id | `product-<product>` |
| `documentation/products/<product>/registry/<kind>/<id>.md` | registry class | product id | `product-<product>` |
| `documentation/products/<product>/<collection>/<id>.md` | see product collections | product id | `product-<product>` |

Product collections include world (`clients`, `industries`, `policies`, `organizations`, `groups`, `users`, `roles`, `permissions`), product (`features`, `objectives`, `journeys`, `interactions`, `preferences`, `outcomes`, `discovery`, `evidence`, `requirements`, `product-design`), design (`design-system` as `DesignSystem`, `components`, `domain`, `services`, `architecture` as `Decision`, `specifications`, `interfaces`, `work`), and runtime (`implementations`, `verifications`, `changes`, `releases`, `observations`).

Product registry collections omit `solutions`.

## Views

`view_for(class_name, corpus)`:

| Condition | View |
| --- | --- |
| Agent, Skill, Tool, RegistryWorkflow, Script | `design` on product corpus, otherwise `foundation` |
| Component on non-product corpus | `foundation` |
| Foundation classes on non-product corpus | `foundation` |
| World classes | `world` |
| Runtime classes | `runtime` |
| Product classes | `product` |
| Product Decision | `design` |
| anything else | `design` |

World classes: Client, Industry, Policy, Actor, Organization, Group, User, Role, Permission.

## Predicates

Asserted predicates are the closed vocabulary in `ASSERTED_PREDICATES`. Derived predicates are `red-rover:violates`, `red-rover:observedListener`, `red-rover:observedDecision`, `red-rover:classifiedAs`.

Transitive walk predicate: `dependsOn`.

Foundation hops used by `continue_in_foundation` and hold code `reference.foundation`: `conformsTo`, `usesTechnology`, `extends`, `constrainedBy`, `constrains`, `deployedTo`, `employs`, `enhances`, `maySelect`, `permits`.

## Store keys

| Kind | Key |
| --- | --- |
| Record | `<id>#record#<generation>` |
| Edge | `<subject>#edge#<predicate>#<object>#<generation>` |
| Child | `<parent>#child#<childId>#<generation>` |
| Chunk | `<id>#knowledge#<generation>` |
| Code | `<id>#<generation>` in memory |

## Registry kinds

| Kind | Classes |
| --- | --- |
| `component` | Component |
| `agent` | Agent |
| `skill` | Skill |
| `solution` | Capability |
| `tool` | Tool |
| `workflow` | RegistryWorkflow |
| `script` | Script |
