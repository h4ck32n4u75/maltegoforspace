"""The two captures of the simulated company Harrowmere Shipping. Nothing here is real, and nothing is sent.

Capture 1, navigation network: IEC 61162-450 datagrams ("UdPbC", TAG block, NMEA 0183 sentence) of one ship under track control.
Capture 2, satellite link: the TCP and TLS connections of the voyage planning computer to shore.
Addresses are 192.0.2.x, 198.51.100.x and 203.0.113.x (RFC 5737), names end in .example (RFC 2606), MAC addresses are locally administered.

The movement is calculated, not typed: the false position stays on the planned track, the autopilot steers for it, and the ship leaves the track to the south.
"""
from __future__ import annotations

import math
import random
import struct
from datetime import datetime, timedelta, timezone
from pathlib import Path

ZERO = datetime(2026, 12, 22, 4, 0, 0, tzinfo=timezone.utc)      # the first false position
START, END = -120, 2040                                         # seconds: 03:58:00 to 04:34:00
LAT, LON = 49.5, -10.5                                          # the ship at ZERO. Planned track 090 degrees
SPEED, SIDE, RAMP = 6.173, 0.5, 120                             # m/s: 12 knots; the sideways speed that the adversary causes; seconds to reach it
LIMIT = 926                                                     # metres: 0.5 nautical miles, the alert limit between the two receivers
GNSS1, GNSS2, GYRO, LOG, ECHO, ECDIS, PLAN, SWITCH = (f"192.0.2.{n}" for n in (11, 12, 21, 22, 23, 31, 50, 1))
PLAN_SHIP, SHORE, UPDATES, FALSE_NAME, TRUE_NAME = "198.51.100.50", "203.0.113.77", "203.0.113.10", "chart-notices.example", "updates.harrowmere.example"
SKY = [(2, 71, 118), (5, 24, 301), (7, 48, 62), (9, 15, 88), (13, 63, 224), (15, 33, 176), (18, 11, 341), (20, 39, 270), (30, 55, 20)]      # satellite, elevation, azimuth


def side(t: float) -> float:
    """Metres between the false and the true position."""
    return 0.0 if t <= 0 else SIDE * t * t / (2 * RAMP) if t < RAMP else SIDE * (t - RAMP / 2)


def rate(t: float) -> float:
    return 0.0 if t <= 0 else SIDE * min(t / RAMP, 1)


def alert() -> int:
    return next(t for t in range(END) if side(t) >= LIMIT)


def sentence(body: str, mark: str = "$") -> str:
    n = 0
    for c in body:
        n ^= ord(c)
    return f"{mark}{body}*{n:02X}"


def datagram(source: str, number: int, *lines: str) -> bytes:
    """One TAG block for each line: s is the source identification, n is the line count (1 to 999)."""
    out = b"UdPbC\0"
    for i, x in enumerate(lines):
        tag = sentence(f"s:{source},n:{(number + i - 1) % 999 + 1}", "")
        out += f"\\{tag}\\{sentence(x)}\r\n".encode()
    return out


def place(east: float, north: float) -> tuple[str, str]:
    lat = LAT + north / 111200
    lon = -(LON + east / (111320 * math.cos(math.radians(LAT))))
    return f"{int(lat):02d}{lat % 1 * 60:07.4f},N", f"{int(lon):03d}{lon % 1 * 60:07.4f},W"


def total(b: bytes) -> int:
    n = sum(struct.unpack(f">{(len(b) + 1) // 2}H", b + b"\0" * (len(b) % 2)))
    while n >> 16:
        n = (n & 0xFFFF) + (n >> 16)
    return ~n & 0xFFFF


ip4 = lambda a: bytes(map(int, a.split(".")))


def mac(a: str) -> bytes:
    b = ip4(a)
    return b"\x01\x00\x5e" + bytes((b[1] & 127, b[2], b[3])) if b[0] >= 224 else bytes((2, 0, b[0], b[1], b[2], b[3]))


class Capture:
    def __init__(self):
        self.rows, self.ident = [], {}

    def ip(self, t: float, a: str, b: str, proto: int, data: bytes, ttl: int = 64, option: bytes = b"") -> None:
        self.ident[a] = i = self.ident.get(a, 0) + 1
        head = struct.pack(">BBHHHBBH", 0x45 + len(option) // 4, 0, 20 + len(option) + len(data), i & 0xFFFF, 0, ttl, proto, 0) + ip4(a) + ip4(b) + option
        head = head[:10] + struct.pack(">H", total(head)) + head[12:]
        self.rows.append((t, mac(b) + mac(a) + b"\x08\x00" + head + data))

    def udp(self, t, a, b, port, data):
        n = 8 + len(data)
        check = total(ip4(a) + ip4(b) + struct.pack(">BBH", 0, 17, n) + struct.pack(">HHHH", port, port, n, 0) + data) or 0xFFFF
        self.ip(t, a, b, 17, struct.pack(">HHHH", port, port, n, check) + data, 1)

    def tcp(self, t, a, b, pa, pb, seq, ack, flags, data=b"", options=b""):
        head = struct.pack(">HHIIBBHHH", pa, pb, seq & 0xFFFFFFFF, ack & 0xFFFFFFFF, (20 + len(options)) // 4 << 4, flags, 64240, 0, 0) + options
        check = total(ip4(a) + ip4(b) + struct.pack(">BBH", 0, 6, len(head) + len(data)) + head + data)
        self.ip(t, a, b, 6, head[:16] + struct.pack(">H", check) + head[18:] + data)

    def write(self, path: Path) -> None:
        zero = int(ZERO.timestamp()) * 1_000_000
        with path.open("wb") as f:
            f.write(struct.pack("<IHHiIII", 0xA1B2C3D4, 2, 4, 0, 0, 65535, 1))
            for t, frame in sorted(self.rows, key=lambda r: r[0]):
                at = zero + round(t * 1_000_000)
                f.write(struct.pack("<IIII", at // 1_000_000, at % 1_000_000, len(frame), len(frame)) + frame)


def navigation(path: Path) -> None:
    r, c, count = random.Random(61162), Capture(), {}
    NAVD, SATD = ("239.192.0.4", 60004), ("239.192.0.3", 60003)

    def send(t, a, group, name, *lines):
        n = count.get(name, 0) + 1
        count[name] = (n + len(lines) - 2) % 999 + 1
        c.udp(t, a, *group, datagram(name, n, *lines))
        return n

    east, last = 0.0, 0
    while last > START:
        last -= 1
        east -= SPEED
    for t in range(START, END + 1):
        v = rate(t)
        clock = (ZERO + timedelta(seconds=t)).strftime("%H%M%S.00")
        ahead = math.sqrt(SPEED ** 2 - v ** 2)
        course = 90 + math.degrees(math.asin(v / SPEED))
        jitter = lambda s: r.gauss(0, s)
        for name, a, at, m in (("GP0001", GNSS1, .050, 0.9), ("GP0002", GNSS2, .120, 1.0)):
            la, lo = place(east + jitter(.8), -side(t) + jitter(.8))
            n = send(t + at + jitter(.002), a, NAVD, name, f"GPGGA,{clock},{la},{lo},1,09,{m},24.{r.randint(0, 9)},M,53.0,M,,")
            if name == "GP0001" and t >= 0:                      # the copy: the same source name and the same line count, from another computer
                la, lo = place(east + jitter(.8), jitter(.8))
                c.udp(t + .085 + jitter(.002), PLAN, *NAVD, datagram(name, n, f"GPGGA,{clock},{la},{lo},1,09,{m},24.{r.randint(0, 9)},M,53.0,M,,"))
            if t % 2 == 0:
                k = SPEED * 1.94384 + jitter(.03)
                n = send(t + at + .006 + jitter(.001), a, NAVD, name, f"GPVTG,{course + jitter(.1):.1f},T,,M,{k:.1f},N,{k * 1.852:.1f},K,A")
                if name == "GP0001" and t >= 0:
                    k = ahead * 1.94384 + jitter(.03)
                    c.udp(t + .092 + jitter(.001), PLAN, *NAVD, datagram(name, n, f"GPVTG,{90 + jitter(.1):.1f},T,,M,{k:.1f},N,{k * 1.852:.1f},K,A"))
            if t % 10 == 0:                                       # the signal of each satellite: higher satellites are stronger, and nothing changes at ZERO
                sats = [f"{p:02d},{e:02d},{z:03d},{round(33 + 14 * math.sin(math.radians(e)) + jitter(.7)):02d}" for p, e, z in SKY]
                parts = [sats[i:i + 4] for i in range(0, 9, 4)]
                send(t + at + .012, a, NAVD, name, *(f"GPGSV,{len(parts)},{i + 1},09,{','.join(x)},1" for i, x in enumerate(parts)))
        send(t + .010 + jitter(.001), GYRO, SATD, "HE0001", f"HEHDT,{course + jitter(.1):.1f},T")
        if t % 2 == 0:
            send(t + .030, LOG, NAVD, "VD0001", f"VDVBW,{SPEED * 1.94384 + jitter(.04):.1f},{jitter(.04) + 0:.1f},A,,,V,,V,,V")
        if t % 5 == 0:
            send(t + .040, ECHO, NAVD, "SD0001", f"SDDPT,{142 - .03 * side(t) + jitter(.2):.1f},0.0,200.0")
        if (t - START) % 125 == 5:                                # the switch asks who listens; from 03:58:52 one more computer answers
            igmp = lambda k, g, w=0: (lambda b: b[:2] + struct.pack(">H", total(b)) + b[4:])(struct.pack(">BBH", k, w, 0) + ip4(g))
            c.ip(t + .5, SWITCH, "224.0.0.1", 2, igmp(0x11, "0.0.0.0", 100), 1, b"\x94\4\0\0")
            for i, a in enumerate((ECDIS, PLAN) if t > -68 else (ECDIS,)):
                c.ip(t + 1.2 + i, a, NAVD[0], 2, igmp(0x16, NAVD[0]), 1, b"\x94\4\0\0")
        if t == -68:
            b = struct.pack(">BBH", 0x16, 0, 0) + ip4(NAVD[0])
            c.ip(t + .4, PLAN, NAVD[0], 2, b[:2] + struct.pack(">H", total(b)) + b[4:], 1, b"\x94\4\0\0")
        east += (ahead if t >= 0 else SPEED)
    c.write(path)


def link(path: Path) -> None:
    """Every five minutes one short connection. The one before the attack brings much more data to the ship. One normal connection for the chart updates."""
    r, c = random.Random(1163), Capture()
    noise = lambda n: bytes(r.getrandbits(8) for _ in range(n))
    vec = lambda n, b: len(b).to_bytes(n, "big") + b

    def hello(name: str) -> bytes:
        ext = lambda k, b: struct.pack(">H", k) + vec(2, b)
        exts = (ext(0, vec(2, b"\0" + vec(2, name.encode()))) + ext(10, vec(2, b"\0\x1d")) + ext(13, vec(2, b"\4\3\x08\4")) + ext(43, vec(1, b"\3\4")) + ext(51, vec(2, b"\0\x1d" + vec(2, noise(32)))))
        b = b"\3\3" + noise(32) + vec(1, noise(32)) + vec(2, b"\x13\1\x13\2") + b"\1\0" + vec(2, exts)
        return b"\x16\3\1" + vec(2, b"\1" + vec(3, b))

    def answer(session: bytes) -> bytes:
        exts = b"\0\x2b" + vec(2, b"\3\4") + b"\0\x33" + vec(2, b"\0\x1d" + vec(2, noise(32)))
        b = b"\3\3" + noise(32) + vec(1, session) + b"\x13\1\0" + vec(2, exts)
        return b"\x16\3\3" + vec(2, b"\2" + vec(3, b)) + b"\x14\3\3\0\1\1"

    data = lambda n: b"\x17\3\3" + vec(2, noise(n))
    port = 49710
    calls = [(s, SHORE, FALSE_NAME, 180, 2) for s in range(-6600, END, 300)] + [(-3127, UPDATES, TRUE_NAME, 420, 9)]
    calls = [(s, a, n, u, 30 if n == FALSE_NAME and s == -300 else d) for s, a, n, u, d in calls]
    for s, shore, name, up, down in sorted(calls):
        port += r.randint(1, 4)
        t, a, b = s + r.uniform(0, 4), r.getrandbits(32), r.getrandbits(32)
        far = lambda: .605 + r.uniform(0, .03)                    # there and back through a satellite in geostationary orbit
        out = lambda t, f, x=b"", o=b"": c.tcp(t, PLAN_SHIP, shore, port, 443, a, b if f != 2 else 0, f, x, o)
        back = lambda t, f, x=b"", o=b"": c.tcp(t, shore, PLAN_SHIP, 443, port, b, a, f, x, o)
        mss = b"\2\4\5\xb4"
        out(t, 2, b"", mss); a += 1
        t += far(); back(t, 18, b"", mss); b += 1
        out(t + .0004, 16)
        h = hello(name)
        out(t + .002, 24, h); a += len(h)
        t += far(); x = answer(h[44:76]) + data(900); back(t, 24, x); b += len(x)
        x = b"\x14\3\3\0\1\1" + data(53) + data(up)
        out(t + .003, 24, x); a += len(x)
        t += far()
        for i in range(down):
            x = data(120 if down == 2 else 1380)
            back(t + i * .012, 24, x); b += len(x)
            if i % 2 or i == down - 1:
                out(t + i * .012 + .0003, 16)
        t += down * .012 + .05
        out(t, 17); a += 1
        t += far(); back(t, 17); b += 1
        out(t + .0003, 16)
    c.write(path)


NAMES = {"harrowmere shipping, 1 navigation network.pcap": navigation, "harrowmere shipping, 2 satellite link.pcap": link}

if __name__ == "__main__":
    here = Path(__file__).parent / "captures"
    for n, f in NAMES.items():
        f(here / n)
    print("alert at", (ZERO + timedelta(seconds=alert())).time(), "side", side(alert()), "end", side(END), "heading", 90 + math.degrees(math.asin(SIDE / SPEED)))
