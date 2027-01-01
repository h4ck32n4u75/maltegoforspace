# Ellerwick Air Navigation, a hypothetical company for training

**SYNTHETIC. Nothing here is real, except the values of NOAA that Maltego loads.** The company, the region, all aircraft and the incident are invented. They have no relation to a real company or aircraft with these or similar names. The network addresses are 192.0.2.x, reserved for examples. Each ADS-B report has the mark "simulated target report". The files contain network packets and no radio signal.

Two aircraft jump about 90 nautical miles on the screen of a control center, to the same place. The crews report nothing. A storm in space weather? Invented aircraft?

| File | What it is |
|---|---|
| `practice/ellerwick air, report.txt` | The page that you read in the exercise. Read the lines CREWS and ANSWERS only when the exercise asks for it |
| `sources/1-platform.md`, `sources/2-incident.md` | The two reports for Rubani. Report 2 tells what the company found: read it after the captures |
| `captures/ellerwick air, 1 ads-b station.pcap` | What the aircraft say, 21:08 to 21:22 UTC: ASTERIX category 021 in UDP |
| `captures/ellerwick air, 2 radar.pcap` | What the radar measures, the same minutes: ASTERIX category 048 in UDP |
| `practice/ellerwick air, compare.py` | A small Python program: compares each report with the radar, and draws a map |
| `graphs/ellerwick air, start.mtgx`, `graphs/ellerwick air, result.mtgx` | The start graph, and the finished model with 21 elements |
| `scenarios.yaml`, `make_graphs.py` | The chain **Ellerwick false positions in the air (training)** with its detection rule and playbook, and the program that makes the graphs |

The chain comes with the product. So the actions Show Detection Rule and Show Playbook find the rule and the playbook of this chain. The rule is a proposal: it was not run on real logs.

The installer puts the graphs, the reports, the captures and the practice files in the folder `Maltego for Space`.

All times are in UTC. In Wireshark: View, Time Display Format, UTC Time of Day.

## Space weather
Before the action Show Space Weather, change the field Report time (UTC) to yesterday, 21:14. NOAA gives the scales for radio blackouts and solar radiation only for today and yesterday, and Kp for about the last week. Your values are other values than in the video.

## Filters for Wireshark
The filters were run with tshark 4.2.5, the command line version of Wireshark. The column "Packets" is the number that you must see at the bottom right. Wireshark reads ASTERIX without a setting.

| Question | Capture | Filter | Packets | What to look at |
|---|---|---|---|---|
| What does SIM401 say? | 1 | `asterix.021_080_VALUE == 0xfa0401` | 211 | Packets 1158 and 1171: position, speed, flight level |
| Who says that it stands still? | 1 | `asterix.021_160_GS < 0.01` | 218 | The names of the aircraft |
| What does SIM722 say? | 1 | `asterix.021_080_VALUE == 0xfa0722` | 210 | Your exercise |
| Who says that its position is bad? | 1 | `asterix.021_090_NUCPNIC < 7` | count them | Your exercise |
| Where does the radar see SIM401? | 2 | `asterix.048_220_VALUE == 0xfa0401` | 210 | RHO is the distance, THETA is the direction |

## The Python program
It needs only Python, and it uses no network. It writes the map as `ellerwick air, map.svg`.
```
cd ~/"Maltego for Space"
python3 "ellerwick air, compare.py" "ellerwick air, 1 ads-b station.pcap" "ellerwick air, 2 radar.pcap"
```

## Your exercise
Open capture 1 and filter for SIM722. Find the last correct report and the first false one. How far is it, and how fast would that be? Does this aircraft come back before the recording ends? Did it ever say that its own position was bad?

The recordings are from the ground. They do not show who sent the false signal, from where, or that these aircraft were the target.
