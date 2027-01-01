# 002 Product root stage collection

| Field | Value |
| --- | --- |
| sequence | `002` |
| date | 2027-01-01 |
| title | Product root stage collection |
| supersedes | none |
| baseline | [`.docs/implementation/`](../../implementation/README.md) on `main` after [`001`](../001/README.md) |
| repository | `red-rover-graph` |
| status | implemented |

Repository history: [`../README.md`](../README.md).

## Requirements artifacts

- User request, 2027-01-01: evaluate [red-rover-graph pull request 1](https://github.com/kevinprice41/red-rover-graph/pull/1), produce a technical design that accommodates those changes, then implement from that design
- Pull request 1, Jeff Willert, branch `fix/product-root-stage`: [Return the requested product root in Graph stage queries](https://github.com/kevinprice41/red-rover-graph/pull/1)
- Pull request 1 reproduction notes at commit `e02e231`: `.docs/product-root-stage.md` on `fix/product-root-stage`
- Pull request 1 proposed change: resolve collection with `parse_key()` and `Address.collection`, keep existing fallbacks, and add a Product B `query_stage` regression
- Current identity, stage, gateway, and label pages under [`.docs/implementation/`](../../implementation/README.md)
- Prior enhancement [`001` Query claim filtering](../001/design.md)

## Documents

| Document | Contents |
| --- | --- |
| [design.md](design.md) | Product-root collection resolve, stage and search filters, label fallback, tests, lint |

This enhancement stays in `red-rover-graph`. Stage contracts, hub identity grammar, and `001` claim filtering stay as they are. Pull request 1 is the requirements source. It is not the implementation branch: that branch conflicts with current `main`, and this design is the review artifact before any code change.
