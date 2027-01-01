#!/usr/bin/env python3
"""Reads the Remote ID messages in a Wi-Fi capture (radiotap, classic pcap) and prints one line for each.

For the exercise of Corrievale Drone Inspection, a hypothetical company for training. Plain Python. It only reads a file.
Use: python3 read-remote-id.py FILE.pcap
Only Wi-Fi beacons are read (vendor element FA:0B:BC, type 13, and type 255 of the practice files). Bluetooth is not read.
"""
import struct, sys, time


def main(path):
    raw = open(path, "rb").read()
    if raw[:4] != b"\xd4\xc3\xb2\xa1" or struct.unpack("<I", raw[20:24])[0] != 127:
        sys.exit("This program reads a classic pcap file with radiotap headers only.")
    print("packet  time (UTC)   transmitter address  signal  serial number         latitude     longitude     altitude")
    at, number = 24, 0
    while at + 16 <= len(raw):
        sec, usec, size, _ = struct.unpack("<IIII", raw[at:at + 16])
        p = raw[at + 16:at + 16 + size]
        at, number = at + 16 + size, number + 1
        rt = struct.unpack("<H", p[2:4])[0]
        frame = p[rt:]
        if len(frame) < 36 or frame[0] != 0x80:
            continue
        signal = struct.unpack("b", p[14:15])[0] if struct.unpack("<I", p[4:8])[0] == 0x2E else None
        i = 36
        while i + 2 <= len(frame):
            tag, length = frame[i], frame[i + 1]
            v = frame[i + 2:i + 2 + length]
            i += 2 + length
            if tag != 221 or v[:3] != b"\xfa\x0b\xbc" or v[3:4] not in (b"\x0d", b"\xff") or len(v) < 8 or v[5] >> 4 != 0xF or v[6] != 25:
                continue
            serial, place = "", None
            for k in range(v[7]):
                m = v[8 + 25 * k:33 + 25 * k]
                if len(m) == 25 and m[0] >> 4 == 0:
                    serial = m[2:22].rstrip(b"\0").decode("ascii", "replace")
                elif len(m) == 25 and m[0] >> 4 == 1:
                    lat, lon = struct.unpack("<ii", m[5:13])
                    place = lat / 1e7, lon / 1e7, struct.unpack("<H", m[15:17])[0] * 0.5 - 1000
            if place:
                print("%6d  %s.%02d  %s  %6s  %-20s %11.7f  %12.7f  %7.1f" % (
                    number, time.strftime("%H:%M:%S", time.gmtime(sec)), usec // 10000,
                    ":".join("%02x" % b for b in frame[10:16]), signal, serial, *place))


if __name__ == "__main__":
    main(sys.argv[1]) if len(sys.argv) == 2 else sys.exit(__doc__)
