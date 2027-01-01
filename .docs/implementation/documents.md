# Documents

`parse_document` turns a lake object into a `Document`. Keys that `parse_key` rejects return `None`.

## Frontmatter

The parser expects `---` YAML frontmatter. Missing frontmatter records finding `schema.envelope` and treats the whole file as body.

If the collection is not `product` and frontmatter `id` differs from the filename stem, finding `schema.identity` is recorded.

If frontmatter `type` is set and is neither the collection class nor a subclass of that class in the ontology, finding `schema.type` is recorded. Subclass walk follows `subclassOf`.

## Body

Level-2 headings split sections. Markdown tables under a heading become named row lists. Each table row becomes a child record:

- child local id `<parentLocal>.<row id or 1-based index>`
- child hub id `doc:<corpus>:<scope>:<childLocal>`
- fields: `parent`, `table`, `fields`

## Edges

Envelope keys other than `id`, `type`, `name`, `status`, `schemaVersion`, `labels` that hold lists are candidate predicates. `labels` is envelope metadata. It is not an asserted predicate and does not record `schema.closed`.

- A list key outside the allowed vocabulary records `schema.closed`.
- A list key in the asserted vocabulary but outside the merged ontology records `ontology.predicate`.
- Allowed keys become frontmatter edges.

A level-2 heading whose name is an allowed predicate contributes body edges from markdown links and bare `- token` lines.

When envelope and body name the same predicate and target, the envelope edge keeps the body site in `alsoFrom`. When the body names a target the envelope does not, finding `schema.conflict` is recorded and the body edge is dropped.

Wikilinks `[[token]]` anywhere in the body become `references` edges when that pair is new.

Markdown hrefs: `foundation:` tokens stay as written. A path ending in `product.md` is ignored. Other `.md` names drop the suffix.

## Labels

Parse resolves labels with `resolve_labels`: default labels for the address, then frontmatter `labels`. A string frontmatter value becomes a one-item list. Duplicates are dropped in first-seen order.

Default product labels:

- `rr:product:<productId>`
- `rr:product:<productId>:hub`
- `rr:product:<productId>:hub:<collection>`
- `rr:class:product`
- `rr:product:<productId>:registry:<kind>` when the collection is a registry kind

Default foundation labels:

- `rr:foundation`
- `rr:foundation:hub`
- `rr:foundation:hub:<collection>`
- `rr:class:internal`
- `rr:foundation:registry:<kind>` when the collection is a registry kind

`labels_for_hub` prefers a non-empty stored `labels` list. Otherwise it parses the record anchor key, then falls back to hub-id defaults. The hub-id fallback asks `parse_key` for the collection when the anchor key is recognized, including `product` for `product.md`. `ensure_record_labels` writes that list onto the record at read time when labels can be derived.

## Record shape

`Document.record(generation)` copies scalar envelope fields, then sets `id`, `type` from the collection class, `view`, `generation`, `anchor` (`bucket`, `key`, `versionId`, `contentHash`), table row lists, and `labels`.

`content_hash` is `sha256:` plus the SHA-256 of the raw file.

## Parse findings that do not hold publication

`schema.envelope`, `schema.identity`, `schema.type`, `schema.closed`, `ontology.predicate`, `schema.conflict`, and `reference.unresolved` stay on the manifest. Publication status becomes `ready_with_findings` when any finding exists and no hold code is present.

Hold codes are listed in [projector.md](projector.md).
