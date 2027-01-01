# Lake

The lake is the document authority. `open_lake` returns `S3Lake` when `FOUNDATION_BUCKET` or `PRODUCT_BUCKET` is set, otherwise `FilesystemLake(LAKE_ROOT)`.

## Shared operations

`Lake` defines `list_keys`, `get`, `put`, `read_json`, and `write_json`. `documents()` walks `documentation/foundation/` and `documentation/products/` and yields objects whose keys parse as hub documents. `foreign_keys()` lists markdown keys under those prefixes that `is_foreign_key` accepts.

Projection JSON is written with `write_json`, which dumps indented sorted JSON and a trailing newline.

## Filesystem lake

Keys map to `LAKE_ROOT / key`. `list_keys` recursively lists files whose relative path starts with the prefix.

`get`:

- Reads the live file, or a snapshot under `.hydration/blobs/<sha256(key)>/<digest>` when `version_id` is a `sha256:` hex digest.
- Rejects any other non-`local` version id.
- Computes `version_id` as `sha256:` plus the content digest.
- On an unversioned read of a non-projection key, writes the snapshot if it is missing.

`put` writes atomically through a temp file and `os.replace`, and returns the content digest.

The filesystem lake bucket name on every object is `local`.

## S3 lake

If only one bucket env is set, the other falls back to that name.

| Key prefix | Bucket |
| --- | --- |
| `documentation/products/` | product bucket |
| everything else, including foundation, platform, clients, industries, and projections | foundation bucket |

`list_keys` pages `list_objects_v2`. `get` uses `VersionId` when the caller passes one. Missing keys return `None` for `NoSuchKey` or `404`. Other errors raise. Version id falls back to `null` when the bucket has no version.

`put` sets `ContentType` to `application/json` for `.json` keys and `text/plain` otherwise. It returns the S3 version id or `null`.

`s3_client` uses `AWS_ENDPOINT_URL` or `S3_ENDPOINT_URL`. When either is set, addressing is path-style. Local Kubernetes points this at MinIO `http://host.rancher-desktop.internal:9000`.

## Watch inventory

Filesystem watch inventories `documentation/foundation`, `products`, `industries`, and `clients`. Source files are `.md`, `.yaml`, and `.ttl`, excluding `README.md`, hidden path segments, and `reference` under those bands.

S3 projection does not watch. It consumes SQS or sleeps.

## Projection keys

All projection reads and writes use the hardcoded prefix `documentation/projections/`. `PROJECTIONS_PREFIX` is not consulted.

| Object | Key |
| --- | --- |
| Current pointer | `documentation/projections/<corpus>/<scope>/current.json` |
| Held attempt | `documentation/projections/<corpus>/<scope>/held.json` |
| In-flight generation | `documentation/projections/<corpus>/<scope>/attempt.json` |
| Generation files | `documentation/projections/<corpus>/<scope>/<generation>/{records,links,chunks}.ndjson`, `ontology.json`, `manifest.json` |

Corpus values are `foundation`, `platform`, and `product`.
