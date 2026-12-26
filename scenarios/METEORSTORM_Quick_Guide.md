# METEORSTORM Quick Guide

**Space Cybersecurity Operations and Resilience Platform Professional: SCORP² Cookbook Series**

> Resilient Cyber Operations (RCO) Framework for Converged Terrestrial, Aquatic, Aerial, Orbital, and Deep Space Platforms
>
> First Edition · June 2026 · Quick Reference Companion to Volume 0: Foundations

---

## 1. Background

METEORSTORM is a resilient cyber operations framework for converged terrestrial, aquatic, aerial, orbital, and deep-space platforms. It provides a shared vocabulary, a structural data model, and a five-function process that lets cybersecurity, satellite operations, RF engineering, maritime security, and aviation security teams collaborate in defense of the platforms they all touch.

The framework does not replace the specialized vocabularies those communities already use, including MITRE ATT&CK, SPARTA, SPACE-SHIELD, CSA CCM, NIST SP 800-160, and the rest. It normalizes them into a single analytic layer so that intelligence, detection, and response produced in one domain flow cleanly into the others.

This Quick Guide is the companion reference to Volume 0: Foundations of the SCORP² Cookbook Series. It is designed for analysts, engineers, and program leads who need a fast desk-side reference to the METEORSTORM data model, its four identifier nomenclatures, and the controlled vocabulary of every layer.

## 2. Threat Landscape

A modern commercial satellite operator today defends against kinetic threats, directed-energy threats, electronic-warfare threats, cyber-warfare threats, and environmental hazards simultaneously, often inside a single converged campaign. A spoofing operation creates the conditions for a kinetic demonstration; a cyber intrusion disables a ground station before a jamming campaign; an environmental effect is exploited opportunistically to mask a cyber action. Adversaries coordinate across domains, and defenders, until now, have not had a shared framework to describe what they are defending against.

The problem is not a lack of frameworks. It is the opposite: the cybersecurity community, the space-systems engineering community, the RF and electronic-warfare community, the maritime-security community, and the aviation-security community each maintain mature frameworks of their own, and those frameworks do not speak to one another. The cost is borne at the point where converged defense actually happens: the analyst who has to reason about a single converged platform using four or five disconnected vocabularies.

**Table 2.1. The five exposure domains a converged platform must defend against.**

| Exposure Domain | Description |
|---|---|
| Cyber | Adversary access to information systems, application logic, identity, and data flowing across the platform. |
| Radio Frequency | Adversary effect on signals: jamming, spoofing, interception of links between segments. |
| Kinetic | Adversary use of physical or kinetic effects against a platform's assets or supporting infrastructure. |
| Supply Chain | Adversary insertion of malicious capability through suppliers, integrators, or service providers. |
| Environmental | Non-adversary hazards (space weather, debris, atmospherics) that share characteristics with attacks and must be discriminated from them. |

## 3. What METEORSTORM Brings

METEORSTORM brings four assets to converged-platform defense: a shared vocabulary, a structural data model, a five-function method, and an analytic layer that normalizes the peer frameworks every discipline already uses.

**Table 3.1. What METEORSTORM adds to a converged-platform defense program.**

| What it brings | Why it matters |
|---|---|
| Shared vocabulary | Five layers (PCE, SEG, SVC, AST, AN) with controlled vocabularies that every discipline can read without translation. |
| Structural data model | Four identifier nomenclatures (taxonomy form, enumerated form, ontology form, enumerated ontology form) that bind every observation to a specific platform component. |
| Five-function method | A consistent analytic method, applied identically across operations, engineering, and exercise phases, that turns observations into deployable detection signatures and resilience measures. |
| Analytic layer | A single layer of the data model where MITRE ATT&CK, SPARTA, ATLAS, AICM, CCM, NIST SP 800-160, and other peer frameworks attach to the same platform decomposition rather than to one another. |
| Closed-loop program | Three Integration Process phases (Systems Operation, Systems Engineering, Systems Experimentation) share one taxonomy, so an Attack Path modeled in engineering becomes an exercise scenario and a deployed detection without translation loss. |

## 4. Taxonomic Element Nomenclature (TEN)

The Taxonomic Element Nomenclature (TEN) is the hyphen-delimited identifier form that names a classification value defined by the METEORSTORM taxonomy. It identifies the **type** of element, without naming a specific instance on a real platform.

**Form:** `LAYER-TAG-LABEL`

Where `LAYER` is the three-letter decomposition layer (PCE, SEG, SVC, AST, AN), `TAG` is the controlled-vocabulary code for the classification value within that layer, and `LABEL` is the human-readable name corresponding to the TAG code. The TEN names a type; it never names a specific populated instance.

**Table 4.1. Taxonomic Element Nomenclature, with one canonical example per layer.**

| Layer | Example TEN | Reads as |
|---|---|---|
| PCE | `PCE-TE-Terrestrial` | The Terrestrial value in the Primary Capability Environment layer. |
| SEG | `SEG-GR-Ground` | The Ground value in the Segment layer. |
| SVC | `SVC-CP-Control Plane` | The Control Plane value in the Service layer. |
| AST | `AST-HW-Hardware` | The Hardware value in the Asset layer. |
| AN | `AN-IOC-Indicator of Compromise (IoC)` | The Indicator-of-Compromise value in the Analytic layer. |

## 5. Enumerated Taxonomic Element Nomenclature (ETEN)

The Enumerated Taxonomic Element Nomenclature (ETEN) is the colon-delimited identifier form that names **one specific, populated instance** of a TEN on a real platform. Every ETEN is the outcome of an analyst applying the data model to a platform: selecting a TEN, assigning an ordinal, and supplying a description.

**Form:** `LAYER:TAG:LABEL:ORDINAL`

The `ORDINAL` is a two-digit number starting at 00 that distinguishes multiple instances of the same TAG within one platform enumeration. The TEN defines the schema; the ETEN is the outcome of using the schema.

In the #maltegoforspace Maltego plugin, the **ETEN is the value displayed on the entity node**: drag a `Hardware Asset (AST-HW)` template onto a graph and you'll see `AST:HW:Hardware:00` as the node label, not the TEN form. Editing the ETEN's ordinal portion (and keeping the separate ORDINAL field in sync) is how the analyst captures a specific instance on the canvas.

**Table 5.1. Enumerated Taxonomic Element Nomenclature, with worked examples.**

| Layer | Example ETEN | What it names |
|---|---|---|
| PCE | `PCE:TE:Terrestrial:00` | Instance 00 of the Terrestrial environment on the platform under enumeration (e.g. the east-coast ground facility). |
| SEG | `SEG:GR:Ground:00` | Instance 00 of the Ground segment, a child of `PCE:TE:Terrestrial:00`. |
| SVC | `SVC:CP:Control Plane:00` | Instance 00 of the Control Plane service hosted on the Ground segment. |
| AST | `AST:HW:Hardware:00` | Instance 00 of a Hardware asset implementing `SVC:CP:Control Plane:00`. |
| AN | `AN:IOC:Indicator of Compromise (IoC):00` | Instance 00 of a confirmed Indicator of Compromise observed on the platform. |

## 6. Ontology Element Nomenclature

The Ontology Element Nomenclature names the **types** of relationship that bind Taxonomic Element Nomenclatures into a queryable graph. There are two ontology forms: the structural ontology (which uses PARENT references) and the analytic-element ontology (which uses TARGET references whose name depends on the analytic element).

**Table 6.1. The METEORSTORM structural ontology: PARENT references among the four structural layers.**

| Child Layer | Parent Layer | Relationship Name |
|---|---|---|
| PCE | (none) | PCE is the root of the structural ontology. |
| SEG | PCE | PARENT: every Segment references one or more PCEs. |
| SVC | SEG | PARENT: every Service references one or more Segments. |
| AST | SVC | PARENT: every Asset references exactly one Service. |

**Table 6.2. The METEORSTORM Analytic Element Ontology: TARGET reference fields by analytic element.**

| Analytic Element | Target Reference | What it names |
|---|---|---|
| AN-IOC, AN-IOA, AN-ATT, AN-THR | TOE (Target of Exploitation) | The structural elements the analytic claim is observed against or directed at. |
| AN-DET | TDM (Target of Detection Method) | The structural elements the signature is designed to observe. |
| AN-RES | TRE (Target of Resilience Enhancement) | The structural elements the measure is intended to protect. |

## 7. Enumerated Ontology Element Nomenclature

The Enumerated Ontology Element Nomenclature names **one specific, populated relationship** between two ETENs on a real platform. It is what gets written into the PARENT, TOE, TDM, or TRE field of an ETEN, expressing that this instance attaches to that instance.

**Form:** `<RELATIONSHIP-TYPE>: <Enumerated-Taxonomic-Element-Nomenclature>`

**Table 7.1. Enumerated Ontology Element Nomenclature, with worked examples.**

| Field | Example Enumerated Relationship | Reads as |
|---|---|---|
| PARENT (Segment → PCE) | `PARENT: PCE:TE:Terrestrial:00` | Segment instance 00 is hosted in Terrestrial PCE instance 00. |
| PARENT (Service → SEG) | `PARENT: SEG:GR:Ground:00, SEG:SP:Space:00` | Service instance 00 spans Ground segment 00 and Space segment 00. |
| PARENT (Asset → SVC) | `PARENT: SVC:CP:Control Plane:00` | Asset instance 00 implements Control Plane service 00. |
| TOE (IOC/IOA/ATT/THR) | `TOE: AST:HW:Hardware:00, SVC:CP:Control Plane:00` | Analytic claim is observed against (or directed at) Hardware 00 and Control Plane 00. |
| TDM (DET) | `TDM: AST:SW:Software:00` | Detection signature is designed to observe Software asset 00. |
| TRE (RES) | `TRE: SVC:CP:Control Plane:00` | Resilience measure is intended to protect Control Plane 00. |

## 8. Full Data Model

The METEORSTORM data model has five layers: four structural layers (PCE, SEG, SVC, AST) and one analytic layer (AN). Each layer has a controlled vocabulary of TAG codes. The tables below list every TAG, its LABEL, and its canonical definition.

### 8.1 Primary Capability Environment (PCE)

Operational zone in which a capability primarily exists or is exercised. PCE is the root of the structural ontology; PCE entries enumerate no PARENT reference.

**Table 8.1. Primary Capability Environment (PCE) Data Model.**

| Layer | Tag | Label | Description |
|---|---|---|---|
| PCE | TE | Terrestrial Environment | Operational zones on or under land, on Earth or beyond. |
| PCE | AQ | Aquatic Environment | Operational zones on, in, or under water, including the seabed and water beneath land or ice, on Earth or any other planet or moon. |
| PCE | AE | Aerial Environment | Atmospheric operational zones spanning low-altitude, high-altitude, and near-space regions. |
| PCE | OR | Orbital Environment | Operational zones in orbit around a planet or moon, or in Earth-Moon space. |
| PCE | DS | Deep Space Environment | Operational zones beyond Earth-Moon space, outside any planet or moon orbit. |

### 8.2 Segment (SEG)

Service and asset enclaves that compose the system across environments. Every Segment enumerates a PARENT reference to one or more PCE entries.

**Table 8.2. Segment (SEG) Data Model.**

| Layer | Tag | Label | Description |
|---|---|---|---|
| SEG | LA | Launch | Services and assets for primary launch operations, from land, water, or air. |
| SEG | LI | Link | Services and assets enabling platform communications across signal paths. |
| SEG | GR | Ground | Services and assets on or under land for primary platform operations, where most control plane activity takes place. |
| SEG | US | User | Services and assets for primary end-user operations. |
| SEG | AQ | Aquatic | Services and assets on, in, or under water, including the seabed and water beneath land or ice, on Earth or any other planet or moon, for primary platform operations. |
| SEG | LO | Low Altitude | Aerial services and assets in the lower atmosphere. |
| SEG | HI | High Altitude | Aerial services and assets above the lower atmosphere but below near space. |
| SEG | NE | Near Space | Aerial services and assets above high altitude and below orbital regions. |
| SEG | SP | Space | Services and assets in orbit around a planet or moon, or in Earth-Moon space. |
| SEG | DE | Deep Space | Services and assets beyond Earth-Moon space, outside any planet or moon orbit. |

### 8.3 Service (SVC)

Functional planes that organize control and data responsibilities. Every Service enumerates a PARENT reference to one or more Segments plus a DISTRIBUTED flag (Y/N).

**Table 8.3. Service (SVC) Data Model.**

| Layer | Tag | Label | Description |
|---|---|---|---|
| SVC | CP | Control Plane | Services for managing and orchestrating platform control functions. |
| SVC | DP | Data Plane | Services for managing and orchestrating mission product functions. |
| SVC | HY | Hybrid Service | Services integrating both control and data plane functionalities. |

### 8.4 Asset (AST)

Asset classes composing the system and its interfaces. Every Asset enumerates a PARENT reference to exactly one Service and may optionally enumerate a SUBSYSTEM grouping.

**Table 8.4. Asset (AST) Data Model.**

| Layer | Tag | Label | Description |
|---|---|---|---|
| AST | HW | Hardware Asset | Physical components supporting platform operations. |
| AST | FW | Firmware Asset | Embedded control code governing hardware functions. |
| AST | SW | Software Asset | Applications and logic executing operational tasks. |
| AST | DA | Data Asset | Information generated, processed, or consumed by the platform. |
| AST | SI | Signal Asset | Communication channels and transmission frequencies. |
| AST | HY | Hybrid Asset | Composite elements combining multiple asset types. |

### 8.5 Analytic Layer (AN)

Classifies what an analyst knows about the platform. Analytic entries do not enumerate a PARENT reference; they enumerate a TARGET reference (TOE, TDM, or TRE) plus a SOURCE phase (Real, Modeled, or Synthetic).

**Table 8.5. Analytic Layer (AN) Data Model.**

| Layer | Tag | Label | Description |
|---|---|---|---|
| AN | ATT | Attack Path | Confirmed attack path for a converged space system. |
| AN | IOC | Indicator of Compromise (IoC) | Confirmed indication that a converged space system has been compromised. |
| AN | IOA | Indicator of Attack (IoA) | Confirmed indication that a converged space system is under attack. |
| AN | THR | Threat | Confirmed and active threat against a converged space system. |
| AN | DET | Detection Signature | Validated and operational pattern, signal, or logic that triggers on contextualized threat behavior for a converged space system. |
| AN | RES | Resilience Measure | Protective capability, operational or planned for a future design, ensuring converged space system resistance or recovery from confirmed threats. |

## 9. MISP Integration

MISP (the Malware Information Sharing Platform) is the recommended threat-intelligence platform for the Systems Operation Integration phase of the METEORSTORM Integration Process. The METEORSTORM MISP taxonomy makes every TAG in the five-layer data model available as a MISP tag, so that every event, attribute, and object in MISP can carry the same controlled vocabulary used throughout this Quick Guide and Volume 0.

**Taxonomy source:** <https://github.com/MISP/misp-taxonomies/tree/main/meteorstorm>

The taxonomy is published in the canonical MISP-project taxonomies repository, which every MISP instance fetches through the standard `Administration → Taxonomies → Update Taxonomies` workflow. Once activated by a site administrator and `Enable All Tags` is applied, the five METEORSTORM namespaces are immediately available in the tag picker across the MISP UI. The Volume 0 Chapter 9 walkthrough takes an analyst step-by-step through activation and through the companion SCORP² Galaxy.

**Table 9.1. METEORSTORM MISP tag namespaces.**

| Namespace | Predicate Form | Example Tag |
|---|---|---|
| `meteorstorm:pce` | `meteorstorm:pce="<TAG>"` | `meteorstorm:pce="OR"` |
| `meteorstorm:seg` | `meteorstorm:seg="<TAG>"` | `meteorstorm:seg="GR"` |
| `meteorstorm:svc` | `meteorstorm:svc="<TAG>"` | `meteorstorm:svc="CP"` |
| `meteorstorm:ast` | `meteorstorm:ast="<TAG>"` | `meteorstorm:ast="HW"` |
| `meteorstorm:an` | `meteorstorm:an="<TAG>"` | `meteorstorm:an="IOC"` |

Each tag maps directly to a TAG value from the corresponding data-model layer (Section 8). A single MISP event typically carries one PCE tag, one or more SEG tags, one or more SVC tags, the AST tags affected by the event, and the AN tag that classifies what the analyst now knows. The taxonomy carries the controlled vocabulary; the companion SCORP² Galaxy carries the rich knowledge objects (canonical definitions, ontological rules, and analytic-catalog cross-references) that attach to those tags.

## 10. Maltego Integration (Prometheus Plugin)

Maltego is the recommended graph-based investigation workbench for METEORSTORM. The #maltegoforspace plugin extends Maltego with entities and transforms that map directly onto the METEORSTORM data model, so an analyst can drop a Taxonomic Element Nomenclature onto the graph and resolve its PARENT or TARGET ontology with a right-click. The plugin is distributed as two `.mtz` archives that import into Maltego Community Edition 4.11+ through the standard Import Config wizard. Installation and validation are walked end-to-end in Volume 0 Chapter 10.

### 10.1 Entities

The #maltegoforspace entity bundle adds 31 entities to Maltego: one entity per LAYER and TAG combination across the five METEORSTORM layers, plus one bonus Satellite entity used as an OSINT seed. Every METEORSTORM entity is pre-set with its layer, TAG, label, and Appendix-A description; the analyst supplies the ORDINAL and DESCRIPTION fields to complete the ETEN.

**Table 10.1. #maltegoforspace plugin entity catalog.**

| Entity Group | Count | Examples |
|---|---|---|
| `meteorstorm.PCE.*` | 5 | PCE.TE (Terrestrial Environment), PCE.AQ (Aquatic Environment), PCE.AE (Aerial Environment), PCE.OR (Orbital Environment), PCE.DS (Deep Space Environment) |
| `meteorstorm.SEG.*` | 10 | SEG.LA, SEG.LI, SEG.GR, SEG.US, SEG.AQ, SEG.LO, SEG.HI, SEG.NE, SEG.SP, SEG.DE |
| `meteorstorm.SVC.*` | 3 | SVC.CP (Control Plane), SVC.DP (Data Plane), SVC.HY (Hybrid Service) |
| `meteorstorm.AST.*` | 6 | AST.HW, AST.FW, AST.SW, AST.DA, AST.SI, AST.HY |
| `meteorstorm.AN.*` | 6 | AN.IOC, AN.IOA, AN.ATT, AN.THR, AN.DET, AN.RES |
| `meteorstorm.Satellite`  | 1 | n2yo-integrated OSINT seed; carries NORAD ID and observer geographic position. |

### 10.2 Transforms

The plugin ships five right-click transforms. Four are auto-link transforms that resolve the METEORSTORM ontology by walking the PARENT or TARGET reference field on an entity. The fifth is an OSINT pivot against the public n2yo satellite-tracking API. Each transform appears in the Maltego context menu only on entities of the appropriate input type.

**Table 10.2. #maltegoforspace plugin transform catalog.**

| Transform | Input Entity | What it does |
|---|---|---|
| Show Parent PCE(s) | `meteorstorm.SEG.*` | Reads the segment's parent field, materializes each referenced PCE entity on the graph, and draws the structural-ontology edge. |
| Show Parent Segment(s) | `meteorstorm.SVC.*` | Reads the service's parent field, materializes each referenced Segment entity, and draws the structural-ontology edge. |
| Show Parent Service(s) | `meteorstorm.AST.*` | Reads the asset's parent field, materializes the referenced Service entity, and draws the structural-ontology edge. |
| Show Targets | `meteorstorm.AN.*` | Reads target_refs and target_type, materializes every structural entity the analytic claim attaches to (TOE / TDM / TRE), and draws the analytic-ontology edges. |
| Lookup Satellite Passes (n2yo) | `meteorstorm.Satellite` | Queries the public n2yo API for the next radio passes of the named satellite over the configured observer location. Reads the API key from the entity's `api_key` property; falls back to the `N2YO_API_KEY` environment variable if blank. |

Together, the 31 entities and 5 transforms make every Taxonomic Element Nomenclature in the METEORSTORM data model directly representable on a Maltego graph, and every PARENT or TARGET ontology relationship resolvable as a one-click transform. The recommended operator platform is Kali Linux, where Maltego CE installs via apt and the plugin's Python transform service runs in a virtualenv created by the repository `setup.sh` script.

## Where to Go Next

This Quick Guide is the desk-side reference. Operational depth lives in the SCORP² Cookbook Series: Volume 0 (Foundations) develops the data model and the analytic method end to end; subsequent volumes develop each of the five functions; the Exercises volume develops the Systems Experimentation Integration phase. The METEORSTORM plugin for MISP and the #maltegoforspace plugin for Maltego turn this Quick Guide into a working investigation surface on a Kali Linux workstation.
