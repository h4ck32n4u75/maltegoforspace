# Kestrel Orbital, the attack path

**Kestrel Orbital is hypothetical, and its data is simulated.** The addresses are 192.0.2.x, 198.51.100.x and 203.0.113.x. All are reserved for examples.

The question of this exercise: where on the way could the company have seen the attack? The recording is from 2026-12-19 22:33 to 2026-12-20 15:41 UTC.

| File | What it is |
|---|---|
| `captures/kestrel orbital, attack path.pcap` | 41 packets, for Wireshark. Simulated and shortened |
| `graphs/kestrel orbital incident, start.mtgx` | The start graph: seven elements of the platform |
| `practice/kestrel practice.rules` | Two practice rules for Suricata |
| `practice/kestrel orbital, practice logs.txt` | Log records for the Console of Kibana, on a test server |
| `practice/kestrel orbital, practice change now.txt` | One more log record, with the time of the moment |
| `scenarios.yaml` | The chain **Kestrel Orbital incident (training)** with 34 elements |
| `make_graphs.py` | The program that makes the start graph |

The chain is an example for training.

The installer puts the capture, the practice files and the start graph in the folder `Maltego for Space`.

**The practice files are not a part of the METEORSTORM chain.** Use them only on a test server, never on the server of a company.

For Suricata, in the folder `Maltego for Space`:

```
mkdir -p "suricata results"
TZ=UTC suricata -v -r "kestrel orbital, attack path.pcap" -S "kestrel practice.rules" -l "suricata results"
cat "suricata results/fast.log"
```

`TZ=UTC` gives the times in UTC. The result has two lines, one for each rule. Suricata 8 also prints a warning for rule 1000001: `SYN-only to port(s) 3389:3389 w/o direction specified, disabling for toclient direction`.
It has no effect here: the rule looks only at packets that go to the station control server.

What to know about the recording:

- It was recorded at two places: outside the gateway, and inside the station control network.
- The gateway puts its own address on the traffic of each remote user. So the remote desktop connection comes from 192.0.2.30, and not from the address of the user.
- The messages in which the two sides of the VPN agree on the keys are left out. A real recording has them, and many more packets.
