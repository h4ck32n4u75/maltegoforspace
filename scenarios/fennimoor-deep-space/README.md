# Fennimoor Deep Space, a hypothetical company for training

**SYNTHETIC. Nothing here is real.** The company, the partner, the files and the incident are invented. They have no relation to a real company or university. The addresses are 192.0.2.x, 198.51.100.x and 203.0.113.x: all are reserved for examples. The content of the encrypted sessions is random numbers. No file of a mission, no password and no attack tool is in the captures.

At night, 14 files leave the archive of a space mission. The account belongs to a university, a partner of many years. Did the partner take them?

| File | What it is |
|---|---|
| `sources/1-platform.md`, `sources/2-incident.md` | The two reports for Rubani. Report 2 tells what the company found: read it after the captures |
| `captures/fennimoor deep space, 1 laboratory network.pcap` | At the switch of the laboratory, 2026-12-11 22:00 to 2026-12-12 09:05 UTC: DHCP, ARP, SSH and a connection to the internet |
| `captures/fennimoor deep space, 2 mission network.pcap` | At the partner gateway, 2026-12-11 14:02 to 2026-12-12 01:27 UTC: SSH, and records by syslog |
| `practice/fennimoor deep space, inventory.csv` | The registered computers of the laboratory |
| `practice/fennimoor deep space, switch record.txt` | When the switch saw each hardware address for the first time |
| `graphs/fennimoor deep space, start.mtgx` | The start graph: the access of the partner, before the incident |
| `graphs/fennimoor deep space, result.mtgx` | The graph after the incident, with the laboratory test computer, the threat, the attack path, the signature and the measure |
| `scenarios.yaml`, `make_graphs.py` | Two chains, examples for training: **Fennimoor Deep Space before the incident (training)** with 6 elements, and **Fennimoor Deep Space incident (training)** with 12 elements, a detection rule and a playbook. And the program that makes the graphs |

The chain comes with the product. So the actions Show Detection Rule and Show Playbook find the rule and the playbook of this chain. The rule is a proposal: it was not run on real logs.

The installer puts the graphs, the reports, the captures and the practice files in the folder `Maltego for Space`. There, a report has the name of the folder first, for example `fennimoor deep space, report 1 platform.txt`.

All times are in UTC. In Wireshark: View, Time Display Format, UTC Date and Time of Day. No other setting is necessary.

## Filters for Wireshark

| Question | Capture | Filter | What to look at |
|---|---|---|---|
| Who logged in, and from where? | 2 | `syslog.msg contains "LOGIN"` | The account and the address |
| Which program did the visitor use? | 2 | `ssh.protocol && ip.dst == 203.0.113.10 && tcp.dstport == 22` | The name of the client |
| What does the archive see? | 2 | `ssh.kex.hassh && ip.dst == 203.0.113.50` | The address and the fingerprint: right-click SSH Protocol, Expand Subtrees, then scroll down to hassh |
| Which files were read at night? | 2 | `syslog.msg contains "3312"` | The names and the sizes |
| Who says a name in the laboratory? | 1 | `dhcp.option.hostname` | Click a packet, then Option 12 in the details: the name. Client MAC address: the hardware address |
| Who answered the search of the security laptop? | 1 | `arp.dst.proto_ipv4 == 192.0.2.90 && arp.opcode == 2` | Nine answers. Compare each hardware address with the inventory |
| Who asks for many neighbors? | 1 | `arp.src.hw_mac == 02:00:00:00:10:4d` | The addresses, one after the other |
| What went to the internet? | 1 | `ip.addr == 198.51.100.199` | The times. Then Statistics, Conversations, tab TCP. The window rounds to 1 MB. For more: `tshark -r "fennimoor deep space, 1 laboratory network.pcap" -q -z conv,tcp` |

## The same with Zeek
Zeek writes short lines about the traffic. The Zeek package of Kali did not work in our test, so this way uses the container of the Zeek project. These commands were run with Zeek 9.0.2. The first run downloads the container, more than 500 megabytes on the disk. Zeek then reads only the file: the container has no network.

This part is optional, and it works only if Docker is already on your computer. The exercise does not need it. If Docker says "permission denied", type `sudo` before `docker`.
```
cd ~/"Maltego for Space"
docker run --rm --network none --user "$(id -u):$(id -g)" -v "$PWD":/work -w /work zeek/zeek:latest zeek -C -r "fennimoor deep space, 1 laboratory network.pcap"
docker run --rm --network none -v "$PWD":/work -w /work zeek/zeek:latest sh -c 'zeek-cut -u ts host_name mac < dhcp.log' | column -t
docker run --rm --network none -v "$PWD":/work -w /work zeek/zeek:latest sh -c 'zeek-cut -u ts id.orig_h id.resp_h client < ssh.log' | column -t
docker run --rm --network none -v "$PWD":/work -w /work zeek/zeek:latest sh -c 'zeek-cut -u ts id.orig_h id.resp_h id.resp_p conn_state orig_bytes resp_bytes < conn.log' | column -t
```
Zeek writes its logs into the folder in which you start it. In `conn.log`, one long connection can have more than one line: Zeek begins a new line after five minutes without a packet. The state OTH says that Zeek did not see the beginning of the connection.

## Your exercise
Open capture 2 and find the evening visit of the partner on 2026-12-11, session 3311. Which file did it read, and how large is it? How many seconds did the visit take? Why does this visit fit the partner, and the visit of the night does not?

Search only in a network that is yours, or with permission. An account is not a person.
