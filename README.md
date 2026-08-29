# #maltegoforspace

METEORSTORM entities and transforms for Maltego, so a space platform can be
enumerated, linked and reasoned about in the workbench analysts already know.

`#maltegoforspace` `#spacecollectivedefense`

## Why this exists

Open source intelligence work has a home, and it is Maltego. Two decades of
investigative practice have settled there: the entity model, the transform
pattern, the graph as the unit of thought, and the muscle memory of analysts
who reach for it without being told to. It is the best OSINT workbench in the
world and it did not get there by accident.

Space cyber does not have that. The discipline is young, the vocabulary is
still being written, and the tooling tends to arrive as bespoke scripts that
die with the engagement that produced them.

This repository is the bridge. It equips our **[Space Cybersecurity Operations
and Resilience Platform Professional (SCORP²)™][scorp]** community with the
workbench rather than beside it, so an analyst investigating a satellite
ground segment works the same way they already investigate anything else: drop
an entity, right-click, follow the graph. Nothing new to learn about the tool.
Only the domain is new.

Two pieces make that bridge.

**METEORSTORM**, *Multiple Environment Threat Evaluation of Resources Space
Threats and Operational Risk to Missions*, supplies the taxonomy and the
ontology: **the common language the community needs.** It is a published
taxonomy, and an
**[official MISP taxonomy][misp-meteorstorm]**, that names every element of a
space platform across five layers, from the environment it operates in down to
the individual asset, and an ontology that says how those elements relate:
every element names its parent, and an analytic finding names what it
concerns. This repository turns those 30 taxonomic elements into real Maltego
entity types, so a platform decomposition is a graph with typed nodes and
enforced parent relationships instead of a diagram someone drew once.

**[N2YO](https://www.n2yo.com/)** supplies the live sky. The satellite pass
transform reaches the public n2yo.com API and returns real orbital pass
predictions for a satellite over an observer location. That is classical
OSINT, pointed upward: the same enrichment reflex an analyst applies to a
domain or an address, applied to a spacecraft that is genuinely overhead at a
genuinely predictable time.

That transform is one example of the space-specific enrichment this workbench
will support, not the end of it. **Tell us what capabilities you want to
see.** Open an issue with the source you work from and the question you need
it to answer, and it becomes a candidate transform.

Together they are the point. A platform enumerated in METEORSTORM terms sits
on the same canvas as a satellite whose passes you just looked up, and the
analyst moves between them without changing tools or mental models.

## What you get

Thirty-one Maltego entity types in one category: the 30 METEORSTORM taxonomic
elements across all five layers, plus a Satellite entity for the pass lookup.
And five right-click transforms:

| Transform | On | Returns |
| --- | --- | --- |
| Show Parent PCE(s) | a Segment | the environment or environments that contain it |
| Show Parent Segment(s) | a Service | the segment or segments that contain it |
| Show Parent Service(s) | an Asset | the service or services that contain it |
| Show Targets | an Analytic element | the platform elements it concerns |
| Lookup Satellite Passes (n2yo) | a Satellite | upcoming passes over an observer location, from n2yo.com |

The three parent transforms read the element's own `parent` reference and
materialise what it points at, so the decomposition traverses in both
directions and a shared element shows every parent it has rather than the
first one. **Show Targets** works differently, because an analytic element is
not part of that chain: it reads `target_refs` and returns the elements the
finding concerns, which may sit at any layer.

## Getting started

**New here? Read [docs/GETTING-STARTED.md](docs/GETTING-STARTED.md).** It
walks the whole first run step by step with a screenshot of every dialog, and
tells you what each screen should say so you can tell it worked. About twenty
minutes.

The short version. Prerequisites: `python3` 3.10 or later with `venv`, `bash`,
and Maltego Community Edition 4.11 or later.

```bash
./setup.sh
```

That builds the runtime the transforms run in and generates the transform
bundle with this machine's paths baked in. Then import two files in Maltego
through Import Config, `meteorstorm.mtz` first and
`meteorstorm-transforms.mtz` second.

`INSTALL.md` carries the full procedure, including what each import should
report so you can tell it worked. `ADMIN.md` covers regenerating the entity
ontology, which maintainers need and end users do not.

## The example scenario

`scenarios/aa22-076-satcom/` is a worked platform: a SATCOM provider and its
customers, enumerated from the CISA and FBI joint advisory AA22-076A.
Twenty-two elements, every one cited to the advisory: fifteen structural
elements and seven threats in the analytic layer. It is the fastest way to see
a decomposition on a graph.

```bash
python3 tools/build_scenario_mtgx.py aa22-076-satcom
```

Then open `scenarios/aa22-076-satcom/graphs/all_scenarios.mtgx` in Maltego. To
author your own, copy that folder, replace `scenarios.yaml`, and run the
builder against your folder name.

## What is real here, and what is not

**The threats are real.** They come from the CISA and FBI joint advisory
AA22-076A, which describes actual activity against SATCOM networks and which
the US government attributed to Russian state-sponsored actors. Each of the
seven threats in the example quotes the advisory language it came from.

**The platform is not.** The provider, its teleport, its customer sites and
its terminals are a representative SATCOM architecture, not any real
operator's. No company is named, and there are no addresses, hostnames,
accounts or indicators of any kind. Nothing here resolves to anything in the
world and nothing names a victim.

That separation is deliberate, and it is the whole method: the advisory says
what happened, and the enumeration says where it lands on a platform. Keep it
that way in anything you author from this.

It ships as a **pilot, to gather public feedback**. Because every element and
every threat cites the advisory, you can check the mapping against the source
and tell us where it is wrong. That is the point of publishing it.

The one component that reaches the internet is the n2yo satellite pass lookup,
which asks a public API about publicly catalogued objects.

## Licence and trademarks

**PolyForm Shield 1.0.0.** Any purpose is a permitted purpose, except
providing a product that competes with this one. Use it, run it, modify it,
build on it internally, at no fee. You may not resell it, offer it as a paid
service, or use it to build a competing product. See `LICENSE`.

The licence covers the code. It grants **no rights in the marks**:
METEORSTORM, #maltegoforspace, SCOR, SCORP² and 303 Overwatch are reserved.
See `TRADEMARK.md`, which also says what you may do without asking.

[misp-meteorstorm]: https://github.com/MISP/misp-taxonomies/blob/main/meteorstorm/machinetag.json
[scorp]: https://start.ethicallyhacking.space
