"""The first exercise: the practice scan, its capture, the platform and the graphs say the same."""
import json
import shutil
import struct
import subprocess
from pathlib import Path

import pytest
import yaml

from mfs import chain as ch, training as t

HERE = Path(__file__).parents[1] / "scenarios/kestrel-platform"
ADDRESS = t.HOSTS[f"vpn.{t.DOMAIN}"]
RECORD = Path(__file__).parents[3] / "records/harness-test/kestrel/chain.json"


def packets():
    b, at, out = (HERE / "captures/kestrel orbital platform, practice scan.pcap").read_bytes(), 24, []
    while at < len(b):
        n = struct.unpack("<IIII", b[at:at + 16])[2]
        out.append(b[at + 16:at + 16 + n])
        at += 16 + n
    return out


def test_the_capture_shows_the_open_and_the_closed_ports():
    ip = [f for f in packets() if f[12:14] == b"\x08\0"]
    dot = lambda x: ".".join(map(str, x))
    assert {dot(f[26:30]) for f in ip} == {ADDRESS, "198.51.100.20"}
    assert all(f[12:14] in (b"\x08\0", b"\x08\x06") for f in packets())            # only the scan and ARP
    first = {}
    for f in ip:
        if dot(f[26:30]) == ADDRESS:
            first.setdefault(struct.unpack(">H", f[34:36])[0], f[47])
    assert first == {22: 0x14, 443: 0x14, 1194: 0x12, 8443: 0x12}                  # RST, ACK is closed. SYN, ACK is open
    closed = [(dot(f[26:30]), struct.unpack(">H", f[34:36])[0]) for f in ip if f[47] & 0x14 == 0x14]
    assert sorted(closed) == [(ADDRESS, 22), (ADDRESS, 443)]                       # the filter of the README. RST without ACK ends an open connection
    assert "`tcp.flags.reset == 1 && tcp.flags.ack == 1`" in (HERE / "README.md").read_text()
    assert {p for p, _ in t.OPEN[ADDRESS]} == {1194, 8443}
    assert any(f"vpn.{t.DOMAIN}".encode() in f for f in ip)                        # the certificate


def test_the_platform_is_the_signed_chain_word_for_word():
    if not RECORD.is_file():
        pytest.skip("the record is only in the private repository")
    signed = {n["eten"]: n for n in json.loads(RECORD.read_text())["chain"]["nodes"]}
    c = ch.read_file(HERE / "scenarios.yaml")[0]
    assert not [f for f in ch.check(c.nodes) if f.fault]
    for n in c.nodes:
        s = signed[n.key]
        assert (n.short_name, n.description, n.parents) == (s["short_name"], s["description"], s["parents"])
    assert {k for k, n in signed.items() if k[:2] != "AN" and any(x["source"] == "S1" for x in n["sources"])} == {n.key for n in c.nodes}


def test_nothing_of_the_incident_is_in_it():
    text = json.dumps(yaml.safe_load((HERE / "scenarios.yaml").read_text())).lower()
    assert not [w for w in ("incident", "maint-02", "attack", "2 watts") if w in text]


def test_each_element_of_the_graphs_knows_its_parents():
    """Error 221: the field Parent was empty, so Show Parents gave nothing."""
    chain = {n.key: n for n in ch.read_file(HERE / "scenarios.yaml")[0].nodes}
    for name, count in (("start", 1), ("result", 6)):
        nodes = [n for c in ch.read_graph(HERE / f"graphs/kestrel orbital platform, {name}.mtgx")[0] for n in c.nodes]
        assert len(nodes) == count
        for n in nodes:
            assert (n.parents, n.short_name, n.description) == (chain[n.key].parents, chain[n.key].short_name, chain[n.key].description)


def test_the_practice_network_answers_and_leaves_nothing():
    if not shutil.which("nmap") or subprocess.run(["unshare", "--user", "--map-root-user", "--net", "true"], capture_output=True).returncode:
        pytest.skip("no nmap, or this computer does not permit a closed network")
    r = subprocess.run([HERE / "practice-network.sh", f"ip -o addr; nmap -Pn -n -p 22,443,1194,8443 {ADDRESS}"], capture_output=True, text=True, timeout=40)
    assert r.returncode == 0, r.stderr
    state = {l.split("/")[0]: l.split()[1] for l in r.stdout.splitlines() if "/tcp" in l}
    assert state == {"22": "closed", "443": "closed", "1194": "open", "8443": "open"}
    shell = subprocess.run([HERE / "practice-network.sh"], input="echo in\nexit\n", capture_output=True, text=True, timeout=20)
    assert "practice network$ " in shell.stderr and "root@" not in shell.stderr    # no root and no name of the computer in the prompt
    assert "eth0" not in r.stdout                                                  # no way out of the closed network
    assert not subprocess.run(["pgrep", "-f", "gateway.py /tmp/tmp"], capture_output=True, text=True).stdout
