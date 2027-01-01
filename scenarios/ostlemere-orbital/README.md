# Ostlemere Orbital, a hypothetical company for training

**SYNTHETIC. Nothing here is real.** The company, the satellite and the incident are invented. They have no relation to a real company with this or a similar name. The addresses are 192.0.2.x, and the name ends in `.example`: all are reserved for examples. The two firmware files are made for this exercise. They run on no satellite.

A firmware update arrives in orbit, complete and without an error. But the SHA-256 that the satellite reports is not the one in the release record. The room wants to send the file again. What is the cause?

| File | What it is |
|---|---|
| `sources/1-platform.md`, `sources/2-incident.md` | The two reports for Rubani. Report 2 tells what the company found: read it after the captures |
| `captures/ostlemere orbital, 1 upload.pcap` | Between the transfer server and the command front end, 2026-12-16, 08:32:10 to 08:37:30 UTC: CFDP in CCSDS space packets, before the encryption |
| `captures/ostlemere orbital, 2 transfer server.pcap` | The uploads to the transfer server on 2026-12-14 and 2026-12-15: HTTP |
| `practice/rebuild-file.py` | A small Python program, five lines: it puts the pieces of the file in their places |
| `graphs/ostlemere orbital (training).mtgx` | The start graph for Maltego |
| `graphs/ostlemere orbital, result of the packets.mtgx` | The same graph with the result, in red |
| `graphs/ostlemere orbital, finished chain.mtgx` | The finished chain, an example for training. It holds the answer: open it last |
| `scenarios.yaml`, `make_graphs.py` | The chain **Ostlemere Orbital firmware update (training)** with 30 elements, its detection rule and its playbook, an example for training, and the program that makes the graphs |

The commands and files are for no real satellite: the numbers of the two sides are invented, and the part that a radio needs is not there.

The chain comes with the product. So the actions Show Detection Rule and Show Playbook find the rule and the playbook of this chain. The rule is a proposal: it was not run on real logs.

The installer puts the graphs, the reports, the captures and the practice files in the folder `Maltego for Space`. There, a report has the name of the folder first, for example `ostlemere orbital, report 1 platform.txt`.

SHA-256 in the release record: `32b5c5301c7d7fda37210a2f4d54282b49fefab771ab6c68f1a24acc83b7395b`

## Wireshark must know the port
Open capture 1. Right-click packet 1, Decode As. In the line for UDP port 5000, column Current, it says TAPA. Double-click TAPA, type CCSDS, press Enter, and click OK. The column Protocol then shows CFDP. If it still shows UDP, open Decode As again and check that the port is 5000. Then View, Time Display Format, UTC Time of Day. For capture 2, choose UTC Date and Time of Day, and double-click the line at the right edge of the column head Time, to see the whole date. An old filter stays when you open a new capture: the list is empty until you type the new one.

## Filters for Wireshark

| Question | Capture | Filter | What to look at |
|---|---|---|---|
| Did pieces get lost? | 1 | `cfdp && !cfdp.offset` | NAK PDU, and the last lines of Finished PDU |
| Was one piece sent again? | 1 | `cfdp.offset == 17000` | How many times, and when |
| What does the satellite report? | 1 | `ccsds.apid == 100` | The text beside the bytes |
| Who stored a file? | 2 | `http.request` | The address, the account, the length and the date |
| What did the server answer? | 2 | `http.response` | 201 is a new file, 204 is a replaced file |

## Rebuild the file that was sent
```
cd ~/"Maltego for Space"
tshark -r "ostlemere orbital, 1 upload.pcap" -d udp.port==5000,ccsds -Y cfdp.user_data -T fields -e cfdp.offset -e cfdp.user_data > pieces.txt
python3 rebuild-file.py pieces.txt uploaded.img
sha256sum uploaded.img
```

Compare all 64 characters with the report of the satellite. The first command writes the number into a file, and the second one counts how many times the capture holds it. The answer is 2, because the satellite sends its report two times. Both were run.
```
sha256sum uploaded.img | cut -c 1-64 > number.txt
strings -n 64 "ostlemere orbital, 1 upload.pcap" | grep -c -f number.txt
```

## Compare the two files
```
mkdir two-files
```
In Wireshark, with capture 2: File, Export Objects, HTTP, Save All. Click the folder `two-files`, then Choose, then Close. Wireshark writes the first file as `payload-controller-4.2.0.img` and the second, the changed one, as `payload-controller-4.2.0(1).img`. Then:
```
sha256sum two-files/*
cd two-files
cmp -l payload*
binwalk payload*
```
`cmp -l` counts the bytes from 1. The header of each file has 64 bytes, and then the program starts. Binwalk shows the checksums of the header. It does not test them.

## Read the program with Ghidra
Ghidra is not on a normal Kali. To install it: `sudo apt update && sudo apt install ghidra`.
At the first start, Ghidra shows its user agreement, a help window and a tip of the day. Accept the first one, and close the other two.

1. File, New Project, Non-Shared Project, Next. Type a name, Finish. Then File, Import File, for each of the two files:

   | Setting | Value |
   |---|---|
   | Format | Raw Binary |
   | Language | click the three dots, type AARCH64 in the filter, choose v8A, 64, little, default |
   | Options, Base Address | 80000000 |
   | Options, File Offset | 0x40, to leave out the header |
   | Options, Length | 0x17fc0, the size without the header. With the old length, OK stays grey |

2. Double-click the changed file, with `(1)` in its name. Ghidra asks if it should analyze it: Yes, then Analyze. Then File, Save.
3. In the same window: File, Open, the released file, without `(1)`. Yes, Analyze, Save. It is now in front.
4. Tools, View Program Differences. Choose the file with `(1)`, OK. In the next window, OK again.
5. Click in the left list, press G, type 80000070, and press Enter.

The import with these values was run with Ghidra 12.2, with and without its window. At the address 80000070, the released file has `b.eq LAB_8000007c` and the other file has `b LAB_8000007c`. LAB is a label that Ghidra makes for an address. Ghidra also marks the two instructions after it, at 80000074 and 80000078. Their bytes are the same in both files, but in the other file the program never reaches them, so Ghidra leaves them as plain bytes, `??`.

Without Ghidra, `objdump` shows the instructions on a 64-bit ARM computer. This was run. For each file, write its name in the first line:
```
tail -c +65 "payload-controller-4.2.0.img" > program.bin
objdump -D -b binary -m aarch64 --adjust-vma=0x80000000 --stop-address=0x80000088 program.bin
```

## Your exercise
Rebuild the file from the first capture yourself, and compare its SHA-256 with the release record and with the report of the satellite.

"No error" means that no damage was found. It does not mean that the file is the correct one.
