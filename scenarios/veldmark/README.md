# Veldmark Orbital, a hypothetical company for training

**SYNTHETIC. Nothing here is real.** The company, its console, its supplier and the incident are invented, and the data is simulated. They have no relation to a real company or product with this or a similar name. The addresses are 192.0.2.x and 198.51.100.x: both are reserved for examples. No server was used: a program wrote the packets.

**There is no working script in these files.** In the display file, the part with the script holds one sentence in its place.

A satellite turns its camera away from the Earth. The record names the operator on duty. The operator says: I did not send that.

| File | What it is |
|---|---|
| `sources/1-platform.md` | How the console, its commands and its displays work |
| `sources/2-incident.md` | The report of the control room. Read it first |
| `sources/3-answers.md` | Two answers, two days later. Read it after the captures |
| `captures/veldmark, 1 console.pcap` | Between the browser of the operator and the console, 09:05 to 09:15 UTC, 168 packets, HTTP and WebSocket |
| `captures/veldmark, 2 commands.pcap` | Between the console and the ground station, 62 packets, CCSDS in UDP port 5010 |
| `practice/veldmark, 3 console log.txt` | The log of the console, 7 lines |
| `graphs/veldmark orbital, start.mtgx`, `graphs/veldmark orbital, result.mtgx` | The start graph, and the finished model |
| `scenarios.yaml`, `make_graphs.py` | The chain **Veldmark Orbital incident (training)** with 14 elements, a detection rule and a playbook, an example for training, and the program that makes the graphs |

The chain comes with the product. So the actions Show Detection Rule and Show Playbook find the rule and the playbook of this chain. The rule is a proposal: it was not run on real logs.

The installer puts the graphs, the reports, the captures and the practice files in the folder `Maltego for Space`. There, a report has the name of the folder first, for example `veldmark, report 1 platform.txt`.

All times are in UTC. In Wireshark: View, Time Display Format, UTC Time of Day.

## Before you begin
Write down the fingerprint of each file, so that you can show later that nobody changed the evidence:
```
cd ~/"Maltego for Space"
sha256sum veldmark,*
```

## Filters for Wireshark (run with tshark 4.2.5)

| Question | Capture | Filter | What to look at |
|---|---|---|---|
| What did the browser ask for? | 1 | `http.request` | 9 packets. GET and POST in the column Info |
| Which commands were sent? | 1 | `http.request.method == "POST"` | Two packets. Compare the Referer and the time before each one |
| Who opened the command page? | 1 | `http.request.uri == "/commands"` | How often, and when |
| What did the satellite do? | 1 | `websocket` | The camera angle and the heater |
| What went to the station? | 2 | `ccsds.type == 1` | Two packets |

For capture 2: right-click packet 9 and choose Decode As. In the row of UDP port 5010, double-click (none) in the column Current, type CCSDS, press Enter, and click OK. With tshark: `-d udp.port==5010,ccsds`.

## The log
```
grep "id=42" "veldmark, 3 console log.txt"
cat "veldmark, 3 console log.txt"
```

## Exercise
Open the recording of the console, and find out what the operator did between the turn of the camera and the end. Which page was opened, at what time, and how many seconds after the camera reached 90 degrees? Then ask yourself if a rule would have been faster. The answer is in the description of the video.

An account is not a person.
