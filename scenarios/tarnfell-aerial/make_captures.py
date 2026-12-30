"""The two captures of the simulated company Tarnfell Aerial Survey. Nothing here is real, and nothing is sent.

Capture 1, field network: MAVLink 2 in UDP datagrams, seen at the radio gateway of the field station.
Capture 2, Wi-Fi of the field station: the management frames and the key exchange frames of IEEE 802.11, seen by a wireless sensor.
IP addresses are 192.0.2.x (RFC 5737), and hardware addresses are locally administered.

The behavior of the drone is not invented: the same messages were sent to ArduCopter 4.7.3 in the ArduPilot simulator, and FLIGHT is its path.
"""
from __future__ import annotations

import hashlib
import hmac
import math
import random
import struct
from datetime import datetime, timezone
from pathlib import Path

ZERO = datetime(2026, 12, 16, 10, 0, 0, tzinfo=timezone.utc)     # the message that changes the parameter
START, END = -60, 150                                           # capture 1: 09:59:00 to 10:02:30
READ, CLIMB, SET, PUSH, LOST = -29.0, -10.0, .04, 2.0, 5.02      # seconds: the question, the height stick, the change, the height stick again, "GCS Failsafe"
LAPTOP, GATEWAY, UNKNOWN = "192.0.2.10", "192.0.2.20", "192.0.2.77"
MAC = {LAPTOP: "02:00:c0:00:02:0a", GATEWAY: "02:00:c0:00:02:14", UNKNOWN: "02:5e:10:77:31:c4"}
AP, SSID = "02:00:c0:00:02:01", "TARNFELL-FIELD"
PORT = {LAPTOP: 50412, UNKNOWN: 41877}
LAT, LON, GROUND, MAST = 53.0, -6.4, 310.0, 300.0                # the launch point; metres above the sea; metres from the launch point to the mast
NAME, OURS, FALSE = b"MAV_GCS_SYSID", 255, 99
# seconds after "GCS Failsafe", metres above the launch point, metres from the launch point: the turning points of the path in the simulator
FLIGHT = [(1.4, 32.45, 300.0), (7.4, 45.6, 300.0), (13.4, 59.5, 300.0), (15.4, 60.0, 297.3), (17.4, 60.0, 286.5), (19.4, 60.0, 268.9), (43.6, 60.0, 30.2), (45.6, 60.0, 11.6),
          (47.6, 60.0, 0.9), (50.0, 60.0, 0.0), (55.4, 60.0, 0.0), (57.6, 57.3, 0.0), (87.7, 12.3, 0.0), (89.7, 10.2, 0.0), (109.9, 0.2, 0.0), (110.3, 0.0, 0.0)]
STOP = 112.0                                                    # seconds after "GCS Failsafe": the motors stop

raw = lambda a: bytes.fromhex(a.replace(":", ""))
ip4 = lambda a: bytes(map(int, a.split(".")))


def total(b: bytes) -> int:
    n = sum(struct.unpack(f">{(len(b) + 1) // 2}H", b + b"\0" * (len(b) % 2)))
    while n >> 16:
        n = (n & 0xFFFF) + (n >> 16)
    return ~n & 0xFFFF


def write(path: Path, kind: int, rows: list) -> None:
    zero = int(ZERO.timestamp()) * 1_000_000
    with path.open("wb") as f:
        f.write(struct.pack("<IHHiIII", 0xA1B2C3D4, 2, 4, 0, 0, 65535, kind))
        for t, frame in sorted(rows, key=lambda r: r[0]):
            at = zero + round(t * 1_000_000)
            f.write(struct.pack("<IIII", at // 1_000_000, at % 1_000_000, len(frame), len(frame)) + frame)


# message: number, CRC extra, form of the fields in the order of the wire
HEARTBEAT, REQUEST, VALUE, PARAM_SET, GPS, POSITION, CHANNELS, OVERRIDE, RADIO, TEXT = (
    (0, 50, "<IBBBBB"), (20, 214, "<hBB16s"), (22, 220, "<fHH16sB"), (23, 168, "<fBB16sB"), (24, 24, "<QiiiHHHHBB"), (33, 104, "<IiiiihhhH"),
    (65, 118, "<I18HBB"), (70, 124, "<8HBB"), (109, 185, "<HHBBBBB"), (253, 83, "<B50s"))


def crc(b: bytes) -> int:
    c = 0xFFFF
    for x in b:
        x = (x ^ c) & 0xFF
        x = (x ^ x << 4) & 0xFF
        c = (c >> 8) ^ (x << 8) ^ (x << 3) ^ (x >> 4)
    return c


class Sender:
    """One MAVLink system. Each one counts its own messages from 0 to 255."""
    def __init__(self, system: int, component: int, first: int):
        self.system, self.component, self.n = system, component, first

    def __call__(self, message: tuple, *fields) -> bytes:
        number, extra, form = message
        data = struct.pack(form, *fields).rstrip(b"\0") or b"\0"       # MAVLink 2 does not send the zeros at the end
        head = struct.pack("<BBBBBB", len(data), 0, 0, self.n, self.system, self.component) + number.to_bytes(3, "little")
        self.n = (self.n + 1) % 256
        return b"\xfd" + head + data + struct.pack("<H", crc(head + data + bytes([extra])))


def place(t: float) -> tuple[float, float]:
    """Metres above the launch point, and metres from it."""
    if t < CLIMB:
        return 30.0, MAST
    if t < LOST:
        return 30 + 2.45 * (1 - math.exp(-(t - CLIMB) / 2)), MAST
    t -= LOST
    a = (0.0, 32.45, MAST)
    for b in FLIGHT:
        if t < b[0]:
            k = (t - a[0]) / (b[0] - a[0])
            return a[1] + k * (b[1] - a[1]), a[2] + k * (b[2] - a[2])
        a = b
    return 0.0, 0.0


def stick(t: float) -> int:
    return 1700 if CLIMB <= t < CLIMB + 4 or PUSH <= t < PUSH + 9 else 1500


def field(path: Path) -> None:
    r, rows, ident = random.Random(868), [], {}

    def udp(t, a, b, data):
        ident[a] = i = ident.get(a, r.randrange(9000)) + 1
        pa, pb = PORT.get(a, 14550), PORT.get(b, 14550)
        n = 8 + len(data)
        check = total(ip4(a) + ip4(b) + struct.pack(">BBH", 0, 17, n) + struct.pack(">HHHH", pa, pb, n, 0) + data) or 0xFFFF
        head = struct.pack(">BBHHHBBH", 0x45, 0, 20 + n, i & 0xFFFF, 0x4000, 64, 17, 0) + ip4(a) + ip4(b)
        head = head[:10] + struct.pack(">H", total(head)) + head[12:]
        rows.append((t, raw(MAC[b]) + raw(MAC[a]) + b"\x08\x00" + head + struct.pack(">HHHH", pa, pb, n, check) + data))

    def arp(t, a, b):
        ask = lambda op, x, y, to: raw(to) + raw(MAC[x]) + b"\x08\x06" + struct.pack(">HHBBH", 1, 0x800, 6, 4, op) + raw(MAC[x]) + ip4(x) + (raw(MAC[y]) if op == 2 else b"\0" * 6) + ip4(y)
        rows.append((t, ask(1, a, b, "ff:ff:ff:ff:ff:ff") + b"\0" * 18))
        rows.append((t + .0004, ask(2, b, a, MAC[a]) + b"\0" * 18))

    drone, radio, laptop, unknown = Sender(1, 1, 37), Sender(51, 68, 211), Sender(OURS, 190, 102), Sender(OURS, 190, 0)
    jobs, late = [], lambda: r.uniform(0, .004)
    boot = lambda t: round((t + 1140) * 1000)                            # the drone was switched on at 09:41
    every = lambda first, step, make, end=END: jobs.extend((first + START + i * step, make) for i in range(int((end - START) / step)))

    def beat(t):
        mode, base, state = (5, 217, 4) if t < LOST else (6, 217, 5) if t < LOST + STOP else (6, 81, 5)
        return drone(HEARTBEAT, mode, 2, 3, base, state, 3)

    def position(t):
        (h, d), (h2, d2) = place(t), place(t + .25)
        speed = lambda a, b: round((b - a) * 400)
        return drone(POSITION, boot(t), round((LAT + d / 111320) * 1e7), round(LON * 1e7), round((GROUND + h) * 1000), round(h * 1000), speed(d, d2), 0, -speed(h, h2), 100)

    def gps(t):
        h, d = place(t)
        return drone(GPS, round((ZERO.timestamp() + t) * 1e6), round((LAT + (d + r.gauss(0, .3)) / 111320) * 1e7), round((LON + r.gauss(0, .3) / 67000) * 1e7), round((GROUND + h + r.gauss(0, .5)) * 1000),
                     r.randint(68, 74), r.randint(110, 118), round(abs(d - place(t + .5)[1]) * 200), 0, 3, 14)

    channels = lambda t: drone(CHANNELS, boot(t), 1500, 1500, stick(t - .1) if t < SET + .1 else 1500, 1500, *[0] * 14, 0, 255)
    def strength(t):
        h, d = place(t)
        near = round(1.9 * 20 * math.log10(math.hypot(30, MAST) / max(10, math.hypot(h, d)))) if d < MAST else 0      # free space; the radio counts 1.9 steps for each dB
        return radio(RADIO, 3, 0, r.randint(117, 121) + near, r.randint(111, 115) + near, 100, r.randint(44, 47), r.randint(42, 45))

    text = lambda s, x: lambda t: drone(TEXT, s, x)
    out = [*((.55, 1, beat), (.05, .25, position), (.15, .5, gps), (.30, .5, channels), (.70, 1, strength))]
    for x in out:
        every(*x)
    answer = lambda v: lambda t: drone(VALUE, v, 1369, 65535, NAME, 4)
    jobs += [(READ + .071, answer(float(OURS))), (SET + .066, answer(float(FALSE))), (LOST, text(4, b"GCS Failsafe")), (LOST + STOP, text(6, b"Disarming motors"))]
    for t, make in sorted(((t + late(), make) for t, make in jobs), key=lambda j: j[0]):      # one drone message goes to each address that sent a message before
        data = make(t)
        udp(t, GATEWAY, LAPTOP, data)
        if t > READ:
            udp(t + .0002, GATEWAY, UNKNOWN, data)
    mine = [(START + .20 + i, lambda t: laptop(HEARTBEAT, 0, 6, 8, 0, 4, 3)) for i in range(END - START)] + [(START + .11 + i * .2, lambda t: laptop(OVERRIDE, 1500, 1500, stick(t), 1500, 0, 0, 0, 0, 1, 1)) for i in range((END - START) * 5)]
    for t, make in sorted(((t + late(), make) for t, make in mine), key=lambda j: j[0]):
        udp(t, LAPTOP, GATEWAY, make(t))
    for t in (START + 7, START + 67, START + 127):
        arp(t + .012, LAPTOP, GATEWAY)
    arp(READ - .003, UNKNOWN, GATEWAY)
    udp(READ, UNKNOWN, GATEWAY, unknown(REQUEST, -1, 1, 1, NAME))
    udp(SET, UNKNOWN, GATEWAY, unknown(PARAM_SET, float(FALSE), 1, 1, NAME, 4))
    write(path, 1, rows)


def wifi(path: Path) -> None:
    r, rows = random.Random(80211), []
    noise = lambda n: bytes(r.getrandbits(8) for _ in range(n))
    clock = lambda h, m, s: (h - 10) * 3600 + m * 60 + s
    first, last, cut, join, leave = clock(9, 11, 0), clock(10, 4, 0), clock(9, 12, 4), clock(9, 31, 40.1), clock(10, 3, 10)
    pmk = noise(32)                                                       # a random key. It belongs to no password
    count = {AP: 812, MAC[LAPTOP]: 377, MAC[UNKNOWN]: 5, "false": 0}
    level = {AP: -42, MAC[LAPTOP]: -38, MAC[UNKNOWN]: -71, "false": -71}     # dBm at the sensor
    ie = lambda k, b: bytes((k, len(b))) + b
    RSN = ie(48, bytes.fromhex("0100000fac040100000fac040100000fac020000"))    # CCMP and a shared password. Protected management frames are not used
    BASE = ie(0, SSID.encode()) + ie(1, bytes.fromhex("82848b960c121824"))

    def frame(t, kind, to, by, body, who=None, bss=AP):
        who = who or by
        count[who] = (count[who] + 1) % 4096
        tap = struct.pack("<BBHIBBHHb", 0, 0, 15, 0x2E, 0, 2 if kind[0] != 0x88 else 12, 2437, 0xA0, level[who] + r.randint(-1, 1))
        rows.append((t, tap + bytes(kind) + struct.pack("<H", 314) + raw(to) + raw(by) + raw(bss) + struct.pack("<H", count[who] << 4) + body))

    def beacon(t):
        frame(t, (0x80, 0), "ff:ff:ff:ff:ff:ff", AP, struct.pack("<QHH", round((t + 90000) * 1e6), 100, 0x0011) + BASE + ie(3, b"\6") + ie(5, b"\0\1\0\0") + RSN)
        count[AP] = (count[AP] + 9) % 4096                                 # nine more beacons each second that the sensor does not keep

    def exchange(t, station):
        """Open authentication, association, and the four messages of the key exchange. The check values are correct for one key."""
        frame(t, (0xB0, 0), AP, station, struct.pack("<HHH", 0, 1, 0))
        frame(t + .002, (0xB0, 0), station, AP, struct.pack("<HHH", 0, 2, 0))
        frame(t + .004, (0, 0), AP, station, struct.pack("<HH", 0x0011, 10) + BASE + RSN)
        frame(t + .007, (0x10, 0), station, AP, struct.pack("<HHH", 0x0011, 0, 0xC001) + BASE[2 + len(SSID):])
        one, two = noise(32), noise(32)
        pair = lambda a, b: min(a, b) + max(a, b)
        seed = b"Pairwise key expansion\0" + pair(raw(AP), raw(station)) + pair(one, two)
        check = hmac.new(pmk, seed + b"\0", hashlib.sha1).digest()[:16]
        for i, (info, nonce, data, down) in enumerate(((0x008A, one, b"", 1), (0x010A, two, RSN, 0), (0x13CA, one, noise(56), 1), (0x030A, bytes(32), b"", 0))):
            head = struct.pack(">BHHQ", 2, info, 16 if down else 0, 1 + i // 2) + nonce + bytes(32)
            key = lambda mic: b"\2\3" + struct.pack(">H", 95 + len(data)) + head + mic + struct.pack(">H", len(data)) + data
            body = key(hmac.new(check, key(bytes(16)), hashlib.sha1).digest()[:16] if i else bytes(16))
            to, by = (station, AP) if down else (AP, station)
            frame(t + .012 + i * .006, (0x88, 2 if down else 1), to if down else AP, AP if down else station, b"\0\0" + b"\xaa\xaa\3\0\0\0\x88\x8e" + body)

    for i in range(last - first):
        jobs = first + i + .05
        beacon(jobs)
        for t, station in ((cut + 2.9, MAC[LAPTOP]), (join, MAC[UNKNOWN])):
            if jobs <= t < jobs + 1:
                exchange(t, station)
        if first + i == cut or first + i == cut + 1:
            for k in range(32):
                frame(first + i + .1 + k * .028, (0xC0, 0), MAC[LAPTOP], AP, struct.pack("<H", 7), "false")
        if first + i == leave:
            frame(leave + .4, (0xA0, 0), AP, MAC[UNKNOWN], struct.pack("<H", 8))
    write(path, 127, rows)


NAMES = {"tarnfell aerial, 1 field network.pcap": field, "tarnfell aerial, 2 field wi-fi.pcap": wifi}

if __name__ == "__main__":
    here = Path(__file__).parent / "captures"
    for n, f in NAMES.items():
        f(here / n)
