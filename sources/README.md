# Source manifests and download cache

Run `make setup` once, then `make download` from the repository root to
acquire the raw inputs listed in this directory. The command verifies each
file against its pinned SHA-256 digest and reuses a matching cached file.
For registered sources, it also runs the adapter and reports the number of
rows returned. A source without a registered adapter receives SHA-256
verification only. The command reports blocked historical sources and
exits with an error if any selected source fails. The cache holds the
original pinned bytes, including files that fail schema validation.

The two blocked historical inputs are `ilo-2025-10-23` and
`wdi-historical`. To explicitly acquire the 12 December 2026 ILOSTAT
snapshot and the 2 July 2025 WDI archive as substitutes alongside the five
available inputs, run

```sh
make download-with-substitutes
```

To verify those seven cached files without opening a network or local
source URI, run

```sh
uv run --offline --no-sync python download_inputs.py --offline \
  barro-lee-v2.2 hdr-2025 wbl-2024-v1 wgi-2024 wpp-2024 ilo-2026-12-12 wdi-2025-07-02
```

Pass one or more source IDs after `download_inputs.py` to select individual
inputs. With no IDs, including in offline mode, the command selects all
raw manifests, so historical blocks still produce a failure.
Reference sources require explicit selection by ID and are separate from
both Make targets. The command labels substitute selections in its output
and caches them in `data/substitute/`.
Keep the blocked historical source as a separate `kind = "raw"` manifest
with its own ID and reason. Use substitute payloads only for local research
where provider terms permit it, credit the provider, and keep the payloads
out of Git and other distribution channels.

Use `--manifest-dir` and `--data-dir` to override the repository's `sources/`
and `data/` directories.

Put each source in a separate `<source-id>.toml` file. Source IDs and
versions start with an alphanumeric character and may also contain dots,
underscores, hyphens and plus signs. Use distinct source IDs for separately
acquired files. Each downloadable entry has five fields.

| Field | Value |
| --- | --- |
| `kind` | `raw` for panel-building inputs, `reference` for optional comparison inputs, or `substitute` for an explicitly selected alternative release |
| `version` | The pinned release, snapshot date, or other confirmed vintage |
| `url` | The HTTPS URL for that vintage, or an absolute `file:///…` URI for an authorized local copy |
| `sha256` | The expected 64-character lowercase hexadecimal digest of the published file |
| `filename` | The plain basename under which the downloaded bytes will be cached |

When a vintage is unavailable, use `kind` and a `blocked` string explaining the
specific reason. Include `version` when the required vintage is known. Omit
`url`, `sha256` and `filename` until the payload is confirmed. A missing
vintage receives no fallback to another release.

Verified files live at `data/<kind>/<source-id>/<version>/<filename>`. Downloads
are staged in the same directory as the destination and atomically moved into
place after verification. An interrupted or invalid download leaves any prior
cache entry intact. The replication-ready panel belongs in `data/processed/`
and is produced separately from acquisition. Keep local data outside Git.
