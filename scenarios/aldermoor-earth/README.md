# Aldermoor Earth, a hypothetical company for training

**SYNTHETIC. Nothing here is real.** The company, the station Harl Point, both satellites, their orbits and the events are invented. They have no relation to a real company or station with these or similar names. The addresses are 192.0.2.x and 198.51.100.x: both are reserved for examples. No file gives a frequency.

For four minutes, the command receiver of a satellite had a lock, and nobody of the company was transmitting. Was it our own station? Did the satellite obey?

| File | What it is |
|---|---|
| `sources/1-platform.md`, `sources/2-event.md` | The two reports for Rubani. Report 2 tells what the company found and what stays open: read it after the captures |
| `captures/aldermoor earth, 1 telemetry alder-1.pcap` | The stored telemetry of ALDER-1. It arrived on 2026-12-08 from 12:21 UTC, and it was written from 00:30 |
| `captures/aldermoor earth, 2 station network.pcap` | The network of the station on 2026-12-08: records by syslog, and the power of the transmitter by SNMP |
| `captures/aldermoor earth, 3 telemetry alder-2.pcap` | The stored telemetry of ALDER-2. It arrived on 2026-12-05 from 04:16 UTC |
| `practice/aldermoor earth, pass plan.txt` | The planned contacts of both satellites |
| `practice/alder-1.tle`, `practice/alder-2.tle` | The two invented orbits, for Gpredict |
| `graphs/aldermoor earth, start.mtgx` | The start graph, with ALDER-1 and ALDER-2 |
| `graphs/aldermoor earth, result.mtgx` | The same graph with the note at the Command receiver. Open it after you wrote your own |
| `scenarios.yaml`, `make_graphs.py` | The chain **Aldermoor Earth event (training)** with 8 elements, an example for training, and the program that makes the graphs |

The result graph has no threat. The other operators have not answered, and the report names no target, so the graph gets a note with an open question. Write the note yourself first.

The installer puts the graphs, the reports, the captures and the practice files in the folder `Maltego for Space`. There, a report has the name of the folder first, for example `aldermoor earth, report 1 platform.txt`.

All times are in UTC. In Wireshark: View, Time Display Format, UTC Date and Time of Day.

**Two times.** The time of Wireshark is the time when a line arrived. The time in the text is the time when the satellite wrote it. Use the time in the text.

## One setting in Wireshark
For captures 1 and 3: right-click a packet, Decode As, and for UDP port 10025 choose CCSDS in the column Current. Each new window needs this again. Capture 2 needs no setting.

## Filters for Wireshark

| Question | Capture | Filter | What to look at |
|---|---|---|---|
| When did the receiver hear a transmitter? | 1 and 3 | `ccsds.user_data contains "CARRIER LOCK: YES"` | The groups of packets, and the time in the text |
| Did the satellite refuse a command? | 1 | `ccsds.user_data contains "REJECTED: 0003"` | The count at the bottom |
| What did people do at the station? | 2 | `syslog` | The times of the lines, and the time without a line |
| When was the transmitter on? | 2 | `snmp.value.int == 200` | The times of the answers |
| When did it answer with 0 watts? | 2 | `snmp.value.int == 0` | The times of the answers |

## Where was the satellite?
In Maltego: click the satellite, and type these values in Property View. Then right-click it, Maltego for Space, Space 6: Satellite, Check Past Passes.

| Field | Harl Point |
|---|---|
| Observer latitude | 46.0 |
| Observer longitude | -64.0 |
| Observer altitude | 60 |
| Report time, for a test with a known answer | 2026-12-08 00:44:00 |
| Report time, the event on ALDER-1 | 2026-12-08 05:12:00 |
| ALDER-2, report time for a test with a known answer | 2026-12-04 17:26:00 |
| ALDER-2, report time of the event | 2026-12-04 21:00:40 |

The answer shows an opportunity. It does not show that somebody transmitted.

## Count the locks in all telemetry files
This command was run in zsh with tshark 4.2.5.
```
cd ~/"Maltego for Space"
for f in *telemetry*.pcap; do echo "$f"; tshark -r "$f" -d udp.port==10025,ccsds -Y 'ccsds.user_data contains "CARRIER LOCK: YES"' | wc -l; done
```

## Your exercise
Open capture 2 and find the second planned contact of 2026-12-08, at 12:21. What did the antenna do? Was the transmitter on, and which two kinds of lines show it? Why can you not see this contact in the telemetry of ALDER-1? How long do you keep your own telemetry?

A lock shows that the satellite heard somebody. It does not show who it was.
