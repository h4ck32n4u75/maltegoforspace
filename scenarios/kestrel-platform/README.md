# Kestrel Orbital, the platform before the incident

**Nothing here is real.** The domain ends in `.example`, and the addresses are 203.0.113.x and 198.51.100.x. All are reserved for examples.

The question of this exercise: what can a person on the internet see of this satellite operator, and which part of the platform is it?

| File | What it is |
|---|---|
| `graphs/kestrel orbital platform, start.mtgx` | The domain, and the remote access gateway from the platform description |
| `graphs/kestrel orbital platform, result.mtgx` | The two sides on one graph, joined at the same device |
| `captures/kestrel orbital platform, practice scan.pcap` | The scan of the practice network, for Wireshark |
| `captures/kestrel orbital, normal pass.pcap` | One normal pass on 2026-12-19: three telecommands and the telemetry, for Wireshark. Simulated |
| `practice-network.sh`, `gateway.py` | The practice network: a simulated gateway in a closed network on your computer |
| `scenarios.yaml`, `make_graphs.py` | The platform, and the program that makes the graphs |
| `make_normal_pass.py` | The program that makes the capture of the normal pass |

## The practice network

It needs Nmap and no administrator rights. No packet leaves your computer. The installer puts it in the folder `Maltego for Space`.

```
cd ~/"Maltego for Space/practice network"
./practice-network.sh
nmap -Pn -n -p 22,443,1194,8443 --script ssl-cert 203.0.113.30
exit
```

Scan only a network that is yours, or one for which you have written permission.

## Filters for Wireshark

| Question | Filter | Result |
|---|---|---|
| Which ports are open? | `tcp.flags.syn == 1 && tcp.flags.ack == 1` | 1194 and 8443 answer with SYN, ACK |
| Which ports are closed? | `tcp.flags.reset == 1 && tcp.flags.ack == 1` | 22 and 443 answer with RST, ACK |
| What is the device? | `tls.handshake.certificate` | The certificate has the name `vpn.kestrel-orbital.example`. Click the packet, then open Transport Layer Security, Certificate, signedCertificate, subject |

If Wireshark stops at the start with the text "Dissector bug", its packages do not have the same version. Update both: `sudo apt update && sudo apt install wireshark libwireshark-data`.

An open port shows that the device can be reached. It does not show an attack, and it does not show a fault.
