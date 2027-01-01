# Veskerfell Deep Space, a hypothetical company for training

**SYNTHETIC. Nothing here is real.** The companies, the probe, the flyby and the incident are invented, and the story takes place in the year 2036. They have no relation to a real company with these or similar names. The probe is not the NASA spacecraft Lucy. The addresses are 192.0.2.x and 198.51.100.x: both are reserved for examples.

A picture from an asteroid has a hole. Mission control asks the probe for the missing part, and waits 96 minutes. For this picture, no answer comes. What is the cause?

| File | What it is |
|---|---|
| `sources/1-platform.md`, `sources/2-incident.md` | The two reports for Rubani. Report 2 tells what the company found: read it after the captures |
| `captures/veskerfell, 1 mission control.pcap` | The network connection of mission control, 07:58 to 09:50 UTC: file transfer (CFDP) in bundles |
| `captures/veskerfell, 2 ground station.pcap` | The same time at the station node |
| `wireshark/cfdp-in-bundles.lua` | The small plugin with which Wireshark reads the file transfer inside the bundles |
| `graphs/veskerfell (training).mtgx` | The start graph for Maltego |
| `graphs/veskerfell, result of the packets.mtgx` | The same graph with the result, in red |
| `graphs/veskerfell, finished chain.mtgx` | A finished chain to compare with yours. An example for training. Open it last |
| `scenarios.yaml`, `make_graphs.py` | The chain **Veskerfell Deep Space lost asteroid picture (training)** with 22 elements, its detection rule and its playbook, an example for training, and the program that makes the graphs |

The numbers of the nodes and of the files are invented, and the part that a radio needs is not there.

The chain comes with the product. So the actions Show Detection Rule and Show Playbook find the rule and the playbook of this chain. The rule is a proposal: it was not run on real logs.

The installer puts the graphs, the reports, the captures and the practice files in the folder `Maltego for Space`. There, a report has the name of the folder first, for example `veskerfell, report 1 platform.txt`.

All times are in UTC. In Wireshark: View, Time Display Format, UTC Time of Day. One way to the probe is 48 minutes and 14 seconds.

## The plugin for Wireshark
The plugin is a text file with one line of code. It tells Wireshark that service number 1 in a bundle is the file transfer. It opens no network connection and changes no file. Open it in a text editor and read it before you install it: a plugin is a program.

You need it only if the column Protocol says BPv7 for packet 232 of capture 1. If it already says CFDP, do not install the plugin.

**Install**
1. In a terminal, make the folder for plugins and copy the file:
   ```
   mkdir -p ~/.local/lib/wireshark/plugins
   cp ~/"Maltego for Space"/cfdp-in-bundles.lua ~/.local/lib/wireshark/plugins/
   ```
2. In Wireshark: Analyze, Reload Lua Plugins. If Wireshark was closed, only start it.
3. Look at packet 232 of capture 1. The column Protocol says CFDP, and the column Info says NAK PDU.

If it still says BPv7: in Wireshark, open Help, About Wireshark, Folders. The line "Personal Lua Plugins" shows the correct folder. Copy the file into that folder.

**Remove**
1. In a terminal:
   ```
   rm ~/.local/lib/wireshark/plugins/cfdp-in-bundles.lua
   ```
2. Close Wireshark and start it again. Reload Lua Plugins is not enough here: the packets still say CFDP after it. After the new start, packet 232 says BPv7 again. Your captures do not change.

**Without an installation.** The command line version of Wireshark can load the plugin for one command only. Nothing stays on the computer:
```
cd ~/"Maltego for Space"
tshark -X lua_script:cfdp-in-bundles.lua -r "veskerfell, 1 mission control.pcap" -Y "cfdp.transeqnum == 4418" -t ud
```

What was tested on 2026-12-30: with tshark 4.2.5 and an empty home folder: without the plugin packet 232 is BPv7, after the two install commands it is CFDP, after the remove command it is BPv7 again. The one-time command works too. The computer of this test has the version mix that is described below, so its broken data files were switched off for the test. In the window of Wireshark 4.2.5 on the same day: CFDP after Reload Lua Plugins, no change after the remove command and Reload Lua Plugins, and BPv7 after a new start.

## Filters for Wireshark
Wireshark keeps the old filter when you open a different capture. If the list is empty, click the X at the right end of the filter field.

The filters were run with tshark 4.2.5 and in the window of Wireshark 4.2.5, both with the plugin. The column "Packets" is the number that you must see at the bottom right.

| Question | Capture | Filter | Packets | What to look at |
|---|---|---|---|---|
| What was asked, and what came back? | 1 | `cfdp.transeqnum == 4417 \|\| cfdp.transeqnum == 4418` | 16 | The number of the file in each packet |
| What did the probe say about file 4417? | 1 | `cfdp.transeqnum == 4417` | 2 | The file directive, and the time |
| Which files did mission control finish? | 1 | `cfdp.fdtype == 5` | 3 | Transaction sequence number |
| What did the station see for file 4417? | 2 | `cfdp.transeqnum == 4417` | 3 | The time, and the line Internet Protocol |
| Who used the name of node 10? | 2 | `tcpcl.v4.sess_init.nodeid_data == "ipn:10.0"` | 2 | The source address |
| What did one address do? | 2 | `ip.addr == 198.51.100.77` | 21 | The first and the last time |

The first filter for copy and paste, because the two bars can look different in a table:
```
cfdp.transeqnum == 4417 || cfdp.transeqnum == 4418
```

## If Wireshark does not start
On Kali, the parts of Wireshark can have different versions. Then Wireshark stops with "Dissector bug", or tshark stops with "double free or corruption (out)". This repair brings all parts to one version (TO TEST, it was not run for this exercise):
```
sudo apt update
sudo apt install wireshark libwireshark-data tshark
```

## Your exercise
Open capture 1 and take file 4416. Mission control says Finished in packet 82. Calculate when the confirmation of the probe must arrive. Then find it, and compare.
