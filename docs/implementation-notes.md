# Implementation notes and adopted errata

The v0.2 vocabulary, context and SHACL shapes define the application profile. The following notes document the implementation corrections and limitations relevant to this research artefact.

- **E1 (adopted):** the active `validate_adc.py` calls the narrow JSON-LD guard in `preflight_erratum.py`, then the frozen parser, native pySHACL, and DQV consistency checks. This guard addresses the three recorded malformed-object regressions. It is not a general independent implementation of the JSON-LD specification. The original `frozen/validate.py` is retained only for historical reproduction; `validate_e1.py` is now a compatibility alias for the active validator.
- **E2 (profile restriction retained):** the ADC requires an absolute IRI for a Croissant FileObject content URL. Literal archive-relative FileObject paths are outside this profile. Use individually accessible resources or a FileSet with a containing archive (as in Digits). This does not restrict what native Croissant itself allows.
- **E3 (retained correction):** decimal byte-size lexical representations in new text component distributions use `.0` to preserve RDF term equality across the tested Turtle round trip. No claim about arbitrary lexical normalisation.
- **E4 (retained adapter):** `project.py` constructs a dataset-rooted Croissant projection; `project_native.py` maps the projection's Schema.org namespace to HTTPS for the pinned loader and supplements the native context. The source ADC graph is not rewritten. The adapter is tested for the supported examples, not a general converter.
- **E5 (retained):** the symlink-escape test is blocked if the host disallows symlinks. The runner distinguishes this from a failed assertion.
- **E6 (retained):** install `requirements.txt` in a fresh environment in one transaction. It matches the recorded Windows run, including the RDFLib/owlrl compatibility pair. Do not install the fixture `frozen/requirements.txt` afterwards.

The bundle uses `example.org` IRIs for research demonstration. These are identifiers, not live network endpoints. The resolver uses the explicit local map and refuses unmapped resources. Production namespace ownership, remote resource discovery, network deployment, full native ODRL and VC conformance, and security hardening are outside the demonstrated scope.
