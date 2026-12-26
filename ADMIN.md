# METEORSTORM: Admin / Build

For maintainers regenerating the ontology bundle. End users don't run this , 
they use `./setup.sh` and the pre-built `meteorstorm.mtz` shipped in the repo.

## When to run the admin build

- You edited `tools/build_meteorstorm_mtz.py` (added/changed entities, fields,
  vocabularies, or category structure).
- You changed icon themes / monograms.
- You bumped the `version.properties` target Maltego version.
- You added a transform under `meteorstorm-transforms/transforms/` (you can
  also rebuild just the transforms bundle by running `./setup.sh`).

Pure transform-code edits don't require an admin build: Maltego invokes the
Python source live; only the .mtz needs rebuilding if you change the transform
**registration** (display name, input entity, set membership).

## Before you run it

The entity builder reads `taxonomy/machinetag.json` and copies every Label and
Definition from it verbatim. That file is an unchanged copy of
[`meteorstorm/machinetag.json`](https://github.com/MISP/misp-taxonomies/blob/main/meteorstorm/machinetag.json)
in MISP/misp-taxonomies, version 3. When MISP publishes a new version:

1. Replace `taxonomy/machinetag.json` with the new file.
2. Run `./tools/admin-build.sh`.
3. Run `.venv-build/bin/python tools/build_scenario_mtgx.py aa22-076-satcom`. It needs `PyYAML`.
4. Copy changed definitions into `docs/GETTING-STARTED.md` and
   `scenarios/METEORSTORM_Quick_Guide.md`.

## Run it

```bash
./tools/admin-build.sh
```

This creates `.venv-build/` (Pillow) for icon rendering, rebuilds
`meteorstorm.mtz`, and then runs the same end-user steps to refresh
`meteorstorm-transforms.mtz`. Idempotent.

## Commit policy

- **Commit `meteorstorm.mtz`** after any admin build: that's what end users
  consume.
- **Do NOT commit `meteorstorm-transforms.mtz`**: its XML contains absolute
  filesystem paths specific to the building machine. End users regenerate it
  via `./setup.sh`.
- **Do NOT commit `.venv-build/` or `meteorstorm-transforms/.venv/`**: both
  are machine-specific Python environments.

`.gitignore` already covers the two venvs, the machine-specific bundle, and
the transform registry CSVs that `project.py` regenerates on every run.

## Adding a new transform

1. Drop a new `<ClassName>.py` under `meteorstorm-transforms/transforms/`.
   Subclass `DiscoverableTransform`, implement `create_entities`.
2. Add a `Transform(...)` entry to `TRANSFORMS` in
   `tools/build_meteorstorm_transforms_mtz.py`, including `set_name` if it
   should live in its own TransformSet.
3. Run `./setup.sh` (end-user path is enough: no Pillow needed for this
   change) and re-import `meteorstorm-transforms.mtz` in Maltego.

## Adding a new entity

1. Edit `tools/build_meteorstorm_mtz.py`. Add an `Entity(...)` to `ENTITIES`.
   New entities default to the METEORSTORM category + icon-rendering; set
   `category=`, `namespace=`, and `builtin_icon=True` to deviate (see the
   `SATELLITE` entity for a reference).
2. If a new icon theme is needed, add it to `ICON_THEME`.
3. Run `./tools/admin-build.sh`.
4. Commit the updated `meteorstorm.mtz`.

## File map (admin perspective)

| Path | Purpose |
|---|---|
| `tools/admin-build.sh` | Full rebuild entry: creates both venvs, runs both builders |
| `tools/build_meteorstorm_mtz.py` | Builds the entity ontology. Reads `taxonomy/machinetag.json` at build time; it is not itself the source of truth |
| `taxonomy/machinetag.json` | The official MISP taxonomy file, version 3. Every Label and Definition in the bundle comes from these, verbatim |
| `tools/build_meteorstorm_transforms_mtz.py` | Builder for the local-transforms bundle |
| `tools/requirements.txt` | `Pillow`: admin-only |
| `meteorstorm-transforms/requirements.txt` | `maltego-trx` + `requests`: runtime |
