# Full-inventory contract validation

Grove owns registry and contract validation, not product implementation. Existing CI and `--repo` behavior are retained. The default network mode is the legacy 15-repository core subset, **not** a full account audit.

For the full owner estate, obtain an authorized GitHub repository inventory (all pages, owner-filtered, actual visibility), then retrieve each default-branch manifest with its Git blob digest. Store the capture in private operator-owned storage. A manifest that cannot be retrieved must remain null; do not manufacture a contract or treat an ambiguous 404 as confirmed absence.

The local capture format is a JSON object with schema `mermicorn.constellation.snapshot.v1`, owner `cyber-lazer-mermicorn`, integer `expected_counts` for public and private, and a nonempty `repositories` array. Each row has `name`, `visibility` (public/private), and `manifest` (null or an object with the exact UTF-8 `text` and Git SHA-1 `sha`). Counts must come from the separately captured inventory. The validator checks those counts, unique names, owner, and each manifest's Git blob digest, schema, repository ID, and visibility. Capture assertions and content hashes do not independently authenticate GitHub or prove inventory completeness.

```sh
python tools/validate_constellation.py --snapshot /private/path/snapshot.json --output /private/path/report.json
```

Exit 0: every captured repository contract validates. Exit 1: at least one invalid or unavailable manifest; the full row-level report is written. Exit 2: malformed capture or configuration. Private rows are pseudonymized in snapshot-mode output and their values are not reported; keep the input, outputs and detailed operator mapping private regardless. Never commit real snapshots or expose credentials.

The registry's Draft 7 schema keeps its existing structural compatibility and accepts the enumerated lane, status and proof values already emitted/accepted by the pinned Mega Boot producer (main `1201d2b5dc0562c49eec4e5d2bb2ff71f663824c`, schema blob `aa91994de19c12b1e98ee30bf0271fd2f46cc6f8`). This is enumeration compatibility, not an assertion that both schemas have identical structural constraints. Run `python -m pytest -q` for real schema, network-response and CLI capture tests.
