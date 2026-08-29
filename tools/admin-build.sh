#!/usr/bin/env bash
# Admin / maintainer build. Rebuilds BOTH the portable entity ontology and the
# machine-specific transforms bundle. End users should run ./setup.sh instead
#: they don't need Pillow or to regenerate icons.
#
# Idempotent: safe to re-run. Creates two venvs:
#   .venv-build/                  Pillow, used by tools/build_*.py
#   meteorstorm-transforms/.venv  maltego-trx + requests, invoked by Maltego at right-click time
#
# Outputs:
#   meteorstorm.mtz               entity ontology (portable; commit after rebuild)
#   meteorstorm-transforms.mtz    local transform registration (paths baked in; do NOT commit)
#
# Run from anywhere; the script cd's to the repo root.
set -euo pipefail

REPO="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$REPO"

PY="${PYTHON:-python3}"

echo ">> [1/4] build-tools venv (.venv-build/)"
[ -d .venv-build ] || "$PY" -m venv .venv-build
.venv-build/bin/pip install -q --upgrade pip
.venv-build/bin/pip install -q -r tools/requirements.txt

echo ">> [2/4] build entity ontology (meteorstorm.mtz)"
.venv-build/bin/python tools/build_meteorstorm_mtz.py

echo ">> [3/4] transforms-plugin venv (meteorstorm-transforms/.venv/)"
[ -d meteorstorm-transforms/.venv ] || "$PY" -m venv meteorstorm-transforms/.venv
meteorstorm-transforms/.venv/bin/pip install -q --upgrade pip
meteorstorm-transforms/.venv/bin/pip install -q -r meteorstorm-transforms/requirements.txt

echo ">> [4/4] build transforms bundle (meteorstorm-transforms.mtz)"
.venv-build/bin/python tools/build_meteorstorm_transforms_mtz.py

echo
echo "Admin build complete."
echo
echo "  - meteorstorm.mtz             rebuilt; commit if you changed the ontology."
echo "  - meteorstorm-transforms.mtz  rebuilt with this machine's paths; do NOT commit."
echo
echo "End-user smoke test (Import Config -> Maltego file, in this order):"
echo "  1. $REPO/meteorstorm.mtz"
echo "  2. $REPO/meteorstorm-transforms.mtz"
