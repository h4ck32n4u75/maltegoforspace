"""Places a chain in columns, left to right: environment, segment, service, asset.

Analytic elements stand in the last column, at the height of their target:
threat, attack path, detection, resilience. The size of each label is measured,
so that two labels never share the same place.
"""
from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass, field
from functools import lru_cache
from pathlib import Path

from PIL import ImageFont

COLUMN = {"PCE": 0, "SEG": 1, "SVC": 2, "AST": 3, "AN": 4}
AN_ORDER = {t: i for i, t in enumerate(("THR", "IOA", "IOC", "ATT", "DET", "RES"))}

# Sizes in graph units, measured on the Maltego 4.15 screen at zoom 100 %.
ICON = 48.0
FONT_SIZE = 14
LINE = 18.0
LABEL_TOP = 31.0        # from the centre of the icon to the top of the label
LABEL_PAD = 8.0
ROW_GAP = 36.0          # free space between a label and the next icon. The head of an arrow needs 16 of it
COLUMN_GAP = 70.0       # free space between two columns
LINK_LABEL_SIZE = 12
MARGIN = 80.0
FAN = 34.0              # space in a free row for each more link
WORK = 150_000          # limit of the search for a clear picture, so that a large graph is also quick

_FONTS = ("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", "/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf")


@lru_cache(maxsize=8)
def _font(size: int):
    for f in _FONTS:
        if Path(f).exists():
            return ImageFont.truetype(f, size)
    return ImageFont.load_default(size)


def text_width(text: str, size: int = FONT_SIZE) -> float:
    return max(_font(size).getlength(line) for line in (text or " ").split("\n"))


@dataclass
class Box:
    x0: float
    y0: float
    x1: float
    y1: float

    def overlaps(self, o: "Box") -> bool:
        return self.x0 < o.x1 and o.x0 < self.x1 and self.y0 < o.y1 and o.y0 < self.y1


@dataclass
class Item:
    key: str
    layer: str
    tag: str
    label: str
    up: list[str] = field(default_factory=list)   # parents, or targets for an analytic element
    x: float = 0.0                                # centre of the icon
    y: float = 0.0

    @property
    def width(self) -> float:
        return max(ICON, text_width(self.label) + 2 * LABEL_PAD)

    @property
    def height(self) -> float:
        return ICON / 2 + LABEL_TOP + LINE * (self.label.count("\n") + 1)

    @property
    def label_box(self) -> Box:
        w = text_width(self.label) / 2 + LABEL_PAD
        return Box(self.x - w, self.y + LABEL_TOP, self.x + w, self.y + LABEL_TOP + LINE * (self.label.count("\n") + 1))

    @property
    def icon_box(self) -> Box:
        return Box(self.x - ICON / 2, self.y - ICON / 2, self.x + ICON / 2, self.y + ICON / 2)


@dataclass
class _Free:
    """A row without an element, for a long link."""
    key: str
    column: int
    y: float = 0.0
    height: float = 4.0
    links: int = 0


def overlaps(items: list[Item]) -> list[tuple[str, str]]:
    """Each pair of elements where a label covers another label or an icon."""
    out = []
    for i, a in enumerate(items):
        for b in items[i + 1:]:
            if a.label_box.overlaps(b.label_box) or a.label_box.overlaps(b.icon_box) or a.icon_box.overlaps(b.label_box) \
                    or a.icon_box.overlaps(b.icon_box):
                out.append((a.key, b.key))
    return out


def _hits(x0, y0, x1, y1, b: Box) -> bool:
    """True if the line goes through the box."""
    t0, t1 = 0.0, 1.0
    for p, d, lo, hi in ((x0, x1 - x0, b.x0, b.x1), (y0, y1 - y0, b.y0, b.y1)):
        if abs(d) < 1e-9:
            if not lo < p < hi:
                return False
            continue
        a, c = sorted(((lo - p) / d, (hi - p) / d))
        t0, t1 = max(t0, a), min(t1, c)
        if t0 >= t1:
            return False
    return True


def links_through(items: list[Item]) -> list[tuple[str, str, str]]:
    """Each link that goes through an element which is not one of its ends."""
    by = {i.key: i for i in items}
    out = []
    for i in items:
        for u in i.up:
            t = by.get(u)
            if t is None:
                continue
            for o in items:
                if o is not i and o is not t and (_hits(i.x, i.y, t.x, t.y, o.icon_box) or _hits(i.x, i.y, t.x, t.y, o.label_box)):
                    out.append((i.key, u, o.key))
    return out


def crossings(items: list[Item]) -> int:
    """The number of link pairs that cross."""
    by = {i.key: i for i in items}
    l = [(i, by[u]) for i in items for u in i.up if u in by]
    side = lambda a, b, c: (b.x - a.x) * (c.y - a.y) - (b.y - a.y) * (c.x - a.x)
    n = 0
    for k, (a, b) in enumerate(l):
        for c, d in l[k + 1:]:
            if a in (c, d) or b in (c, d):
                continue
            if side(a, b, c) * side(a, b, d) < 0 and side(c, d, a) * side(c, d, b) < 0:
                n += 1
    return n


def place(items: list[Item], link_label: str = "", top: float = MARGIN) -> float:
    """Sets x and y of each item. Returns the height that was used."""
    by = {i.key: i for i in items}
    ends = {i.key: [u for u in i.up if u in by] for i in items}
    # A link from an analytic element to a segment or a service crosses the columns between them.
    # A free row in each of these columns keeps the link away from the elements there.
    free: dict[str, _Free] = {}
    inner = [i for i in items if i.layer != "AN"]
    up: dict[str, list[str]] = {i.key: ends[i.key] for i in inner}
    via: dict[str, list[str]] = {}
    for a in (i for i in items if i.layer == "AN"):
        via[a.key] = []
        for t in ends[a.key]:
            last = t
            for c in range(COLUMN[by[t].layer] + 1, 4):
                k = f"\0{t}\0{c}"
                if k not in free:
                    free[k] = _Free(k, c)
                    up[k] = [last]
                free[k].links += 1
                last = k
            via[a.key].append(last)
    for f in free.values():
        f.height = 4.0 + FAN * (f.links - 1)
    cell = {**by, **free}
    col: dict[int, list[str]] = {c: [] for c in range(5)}
    for i in items:
        col[COLUMN[i.layer]].append(i.key)
    for f in free.values():
        col[f.column].append(f.key)

    # Horizontal place: half the widest label on each side, then the gap.
    x = MARGIN
    for c in range(5):
        real = [by[k] for k in col[c] if k in by]
        if not real:
            continue
        if c == 4 and link_label:
            x += text_width(link_label, LINK_LABEL_SIZE)
        w = max(i.width for i in real)
        for i in real:
            i.x = round(x + w / 2, 1)
        x += w + COLUMN_GAP

    down: dict[str, list[str]] = defaultdict(list)
    for k, ups in up.items():
        for u in ups:
            down[u].append(k)
    step = lambda k: cell[k].height + ROW_GAP

    def spread(keys: list[str], want: dict[str, float]) -> None:
        """Keeps the order, moves each item as near as possible to its wish, never closer than one step."""
        off, groups = [0.0], []
        for k in keys[:-1]:
            off.append(off[-1] + step(k))
        for n, k in enumerate(keys):
            groups.append((n, n, want[k] - off[n]))
            while len(groups) > 1 and groups[-2][2] > groups[-1][2]:
                b, a = groups.pop(), groups.pop()
                na, nb = a[1] - a[0] + 1, b[1] - b[0] + 1
                groups.append((a[0], b[1], (a[2] * na + b[2] * nb) / (na + nb)))
        for a, b, start in groups:
            for n in range(a, b + 1):
                cell[keys[n]].y = start + off[n]

    middle = lambda keys: sum(cell[k].y for k in keys) / len(keys) if keys else 0.0

    def heights(order: dict[int, list[str]]) -> None:
        size = {c: sum(step(k) for k in order[c]) for c in range(4)}
        widest = max(range(4), key=lambda c: size[c])
        spread(order[widest], {k: 0.0 for k in order[widest]})
        for c in list(range(widest - 1, -1, -1)) + list(range(widest + 1, 4)):
            spread(order[c], {k: middle(down[k] if c < widest else up[k]) for k in order[c]})
        aim = {k: middle(via[k]) for k in order[4]}
        order[4].sort(key=lambda k: (round(aim[k], 1), ends[k], AN_ORDER.get(by[k].tag, 9), k))
        stack: dict[tuple, list[str]] = defaultdict(list)
        for k in order[4]:
            stack[tuple(ends[k])].append(k)
        want = {}
        for s in stack.values():
            y = aim[s[0]] - (sum(step(k) for k in s) - step(s[-1])) / 2
            for k in s:
                want[k] = y
                y += step(k)
        spread(order[4], want)

    def cost(order) -> tuple[int, int, float]:
        heights(order)
        return (len(links_through(items)), crossings(items), sum(abs(i.y - by[u].y) for i in items for u in ends[i.key]))

    # First order: near the parents, then near the children, some turns.
    pos = {k: float(n) for c in col.values() for n, k in enumerate(c)}
    mean = lambda keys, k: sum(pos[u] for u in keys) / len(keys) if keys else pos[k]
    best, order = None, None
    for turn in range(8):
        for c in (range(1, 4) if turn % 2 == 0 else range(2, -1, -1)):
            col[c].sort(key=lambda k: (mean(up[k] if turn % 2 == 0 else down[k], k), pos[k]))
            pos.update({k: float(n) for n, k in enumerate(col[c])})
        now = cost(col)
        if best is None or now < best:
            best, order = now, {c: list(v) for c, v in col.items()}
    # Then move single elements, as long as the graph becomes better.
    n_links = sum(len(e) for e in ends.values())
    tries = WORK // max(1, n_links * (n_links + len(items)))
    while tries > 0:
        before = best
        for c in range(4):
            for n in range(len(order[c])):
                for m in range(len(order[c])):
                    if n == m or best[:2] == (0, 0) or tries <= 0:
                        continue
                    tries -= 1
                    t = {k: list(v) for k, v in order.items()}
                    t[c].insert(m, t[c].pop(n))
                    now = cost(t)
                    if now < best:
                        best, order = now, t
        if best == before:
            break
    heights(order)

    low = min(i.y - ICON / 2 for i in items)
    for i in items:
        i.y = round(i.y - low + top, 1)
    return max(i.label_box.y1 for i in items) - top
