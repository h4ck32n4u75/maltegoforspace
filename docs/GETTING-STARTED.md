# Getting started with #maltegoforspace

## About this guide

A first run, step by step, with what each screen should look like. Allow
about twenty minutes, most of it waiting for downloads.

By the end you will have the METEORSTORM entities and transforms installed in
Maltego, a real satellite platform open as a graph, and a live satellite pass
lookup working.

## Why this matters

### Maltego, briefly

Maltego came out of Paterva in South Africa in the late 2000s and did
something the field had not seen: it made the *relationship* the unit of
analysis rather than the record. You start from one thing you know, run a
transform, and the tool returns what that thing is connected to, drawn on a
graph you keep working. Investigation becomes a shape you can see instead of
a spreadsheet you have to hold in your head.

Two decisions made it last. The **entity** is typed and carries structured
properties, so a graph is data rather than a diagram. And the **transform** is
an open extension point, so anyone can teach it a new question. Two decades on
that model is still the reference for open source intelligence work, and the
muscle memory of a generation of analysts sits in it.

### Our history with it

This team has worked in Maltego since roughly 2009, across investigations that
had nothing to do with space, and the habit is the point. When something needs
looking into, the graph is where the thinking happens. We are not proposing a
tool we admire from a distance. We are extending the one we already use, in
the way it was designed to be extended.

That history is also why we know what is missing. Maltego was built for the
internet: domains, addresses, people, companies, infrastructure that answers
when you query it. Every one of those transforms assumes a target with a
network identity.

### What space cyber does not have

Space systems are **cyber-physical and environmentally exposed**. A satellite
is a computer, and it is also an object in a hostile orbit with thermal
limits, radiation exposure, a power budget and a ground track. A ground
station is a rack of servers, and it is also an antenna in weather at a
particular latitude. The link between them is software-defined, and it is also
radio frequency energy crossing a physical path anyone with a receiver can
observe.

Ordinary security tooling handles the first half of each sentence and drops
the second. That gap is where space cyber incidents live: the failure is
rarely purely digital and rarely purely physical, and the people who have to
respond are usually looking at two different pictures that do not reconcile.

There is a second gap, and it is worse. **The discipline has no common
language.** An academic writes about a "space segment", a manufacturer means
something narrower by the same phrase, a regulator means something broader,
and an operator's own architecture diagram uses neither. When an incident
crosses an organizational boundary, and space incidents always do, the first
hour goes on establishing what everybody means. Analysis that cannot be shared
in the same words is analysis that stops at the edge of the organization that
produced it, which is the opposite of collective defense.

### What this repository does about it

`#maltegoforspace` brings the METEORSTORM taxonomy into Maltego as real
entity types, and puts live space data sources beside them on the same canvas.

**A common language, enforced by the tool.** METEORSTORM, *Multiple Environment Threat Evaluation of Resources Space Threats and Operational Risk to Missions*, names
every element of a space platform across five environments: terrestrial, aquatic, aerial,
orbital and deep space. It is a published taxonomy and an
**[official MISP taxonomy](https://github.com/MISP/misp-taxonomies/blob/main/meteorstorm/machinetag.json)**, so it is not our private vocabulary. Here it becomes typed Maltego
entities, which means the vocabulary stops being a document people are
supposed to have read and becomes the thing the tool will actually let you
draw. An element has a layer, a published tag, a published label, an ordinal
and a description, and a parent it must name. You cannot quietly invent a
category, because the entity type does not exist.

That is what makes an analysis portable. A university researcher, a national
agency and a commercial operator can describe the same platform in the same
identifiers, and a finding written against `SEG:GR:Ground:00` means the same
thing in all three organizations.

**The physical world, next to the model.** The n2yo transform asks a public
API when a given satellite will actually pass over a given observer position,
and returns real azimuths, elevations and times. It is deliberately ordinary
OSINT, the same enrichment reflex an analyst applies to a domain or an
address, pointed upward.

The point is not the transform. The point is that it lands on the same graph
as the platform decomposition. The spacecraft that is overhead at 04:12 and
the control plane service that commands it are two nodes in one picture, and
the analyst moves between them without changing tools or mental models. That
is the cyber-physical bridge in one sentence, and it is why this belongs
inside Maltego rather than beside it.

**Resilience analysis, not just incident response.** Because the model carries
parent relationships, the graph answers questions that a flat inventory
cannot. What else does this segment carry? If this link degrades, what stops?
Which elements does more than one environment depend on? The worked example in
this guide contains exactly such an element: a managed SATCOM link that belongs
to both the terrestrial and the orbital environment at once. In a list it is a
row. On the graph it is the node with two parents, and it is the first thing
worth protecting.

### Who this is for

Anyone who has to reason about a space system and explain that reasoning to
somebody else: operators defending their own platforms, agencies and
regulators assessing them, researchers publishing about them, and the
information sharing communities that sit between. The taxonomy is public, the
tooling is published, and the graph format is plain enough to diff and review.

If you already work in Maltego, you have nothing new to learn about the tool.
Only the domain is new.

## Before you start

You need three things.

**Python 3.10 or later, with `venv`, and `bash`.** On Debian or Ubuntu, if
`python3 -m venv --help` fails, install `python3-venv`. Kali has both already.

**Maltego Community Edition 4.11 or later.** Download it from
<https://www.maltego.com/downloads/>. There is no fee for Community Edition,
and it is enough for everything in this guide: no server and no transform hub
subscription are needed, because the transforms here run locally on your own
machine.

**A Maltego account, and one online launch before you need it.** The client
signs in to Maltego's identity service on first start, with multi-factor
authentication if your account has it, and it may update itself and restart.
Do this the day before you plan to work, not while people are waiting for you.

**The repository.** Ask your exercise organizer for it. When the public
release is published this line gains a clone command.

## Step 1. Run the setup script

From the repository root:

```bash
./setup.sh
```

It does two things: it creates the Python environment the transforms run in,
and it builds `meteorstorm-transforms.mtz` with your machine's paths written
into it. That second point matters. The transforms bundle is specific to
where the repository sits on your disk, so if you move the folder later, run
`./setup.sh` again.

It finishes by printing the two files you need next:

```
Setup complete.

Import these two files in Maltego CE (Import Config -> Maltego file):
  1. /path/to/repo/meteorstorm.mtz
  2. /path/to/repo/meteorstorm-transforms.mtz
```

Keep that output on screen. You are about to use both paths.

## Step 2. Open Import Config in Maltego

Start Maltego. On the ribbon, choose the **Import | Export** tab, then
**Import Config**.

![The Import and Export ribbon tab, with Import Config on it](images/01-import-config.png)

This is a one-time step. Once these two files are imported, every future
exercise is just a graph you open.

## Step 3. Import the entity ontology

The Import Wizard opens on **Select File**. Choose `meteorstorm.mtz`, the
first path the setup script printed. You can type the full path into the File
Name box rather than clicking through folders.

![The Import Wizard on its Select File step](images/02-select-file.png)

Press Next. The **Selection** step shows you what is inside the file before
anything is committed: one category of entities containing 31 entity types,
and one category of icons. **Ensure both rows are ticked**, then press Next.
On a first import they arrive ticked already; check rather than assume.

![The Selection step, listing 31 entities and one icon category](images/03-selection.png)

The **Import** step reports what went in. It should read **31 Entities** and
**5 Icons**.

![Import Complete, showing 31 entities and 5 icons](images/04-entities-imported.png)

Those numbers are your check that the import worked. The wizard reports
totals only, with no breakdown of what was new or replaced, so if you see
fewer than 31 entities something did not import and it is worth doing again
before you continue. Press Finish.

**If you ever import this file a second time**, to pick up a newer version,
the Selection step arrives with both rows **unticked** and Maltego will report
*"Nothing was imported"* if you simply press Next. Tick them yourself. Maltego
also will not replace an entity that already exists, so to take a genuinely
updated ontology you have to remove the old entities first: quit Maltego,
delete `~/.maltego/<version>/config/Maltego/Entities/METEORSTORM/`, start it
again and import.

## Step 4. Import the transforms

Run **Import Config** again, this time choosing `meteorstorm-transforms.mtz`,
the second path. Tick both rows as before.

This time the summary should read **5 Local Transforms** and **1 Transform
Sets**.

![Import Complete, showing 5 local transforms and 1 transform set](images/05-transforms-imported.png)

Press Finish. Installation is done. Everything from here is using it.

## Step 5. Build and open the example graph

The repository ships a worked example: a SATCOM provider and its customers,
enumerated from the CISA and FBI joint advisory AA22-076A. The threats are the
advisory's; the platform they sit on is representative rather than any real
operator's, and resolves to nothing in the world.

Build its graph:

```bash
python3 tools/build_scenario_mtgx.py aa22-076-satcom
```

Then in Maltego choose **File, Open** and open
`scenarios/aa22-076-satcom/graphs/all_scenarios.mtgx`.

![The AA22-076 SATCOM platform open in Maltego, 22 entities and 21 links](images/06-graph-open.png)

The status bar reads **22 entities, 21 links**.

## Step 6. Read the graph

The shape is the METEORSTORM decomposition, and it reads top to bottom:

- **PCE**, the environments the platform operates in. Here, terrestrial and
  orbital.
- **SEG**, the segments inside those environments: ground, link, user, space.
- **SVC**, the services each segment runs: control plane, data plane, hybrid.
- **AST**, the assets that make up those services: hardware, software,
  firmware, data, signal.

Look at the two crossing edges near the top. `SEG:LI:Link:00`, the managed
SATCOM link, belongs to **both** environments, because the link exists on the
ground and in orbit at once. An element with more than one parent is not a
mistake in the drawing. It is the thing an exercise most wants to see,
because whatever happens to that link happens in two places.

Below the assets sits a fifth row that is not part of that chain:

- **AN**, the analytic layer. Seven threats, each drawn from the advisory.

An analytic element names no parent. It anchors to the elements it concerns
through its **target field**, and the links from that row are labelled `TOE`,
Target of Exploitation, rather than `PARENT`. That is the difference between
what the platform *is* and what is known *about* it, and it is why the two
kinds of link are drawn differently.

## Step 7. Look at what an entity carries

Click any node. Two panels on the right fill in.

![The property view of an asset, showing every field of the nomenclature](images/07-entity-properties.png)

The **Detail View** names the concrete entity type, for example
`Hardware Asset (AST-HW)`, and the value `AST:HW:Hardware:00`.

The **Property View** breaks that identifier into its parts, each a real
field you can search and filter on:

| Field | Example | What it is |
| --- | --- | --- |
| Layer | AST | which of the four structural layers |
| Tag | HW | the published two letter code |
| Label | Hardware | the published name for that code |
| Ordinal | 00 | which instance, when there are several |
| Description | SATCOM Terminal: the VSAT terminal at a customer site | what this one actually is |
| Parent | SVC:HY:Hybrid:00 | the element above it |

**The label is not free text.** It is the published name for the tag, and the
thing that makes this instance specific goes in the description. That is why
you see `AST:HW:Hardware:00` and `AST:HW:Hardware:01` rather than two
invented names: the ordinal tells them apart, and the description says which
is which.

**Parent** is a reference to another element, which is what the transforms
follow in the next step.

Here is the whole thing on a real entity, `AST:HW:Hardware:00`, as Maltego
shows it. The Detail View names the type and the identifier; the Property View
below breaks the identifier into the fields you can search and filter on:

![The Detail View and Property View of AST:HW:Hardware:00, showing Type, ETEN, Layer, Tag, Label, Ordinal, Description, Parent and Subsystem](images/13-eten-entity-fields.png)

Seven of those nine fields come straight from the enumeration. **Subsystem** is
the only optional one, and **Description** is the only one you author.

## Step 8. Run a transform

Right-click any element and choose **Run Transforms**. Type part of the
transform name into the search box: the same transform also appears under
several category rows, and the search box is the reliable route.

Four transforms follow the structure:

| Transform | Run it on | It returns |
| --- | --- | --- |
| Show Parent PCE(s) | a Segment | the environments containing it |
| Show Parent Segment(s) | a Service | the segments containing it |
| Show Parent Service(s) | an Asset | the services containing it |
| Show Targets | an Analytic element | the elements it concerns |

Try **Show Parent PCE(s)** on `SEG:LI:Link:00`. Both environments come back,
which is how you confirm the transforms read the whole parent chain rather
than the first entry.

### The other kind of link: an analytic element and its target

The transforms above walk the structural chain. The analytic layer is walked
differently, because it is joined to the platform differently.

Right-click any of the seven threats along the bottom. Exactly one transform is
offered, because a threat is not part of the parent chain and the Show Parent
transforms do not apply to it:

![The context menu on a threat entity, offering only Show Targets](images/16-threat-transform-menu.png)

**Show Targets** returns the elements the threat concerns, read from its
`target_refs` property rather than from `parent`:

![Running Show Targets on AN:THR:Threat:00, returning the element it targets](images/17-threat-transform-run.png)

That is the whole difference in one screen. `parent` answers *what is this part
of*. `target_refs` answers *what does this finding concern*. A threat can point
at an asset, a service, a segment or an environment, and the seven here point
at five different levels of the platform.

## Step 9. Add your own evidence to the graph

A graph is a record, not a picture. Three ways to put your own work into it:

**Notes.** Free text on an entity, shown by a small note icon on the node.
This is where an observation or a decision belongs, so it travels with the
graph instead of living in your head.

**Attachments.** Right-click an entity and its toolbar appears. The paperclip
opens **Attach File(s) or URL(s)**.

![The Attach File(s) or URL(s) dialog, opened from an entity](images/12-attach-file.png)

Attach a packet capture, a screenshot, a log extract, a ticket URL, or the
advisory the element was enumerated from, pinned to the element it concerns.

**Properties.** Fill in the description and the optional subsystem field on
elements you add yourself. Anything in a field can be searched and filtered;
anything in prose cannot.

## Step 10. Optional, look up real satellite passes

This is the one part that reaches the internet. It calls the public
n2yo.com API and needs an API key, which is free from
<https://www.n2yo.com/api/>.

Drop a **Satellite** entity onto a graph from the Entity Palette, and fill in
its properties: the NORAD catalogue ID of the satellite, your observer
latitude, longitude and altitude, and your n2yo API key. The example below
uses the International Space Station, NORAD 25544.

![A Satellite entity on a graph](images/08-satellite-entity.png)

The entity arrives pre-filled with a worked example, so you can see the shape
of every field before you change anything:

![The Satellite entity Property View: Satellite, NORAD Catalog ID, Observer Longitude, Observer Latitude, Observer Altitude, Days, Minimum Elevation, and an empty n2yo.com API Key](images/14-satellite-fields.png)

| Field | What to enter |
| --- | --- |
| Satellite | Free text. A display name; it does not have to match the catalogue. |
| NORAD Catalog ID | The catalogue number. ISS is `25544`. This is the authoritative identifier. |
| Observer Longitude | Your position, decimal degrees. East positive. |
| Observer Latitude | Your position, decimal degrees. North positive. |
| Observer Altitude | Metres above sea level. `0` is fine. |
| Days (1-10) | How far ahead to look. |
| Minimum Elevation (degrees) | Ignore passes lower than this above the horizon. |
| n2yo.com API Key | Your free key from n2yo.com. Blank by default. |

**The key goes in the last field.** Click its value cell and paste the key in:

![The n2yo.com API Key row of the Property View being edited, with a placeholder value typed in](images/15-satellite-apikey.png)

The key lives on the entity, in your graph, on your machine. Nothing in this
repository stores it and nothing sends it anywhere except n2yo.com. If you
share a graph, remember the key travels with it: clear the field first.

Right-click the entity, and find **Lookup Satellite Passes (n2yo)** through the
search box.

![Finding the satellite pass transform through the search box](images/09-run-transform.png)

It returns a new entity, linked to the satellite, summarising the upcoming
passes over the position you gave.

![The result on the graph, a linked entity summarising the passes](images/10-passes-result.png)

Select it to see what came back: the pass detail as notes, and the same data
as individual properties, one per value.

![The returned entity, showing notes and per-pass properties](images/11-passes-properties.png)

Each pass carries its start, maximum and end azimuth, the compass bearing for
each, the maximum elevation, and UTC timestamps.

This is the point of the whole repository in one screen. A platform you have
enumerated in METEORSTORM terms and a spacecraft that is genuinely overhead
at a predictable time sit on the same canvas, in the workbench analysts
already use, and you move between them without changing tools.

If you prefer not to store the key on the entity, leave the key field blank
and export `N2YO_API_KEY` in the shell you launch Maltego from instead.
Without a key the transform stops and tells you so; nothing breaks.

## Step 11. Author your own platform

Copy the example folder, replace its `scenarios.yaml`, and build:

```bash
cp -r scenarios/aa22-076-satcom scenarios/my-platform
# edit scenarios/my-platform/scenarios.yaml
python3 tools/build_scenario_mtgx.py my-platform
```

Every element needs a layer, a published tag, the published label for that
tag, an ordinal, a description, and a parent. Ordinals count up per layer and
tag pair across the whole platform rather than restarting.

The graph builds deterministically: the same scenario file produces a
byte-identical graph every time, so you can diff two versions and see exactly
what changed.

## When something does not work

**`./setup.sh` fails on venv.** Install your distribution's `python3-venv`
package and run it again.

**Maltego will not open.** It needs an account and an online sign-in on first
launch. If you are on an isolated network, connect it once elsewhere first.

**The import reported fewer than 31 entities.** A row was not ticked on the
Selection step. Run Import Config again and tick both.

**Right-click shows no METEORSTORM transforms.** Either the transforms bundle
was not imported, or you moved the repository folder after running
`./setup.sh`, which invalidates the paths inside the bundle. Run `./setup.sh`
again and re-import `meteorstorm-transforms.mtz`.

**The transform menu is hard to navigate.** Use its search box rather than
the category rows.

**The satellite lookup says a key is required.** Put the key in the entity's
`n2yo.com API Key` field, or export `N2YO_API_KEY` before launching Maltego.

## A note on the data

The threats in the example are real. They come from the CISA and FBI joint
advisory AA22-076A, which describes actual activity against SATCOM networks
and which the US government attributed to Russian state-sponsored actors. Each
one quotes the advisory language it came from.

The platform is not. It is a representative SATCOM architecture, not any real
operator's: no company is named, and there are no addresses, hostnames,
accounts or indicators. Nothing resolves to anything in the world and nothing
names a victim. Keep it that way in anything you author from it.

The one component that reaches a live service is the n2yo lookup, which asks a
public API about publicly catalogued objects.

## Appendix A. The taxonomy: TEN

The Taxonomic Element Nomenclature is the METEORSTORM data model. It names
every element a space platform decomposes into, so two organizations
describing the same system arrive at the same identifiers.

![The METEORSTORM data model: four structural layers, each a category containing the next.](images/ten-data-model.png)

A TEN names a **category**, never one specific thing. It carries four fields,
and all four are published:

```
LAYER - TAG - LABEL - DEFINITION

PCE - TE - Terrestrial Environment - Operational zones on or under land,
                                     on Earth or beyond.
```

| Field | What it holds |
| --- | --- |
| **LAYER** | The structural layer the element belongs to: `PCE`, `SEG`, `SVC` or `AST`. |
| **TAG** | The two-letter code naming the element inside that layer. |
| **LABEL** | The published plain-English name for the tag. |
| **DEFINITION** | The framework's own wording. It reads the same on every platform and is never edited. |

**You look a TEN up; you never invent one.** Saying how a category applies to
your actual system is the ETEN description's job, in Appendix B, and never an
edit to a definition here.

The four structural layers decompose the platform in order, and every element
names a parent in the layer above it.

### Layer 1, PCE, Primary Capability Environment

*Operational zone in which a capability primarily exists or is exercised.* `PCE` is the root and names no parent.

| TEN | Label | Definition |
| --- | --- | --- |
| `PCE-TE` | Terrestrial Environment | Operational zones on or under land, on Earth or beyond. |
| `PCE-AQ` | Aquatic Environment | Operational zones on, in, or under water, including the seabed and water beneath land or ice, on Earth or any other planet or moon. |
| `PCE-AE` | Aerial Environment | Atmospheric operational zones spanning low-altitude, high-altitude, and near-space regions. |
| `PCE-OR` | Orbital Environment | Operational zones in orbit around a planet or moon, or in Earth-Moon space. |
| `PCE-DS` | Deep Space Environment | Operational zones beyond Earth-Moon space, outside any planet or moon orbit. |

### Layer 2, SEG, Segment

*Service and asset enclaves that compose the system across environments.* Each names a PCE parent.

| TEN | Label | Definition |
| --- | --- | --- |
| `SEG-LA` | Launch | Services and assets for primary launch operations, from land, water, or air. |
| `SEG-LI` | Link | Services and assets enabling platform communications across signal paths. |
| `SEG-GR` | Ground | Services and assets on or under land for primary platform operations, where most control plane activity takes place. |
| `SEG-US` | User | Services and assets for primary end-user operations. |
| `SEG-AQ` | Aquatic | Services and assets on, in, or under water, including the seabed and water beneath land or ice, on Earth or any other planet or moon, for primary platform operations. |
| `SEG-LO` | Low Altitude | Aerial services and assets in the lower atmosphere. |
| `SEG-HI` | High Altitude | Aerial services and assets above the lower atmosphere but below near space. |
| `SEG-NE` | Near Space | Aerial services and assets above high altitude and below orbital regions. |
| `SEG-SP` | Space | Services and assets in orbit around a planet or moon, or in Earth-Moon space. |
| `SEG-DE` | Deep Space | Services and assets beyond Earth-Moon space, outside any planet or moon orbit. |

### Layer 3, SVC, Service

*Functional planes that organize control and data responsibilities.* Each names a SEG parent.

| TEN | Label | Definition |
| --- | --- | --- |
| `SVC-CP` | Control Plane | Services for managing and orchestrating platform control functions. |
| `SVC-DP` | Data Plane | Services for managing and orchestrating mission product functions. |
| `SVC-HY` | Hybrid Service | Services integrating both control and data plane functionalities. |

### Layer 4, AST, Asset

*Asset classes composing the system and its interfaces.* Each names an SVC parent, and may carry an optional subsystem tag, because one physical asset often serves several services on a space platform.

| TEN | Label | Definition |
| --- | --- | --- |
| `AST-HW` | Hardware Asset | Physical components supporting platform operations. |
| `AST-FW` | Firmware Asset | Embedded control code governing hardware functions. |
| `AST-SW` | Software Asset | Applications and logic executing operational tasks. |
| `AST-DA` | Data Asset | Information generated, processed, or consumed by the platform. |
| `AST-SI` | Signal Asset | Communication channels and transmission frequencies. |
| `AST-HY` | Hybrid Asset | Composite elements combining multiple asset types. |

### The analytic layer

A fifth layer, `AN`, carries the findings: analytic constructs for threat,
detection and resilience. Its six elements have no parent. They **anchor** to
the structural elements they concern through a target field, which is why the
Show Targets transform exists.

![The analytic layer: six findings elements, each anchoring to platform elements through one of three target fields.](images/an-analytic-layer.png)

| Target field | Carried by | Names |
| --- | --- | --- |
| **TOE** Target of Exploitation | `AN-IOC`, `AN-IOA`, `AN-ATT`, `AN-THR` | the platform elements the adversary activity is directed at |
| **TDM** Target of Detection Method | `AN-DET` | the platform elements the signature observes |
| **TRE** Target of Resilience Enhancement | `AN-RES` | the platform elements the measure protects |

A target field may name a platform element in any layer, the environment
included. It never names another analytic element. The analytic layer is
outside the scope of this guide, which covers the decomposition itself.

## Appendix B. The nomenclature: ETEN

A TEN names a category. An **ETEN names one real element on one real
platform**. The identifier is five colon-delimited fields, and the first four
are not yours to choose:

```
LAYER : TAG : LABEL : ORDINAL : Description

SEG:LI:Link:00:Managed SATCOM Link: the communications link leased from or
                                    provided by the SATCOM provider, carrying
                                    customer traffic between the terminal and
                                    the teleport.
```

Written out as a field block, which is how you should record an element, it
carries **six** fields. The
identifier is the first five; PARENT is the sixth, and it is what joins the
element to the rest of the platform:

```
LAYER         SEG  Segment (L2)
TAG           LI
LABEL         Link
ORDINAL       00
PARENT        PCE:TE:Terrestrial:00,PCE:OR:Orbital:00
DESCRIPTION   Managed SATCOM Link: the communications link leased from or
              provided by the SATCOM provider, carrying customer traffic
              between the terminal and the teleport.
```

| Field | What it holds | Where it comes from |
| --- | --- | --- |
| **LAYER** | `PCE`, `SEG`, `SVC` or `AST`. | The taxonomy. |
| **TAG** | The two-letter code for the element. | The taxonomy, Appendix A. Never invented. |
| **LABEL** | The published Label for that tag, written exactly as published. | The taxonomy. Not free text. |
| **ORDINAL** | Two digits from `00`, counted per layer and tag pair across the whole platform. | The enumeration. Never re-used, never renumbered. |
| **PARENT** | Every element one layer up that this element belongs to, comma separated. Empty only for `PCE`. | The enumeration. At least one, and more than one is normal. |
| **DESCRIPTION** | One plain sentence saying what this instance is on this platform. | You. It is the only field you author. |

Several parents are separated by commas, and that is exactly what you will see
in Maltego: click `SEG:LI:Link:00` and its **Parent** property reads
`PCE:TE:Terrestrial:00,PCE:OR:Orbital:00`. It is not one or the other. The
Show Parent transforms split on that comma, which is how they return both
environments rather than the first.

### Which layer does the element belong to

Most enumeration mistakes are layer mistakes, so each layer is a gate the
candidate has to pass before it is enumerated there:

| Layer | You are naming | Not |
| --- | --- | --- |
| `PCE` | a **WHERE**, an operational zone | a thing inside that zone |
| `SEG` | an **ENCLAVE**, a grouping of services and assets | the zone it sits in, or the hardware inside it |
| `SVC` | a **RESPONSIBILITY**, what the platform does | what it is built from |
| `AST` | a **CONCRETE ELEMENT**, a real component the platform is built from | the function it serves |

`PCE` and `SEG` share several tag names: Orbital and Space, Aquatic, Deep
Space. They are not the same thing. The tiebreak question is *am I naming a
zone, or a group of services and assets?* A zone is `PCE`. A group is `SEG`.

### The ontology: every child names its parent

The parent link is what makes an enumeration a graph rather than a list, and
it is what the Show Parent transforms traverse.

- `PCE` is the root and names no parent.
- A segment names one or more environments.
- A service names one or more segments.
- An asset names one or more services.
- **Never zero.** No element is an orphan.

That is the whole ontology. Four layers and a parent field; there is nothing
else to learn, and nothing in this appendix depends on anything else.

Read "one or more" literally. An element may name several parents, and that is
not an error to be tidied away: it is a shared element. `SEG:LI:Link:00` names
both the terrestrial and the orbital environment, because the managed link
exists on the ground and in orbit at once. Its PARENT field reads
`PCE:TE:Terrestrial:00,PCE:OR:Orbital:00`, so it is not an orphan: it reaches
an environment twice over. It is usually the most consequential thing in the
picture.

Analytic elements are the exception. They name no parent, and anchor to the
structural elements they concern through their target field.

### Reading the CONOPS figure

The figure lists the enumeration one layer at a time, in decomposition order,
`PCE` then `SEG` then `SVC` then `AST`. Each layer carries its published
predicate. Each element carries its ETEN, the instance name from its
DESCRIPTION, and its PARENT field.

![The AA22-076 enumeration, one layer at a time in decomposition order. Each layer shows its published predicate; each element shows its ETEN, its instance name and its PARENT field.](images/eten-conops.png)

Everything printed on that figure comes from one of four places, and the
generator refuses to draw anything that does not:

| On the figure | Where it comes from |
| --- | --- |
| The layer name and the sentence under it | `taxonomy/machinetag.json`, verbatim |
| `LAYER:TAG:LABEL:ORDINAL` and the name beneath it | The element's own ETEN fields |
| `PARENT ...` | The element's PARENT field, comma separated |
| The counts on the title line | Derived from the enumeration, never typed |

Read it downward and you have the decomposition. Read any `PARENT` value and
you have the edge: it is the same string as the ETEN of the element one layer
up, which is what lets a machine follow the chain and what the Show Parent
transforms traverse.

### Three rules worth stating on their own

**The label is not free text.** `AST:HW:Hardware:00` is an ETEN.
`AST:HW:SATCOM Terminal:00` is not, however tempting, because the label slot
belongs to the taxonomy and the instance name belongs in the description.

**The ordinal is what separates instances.** Two terminals are
`AST:HW:Hardware:00` and `AST:HW:Hardware:01`, and the description says which
is which. A new site is a new ordinal, not a restructuring.

**One identifier carries one description, everywhere.** The same ETEN in a
deck, a workbook, a detection signature, a ticket and a graph describes the
same thing in the same words. That is the property that makes an enumeration
worth sharing outside the team that wrote it.

### The worked example

The exercise in this guide is a SATCOM provider and its customers, enumerated
from the CISA and FBI joint advisory AA22-076A. Twenty-two elements: the figure
above, the graph you opened at step 5, and the tables below are the same
enumeration told three times.

The tables are clustered the way the figure is, one per environment with its
segments, services and assets beneath it, highest environment first. The
managed link sits between the two, because neither contains it. Reading the
tables in order and reading the figure top to bottom give you the same
platform in the same sequence.

<!-- eten-table:start -->

**`PCE:OR:Orbital:00` · Satellite Constellation Regime**

| ETEN | Description | Parent |
| --- | --- | --- |
| `PCE:OR:Orbital:00` | Satellite Constellation Regime: the orbital regime the provider's space segment occupies. | none, `PCE` is the root |
| `SEG:SP:Space:00` | Space Segment: the satellites providing the SATCOM service. | `PCE:OR:Orbital:00` |

**`SEG:LI:Link:00` · Managed SATCOM Link**, which no environment contains: it spans 2 of them, and is listed between them here as it is drawn between them in the figure

| ETEN | Description | Parent |
| --- | --- | --- |
| `SEG:LI:Link:00` | Managed SATCOM Link: the communications link leased from or provided by the SATCOM provider, between the teleport, the space segment and customer terminals. | `PCE:TE:Terrestrial:00,PCE:OR:Orbital:00` |
| `SVC:HY:Hybrid:00` | Terminal Management Service: terminal administration bridging control and data planes: configuration and update of equipment at the SATCOM edge. | `SEG:LI:Link:00` |
| `AST:HW:Hardware:00` | SATCOM Terminal: the VSAT terminal at a customer site, the physical edge of the SATCOM network. | `SVC:HY:Hybrid:00` |
| `AST:FW:Firmware:00` | Terminal Firmware: embedded control code on the SATCOM terminal, subject to vulnerability management and patching. | `SVC:HY:Hybrid:00` |
| `AST:SI:Signal:00` | SATCOM Uplink Channel: the communication channels and transmission frequencies of the managed SATCOM link. | `SVC:HY:Hybrid:00` |

**`PCE:TE:Terrestrial:00` · Provider Ground Estate**

| ETEN | Description | Parent |
| --- | --- | --- |
| `PCE:TE:Terrestrial:00` | Provider Ground Estate: the terrestrial estate where the SATCOM provider runs its teleport and network management. | none, `PCE` is the root |
| `SEG:GR:Ground:00` | Provider Teleport: the provider hub earth station carrying network management and gateway traffic for the SATCOM service. | `PCE:TE:Terrestrial:00` |
| `SVC:CP:Control Plane:00` | Network Management Plane: the services managing and orchestrating SATCOM network control functions, including account and access management. | `SEG:GR:Ground:00` |
| `AST:SW:Software:00` | Remote Access Tooling: administrative tooling used to reach terminals and network equipment: the advisory names Telnet, FTP, SSH, SCP and VNC. | `SVC:CP:Control Plane:00` |
| `AST:DA:Data:00` | Administrative Accounts: local, backup and administrative accounts used to access, manage and administer the SATCOM network. | `SVC:CP:Control Plane:00` |
| `SEG:US:User:00` | Customer Site: a customer environment behind a SATCOM terminal, reached over the managed link. | `PCE:TE:Terrestrial:00` |
| `SVC:DP:Data Plane:00` | Customer Data Plane: the services carrying customer mission and product traffic across the SATCOM service. | `SEG:US:User:00` |
| `AST:HW:Hardware:01` | Provider-Managed Customer System: a system on the customer network that the provider manages, the object of the provider-to-customer trust relationship. | `SVC:DP:Data Plane:00` |

**The analytic layer**, which names no structural parent: each element anchors to what it concerns through its target field

| ETEN | Description | Target |
| --- | --- | --- |
| `AN:THR:Threat:00` | State-sponsored actors use insecure remote access tools to reach SATCOM terminals and network equipment. | TOE `AST:SW:Software:00` |
| `AN:THR:Threat:01` | Unauthorized use of local or backup accounts within the SATCOM network. | TOE `AST:DA:Data:00` |
| `AN:THR:Threat:02` | Adversary exploits the provider-to-customer trust relationship to reach customer networks and data. | TOE `AST:HW:Hardware:01` |
| `AN:THR:Threat:03` | Traffic from the SATCOM network to other unexpected network segments. | TOE `SEG:LI:Link:00` |
| `AN:THR:Threat:04` | Brute force login attempts over SATCOM network segments against management accounts. | TOE `SVC:CP:Control Plane:00` |
| `AN:THR:Threat:05` | Adversary generates unexpected SATCOM terminal to SATCOM terminal traffic between compromised customer edges. | TOE `AST:HW:Hardware:00` |
| `AN:THR:Threat:06` | Exploitation of known vulnerabilities in terminal firmware, operating systems and software. | TOE `AST:FW:Firmware:00` |

<!-- eten-table:end -->

Read back against the rules: every label is a published label, every ordinal
counts per tag, every non-root element names at least one parent, one element
names two, and every description is one sentence about that instance and
traceable to the advisory it came from.
