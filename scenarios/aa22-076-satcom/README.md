# Example: SATCOM Provider Network (AA22-076)

The recommended starting example, enumerated from the CISA and FBI Joint
Cybersecurity Advisory AA22-076A: a SATCOM provider and its customers, 22
enumerated elements, every one cited to the advisory, fifteen structural and
seven analytic.

The threats are the advisory's and describe real activity. The platform is
representative, not any real operator's: no company is named and there are no
addresses, hostnames, accounts or indicators.

## Contents

- `scenarios.yaml`: the enumeration itself. Edit this to change the
  platform, then rebuild the graphs.
- `graphs/`: built from that file by `tools/build_scenario_mtgx.py`. Open
  `all_scenarios.mtgx` in Maltego CE (File, Open).

## Regenerate

```bash
python3 tools/build_scenario_mtgx.py aa22-076-satcom
```

## Two structural notes

**The dual parent.** The file nests a strict tree, so `SEG:LI:Link:00` sits
under `PCE:TE:Terrestrial:00` and names its second parent,
`PCE:OR:Orbital:00`, in `additional_parents`. The builder reads that key: both
parents land in the entity's `parent` property and both edges are drawn, so
the graph carries the full chain rather than the tree.

**The analytic layer.** The seven threats under `analytics:` have no
structural parent. Each anchors to what it concerns through its `target_refs`
field, and the builder draws those edges labelled with the target type, `TOE`,
rather than `PARENT`.
