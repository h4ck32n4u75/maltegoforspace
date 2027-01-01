# Brackenholm Shipping, a hypothetical company for training

**SYNTHETIC. Nothing here is real.** The company, the ship, the shallow bank and the incident are invented. They have no relation to a real company or ship with these or similar names. The addresses are 192.0.2.x, reserved for examples. The ship numbers start with 200, which is not a country code. The files contain text sentences of ship equipment and no radio signal.

The chart shows a ship exactly on its planned course line, in 62 meters of water. The echo sounder shows 31. The officer thinks of an ocean current. What is the cause?

| File | What it is |
|---|---|
| `practice/brackenholm shipping, report.txt` | The page that you read in the exercise: chart, addresses and the words of the officer |
| `sources/1-platform.md`, `sources/2-incident.md` | The two reports for Rubani. Report 2 tells what the company found: read it after the captures |
| `captures/brackenholm shipping, 1 navigation network.pcap` | The navigation network of the ship, 05:00 to 05:38 UTC: NMEA 0183 sentences in UDP |
| `captures/brackenholm shipping, 2 radar and ais.pcap` | Radar targets and AIS messages of the same minutes, in the training form |
| `practice/brackenholm shipping, read signals.py` | A small Python program: the strength of each satellite as a table and a drawing, and radar against AIS |
| `graphs/brackenholm shipping, start.mtgx`, `graphs/brackenholm shipping, result.mtgx` | The start graph, and the finished model with 21 elements |
| `scenarios.yaml`, `make_graphs.py` | The chain **Brackenholm false navigation signal (training)** with its detection rule and playbook, and the program that makes the graphs |

The chain comes with the product. So the actions Show Detection Rule and Show Playbook find the rule and the playbook of this chain. The rule is a proposal: it was not run on real logs.

The installer puts the graphs, the reports, the captures and the practice files in the folder `Maltego for Space`.

All times are in UTC. In Wireshark: View, Time Display Format, UTC Time of Day.

## The training form
**The checksums are wrong on purpose.** This applies to each AIS and radar line of capture 2. So nobody can send these messages again: a real receiver would refuse them. The ship numbers begin with 200. The ITU has not given these three digits to any country ([table of the ITU](https://www.itu.int/gladapp/Allocation/MIDs), read on 2026-12-30). The sentences of capture 1 have normal checksums, and no AIS message is in it.

## Filters for Wireshark
The filters were run with tshark 4.2.5, the command line version of Wireshark. The column "Packets" is the number that you must see at the bottom right.

| Question | Capture | Filter | Packets | What to look at |
|---|---|---|---|---|
| Where does the bow point? | 1 | `udp contains "HDT"` | 2281 | The first and the last packet |
| Which way does the ship go, says the receiver? | 1 | `udp contains "VTG"` | 2282 | Course and speed over the ground |
| How fast is it in the water? | 1 | `udp contains "VBW"` | 1141 | The last packet |
| Does another sender give a position? | 1 | `udp contains "GGA" && !(ip.src == 192.0.2.11) && !(ip.src == 192.0.2.12)` | 0 | An empty list means: only the two receivers |
| Where are the antennas? | 1 | `udp contains "GGA"` | 4562 | Height and position before and after 05:02:00 |
| How strong is each satellite? | 1 | `udp contains "GSV" && ip.src == 192.0.2.11` | 229 | Packets 545 and 594 |
| How deep is the water? | 1 | `udp contains "DPT"` | 457 | Add the two numbers: depth below the sensor, and depth of the sensor |
| Where are the other ships, says the radar? | 2 | `udp contains "TTM"` | 458 | Distance and direction |

## The Python program
It needs only Python, and it uses no network.
```
cd ~/"Maltego for Space"
python3 "brackenholm shipping, read signals.py" strength "brackenholm shipping, 1 navigation network.pcap"
python3 "brackenholm shipping, read signals.py" ships "brackenholm shipping, 2 radar and ais.pcap"
```
With the word `ships`, it reads only the training form, and it says so when it starts.

## Your exercise
Open capture 2 and click packet 1141. It starts with AIVDO: the message that our ship sends to all others. Where does the AIS of our ship get its position from? What do the other ships see on their screens?

A false signal does not say who sent it. No file here shows from where it came, or that this ship was the target.
