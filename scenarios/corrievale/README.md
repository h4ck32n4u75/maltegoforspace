# Corrievale Drone Inspection, a hypothetical company for training

**SYNTHETIC. Nothing here is real.** The company, the valley, the airfield, the drone and the incident are invented, and the data is simulated. They have no relation to a real company with this or a similar name. The coordinates are open water. The serial number does not have the form of a real one. No radio was used.

An airfield hears the serial number of a drone in its closed airspace. The pilot sees the drone at a wind turbine, 30 kilometers away. Who is right?

| File | What it is |
|---|---|
| `sources/1-platform.md` | How the drone, its broadcast and its link to the pilot work |
| `sources/2-incident.md` | The report of the airfield and the answer of the company. Read it first |
| `sources/3-authority.md` | What the authority found two days later. Read it after the captures |
| `captures/corrievale, 1 valley.pcap` | Wi-Fi at the turbine, 10:04 to 10:06 UTC, 240 packets, in the training form |
| `captures/corrievale, 2 flight link.pcap` | The signed MAVLink 2 link between the drone and the pilot, 480 packets |
| `captures/corrievale, 3 airfield.pcap` | Wi-Fi at the airfield, 210 packets, in the training form |
| `practice/read-remote-id.py` | A small program that prints each Remote ID message of a capture. It only reads a file |
| `graphs/corrievale drone inspection, start.mtgx`, `graphs/corrievale drone inspection, result.mtgx` | The start graph, and the model with the threat |
| `scenarios.yaml`, `make_graphs.py` | The chain **Corrievale Drone Inspection incident (training)** with 10 elements, without a rule and a playbook, an example for training, and the program that makes the graphs |

The installer puts the graphs, the reports, the captures and the practice files in the folder `Maltego for Space`. There, a report has the name of the folder first, for example `corrievale, report 1 platform.txt`.

All times are in UTC. In Wireshark: View, Time Display Format, UTC Time of Day.

## The training form
**One number is wrong on purpose.** In each Remote ID message of captures 1 and 3, the type behind the organization number fa:0b:bc is 255. A real message has the type 13. A receiver that looks for Remote ID messages of type 13 does not take these messages for a drone. The serial number has hyphens, and a real one has only digits and capital letters. The program `read-remote-id.py` reads both types.
**All the same, do not send the packets of these files with a radio.** Capture 2 has only reports of the drone to the pilot, and no command to a drone.

## Wireshark needs a reader for MAVLink
The reader `mavlink_2_common.lua` comes with the folder `tarnfell-aerial`. The installer puts it in the folder `Maltego for Space`. Close Wireshark. In a terminal:
```
mkdir -p ~/.local/lib/wireshark/plugins
cp ~/"Maltego for Space"/mavlink_2_common.lua ~/.local/lib/wireshark/plugins/
```
Captures 1 and 3 do not need it.

## Filters for Wireshark (run with tshark 4.2.5)

| Question | Capture | Filter | What to look at |
|---|---|---|---|
| What does the drone tell everyone? | 1 and 3 | `wlan.tag.oui == 0xfa0bbc` | 120 and 90 packets. The last tag, Vendor Specific |
| Which radio sent it? | 3 | `wlan.sa == 02:17:00:00:00:0a` | How many packets are left |
| Where was the drone for its pilot? | 2 | `mavlink_proto.msgid == 33` | Latitude, longitude, altitude |
| Was the navigation healthy? | 2 | `mavlink_proto.msgid == 24` | Type of fix, number of satellites |

## The small program (run)
```
cd ~/"Maltego for Space"
python3 read-remote-id.py "corrievale, 1 valley.pcap"
python3 read-remote-id.py "corrievale, 3 airfield.pcap"
```
The altitude in the broadcast and in the link are two different kinds of height. Report 1 says why.

## Exercise
Open the airfield recording and take packet number 102. Find the four bytes of the latitude and the four bytes of the longitude, and change them into a position by hand. Then find the packet from the turbine with the same second, and compare. The answer is in the description of the video.

A message says who is meant. It does not prove who speaks.
