# Ostrand Space, a hypothetical company for training

**SYNTHETIC. Nothing here is real.** The company, the satellite, the partner and the incident are invented, and the data is simulated. They have no relation to a real company with this or a similar name. The addresses are 192.0.2.x: they are reserved for examples.

**The command envelope is invented too.** It is not a CCSDS frame and not the format of a product. The practice program `envelope-guard.c` reads one file on your computer and sends nothing.

A satellite restarts three times in one week, always while the ground station talks to it. Everybody looks at the Sun. What is the cause?

| File | What it is |
|---|---|
| `sources/1-platform.md` | How a command travels, and who uses the station |
| `sources/2-incident.md` | The report of the control room. Read it first |
| `sources/3-partner.md`, `sources/4-ground-test.md` | The answer of the partner and the test on the ground. Read them after the captures |
| `captures/ostrand, 1 commands.pcap` | The envelopes of three passes, on the cable in front of the station, 34 packets |
| `captures/ostrand, 2 telemetry.pcap` | The telemetry of the same passes, 141 packets |
| `wireshark/ostrand-envelope.lua` | The small reader with which Wireshark shows the envelopes and the telemetry |
| `practice/envelope-guard.c` | The text of the practice program, with the mistake and with the correction |
| `practice/good.envelope`, `practice/false.envelope` | One envelope of each kind for the practice program |
| `graphs/ostrand space, start.mtgx`, `graphs/ostrand space, result.mtgx` | The start graph, and the finished model |
| `scenarios.yaml`, `make_graphs.py` | The chain **Ostrand Space incident (training)** with 14 elements, a detection rule and a playbook, an example for training, and the program that makes the graphs |

The chain comes with the product. So the actions Show Detection Rule and Show Playbook find the rule and the playbook of this chain. The rule is a proposal: it was not run on real logs.

The installer puts the graphs, the reports, the captures and the practice files in the folder `Maltego for Space`. There, a report has the name of the folder first, for example `ostrand, report 1 platform.txt`.

All times are in UTC. In Wireshark: View, Time Display Format, UTC Date and Time of Day.

## Wireshark needs the reader
Close Wireshark. In a terminal:
```
mkdir -p ~/.local/lib/wireshark/plugins
cp ~/"Maltego for Space"/ostrand-envelope.lua ~/.local/lib/wireshark/plugins/
```

## Filters for Wireshark (run with tshark 4.2.5)

| Question | Capture | Filter | What to look at |
|---|---|---|---|
| Is the size of each envelope correct? | 1 | `envelope.size_ok == 0` | The time and the sender |
| Which pairs of computers talk? | 1 | none: Statistics, Conversations, IPv4 | The number of packets of each pair |
| When did the computer start? | 2 | none | The time of the message minus the uptime |
| Did the satellite count the command? | 2 | none | Accepted and rejected, before and after |

## The practice program (run with gcc)
```
gcc -g -O0 -o envelope-guard-1 envelope-guard.c
gcc -g -O0 -DCORRECTED -o envelope-guard-2 envelope-guard.c
gcc -O0 -s -o envelope-guard-3 envelope-guard.c
```
Version 1 has the mistake. Version 2 is corrected. Version 3 has the mistake and no names, for Ghidra. Give each one an envelope, for example `./envelope-guard-1 good.envelope`. We publish the text and no finished program: you make it on your own computer.

## The same program in Ghidra
Make a new project. Import `envelope-guard-3`, double-click it, and let Ghidra analyze it. In the menu Search, choose For Strings, click Search, and type `Passed` in the field Filter. Double-click the row and close the list. Double-click the name behind XREF, beside the sentence. In the window Decompile, double-click the function that is called just before the sentence. Make this window wider to see the full lines. The names, such as FUN_ and a number, are addresses. They can be different on your computer, so go by the text and not by the number. (Tested with the file of an ARM computer.)

## Exercise
Work without the reader. Open the recording of the commands and click packet number 18. Find the letters O E in the bytes at the lower right. Go to the seventh and the eighth byte, counted from the O, and turn them into a number by hand. Then count how many bytes the envelope really has. The answer is in the description of the video.

A program must not believe the size that a message states about itself.
