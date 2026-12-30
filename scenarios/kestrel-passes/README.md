# Kestrel Orbital, the two passes without telemetry

**Kestrel Orbital is hypothetical, and its data is simulated.** Two things are real: the satellite LANDSAT 8, and the table of NOAA.

The question of this exercise: a new analyst saw no telemetry from KESTREL-1 in two passes on 2026-12-24, the day of a real geomagnetic storm. Why?

| File | What it is |
|---|---|
| `graphs/kestrel orbital passes, start.mtgx` | KESTREL-1, an unknown object, LANDSAT 8, and the S-band telemetry downlink. The observer longitude of KESTREL-1 is wrong. This is the exercise |
| `captures/kestrel orbital, station telemetry 1.pcap` | Telemetry and station status, 2026-12-24, 15:00 to 23:30 UTC. Simulated |
| `captures/kestrel orbital, station telemetry 2.pcap` | The same, from 23:30 to 02:05 UTC on the next day. Simulated |
| `orbit data/kestrel-1.tle` | The orbit of KESTREL-1 for Gpredict. Invented |
| `noaa daily geomagnetic data, 2026-12-30.txt` | Real table of the NOAA Space Weather Prediction Center, saved on 2026-12-30 |
| `make_graphs.py`, `make_captures.py` | The programs that make the graph, the orbit file and the captures |

In Wireshark, select Decode As and then CCSDS for UDP port 10025.

A storm on the same day is not the reason for a missing signal. First ask if the satellite was above the station.
