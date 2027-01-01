# Pellingthorpe Marine, a hypothetical company for training

**SYNTHETIC. Nothing here is real.** The company, the ship, the papers and the incident are invented. The addresses are 192.0.2.x, 198.51.100.x and 203.0.113.x, and the names end in `.example`: all are reserved for examples. The crew list has no names. The downlink was written by a program: no antenna was used. Look only at your own link, never at the link of another person.

Three papers of a ship are on a public website, and nobody on board has sent them. How did they get there?

| File | What it is |
|---|---|
| `sources/1-platform.md`, `sources/2-incident.md` | The two reports for Rubani. Report 2 tells what the company found: read it after the captures |
| `captures/pellingthorpe, ship gateway.pcap` | Everything that goes in and out of the ship, three days, 540 packets |
| `captures/pellingthorpe, downlink.pcap` | The frames at the station of the provider, 342 packets |
| `captures/pellingthorpe, ship gateway with TLS.pcap` | The test after the repair, 19 packets. The encrypted part is random bytes |
| `practice/port plan, office copy.txt`, `practice/port plan, published copy.txt` | The same paper, whole and damaged |
| `practice/pellingthorpe, address sheet.txt` | Who has which address |
| `graphs/pellingthorpe, start.mtgx` | The first graph of the video, if you do not want to draw it |
| `graphs/pellingthorpe, ship email, chain.mtgx` | The graph of the chain. It has no threat, because no source confirms that somebody received the signal |
| `graphs/pellingthorpe, ship email, chain with the note.mtgx` | The same graph. The candidate is a note on the element Email to the ship |
| `scenarios.yaml`, `make_graphs.py` | The chain **Pellingthorpe ship email (training)** with 6 elements, without a rule and a playbook, an example for training, and the program that makes the graphs |

The installer puts the graphs, the reports, the captures and the practice files in the folder `Maltego for Space`. There, a report has the name of the folder first, for example `pellingthorpe, report 1 platform.txt`.

All times are in UTC. In Wireshark: View, Time Display Format, UTC Date and Time of Day.

## Three settings for the downlink
Without them, Wireshark shows only UDP.
1. Analyze, Enabled Protocols: search for `dvb_s2_udp` and check the box.
2. Edit, Preferences, Protocols, DVB-S2: check the first two boxes, `Enable dissection of DATA FIELD` and `Enable dissection of GSE data`.
3. If the lower part of the window is now very small: View, Reset Layout.

With tshark, the same three settings are options:
```
tshark -r "pellingthorpe, downlink.pcap" --enable-heuristic dvb_s2_udp -o dvb-s2_modeadapt.decode_df:TRUE -o dvb-s2_modeadapt.full_decode:TRUE -Y "dvb-s2_gse.fragid == 0x18" -T fields -E header=y -e frame.number -e dvb-s2_gse.hdr.start -e dvb-s2_gse.hdr.stop -e dvb-s2_gse.hdr.length
```

## Filters for Wireshark

| Question | Capture | Filter | What to look at |
|---|---|---|---|
| Who opened a connection? | gateway | `tcp.flags == 2` | Source, destination and port |
| Which emails left the ship? | gateway | `imf` | The subjects |
| Which emails came to the ship? | gateway | `pop.request.command == "RETR"` | The time. Then Follow, TCP Stream |
| In which direction went a paper? | gateway | `frame contains "PORT PLAN"` | Source and destination |
| What is for the ship in the signal? | downlink | `pop` | Every line comes from the server |
| Can a listener read the paper after the repair? | with TLS | `frame contains "PORT PLAN"` | The number of packets |

The search with `frame contains` works here because the papers are plain text. An attachment is coded in another way, and this search does not find it.

## Compare the two copies
```
cd ~/"Maltego for Space"
xxd "port plan, published copy.txt" | less
cmp -l "port plan, office copy.txt" "port plan, published copy.txt" | wc -l
cp "port plan, office copy.txt" test.txt
dd if=/dev/zero of=test.txt bs=1 seek=318 count=520 conv=notrunc
cmp test.txt "port plan, published copy.txt"
```
The third command gives 520. The last one prints nothing: there is no difference.

## The same with Zeek
The Zeek package of Kali could not be installed when this file was written (2026-12-30). The Zeek project also gives its program as a container, a closed box that brings the program with everything it needs. Docker is the program that runs the box.

1. If you do not have Docker: `sudo apt update && sudo apt install docker.io`
2. Download the box. It needs about 520 MB on the disk: `docker pull zeek/zeek:latest`
3. Go to the folder of the captures, and let Zeek read the recording of the gateway. It writes its logs into this folder. It prints one warning, `get_file_handle() handler missing for Analyzer::ANALYZER_POP3`. This is about files in email, and not about our question:
```
cd ~/"Maltego for Space"
docker run --rm --network none -v "$PWD:/work" -w /work zeek/zeek:latest zeek -C -r "pellingthorpe, ship gateway.pcap"
```
4. Count the connections for each port and service:
```
docker run --rm --network none -v "$PWD:/work" -w /work zeek/zeek:latest sh -c "zeek-cut id.resp_p service < conn.log | sort | uniq -c"
```
You get four lines: 9 for port 110 pop3, 9 for port 443 ssl, 9 for port 53 dns, and 4 for port 25 smtp. ssl is the old name of TLS.

If Docker says "permission denied", type `sudo` and a space before `docker`.

What the parts mean: `--rm` deletes the box after the run. `--network none` gives it no network. `-v "$PWD:/work"` lets it use this folder, and only this folder. `-C` tells Zeek to accept packets with a wrong checksum.

The logs belong to the user root: to delete them, use `sudo rm conn.log dns.log files.log packet_filter.log reporter.log smtp.log ssl.log`. The commands of steps 3 and 4 were run with Zeek 9.0.2.

## Your exercise
Look for the cargo list in the downlink, with the search for its first words. In which packet is it? Is this packet one piece, or was it cut into fragments, and how long are they? If the listener had lost the second piece of the cargo list, how many bytes of the text would be zeros?

A listener leaves no trace. You can only take away what there is to hear.
