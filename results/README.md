# Validation evidence — 9 December 2026

The recorded Windows execution yielded 323 PASS, 0 FAIL and 1 BLOCKED across 324 ledger checks. The sole blocked case is the symlink-escape resolver test (Windows error 1314). All native-dependent checks were evaluated successfully. The summary and CSV ledger agree; identifying local temporary paths were redacted in the blocked diagnostic without changing outcomes. Other current-result files are retained byte-for-byte.

The machine-readable ledger, native loader log and SHACL reports document the run; a full console transcript is not included. Standalone key-generation, encrypted-key export and value-oracle outputs are separate demonstrations, not additional checks in the current ledger.

`native-gate.log` records non-fatal recommendations to include Croissant `citeAs`; no loading failures occurred. `native-value-oracle.log` is a separate synthetic-input test, not evidence of native loading. The actual native loader results are in `native-croissant.json`.
