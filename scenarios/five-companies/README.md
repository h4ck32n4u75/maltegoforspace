# Five hypothetical companies in one week, for training

**SYNTHETIC. Nothing here is real.** The companies, the supplier and the incidents are invented. The addresses are 192.0.2.x and 203.0.113.x, reserved for examples. The recordings were written by a program. No radio was used, and no equipment was connected.

**These messages are not for sending.** In recording 3, the checksum of each MAVLink message is one too high, on purpose: a real drone refuses the message. The messages in recordings 1 and 2 belong to TCP connections that are closed, and their register and topic names are invented. The commands in recording 4 are for no real satellite: the numbers and their meaning are invented, and the part that a radio needs is not there. The command in recording 5 is only a sentence of text.

Five teams had a problem, and each team had a good first idea. Which idea is right?

| Company | Reports | Recording |
|---|---|---|
| Hollinsclough Relay, ground station | `practice/hollinsclough, report 1 platform.txt`, `practice/hollinsclough, report 2 incident.txt` | `captures/hollinsclough, 1 antenna network.pcap`, 474 packets |
| Tolverne Subsea, sensors on the seabed | `practice/tolverne, report 1 platform.txt`, `practice/tolverne, report 2 incident.txt`, `practice/tolverne, statement of the gateway owner.txt` | `captures/tolverne, 2 sensor messages.pcap`, 1,072 packets |
| Larkmoss Weather Flight, aircraft without a pilot on board | `practice/larkmoss, report 1 platform.txt`, `practice/larkmoss, report 2 incident.txt` | `captures/larkmoss, 3 flight.pcap`, 7,330 packets |
| Vantrell Orbit, one satellite | `practice/vantrell, report 1 platform.txt`, `practice/vantrell, report 2 incident.txt` | `captures/vantrell, 4 uploads.pcap`, 35 packets |
| Perrimund Deep Space, one probe | `practice/perrimund, report 1 platform.txt`, `practice/perrimund, report 2 incident.txt` | `captures/perrimund, 5 commands and plan.pcap`, 380 packets |

| File for Maltego | What it is |
|---|---|
| `graphs/hollinsclough, start.mtgx`, `graphs/tolverne, start.mtgx`, `graphs/larkmoss, start.mtgx`, `graphs/vantrell, start.mtgx`, `graphs/perrimund, start.mtgx` | The five start graphs |
| `graphs/hollinsclough, chain.mtgx`, `graphs/tolverne, chain.mtgx`, `graphs/larkmoss, chain.mtgx`, `graphs/vantrell, chain.mtgx`, `graphs/perrimund, chain.mtgx` | The finished chains, SYNTHETIC. Each company has its own chain. No line goes from one chain to another |
| `scenarios.yaml`, `make_graphs.py` | The five chains with their detection rules and playbooks, an example for training, and the program that makes the graphs |

The chains come with the product. So the actions Show Detection Rule and Show Playbook find the rule and the playbook of each chain. The rules are proposals: they were not run on real logs.

The installer puts the graphs, the reports, the captures and the practice files in the folder `Maltego for Space`.

All times are in UTC. In Wireshark: View, Time Display Format, UTC Date and Time of Day. Then View, Resize Columns.
If the list is empty after you open a recording, an old filter is still there. Click the X at the right end of the filter field.

## Filters for Wireshark

| Question | Recording | Filter | What to look at |
|---|---|---|---|
| Who writes a number into the antenna controller? | 1 | `modbus.func_code == 6` | Source, register, value. Each write has an answer |
| What did the sensor measure? | 2 | `mqtt.topic == "tolverne/sensor4/height"` | The value, as text in the bytes at the bottom |
| Who changed the limit? | 2 | `mqtt.topic == "tolverne/sensor4/limit"` | Time, source, value |
| Which names do the senders use? | 2 | `mqtt.msgtype == 1` | Client ID |
| How well does the aircraft hear? | 3 | `mavlink_proto.msgid == 109` | rssi and noise |
| In which mode is the autopilot? | 3 | `mavlink_proto.msgid == 0` | custom_mode, and the number of the sender |
| Which settings were sent to the satellite? | 4 | `ccsds.apid == 210` | The first byte is the number of the setting |
| When did the command leave? | 5 | `bpv7` | The time |
| When must the antenna listen? | 5 | `http` | The plan, as text |

Recording 3 needs the reader for MAVLink, `mavlink_2_common.lua`. It comes with the Tarnfell exercise of this series.
Recording 4: right-click one packet, Decode As, double-click (none) in the column Current, choose CCSDS, OK.

## Your exercise
Take recording 4 and find the two commands for setting number 7. Read the two bytes after 07 yourself. Which temperature is it? The value is a number of 16 bits with a sign.

A good first idea is still an idea.

## The same companies again: five reports, five words
Five reports use five different words. Which of them mean the same kind of thing?

| File | What it is |
|---|---|
| `practice/ossalind, letter to three customers.txt` | The answer of the supplier about the address 203.0.113.90 |
| `practice/hollinsclough, zeek conn.log`, `practice/larkmoss, zeek conn.log`, `practice/vantrell, zeek conn.log`, `practice/perrimund, zeek conn.log` | One line for each connection, 2026-11-30 to 2026-12-05. Tolverne has no log, because its gateway keeps no record |
| `practice/five-teams.ndjson` | The same lines with the name of the team, for a test Elastic: 6,238 lines |

The logs were written by a program, in the form of Zeek's conn.log. They hold times, addresses and sizes, and no message that somebody could send again. The three queries were run in Elasticsearch 9.5.9 on 2026-12-31, with the correct results. The upload page of Kibana was not opened.

### Load the lines into your own test Elastic
This step is not tested yet. In Kibana, use the page for the upload of a file, choose `five-teams.ndjson`, and give the index the name `five-teams`. Check that `source.ip` and `destination.ip` have the type `ip`, and that `team` has the type `keyword`.

### Three questions in ES|QL
The order of the lines can be different on your screen, because only the second question sorts them.
Set the time to 2026-11-30 until 2026-12-06.

Who spoke with this address?
```
FROM five-teams | WHERE source.ip == "203.0.113.90" OR destination.ip == "203.0.113.90" | STATS connections = COUNT(*) BY team
```
When, and how long?
```
FROM five-teams | WHERE source.ip == "203.0.113.90" OR destination.ip == "203.0.113.90" | KEEP @timestamp, team, duration_seconds | SORT @timestamp
```
Who has a log at all?
```
FROM five-teams | STATS connections = COUNT(*) BY team
```

### Your second exercise
Open the five chains and use Show Targets for each threat. Before you look at the tags, read the five descriptions, and decide yourself which ones belong together. Then compare.

A shared word is useful when it has the same definition for everybody, and the same place in the question.
