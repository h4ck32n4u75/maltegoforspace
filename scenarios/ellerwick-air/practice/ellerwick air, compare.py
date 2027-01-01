"""A practice program with SIMULATED data. Compares what each aircraft says with what the radar measures. Only Python, nothing to install, no network.

python3 "ellerwick air, compare.py" ADSB.pcap RADAR.pcap          one line for each aircraft, and a map (SVG) beside the first file
The place of the radar is a setting of this exercise: latitude 41, longitude -35. The earth is flat here, which is good enough for 200 nautical miles and a difference of 90.
"""
import math
import struct
import sys
from pathlib import Path

LAT, LON, LIMIT, TIMES = 41.0, -35.0, 5.0, 3          # radar; the alert: 5 nautical miles in 3 reports one after the other
S21 = {1: 2, 6: 6, 11: 3, 12: 3, 21: 2, 26: 4, 29: 6}       # fixed lengths of the items that this exercise uses. 2 and 17 have extension bits
S48 = {1: 2, 2: 3, 4: 4, 6: 2, 8: 3, 9: 6}
clock = lambda s: f"{int(s) // 3600:02d}:{int(s) % 3600 // 60:02d}:{int(s) % 60:02d}"


def records(path, category, sizes):
    b, i, number = Path(path).read_bytes(), 24, 0
    while i < len(b):
        n = struct.unpack("<I", b[i + 8:i + 12])[0]
        d, number = b[i + 58:i + 16 + n], number + 1
        i += 16 + n
        if d[0] != category:
            continue
        p, items = 3, []
        while True:
            items += [(p - 3) * 7 + k + 1 for k in range(7) if d[p] & 0x80 >> k]
            p += 1
            if not d[p - 1] & 1:
                break
        out = {"packet": number}
        for k in items:
            size = sizes.get(k) or next(j + 1 for j in range(9) if not d[p + j] & 1)
            out[k] = d[p:p + size]
            p += size
        yield out


num = lambda x: int.from_bytes(x, "big")
sign = lambda x: num(x) - (1 << 24) * (x[0] >> 7)
call = lambda x: "".join(chr(v + 64 if 0 < v < 27 else v) for v in (num(x) >> 42 - 6 * k & 63 for k in range(8))).strip()


def main(said, seen):
    a, r = {}, {}
    for d in records(said, 21, S21):
        lat, lon = sign(d[6][:3]) * 180 / 2 ** 23, sign(d[6][3:]) * 180 / 2 ** 23
        a.setdefault(num(d[11]), []).append((num(d[12]) / 128, (lon - LON) * 60 * math.cos(math.radians(LAT)), (lat - LAT) * 60, num(d[26][:2]) / 2 ** 14 * 3600, call(d[29]), d["packet"]))
    for d in records(seen, 48, S48):
        far, turn, high = num(d[4][:2]) / 256, math.radians(num(d[4][2:]) / 65536 * 360), num(d[6]) / 4 * 100 / 6076.1
        flat = math.sqrt(max(far ** 2 - high ** 2, 0))
        r.setdefault(num(d[8]), []).append((num(d[2]) / 128, flat * math.sin(turn), flat * math.cos(turn), d["packet"]))
    print("address  call sign   largest difference   first alert   last alert   fastest step between two reports")
    for k in sorted(a):
        run, first, last, most = 0, None, None, 0
        for t, e, n, *_ in a[k]:
            u = min(r[k], key=lambda x: abs(x[0] - t))
            gap = math.hypot(e - u[1], n - u[2])
            most, run = max(most, gap), run + 1 if gap > LIMIT else 0
            if run >= TIMES:
                first, last = first or t, t
        fast = max(math.hypot(y[1] - x[1], y[2] - x[2]) / (y[0] - x[0]) * 3600 for x, y in zip(a[k], a[k][1:]))
        print(f"{k:06X}   {a[k][0][4]:9s} {most:10.1f} nautical miles   {clock(first) if first else '-':10s}   {clock(last) if last else '-':10s}  {fast:9.0f} knots")
    draw(said, a, r)


def draw(said, a, r):
    x, y = lambda e: 440 + e * 1.9, lambda n: 440 - n * 1.9
    o = ['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 920 840" font-family="sans-serif" font-size="12"><rect width="920" height="840" fill="white"/>',
         '<text x="20" y="26" font-size="16">Blue: the radar. Red: what the aircraft says. SIMULATED DATA</text>', f'<path d="M{x(0) - 6},{y(0)}h12M{x(0)},{y(0) - 6}v12" stroke="black"/><text x="{x(0) + 8}" y="{y(0) + 4}">radar</text>']
    for q in (50, 100, 150):
        o.append(f'<circle cx="{x(0)}" cy="{y(0)}" r="{q * 1.9}" fill="none" stroke="#ddd"/><text x="{x(0) + 4}" y="{y(q) + 12:.0f}" fill="#999">{q}</text>')
    for k in a:
        o += [f'<circle cx="{x(e):.1f}" cy="{y(n):.1f}" r="2.6" fill="#e15759"/>' for _, e, n, *_ in a[k]]
        o += [f'<circle cx="{x(e):.1f}" cy="{y(n):.1f}" r="1.3" fill="#1f4e9c"/>' for _, e, n, _ in r[k]]
        o.append(f'<text x="{x(r[k][-1][1]) + 6:.0f}" y="{y(r[k][-1][2]) - 5:.0f}">{a[k][0][4]}</text>')
    out = Path(said).with_name("ellerwick air, map.svg")
    out.write_text("\n".join(o + ["</svg>"]))
    print("map:", out.name)


if __name__ == "__main__":
    main(*sys.argv[1:3])
