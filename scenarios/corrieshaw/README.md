# Corrieshaw Stratospheric, a hypothetical company for training

**SYNTHETIC. Nothing here is real.** The companies, the balloon, the valley and the incident are invented. They have no relation to a real company with these or similar names. The addresses are 192.0.2.x, 198.51.100.x and 203.0.113.x, and the names end in `.example`: all are reserved for examples. The phones have private addresses, 10.45.0.x.

Every ten minutes, all phones in a valley lose their connection. The network hangs under a balloon, and the wind has moved the balloon. What is the cause?

| File | What it is |
|---|---|
| `sources/1-platform.md`, `sources/2-incident.md` | The two reports for Rubani. Report 2 tells what the company found: read it after the captures |
| `captures/corrieshaw, 1 clear side.pcap` | The clear side of the security gateway, 19:29 to 19:41 UTC: the tunnels of the phones (GTP-U) |
| `captures/corrieshaw, 2 radio side.pcap` | The same minutes on the side of the radio: only encrypted packets (ESP) |
| `captures/corrieshaw, 3 station network.pcap` | The management connection of the measuring server, 17:50 to 17:58 UTC |
| `graphs/corrieshaw (training).mtgx` | The start graph for Maltego |
| `graphs/corrieshaw, result of the packets.mtgx` | The same graph with the result, in red |
| `graphs/corrieshaw, finished chain.mtgx` | A finished chain to compare with yours. An example for training. Open it last |
| `scenarios.yaml`, `make_graphs.py` | The chain **Corrieshaw Stratospheric lost phone connections (training)** with 26 elements, its detection rule and its playbook, an example for training, and the program that makes the graphs |

The tunnel numbers and the addresses belong only to this exercise: a gateway that does not have these tunnels ignores the messages. Recording 2 holds random bytes and no key.

The chain comes with the product. So the actions Show Detection Rule and Show Playbook find the rule and the playbook of this chain. The rule is a proposal: it was not run on real logs.

The installer puts the graphs, the reports, the captures and the practice files in the folder `Maltego for Space`. There, a report has the name of the folder first, for example `corrieshaw, report 1 platform.txt`.

All times are in UTC. In Wireshark: View, Time Display Format, UTC Time of Day.

## Filters for Wireshark
Wireshark keeps the old filter when you open a different capture. If the list is empty, click the X at the right end of the filter field.

The filters were run with tshark 4.2.5, the command line version of Wireshark, and in the window of Wireshark 4.2.5. The column "Packets" is the number that you must see at the bottom right.

| Question | Capture | Filter | Packets | What to look at |
|---|---|---|---|---|
| Did the radio link lose packets from the balloon? | 2 | `esp.spi == 0x0c0a0002` | 6557 | ESP Sequence of the first and the last packet |
| Does the counter jump? | 2 | `esp.sequence-analysis.wrong-sequence-number` | 0 | An empty list means: no jump |
| Which messages can end a connection? | 1 | `gtp.message == 26` | 384 | The times |
| Does the core gateway answer? | 1 | `gtp.message in {1, 2}` | 24 | Questions (1) and answers (2) |
| What happened to one phone? | 1 | `ip.addr == 10.45.0.8 \|\| gtp.teid_data == 0x1007 \|\| gtp.teid_data == 0x2007` | 139 | Ethernet Source and Time to Live of each packet at 19:30 |
| Which errors come from one device of the room? | 1 | `gtp.message == 26 && eth.src == 02:00:00:00:00:50` | 192 | The status bar |
| Who speaks to the measuring server? | 3 | `ip.addr == 192.0.2.50 && !(ip.addr == 203.0.113.40)` | 119 | The name in the DNS question. Then packet 32: right-click, Follow, TCP Stream. Then Statistics, Conversations, tab TCP: the duration |

In a table on GitHub, the two bars of a filter can look different. This is the long filter again, for copy and paste:
```
ip.addr == 10.45.0.8 || gtp.teid_data == 0x1007 || gtp.teid_data == 0x2007
```

## If Wireshark does not start
On Kali, the parts of Wireshark can have different versions. Then Wireshark stops with "Dissector bug", or tshark stops with "double free or corruption (out)". This repair brings all parts to one version (TO TEST, it was not run for this exercise):
```
sudo apt update
sudo apt install wireshark libwireshark-data tshark
```

## Your exercise
Open capture 1 and choose a different phone. Its two tunnel numbers are in its own packets. Find the two packets that cannot both be true.
