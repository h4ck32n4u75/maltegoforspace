# Calderbeck Satellite Networks, a hypothetical company for training

**SYNTHETIC. Nothing here is real.** The company, its customer Fellmere Water, the accounts and the incident are invented. The addresses are 192.0.2.x, 198.51.100.x and 203.0.113.x: all are reserved for examples. The three files in the recording are only the word SIMULATED again and again.

A pumping station uses three times its normal satellite data in the night. Is the equipment broken, or is somebody else using it?

| File | What it is |
|---|---|
| `sources/1-platform.md`, `sources/2-incident.md` | The two reports for Rubani. Report 2 tells what the company found: read it after the captures |
| `captures/calderbeck, hub, terminal 17.pcap` | The traffic of terminal 17 at the hub, 24 hours, 2556 packets |
| `captures/calderbeck, customer site, night.pcap` | The network of the pumping station beside the terminal, 02:00 to 02:15, 962 packets |
| `practice/calderbeck, terminal 17 log.txt` | The login log of the terminal |
| `practice/calderbeck, address sheet.txt` | Who has which address, and two rules of the network |
| `practice/video-11.rules` | Three rules for Suricata |
| `graphs/calderbeck, terminal 17, chain.mtgx` | The graph of the chain. The video starts with the graph of the folder `aa22-076-satcom` |
| `scenarios.yaml`, `make_graphs.py` | The chain **Calderbeck terminal 17 (training)** with 15 elements, a detection rule and a playbook, an example for training, and the program that makes the graphs |

The chain comes with the product. So the actions Show Detection Rule and Show Playbook find the rule and the playbook of this chain. The rule is a proposal: it was not run on real logs.

The installer puts the graphs, the reports, the captures and the practice files in the folder `Maltego for Space`. There, a report has the name of the folder first, for example `calderbeck, report 1 platform.txt`.

All times are in UTC. In Wireshark: View, Time Display Format, UTC Time of Day.

## Filters for Wireshark

| Question | Capture | Filter | What to look at |
|---|---|---|---|
| Was data lost or repeated? | hub | `tcp.analysis.flags` | The number of packets, and the time |
| How good was the signal? | hub | `snmp.value.int < 93` and then `snmp.value.int >= 93` | The count. The value is in tenths of a decibel |
| Who opened a connection to the terminal? | hub | `ip.dst == 198.51.100.17 && tcp.flags.syn == 1 && tcp.flags.ack == 0` | The source address |
| Which logins were refused? | hub | `telnet.data contains "incorrect"` | The time |
| Which files left the server? | customer | `ftp.request.command == "RETR"` | The names |
| Which files went to the other terminal? | hub | `ftp.request.command == "STOR"` | The names |
| Were the copies complete? | both | `ftp.response.code == 226` | The number of bytes |

## The same with tshark
```
cd ~/"Maltego for Space"
tshark -r "calderbeck, hub, terminal 17.pcap" -Y "tcp.flags == 2 && ip.addr == 198.51.100.17" -T fields -E header=y -e frame.number -e frame.time_utc -e ip.src -e ip.dst -e tcp.dstport
```
You get a line with the names of the columns, and 11 lines.

## The rules with Suricata
If you do not have it: `sudo apt update && sudo apt install suricata`. Then:
```
mkdir -p result
suricata -r "calderbeck, hub, terminal 17.pcap" -S video-11.rules -l result -k none
cut -d']' -f3 result/fast.log | sort | uniq -c
```
`-r` reads a file, `-S` takes only these rules, `-l` is the folder for the result, and `-k none` accepts packets with a wrong checksum. The result is 10 alerts for traffic from terminal to terminal, 4 for Telnet, and 1 for many refused logins. The rules were run with Suricata 8.0.8. The time of an alert is in the time zone of your computer. If you run it again, delete the folder `result` first, because Suricata adds to the old file.

## Your exercise
Look at the technician at half past nine in the recording of the hub. Which account logged in? What was the signal quality in the answer? What does the SNMP answer in packet 1674 say at almost the same time? Is that a contradiction? And if this technician had worked from the site of terminal 42, which of the three rules would have given an alert?

A correct password does not show who typed it. An address is a place in a network, and not a person.
