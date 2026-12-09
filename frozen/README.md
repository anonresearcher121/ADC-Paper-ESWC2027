# ADC v0.2 application profile and fixtures

Read [SPECIFICATION.md](SPECIFICATION.md) for the application-profile requirements. `adc-shapes.ttl` is the open SHACL Core profile; `context.json` and `adc-vocabulary.ttl` define the exchange context and the one class and three properties (plus the profile identifier). The namespace is a demonstration identifier, not a live registry.

| Files | Role |
|---|---|
| `SPECIFICATION.md`, `adc-shapes.ttl`, `context.json`, `adc-vocabulary.ttl` | Application profile, external shapes, context and vocabulary |
| `adc-empty.jsonld`, `adc-minimal.jsonld` | Negative authoring template and minimal positive fixture |
| `adc-composite-example.jsonld` | Synthetic metadata-only lineage fixture |
| `iris.adc.jsonld`, `iris.csv` | Iris regression fixture and actual CSV derivative |
| `reference-metrics.jsonld` | Optional versioned DQV metric definitions |
| `iris-checksum.vc.jwt`, `iris-checksum-vc-payload.json`, `demo-trust-anchor.json` | Signed regression credential, decoded payload and pinned public key |
| `bundle-map.json`, `odrl-test-fixture.jsonld` | Local resolver map and hypothetical policy fixture |
| `smoke_test.py`, `test-results.txt` | Preliminary rule-inspection regression code and its recorded output; not native SHACL evidence |
| `validate.py`, `requirements.txt` | Base parser and fixture dependencies; use the root requirements and active guarded validator for the complete suite |

Start in the repository root, install the pinned root `requirements.txt` and follow [the main README](../README.md). To test these fixtures with the active validator:

```sh
python -X utf8 validate_adc.py frozen/adc-minimal.jsonld
python -X utf8 validate_adc.py frozen/iris.adc.jsonld
python -X utf8 validate_adc.py frozen/adc-composite-example.jsonld
python -X utf8 validate_adc.py frozen/adc-empty.jsonld
```

Expected outcomes: pass, pass, pass, fail. Exit status 2 means not evaluated or engine error. The complete examples are in `../examples/`; current native validation evidence is in `../results/`. The fixture credential is a local demonstration, not an independent institutional endorsement. Preserve data, identifiers and signed bytes for reproducibility.
