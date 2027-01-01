# Four clocks, one moment, for training

**SYNTHETIC. Nothing here is real.** The four companies and the regulator are invented. The addresses are reserved for examples. The positions are in the open Atlantic Ocean, on purpose. The recordings were written by a program. They show only the networks on the ground and on board. They contain no navigation signal, and this exercise does not show how to make one.

**These messages are not for sending.** In recordings 1 and 2, the checksum of each position or time sentence is one too high, on purpose: a real device refuses the line. The PTP messages in recording 2 use domain 200, a number that the standard keeps reserved: a clock in the usual domain 0 ignores them. In recording 3, each NTP answer holds the time of its own question, and a client refuses an answer to another question. Recording 4 is telemetry and holds no command.

Four teams have records that do not fit together. Each team thinks that its own device is broken. Is there one cause?

| File | What it is |
|---|---|
| `practice/fallowbeck, report 1 platform.txt`, `practice/fallowbeck, report 2 incident.txt` | The ship at anchor |
| `practice/fallowbeck, statement of the technical office.txt` | The owner of the records of the ship says what they can do |
| `practice/orrismere, report 1 platform.txt`, `practice/orrismere, report 2 incident.txt` | The survey aircraft |
| `practice/selkmoor, report 1 platform.txt`, `practice/selkmoor, report 2 incident.txt` | The ground station |
| `practice/penhallam, report 1 platform.txt`, `practice/penhallam, report 2 incident.txt` | The satellite operator |
| `practice/radio regulator, letter to four companies.txt`, `practice/shared note of the four companies.txt` | Two documents that belong to all four |
| `captures/fallowbeck, 1 ship.pcap` | 11:00 to 11:30, 3,600 packets. The recorder has its own quartz clock |
| `captures/orrismere, 2 aircraft.pcap` | 11:00 to 11:30, 4,217 packets. The recorder has its own quartz clock |
| `captures/selkmoor, 3 ground station.pcap` | 11:00 to 11:45, 3,418 packets. The recorder gets its time from the time server of the station |
| `captures/penhallam, 4 telemetry.pcap` | One pass, 73 packets. The recorder gets its time from its own navigation receiver |
| `graphs/false time, start.mtgx` | The start graph for Maltego |
| `graphs/fallowbeck, chain.mtgx`, `graphs/orrismere, chain.mtgx`, `graphs/selkmoor, chain.mtgx`, `graphs/penhallam, chain.mtgx` | The finished chains, SYNTHETIC. Each company has its own chain. No line goes from one chain to another |
| `scenarios.yaml`, `make_graphs.py` | The four chains with their detection rules and playbooks, an example for training, and the program that makes the graphs |

The chains come with the product. So the actions Show Detection Rule and Show Playbook find the rule and the playbook of each chain. The rules are proposals: they were not run on real logs.

The installer puts the graphs, the reports, the captures and the practice files in the folder `Maltego for Space`.

All times are in UTC. In Wireshark: View, Time Display Format, UTC Time of Day.

## Filters for Wireshark

| Question | Recording | Filter | What to look at |
|---|---|---|---|
| What time does the receiver of the ship say? | 1 | `udp contains "ZDA"` | The text in the bytes, beside the time of the recorder |
| Where does it say the ship is? | 1 | `udp contains "GGA"` | Latitude and longitude, in degrees and minutes |
| What time does the master clock send? | 2 | `ptp.v2.messagetype == 8` | preciseOriginTimestamp, in seconds |
| What time does the server of the station send? | 3 | `ntp && ip.src == 192.0.2.5` | Reference ID, Transmit Timestamp |
| And the server of the second station? | 3 | `ntp && ip.src == 198.51.100.5` | Transmit Timestamp |
| What time is it on board the satellite? | 4 | `ccsds.type == 0` | The first four data bytes: seconds since 2020-01-01 |

Recording 4: right-click one packet, Decode As, double-click (none) in the column Current, choose CCSDS, OK. Wireshark names type 0 Core. It is telemetry.
If the list is empty after you open a recording, an old filter is still there. Click the X at the right end of the filter field.
PTP counts in atomic time, which is 37 seconds ahead of UTC. That is normal.

## Your exercise
Open recording 4. Find the two telemetry packets where the time on the ground and the time on board stop agreeing. How many seconds passed on board between the two, and how many on the ground?

Before you compare times, ask which clock wrote them.
