"""Halls whose photos show separate openings in a plain wall, not a window grid.

Openings are placed one by one and skipped where the slope covers them.
Elevations that no stored photo shows repeat the photographed one.
"""

import itertools

import shapely as geo
from detail import lettering
from elevations import ROOF, distant_entry, face
from landmarks import IVORY, portal
from mesh import Mesh, Wall, edges
from precincts import entry, frontage

# glass, frame, mullions, transom, lintel, sill, lower band, bars
STYLES = {
    "ventlight": ("4d7b78", "3b3f45", (0.76,), 0.32, None, None, None, 0),
    "slit": ("6f98a3", "3c494b", (), 0.24, None, "3c494b", None, 0),
    "red": ("718790", "d9dad4", (0.5,), None, "bdb9ae", "bdb9ae", None, 0),
    "orange": ("7f949b", "3a4d52", (0.32,), 0.72, "b9b8b2", "b9b8b2", None, 0),
    "barred": ("7f949b", "3a4d52", (0.32,), 0.72, "b9b8b2", "b9b8b2", None, 9),
    "tank": ("8299a0", "4b4039", (0.5,), None, "c5bfb0", "6b4a3d", "3c3f40", 0),
    "tankbar": ("6e8086", "77736a", (0.33, 0.67), None, "c5bfb0", "c5bfb0", None, 16),
    "stone": ("56707d", "c9ccca", (0.5,), None, None, "c2c3be", None, 0),
    "deep": ("4c6d79", "555b5c", (), None, None, "bdbcb4", None, 0),
    "strip": ("5a6e76", "3c4042", (0.25, 0.75), None, None, "77706a", None, 0),
    "green": ("4a8a83", "3f5a55", (), 0.5, None, None, None, 0),
    "blind": ("75898f", "e2e2dc", (0.5,), 0.3, None, "d3cdc0", None, 0),
    "brown": ("6c7f86", "625850", (0.5,), None, None, "b0a596", None, 0),
    "dorm": ("4f7b7a", "e2e5e0", (0.5,), 0.3, None, "d8d4c8", None, 0),
    "tower": ("55707a", "3f484a", (), None, None, "a89785", None, 0),
    "slim": ("6b7f86", "dcdcd8", (), 0.4, None, "bdbdb8", None, 0),
    "balcony": ("5f9290", "dfe2dc", (0.34, 0.67), 0.36, None, None, None, 0),
    "studio": ("5f757c", "4a3b36", (0.5,), 0.68, None, "4a3b36", None, 0),
    "white": ("73878e", "e4e4de", (0.5,), None, "d5d2c8", "d5d2c8", None, 0),
}


def hole(style, shade=0):
    """One opening, x -.5 to .5 and y 0 to 1. Depth stays in metres."""
    glass, frame, mullions, transom, lintel, sill, lower, bars = STYLES[style]
    m = Mesh()
    e = Wall(0, 0, 1, 0)
    face(m, e, -0.5, 0.5, 0, 1, 0.025, frame, (0.62, 0.92, 0.4, 0.3))
    base = 0.24 if lower else 0.05
    face(m, e, -0.45, 0.45, base, 0.94, 0.04, glass, (0.95, 1.12, 0.6, 0.5))
    if style == "tower":
        if shade:
            face(m, e, -0.45, 0.45, 0.94 - shade * 0.15, 0.94, 0.049, "89887e", (0.91, 0.88, 0.64, 0.72))
        # 916/web-naver-01: a black panel fills one side, and the joint between two
        # wall panels runs up from it. Both change sides from room to room.
        side = -1 if shade in (1, 2) else 1
        l, r = sorted((side * 0.14, side * 0.48))
        face(m, e, l, r, 0.02, 0.98, 0.065, "25282a", (0.9, 0.9, 1.1, 1.1))
        face(m, e, side * 0.98 - 0.011, side * 0.98 + 0.011, -0.5, 1.4, 0.016, "6d5f55")
        face(m, e, -0.5, 0.5, -0.075, -0.05, 0.021, "7e6755")
        for x in (-0.48, 0.48):
            face(m, e, x - 0.023, x + 0.023, 0, 1, 0.13, "806b5b")
    if lower:
        face(m, e, -0.45, 0.45, 0.05, 0.21, 0.04, lower)
    for x in mullions:
        face(m, e, x - 0.522, x - 0.478, 0.04, 0.96, 0.06, frame)
    if transom:
        face(m, e, -0.46, 0.46, transom - 0.02, transom + 0.02, 0.06, frame)
    for i in range(bars):
        x = -0.48 + 0.96 * i / (bars - 1)
        face(m, e, x - 0.008, x + 0.008, 0.02, 0.98, 0.13, "d0d2cf")
    if lintel:
        e.box(m, 0, 1.05, 0.07, 1.1, 0.1, 0.2, lintel)
    if sill:
        e.box(m, 0, -0.025, 0.07, 1.06, 0.05, 0.18, sill)
    # Side reveals, dark where they meet the glass.
    for x in (-0.5, 0.5):
        m.quad((x, 0, 0), (x, 0, 0.16), (x, 1, 0.16), (x, 1, 0), frame)
        m.tone(0.4, 1, 0.8, 0.3)
    return m


def row(m, e, y, h, items, style):
    """Openings (centre, width) with their sill at y, where the slope is lower."""
    from build import elevation

    base = m.grade()
    clear = []
    for u, w in items:
        if u - w / 2 < 0.15 or u + w / 2 > e.w - 0.15:
            continue
        x, z = e.xy(u, 0.6)
        if y < elevation(m.x + x, m.z + z) - base + 0.25:
            continue
        if y < 5 and m.cut.intersects(geo.Point(e.xy(u)).buffer(w / 2)):
            continue
        clear.append((u, w))
    if not clear:
        return
    if m.lod:
        a, b = clear[0], clear[-1]
        if b[0] - a[0] > 3:
            face(m, e, a[0] - a[1] / 2, b[0] + b[1] / 2, y + h * 0.14, y + h * 0.86, 0.05, "6e7170")
        return
    for i, (u, w) in enumerate(clear):
        shade = (i * 7 + int(y * 2.8) + i * int(y)) % 4 if style == "tower" else 0
        m.instance(("hole", style, shade), lambda shade=shade: hole(style, shade), e, u, y, 0, w, h)


def evenly(length, pitch, w, group=1, gap=0.5, margin=0.8):
    """Groups of openings on an even pitch along a wall."""
    n = max(1, int((length - 2 * margin + 0.01) / pitch))
    start = (length - n * pitch) / 2
    span = group * w + (group - 1) * gap
    return [
        (start + (i + 0.5) * pitch - span / 2 + w / 2 + k * (w + gap), w)
        for i in range(n)
        for k in range(group)
    ]


def cellar(m, p, levels=(-3.05, -6.4), col="b3ab9c"):
    """Break up a retaining storey: barred lights where it stands clear of the slope."""
    for e in edges(p):
        if e.w < 4:
            continue
        for y in levels:
            row(m, e, y, 1.35, evenly(e.w, 4.6, 1.9, margin=0.4), "barred")
        if m.lod:
            continue
        for y in (-0.16, -3.5):
            e.box(m, e.w / 2, y, 0.07, e.w + 0.1, 0.26, 0.14, col)
        n = max(1, round(e.w / 9.2))
        for i in range(n + 1):
            u = min(max(i * e.w / n, 0.3), e.w - 0.3)
            e.box(m, u, -4, 0.06, 0.5, 8, 0.12, col)


def coping(m, p, y, col, h=0.35, out=0.12):
    m.block(p.buffer(out, join_style=2, mitre_limit=2), y, y + h, col, ROOF, underside=not m.lod)


def belt(m, p, y, h, d, col, least=2):
    if m.lod and h < 0.35:
        return
    for e in edges(p):
        if e.w > least:
            e.box(m, e.w / 2, y, d / 2, e.w + d, h, d, col)


def shell(m, p, hi, col, lo=-9, cut=True):
    if lo < 0:
        m.block(p.difference(m.cut) if cut else p, lo, 0, col)
        m.block(p.difference(m.cut) if cut else p, 0, hi, col, ROOF)
    else:
        m.block(p, lo, hi, col, ROOF)


def punch(m, p, floors, sill, h, pitch, w, style, *, group=1, gap=0.5, least=2.6, margin=0.8, only=None):
    """floors is the list of floor levels, sill the height above each."""
    for e in edges(p.simplify(0.05)):
        if e.w < least or (only and not only(e)):
            continue
        for j, y in enumerate(floors):
            if m.lod and len(floors) > 4 and j % 2:
                continue
            row(m, e, y + sill, h, evenly(e.w, pitch, w, group, gap, margin), style)


def side(m, axis, sign):
    """Test for the long (z) or short (x) side of the survey axis."""

    def test(e):
        nx, nz = -e.s, e.c
        a = m.axis
        v = nx * a.c + nz * a.s if axis == "x" else -nx * a.s + nz * a.c
        return v * sign > 0.7

    return test


def local(m, x, z, axis="z", sign=1):
    a = m.axis
    c, s = (a.c, a.s) if axis == "z" else (a.s, -a.c)
    return Wall(*a.xy(x, z), sign * c, sign * s)


def asia(m):
    # Seen from the footpath on the +z side: brick body at the left, the
    # detached stair tower at the right corner, glazed link set back between.
    wall, dark = "a37f69", "3f5150"
    core = m.p.buffer(-0.9, join_style=2)
    m.block(core, -9, 0, "8d8a83")
    m.block(core, 0, 4.1, "6f9196")
    m.block(m.p, 4.1, 5.1, wall, "a9a79e")
    body = m.p.intersection(m.rect(-10.5, 0, 27, 40))
    tower = m.rect(17.2, 11.6, 11.2, 12.2)
    rear = m.p.intersection(m.rect(14, -8, 22, 23))
    top = 20.3
    m.block(body, 5.1, top, wall, ROOF)
    m.block(body.buffer(-1.6, join_style=2), top, 22.4, "4a5355")
    coping(m, body, 22.4, "8a5f49", 0.9, 0)
    m.block(rear, 5.1, 20.6, "7ea0a6", ROOF)
    m.block(tower, 5.1, 24.6, wall, ROOF)
    levels = [5.1 + 3.8 * i for i in range(4)]
    for y in (4.1, *levels[:1], *(v - 0.05 for v in levels[1:]), top):
        belt(m, body, y, 0.16, 0.12, dark)
    punch(m, body, levels, 0.55, 2.75, 4.1, 0.95, "slit", group=2, gap=0.95)
    for e in edges(body):
        if m.lod or e.w < 4:
            continue
        for i in range(int(e.w / 4) + 1):
            e.box(m, 0.4 + (e.w - 0.8) * i / int(e.w / 4), 21.35, -0.4, 0.5, 2.1, 0.5, "8a5f49")
    for e in edges(rear):
        for i in range(5):
            e.box(m, e.w / 2, 5.1 + 3.8 * i, 0.1, e.w, 0.3, 0.3, "cfd6d3")
        if not m.lod:
            for i in range(1, int(e.w / 1.7)):
                e.box(m, i * 1.7, 12.8, 0.07, 0.08, 15.4, 0.12, "a9b8b7")
    for j in range(4):
        y = 5.1 + 4.6 * j
        belt(m, tower, y + 4.6, 0.18, 0.12, dark)
        for e in edges(tower):
            row(m, e, y + 0.9, 3.1, [(e.w * 0.27, 0.8), (e.w * 0.72, 1.9)], "slit")
    f = local(m, 17.2, 17.72)
    lettering(m, f, "101", 3.6, 23.85, 0.16, 1.1, IVORY)
    m.slab(8, 18.9, 11.5, 9, 0.5, 1.8, "4a5a5b")
    if not m.lod:
        for z in (10.7, 12.3):
            m.slab(8, 20.1, z, 9, 0.07, 0.07, "59686a")
            for x in range(4, 13):
                m.slab(x, 19.6, z, 0.06, 1, 0.06, "59686a")
        for e in edges(core):
            n = max(1, round(e.w / 2.2))
            for i in range(n + 1):
                e.box(m, i * e.w / n, 2.05, 0.05, 0.1, 4.1, 0.14, "4f6a69")
            e.box(m, e.w / 2, 2.9, 0.05, e.w, 0.08, 0.12, "4f6a69")
    for x in (13, 21.4):
        m.block(geo.Point(m.axis.xy(x, 16.4)).buffer(0.55, quad_segs=4), -9, 4.1, "b4b8b6")
    entry(m, frontage(m, m.x + m.door[0], m.z + m.door[1], 5, core), 4)
    m.slab(-13.5, 3.35, 18, 7, 0.22, 2.6, "4f5e5d")


def slosh(m):
    # Seven storeys by the photo. South end yellow and grey with the number;
    # north end glazed above a yellow band. The east side is an estimate.
    grey, yellow, h = "b9bdbf", "c39a3c", 21.5
    m.block(m.p, -9, 10.2, grey)
    m.block(m.p, 10.2, 12.6, "b9bdbf", ROOF)
    m.block(m.p, 12.6, h, grey, ROOF)
    coping(m, m.p, h, "a9adae", 0.25, 0.05)
    a = local(m, 12.02, 0, "x", 1)
    b = local(m, -12.02, 0, "x", -1)
    west = local(m, 0, -4.84, "z", -1)
    for f, w in ((a, 9.64), (west, 24)):
        f.box(m, 0, 11.4, 0.05, w, 2.4, 0.12, yellow)
        f.box(m, 0, 17, 0.05, w, 8.8, 0.14, "7fa9a0")
        for y in (15.5, 18.5):
            f.box(m, 0, y, 0.12, w, 0.16, 0.16, "c3ccc8")
        if not m.lod:
            for i in range(1, int(w / 0.8)):
                f.box(m, -w / 2 + i * 0.8, 17, 0.13, 0.05, 8.7, 0.09, "b9cbc5")
    b.box(m, -2.1, 6.2, 0.05, 5.4, 30.6, 0.14, yellow)
    if not m.lod:
        for e in edges(m.p):
            for y in range(1, 18):
                if y * 1.2 < 21:
                    face(m, e, 0, e.w, y * 1.2, y * 1.2 + 0.03, 0.02, "8d9194")
            for i in range(1, int(e.w / 2.4) + 1):
                face(m, e, i * 2.4, i * 2.4 + 0.03, -3, h, 0.02, "8d9194")
        for i in range(12):
            b.box(m, -2.1, 1.2 * i + 7, 0.13, 5.4, 0.035, 0.03, "8f7233")
    for j in range(6):
        row(m, Wall(*b.xy(-5), b.c, b.s, 10), 0.8 + j * 3, 2.6, [(6.6, 0.7)], "green")
    row(m, Wall(*a.xy(-5), a.c, a.s, 10), 1, 8.4, [(7.4, 0.8)], "green")
    for e in edges(m.p):
        if e.w > 20:
            for j in range(3 if side(m, "z", -1)(e) else 6):
                row(m, e, 1.6 + 3.1 * j, 1.3, [(8 + 5 * k, 1) for k in range(3)], "strip")
    lettering(m, a, "42-1", 2.3, 20.1, 0.28, 1.3, "45566a")
    lettering(m, b, "42-1", 2.7, 20.3, 0.16, 1, "45566a")
    entry(m, frontage(m, m.x + m.door[0], m.z + m.door[1], 4), 3)


def lecture43(m):
    # Low brick storey; the pale concrete frame overhangs it on the road side.
    lo, hi = 5.6, 13.9
    body = m.p.buffer(-1.05, join_style=2)
    m.block(body, -9, lo, "5d4a44")
    m.block(m.p, lo, lo + 0.75, "c8c6bd")
    m.block(body, lo + 0.75, hi - 0.6, "7d858b")
    m.block(m.p, hi - 0.6, hi, "c8c6bd", "758b78")
    for e in edges(body):
        if e.w > 5:
            row(m, e, 1.5, 0.95, evenly(e.w, 4.6, 3.1), "strip")
            row(m, e, -2.1, 1.2, evenly(e.w, 4.6, 2.2), "strip")
    # Blank concrete gables at both ends.
    for e in edges(m.p):
        if abs(e.c * m.axis.c + e.s * m.axis.s) < 0.6 and e.w > 8:
            e.box(m, e.w / 2, (lo + hi) / 2, -0.5, e.w, hi - lo, 1, "c5c3ba")
            continue
        if e.w < 5:
            continue
        n = round(e.w / 3.9)
        for i in range(n + 1):
            e.box(m, i * e.w / n, (lo + hi) / 2, -0.52, 0.42, hi - lo, 1.06, "cbc9c0")
        e.box(m, e.w / 2, (lo + hi) / 2 + 0.1, -0.5, e.w, 0.34, 1, "cbc9c0")
        for j in range(2):
            y = lo + 0.75 + j * 3.9
            g = Wall(*e.xy(0, -1.05), e.c, e.s, e.w)
            row(m, g, y + 1.2, 1.9, [((i + 0.5) * e.w / n, e.w / n * 0.72) for i in range(n)], "strip")
    f = frontage(m, m.x + m.door[0], m.z + m.door[1], 4, body)
    entry(m, f, 3.6)
    if not m.lod:
        m.doors.append(f.pt(0, -0.2, 0.2))


def haedong32(m):
    # Timber-louvred glass box on columns at the south end, taller glass
    # tower beside it. The west elevation is an estimate.
    cream = "d8c9a6"
    box = m.p.intersection(m.rect(12, 2, 9.4, 13.4))
    tower = m.p.difference(m.rect(14, 2, 13.4, 16))
    glass = "7f9aa3"
    # The mapped path crosses the tower below its second floor.
    m.block(tower.difference(m.cut), -9, 0, "a09f98")
    m.block(tower.difference(m.cut), 0, 5.4, glass)
    m.block(tower, 5.4, 19.4, glass, ROOF)
    # web-naver-01: open between the columns, on a low plinth; the glazed
    # lobby keeps close to the tower.
    m.block(box, -9, 0.06, "aaa598", "b9b7ae")
    lobby = m.p.intersection(m.rect(8.6, 1.4, 3.4, 8.4))
    m.block(lobby, 0, 5.4, "5f767c", underside=False)
    for e in edges(lobby):
        if e.w > 2 and not m.lod:
            for i in range(round(e.w / 1.4) + 1):
                e.box(m, min(e.w - 0.05, i * 1.4 + 0.05), 2.7, 0.04, 0.09, 5.4, 0.12, "aeb4b1")
            e.box(m, e.w / 2, 2.6, 0.04, e.w, 0.09, 0.12, "aeb4b1")
    m.block(box, 5.4, 5.9, "c9c5b6")
    m.block(box, 5.9, 14.4, "8aa2a8", ROOF)
    m.block(box.buffer(-1.2, join_style=2), 14.4, 15.3, "8aa2a8", ROOF)
    for x, z in ((9, -3.4), (15.3, -3.4), (15.3, 2), (15.3, 7.4), (12.1, 7.4), (9, 7.4)):
        m.block(geo.Point(m.axis.xy(x, z)).buffer(0.42, quad_segs=1 if m.lod else 3), -9, 5.4, "b7b2a5")
    for e in edges(box):
        if e.w < 4:
            continue
        for y in (5.9, 10.2, 14.4):
            e.box(m, e.w / 2, y, 0.75, e.w + 1.5, 0.22, 0.24, cream)
            if not m.lod:
                e.box(m, e.w / 2, y, 0.38, e.w, 0.08, 0.75, cream)
        n = round(e.w / 1.6)
        for i in range(n + 1):
            if m.lod and i % 3:
                continue
            e.box(m, i * e.w / n, 10.1, 0.75, 0.1, 8.6, 0.14, cream)
        if not m.lod:
            for y in (9, 13.2):
                for j in range(5):
                    e.box(m, e.w / 2, y + j * 0.22, 0.6, e.w + 1.1, 0.05, 0.16, cream)
            for y in (7.2, 11.5, 12.6):
                e.box(m, e.w / 2, y, 0.05, e.w, 0.06, 0.09, "c4c9c6")
    for e in edges(tower):
        if e.w < 1:
            continue
        open_ = m.cut.intersects(geo.LineString([e.xy(0), e.xy(e.w)]))
        for j in range(2 if open_ else 1, 6):
            e.box(m, e.w / 2, 3.88 * j, 0.06, e.w, 0.1 if j < 5 else 0.3, 0.16, "aab2b2")
            if not m.lod:
                e.box(m, e.w / 2, 3.88 * j - 1.2, 0.06, e.w, 0.05, 0.1, "8f999b")
        if not m.lod:
            n = max(1, round(e.w / 1.5))
            for i in range(n + 1):
                low = 5.4 if m.cut.distance(geo.Point(e.xy(i * e.w / n))) < 0.1 else 0
                e.box(m, i * e.w / n, (low + 19.4) / 2, 0.06, 0.07, 19.4 - low, 0.12, "8f999b")
    entry(m, frontage(m, m.x + m.door[0], m.z + m.door[1], 4), 3.4)


def substation(m):
    # Stone block with round corners at the east end; loading hall behind it.
    stone, teal = "cfc3b1", "447c7a"
    block = m.rect(17.1, 0, 20.2, 22.6)
    hall = m.p.difference(m.rect(20, 0, 26, 30))
    turn = block.buffer(-2.2, join_style=2).buffer(2.2, quad_segs=4)
    if m.lod:
        m.block(turn, -9, 18.6, stone, ROOF)
    else:
        from elevations import recess

        garage = recess(m, local(m, 17.1, -11.3, "z", -1), 8.8, 2.5)
        m.block(turn.difference(garage), -9, 3.39, stone)
        m.block(turn, 3.39, 18.6, stone, ROOF)
        m.cap(turn.intersection(garage), 3.39, "776d60", down=True)
    for x in (9.5, 24.7):
        for z in (-8.8, 8.8):
            m.block(geo.Point(m.axis.xy(x, z)).buffer(2.3, quad_segs=5), 16, 20, stone, ROOF)
    # The long side of the service wing has four inset roll-up doors.
    e = max((e for e in edges(hall) if side(m, "z", -1)(e)), key=lambda e: e.w)
    bays = [Wall(*e.xy((i + 0.5) * e.w / 4), e.c, e.s) for i in range(4)]
    if m.lod:
        m.block(hall, -9, 11.2, stone, ROOF)
    else:
        pocket = geo.union_all([recess(m, bay, 5.3, 0.78) for bay in bays])
        m.block(hall.difference(pocket), -9, 6.23, stone)
        m.block(hall, 6.23, 11.2, stone, ROOF)
        m.cap(hall.intersection(pocket), 6.23, "786e62", down=True)
    coping(m, hall, 11.2, "bcae9c", 0.3, 0.08)
    for y in (3.6, 7.2, 18.2):
        belt(m, turn, y, 0.18, 0.05, "b89f86", 0.5)
    for f, w in (
        (local(m, 27.2, 0, "x", 1), 22.6),
        (local(m, 17.1, -11.3, "z", -1), 20.2),
        (local(m, 17.1, 11.3, "z", 1), 20.2),
    ):
        # Recessed bay: a dark splay around the glass, then its grid.
        f.box(m, 0, 12.4, 0.02, 8.6, 8.3, 0.1, "7d7468")
        f.box(m, 0, 12.1, 0.06, 7.7, 7.5, 0.1, teal)
        for s in (-1, 1):
            m.block(geo.Point(f.xy(s * 4.4, -0.15)).buffer(0.62, quad_segs=4), 8.2, 16.6, stone)
        for u in (-6.7, 6.7):
            f.box(m, u, 11.6, 0.03, 0.75, 9.6, 0.1, teal)
            f.box(m, u, 4.6, 0.03, 0.75, 3, 0.1, teal)
        f.box(m, 0, 5.4, 0.02, 6.6, 2.5, 0.1, "4f6b68")
        for u in (-1.2, 1.2):
            f.box(m, u, 5.4, 0.1, 0.5, 2.5, 0.3, stone)
        if not m.lod:
            for i in range(1, 6):
                f.box(m, -3.85 + 7.7 * i / 6, 12.1, 0.12, 0.09, 7.5, 0.08, "35504e")
            for j in range(1, 7):
                f.box(m, 0, 8.35 + 7.5 * j / 7, 0.12, 7.7, 0.09, 0.08, "35504e")
    for i, bay in enumerate(bays):
        if m.lod:
            face(m, bay, -2.65, 2.65, 0.32, 6.23, 0.06, "b7afa1")
            continue
        # The grade along the road is inferred. Extend shutters below zero.
        face(m, bay, -2.65, 2.65, -1.5, 6.23, -0.74, "e1ded5")
        for j in range(25):
            y = 6.07 - j * 0.29
            face(m, bay, -2.61, 2.61, y, y + 0.028, -0.72, "99978f")
        for u in (-2.58, 2.58):
            bay.box(m, u, 2.5, -0.66, 0.13, 7.43, 0.21, "969287")
        bay.box(m, 0, 6.28, 0.12, 5.86, 0.33, 0.58, "bfb39f")
        bay.box(m, 0, 6.09, 0.14, 5.51, 0.07, 0.42, "696358")
        for y in (7.19, 8.89):
            row(m, e, y, 1.23, [((i + 0.5) * e.w / 4 + u, 1.36) for u in (-1.51, 0, 1.51)], "green")
    # The stone tower has one deep, shaded service opening on this side.
    if not m.lod:
        f = local(m, 17.1, -11.3, "z", -1)
        face(m, f, -4.4, 4.4, -1.5, 3.39, -2.46, "373632")
        f.box(m, 0, -0.18, -1.24, 8.8, 0.38, 2.58, "89877e")
        for x in (-4.5, 4.5):
            f.box(m, x, 1.31, 0.31, 0.53, 4.37, 0.72, stone)
        f.box(m, 0, 3.54, 0.29, 9.52, 0.41, 0.88, stone)
        for x in (-2.8, -1.4, 0, 1.4, 2.8):
            f.box(m, x, 1.4, -2.38, 0.09, 3.85, 0.09, "585551")
    if not m.lod:
        for k in range(1, 12):
            for e in edges(turn):
                if k < 3 and side(m, "z", -1)(e):
                    continue
                if e.w > 5 and k * 1.55 < 18:
                    face(m, e, 0, e.w, k * 1.55, k * 1.55 + 0.025, 0.012, "a4998a")
    f = local(m, 27.2, 0, "x", 1)
    # web-google-01: shaded doorway between two short stone piers.
    f.box(m, 0, 1.75, 0.03, 5.4, 3.1, 0.12, "4a4742")
    for u in (-2.75, 2.75):
        f.box(m, u, 1.6, 0.5, 0.7, 3.5, 0.95, stone)
    portal(m, 27.42, 0, (1, 0), 0.31, 4)
    if not m.lod:
        m.doors.append(m.axis.pt(27.6, 0.31, 0))
    # Up-curved canopy.
    pts = [(-0.2, 3.5), (0.9, 3.35), (1.9, 3.5), (2.8, 3.95)]
    for (d0, y0), (d1, y1) in itertools.pairwise(pts):
        m.quad(f.pt(-4, y0, d0), f.pt(4, y0, d0), f.pt(4, y1, d1), f.pt(-4, y1, d1), "8d918d")
        m.quad(
            f.pt(-4, y0 + 0.2, d0),
            f.pt(4, y0 + 0.2, d0),
            f.pt(4, y1 + 0.2, d1),
            f.pt(-4, y1 + 0.2, d1),
            "a9ada8",
        )
        if not m.lod:
            for i in range(-4, 5):
                m.beam(f.pt(i, y0 - 0.04, d0), f.pt(i, y1 - 0.04, d1), 0.1, 0.065, "4d514f")
    f.box(m, 0, 4.05, 2.82, 8, 0.24, 0.1, "b5b8b2")


def energy(m):
    # Four rows above the raised west entrance; narrow openings north of it,
    # wide ones south. Other sides repeat the wide opening.
    wall = "875045"
    top = 15.4
    from elevations import recess

    f = local(m, -14.4, 9.6)
    cut = recess(m, f, 5.46, 3.24)
    m.block(m.p.difference(cut), -9, 4.16, wall)
    m.block(m.p, 4.16, top, wall, ROOF)
    coping(m, m.p, top, "4a4643", 0.18, 0.08)
    levels = [1.01 + 3.6 * i for i in range(4)]
    west = side(m, "z", 1)
    for e in edges(m.p.simplify(0.05)):
        if e.w < 3:
            continue
        for y in levels:
            if west(e) and e.w > 20:
                at = (f.x - e.x) * e.c + (f.z - e.z) * e.s
                left = [(at - 3.45 - 1.75 * i, 1) for i in range(4)][::-1]
                right = [(at + 4.95 + 3.35 * i, 1.95) for i in range(20)]
                row(m, e, y + 0.75, 1.95, left + right, "red")
            elif y == levels[0] and (west(e) or e.c > 0.8):
                # The curb rises 2.65 m above the door datum at the south end.
                face(m, e, 0, e.w, 0, 2.98, 0.02, "89665b")
                row(m, e, 3.11, 0.89, evenly(e.w, 3.35, 1.95), "red")
            else:
                row(m, e, y + 0.75, 1.95, evenly(e.w, 3.35, 1.95), "red")
    # Entrance bay: a shadowed recess with pale balconies between brick cheeks.
    f.box(m, 0, 9.9, 0.03, 2.9, 10.6, 0.08, "6e382d")
    for j in range(1, 4):
        row(m, Wall(*f.xy(-2, 0.05), f.c, f.s, 4), levels[j] + 0.75, 1.9, [(2, 1.5)], "red")
        f.box(m, 0, levels[j] - 0.1, 0.32, 2.9, 0.42, 0.6, "c7c3b8")
    for u in (-1.75, 1.75):
        f.box(m, u, 9.8, 0.3, 0.6, 11.2, 0.6, wall)
    f.box(m, 0, 4.25, -1.28, 5.6, 0.34, 3.98, "c7c3b8")
    lobby = Wall(*f.xy(0, -2.92), f.c, f.s)
    entry(m, lobby, 3, 1.01, 0, True, sign=False)
    if not m.lod:
        f.box(m, 3.48, 2.29, 0.09, 1.24, 0.59, 0.24, "354855")
        lettering(m, f, "135", 3.48, 2.29, 0.25, 0.32, "eceadf")
    for s in (-1, 1):
        lobby.box(m, s * 2.22, 0.37, 1.26, 0.42, 1.43, 2.86, "c4c1b8")
    m.beam(f.pt(6.62, 0, 0.1), f.pt(6.62, top, 0.1), 0.12, 0.12, "43393a")


def pharmacy5(m):
    # Orange brick. Paired openings share a pale lintel and sill course;
    # pilasters stand between the pairs. Ground row is barred.
    wall, pale = "bd8064", "b9b8b2"
    top = 18.4
    shell(m, m.p, top, wall)
    coping(m, m.p, top, pale, 0.3, 0.14)
    levels = [0.72 + 3.6 * i for i in range(5)]
    for e in edges(m.p.simplify(0.05)):
        if e.w < 3.5:
            continue
        n = max(1, round(e.w / 6.1))
        pitch = e.w / n
        for j, y in enumerate(levels):
            items = [((i + 0.5) * pitch + s * 1.3, 2.05) for i in range(n) for s in (-1, 1)]
            # The road side is level with the door; the older survey buries it.
            x, z = e.xy(e.w / 2)
            across = (z - m.axis.z) * m.axis.c - (x - m.axis.x) * m.axis.s
            open_ = across > 2 and e.c * m.axis.c + e.s * m.axis.s > 0.8 and j < 2
            if open_ and not m.lod:
                style = "orange" if j else "barred"
                for u, w in items:
                    m.instance(("hole", style, 0), lambda style=style: hole(style), e, u, y + 1.15, 0, w, 1.6)
            else:
                row(m, e, y + 1.15, 1.6, items, "orange" if j else "barred")
            if not m.lod:
                for i in range(n):
                    x = e.xy((i + 0.5) * pitch, 0.6)
                    from build import elevation

                    if not open_ and elevation(m.x + x[0], m.z + x[1]) - m.grade() + 0.25 > y + 1.15:
                        continue
                    e.box(m, (i + 0.5) * pitch, y + 2.85, 0.08, pitch - 0.62, 0.16, 0.2, pale)
                    e.box(m, (i + 0.5) * pitch, y + 1.07, 0.08, pitch - 0.62, 0.16, 0.2, pale)
        for i in range(n + 1):
            u = min(max(i * pitch, 0.25), e.w - 0.25)
            if not m.lod and not (abs(e.xy(u)[0]) < 0 or m.cut.intersects(geo.Point(e.xy(u)).buffer(0.4))):
                e.box(m, u, top / 2 - 2, 0.06, 0.45, top + 4, 0.16, wall)
        # web-google-01: barred lights in the lower storey too, where the road falls away.
        low = []
        for i in range(n):
            x, z = e.xy((i + 0.5) * pitch)
            if (z - m.axis.z) * m.axis.c - (x - m.axis.x) * m.axis.s > 9:
                low += [((i + 0.5) * pitch + s * 1.3, 2.05) for s in (-1, 1)]
        for u, w in low if not m.lod else ():
            m.instance(("hole", "barred", 0), lambda: hole("barred"), e, u, -1.15, 0, w, 1.5)
    # Door on the wing's return, beside the inner corner, under a maroon hood.
    f = local(m, 6.1, 4.7, "x", -1)
    entry(m, f, 1.9, 0.72, 0, False)
    f.box(m, 0, 3.75, 0.75, 2.9, 0.75, 1.6, "5a2f3a")
    f.box(m, 5.2, 7.3, 0.12, 2.8, 1.3, 0.12, "2f62a8")
    lettering(m, f, "142", 5.2, 7.3, 0.22, 0.78, "f0d9a0")
    if not m.lod:
        m.doors.append(m.axis.pt(3, 0.72, 3.1))


def towing(m):
    # Long towing tank hall: two brick storeys over a pale framed base.
    wall, pale = "5e4a40", "c3bba9"
    top = 13.2
    shell(m, m.p, top, wall)
    coping(m, m.p, top, "a5a196", 0.2, 0.08)
    f = frontage(m, m.x + m.door[0], m.z + m.door[1], 5)
    door = f
    for e in edges(m.p.simplify(0.08)):
        if e.w < 4:
            continue
        n = max(1, round(e.w / 6.4))
        pitch = e.w / n
        bay = None
        u = (f.x - e.x) * e.c + (f.z - e.z) * e.s
        if 0 < u < e.w and geo.Point(e.xy(u)).distance(geo.Point(f.xy(0))) < 0.3:
            # The surveyed point falls on a pier: the door takes the paved bay beside it.
            bay = min(n - 1, round(u / pitch))
            door = Wall(*e.xy((bay + 0.5) * pitch), e.c, e.s)
        e.box(m, e.w / 2, 5.95, 0.12, e.w + 0.2, 0.36, 0.42, pale)
        e.box(m, e.w / 2, 5.05, 0.02, e.w, 1.45, 0.12, "b8b1a0")
        if not m.lod:
            e.box(m, e.w / 2, 3.15, 0.08, e.w, 0.24, 0.26, pale)
            for i in range(n + 1):
                u = min(max(i * pitch, 0.3), e.w - 0.3)
                e.box(m, u, 1.9, 0.16, 0.55, 7.8, 0.36, pale)
                if 0 < i < n:
                    e.box(m, u, 9.6, 0.1, 0.13, 7.4, 0.15, "c9c9c4")
        items = [((i + 0.5) * pitch + s * 1.35, 1.95) for i in range(n) for s in (-1, 1)]
        for y in (6.85, 10.05):
            row(m, e, y, 1.75, items, "tank")
        row(m, e, 1.0, 1.95, [((i + 0.5) * pitch, pitch - 1.1) for i in range(n) if i != bay], "tankbar")
    entry(m, door, 2.7)


def gsis(m):
    # Low white hall (140) at the south, five storeys with blue bands (140-1)
    # to its north. Which survey wing carries which number is an estimate.
    low = m.p.intersection(m.rect(37, 0, 33.5, 46))
    high = m.p.difference(m.rect(37, 0, 33.6, 46))
    white, blue = "deddd6", "42627c"
    core = low.buffer(-1.6, join_style=2)
    m.block(core, -9, 3.7, "66777a")
    m.block(low, 3.7, 11.3, white)
    m.block(low.buffer(0.35, join_style=2), 11.3, 13.2, "e4e3dc", ROOF)
    belt(m, low.buffer(0.35, join_style=2), 11.25, 0.16, 0.06, "3e4347")
    for e in edges(low.simplify(0.05)):
        if e.w > 4:
            for y in (4.7, 8.35):
                row(m, e, y, 2.05, evenly(e.w, 3.6, 2.35), "deep")
            for i in range(1, int(e.w / 6)):
                u = i * e.w / int(e.w / 6)
                if not m.cut.intersects(geo.Point(e.xy(u, -0.5)).buffer(0.5)):
                    e.box(m, u, -2.6, -0.5, 0.5, 12.8, 0.5, "cfcec7")
    if not m.lod:
        for e in edges(core):
            for i in range(1, int(e.w / 2.3)):
                e.box(m, i * 2.3, 1.85, 0.05, 0.1, 3.7, 0.1, "b9c0bf")
    grey = "c6c3ba"
    top = 18.8
    shell(m, high, top, grey)
    coping(m, high, top, "aeaba2", 0.3, 0.1)
    for e in edges(high.simplify(0.2)):
        if e.w < 5:
            continue
        end = e.w < 18
        n = max(1, round(e.w / 5.4))
        for j in range(5):
            y = 0.2 + 3.7 * j
            if end:
                row(m, e, y + 0.9, 2.2, [(e.w * 0.5, 1.9)], "deep")
                continue
            row(m, e, y + 0.8, 2.45, [((i + 0.5) * e.w / n, e.w / n - 1) for i in range(n)], "slit")
        for y in (4, 11.4) if end else (3.8, 11.2, 18.4):
            e.box(m, e.w / 2, y, 0.08, e.w * (0.72 if end else 1), 0.32, 0.18, blue)
        if not m.lod:
            for i in range(n + 1):
                e.box(
                    m, min(max(i * e.w / n, 0.2), e.w - 0.2), 7, 0.08, 0.3, 23.4, 0.2, grey if i % 2 else blue
                )
            for k in range(1, 15):
                face(m, e, 0, e.w, 1.24 * k, 1.24 * k + 0.02, 0.014, "9d9a92")
    f = local(m, 22.8, 5.7, "x", -1)
    f.box(m, 0, 4, 1.9, 9.4, 0.9, 4.2, "a7adaf")
    f.box(m, 0, 3.5, 2, 9.8, 0.16, 4.5, "d2d2cc")
    for u in (-4, 4):
        m.block(geo.Point(f.xy(u, 3.4)).buffer(0.26, quad_segs=3), -4, 3.5, "b9bdbb")
    for s in range(6 if not m.lod else 0):
        # Barrel skylight over the canopy.
        from math import cos, pi, sin

        a, b = (s * pi / 6, (s + 1) * pi / 6)
        m.quad(
            f.pt(3 * cos(a), 4.45 + 1.1 * sin(a), 0.1),
            f.pt(3 * cos(b), 4.45 + 1.1 * sin(b), 0.1),
            f.pt(3 * cos(b), 4.45 + 1.1 * sin(b), 3.4),
            f.pt(3 * cos(a), 4.45 + 1.1 * sin(a), 3.4),
            "7fa3a8",
        )
    # Glass vestibule between the recessed wall and the doors, white framed.
    f.box(m, 0, 1.55, -0.9, 5.5, 3.1, 1.62, "3e585e")
    for u in (-2.72, 2.72) if not m.lod else ():
        for d in (-1.5, -0.75):
            f.box(m, u, 1.55, d, 0.12, 3.1, 0.1, "e6e8e5")
    entry(m, f, 5, sign=False)
    lettering(m, f, "GRADUATE SCHOOL", 0, 3.14, 1.04, 0.15, "33373a")
    if not m.lod:
        m.doors.append(f.pt(0, 0, 0.41))
    if not m.lod:
        for i in range(1, 16):
            f.box(m, -4.7 + i * 0.5875, 4, 4.02, 0.045, 0.86, 0.07, "8d9395")
        f.box(m, -3.85, 4.02, 4.05, 0.66, 0.74, 0.09, "e9e8e3")
        f.box(m, -3.85, 4.0, 4.1, 0.36, 0.5, 0.05, "b0202c")
    lettering(m, f, "GSIS", -2.1, 4.02, 4.1, 0.56, "343b42")
    lettering(m, f, "국제대학원", 1.75, 4.02, 4.1, 0.62, "343b42")
    g = local(m, 29, 20.45)
    lettering(m, g, "140", -4, 12.3, 0.12, 1.2, "7b8589")


def vaccine(m):
    # Long wall with the glazed hall faces the road to the north (-z); web-google-01
    # is taken from the west: louvred corner, glazed notch, IVI tower, garage.
    stone, glass, fin = "d3d3cd", "4f86a0", "bcc9cd"
    top = 16.6
    a = m.axis

    def at(e, u):
        x, z = e.xy(u)
        return a_local(a, x, z)

    porch = m.rect(-14, -23, 31, 7).intersection(m.p)
    # web-naver-01: the glazed hall sits well behind the wall plane, held by a
    # white frame whose jambs and head stand forward.
    hall = m.rect(10.5, -23.6, 15.4, 3.6)
    m.block(m.p, -9, 0, stone)
    m.block(m.p.difference(porch).difference(hall), 0, 4.4, stone)
    m.block(m.p.difference(hall), 4.4, 12.9, stone, underside=False)
    m.block(m.p, 12.9, top, stone, ROOF)
    coping(m, m.p, top, "e0e0da", 0.4, 0.08)
    # Aerial: a louvred attic behind the notch, green terraces before and beside
    # it at two levels, and an open frame over the light court.
    attic = m.p.buffer(-4.2, join_style=2).intersection(m.rect(-15, 0, 40, 40))
    m.block(attic, top, 20.6, "b3b8b6", "7d8583")
    m.cap(m.p.buffer(-0.4, join_style=2), top + 0.45, "7fac8c")
    range_ = m.p.intersection(m.rect(25, 9.4, 40, 9.6)).buffer(-0.3, join_style=2)
    m.block(range_, top, top + 2.6, stone, "7fac8c")
    m.slab(12, top + 0.5, -3.2, 17, 0.4, 7, "46525a")
    for x in range(4, 21, 4) if not m.lod else ():
        m.slab(x, top + 1.9, -3.2, 0.35, 0.35, 8, "e6e7e3")
    for z in (-7, 0.6) if not m.lod else ():
        m.slab(12, top + 1.9, z, 17.4, 0.35, 0.35, "e6e7e3")
        for x in (4, 20):
            m.slab(x, top + 1, z, 0.35, 1.8, 0.35, "e6e7e3")
    tower = m.p.intersection(m.rect(-41, 8, 14, 17))
    m.block(tower, top, 22, stone, ROOF)
    for e in edges(m.p.simplify(0.1)):
        if e.w < 5:
            continue
        x, z = at(e, e.w / 2)
        notch = -37 < x < -20 and -17 < z < 0
        west = x < -36
        if notch:
            for y, h in ((1, 3), (5.2, 3.1), (9.2, 2.3), (13, 2)):
                row(m, e, y, h, [(e.w / 2, e.w - 1.4)], "strip")
            continue
        if west:
            continue
        for j in range(3):
            y = 5.6 + 3.7 * j
            spots = [s for s in evenly(e.w, 3.2, 1.55) if not (z < -20 and 2 < at(e, s[0])[0] < 21 and j < 2)]
            row(m, e, y, 1.75, spots, "stone")
        if z > -20:
            row(m, e, 1.2, 2.6, evenly(e.w, 7.2, 5.4), "strip")
        if not m.lod:
            for k in range(1, 14):
                # Panel joints stop at the jambs of the open porch.
                runs = [(0, e.w)]
                if z < -20 and 1.2 * k < 4.4:
                    s = sorted((g - x) * (e.c * a.c + e.s * a.s) + e.w / 2 for g in (-29.5, 1.5))
                    runs = [(0, s[0]), (s[1], e.w)]
                for l, r in runs:
                    if min(r, e.w) - max(l, 0) > 0.1:
                        face(m, e, max(l, 0), min(r, e.w), 1.2 * k, 1.2 * k + 0.02, 0.014, "aaaba6")
    if not m.lod:
        for e in edges(attic):
            for k in range(1, 7):
                e.box(m, e.w / 2, top + 0.55 * k, 0.05, e.w, 0.05, 0.08, "8f9694")
            for i in range(1, int(e.w / 2)):
                e.box(m, i * 2, top + 2, 0.05, 0.05, 4, 0.08, "8f9694")

    def louvred(f, u, w, lo, hi, d=0.1):
        f.box(m, u, (lo + hi) / 2, d, w, hi - lo, 0.2, glass)
        if not m.lod:
            for j in range(int((hi - lo) / 0.8) + 1):
                f.box(m, u, lo + j * 0.8, d + 0.2, w + 0.1, 0.09, 0.26, fin)

    north = local(m, 0, -24.55, "z", -1)
    # Hall three storeys high beside the entrance porch.
    glazed = local(m, 10.5, -21.8, "z", -1)
    louvred(glazed, 0, 15.4, 0.45, 12.9)
    for i in range(1, 8 if not m.lod else 0):
        glazed.box(m, -7.7 + 1.925 * i, 6.7, 0.22, 0.08, 12.4, 0.14, fin)
    # local() on the -z side runs u against x.
    for u, w in ((-1.75, 1.9), (-19.4, 2.2)):
        north.box(m, u, 6.75, -0.2, w, 13.5, 2.6, "e0e0da")
    north.box(m, -10.55, 13.35, -0.2, 19.5, 0.95, 2.6, "e0e0da")
    for i in range(2):
        north.box(m, -10.5, 0.02 + 0.2 * i, 2.1 - 0.6 * i, 21 - 1.2 * i, 0.5, 2.6, "c4c3bb")
    for x in (-28, -21, -14, -7):
        m.slab(x, 2.2, -24, 1, 4.4, 1, stone)
    inner = local(m, -14, -19.5, "z", -1)
    inner.box(m, 0, 2.2, 0.06, 30, 4.3, 0.1, "5b757c")
    if not m.lod:
        for i in range(16):
            inner.box(m, -15 + 2 * i, 2.2, 0.13, 0.09, 4.3, 0.1, "dfe2df")
    # Three broad steps lift the porch floor to the threshold.
    for i in range(3):
        m.block(porch.difference(m.rect(-14, -24.6, 40, 1.4 + 0.7 * i)), 0.15 * i, 0.15 * (i + 1), "c4c3bb")
    portal(m, -3, -19.6, (0, -1), 0.45, 5)
    if not m.lod:
        m.doors.append(m.axis.pt(-3, 0.45, -19.8))
    louvred(local(m, -37.45, -20.2, "x", -1), 0.4, 7.6, 5, 15.8)
    # Tower wall: boxed bay window with the terrace and its garage below.
    west = local(m, -45.6, 9, "x", -1)
    west.box(m, 0.5, 10.6, 0.2, 9.4, 10.4, 2.6, "dfdfd9")
    west.box(m, 0.5, 10.4, 1.55, 8, 8.8, 0.12, "3f7fa8")
    if not m.lod:
        for i in range(5):
            west.box(m, -3.5 + 2 * i, 10.4, 1.64, 0.08, 8.8, 0.08, "c5d0d3")
        for y in (8.4, 12.6):
            west.box(m, 0.5, y, 1.64, 8, 0.08, 0.08, "c5d0d3")
    m.slab(-49, 0.2, 9, 7, 9.4, 13, "c9c9c2")
    m.slab(-49, 5.05, 9, 7.3, 0.35, 13.3, "e0e0da")
    m.slab(-52.52, 2.4, 9.5, 0.1, 3.7, 7.5, "3b4143")
    if not m.lod:
        for i in range(8):
            m.slab(-52, 9.6, 3.2 + 1.6 * i, 0.09, 9.2, 0.09, "b5b7b7")
    lettering(m, west, "IVI", -2.2, 19.3, 1.0, 1.5, "3d6d9a")


def a_local(a, x, z):
    dx, dz = x - a.x, z - a.z
    return dx * a.c + dz * a.s, dz * a.c - dx * a.s


def science251(m):
    # Six storeys on tall columns, brick and window bands with pale piers.
    # The round lecture hall reaches only the third floor.
    brick, pale = "6b4a43", "c9ccca"
    slab = m.p.intersection(m.rect(0, -7.9, 72, 21.4))
    drum = geo.Point(m.axis.xy(19.6, 5.6)).buffer(12.2, quad_segs=6).intersection(m.p.buffer(0.6))
    core = slab.buffer(-2.6, join_style=2).difference(m.cut)
    m.block(core, -9, 0, "8d8a84")
    m.block(core, 0, 4.6, "64767b")
    m.block(slab, 4.6, 22.8, brick, ROOF)
    coping(m, slab, 22.8, "7b4a3d", 0.5, 0.05)
    for e in edges(slab):
        if e.w < 3:
            continue
        n = max(1, round(e.w / 5.8))
        for j in range(5):
            y = 4.6 + 3.64 * j
            if m.lod:
                if j % 2 == 0 and e.w > 8:
                    face(m, e, 0.3, e.w - 0.3, y + 1.4, y + 3.1, 0.05, "7f9298")
                continue
            face(m, e, 0, e.w, y + 1.35, y + 3.1, 0.03, "9aa1a5")
            row(m, e, y + 1.4, 1.65, [((i + 0.5) * e.w / n, e.w / n - 1.3) for i in range(n)], "ribbon25")
        for i in range(n + 1):
            u = min(max(i * e.w / n, 0.6), e.w - 0.6)
            if not m.cut.intersects(geo.Point(e.xy(u, -0.6)).buffer(0.6)):
                e.box(m, u, -2.2, -0.6, 0.9, 13.6, 0.9, pale)
    for x in (-27, 9):
        m.slab(x, 25.2, -9, 9, 4.8, 7, "b0b1ab")
    m.block(drum.difference(m.cut), -9, 8.4, "96705c", "a3a49d")
    m.block(drum.buffer(0.25), 8.4, 9, "c9c8c0", "a3a49d")
    for e in edges(drum):
        if e.w < 1:
            continue
        face(m, e, 0, e.w, 5.4, 7.5, 0.04, "5d8088")
        e.box(m, e.w / 2, 5.3, 0.06, e.w, 0.16, 0.2, pale)
        if not m.lod:
            e.box(m, 0.1, 6.45, 0.06, 0.2, 2.1, 0.12, pale)
            face(m, e, e.w / 2 - 0.4, e.w / 2 + 0.4, 1.8, 2.6, 0.04, "4c5f64")
    f = local(m, 20, -18.45, "z", -1)
    lettering(m, f, "25-1", 0, 22, 0.16, 0.9, IVORY)
    entry(m, frontage(m, m.x + m.door[0], m.z + m.door[1], 5, core), 4)


def tile_end():
    m = Mesh()
    e = Wall(0, 0, 1, 0)
    face(m, e, -0.16, 0.16, -0.06, 0.2, 0.1, "35312f")
    m.quad(
        e.pt(-0.16, 0.2, 0.1), e.pt(0.16, 0.2, 0.1), e.pt(0.1, 0.24, -0.3), e.pt(-0.1, 0.24, -0.3), "35312f"
    )
    return m


def ridge(m, box, h, rise, tile, wall, eave=IVORY):
    """Pitched roof over a local rectangle, ridge along its longer side."""
    x0, x1, z0, z1 = box
    flip = z1 - z0 > x1 - x0
    if flip:
        x0, x1, z0, z1 = z0, z1, x0, x1

    def pt(x, y, z):
        return m.axis.pt(z, y, x) if flip else m.axis.pt(x, y, z)

    c = (z0 + z1) / 2
    lap = 0.45 * rise / ((z1 - z0) / 2)
    for a in (x0, x1):
        m.quad(pt(a, h, z0), pt(a, h, z1), pt(a, h + rise, c), pt(a, h + rise, c), wall)
    a, b = x0 - 0.35, x1 + 0.35
    for z, s in ((z0, -1), (z1, 1)):
        edge = z + s * 0.45
        m.quad(pt(a, h - lap, edge), pt(b, h - lap, edge), pt(b, h + rise, c), pt(a, h + rise, c), tile)
        if not m.lod:
            m.quad(
                pt(a, h - lap - 0.2, edge),
                pt(b, h - lap - 0.2, edge),
                pt(b, h - lap, edge),
                pt(a, h - lap, edge),
                eave,
            )
            if tile == "55504d":
                # Round tile ends along the eaves (922/web-naver-01).
                n = round((b - a) / 0.62)
                for i in range(n):
                    x = a + (i + 0.5) * (b - a) / n
                    p, q = pt(x - 0.15, 0, edge)[::2], pt(x + 0.15, 0, edge)[::2]
                    end = Wall(*pt(x, 0, edge)[::2], (q[0] - p[0]) / 0.3, (q[1] - p[1]) / 0.3)
                    m.instance("tile", tile_end, end, 0, h - lap - 0.02, 0, 1, 1)
            for t in (a, b):
                m.beam(pt(t, h - lap - 0.1, edge), pt(t, h + rise - 0.1, c), 0.24, 0.14, eave)


def wings(m):
    """Local rectangles of a slab made of two offset halves."""
    a = m.axis
    pts = [
        ((x - a.x) * a.c + (z - a.z) * a.s, -(x - a.x) * a.s + (z - a.z) * a.c)
        for x, z in m.p.simplify(0.4).exterior.coords
    ]
    k = 0 if m.w >= m.d else 1
    size = max(m.w, m.d)
    mids = [q[k] for q in pts if abs(q[k]) < size * 0.3]
    out = []
    split = sum(mids) / len(mids) if mids else None
    for sign in (-1, 1) if mids else (0,):
        ends = [q[1 - k] for q in pts if (q[k] - (split or 0)) * (sign or q[k] or 1) > size * 0.1]
        lo, hi = (-size / 2, size / 2) if not sign else (-size / 2, split) if sign < 0 else (split, size / 2)
        box = (lo, hi, min(ends), max(ends))
        out.append(box if k == 0 else (box[2], box[3], box[0], box[1]))
    return out


def family_glazing(shade):
    # Shallow aluminium frame around recessed balcony glazing, with varying blinds.
    m = Mesh()
    e = Wall(0, 0, 1, 0)
    face(m, e, -0.5, 0.5, 0, 1, 0.032, "5e9591" if shade else "527b78")
    if shade:
        face(m, e, -0.48, 0.11, 0.37 if shade == 1 else 0.13, 0.98, 0.05, "9ac5b9")
    for x in (-0.49, -0.18, 0.14, 0.49):
        face(m, e, x - 0.012, x + 0.012, 0, 1, 0.094, "e2e2d9")
    for y in (0.04, 0.35, 0.97):
        face(m, e, -0.5, 0.5, y - 0.014, y + 0.014, 0.098, "dfdfd6")
    for x in (-0.51, 0.51):
        m.quad(e.pt(x, 0, 0), e.pt(x, 1, 0), e.pt(x, 1, 0.25), e.pt(x, 0, 0.25), "80594b")
    e.box(m, 0, -0.04, 0.15, 1.11, 0.09, 0.37, "dedcd4")
    for y in (0.22, 0.39):
        face(m, e, -0.49, 0.49, y, y + 0.018, 0.23, "515f5a")
    if shade == 2:
        e.box(m, 0.32, 0.17, 0.22, 0.24, 0.23, 0.37, "cccac3")
        for j in range(4):
            face(m, e, 0.23, 0.41, 0.1 + j * 0.037, 0.118 + j * 0.037, 0.415, "595d5a")
    return m


def family(m):
    # Married housing: brick gables without openings, glazed balconies over
    # white slabs, and stair bays with round windows. Tiled pitched roof.
    wall = "684a3d"
    lo, dy = 0.35, 3.25
    if m.n != "935":
        # The tiles and 931/web-naver-01 show two halves slipped past each other.
        flip = m.d > m.w
        length, depth = max(m.w, m.d), min(m.w, m.d) - 4.6
        sign = -1 if m.n in ("931", "933", "934") else 1
        halves = []
        for s in (-1, 1):
            u, v = s * length / 4, s * sign * 2.3
            halves.append(
                m.rect(*((v, u, depth, length / 2 + 0.02) if flip else (u, v, length / 2 + 0.02, depth)))
            )
        m.p = geo.union_all(halves)
    h = lo + dy * m.count + 0.35
    shell(m, m.p, h, wall)
    if m.lod:
        for e in edges(m.p):
            if e.w > 20:
                for j in range(m.count):
                    face(m, e, 0.8, e.w - 0.8, lo + j * dy + 0.4, lo + (j + 1) * dy - 0.3, 0.05, "6d8480")
    for box in wings(m):
        ridge(m, box, h, 0.23 * min(box[1] - box[0], box[3] - box[2]), "a65f42", wall)
    door = geo.Point(m.door)
    for e in edges(m.p.simplify(0.03)):
        if e.w < 14 or m.lod or abs(e.c * m.axis.c + e.s * m.axis.s) < 0.7 and m.w > m.d:
            continue
        if m.d > m.w and abs(e.c * m.axis.c + e.s * m.axis.s) > 0.7:
            continue
        n = round(e.w / 3.75)
        w = e.w / n
        for i in range(n):
            u = (i + 0.5) * w
            stair = i % 4 == 1
            near = door.distance(geo.Point(e.xy(u))) < 3.2
            # Keep the step in the road-side apron below the first sill.
            road = m.n == "932" and e.c > 0.8
            if stair:
                e.box(m, u, h / 2, 0.29, w - 0.13, h, 0.67, "745142")
                e.box(m, u, h, 0.33, w, 0.18, 0.81, IVORY)
            for j in range(m.count):
                y = lo + j * dy
                if stair:
                    if j < m.count - 1:
                        m.instance("porthole", lambda: porthole(28), e, u, y + dy * 0.98, 0.633, 1.25, 1.25)
                    continue
                if j == 0 and (near or (road and abs(m.x + e.xy(u)[0] - 570) < 3.2)):
                    continue
                sill = 1.95 if road and not j else y + 0.3
                if not j and m.n == "935":
                    sill = 1.23
                shade = (i * 7 + j * 5 + i * j) % 3
                m.instance(
                    ("balcony", shade),
                    lambda shade=shade: family_glazing(shade),
                    e,
                    u,
                    sill,
                    0,
                    w - 0.65,
                    y + 2.85 - sill,
                )
    if m.n == "932":
        f = frontage(m, 570.1, -743.5, 5)
        f.box(m, 0, 2.42, 0.35, 4.9, 3.24, 1, "4c4442")
        entry(m, f, 3.5, depth=-0.94, grade=0.85, sign=False)
        f.box(m, 0, 0.28, 1, 4.95, 1.14, 2, "a4a198")
        f.box(m, 0, 4.16, 1.06, 5.18, 0.25, 2.39, IVORY)
        lettering(m, f, m.n, 0, 4.16, 2.32, 0.21, "383634")
    elif m.lod and m.n == "931":
        f = frontage(m, m.x + m.door[0], m.z + m.door[1], 5.36)
        distant_entry(m, f, 4.9, -0.19)
        f.box(m, 0, 3.2, 0.85, 5.5, 0.27, 2, IVORY)
    else:
        m.entry()


def porthole(segments=12):
    from math import cos, pi, sin

    m = Mesh()
    for r, z, col in ((0.5, 0.03, "c9c4b8"), (0.4, 0.05, "5f7f82")):
        for i in range(segments):
            a, b = 2 * pi * i / segments, 2 * pi * (i + 1) / segments
            m.quad((0, 0, z), (r * cos(a), r * sin(a), z), (r * cos(b), r * sin(b), z), (0, 0, z), col)
    m.box(0, 0, 0.06, 0.78, 0.05, 0.03, "c9c4b8")
    return m


def panel_halls(m):
    # 41 is clad in grey metal; 45 and 47 are bare concrete (rv-naver-2025-09).
    wall = {"41": "a4a8ab", "45": "a3a29c", "47": "8f8e88"}[m.n]
    h = 3.8 + 3.6 * (m.count - 1) + 0.9
    shell(m, m.p, h, wall)
    coping(m, m.p, h, "8f9496", 0.18, 0.08)
    levels = [3.7 * j for j in range(m.count)]
    short = side(m, "x", 1)
    if m.n == "45":
        # Terracotta courses at the first floor and the eaves.
        for y in (3.45, h - 0.55):
            belt(m, m.p, y, 0.62, 0.05, "a87862")
    punch(
        m,
        m.p,
        levels,
        1.15,
        1.6,
        5.6,
        1.25,
        "strip",
        group=3,
        gap=0.12,
        least=5,
        only=lambda e: (
            not ((m.n == "41" and short(e)) or (m.n == "47" and (side(m, "z", 1)(e) or side(m, "x", -1)(e))))
        ),
    )
    if not m.lod:
        rise, bay, line = (0.95, 2.8, "7c8184") if m.n == "41" else (1.85, 3.7, "7d7c76")
        for e in edges(m.p):
            for k in range(1, int(h / rise) + 1):
                face(m, e, 0, e.w, k * rise, k * rise + 0.025, 0.014, line)
            for i in range(1, int(e.w / bay) + 1):
                face(m, e, i * bay, i * bay + 0.025, 0, h, 0.014, line)
    if m.n == "41":
        # web-google-01: a capped, windowless shaft separates the short
        # banks of aluminium sashes. The end it stands on is an estimate; the
        # plain door with its thin canopy takes the corner beside it.
        gable = next(e for e in edges(m.p) if short(e))
        e = Wall(*gable.xy(gable.w / 2), gable.c, gable.s)
        for y in (1.02, 5.13):
            for u, count in ((-3.83, 2), (3.2, 4)):
                face(m, e, u - count * 0.54, u + count * 0.54, y, y + 1.94, 0.06, "73919a")
                if not m.lod:
                    for j in range(count + 1):
                        e.box(m, u + (j - count / 2) * 1.08, y + 0.97, 0.11, 0.09, 1.94, 0.14, "deded8")
                    for level in (y, y + 1.94):
                        e.box(m, u, level, 0.1, count * 1.08 + 0.08, 0.08, 0.19, "d9d9d4")
        e.box(m, -0.67, 1.82, -0.76, 2.24, 18.4, 2.54, "b9bcbd")
        e.box(m, -0.67, 11.06, -0.76, 2.33, 0.13, 2.61, "92999b")
        e.box(m, 0, 8.12, 0.08, 12.42, 0.48, 0.24, "949d9f")
        if not m.lod:
            for j in range(1, 12):
                e.box(m, -0.67, j * 0.95, 0.51, 2.23, 0.024, 0.04, "8f9290")
        entry(m, local(m, 13.4, 6.12), 1.9, verified=True)
        return
    if m.n == "47":
        # The observation hall has a concrete fin at the south end,
        # deep bands of silver sash on the road side, and a solid stair bay.
        m.slab(-7, h / 2 - 3, 4.6, 4.4, h + 8, 3.6, "8a8983")
        m.slab(-11.3, 3.64, 0.21, 1.56, 19.4, 0.39, "8a8983")
        for f, left, right, pitch in (
            (local(m, 0, 6.3), -4.86, 10.72, 1.36),
            (local(m, -11.28, 0, "x", -1), -5.86, -0.37, 1.14),
            (local(m, -11.28, 0, "x", -1), 0.69, 5.87, 1.22),
        ):
            width = right - left
            for k in range(3):
                y = k * 3.7
                end = right if k or width < 10 else 5.1
                face(m, f, left, end, y + 0.6, y + 3.13, 0.05, "718993")
                if m.lod:
                    continue
                for level in (0.59, 2.68, 3.14):
                    f.box(m, (left + end) / 2, y + level, 0.13, end - left, 0.1, 0.19, "c6cbca")
                count = round((end - left) / pitch)
                for j in range(count + 1):
                    f.box(m, left + j * (end - left) / count, y + 1.87, 0.19, 0.09, 2.59, 0.24, "d2d5d1")
                f.box(m, (left + right) / 2, y + 3.55, 0.24, width + 0.16, 0.46, 0.62, "c7c9c6")
            if not m.lod:
                for u in (left, right):
                    f.box(m, u, 7.75, 0.29, 0.19, 8.34, 0.71, IVORY)
        if not m.lod:
            for x in (-8.56, -5.47):
                m.slab(x, 1.26, 6.64, 0.95, 0.83, 0.62, "858885")
                m.slab(x, 1.26, 6.99, 0.79, 0.65, 0.1, "484e4e")
            for i in range(3):
                m.slab(-7, 1.9 + 3.6 * i, 6.42, 0.7, 1.7, 0.1, "5a6e76")
    m.entry()


def corps(m):
    # 18 and 19: red-brown brick with separate windows and a glazed stair bay.
    wall = {"18": "87574a", "19": "825448"}[m.n]
    h = 3.65 * m.count + 0.9
    shell(m, m.p, h, wall)
    coping(m, m.p, h, "c9c6bc", 0.35, 0.22)
    long = side(m, "z", 1)
    for e in edges(m.p.simplify(0.05)):
        if e.w < 5:
            continue
        for j in range(m.count):
            y = 3.65 * j
            row(m, e, y + 1.15, 1.75, evenly(e.w, 3.2, 1.75), "white")
            if j < 2 and e.w > 20 and not m.lod:
                for u, w in evenly(e.w, 3.2, 1.75):
                    e.box(m, u, y + 0.62, 0.03, w, 0.9, 0.1, "d4d1c7")
        if long(e) and e.w > 20:
            u = e.w * 0.3
            e.box(m, u, h / 2 + 1.6, 0.35, 5.6, h - 3.4, 0.8, "6b8a94")
            for i in range(5 if not m.lod else 0):
                e.box(m, u - 2.8 + 1.4 * i, h / 2 + 1.6, 0.78, 0.09, h - 3.4, 0.1, "c9cecd")
            for j in range(1, m.count * 2 if not m.lod else 0):
                e.box(m, u, 3.4 + (h - 3.4) * j / (m.count * 2), 0.78, 5.6, 0.08, 0.1, "c9cecd")
    m.entry()


def living(m):
    # 222: six storeys stand above the inner court, whose ground is about nine
    # metres over the lower road door. Brick wing at the left, grey at the right.
    brick, grey, court = "a9775d", "b5b3ad", 8.9
    top = court + 21.7
    left = m.p.intersection(m.rect(-11.6, -20, 24, 40))
    right = m.p.difference(m.rect(-11.6, -20, 24, 40))
    for p, wall in ((left, brick), (right, grey)):
        m.block(p, -9, 7.76, "a59c90")
        m.block(p.difference(m.cut), 7.76, 12.55, wall)
        m.block(p, 12.55, top, wall, ROOF)
    # Roof slab floats over the grey wing; a dark slot divides the two wings.
    coping(m, left, top, "c9c4b8", 0.35, 0.15)
    m.block(right.buffer(0.9, join_style=2), top + 0.9, top + 1.25, "b9bab6", ROOF)
    m.block(right.buffer(-1.4, join_style=2), top, top + 0.9, "6e7678")
    m.slab(0.75, (court + top) / 2, -10.2, 0.9, top - court, 1.5, "3f4749")
    levels = [court + 3.6 * k for k in range(-2, 6)]
    for p, wall in ((left, brick), (right, grey)):
        for e in edges(p.simplify(0.05)):
            if e.w < 5 or p.exterior.distance(m.p.exterior) > 1:
                continue
            if geo.Point(e.xy(e.w / 2)).distance(m.p.exterior) > 0.3:
                continue
            n = max(1, round(e.w / 4.6))
            w = e.w / n
            for k, y in enumerate(levels):
                if y > 6 and y < 12 and m.cut.intersects(geo.LineString([e.xy(0), e.xy(e.w)])):
                    spots = [
                        ((i + 0.5) * w, w - 0.7)
                        for i in range(n)
                        if not m.cut.intersects(geo.Point(e.xy((i + 0.5) * w)).buffer(w / 2 + 0.3))
                    ]
                else:
                    spots = [((i + 0.5) * w, w - 0.7) for i in range(n)]
                if k == len(levels) - 1:
                    if wall == brick:
                        spots = evenly(e.w, 4.6, 0.79, 2, 0.22)
                    else:
                        spots = evenly(e.w, 3.6, 2.98)
                row(m, e, y + 1, 1.75, spots, "teal")
                if not m.lod and y > court:
                    for d in (0.55, 2.95):
                        e.box(
                            m, e.w / 2, y + d, 0.05, e.w, 0.16, 0.12, "d2c9ba" if wall == brick else "9b9b97"
                        )
    f = local(m, -18.96, -10.7)
    if not m.lod:
        # Leave a clear brick band between the top window pairs and the coping.
        lettering(m, f, "222", 0, top - 0.45, 0.23, 0.77, "2864b2")
        for j in range(1, 5):
            f.box(m, -4.04 + j * 4.68, 21.45, 0.11, 0.14, 17.8, 0.25, "b99882")
    m.entry(5.5)


STYLES["teal"] = ("7599a0", "cfd5d2", (0.34, 0.67), 0.4, None, "c6c0b4", None, 0)
STYLES["ribbon25"] = ("7f9ba1", "c3c8c8", (0.25, 0.5, 0.75), 0.34, None, "c3c8c8", None, 0)

MODELS = {
    "101": asia,
    "222": living,
    "42-1": slosh,
    "43-1": lecture43,
    "32-1": haedong32,
    "68-1": substation,
    "135": energy,
    "142": pharmacy5,
    "42": towing,
    "140": gsis,
    "950": vaccine,
    "25-1": science251,
    **dict.fromkeys(("931", "932", "933", "934", "935"), family),
    **dict.fromkeys(("41", "45", "47"), panel_halls),
    **dict.fromkeys(("18", "19"), corps),
}


def fit(m):
    make = MODELS.get(m.n)
    if make:
        make(m)
    return bool(make)
