# Alignment with the paper

The repository supports Sections 3–7 of the accompanying paper using the v0.2 application profile. The three examples use identical application-profile conventions.

| Paper section / requirement | Repository evidence |
|---|---|
| 3.1–3.2 R1 Semantic interoperability | RDFLib parser, Turtle round-trip and SPARQL results; same RDF information model, JSON-LD exchange form |
| R2 Dataset identification and consumption | Shared DCAT/Croissant principal IRI, structural projection, field extraction, native gate |
| R3 Contextual knowledge representation | OA attributed assessments for purpose, limitations and source-specific knowledge, with optional evidence |
| R4 Provenance and attribution | PROV-O agents, activities and entities; source dataset and subset membership checks |
| R5 Quality, usage and assurance | Nine DQV recomputations, four partial ODRL policies, five signed release credentials, negative regression fixtures |
| R6 Machine-verifiable conformance | Frozen SHACL shapes plus guarded document checks and DQV consistency (`validate_adc.py`) |
| R7 Heterogeneity and extensibility | Tabular, image and text data; open shapes accept extra vocabulary properties |
| R8 Accommodation of incomplete information | Minimal fixture passes expected inspection, empty authoring template fails, optional external evidence allowed; native SHACL cases produce expected outcomes in recorded run |
| 4.1 / Figure 1 | One envelope and three logical layers, one class and three properties, PROV-O cross-layer; external shapes and separate signed tokens |
| 4.2 | DCAT 3 and Croissant 1.1; shared dataset identity; FileObject/FileSet/RecordSet/Field; alias agreement; native projection distinct from card |
| 4.3 / Figure 2 | OA Annotation, body, target, author, timestamp, motivation and optional evidence |
| 4.4 | DQV values/metric/target, ODRL resource policy links, credential IRIs bound to separate JWS tokens |
| 4.5 | Two materialised source datasets of composite corpus, dct:hasPart, prov:wasDerivedFrom, prov:wasGeneratedBy and activity prov:used |
| 4.6 | Active validation sequence: preflight, actual external SHACL, additional DQV consistency; open shapes |
| 5 | Three heterogeneous examples, real data, native projection, exact record comparison, quality and policy/credential tests; current native loading and conformance evidence |
| 6 / Figure 3 | `demo_exchange.py`: single negotiation for missing direct provenance, new card ID and metadata-only revision, re-evaluation; current trace ends Accept; illustrative, not a deployed network protocol |
| 7.1–7.2 | Limitations retained: no full standards conformance, no improved agent accuracy claim, no demonstrated direct A2A/MCP integration, no independent third-party assurance |

## Minimal core and conditional metadata (Section 4.6)

| Applies to | Requirement |
|---|---|
| Card | Exactly one identifiable ADC envelope, distinct from the principal dataset; `dct:conformsTo` includes `adc:profile`; one nonblank `dcat:version`; one timezone-aware `dct:created`; at least one creator IRI; exactly one principal `adc:dataset` |
| Dataset | IRI, `dcat:Dataset`, at least one nonblank title and description |
| Croissant, when supplied | Same principal dataset IRI, applicable type and alias consistency, identified/typed structural resources and valid file/field references |
| OA assessment, when supplied | IRI, typed annotation, body, target, creator, timestamp, motivation; optional evidence |
| DQV measurement, when supplied | IRI, computed-on resource IRI, metric IRI, literal value, inverse target and expected datatype consistency |
| ODRL, when supplied | Identified policy reference; represented rule links are resources |
| Credential, when supplied | IRI reference; actual verification external to conformance |

This is a condensed table. Consult `frozen/SPECIFICATION.md` and `frozen/adc-shapes.ttl` for complete requirements and cardinalities.
