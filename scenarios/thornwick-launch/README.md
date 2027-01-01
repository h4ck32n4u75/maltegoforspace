# Thornwick Launch, a hypothetical company for training

**SYNTHETIC. Nothing here is real.** The company, the maintenance company, the rocket, the site and the incident are invented. They have no relation to a real company with these or similar names. The addresses are 192.0.2.x, 198.51.100.x and 203.0.113.x, and the name ends in `.example`: all are reserved for examples. The content of the telemetry is only numbers without a meaning. The web page of the time server is invented and belongs to no product.

A countdown stops by itself, because the telemetry of the rocket looks too old. The room suspects the radio link. What is the cause?

| File | What it is |
|---|---|
| `sources/1-platform.md`, `sources/2-incident.md` | The two reports for Rubani. Report 2 tells what the company found: read it after the captures |
| `captures/thornwick launch, 1 range network.pcap` | The range network at the packet recorder, 09:39 to 09:58 UTC: IRIG 106 telemetry in UDP, and NTP |
| `captures/thornwick launch, 2 maintenance network.pcap` | The port of the time server on the maintenance network, 09:41:12 to 09:41:21 UTC: HTTP |
| `wireshark/irig106.lua` | The small plugin with which Wireshark reads the telemetry of this exercise |
| `graphs/thornwick launch (training).mtgx` | The start graph for Maltego |
| `graphs/thornwick launch, result of the packets.mtgx` | The same graph with the result, in red |
| `graphs/thornwick launch, finished chain.mtgx` | The finished chain, an example for training. It holds the answer: open it last |
| `scenarios.yaml`, `make_graphs.py` | The chain **Thornwick Launch countdown hold (training)** with 37 elements, its detection rule and its playbook, an example for training, and the program that makes the graphs |

The telemetry holds only numbers without a meaning, and no command. The password in capture 2 is replaced by a sentence.

The chain comes with the product. So the actions Show Detection Rule and Show Playbook find the rule and the playbook of this chain. The rule is a proposal: it was not run on real logs.

The installer puts the graphs, the reports, the captures and the practice files in the folder `Maltego for Space`. There, a report has the name of the folder first, for example `thornwick launch, report 1 platform.txt`.

All times are in UTC. In Wireshark: View, Time Display Format, UTC Time of Day.

## Wireshark needs a plugin for the telemetry
The plugin reads only what this exercise uses. It is not a complete decoder for IRIG 106.
1. In a terminal:
   ```
   mkdir -p ~/.local/lib/wireshark/plugins
   cp ~/"Maltego for Space"/irig106.lua ~/.local/lib/wireshark/plugins/
   ```
2. In Wireshark: Analyze, Reload Lua Plugins. The column Protocol then shows IRIG 106. If you see only `IRIG 1`, double-click the line at the right edge of the column head. If it shows UDP, look at Help, About Wireshark, Folders: the line "Personal Lua Plugins" shows the correct folder.

Capture 2 needs no plugin.

An old filter stays when you open a new capture, and the list can then be empty. Type the new filter, or delete the old one.

## Filters for Wireshark

| Question | Capture | Filter | What to look at |
|---|---|---|---|
| Did the rocket stop sending? | 1 | `irig106` | The count at the bottom right, and the first and the last message number |
| Did the network delay the data? | 1 | `irig106.delay` and then `irig106.delay > 0.05` | Arrival minus time in the packet |
| Which clock is wrong? | 1 | `ntp` | Reference ID and Transmit Timestamp of each answer, against the arrival time |
| Which answers do not come from GPS? | 1 | `ntp.refid == 4c:4f:43:4c` | The first one: when did it come? |
| What time does the display believe? | 1 | `ntp && ip.src == 192.0.2.20` | The Transmit Timestamp of each question |
| Who told the time server? | 2 | `http.request` | The address, and the line HTML Form |

## The same with Zeek
The Zeek package of Kali could not be installed when this file was written (2026-12-30). The Zeek project also gives its program as a container, a closed box that brings the program with everything it needs. Docker is the program that runs the box.

1. If you do not have Docker: `sudo apt update && sudo apt install docker.io`
2. Download the box. It needs about 520 MB on the disk: `docker pull zeek/zeek:latest`
3. Go to the folder of the capture, and let Zeek read it. Zeek prints nothing, and writes its logs into this folder:
```
cd ~/"Maltego for Space"
docker run --rm --network none -v "$PWD:/work" -w /work zeek/zeek:latest zeek -C -r "thornwick launch, 1 range network.pcap"
```
4. Make the terminal window as large as the screen, or each line breaks in two. Then show five columns of the log of the time messages:
```
docker run --rm --network none -v "$PWD:/work" -w /work zeek/zeek:latest sh -c "zeek-cut -u ts mode stratum ref_id xmt_time < ntp.log"
```
If Docker says "permission denied", type `sudo` and a space before `docker`.

What the parts mean: `--rm` deletes the box after the run. `--network none` gives it no network. `-v "$PWD:/work"` lets it use this folder, and only this folder. `-C` tells Zeek to accept packets with a wrong checksum.

The five columns are the time, the mode, the stratum, the reference ID and the transmit time. Mode 3 is a question and mode 4 is an answer. You get 36 lines. Zeek writes GPS as `GPS\x00`, because the field has four bytes and the last one is empty. The logs belong to the user root: to delete them, use `sudo rm conn.log ntp.log packet_filter.log`.

The commands of steps 3 and 4 were run with Zeek 9.0.2.

Without Zeek, tshark shows the same change. This command was run. It writes the reference ID as four bytes: 47505300 is GPS, 4c4f434c is LOCL.
```
tshark -r "thornwick launch, 1 range network.pcap" -t u -Y "ntp.flags.mode == 4" -T fields -e frame.number -e ntp.refid -e ntp.xmt
```

## Your exercise
Find the first answer that does not say GPS. How much warning would you have had before the countdown stopped?

A correct user name does not show who typed it. A packet from the gateway shows the gateway and not the person behind it.
