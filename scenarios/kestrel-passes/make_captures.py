"""The two station captures of Kestrel Orbital for the exercise about passes. SIMULATED: no fact here is real.
192.0.2.20, the radio equipment of the ground station, sends telemetry (APID 1) and station status (APID 2) to mission control, 192.0.2.10, over UDP port 10025.

    make_captures.py [OUTPUT-FOLDER]

The satellite position is calculated from the training orbit of KESTREL-1 (mfs/training.py). The signal level follows the distance
(free space loss), the frequency offset follows the speed toward the station. The other values are invented.
"""
import datetime as dt
import math
import struct
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1]))
from mfs import rpo, sky, training

UTC = dt.timezone.utc
LAT, LNG, ALT = 40.0, -118.0, 1200.0          # the station, from the platform description. The altitude is an assumption
GHZ, EIRP, GAIN, FLOOR = 2.25, 30.0, 35.0, -117.0      # S-band, 1 watt, station antenna gain in dB, noise floor in dBm: invented, plausible
LOCK = 5.0                                    # degrees: the station holds telemetry lock above this
SAT = rpo._satellite("KESTREL-1", training.SATELLITES[0][2])
START = dt.datetime(2026, 12, 24, tzinfo=UTC)
CONTROL, STATION, PORT = training.CONTROL, training.STATION, training.PORT


def look(t):
    """Elevation in degrees and distance in km."""
    el, _ = sky._elevation(SAT, "KESTREL-1", t, LAT, LNG, ALT)
    _, r, _ = SAT.sgp4(*rpo._jd(t))
    big, small, a = math.hypot(*r), 6370.0 + ALT / 1000, math.radians(el)
    return el, -small * math.sin(a) + math.sqrt(big ** 2 - (small * math.cos(a)) ** 2)


def packet(apid, number, text):
    b = text.encode("ascii")
    return struct.pack(">HHH", apid, 3 << 14 | number & 0x3FFF, len(b) - 1) + b


def rows(a, b):
    out, t, n = [], a, 0
    while t <= b:
        el, km = look(t)
        rate = (look(t + dt.timedelta(seconds=1))[1] - look(t - dt.timedelta(seconds=1))[1]) / 2
        up = el >= 0
        lock = el >= LOCK
        if up or t.second == 0:
            level = EIRP + GAIN - (92.45 + 20 * math.log10(km) + 20 * math.log10(GHZ)) if lock else FLOOR
            text = (f"SIMULATED STATION STATUS. ANTENNA: {'TRACKING' if up else 'PARKED'}. ELEVATION: {f'{el:02.0f}' if up else 'NONE'}. "
                    f"SIGNAL: {level:.0f} DBM. OFFSET: {f'{-rate / 299792.458 * GHZ * 1e6:+.0f} KHZ' if lock else 'NONE'}. LOCK: {'YES' if lock else 'NO'}.")
            out.append((t, packet(2, n, text)))
            n += 1
        if lock:
            count = int((t - START).total_seconds()) // 10
            out.append((t, packet(1, count, "SIMULATED TELEMETRY. MODE: NORMAL. BATTERY: 96 PERCENT. RESTARTS: 0000. COMMANDS ACCEPTED: 0031. REJECTED: 0000.")))
        t += dt.timedelta(seconds=10)
    return out


def total(b):
    n = sum(struct.unpack(f">{(len(b) + 1) // 2}H", b + b"\0" * (len(b) % 2)))
    while n >> 16:
        n = (n & 0xFFFF) + (n >> 16)
    return ~n & 0xFFFF or 0xFFFF


def write(path, data):
    ip4 = lambda a: bytes(int(x) for x in a.split("."))
    a, b = ip4(STATION), ip4(CONTROL)
    out = [struct.pack("<IHHiIII", 0xA1B2C3D4, 2, 4, 0, 0, 65535, 1)]
    for i, (t, p) in enumerate(data):
        udp = struct.pack(">HHHH", PORT, PORT, 8 + len(p), 0) + p
        udp = udp[:6] + struct.pack(">H", total(a + b + struct.pack(">BBH", 0, 17, len(udp)) + udp)) + p
        ip = struct.pack(">BBHHHBBH", 0x45, 0, 20 + len(udp), i + 1, 0, 64, 17, 0) + a + b
        f = bytes.fromhex("020000000010" "020000000020" "0800") + ip[:10] + struct.pack(">H", total(ip)) + ip[12:] + udp
        out.append(struct.pack("<IIII", int(t.timestamp()), 0, len(f), len(f)) + f)
    path.write_bytes(b"".join(out))


if __name__ == "__main__":
    to = Path(sys.argv[1]) if len(sys.argv) > 1 else HERE / "captures"
    day = lambda d, h, m: dt.datetime(2026, 12, d, h, m, tzinfo=UTC)
    write(to / "kestrel orbital, station telemetry 1.pcap", rows(day(24, 15, 0), day(24, 23, 30)))
    write(to / "kestrel orbital, station telemetry 2.pcap", rows(day(24, 23, 30), day(25, 2, 5)))
