# Example: SATCOM Provider Network (AA22-076)

The recommended starting example, modeled on the CISA and FBI Joint
Cybersecurity Advisory AA22-076A: a SATCOM provider and its customers, 22
enumerated elements, fifteen structural and seven analytic.

The description of each threat quotes the advisory. The advisory describes
possible threats, not one incident. The platform, and the element that each
threat targets, are our model. The platform is not any real operator's: no
company is named and there are no addresses, hostnames, accounts or
indicators.

## Contents

- `scenarios.yaml`: the enumeration itself. Edit this to change the
  platform, then rebuild the graphs.
- `graphs/`: built from that file by `mfs build`. Open the graph in Maltego
  (File, Open).

## Regenerate

```bash
mfs build scenarios/aa22-076-satcom/scenarios.yaml scenarios/aa22-076-satcom/graphs
```

## Two structural notes

**The dual parent.** The file nests a strict tree, so `SEG:LI:Link:00` sits
under `PCE:TE:Terrestrial:00` and names its second parent,
`PCE:OR:Orbital:00`, in `additional_parents`. The builder reads that key: both
parents land in the entity's `parent` property and both edges are drawn, so
the graph carries the full chain rather than the tree.

**The analytic layer.** The seven threats under `analytics:` have no
structural parent. Each anchors to what it concerns through its `target_refs`
field, and the builder draws those links as red dashed arrows with the name
"Target of Exploitation".
