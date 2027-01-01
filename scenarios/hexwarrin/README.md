# Hexwarrin Imaging, a hypothetical company for training

**SYNTHETIC. Nothing here is real.** The company, its supplier, the satellites, the object, the storm and the incident are invented. They have no relation to a real company with these or similar names. The numbers 90011 and 90012 are for training. The addresses are 192.0.2.x, 198.51.100.x and 203.0.113.x: all are reserved for examples. The key in the capture is a training text and opens nothing. The warnings hold only the fields that the lesson needs. They are not complete Conjunction Data Messages.
The film also shows LANDSAT 8. That satellite and its public data are real, and they have nothing to do with this story.

A satellite moves out of the way of an object. In the morning, the supplier of the warnings says that it sent no warning. Was it the object, the weather, or an attack?

| File | What it is |
|---|---|
| `sources/1-platform.md`, `sources/2-incident.md` | The two reports for Rubani. Report 2 tells what the company found: read it after the captures |
| `captures/hexwarrin, 1 station link.pcap` | Ground station and mission control, two passes, 2026-12-28 23:26 and 2026-12-29 08:10 UTC: CCSDS space packets in UDP |
| `captures/hexwarrin, 2 warning intake.pcap` | Behind the web server, 2026-12-26 to 2026-12-29 UTC: HTTP with the warnings |
| `graphs/hexwarrin (training).mtgx` | The start graph for Maltego |
| `graphs/hexwarrin, result of the packets.mtgx` | The same graph with the result, in red |
| `graphs/hexwarrin, finished chain.mtgx` | A finished chain to compare with yours. An example for training. Open it last |
| `scenarios.yaml`, `make_graphs.py` | The chain **Hexwarrin Imaging false collision warning (training)** with 24 elements, its detection rule and its playbook, an example for training, and the program that makes the graphs |

The command in capture 1 is only a sentence of text, for no real satellite.

The chain comes with the product. So the actions Show Detection Rule and Show Playbook find the rule and the playbook of this chain. The rule is a proposal: it was not run on real logs.

The installer puts the graphs, the reports, the captures and the practice files in the folder `Maltego for Space`. There, a report has the name of the folder first, for example `hexwarrin, report 1 platform.txt`.

All times are in UTC. In Wireshark: View, Time Display Format. For capture 1 choose UTC Time of Day, for capture 2 choose UTC Date and Time of Day.

## Capture 1 needs one setting
Wireshark does not know that port 10025 carries space packets. Right-click packet 2, Decode As. In the column Current, double-click (none) and choose CCSDS in the list. Click OK. In tshark, this is the option `-d udp.port==10025,ccsds`.

## Filters for Wireshark
Wireshark keeps the old filter when you open a different capture. If the list is empty, click the X at the right end of the filter field.

The filters were run with tshark 4.2.5 and in the window of Wireshark 4.2.5. The column "Packets" is the number that you must see at the bottom right.

| Question | Capture | Filter | Packets | What to look at |
|---|---|---|---|---|
| What did the satellite do between the passes? | 1 | `ccsds.apid == 103` | 4 | The text in the bytes at the bottom right |
| When did the station hear the satellite? | 1 | `ccsds.apid == 900` | 2 | PREDICTED and MEASURED |
| Who commanded the satellite? | 1 | `ccsds.apid == 200` | 1 | The source address and the reason |
| Which messages name our satellite? | 2 | `http contains "HEXWARRIN-2"` | 2 | The last line, Line-based text data |
| Which warnings came to the intake? | 2 | `http.request.uri == "/warnings"` | 14 | X-Forwarded-For and X-Supplier-Key |
| Which warnings do not come from the supplier? | 2 | `http.x_forwarded_for != "203.0.113.25"` | 1 | The address |

## Gpredict shows where the two objects were
Gpredict is a free program that shows satellites on a map.
1. In a terminal: `sudo apt update && sudo apt install gpredict` (TO TEST: steps 2 to 7 were done on 2026-12-30 with a copy of Gpredict that was already on the computer)
2. Gpredict needs three lines for each satellite: a name, and the two lines of the orbit. Make a new folder `orbits` in your home folder. In it, make a text file `hexwarrin.txt` with HEXWARRIN-2, its two lines from report 2, OBJECT 90012, and its two lines.
3. In Gpredict: Edit, Update TLE data from local files. In the list Select TLE directory, choose Other, click the folder `orbits` once, and click Open. Then click OK. The result says New Satellites: 2. Click Close.
4. File, New module. Type the module name Hexwarrin. In the search field, type HEXWARRIN and double-click HEXWARRIN-2. Then type 90012 and double-click OBJECT 90012. Click OK.
5. At the top right of the map, click the button with three dots, and choose Time Controller.
6. Click the pause button. Then choose December 29, 2026, Hour 2, Min 44, Sec 10. The clock of Gpredict is in UTC.
7. Leave the Time Controller open and move it beside the map. If you close it, the map goes back to the time of now. HEXWARRIN-2 is near 60 North, 131 West. OBJECT 90012 is near 78 North, 37 East.

To remove the program: `sudo apt remove gpredict`

## If Wireshark does not start
On Kali, the parts of Wireshark can have different versions. Then Wireshark stops with "Dissector bug", or tshark stops with "double free or corruption (out)". This repair brings all parts to one version (TO TEST, it was not run for this exercise):
```
sudo apt update
sudo apt install wireshark libwireshark-data tshark
```

## Your exercise
Open capture 2 and follow the warnings for HEXWARRIN-1 through the three days. Use the filter `http contains "HEXWARRIN-1"`. You see each warning two times: from the web server to the intake, and from the intake to the planning software. Read the first one of each pair. Write down the distance and the probability of each one. What changes, and what does it tell you?
