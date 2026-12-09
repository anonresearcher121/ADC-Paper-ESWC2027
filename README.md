# Agentic Data Cards (ADC)

**A semantic metadata architecture for agent-to-agent dataset exchange**  
Research artefact • ADC application profile v0.2 • December 2026

This repository accompanies the paper *Agentic Data Cards: A Semantic Metadata Architecture for Agent-to-Agent Dataset Exchange*. It contains the RDF/JSON-LD application profile, a Python reference implementation, three fully populated example ADCs, their actual data and signed credential sidecars, and a reproducible technical validation suite. It is intended to demonstrate the feasibility of the semantic architecture in the paper, not that agents using ADCs outperform other approaches.

## 1. Start here

The ADC describes **one identified principal dataset**. That dataset may be a composition of multiple source datasets. All three examples use the same v0.2 application profile. Each includes the envelope, structural metadata (DCAT 3 and Croissant 1.1), qualitative context (Web Annotation Data Model), quality measurements (DQV), usage policies (ODRL), credential references (VC Data Model 2.0), and cross-layer provenance (PROV-O). The examples deliberately exercise the optional components; they do not make all such components mandatory for ADC conformance.

| Example | Principal dataset | Modality and organisation | Records | Signed checksum credentials |
|---|---|---|---:|---:|
| [01 — Iris](examples/iris.adc.jsonld) | scikit-learn Iris CSV derivative | Tabular; 1 RecordSet, 5 fields | 150 | 1 |
| [02 — Digits](examples/digits.adc.jsonld) | scikit-learn handwritten Digits PNG derivative | Images; 1 archive, 1 FileSet, 1 RecordSet | 1,797 | 1 |
| [03 — Composite text](examples/text.adc.jsonld) | Dataset-description document corpus | Text; 2 materialised source datasets, 2 CSV resources, 2 RecordSets, combined ZIP distribution | 14 (6 + 8) | 3 |

There are three principal ADCs and four principal RecordSets, totalling 1,961 records. Source dataset descriptions within the composite are not additional ADC envelopes. `frozen/` and `fixtures/previous/` contain regression fixtures, not further full worked examples. The example ADCs use distinct revision identifiers. The two source collections within the third example originate from the **same** upstream scikit-learn package and are separately addressable datasets, not independently published or independently licensed corpora.

### Repository navigation

```text
.
├── README.md                       this guide
├── examples/                       three complete ADCs (start here)
│   ├── iris.adc.jsonld
│   ├── digits.adc.jsonld
│   └── text.adc.jsonld
├── datasets/                       data, original source attribution and notices
│   ├── digits.zip                  1,797 PNGs
│   ├── text-toy.csv                source dataset A (6 documents)
│   ├── text-other.csv              source dataset B (8 documents)
│   └── text-corpus.zip             combined distribution and licence notice
├── credentials/                    signed VC/JWS tokens, readable payloads, public keys
├── frozen/                         normative v0.2 specification and regression fixtures
│   ├── SPECIFICATION.md
│   ├── adc-vocabulary.ttl
│   ├── context.json
│   ├── adc-shapes.ttl
│   └── iris.csv                    original immutable data file
├── fixtures/previous/              previous Digits and text ADCs for regression comparison
├── projections/                    derived Croissant documents (not ADCs)
├── docs/                           paper alignment and implementation notes
├── results/                        current run ledger, measurements, query and credential outputs
├── bundle-map.json                 explicit IRI-to-local-file mapping
├── MANIFEST.sha256                 immutable-file integrity manifest
├── requirements.txt                pinned environment for full reproduction
├── validate_adc.py                 three-stage conformance CLI
├── verify_credentials.py            bounded VC signature/scope/digest verifier CLI
├── demo_keys.py                    generate a new local signing key and sample credential
├── demo_exchange.py                illustrative single-negotiation exchange
├── run_tests.py                    complete technical validation runner
└── .github/workflows/validate.yml  optional manually triggered full GitHub Actions run
```

Additional support modules: `runtime.py` (bundle resolution, bounded policy evaluation, signature utilities), `preflight_erratum.py` (document guard), `project.py` and `project_native.py` (Croissant projection), `native_gate.py` (actual MLCommons loading), `native_values.py` (record-value comparison), `release_checks.py` (release-specific regressions), `test_native_values.py` (oracle-only tests), `check_bundle.py` (hash verification) and `build_examples.py` (metadata and credential construction for the release, not needed for a normal rerun). See [paper alignment](docs/paper-alignment.md) and [implementation notes](docs/implementation-notes.md).

## 2. Quick start and reproduce

Python 3.14 is recommended to reproduce the recorded Windows environment (3.14.5); install the pinned dependencies together in a clean virtual environment. No LLM, API key, database, cloud service or private key is required. Installation needs access to Python packages; tests use bundled data and a local loopback server for native loading. Do not regenerate the dataset files or cards merely to run the suite.

**Windows (PowerShell):**

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m pip check
.\.venv\Scripts\python.exe -X utf8 check_bundle.py
.\.venv\Scripts\python.exe -X utf8 run_tests.py
.\.venv\Scripts\python.exe -X utf8 test_native_values.py
```

**Linux / macOS:**

```bash
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python -m pip check
.venv/bin/python -X utf8 check_bundle.py
.venv/bin/python -X utf8 run_tests.py
.venv/bin/python -X utf8 test_native_values.py
```

Run from the repository root. `run_tests.py` exits **0** for all pass, **1** for failures, and **2** when no assertions failed but some checks were not evaluated (blocked). Always inspect `results/summary.json` and `results/tests.csv` rather than assuming a process that printed some passing checks completed the full validation. A Windows symlink creation restriction can block one resolver test; it does not justify running the process with elevated privileges. On a host where all dependencies are installed and symlinks are supported, all 324 ledger checks are expected to run. The exact outcome must be established by execution. Optional GitHub Actions workflow can be triggered manually from the Actions tab after upload.

## 3. Work with individual ADCs

The following commands assume the virtual environment is active; replace `python` with its path above if not.

```bash
python -X utf8 validate_adc.py examples/iris.adc.jsonld
python -X utf8 validate_adc.py examples/digits.adc.jsonld
python -X utf8 validate_adc.py examples/text.adc.jsonld
python -X utf8 verify_credentials.py examples/iris.adc.jsonld
python -X utf8 verify_credentials.py examples/digits.adc.jsonld
python -X utf8 verify_credentials.py examples/text.adc.jsonld
python -X utf8 native_gate.py
python -X utf8 demo_exchange.py
```

`validate_adc.py` executes document preflight, then the external SHACL Core graph using pySHACL (no inference or imports), then additional DQV consistency checks. Its exit status is 0 (pass), 1 (non-conformant), 2 (blocked). A missing engine is never reported as a pass. This conformance gate does not verify the truth of the metadata, data integrity, legal compliance, issuer authority, or suitability. Those are separate operations. The `frozen/adc-empty.jsonld` template should fail; `frozen/adc-minimal.jsonld` is a minimal positive fixture. The frozen parser is a regression component; use the active guarded validator above.

The native projection selects the principal dataset, retains its Croissant structural resources and adapts the context for the pinned MLCommons loader. It is not a conversion of the entire ADC into a native Croissant document. The example distribution access IRIs intentionally use `example.org` and the local map; `native_gate.py` temporarily substitutes allowlisted loopback URLs with filenames so that the library can actually retrieve the data. Do not attempt to load the static projection by fetching the example.org URLs from the public Web. The gate compares every loaded record's fields, image pixels, labels and text to the actual bytes, and saves `results/native-croissant.json` upon execution. `test_native_values.py` tests the comparison function with locally constructed valid and mutated records; it is not a substitute for native loading.

### Composite dataset and provenance

The third ADC deliberately illustrates the one-card/one-principal-dataset rule while describing two source datasets:

```text
text-corpus (principal dcat:Dataset / sc:Dataset)
  ├── prov:wasDerivedFrom ──► toy description dataset (6 records)
  ├── prov:wasDerivedFrom ──► other description dataset (8 records)
  ├── prov:wasGeneratedBy ──► construction/export activity
  │                           └── prov:used ──► both source datasets
  ├── dct:hasPart ──────────► both source datasets
  ├── cr:recordSet ─────────► toy RecordSet  ── prov:wasDerivedFrom ──► toy source
  ├── cr:recordSet ─────────► other RecordSet ─ prov:wasDerivedFrom ──► other source
  └── dcat:distribution ────► text-corpus.zip
```

Each source has its own `dcat:Distribution` referencing a materialised CSV. Each row contains its original source-document IRI. The tests compare exact source membership and text content to the installed upstream description files; the archive contains byte-identical CSVs. There are independent DQV measurements for the two subsets, source-resource-specific policies and checksum attestations for the archive and both source CSVs. A provenance edge alone is not proof of source membership; the materialised data and verification provide the evidence.

## 4. Attestations and keys

The repository contains five real, independently signed compact JWS tokens using the frozen demonstration profile (Ed25519; JOSE `alg=EdDSA`, `typ=vc+jwt`). The credential payload follows the VC 2.0 data model with SPDX SHA-256 checksum claims. A credential identifies the exact distribution it attests to, not the entirety of the evolving ADC or the fitness of its dataset. Each card references its separate credential with `adc:credential`; a local `sc:contentUrl` points to the immutable signed bytes via the bundle map.

| Signed token | Scope |
|---|---|
| `iris-1.vc.jwt` | Iris CSV distribution |
| `digits-1.vc.jwt` | Digits ZIP distribution |
| `text-1.vc.jwt` | Composite ZIP distribution |
| `text-2.vc.jwt` | Toy source CSV distribution |
| `text-3.vc.jwt` | Other source CSV distribution |

Each has an adjacent `.payload.json` inspection copy. **Only the compact signed token is the secured credential**; a decoded JSON payload is not independently secured. The package contains `demo-public-key.pem`, `demo-public-key.jwk.json`, and a pinned `demo-trust-anchor.json`. They demonstrate the public half of a signing key pair. The verifier uses the recipient's configured anchor rather than trusting an arbitrary key supplied inside a card. The default evaluation instant is fixed at the release test time (2026-12-09 13:30 UTC); specify `--at` to test another timezone-aware instant.

The key is a **digital signing key, not a data-encryption key**. Signatures support integrity and issuer-key binding; they do not make datasets confidential, prove that an issuer is independently trustworthy, or establish every claim in the card. The bounded verifier checks the supported algorithm/header, signature, issuer, key, credential ID, subject, validity and digest. Unsupported credential status or schema mechanisms are unresolved. It is not a full VC/JOSE implementation or a third-party assurance service. The older `EdDSA` algorithm identifier is retained for compatibility with the frozen v0.2 demonstration; evaluate current algorithm requirements before a production deployment.

### Generate your own local demonstration key

```bash
python -X utf8 demo_keys.py
```

This generates a fresh Ed25519 private key in memory, issues a new scratch Iris checksum credential, verifies it with its public key, and prints the public trust anchor and signed token. It does not overwrite any release examples. To demonstrate password encryption of a **private key file at rest** (not dataset encryption), optionally run:

```bash
python -X utf8 demo_keys.py --output-dir local-keys
```

The script prompts for a password, creates a password-encrypted PKCS#8 PEM and its public counterpart in a new directory, and checks reload and signature verification. `local-keys/` is ignored by Git; never upload it or any production/private key. No private key for the release issuer is retained or distributed. The original tokens can be verified indefinitely with the supplied public key within the supported profile and validity conditions; they cannot be re-signed with that original private key. Do not change token bytes, data bytes or the published trust anchor. For a new set of signed cards, use a new versioned release and issuer identity, regenerate and verify all associated artefacts in a separate copy, and update the evaluation time and manifest. `build_examples.py` retains the actual generation logic but refuses to overwrite existing published cards. It is not required for reproducibility of validation.

## 5. Technical validation and evidence

The suite combines positive, negative and open-world cases. A passing negative case means the expected rejection occurred. A passing well-formed false claim or unknown optional evidence case deliberately demonstrates the limits of conformance. Counts include overlapping checks and should not be interpreted as independent experiments or a measure of agent accuracy.

| Test group | What is tested |
|---|---|
| Document and SHACL conformance | Minimum envelope, shared IDs, aliases, missing or invalid metadata, malformed JSON-LD, open shapes, optional resources, and additional consistency checks |
| Semantic interoperability | RDF graph round-trip isomorphism and SPARQL queries spanning multiple vocabularies |
| Croissant projection and loading | Field IDs, extraction relationships, namespace adaptation, native record counts and exact field values |
| Data and provenance | Mapped access, hashes, extraction, original Iris and Digits labels/content, text membership and exact source content, archive identity, composite construction links |
| DQV | Nine independently recomputed measurements against actual resources |
| ODRL | Exact-action permissions/prohibitions, attribution duty plans and temporal boundaries in the bounded evaluator; conservative unresolved outcomes for unsupported or absent evidence |
| VC and integrity | Five release signatures and bound distributions, altered data, altered signature, wrong key/issuer/ID/subject, pre-issuance checks; inherited expiry/status/header negative fixtures |
| Resolver | Absolute allowlisted IRIs, traversal, unmapped resources, media/digest errors and out-of-root symlink rejection |
| Figure 3 | Deterministic missing-provenance negotiation, metadata-only revision and re-evaluation. Acceptance requires the actual conformance gate. No live A2A/MCP or LLM interaction is claimed. |

### Current status (9 December 2026)

The supplied Windows execution of `run_tests.py` recorded **323 PASS, 0 FAIL, 1 BLOCKED** across 324 ledger checks. All 18 native SHACL cases produced their expected outcomes; all three complete ADCs passed the three-stage conformance gate. MLCommons Croissant loaded all four RecordSets (150 Iris, 1,797 Digits, 6 toy-text and 8 other-text records; 1,961 total), with all record values verified. All five release credentials verified, and the illustrative exchange ended in `Accept` after exactly one negotiation round. The sole blocked check was the symlink-escape resolver test because Windows denied symlink creation (WinError 1314); it was not evaluated and is not counted as a pass. Native Croissant issued non-fatal recommendations for optional `citeAs` metadata. No failed assertions were reported.

The execution used Python 3.14.5, RDFLib 7.6.0, pySHACL 0.40.2, mlcroissant 1.1.1, cryptography 46.0.4, scikit-learn 1.8.0, NumPy 2.3.5 and Pillow 12.3.0. The expected runner exit status with one blocked check is 2, not 0; this does not indicate a failed assertion. The current ledger and summary agree. Only identifying local temporary paths have been redacted from the blocked diagnostic. See `results/README.md` for evidence provenance and log handling.

The manifest, eight native-record oracle tests and local key-generation/encrypted-key-export checks are separate evidence and are not added to the current ledger.

### Reading the outputs

- `results/summary.json`: environment, grouped counts and every blocked or failed check.
- `results/tests.csv`: expected and observed outcomes of each check; `results/README.md`: evidence provenance.
- `results/quality-measurements.csv`: numerator, denominator, reported and recomputed metric values.
- `results/queries.json`: actual SPARQL queries and returned bindings.
- `results/credential-verification.json`: five actual verification outcomes and subject scope.
- `results/exchange-transcript.json`: the illustrative one-round negotiation trace.
- `results/native-croissant.json`, `results/native-gate.log`, `results/shacl-*.txt`: actual native loader outcomes, loader console output, and SHACL reports from the supplied rerun.
- `results/key-generation-demo.json`, `results/local-key-export.log`, `results/native-value-oracle.log`: separate local demonstration outputs (not included in the main ledger count).

## 6. Boundaries, attribution and reuse

The ODRL examples communicate partial usage-related statements, not comprehensive licence translations or legal permissions. Unresolved policy does not mean permitted. The text source collections derive from one upstream package; no claim of independent publishers, independent third-party endorsement or representative NLP evaluation is made. The original dataset attribution and licence notices are in `datasets/ATTRIBUTION.md`, `datasets/scikit-learn-COPYING.txt` and `LICENSE-NOTES.md`. Review data redistribution rights and select an appropriate research-code licence before public release. No new licensing decision is implied by this bundle.

The ADC reuses established vocabularies; `adc:profile` identifies the profile rather than constituting an additional class or property. The namespace is a demonstrative `example.org` identifier; no registered production namespace or service is asserted. Remote context loading is not used by the constrained ADC parser; data and credential retrieval use the local allowlist. This is a research prototype for trusted fixtures, not hardened production ingestion software. General ODRL evaluation, full VC conformance/status/issuer discovery, comprehensive JSON-LD validation, performance superiority, independent implementations, open-Web exchange and deployed A2A/MCP integrations remain outside this evidence. See `frozen/SPECIFICATION.md` and `docs/implementation-notes.md` for scope.

To cite the repository, use the accompanying anonymised paper and a stable link to the released repository revision (Appendix A). The validation report is `docs/release-report.md`. The repository does not contain author identities, account credentials or private signing keys.
