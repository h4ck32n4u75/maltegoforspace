"""One normal pass of KESTREL-1, 2026-12-19, the day before the incident. SYNTHETIC: nothing here is real.
usage: python3 make_normal_pass.py OUT.pcap      (needs scapy, which comes with Kali; opens no network connection)

The operator's computer sends three telecommands over TCP to mission control. The copy of the third one gets no answer, so TCP sends it again.
Mission control passes each telecommand one time to the radio equipment of the station over UDP, as in the capture of film 1. Telemetry comes back over UDP.
"""
import struct, sys
from datetime import datetime, timezone
from scapy.all import IP, TCP, UDP, Ether, Raw, wrpcap

OPERATOR, CONTROL, STATION = ("192.0.2.11", "02:00:00:00:00:11"), ("192.0.2.10", "02:00:00:00:00:10"), ("192.0.2.20", "02:00:00:00:00:20")
T0 = datetime(2026, 12, 19, 14, 15, tzinfo=timezone.utc).timestamp()
A, B, UDPPORT = 50312, 10026, 10025
COMMANDS = [(65, 23, "CAMERA HEATER ON."), (97, 24, "CAMERA ON."), (135, 25, "TAKE ONE PICTURE.")]
rows, ipid = [], {}


def space_packet(command, count, text):
    body = text.encode("ascii")      # CCSDS 133.0-B-2, 4.1.3: version 0, type, no secondary header, APID, unsegmented, count, length minus 1
    return struct.pack(">HHH", command << 12 | (100 if command else 1), 3 << 14 | count, len(body) - 1) + body


def put(t, a, b, layer, data=b""):
    ipid[a] = ipid.get(a, 0) + 1
    p = Ether(src=a[1], dst=b[1]) / IP(src=a[0], dst=b[0], id=ipid[a], flags="DF") / layer / Raw(data)
    p.time = T0 + t
    rows.append(p)


def tcp(t, from_operator, flags, seq, ack, data=b"", options=()):
    a, b, s, d = (OPERATOR, CONTROL, A, B) if from_operator else (CONTROL, OPERATOR, B, A)
    put(t, a, b, TCP(sport=s, dport=d, flags=flags, seq=seq, ack=ack, window=64240, options=list(options)), data)


x, y = 731000000, 402000000
tcp(2.0, True, "S", x, 0, options=[("MSS", 1460)]); tcp(2.0004, False, "SA", y, x + 1, options=[("MSS", 1460)]); tcp(2.0005, True, "A", x + 1, y + 1)
x, y = x + 1, y + 1
for t, count, text in COMMANDS:
    data = space_packet(1, count, "SIMULATED TELECOMMAND. " + text)
    tcp(t, True, "PA", x, y, data)
    if count == 25:
        t += 1.0; tcp(t, True, "PA", x, y, data)
    x += len(data)
    tcp(t + 0.0006, False, "A", y, x)
    put(t + 0.0021, CONTROL, STATION, UDP(sport=UDPPORT, dport=UDPPORT), data)
tcp(203.0, True, "FA", x, y); tcp(203.0005, False, "FA", y, x + 1); tcp(203.0006, True, "A", x + 1, y + 1)
for i in range(25):
    t = i * 10
    accepted = 22 + sum(t > c[0] for c in COMMANDS)
    put(t, STATION, CONTROL, UDP(sport=UDPPORT, dport=UDPPORT), space_packet(0, i, f"SIMULATED TELEMETRY. COMMANDS ACCEPTED: {accepted:04d}. REJECTED: 0000. CARRIER LOCK: YES."))
wrpcap(sys.argv[1], sorted(rows, key=lambda p: p.time))
