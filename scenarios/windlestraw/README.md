# Windlestraw Satellite Internet, a hypothetical company for training

**SYNTHETIC. Nothing here is real.** The company, the clinic, the institute and the incident are invented. The addresses are 192.0.2.x, 198.51.100.x and 203.0.113.x, and the names end in `.example`: all are reserved for examples. The "stolen file" is only the word SIMULATED again and again. The downlink was written by a program: no antenna was used. Look only at your own link, never at the link of another person.

Malware sends files to the address of a clinic. The clinic says that it has no server. Who is right?

| File | What it is |
|---|---|
| `sources/1-platform.md`, `sources/2-incident.md` | The two reports for Rubani. Report 2 tells what the company found: read it after the captures |
| `captures/windlestraw, institute edge.pcap` | The place where the network of the institute meets the internet, 115 packets |
| `practice/windlestraw, downlink.ts` | The signal of the station before the uplink, an MPEG transport stream, 403 packets. Its times are not real |
| `captures/windlestraw, clinic router.pcap` | The outside of the router of the clinic, 45 packets |
| `practice/windlestraw, clinic firewall log.txt` | The log of the firewall in this router |
| `practice/windlestraw, address sheet.txt` | Who has which address |
| `practice/windlestraw, practice event for misp.json` | An event for your own test server of MISP. The import was not tested yet |
| `graphs/windlestraw, start.mtgx` | The first graph of the video, if you do not want to draw it |
| `graphs/windlestraw, downlink, chain.mtgx` | The graph of the chain |
| `scenarios.yaml`, `make_graphs.py` | The chain **Windlestraw downlink (training)** with 15 elements, a detection rule and a playbook, an example for training, and the program that makes the graphs |

The chain comes with the product. So the actions Show Detection Rule and Show Playbook find the rule and the playbook of this chain. The rule is a proposal: it was not run on real logs.

The installer puts the graphs, the reports, the captures and the practice files in the folder `Maltego for Space`. There, a report has the name of the folder first, for example `windlestraw, report 1 platform.txt`.

All times are in UTC. In Wireshark: View, Time Display Format, UTC Time of Day.

## Filters for Wireshark

| Question | Capture | Filter | What to look at |
|---|---|---|---|
| Which name does the malware ask for? | institute | `dns` | The name, the address and the time to live |
| Who sends with the address of the clinic? | institute | `ip.src == 203.0.113.77` | Time to Live in the IP header, as a column |
| What is for the clinic in the signal? | downlink | `dvb_data_mpe.dst_mac == 02:00:00:00:00:77` | Payload Scrambling Control |
| What arrives for port 10080? | clinic | `tcp.dstport == 10080` | The number of packets |
| Does an answer leave the clinic? | clinic | `tcp.srcport == 10080` | The number of packets |
| Can this recorder see packets that leave? | clinic | `ip.src == 203.0.113.77` | The number of packets |

## The same with Zeek
The Zeek package of Kali could not be installed when this file was written (2026-12-30). The Zeek project also gives its program as a container, a closed box that brings the program with everything it needs. Docker is the program that runs the box.

1. If you do not have Docker: `sudo apt update && sudo apt install docker.io`
2. Download the box. It needs about 520 MB on the disk: `docker pull zeek/zeek:latest`
3. Go to the folder of the captures, and let Zeek read the file of the institute. Zeek prints nothing, and writes its logs into this folder:
```
cd ~/"Maltego for Space"
docker run --rm --network none -v "$PWD:/work" -w /work zeek/zeek:latest zeek -C -r "windlestraw, institute edge.pcap"
```
4. Show five columns of the log of the connections:
```
docker run --rm --network none -v "$PWD:/work" -w /work zeek/zeek:latest sh -c "zeek-cut -u ts id.orig_h id.resp_h id.resp_p conn_state < conn.log"
```
5. Do the same with the file of the clinic. Zeek writes over the old logs:
```
docker run --rm --network none -v "$PWD:/work" -w /work zeek/zeek:latest zeek -C -r "windlestraw, clinic router.pcap"
docker run --rm --network none -v "$PWD:/work" -w /work zeek/zeek:latest sh -c "zeek-cut -u ts id.orig_h id.resp_h id.resp_p conn_state < conn.log"
cat weird.log
```
If Docker says "permission denied", type `sudo` and a space before `docker`.

What the parts mean: `--rm` deletes the box after the run. `--network none` gives it no network. `-v "$PWD:/work"` lets it use this folder, and only this folder. `-C` tells Zeek to accept packets with a wrong checksum.

The five columns are the time, the computer that started the connection, the other computer, the port and the state. The institute gives 16 lines. The clinic gives 5 lines. SF means "Normal establishment and termination". SH means "Originator sent a SYN followed by a FIN, we never saw a SYN ACK from the responder". For the file of the clinic, Zeek also writes `weird.log` with the words `possible_split_routing`: it sees only one direction of some connections.

The logs belong to the user root: to delete them, use `sudo rm conn.log dns.log files.log http.log packet_filter.log weird.log`. The commands of steps 3 to 5 were run with Zeek 9.0.2.

## The practice event for MISP
Import it only into your own test server. The address in it belongs to a subscriber and not to an adversary, so it is not marked for Intrusion Detection Systems.

## Your exercise
Take the second conversation of the malware, at ten past ten. In the recording of the institute, it starts with packet 54. Write down its Identification and its Time to Live. Find the same packet in the downlink and at the router of the clinic. How many routers did it pass between the three places? Then find its line in the firewall log.

The address in a packet does not show who sent it.
