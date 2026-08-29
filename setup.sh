#!/usr/bin/env bash
# End-user setup. Idempotent.
#
# What this does:
#   1. Creates the runtime venv that Maltego will invoke for local transforms
#      (meteorstorm-transforms/.venv with maltego-trx + requests).
#   2. Rebuilds meteorstorm-transforms.mtz with this machine's absolute paths
#      baked in. The entity ontology .mtz (meteorstorm.mtz) is shipped pre-
#      built and is NOT rebuilt here: that's an admin task that requires
#      Pillow for icon rendering. See ADMIN.md if you need to regenerate it.
#
# Run from anywhere; the script cd's to the repo root.
set -euo pipefail

REPO="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$REPO"

PY="${PYTHON:-python3}"

if [ ! -f meteorstorm.mtz ]; then
  echo "ERROR: meteorstorm.mtz is missing from the repo root." >&2
  echo "This file should be shipped with the package. If you're a maintainer," >&2
  echo "rebuild it with: ./tools/admin-build.sh" >&2
  exit 1
fi

echo ">> [1/2] runtime venv (meteorstorm-transforms/.venv/)"
[ -d meteorstorm-transforms/.venv ] || "$PY" -m venv meteorstorm-transforms/.venv
meteorstorm-transforms/.venv/bin/pip install -q --upgrade pip
meteorstorm-transforms/.venv/bin/pip install -q -r meteorstorm-transforms/requirements.txt

echo ">> [2/2] build transforms bundle (meteorstorm-transforms.mtz)"
"$PY" tools/build_meteorstorm_transforms_mtz.py

echo
echo "Setup complete."
echo
echo "Import these two files in Maltego CE (Import Config -> Maltego file):"
echo "  1. $REPO/meteorstorm.mtz"
echo "  2. $REPO/meteorstorm-transforms.mtz"
echo
echo "Optional: the n2yo satellite-pass transform needs a free key from"
echo "https://www.n2yo.com/api/. Paste it into the Satellite entity's"
echo "'n2yo.com API Key' property. To keep it off the graph instead, leave"
echo "that field blank and export N2YO_API_KEY in the shell you launch"
echo "Maltego from:"
echo "  export N2YO_API_KEY=your-key-here"
