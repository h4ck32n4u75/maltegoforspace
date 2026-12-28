"""One icon for each entity type. The shape and the colour show the layer, the picture shows the type.

The pictures are drawn here from simple forms. No external artwork is used.
Coordinates are on a grid of 100 by 100.
"""
from __future__ import annotations

import io
import math
from functools import lru_cache

from PIL import Image, ImageDraw

SIZES = (16, 24, 32, 48, 96)
_S = 8  # drawn at 800 px, then made smaller
W = (255, 255, 255, 255)

COLOUR = {"PCE": "#1F7FA8", "SEG": "#4353B3", "SVC": "#C46A00", "AST": "#4F5D66", "AN": "#B3261E", "HELP": "#2E7D4F"}


class Pen:
    def __init__(self, colour: str):
        self.im = Image.new("RGBA", (100 * _S, 100 * _S), (0, 0, 0, 0))
        self.d = ImageDraw.Draw(self.im)
        self.bg = colour

    def _p(self, pts):
        return [(x * _S, y * _S) for x, y in pts]

    def poly(self, *pts, fill=W):
        self.d.polygon(self._p(pts), fill=fill)

    def line(self, *pts, w=6, fill=W):
        self.d.line(self._p(pts), fill=fill, width=int(w * _S), joint="curve")
        for x, y in (pts[0], pts[-1]):
            self.dot(x, y, w / 2, fill)

    def dot(self, x, y, r, fill=W):
        self.d.ellipse([(x - r) * _S, (y - r) * _S, (x + r) * _S, (y + r) * _S], fill=fill)

    def ring(self, x, y, r, w=5, ry=None, fill=W):
        ry = ry or r
        self.d.ellipse([(x - r) * _S, (y - ry) * _S, (x + r) * _S, (y + ry) * _S], outline=fill, width=int(w * _S))

    def arc(self, x, y, r, a, b, w=5, fill=W):
        self.d.arc([(x - r) * _S, (y - r) * _S, (x + r) * _S, (y + r) * _S], a, b, fill=fill, width=int(w * _S))

    def rect(self, x0, y0, x1, y1, r=2, fill=W, w=0):
        box = [x0 * _S, y0 * _S, x1 * _S, y1 * _S]
        if w:
            self.d.rounded_rectangle(box, r * _S, outline=fill, width=int(w * _S))
        else:
            self.d.rounded_rectangle(box, r * _S, fill=fill)

    def wave(self, y, x0=24, x1=76, amp=4, n=2, w=6):
        pts = [(x0 + (x1 - x0) * i / 60, y + amp * math.sin(2 * math.pi * n * i / 60)) for i in range(61)]
        self.line(*pts, w=w)

    def star(self, x, y, r, n=4, inner=0.32, fill=W):
        self.poly(*[(x + (r if i % 2 == 0 else r * inner) * math.sin(math.pi * i / n),
                     y - (r if i % 2 == 0 else r * inner) * math.cos(math.pi * i / n)) for i in range(2 * n)], fill=fill)


def _base(p: Pen, layer: str) -> None:
    """The outer shape. Each layer has its own, so that colour is not the only sign."""
    c = p.bg
    if layer == "PCE":
        p.dot(50, 50, 48, c)
    elif layer in ("SEG", "AN"):
        n, turn = (6, 0) if layer == "SEG" else (8, math.pi / 8)
        p.poly(*[(50 + 49 * math.sin(turn + 2 * math.pi * i / n), 50 - 49 * math.cos(turn + 2 * math.pi * i / n))
                 for i in range(n)], fill=c)
    elif layer == "SVC":
        p.rect(2, 10, 98, 90, 22, c)
    else:
        p.rect(5, 5, 95, 95, 8, c)


def _ship(p, y=0):
    p.poly((24, 54 + y), (76, 54 + y), (66, 68 + y), (34, 68 + y)); p.rect(42, 40 + y, 60, 51 + y, 1); p.line((51, 38 + y), (51, 28 + y), w=5)


def _plane(p, dy=0, k=1.0):
    f = lambda x, y: (50 + (x - 50) * k, 50 + dy + (y - 50) * k)
    p.poly(f(47, 26), f(53, 26), f(55, 44), f(78, 56), f(78, 62), f(55, 56), f(53, 68), f(61, 74), f(61, 78),
           f(39, 78), f(39, 74), f(47, 68), f(45, 56), f(22, 62), f(22, 56), f(45, 44))


def _sat(p):
    p.rect(42, 40, 58, 60, 1); p.rect(16, 43, 37, 57, 1); p.rect(63, 43, 84, 57, 1)
    p.line((37, 50), (63, 50), w=3)
    for x in (23, 30, 70, 77):
        p.rect(x - .8, 43, x + .8, 57, 0, p.bg)
    p.arc(50, 66, 10, 200, 340, 5); p.line((50, 60), (50, 70), w=4)


def _doc(p):
    p.poly((30, 22), (58, 22), (72, 36), (72, 78), (30, 78)); p.poly((58, 22), (58, 36), (72, 36), fill=p.bg)
    p.line((58, 24), (58, 36), (70, 36), w=2.5)


def _gear(p, x, y, r):
    for i in range(8):
        a = math.pi * i / 4
        p.line((x, y), (x + r * 1.28 * math.cos(a), y + r * 1.28 * math.sin(a)), w=r * .42)
    p.dot(x, y, r); p.dot(x, y, r * .45, p.bg)


def _db(p, x0=30, x1=70, y0=26, y1=76):
    m = (x0 + x1) / 2; r = (x1 - x0) / 2
    p.rect(x0, y0 + 6, x1, y1 - 6, 0)
    for y in (y0 + 7, y1 - 7):
        p.d.ellipse([x0 * _S, (y - 7) * _S, x1 * _S, (y + 7) * _S], fill=W)
    for y in (y0 + 15, y0 + 29):
        p.d.arc([(m - r) * _S, (y - 7) * _S, (m + r) * _S, (y + 7) * _S], 0, 180, fill=p.bg, width=int(3.5 * _S))


def _shield(p):
    p.poly((50, 20), (75, 29), (74, 52), (66, 68), (50, 81), (34, 68), (26, 52), (25, 29))


def _chip(p, inner):
    for t in (37, 50, 63):
        for a, b in (((t, 20), (t, 80)), ((20, t), (80, t))):
            p.line(a, b, w=5)
    p.rect(28, 28, 72, 72, 4); inner()


def _draw(p: Pen, key: str) -> None:
    bg = p.bg
    if key == "PCE_TE":
        p.poly((18, 70), (42, 32), (56, 54), (64, 44), (82, 70)); p.poly((42, 32), (35, 43), (41, 47), (49, 43), fill=bg)
    elif key == "PCE_AQ":
        for y in (36, 51, 66): p.wave(y)
    elif key == "PCE_AE":
        for x, y, r in ((37, 54, 13), (52, 45, 17), (66, 55, 12)): p.dot(x, y, r)
        p.rect(30, 54, 70, 67, 6)
    elif key == "PCE_OR":
        p.ring(50, 50, 35, 4, 13); p.dot(50, 50, 17); p.arc(50, 50, 17.5, 20, 160, 0.5)
        p.d.arc([15 * _S, 37 * _S, 85 * _S, 63 * _S], 15, 165, fill=bg, width=int(6 * _S))
        p.d.arc([15 * _S, 37 * _S, 85 * _S, 63 * _S], 10, 170, fill=W, width=int(3.5 * _S)); p.dot(80, 42, 6)
    elif key == "PCE_DS":
        p.star(46, 54, 28); p.star(72, 30, 11); p.dot(28, 28, 3); p.dot(74, 68, 3)
    elif key == "SEG_LA":
        p.poly((50, 16), (60, 32), (60, 62), (40, 62), (40, 32)); p.poly((40, 48), (28, 66), (40, 63)); p.poly((60, 48), (72, 66), (60, 63))
        p.dot(50, 38, 5, bg); p.poly((43, 66), (57, 66), (50, 84))
    elif key == "SEG_LI":
        for x, y, a in ((26, 70, 270), (74, 30, 90)):
            p.dot(x, y, 7)
            for r in (17, 28): p.arc(x, y, r, a + 5, a + 85, 5)
    elif key == "SEG_GR":
        p.d.pieslice([24 * _S, 20 * _S, 72 * _S, 68 * _S], 45, 225, fill=W); p.line((48, 44), (66, 26), w=4); p.dot(67, 25, 5)
        p.line((44, 60), (34, 80), w=5); p.line((46, 60), (58, 80), w=5); p.line((28, 80), (64, 80), w=5)
    elif key == "SEG_US":
        p.dot(50, 35, 13); p.d.pieslice([25 * _S, 51 * _S, 75 * _S, 101 * _S], 180, 360, fill=W)
    elif key == "SEG_AQ":
        _ship(p, -4); p.wave(75, 26, 74, 3, 2, 5)
    elif key in ("SEG_LO", "SEG_HI", "SEG_NE"):
        # The aircraft, or the balloon, stands at the height of the zone.
        p.line((26, 78), (74, 78), w=4)
        if key == "SEG_LO":
            p.rect(43, 52, 57, 60, 3); p.line((30, 48), (43, 54), w=4); p.line((70, 48), (57, 54), w=4)
            for x in (30, 70): p.line((x - 9, 46), (x + 9, 46), w=4)
            p.line((44, 60), (40, 67), w=3.5); p.line((56, 60), (60, 67), w=3.5)
        elif key == "SEG_HI":
            _plane(p, -5, .82)
        else:
            p.dot(50, 35, 17); p.poly((36, 44), (64, 44), (54, 59), (46, 59)); p.rect(45, 62, 55, 70, 1)
    elif key == "SEG_SP":
        _sat(p)
    elif key == "SEG_DE":
        p.dot(38, 60, 14); p.line((24, 74), (52, 46), w=2, fill=bg); p.d.arc([14 * _S, 50 * _S, 62 * _S, 70 * _S], 0, 360, fill=W, width=int(3 * _S))
        p.star(68, 34, 14); p.dot(72, 66, 3); p.dot(40, 26, 3)
    elif key == "SVC_CP":
        for y, x in ((34, 62), (50, 38), (66, 56)):
            p.line((24, y), (76, y), w=5); p.dot(x, y, 8); p.dot(x, y, 3.5, bg)
    elif key == "SVC_DP":
        for y, s in ((38, 1), (62, -1)):
            a, b = (24, 68) if s == 1 else (76, 32)
            p.line((a, y), (b, y), w=7); p.poly((b, y - 12), (b + 14 * s, y), (b, y + 12))
    elif key == "SVC_HY":
        p.line((22, 36), (46, 36), w=5); p.dot(36, 36, 8); p.dot(36, 36, 3.5, bg)
        p.line((50, 22), (50, 78), w=3)
        p.line((56, 64), (70, 64), w=6); p.poly((69, 54), (82, 64), (69, 74))
        p.line((22, 64), (46, 64), w=5); p.dot(30, 64, 8); p.dot(30, 64, 3.5, bg)
        p.line((56, 36), (70, 36), w=6); p.poly((69, 26), (82, 36), (69, 46))
    elif key == "AST_HW":
        for y in (24, 43, 62):
            p.rect(22, y, 78, y + 15, 3); p.dot(31, y + 7.5, 3, bg); p.rect(50, y + 6, 71, y + 9, 1, bg)
    elif key == "AST_FW":
        _chip(p, lambda: (p.line((44, 41), (36, 50), (44, 59), w=4, fill=bg), p.line((56, 41), (64, 50), (56, 59), w=4, fill=bg)))
    elif key == "AST_SW":
        p.rect(18, 24, 82, 76, 5); p.rect(23, 35, 77, 71, 2, bg); p.line((31, 45), (40, 53), (31, 61), w=5); p.line((46, 62), (62, 62), w=5)
        for x in (25, 32): p.dot(x, 29.5, 2.2, bg)
    elif key == "AST_DA":
        _db(p)
    elif key == "AST_SI":
        p.line((50, 48), (38, 80), w=5); p.line((50, 48), (62, 80), w=5); p.line((43, 68), (57, 68), w=4); p.dot(50, 42, 7)
        for r in (18, 30): p.arc(50, 42, r, 145, 215, 5); p.arc(50, 42, r, -35, 35, 5)
    elif key == "AST_HY":
        p.rect(20, 20, 47, 47, 3); p.dot(67, 34, 14); p.poly((33, 52), (48, 79), (18, 79)); p.rect(53, 54, 80, 79, 3, W, 5)
    elif key == "AN_THR":
        p.poly((50, 18), (84, 78), (16, 78)); p.line((50, 39), (50, 57), w=8, fill=bg); p.dot(50, 68, 4.5, bg)
    elif key == "AN_ATT":
        p.line((25, 72), (40, 48), (56, 60), (70, 34), w=5)
        for x, y in ((25, 72), (40, 48), (56, 60)): p.dot(x, y, 7)
        p.poly((78, 20), (80, 43), (61, 33))
    elif key == "AN_IOC":
        # A lock that is open and broken.
        p.rect(29, 47, 71, 78, 4); p.d.arc([36 * _S, 18 * _S, 62 * _S, 58 * _S], 180, 350, fill=W, width=int(6 * _S)); p.line((39, 38), (39, 48), w=6)
        p.line((52, 47), (45, 59), (55, 65), (48, 78), w=4, fill=bg)
    elif key == "AN_IOA":
        p.poly((36, 60), (36, 48), (40, 34), (60, 34), (64, 48), (64, 60), (70, 68), (30, 68)); p.dot(50, 34, 10); p.dot(50, 74, 6)
        p.arc(50, 48, 31, 195, 245, 5); p.arc(50, 48, 31, 295, 345, 5)
    elif key == "AN_DET":
        p.ring(44, 43, 23, 7); p.line((61, 60), (79, 78), w=10); p.line((30, 44), (39, 44), (44, 33), (49, 53), (53, 44), (58, 44), w=3.5)
    elif key == "AN_RES":
        _shield(p); p.line((38, 50), (47, 60), (63, 39), w=7, fill=bg)
    elif key == "Satellite":
        _sat(p)
    elif key == "ProximityCheck":
        # Two objects on almost the same orbit.
        p.arc(50, 88, 58, 218, 322, 4); p.dot(36, 33, 9); p.dot(64, 33, 9); p.dot(36, 33, 4, bg); p.line((30, 62), (70, 62), w=4)
        p.poly((24, 62), (34, 55), (34, 69)); p.poly((76, 62), (66, 55), (66, 69))
    elif key == "CloseApproach":
        p.line((22, 72), (78, 28), w=4); p.line((22, 28), (78, 72), w=4); p.dot(50, 50, 9); p.dot(50, 50, 4, bg)
    elif key == "SpaceWeather":
        p.dot(34, 50, 14)
        for y in (30, 50, 70): p.line((56, y), (66, y - 5), (76, y), w=5)
    elif key == "SatellitePasses":
        p.arc(50, 76, 40, 200, 340, 4); p.rect(44, 28, 56, 42, 1); p.rect(28, 31, 41, 39, 1); p.rect(59, 31, 72, 39, 1)
        p.poly((40, 80), (60, 80), (50, 60)); p.line((24, 82), (76, 82), w=4)
    elif key == "MISPEvent":
        p.rect(22, 26, 78, 78, 5); p.rect(27, 41, 73, 73, 2, bg); p.line((35, 20), (35, 32), w=6); p.line((65, 20), (65, 32), w=6)
        p.line((50, 46), (50, 58), w=6); p.dot(50, 66, 3.6)
    elif key == "DetectionRule":
        _doc(p); p.ring(48, 53, 10, 4, fill=bg); p.line((56, 61), (63, 69), w=5, fill=bg)
    elif key == "Playbook":
        _doc(p)
        for y in (44, 56, 68): p.line((36, y), (39, y + 3), (44, y - 3), w=3, fill=bg); p.line((50, y), (65, y), w=3.5, fill=bg)
    elif key == "Source":
        p.poly((20, 28), (47, 34), (47, 78), (20, 71)); p.poly((80, 28), (53, 34), (53, 78), (80, 71))
        for y in (44, 55): p.line((27, y - 2), (41, y + 1), w=3, fill=bg); p.line((73, y - 2), (59, y + 1), w=3, fill=bg)
    elif key in ("Answer", "ClaudeAnswer"):      # a course line to a star
        p.star(66, 34, 17, 4, .3); p.dot(26, 76, 6); p.line((32, 70), (38, 64), w=4); p.line((43, 59), (48, 54), w=4); p.dot(30, 32, 3); p.dot(76, 66, 3)
    else:
        raise KeyError(f"no icon is drawn for {key}")


def layer_of(key: str) -> str:
    return key.split("_")[0] if "_" in key else "HELP"


@lru_cache(maxsize=None)
def render(key: str) -> dict[int, bytes]:
    """PNG data for each size that Maltego uses."""
    layer = layer_of(key)
    p = Pen(COLOUR[layer])
    _base(p, layer)
    _draw(p, key)
    out = {}
    for s in SIZES:
        b = io.BytesIO()
        p.im.resize((s, s), Image.Resampling.LANCZOS).save(b, "PNG", optimize=True)
        out[s] = b.getvalue()
    return out
