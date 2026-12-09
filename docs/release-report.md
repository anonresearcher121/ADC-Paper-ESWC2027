# ADC v0.2 — Technical validation report

## Artefact

The repository contains three populated ADCs (Iris, Digits and composite text), the datasets, the specification and external SHACL shapes, five separately signed checksum credentials, a Python reference implementation, and the reproducible technical validation suite. The composite corpus contains two separately addressable source collections from the same upstream scikit-learn package. It does not claim independent publishers or external endorsements.

## Recorded execution (9 December 2026)

| Outcome | Count |
|---|---:|
| PASS | 323 |
| FAIL | 0 |
| BLOCKED | 1 |
| Total | 324 |

The sole blocked case was the symlink-escape resolver test, because Windows denied symlink creation (WinError 1314). All 18 native SHACL cases produced their expected outcomes and all three complete ADCs passed the three-stage conformance gate. All four Croissant RecordSets loaded and their values were verified (150 Iris, 1,797 Digits, 6 toy-text and 8 other-text records; 1,961 total). The loader emitted non-fatal recommendations for optional `citeAs` metadata. All five release credentials verified. The deterministic exchange records one negotiation round followed by acceptance.

The environment used Python 3.14.5, RDFLib 7.6.0, pySHACL 0.40.2, mlcroissant 1.1.1, cryptography 46.0.4, scikit-learn 1.8.0, NumPy 2.3.5 and Pillow 12.3.0. See `../results/summary.json`, `../results/tests.csv`, native loader outputs and SHACL reports for evidence. Local temporary paths in the blocked diagnostic were redacted; test outcomes were not changed. The full console transcript is not included. Ledger counts include overlapping checks and expected rejections; they are not independent experiments. The separately recorded key-generation and value-oracle demonstrations are not included in the ledger total.

## Reproduction and scope

Follow the root [README](../README.md). The runner returns 0 for all pass, 1 for failures and 2 for blocked-only outcomes. The data, executable code, cards, vocabulary, shapes, credential bytes and recorded validation results are unchanged by documentation cleanup. The SHA-256 manifest was refreshed for edited documentation. No fresh native execution is asserted after the documentation cleanup.

See [implementation notes](implementation-notes.md) and [paper alignment](paper-alignment.md) for the implementation scope. This artefact demonstrates feasibility within the tested scope, not factual truth, comprehensive ODRL/VC conformance, universal interoperability, improved agent decision accuracy, or deployed A2A/MCP integration. See [licence and attribution notes](../LICENSE-NOTES.md) for the applicable review considerations.
