"""A practice program with SIMULATED data. Reads AIS lines. Only Python, nothing to install, no network.

python3 "vannick bay, read ais.py" line '!AIVDM,...'                    one line: every field that we use
python3 "vannick bay, read ais.py" ships FILE.pcap STATIONS.csv         each ship: messages, first and last time, station, distance from that station to the place that the message names
python3 "vannick bay, read ais.py" compare FEED.pcap OWN.pcap STATIONS.csv      each ship of the feed: did our own receivers hear it?
It reads only the training form: the checksum of each message is wrong on purpose, and each ship number begins with 200, which the ITU has not given to any country.
Fields: https://gpsd.gitlab.io/gpsd/AIVDM.html
"""
import csv
import math
import re
import struct
import sys
from datetime import datetime, timezone
from pathlib import Path

RANGE = 40              # nautical miles that our own receivers normally hear. A value of this exercise: measure your own
WAIT = 600              # seconds without one message in our own receivers
clock = lambda t: datetime.fromtimestamp(t, timezone.utc).strftime("%H:%M:%S")


TRAINING = "TRAINING FORM: wrong checksums on purpose, and no real ship numbers.\nA real receiver would refuse these messages."


def training(line, check):
    """The one wrong checksum that this exercise uses. The program does not read real messages."""
    x = 0
    for c in line:
        x ^= c
    if (x + 1) % 256 != int(check, 16):
        sys.exit("This program reads only messages in the training form of this exercise.")


def bits(text):
    return "".join(f"{(ord(c) - 48 - (8 if ord(c) > 88 else 0)):06b}" for c in text)


def decode(text):
    b = bits(text)
    u = lambda a, n: int(b[a:a + n], 2)
    s = lambda a, n: u(a, n) - (1 << n) * (u(a, n) >> n - 1)
    d = {"message type": u(0, 6), "ship number": u(8, 30)}
    if not str(d["ship number"]).startswith("200"):
        sys.exit("This program reads only the ship numbers of this exercise. They begin with 200.")
    if d["message type"] == 1:
        d |= {"speed, knots": u(50, 10) / 10, "longitude": round(s(61, 28) / 6e5, 4), "latitude": round(s(89, 27) / 6e5, 4), "course": u(116, 12) / 10}
    if d["message type"] == 5:
        d |= {"name": "".join(chr(v + 64 if v < 32 else v) for v in (u(112 + 6 * i, 6) for i in range(20))).split("@")[0].strip(), "length, metres": u(240, 9) + u(249, 9)}
    return d


def read(path):
    """time of the TAG block, station, fields. A line that is not in the training form stops the program."""
    b, i, parts = Path(path).read_bytes(), 24, {}
    while i < len(b):
        n = struct.unpack("<I", b[i + 8:i + 12])[0]
        for tag, line, check in re.findall(rb"\\([^\\]+)\\!([^*\r\n]+)\*([0-9A-F]{2})", b[i + 16:i + 16 + n]):
            training(line, check)
            tag = dict(p.split(":", 1) for p in tag.decode().split("*")[0].split(","))
            p = line.decode().split(",")
            key = (tag["s"], p[3])
            parts[key] = (parts.get(key, "") if p[2] != "1" else "") + p[5]
            if p[1] == p[2]:
                yield int(tag["c"]), tag["s"], decode(parts.pop(key))
        i += 16 + n


def stations(path):
    return {r["station"]: (float(r["latitude"]), float(r["longitude"])) for r in csv.DictReader(open(path, encoding="utf-8"))}


def miles(a, b):
    return math.hypot((a[0] - b[0]) * 60, (a[1] - b[1]) * 60 * math.cos(math.radians((a[0] + b[0]) / 2)))


def table(path):
    out = {}
    for t, s, d in read(path):
        r = out.setdefault(d["ship number"], {"n": 0, "first": t, "at": {}, "name": "", "stations": set()})
        r["last"] = t
        r["stations"].add(s)
        if "latitude" in d:
            r["n"] += 1
            r["at"][t] = (d["latitude"], d["longitude"])
        else:
            r["name"] = f"{d['name']}, {d['length, metres']} m"
    return out


def ships(path, places):
    st = stations(places)
    print("ship        messages  first     last      station   miles to the named place  name")
    for m, r in sorted(table(path).items()):
        for s in sorted(r["stations"]):
            print(f"{m}  {r['n']:7d}   {clock(r['first'])}  {clock(r['last'])}  {s:8s}  {miles(st[s], r['at'][max(r['at'])]):12.0f}             {r['name']}")


def compare(feed, own, places):
    st, a, b = stations(places), table(feed), table(own)
    mine = sorted({s for r in b.values() for s in r["stations"]})
    print("ship        in the feed     miles from our nearest receiver   heard by us   result")
    for m, r in sorted(a.items()):
        d = min(miles(st[s], r["at"][max(r["at"])]) for s in mine)
        n = b[m]["n"] if m in b else 0
        late = r["last"] - r["first"] >= WAIT
        print(f"{m}  {clock(r['first'])}  {d:16.0f}                    {n:8d}      " + ("heard" if n else "too far away for us" if d > RANGE else "NOT HEARD for " + str((r["last"] - r["first"]) // 60) + " minutes" + ("  ALERT" if late else "")))


if __name__ == "__main__":
    print(TRAINING)
    if sys.argv[1] == "line":
        text, _, check = sys.argv[2].strip().lstrip("!").partition("*")
        training(text.encode(), check[:2] or "0")
        p = text.split(",")
        for k, v in decode(p[5]).items():
            print(f"{k:15s} {v}")
    else:
        {"ships": ships, "compare": compare}[sys.argv[1]](*sys.argv[2:])
