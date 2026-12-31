# Kestrel Orbital, the site on a normal day

**Kestrel Orbital is hypothetical, and its data is simulated.** The domain ends in `.example`. The addresses are 192.0.2.x, 198.51.100.x and 203.0.113.x. All are reserved for examples.

The question of this exercise: what is this platform made of? The recording is of 2026-12-17, 14:24 to 14:42 UTC, with one pass of KESTREL-1. It shows no attack.

| File | What it is |
|---|---|
| `captures/kestrel orbital platform, site traffic.pcap` | 681 packets from the switch of the site, for Wireshark. Simulated |
| `practice/kestrel orbital platform, address sheet.txt` | The addresses, the registers, and the full name and a description for each element of the exercise |

The installer puts the two files in the folder `Maltego for Space`.

The switch sends a copy of the traffic from both sides of the remote access gateway. The encrypted parts are only numbers without a meaning.
The descriptions are the ones of the platform in `../kestrel-platform/scenarios.yaml`, word for word.
One full name on the sheet is wrong on purpose, and the sheet says so: an antenna is not firmware.
In Wireshark, select **Decode As** and then **CCSDS** for UDP port 10025.
