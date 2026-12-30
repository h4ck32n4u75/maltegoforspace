#!/bin/sh
# A closed practice network on this computer: the simulated remote access gateway of Kestrel Orbital, and you.
# Nothing here is real. No packet leaves this computer. It needs no administrator rights and leaves nothing behind.
#   ./practice-network.sh                 opens a shell in the practice network. Type exit to close it
#   ./practice-network.sh "COMMAND"       runs one command in it
set -eu
[ -n "${PRACTICE:-}" ] || exec env PRACTICE=1 unshare --user --map-root-user --net --pid --fork --kill-child --mount-proc sh "$0" "$@"
HERE=$(cd "$(dirname "$0")" && pwd)
TMP=$(mktemp -d); trap 'rm -rf "$TMP"' EXIT
unshare --net sleep infinity & FAR=$!
until [ "$(readlink /proc/$FAR/ns/net)" != "$(readlink /proc/self/ns/net)" ] 2>/dev/null; do sleep 0.05; done
there() { nsenter --target "$FAR" --net "$@"; }
# No IPv6, so that a capture has only the scan
for s in "" there; do $s sh -c 'for f in /proc/sys/net/ipv6/conf/*/disable_ipv6; do echo 1 > $f; done' 2>/dev/null || true; done
ip link add practice type veth peer name gateway
ip link set gateway netns "$FAR"
ip link set practice address 02:00:00:00:00:20; there ip link set gateway address 02:00:00:00:00:30
ip link set lo up; ip link set practice up; there ip link set lo up; there ip link set gateway up
ip addr add 198.51.100.20/32 dev practice; ip route add 203.0.113.0/24 dev practice
there ip addr add 203.0.113.30/32 dev gateway; there ip route add 198.51.100.20/32 dev gateway
there python3 "$HERE/gateway.py" "$TMP" > "$TMP/log" 2>&1 &
n=0; until grep -q ready "$TMP/log" 2>/dev/null; do n=$((n + 1)); [ $n -lt 100 ] || { cat "$TMP/log"; exit 1; }; sleep 0.05; done
if [ $# -gt 0 ]; then sh -c "$*"
else echo "Practice network. The gateway is 203.0.113.30, you are 198.51.100.20. Type exit to close it."; 
    # an own prompt: the usual one shows "root" here, but you have no administrator rights
    if command -v bash >/dev/null; then PS1='practice network$ ' bash --norc -i || true; else PS1='practice network$ ' sh -i || true; fi
fi
