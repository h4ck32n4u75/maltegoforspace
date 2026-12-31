# Corvane Relay, a hypothetical company for training

**SYNTHETIC. Nothing here is real.** The company, the satellite, the terminals and the incident are invented. They have no relation to a real company with this or a similar name. The addresses are 192.0.2.x and 198.51.100.x: both are reserved for examples. The recording has two test sounds and no voice. No file gives a real frequency, and nothing in this exercise transmits.

A clinic hears strangers on its satellite channel, and two of its calls do not get through. The company thinks that the old satellite is broken. Is it?

| File | What it is |
|---|---|
| `sources/1-platform.md`, `sources/2-incident.md` | The two reports for Rubani. Report 2 tells what the company found: read it after the captures |
| `captures/corvane relay, 1 monitoring network.pcap` | The two monitoring receivers, 09:05 to 10:31 UTC: reports by syslog, and 30 seconds of channel 3 as VITA 49 |
| `captures/corvane relay, 2 operations network.pcap` | Transmit records of the terminals by syslog, and the telemetry of the satellite in CCSDS, 09:00 to 10:38 UTC |
| `practice/corvane relay, channel 3.sigmf-meta`, `practice/corvane relay, channel 3.sigmf-data` | The same 30 seconds of channel 3 for inspectrum. Keep both files in one folder |
| `graphs/corvane relay, start.mtgx`, `graphs/corvane relay, result.mtgx` | The start graph with 3 elements, and the finished graph with the four channels, the transponder and the threat |
| `scenarios.yaml`, `make_graphs.py` | The chain **Corvane Relay incident (training)** with 9 elements, an example for training, and the program that makes the graphs |

The recording of channel 3 is synthetic, 32 kHz wide and around 0 Hz, with no real frequency, no name of a real satellite and no message: it gives a person nothing that a simple signal generator does not.

The installer puts the graphs, the reports, the captures and the practice files in the folder `Maltego for Space`. There, a report has the name of the folder first, for example `corvane relay, report 1 platform.txt`.

All times are in UTC. In Wireshark: View, Time Display Format, UTC Time of Day.

## One setting in Wireshark
For the telemetry in capture 2: right-click a packet with the port 10025, Decode As, and for UDP port 10025 choose CCSDS in the column Current. Wireshark asks for this again each time that you open the file. Capture 1 needs no setting.

## Filters for Wireshark

| Question | Capture | Filter | What to look at |
|---|---|---|---|
| Is the transponder healthy? | 2 | `ccsds.user_data contains "GAIN: 110.0"` | The count at the bottom, against the number of reports |
| How many reports are there? | 2 | `ccsds` | The count at the bottom |
| When did our terminals transmit? | 2 | `syslog.msg contains "START"` | Terminal and time |
| Which signals did the first receiver hear? | 1 | `syslog.msg contains "MON-1" && syslog.msg contains "START"` | Center, width and level |
| What did both receivers hear at one time? | 1 | `syslog.msg contains "09:20:05"` | The two addresses and the two levels |
| Where are the measurements of the channel? | 1 | `vrt` | Context packets and data packets |

## The same as a list in the terminal
This command was run with tshark 4.2.5.
```
cd ~/"Maltego for Space"
tshark -r "corvane relay, 1 monitoring network.pcap" -Y 'syslog.msg contains "MON-1" && syslog.msg contains "START"' -T fields -e frame.number -e syslog.msg
```

## The picture of the channel
We did not test the installation line: we ran the program without an installation. The window needs some seconds. Enable cursors, at the left, measures the time.
```
sudo apt update && sudo apt install inspectrum
inspectrum "corvane relay, channel 3.sigmf-meta"
```

## Your exercise
Look at the signal that starts at 09:47:15 in capture 1. How long does it last? Which two packets does MON-2 send about it? Is there a transmit record in capture 2? Write one sentence for a report, and leave out everything that you cannot prove.

A receiver tells you when, where in the channel, and how strong. It does not tell you who.
