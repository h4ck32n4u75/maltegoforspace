# One port, two incidents, for training

**SYNTHETIC. Nothing here is real.** Skerrowmouth Harbor and Marrowstone Teleport are invented. The addresses are 192.0.2.x, 198.51.100.x and 203.0.113.x, reserved for examples. The recordings were written by a program. No vessel, no antenna and no terminal was used.

**These messages are not for sending.** In recording 1, the checksum of each depth sentence is one too high, on purpose: a real display refuses the line. Example: `*5D`, the correct one is `*5C`. Recording 2 is a file and not a radio signal. Its receiver addresses are invented, and its content is one simulated sentence that repeats.

Two alarms ring in the same port in the same night. Is it one attack?

| File | What it is |
|---|---|
| `practice/skerrowmouth, report 1 platform.txt`, `practice/skerrowmouth, report 2 incident.txt` | The two reports of the harbor |
| `practice/skerrowmouth, statement of the technical office.txt` | The owner of the settings log says what the log can do |
| `practice/marrowstone, report 1 platform.txt`, `practice/marrowstone, report 2 incident.txt` | The two reports of the teleport |
| `practice/marrowstone, statement of the security team.txt` | The owner of the management log says what the log can do |
| `captures/skerrowmouth, 1 vessel networks.pcap` | Both networks of the vessel, 01:45 to 02:35, 3,040 packets |
| `practice/marrowstone, 2 downlink before encryption.ts` | Ten seconds of the transport stream, 12.5 MB. It has no clock: the times in Wireshark are not real |
| `graphs/skerrowmouth and marrowstone, start.mtgx` | The start graph for Maltego |
| `graphs/skerrowmouth harbor, chain.mtgx`, `graphs/marrowstone teleport, chain.mtgx` | The finished chains, SYNTHETIC. Each company has its own chain. No line goes from one chain to the other |
| `scenarios.yaml`, `make_graphs.py` | The two chains with their detection rules and playbooks, an example for training, and the program that makes the graphs |

The chains come with the product. So the actions Show Detection Rule and Show Playbook find the rule and the playbook of each chain. The rules are proposals: they were not run on real logs.

The installer puts the graphs, the reports, the captures and the practice files in the folder `Maltego for Space`.

All times are in UTC. In Wireshark: View, Time Display Format, UTC Time of Day.
If the list is empty after you open a recording, an old filter is still there. Click the X at the right end of the filter field.

## Filters for Wireshark

| Question | Recording | Filter | What to look at |
|---|---|---|---|
| What does the echo sounder send? | 1 | `udp contains "DPT"` | The text in the bytes at the bottom: depth, offset, checksum |
| Who sends a form to the settings page? | 1 | `http.request.method == "POST"` | Time, source, the last line of the details |
| Is an address of the other incident here? | 1 | `ip.addr == 203.0.113.0/24` | The number of packets |
| Where are the copies of one packet? | 2 | `ip.id == 0x4c21` | PID, receiver address, sequence number |

Wireshark writes "TCP Retransmission" beside the second copy. It does not compare the receiver address of the satellite side.

How many packets does each terminal get? Type this in a terminal:
```
cd ~/"Maltego for Space"
tshark -r "marrowstone, 2 downlink before encryption.ts" -Y ip -T fields -e dvb_data_mpe.dst_mac | sort | uniq -c
```

## Your exercise
Open recording 1 and find the last depth sentence before the vessel touches the ground at 02:31:00. Calculate the real water under the keel yourself. The keel is 1.9 metres lower than the transducer.

The same night is not evidence.
