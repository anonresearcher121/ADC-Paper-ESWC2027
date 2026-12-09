# Agentic Data Card (ADC)
## Technical Specification v0.2

**Date:** 26 November 2026 · **Status:** research application profile. Not a published or certified standard.

> The ADC adopts an RDF-based information model serialised in JSON-LD, enabling the composition of established Semantic Web vocabularies within a unified, machine-actionable metadata artefact.

### 1. Scope and normative language

An Agentic Data Card is a modality-independent semantic metadata artefact for agent-to-agent dataset exchange. It describes one identified dataset, including a composite, derived or multimodal dataset. It communicates structural metadata, qualitative context, and quality, usage and trust information. Provenance crosses these layers. A receiving agent interprets the metadata, determines information sufficiency and fitness, and chooses whether to accept, reject or negotiate. An ADC is neither a dataset, a universal quality-scoring system, a licence grant, nor proof of the truth of the claims it contains.

MUST and MUST NOT identify mandatory application-profile requirements; SHOULD and SHOULD NOT identify recommendations; MAY identifies an option. `adc-shapes.ttl` and the document preflight and consistency rules in §8 jointly define the ADC conformance contract. Native standard conformance is distinct. A conformant ADC need not contain all optional information. Illustrations and reference metrics are informative, not mandatory. Where a defect in the normative artefacts is discovered during implementation, record it explicitly and issue a versioned correction rather than silently change the design.

### 2. Design principles

| ID | Principle | Meaning |
|---|---|---|
| P1 | Standards-based composition | Reuse established vocabularies; introduce bespoke constructs only where necessary. |
| P2 | Semantic interoperability | Use a shared RDF information model, explicit identifiers and standard relations. |
| P3 | Modality independence | Maintain one architecture regardless of modality, physical structure or origin. |
| P4 | Machine actionability | Support programmatic extraction, validation and evaluation; qualitative text may still require interpretation. |
| P5 | Extensibility | Permit additional standard properties, resources, assessments and measurements. |
| P6 | Evidence transparency | Represent authorship, provenance and evidence without assuming claims are true. |
| P7 | Recipient autonomy | Recipient determines fitness, information sufficiency, acceptable trust and appropriate use; applicable rights and obligations remain binding. |
| P8 | Non-prescriptive completeness | Exhaustive metadata is not a condition of conformance; missing optional information is not a defect. |

### 3. Standards and logical architecture

Versions are intentionally pinned to the agreed stable specifications. New drafts are not automatically adopted. DQV is a W3C Working Group Note, not a Recommendation; Croissant is an MLCommons specification.

| Role | Specification | Reference |
|---|---|---|
| Information model | RDF 1.1 | https://www.w3.org/TR/rdf11-concepts/ |
| Exchange serialisation | JSON-LD 1.1 | https://www.w3.org/TR/json-ld11/ |
| Layer 1A | DCAT 3 | https://www.w3.org/TR/vocab-dcat-3/ |
| Layer 1B | Croissant 1.1 | https://docs.mlcommons.org/croissant/docs/croissant-spec-1.1.html |
| Layer 2 | Web Annotation Data Model / Vocabulary (2017) | https://www.w3.org/TR/annotation-model/ ; https://www.w3.org/TR/annotation-vocab/ |
| Layer 3A | DQV (2016) | https://www.w3.org/TR/vocab-dqv/ |
| Layer 3B | ODRL 2.2 model and vocabulary | https://www.w3.org/TR/odrl-model/ ; https://www.w3.org/TR/odrl-vocab/ |
| Layer 3C | VC Data Model 2.0 (2025) | https://www.w3.org/TR/vc-data-model-2.0/ |
| Credential securing profile | JOSE and COSE Recommendation, 13 Oct 2026; JOSE compact JWS selected | https://www.w3.org/TR/2026/REC-vc-jose-cose-20261013/ |
| Cross-cutting provenance | PROV-O (2013) | https://www.w3.org/TR/prov-o/ |
| Conformance | SHACL Core (2017) | https://www.w3.org/TR/shacl/ |

DCAT, Croissant, OA, DQV, ODRL and PROV-O describe resources in one RDF graph; they are not independent systems or alternative choices per layer. VC documents are independently secured sidecars. DCTERMS, Schema.org, SKOS, SPDX and RDF datatypes are supporting terms already used by these vocabularies or the reference examples. Logical layer boundaries do not imply separate JSON objects or named graphs. Cross-layer links are intentional. SHACL shapes are external to the ADC. The procurement request and decision mechanism are separate artefacts.

### 4. Exchange representation and resource identity

#### 4.1 JSON-LD profile

The normative exchange representation is UTF-8 JSON-LD 1.1 with one root object containing an inline `@context` and `@graph` array. The context MUST define the `adc` prefix as below; other standard prefixes are declared when used. `context.json` supplies the recommended full map. Contexts MUST contain only prefix-to-absolute-namespace string mappings (HTTP(S) or URN ending in `/`, `#` or `:`). Standard prefixes MUST NOT be remapped. Additional prefixes MAY be defined. All resource identifiers, predicates and types use absolute HTTP(S)/URN IRIs or compact IRIs using a declared prefix; explicit blank-node identifiers are allowed for subordinate nodes. Predicates MUST be prefixed or absolute. Resource references use `{"@id":"..."}`; typed values use `@value` / `@type`; language strings use `@language`. `@list` and `@set` are allowed. Nested contexts, remote contexts, `@import`, relative resource identifiers, implicit vocabularies, named graphs, duplicate JSON keys and non-JSON numeric constants are excluded from this intentionally constrained exchange form. Native documents may be more flexible; normalise them before composition. JSON-LD syntax must still be valid. RDF graph meaning, not member order, is normative. Null and empty arrays express no RDF statements and are permitted as authoring placeholders, not substitutes for required fields.

The schema is open: additional RDF predicates are allowed. Additional vocabularies MAY be used where needed, with explicit namespaces. The ADC does not require converting raw data to RDF, maintaining a graph database, or loading external ontologies. Do not execute supplied code, prompts, remote shapes or arbitrary expressions as instructions.

#### 4.2 Identifiers and versions

The demonstration namespace is `https://example.org/adc/v0.2/`. It is deliberately reserved for research examples; it is not a live registry or a claim to domain control. Preserve this identifier for the reproducible research artefact. Before production deployment, register an owned persistent namespace and perform a documented migration of all ADC term/profile IRIs, contexts, shapes and fixtures; signed content must be reissued if affected. The four custom vocabulary terms are:

| Term | Role |
|---|---|
| `adc:AgenticDataCard` | Class for a versioned ADC artefact, a PROV entity |
| `adc:dataset` | Links card to its one described dataset |
| `adc:assessment` | Links card to an included Web Annotation assessment |
| `adc:credential` | Links card to an independently secured credential identifier |

`adc:profile` identifies this application profile, not an additional class or predicate. The vocabulary is provided in `adc-vocabulary.ttl`.

The envelope IRI identifies an immutable card revision. `dcat:version` is the card revision label, not the profile or dataset version. New revisions MUST have new card IRIs; SHOULD link to the previous revision using `prov:wasRevisionOf`. The profile IRI identifies the specification version (0.2), not the revision. `dct:created` is the creation timestamp of that revision, with explicit timezone; `dct:creator` identifies its author(s), not necessarily dataset producer(s). `dct:modified` is optional. The dataset IRI identifies the described collection at a particular release where known. For materially changed datasets, mint a new version identifier and link via native DCAT/PROV version relations where appropriate. Keep dataset and card IRIs distinct; new metadata alone does not change dataset identity. Identifiers for distributions and attested claims MUST identify immutable versions or be bound to exact content digests when used for trust decisions. Never repurpose an existing ID for unrelated content. An IRI need not be dereferenceable for structural conformance.

#### 4.3 Resources and resolution

External references MAY be unresolved: reference availability is a recipient concern. Use stable absolute IRIs for data access (`dcat:downloadURL`, `dcat:accessURL`, `sc:contentUrl`) and for evidence/credentials. Identity and access location need not coincide. For local bundles, `bundle-map.json` is an optional reference-implementation transport manifest mapping absolute access IRIs to relative filenames inside that bundle; it is not part of the RDF vocabulary or a required ADC property. Resolve only explicit mappings relative to the bundle root; refuse path traversal, absolute filesystem paths and symlinks escaping that root. Treat remote resolution as an explicit authorised operation, not a side effect of parsing or SHACL. Verify expected media type and any digest before using retrieved bytes. Missing resources are unknown/unavailable, not structurally malformed solely for being inaccessible. Direct `adc:assessment`, `adc:dataset`, typed distribution/record-set/field and measurement links must have the locally described nodes required by their shapes; evidence and credentials can remain external.

### 5. Layers

#### 5.1 Layer 1 — Structural Metadata

**1A DCAT 3.** The primary dataset node MUST be a `dcat:Dataset` with an IRI, nonblank `dct:title` and `dct:description`. Other DCAT metadata is optional, including `dct:identifier`, publisher, creator, version, dates, keywords, language, licence, spatial/temporal coverage, access and distributions. A `dcat:Distribution` identifies an accessible manifestation; use its own identifier and appropriate format, access URL, checksum and licence where known. The ADC may describe a dataset before any distribution has been obtained.

**1B Croissant 1.1.** Add `sc:Dataset` to the same dataset IRI when describing Croissant structure. Use native `sc:distribution` links to `cr:FileObject` and `cr:FileSet`, `cr:recordSet` to `cr:RecordSet`, `cr:field` to `cr:Field`, and Croissant data types and source/extraction structures. Include only available facts. `dcat:distribution` and `sc:distribution` are not interchangeable: a DCAT manifestation can correspond to multiple Croissant resources. Link them through shared access IRIs and provenance where applicable. No bespoke modality profiles or custom structural statistics. Native descriptive statistics are allowed if represented using the appropriate existing vocabulary.

DCAT is authoritative for general identity. When supplied, `sc:name` and `sc:description` MUST have the same RDF value sets as the corresponding DCAT title/description. If both dataset-level licence or version predicates are present, their value sets MUST agree. Use IRI licence references in this profile. Align creator/publisher/date values only when they genuinely express the same role/event; no blanket equality for semantically different properties. Preserve language tags and datatypes on copied values. Missing optional Croissant aliases are not an error. Local structural resources referenced by the dataset/record sets MUST have the types and IRIs required by the shapes. Other fields are optional at ADC level, even when required by native Croissant.

**Native Croissant export.** The complete ADC is not a native Croissant document. A projection, if required, extracts the selected dataset and its reachable Croissant resources, fields, sources and extraction definitions, reconstructs the dataset-rooted native JSON-LD layout and uses the official Croissant 1.1 context and property conventions. Use DCAT aliases to populate matching native descriptive properties only where their semantics agree; never invent missing information. Preserve IDs/references, relationships, file locations and licence semantics. Retain relevant provenance if supported. Declare `dct:conformsTo` `http://mlcommons.org/croissant/1.1` on the dataset only when the native description meets the requirements; the ADC envelope's `adc:profile` reference does not make that claim. Missing prerequisites result in an incomplete projection, not an invalid ADC. Test with the native loader; do not infer success from RDF parsing.

#### 5.2 Layer 2 — Qualitative Context

An Attributed Assessment is an application of `oa:Annotation`, not a custom class. An included assessment MUST have an IRI, body, target, creator IRI(s), creation timestamp with timezone, and motivation IRI(s). Use `oa:hasBody`, `oa:hasTarget`, `dct:creator`, `dct:created`, `oa:motivatedBy`. An inline `oa:TextualBody` has a nonblank `rdf:value`; `dct:format` SHOULD be provided. Targets may be dataset, distribution, source, record set, field, measurement or another assessment, including standard OA SpecificResources/selectors. A textual assessment may discuss collection, intended use, bias, limitations or suitability; these are examples, not mandatory categories. Use `prov:wasDerivedFrom` only for evidence from which the assessment is actually derived; use `dct:references` for relevant supporting material not claimed as derivation. Evidence is optional. Use independently identifiable annotations for different authors or later responses, rather than overwriting a prior claim. No dedicated review class, review status, confidence field, evidence basis, mandatory taxonomy or Croissant RAI integration. The ADC conveys claims, not their automatic classification, truth or consensus. The RDF vocabulary is used directly; exporting a standalone native OA JSON-LD document would additionally follow its own context/serialization rules.

#### 5.3 Layer 3 — Quality, Usage and Trust

**A. DQV quality.** Quality measurements are optional, with no prescribed dimensions, metrics, aggregate score, tiers or thresholds. A supplied `dqv:QualityMeasurement` MUST have an IRI, exactly one `dqv:computedOn` IRI, one `dqv:isMeasurementOf` IRI and one literal `dqv:value`. Where `dqv:hasQualityMeasurement` is used it MUST agree with `computedOn`. A metric MAY be defined locally or referenced externally. A locally declared `dqv:expectedDataType` MUST agree with the value datatype. Use `dqv:Metric`, `dqv:Dimension`, `dqv:inDimension`, `skos:definition` and optionally `dqv:Category`/`dqv:inCategory`. A metric SHOULD specify what is measured, scope, denominator/missingness convention, unit and value datatype; the method may be documented externally. Use versioned shared metric identifiers for equivalent methods. If units are needed, use `sdmx-attribute:unitMeasure` with an identifiable unit. Do not compare unrelated metrics solely by name or numerical range. Report provenance and date of measurement when available. Undefined or unmeasured values are omitted, not fabricated or set to zero. Unknown/stale/unresolvable metric definitions are assessed by the recipient. `reference-metrics.jsonld` contains optional example metric instances, not new ADC classes/properties. No methodology or reference metric is universally mandatory.

**B. ODRL usage.** Optional `odrl:hasPolicy` links an identified policy applicable to a resource. Policy expressions use ODRL 2.2, with permission, prohibition, duty and constraint as the four supported conceptual constructs. Policy links MUST be IRIs; included rule/constraint links MUST be resources. Use native policy semantics and targets; policy is not a licence grant by itself. A policy MAY be partial and refer to the original legal instrument; label any partial translation. Absence of a licence/policy, inability to interpret a policy or absence of an applicable permission must not be construed as affirmative permission. Recipients may seek clarification or reject an offer; they cannot waive applicable legal restrictions.

Reference evaluator scope: explicitly targeted `odrl:Set` rules; exact action IRI matches for `odrl:use`, `odrl:modify`, `odrl:distribute`; explicit `odrl:attribute` duty assessed against the recipient's declared fulfilment plan, not evidence of actual attribution; UTC-normalised `odrl:dateTime` constraints with `lt` and `lte` and typed date-time right operand; all supported constraints on a rule conjunctive. No inference of policy inheritance, action hierarchies, logical constraints, parties, remedies, complex duties or conflict strategies beyond explicit applicable prohibitions. If any unsupported construct could change the decision, return unresolved rather than silently ignore it. An established applicable prohibition prevents permission in this conservative experimental policy; a supported applicable permission with all duties/constraints satisfied provides positive evidence only within the assessed scope. No positive result from a missing permission, expired/unsatisfied condition or unknown evidence. A policy result is input to recipient decision, not a legal compliance certification. This restricted evaluation subset is not a restriction on representing valid native ODRL in an ADC.

**C. VC 2.0 trust.** Optional `adc:credential` IRI references a separate, independently secured VC Data Model 2.0 document, not a fabricated proof or a mutable signature field. Reference implementation uses compact JOSE JWS with Ed25519, `alg=EdDSA` as in the existing demonstration, and `typ=vc+jwt`; use the JOSE/COSE Recommendation and applicable algorithm security guidance. A new production implementation should use a supported fully specified Ed25519 JOSE algorithm where available and explicitly document interoperable algorithm identifiers; the v0.2 fixture is pinned to EdDSA. The credential identifier MUST match its referenced `id` when retrieved. A locally described credential resource MAY provide `sc:contentUrl` for the signed sidecar. Keep the secured bytes intact; do not reserialise a JWS. Claims bind to a versioned immutable resource and/or digest; for a byte-checksum attestation use SHA-256 via SPDX checksum terms. A mutable resource identifier alone is inadequate. Scope, issuer, subject, validity and status (if provided) must be evaluated by the recipient. Verify signature, allowed algorithm, issuer/key binding, credential structure, validity at evaluation time, subject/claim scope and any applicable status before relying on it. Use a pinned issuer-key trust anchor for the local prototype; no private keys distributed, no unverified keys accepted from the card itself. Missing/unverified/expired credentials are not evidence of authenticity; a valid signature is not evidence that claims are objectively true or issuer is authoritative. Unavailable status, unsupported proof or untrusted issuer yields unresolved/rejected according to recipient policy. Do not sign the entire evolving ADC as the default attestation strategy.

### 6. Cross-cutting provenance and composite datasets

Use PROV-O directly: `prov:Entity`, `prov:Activity`, `prov:Agent` and subtypes; `prov:wasDerivedFrom`, `prov:used`, `prov:wasGeneratedBy`, `prov:wasAttributedTo`, `prov:wasAssociatedWith`. Distinguish the data construction activity from the activity that generates metadata or measures quality. Provenance SHOULD identify origin, relevant transformations and accountable agents where known. No invented source, transformation, reviewer or timestamp. PROV-O is available throughout all layers.

One ADC may describe a dataset produced from multiple sources. A dataset can have multiple `prov:wasDerivedFrom` links and a construction activity with multiple `prov:used` inputs. When source-specific subsets are identifiable, give them stable IRIs and link directly to their sources; these may be Croissant RecordSets, files, DCAT component datasets (`dct:hasPart` / `dct:isPartOf`), or PROV collections/entities as appropriate. The granularity is chosen according to actual data organisation. A single merged file can contain an original-source identifier field, with Croissant describing the field and PROV-O representing source resources. To identify exact subset membership, provide stable record IDs plus source mapping, a materialised subset, explicit extraction/selection where supported, or an external provenance index. A derivation edge alone neither filters records nor proves exact membership. For record/value-level lineage use an existing record identifier, appropriate PROV relation, and/or Croissant annotation fields (e.g. `equivalentProperty` for a PROV relation). Keep large provenance indices external when appropriate. Do not infer that an entire dataset inherits a single source licence. Associate source policies with their proper resources and report uncertainty. `adc-composite-example.jsonld` is deliberately synthetic metadata-only evidence of representability, not a loadable dataset.

### 7. Minimum information requirements

| Resource | Mandatory / conditional properties | Optional examples |
|---|---|---|
| Card (exactly one) | IRI; explicit `adc:AgenticDataCard`; `dct:conformsTo` includes `adc:profile`; one nonblank `dcat:version`; one timezone-bearing `dct:created`; at least one creator IRI; exactly one `adc:dataset` | modified, previous revision, assessments, credentials |
| Described dataset | IRI; `dcat:Dataset`; nonblank title and description (at least one each) | all other DCAT metadata; Croissant structure, source, quality and policy |
| Croissant descriptions, if present | native resource types and resource IDs for linked file/file-set/record-set/field nodes; if structural links present dataset also `sc:Dataset`; supplied alias consistency; supplied file SHA-256 lexical form | missing native Croissant-required properties permitted at ADC level |
| Included assessment | annotation IRI, body, target, creator, motivation, creation timestamp | evidence, replies, external body |
| Included measurement | measurement IRI, measured resource IRI, metric IRI, literal value; datatype/target consistency where applicable | dimension, definition, unit, provenance |
| Usage policy, if present | policy reference IRI; represented rule links are resources | all native ODRL constructs; no minimum coverage |
| Credential, if present | credential reference IRI | local metadata and access location; signature verification external |
| Provenance | no universal provenance requirement beyond card attribution | variable granularity |

An ADC with only the card envelope and identified dataset name/description can conform. No rule requires nonempty Layer 2 or Layer 3 or a complete Croissant description. An empty authoring template is not a conformant populated ADC. Never represent an unknown value as a made-up placeholder that satisfies the type check. Omission means no statement was supplied, not false, zero or prohibited. Open-world semantics do not imply permission.

### 8. Conformance contract

Conformance consists of three bounded stages. (1) Document preflight: valid JSON-LD in the §4.1 exchange form; exactly one explicit envelope in the resulting default RDF graph, no known ill-typed literals. Card and dataset IRIs MUST differ. (2) Execute `adc-shapes.ttl` using SHACL Core, no supplied or remote shapes, no imports, no extra inference. Shapes are open. All violations fail conformance; no requirement for a completeness score. (3) Check DQV inverse link consistency and declared expected datatype. `validate.py` implements preflight and these checks and invokes a real SHACL engine when installed. If processing cannot complete, status is NOT EVALUATED, not conformant. No native standard validation claim follows from ADC conformance. Extending metadata does not make it invalid unless it violates an applicable profile rule or the exchange representation.

The profile validates the form and specified internal consistency of metadata. It does not verify existence of remote evidence, dataset bytes, annotation accuracy, policy legality, credential signatures, actual rights, or fitness for a task. Native validation (Croissant loading, ODRL semantics, VC verification) and independent dataset inspection are separate, as needed. No global truth guarantee.

The receiving agent determines information sufficiency and acceptance. It may request corrected metadata if malformed, request missing or additional evidence if incomplete, or decline. A valid but incomplete ADC can be sufficient for discovery, insufficient for another use. A structurally valid false claim can pass. The validator must not equate missing optional metadata with failure.

### 9. Procurement interface (separate from ADC)

The receiving agent supplies a request with an identifier, recipient, intended task, mandatory requirements, preferences, evidence requirements and decision policy. The request is a distinct JSON-LD artefact; its operational terms, detailed schema and agent orchestration are outside this ADC vocabulary. A request can use standard resource/metric identifiers and constrain values or policy evidence; no new procurement predicates are introduced into ADC v0.2. For an optional dataset D, card C and request R:

`eval(R, C, D) ∈ {Accept, Reject, Negotiate}`

Accept when all applicable mandatory conditions are established as satisfied to the recipient's stated standard of evidence; reject when an established mandatory violation or the recipient's policy requires refusal; negotiate when unresolved information can be obtained or clarified and no established violation requires rejection. A malformed ADC may be rejected or returned for correction. Unknowns are distinguished from established violations. Preferences compare eligible offers; no universal composite score. A decision SHOULD record its reasons, requirement identifiers, evidence used, missing items and relevant policy/verification outcomes. Recipient discretion concerns sufficiency, not authority to violate applicable law or policy.

### 10. Release and verification gates

The research artefact uses the example namespace and explicit test data. The verification suite executes native SHACL on positive and negative fixtures, checks open-core applicability across modalities, tests native Croissant projection and loading with real data, recomputes DQV measurements, evaluates the bounded ODRL subset and unsupported cases, checks credential signatures, issuer, scope, expiry and tampering, and tests absolute IRI resolution and local bundle safety. Record library versions, test inputs, expected and observed results. Retain the design unless an implementation defect requires a documented correction. The included synthetic composite fixture tests representability; the complete composite text example additionally tests data consumption and exact source membership. See the repository README and `results/` for the recorded validation evidence. These tests do not establish full ODRL or VC conformance, general interoperability, or comparative agent performance.
