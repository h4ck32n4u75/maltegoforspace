# Harrowmere Shipping, a hypothetical company for training

**Nothing here is real.** Names end in `.example`, and addresses are 192.0.2.x, 198.51.100.x and 203.0.113.x. All are reserved for examples.
The ship, its position, its depths and the incident are invented. Harrowmere Shipping has no relation to a real company with this or a similar name.

The ship leaves its course, and the bridge suspects GPS spoofing. The packets show a different cause.

| File | What it is |
|---|---|
| `sources/1-platform.md`, `sources/2-incident.md` | The two reports for Rubani |
| `captures/harrowmere shipping, 1 navigation network.pcap` | The navigation network of the ship, 03:58 to 04:34 UTC, IEC 61162-450 and NMEA 0183 |
| `captures/harrowmere shipping, 2 satellite link.pcap` | The satellite link of the ship, 02:10 to 04:30 UTC, TCP and TLS |
| `graphs/harrowmere shipping (training).mtgx` | The start graph for Maltego: the equipment of the ship and its links, from report 1 |
| `graphs/harrowmere shipping, result of the packets.mtgx` | The same graph with the two links that the packets show, in red |
| `make_captures.py`, `make_graphs.py` | Make the captures and the graphs. The movement of the ship is calculated |

## Filters for Wireshark

| Question | Filter | Result |
|---|---|---|
| What does receiver 1 say? | `udp contains "s:GP0001" && udp contains "GGA"` | From 04:00:00, two senders: 192.0.2.11 and 192.0.2.50 |
| Is it a fault in the air? | `udp contains "GSV"` | The strength of the nine satellites does not change |
| Who listens? | `igmp` | 192.0.2.50 joins 239.192.0.4 at 03:58:52 |
| Who does this computer speak to? | `tls.handshake.type == 1` | `chart-notices.example`, every five minutes |
| By which path? | `tcp.flags.syn == 1 && tcp.flags.ack == 1` | A round trip of about 0.6 seconds: a geostationary satellite |
