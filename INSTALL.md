# METEORSTORM: Install (End User)

What you get: six Maltego entities (five METEORSTORM taxonomy layers + a
Satellite entity) and five right-click transforms (four auto-link transforms
for the METEORSTORM ontology + one n2yo radio-pass lookup).

## Prerequisites

- `python3` (3.10+) with the `venv` module
- `bash`
- Maltego Community Edition 4.11+

## 1. Run the setup script

From the repo root:

```bash
./setup.sh
```

This installs the Python runtime that Maltego will invoke per right-click
(`meteorstorm-transforms/.venv`) and writes `meteorstorm-transforms.mtz` with
this machine's paths baked in. **Safe to re-run** any time.

It does **not** rebuild the entity ontology: that's already pre-built and
shipped as `meteorstorm.mtz` in the repo root.

## 2. Import the two .mtz files into Maltego CE

This is a one-time GUI step. Maltego doesn't offer an import CLI.

1. Launch Maltego CE.
2. **Import Config** (home tab → Import Config, or `Import | Export` →
   `Import Config`).
3. Pick **Maltego file (.mtz)**.
4. Import `meteorstorm.mtz` first. Accept everything. Its Import
   Complete page reports **31 Entities, 5 Icons** (verified on Maltego
   4.12.1).
5. Repeat the wizard for `meteorstorm-transforms.mtz`. Accept everything.
   Its Import Complete page reports **5 Local Transforms, 1 Transform
   Sets** (verified on Maltego 4.12.1). The wizard reports totals only,
   with no new vs replaced breakdown, so these counts are how you know
   the import took.

After this the entity palette shows the new entities and right-click shows the
new transforms when you click on the matching entity type.

## 3. (Optional) Enable the n2yo lookup

The `Lookup Satellite Passes (n2yo)` transform talks to the public n2yo.com
API and needs a free API key. Register at <https://www.n2yo.com/api/> and copy
your key.

**The normal way: put it on the entity.** Every Satellite entity carries an
`n2yo.com API Key` property. Paste the key into that field and the transform
uses it. The key lives in your graph, on your machine, and travels with the
graph if you share it, so clear the field before you do.

**The fallback: an environment variable.** If the entity's key field is blank,
the transform reads `N2YO_API_KEY` from the environment instead:

```bash
echo 'export N2YO_API_KEY=your-key-here' >> ~/.bashrc
source ~/.bashrc
```

**Launch Maltego from that same shell**: local transforms inherit the
launching shell's environment, so a desktop icon will not see the variable.

With neither, the transform prints a message naming both options and stops.
Nothing breaks.

## 4. Open the example scenario

`scenarios/aa22-076-satcom/` is the recommended starting example: a
SATCOM provider platform enumerated from CISA advisory
AA22-076A, fully synthetic. Open
`scenarios/aa22-076-satcom/graphs/all_scenarios.mtgx` in Maltego CE
(File, Open) and the 15-element decomposition appears with every node
carrying its ETEN. See that folder's README for how it regenerates.

## 5. Smoke test

**METEORSTORM auto-link:**
1. Drop a `meteorstorm.AST.HW` (Hardware) entity onto a new graph.
2. Set `parent` = `SVC:CP:Control Plane:00` in the property panel.
3. Right-click → Transforms → **Show Parent Service(s)**.
4. A `meteorstorm.SVC.*` Service entity appears, linked, with its fields
   populated.

**n2yo (if you set the API key):**
1. Drop a `maltegoforspace.Satellite` onto a new graph.
2. The defaults already point at the ISS over a sample observer location.
3. Right-click → Transforms → **Lookup Satellite Passes (n2yo)**.
4. A `SatellitePasses` entity appears with a pass count in its value and the
   azimuth fields in its Note.

## Updating

After a `git pull`:

```bash
./setup.sh
```

…then re-import whichever .mtz file changed. Maltego's import wizard will
offer to overwrite existing definitions.

## Files at the repo root after setup

| File | Purpose |
|---|---|
| `meteorstorm.mtz` | Entity ontology (shipped pre-built, portable) |
| `meteorstorm-transforms.mtz` | Local-transform registration (built by `setup.sh`, machine-specific) |
| `meteorstorm-transforms/.venv/` | Python runtime invoked by Maltego per right-click |

## Maintainer / admin

If you need to regenerate `meteorstorm.mtz` (e.g. you edited the ontology
source) see [`ADMIN.md`](ADMIN.md). End users don't need to do that.
