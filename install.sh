#!/usr/bin/env bash
# Installs Maltego for Space for this user only. It needs no administrator rights and adds no permanent service.
#   ./install.sh          install or update
#   ./install.sh --back   go back to the version before the last update
#   ./install.sh --remove remove the program. Keys and chains stay.
set -euo pipefail
: "${HOME:?}"
APP="${MFS_HOME:-$HOME/.local/opt/maltego-for-space}"
BIN="${MFS_BIN:-$HOME/.local/bin}"
MENU="${MFS_MENU:-$HOME/.local/share/applications}"
DESK="${MFS_DESKTOP:-$(xdg-user-dir DESKTOP 2>/dev/null || echo "$HOME/Desktop")}"
DOCS="${MFS_GRAPHS:-$HOME/Maltego for Space}"
SRC="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
ICON="maltego-for-space.desktop"
say() { printf '%s\n' "$*"; }

case "${1:-}" in
  --back)
    [ -L "$APP/previous" ] || { say "There is no earlier version."; exit 1; }
    now=$(readlink "$APP/current"); old=$(readlink "$APP/previous")
    ln -sfn "$old" "$APP/current"; ln -sfn "$now" "$APP/previous"
    say "The version is now $("$BIN/mfs" --version). Start Maltego again."; exit 0 ;;
  --remove)
    rm -f "${BIN:?}/mfs" "${MENU:?}/${ICON:?}" "${DESK:?}/${ICON:?}"
    rm -f "${APP:?}/current" "${APP:?}/previous" "${APP:?}/icon.png"
    if [ -d "${APP:?}/releases" ]; then rm -r "${APP:?}/releases"; fi
    say "Removed. Keys and chains stay. In Maltego, remove the hub item Maltego for Space."; exit 0 ;;
  "") ;;
  *) say "Use: ./install.sh [--back | --remove]"; exit 2 ;;
esac

PY="${PYTHON:-python3}"
"$PY" -c 'import sys; sys.exit(sys.version_info < (3, 11))' || { say "Python 3.11 or later is necessary."; exit 1; }
command -v maltego >/dev/null || say "Note: Maltego is not installed. Install it and sign in before the first start. Tested with Maltego 4.15.0."

NAME="$(date +%Y%m%d-%H%M%S)"
NEW="$APP/releases/$NAME"
mkdir -p "$NEW" "$BIN" "$MENU"
cp -r "$SRC/mfs" "$SRC/taxonomy" "$SRC/scenarios" "$SRC/skills" "$SRC/docs" "$SRC/requirements.txt" "$SRC/LICENSE" "$NEW/"
say "Installing the Python libraries. This takes one to five minutes, it depends on your connection."
"$PY" -m venv "$NEW/.venv"
"$NEW/.venv/bin/pip" install -q --disable-pip-version-check -r "$NEW/requirements.txt"
(cd "$NEW" && .venv/bin/python -W ignore -m mfs --version >/dev/null)

# The new version becomes active only now, after it started without a fault.
if [ -L "$APP/current" ]; then ln -sfn "$(readlink "$APP/current")" "$APP/previous"; fi
ln -sfn "$NEW" "$APP/current"
cat > "$BIN/mfs" <<EOF
#!/usr/bin/env bash
export PYTHONPATH="$APP/current"
exec "$APP/current/.venv/bin/python" -W ignore -m mfs "\$@"
EOF
chmod 755 "$BIN/mfs"
"$BIN/mfs" icon "$APP/icon.png"
cat > "$MENU/$ICON" <<EOF
[Desktop Entry]
Type=Application
Name=Maltego for Space
Comment=Starts Maltego with the METEORSTORM service
Exec=$BIN/mfs start %F
Icon=$APP/icon.png
Terminal=false
Categories=Network;Security;
EOF
if [ -d "$DESK" ]; then
  cp "$MENU/$ICON" "$DESK/$ICON"; chmod 755 "$DESK/$ICON"
  gio set "$DESK/$ICON" metadata::xfce-exe-checksum "$(sha256sum "$DESK/$ICON" | cut -d' ' -f1)" 2>/dev/null || true
fi
# The example, in a folder that is easy to find. It never replaces a file of the user.
mkdir -p "$DOCS"
for g in "$NEW"/scenarios/*/graphs/*.mtgx; do
  if [ ! -e "$DOCS/$(basename "$g")" ]; then cp "$g" "$DOCS/"; fi
done
# The two reports of each training company, as text files with the name of the company, for guide 4b.
for t in "$NEW"/scenarios/*/sources/*.md; do
  who="${t%/sources/*}"; f="$DOCS/$(basename "$who" | tr '-' ' '), report $(basename "$t" .md | tr '-' ' ').txt"
  if [ -e "$t" ] && [ ! -e "$f" ]; then cp "$t" "$f"; fi
done
# The simulated packet captures of the training companies, for Wireshark.
for c in "$NEW"/scenarios/*/captures/*.pcap; do
  if [ -e "$c" ] && [ ! -e "$DOCS/$(basename "$c")" ]; then cp "$c" "$DOCS/"; fi
done
# The address sheet of the exercise about the site.
for t in "$NEW"/scenarios/*/practice/*; do
  if [ -e "$t" ] && [ ! -e "$DOCS/$(basename "$t")" ]; then cp "$t" "$DOCS/"; fi
done
# The plugin that lets Wireshark read the drone messages of the third exercise.
for l in "$NEW"/scenarios/*/wireshark/*.lua; do
  if [ -e "$l" ] && [ ! -e "$DOCS/$(basename "$l")" ]; then cp "$l" "$DOCS/"; fi
done
# The orbit file for Gpredict and the saved table of NOAA, for the exercise about passes.
P="$NEW/scenarios/kestrel-passes"
if [ -d "$P/orbit data" ] && [ ! -e "$DOCS/orbit data" ]; then cp -r "$P/orbit data" "$DOCS/"; fi
for n in "$P"/noaa*.txt; do
  if [ -e "$n" ] && [ ! -e "$DOCS/$(basename "$n")" ]; then cp "$n" "$DOCS/"; fi
done
# The closed practice network of the first exercise.
if [ -d "$NEW/scenarios/kestrel-platform" ] && [ ! -e "$DOCS/practice network" ]; then
  mkdir "$DOCS/practice network"; cp "$NEW"/scenarios/kestrel-platform/practice-network.sh "$NEW"/scenarios/kestrel-platform/gateway.py "$DOCS/practice network/"
fi
# Keep this version, the one before it, and each version that an open Maltego still uses.
keep="$NAME $(basename "$(readlink "$APP/previous" 2>/dev/null || echo none)")"
for p in /proc/[0-9]*/cwd; do
  w="$(readlink "$p" 2>/dev/null || true)"
  case "$w" in "$APP"/releases/*) w="${w#"$APP"/releases/}"; keep="$keep ${w%%/*}" ;; esac
done
for d in "${APP:?}"/releases/*; do
  n="$(basename "$d")"
  case " $keep " in *" $n "*) ;; *) rm -r "${APP:?}/releases/${n:?}" ;; esac
done
say "Installed: $("$BIN/mfs" --version)"
say "The example graph is in the folder: $DOCS"
say "The training guides start here: $APP/current/docs/training/README.md"
say "First use: read README.md, part 'Connect Maltego'. Test it with: $BIN/mfs doctor"
