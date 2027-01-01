"""A practice program with SIMULATED data. Reads the captures of Brackenholm Shipping. Only Python, nothing to install, no network.

python3 "brackenholm shipping, read signals.py" strength FILE.pcap      one line for five minutes, and a drawing (SVG) beside the capture
python3 "brackenholm shipping, read signals.py" ships FILE.pcap         where the radar puts each ship on our chart, against the place that the ship reports by AIS
The word ships reads only the training form: the checksum of each AIS and radar line is wrong on purpose, and each ship number begins with 200, which the ITU has not given to any country.
"""
import math
import re
import struct
import sys
from datetime import datetime, timezone
from pathlib import Path


def packets(path):
    b = Path(path).read_bytes()
    i = 24
    while i < len(b):
        s, u, n, _ = struct.unpack("<IIII", b[i:i + 16])
        yield s + u / 1e6, b[i + 16:i + 16 + n]
        i += 16 + n


TRAINING = "TRAINING FORM: wrong checksums on purpose, and no real ship numbers.\nA real receiver would refuse these messages."


def sentences(path, training=False):
    """time, sender address, sentence without the checksum. Navigation network: a sentence with a wrong checksum is left out.
    Radar and AIS, training=True: only the one wrong checksum of this exercise. Any other line stops the program."""
    for t, f in packets(path):
        for mark, body, check in re.findall(rb"([$!])([^*\r\n\\]+)\*([0-9A-F]{2})", f[42:]):
            n = 0
            for c in body:
                n ^= c
            if training and (n + 1) % 256 != int(check, 16):
                sys.exit("This program reads AIS and radar lines only in the training form of this exercise.")
            if training or n == int(check, 16):
                yield t, ".".join(map(str, f[26:30])), mark.decode() + body.decode()


clock = lambda t: datetime.fromtimestamp(t, timezone.utc).strftime("%H:%M:%S")


def strength(path):
    rows = {}
    for t, a, s in sentences(path):
        p = s.split(",")
        if p[0].endswith("GSV") and a.endswith(".11"):
            for k in range(4, len(p) - 3, 4):
                rows.setdefault(int(t), {})[int(p[k])] = (int(p[k + 1]), int(p[k + 3]))
    sats = sorted(next(iter(rows.values())), key=lambda n: rows[min(rows)][n][0])
    print("RECEIVER 1, strength of each satellite in dB-Hz. First line: height above the horizon in degrees")
    print("UTC       " + "".join(f"  G{n:02d}" for n in sats) + "   difference")
    print("height    " + "".join(f"{rows[min(rows)][n][0]:5d}" for n in sats))
    for t in sorted(rows):
        v = [rows[t][n][1] for n in sats]
        if t % 300 == 0 or t == ts_end(rows) or abs(t - T(rows, sats)) <= 10:
            print(clock(t), " " + "".join(f"{x:5d}" for x in v) + f"{max(v) - min(v):8d}")
    draw(path, rows, sats)


ts_end = max


def T(rows, sats):
    """The first second with a difference of 4 or less."""
    return next((t for t in sorted(rows) if max(v[1] for v in rows[t].values()) - min(v[1] for v in rows[t].values()) <= 4), 0)


def draw(path, rows, sats):
    w, h, ts = 1200, 620, sorted(rows)
    x = lambda t: 80 + (t - ts[0]) / (ts[-1] - ts[0]) * (w - 200)
    y = lambda v: 560 - (v - 30) / 22 * 480
    color = ["#4e79a7", "#f28e2b", "#e15759", "#76b7b2", "#59a14f", "#edc948", "#b07aa1", "#ff9da7", "#9c755f"]
    o = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" font-family="sans-serif" font-size="16"><rect width="{w}" height="{h}" fill="white"/>',
         '<text x="80" y="36" font-size="20">Receiver 1: strength of each satellite, dB-Hz. SIMULATED DATA</text>']
    for v in range(30, 53, 5):
        o.append(f'<line x1="80" x2="{w - 120}" y1="{y(v):.0f}" y2="{y(v):.0f}" stroke="#ddd"/><text x="44" y="{y(v) + 5:.0f}">{v}</text>')
    for t in ts:
        if t % 300 == 0:
            o.append(f'<text x="{x(t) - 20:.0f}" y="590">{clock(t)[:5]}</text>')
    order = sorted(sats, key=lambda n: -rows[ts[0]][n][1])       # the names stand to the right, the strongest one at the start is the first
    for n, c in zip(sats, color):
        o.append(f'<polyline fill="none" stroke="{c}" stroke-width="2" points="{" ".join(f"{x(t):.1f},{y(rows[t][n][1]):.1f}" for t in ts)}"/>')
        o.append(f'<text x="{w - 112}" y="{260 + 20 * order.index(n)}" fill="{c}" font-size="13">G{n:02d}</text>')
    out = Path(path).with_name("brackenholm shipping, strength.svg")
    out.write_text("\n".join(o + ["</svg>"]))
    print("drawing:", out.name)


def report(text):
    """AIS message 1: number, latitude, longitude."""
    b = "".join(f"{(ord(c) - 48 - (8 if ord(c) > 88 else 0)):06b}" for c in text)
    signed = lambda a, n: (lambda v: v - (1 << n) if v >> n - 1 else v)(int(b[a:a + n], 2))
    if not str(int(b[8:38], 2)).startswith("200"):
        sys.exit("This program reads only the ship numbers of this exercise. They begin with 200.")
    return int(b[8:38], 2), signed(89, 27) / 6e5, signed(61, 28) / 6e5


def ships(path):
    print(TRAINING)
    own, seen, pairs = None, {}, {}
    print("UTC       ship       radar place against AIS place, our chart")
    for t, a, s in sentences(path, training=True):
        p = s.split(",")
        if p[0] == "!AIVDO":
            own = report(p[5])
        elif p[0] == "!AIVDM":
            m = report(p[5])
            seen[m[0]] = m
        elif p[0] == "$RATTM" and own:
            r, d = float(p[2]) * 1852, math.radians(float(p[3]))
            la = own[1] + r * math.cos(d) / 111200
            lo = own[2] + r * math.sin(d) / (111320 * math.cos(math.radians(own[1])))
            near = min(seen.values(), key=lambda m: math.hypot(m[1] - la, m[2] - lo))
            north, east = (la - near[1]) * 111200, (lo - near[2]) * 111320 * math.cos(math.radians(la))
            if int(t) % 300 == 0 or int(t) % 3600 == 2280:
                print(clock(t), f" {near[0]}  {abs(north):5.0f} m {'north' if north > 0 else 'south'}, {abs(east):4.0f} m {'east' if east > 0 else 'west'}")


if __name__ == "__main__":
    {"strength": strength, "ships": ships}[sys.argv[1]](sys.argv[2])
