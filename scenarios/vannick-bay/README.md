# Vannick Bay Vessel Traffic, a hypothetical company for training

**SYNTHETIC. Nothing here is real.** The company, the bay, the sea cable, the ships, the stations and the incident are invented. They have no relation to a real company, ship or station with these or similar names. The addresses are 192.0.2.x, 198.51.100.x and 203.0.113.x, reserved for examples. The ship numbers start with 200, which is not a country code. The two pictures are drawn by a program.

At night, three ships are on the screen of a watch room, in an area where no ship may be. A patrol boat can leave in ten minutes. Is there a ship at all?

| File | What it is |
|---|---|
| `practice/vannick bay, report.txt` | The page that you read in the exercise. Read the lines PICTURE, TEST and ANSWER only when the exercise asks for them |
| `sources/1-platform.md`, `sources/2-incident.md` | The two reports for Rubani. Report 2 tells what the company found: read it after the captures |
| `captures/vannick bay, 1 own receivers.pcap` | What the two receivers of the company heard, 02:20 to 02:55 UTC: AIS in UDP, in the training form |
| `captures/vannick bay, 2 shared feed.pcap` | The shared feed at the feed gateway, the same minutes: AIS in one TCP connection, in the training form |
| `practice/vannick bay, stations.csv` | The stations with their places |
| `practice/vannick bay, radar picture.png`, `practice/vannick bay, radar picture, with the reports.png` | The simulated radar picture of 02:41:00, without and with the positions of the messages |
| `practice/vannick bay, read ais.py` | A small Python program: opens one message, lists the ships, compares the feed with the own receivers |
| `graphs/vannick bay, start.mtgx`, `graphs/vannick bay, result.mtgx` | The start graph, and the finished model with 20 elements |
| `scenarios.yaml`, `make_graphs.py` | The chain **Vannick Bay ships without water (training)** with its detection rule and playbook, and the program that makes the graphs |

The chain comes with the product. So the actions Show Detection Rule and Show Playbook find the rule and the playbook of this chain. The rule is a proposal: it was not run on real logs.

The installer puts the graphs, the reports, the captures and the practice files in the folder `Maltego for Space`.

All times are in UTC. In Wireshark: View, Time Display Format, UTC Time of Day.

## The training form
**The checksums are wrong on purpose.** This applies to each message of both recordings. So nobody can send these messages again: a real receiver would refuse them. The ship numbers begin with 200. The ITU has not given these three digits to any country ([table of the ITU](https://www.itu.int/gladapp/Allocation/MIDs), read on 2026-12-30). In the story, the checksums are correct, as the reports say.
**All the same, do not send the messages of these files to an AIS service or to a radio.**

## Filters for Wireshark
The filters were run with tshark 4.2.5, the command line version of Wireshark. The column "Packets" is the number that you must see at the bottom right. The number of a ship is packed inside the message, so the filter has the packed text.

| Question | Capture | Filter | Packets |
|---|---|---|---|
| Ship 200217041 in the feed | 2 | `tcp contains "12vtAl@"` | 34 |
| Ship 200217042 in the feed | 2 | `tcp contains "12vtAlP"` | 34 |
| Ship 200217043 in the feed | 2 | `tcp contains "12vtAlh"` | 34 |
| The trawler in the feed | 2 | `tcp contains "12vt9o0"` | 70 |
| Everything under the name ST-117 | 2 | `tcp contains "ST-117"` | 263 |
| Everything under the name ST-014 | 2 | `tcp contains "ST-014"` | 380 |
| Did we hear ship 200217041? | 1 | `udp contains "12vtAl@"` | 0 |
| Did we hear ship 200217042? | 1 | `udp contains "12vtAlP"` | 0 |
| Did we hear ship 200217043? | 1 | `udp contains "12vtAlh"` | 0 |
| Did we hear the trawler? | 1 | `udp contains "12vt9o0"` | 407 |

## The Python program
It needs only Python, and it uses no network. It reads only the training form, and it says so when it starts. The message stands between two single quotation marks, because the terminal gives the exclamation mark a special meaning.
```
cd ~/"Maltego for Space"
python3 "vannick bay, read ais.py" line '!AIVDM,1,1,,A,12vtAl@016MBJNNBteB46SB00000,0*0B'
python3 "vannick bay, read ais.py" ships "vannick bay, 2 shared feed.pcap" "vannick bay, stations.csv"
python3 "vannick bay, read ais.py" compare "vannick bay, 2 shared feed.pcap" "vannick bay, 1 own receivers.pcap" "vannick bay, stations.csv"
```

## Your exercise
Run the program with the word `compare`, and look at ship 200215006. It is only in the feed, it comes from ST-117, and our receivers never heard it. Why does the rule not give an alert? Would you confirm to your chief that this ship is there?

A station name in a label does not show who made the message. Write "under the station name ST-117", and not "by ST-117".
