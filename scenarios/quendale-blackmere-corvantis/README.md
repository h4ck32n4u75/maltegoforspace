# A drone, a ground station and a satellite, for training

**SYNTHETIC. Nothing here is real.** Quendale Aerial, Blackmere Ground Station and Corvantis Orbital are invented. The addresses are reserved for examples, and the hardware addresses are locally administered. The recordings were written by a program: no drone flew, and no radio was used. The position in the first recording is on the open ocean. The proof of 8 bytes in each command is invented for this exercise and belongs to no standard. Record only your own Wi-Fi, never the Wi-Fi of another person.

**These messages are not for sending.** In recording 1, the checksum of each MAVLink message is one too high, on purpose: a real drone refuses the message. Recording 2 is bound to the invented password and the invented hardware addresses of this one Wi-Fi. The commands in recording 3 are for no real satellite: the number, the meaning and the proof are invented, and the part that a radio needs is not there.

A drone lands on a roof. Eighteen minutes later, a satellite refuses a command. Do they belong together?

| File | What it is |
|---|---|
| `practice/quendale, report 1 platform.txt`, `practice/quendale, report 2 incident.txt` | The two reports of the drone company |
| `practice/blackmere, report 1 platform.txt`, `practice/blackmere, report 2 incident.txt` | The two reports of the station |
| `practice/blackmere, statement of the network team.txt` | The owner of the sensor says what the sensor can do |
| `practice/corvantis, report 1 platform.txt`, `practice/corvantis, report 2 incident.txt` | The two reports of the satellite company |
| `practice/shared note of the three companies.txt` | The facts that connect the three incidents |
| `captures/quendale, 1 inside the drone.pcap` | The network inside the drone, 05:04 to 05:41, 4,932 packets |
| `captures/blackmere, 2 maintenance wi-fi.pcap` | The Wi-Fi sensor of the station, 05:10 to 06:10, 6,466 packets |
| `captures/corvantis, 3 command network.pcap` | The commands and the telemetry, 305 packets |
| `graphs/quendale blackmere corvantis, start.mtgx` | The start graph for Maltego |
| `graphs/quendale aerial, chain.mtgx`, `graphs/blackmere ground station, chain.mtgx`, `graphs/corvantis orbital, chain.mtgx` | The finished chains, SYNTHETIC. Each company has its own chain. No line goes from one chain to another |
| `scenarios.yaml`, `make_graphs.py` | The three chains with their detection rules and playbooks, an example for training, and the program that makes the graphs |

The chains come with the product. So the actions Show Detection Rule and Show Playbook find the rule and the playbook of each chain. The rules are proposals: they were not run on real logs.

The installer puts the graphs, the reports, the captures and the practice files in the folder `Maltego for Space`.

All times are in UTC. In Wireshark: View, Time Display Format, UTC Time of Day.

## Open the protected Wi-Fi
The password of this exercise is `SIMULATED-april-2026`, and the name of the Wi-Fi is `blackmere-maintenance`. In Wireshark: Edit, Preferences, Protocols, IEEE 802.11, leave the check mark at Enable decryption, then Decryption keys, Edit. Click the plus sign, double-click the key type and choose `wpa-pwd`, then double-click the key and type this text:
```
SIMULATED-april-2026:blackmere-maintenance
```
Only the device that joined during the recording becomes readable. The two other computers joined before, so their first four messages are missing.

## Filters for Wireshark

| Question | Recording | Filter | What to look at |
|---|---|---|---|
| Was the radio link of the drone disturbed? | 1 | `mavlink_proto.msgid == 109` | noise and remnoise |
| How many flight plans? | 1 | `mavlink_proto.msgid == 44` | Time, count, component ID, source |
| What is in the short plan? | 1 | `mavlink_proto.msgid == 73 && ip.src == 192.0.2.50` | command of the last point |
| Which orders did the drone get? | 1 | `mavlink_proto.msgid == 76` | Time, command, source |
| Who joined the Wi-Fi? | 2 | `eapol` | Hardware address |
| How strong is this device? | 2 | `wlan.sa == 02:5e:20:00:19:1b` | Antenna signal, sequence number |
| What does it do? | 2, with the key | `dhcp \|\| arp \|\| ip.addr == 198.51.100.83` | Its address, and its questions |
| Which commands arrived? | 3 | `ccsds.type == 1` | Source, sequence count |
| What does the satellite say? | 3 | `ccsds.type == 0` | The first two data bytes, in hexadecimal: accepted, rejected |

Recording 1 needs the reader for MAVLink, `mavlink_2_common.lua`, from the Tarnfell exercise. Recording 3: right-click one packet, Decode As, double-click (none) in the column Current, choose CCSDS, OK. Wireshark names type 1 Payload and type 0 Core. In the standard, 1 is a telecommand and 0 is telemetry.
If the list is empty after you open a recording, an old filter is still there. Click the X at the right end of the filter field.

## The signal as a curve
Recording 2, filter `wlan.sa == 02:5e:20:00:19:1b`. Statistics, I/O Graphs. Take away the check marks of the other lines. In the line of your filter: Y Axis `AVG(Y Field)`, Y Field `wlan_radio.signal_dbm`. The numbers at the bottom are seconds since 05:10:00.

## Your exercise
Open recording 2 and find the moment when the drone lands, only from the signal strength of the device. Read each value yourself, and do not look at the reports.

Evidence can be shared. A chain cannot.
