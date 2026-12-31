"""Walls with openings really cut into them, and the stone boxes of 28."""

import itertools
from math import cos, pi, sin

import shapely as geo
from detail import lettering
from elevations import ROOF, face
from mesh import Mesh, Wall, edges

STONE = "c0c0ba"
DARK = "39424a"
PANE = "4c6470"


def carved(m, p, lo, hi, openings, col, back="33393d", roof=ROOF):
    """Block with recesses (wall, u, width, y0, y1, depth). The caller fills them."""
    if m.lod:
        m.block(p, lo, hi, col, roof)
        for f, u, w, y0, y1, _ in openings:
            face(m, f, u - w / 2, u + w / 2, y0, y1, 0.04, "4b5257")
        return
    m.cap(p, hi, roof or col)
    m.cap(p, lo, col, True)
    levels = sorted({lo, hi, *(y for o in openings for y in o[3:5] if lo < y < hi)})
    for a, b in itertools.pairwise(levels):
        rest = p
        for f, u, w, y0, y1, d in openings:
            if y0 < b - 0.01 and y1 > a + 0.01:
                ends = [(u - w / 2, 0.05), (u + w / 2, 0.05), (u + w / 2, -d), (u - w / 2, -d)]
                rest = rest.difference(geo.Polygon([f.xy(*q) for q in ends]))
        for e in edges(rest):
            m.quad(e.pt(0, a), e.pt(e.w, a), e.pt(e.w, b), e.pt(0, b), col)
    for f, u, w, y0, y1, d in openings:
        g = Wall(*f.xy(u, -d), f.c, f.s)
        l, r = -w / 2, w / 2
        face(m, g, l, r, y0, y1, 0.02, back)
        m.quad(g.pt(l, y0, d), g.pt(r, y0, d), g.pt(r, y0), g.pt(l, y0), col)
        m.quad(g.pt(l, y1), g.pt(r, y1), g.pt(r, y1, d), g.pt(l, y1, d), "77776f")


def cylinder(m, a, b, r, col, n=8):
    """Round post, leaning when the ends are not in plumb."""
    if m.lod:
        n = 4
    rings = [
        [(x + r * cos(2 * pi * i / n), y, z + r * sin(2 * pi * i / n)) for i in range(n)]
        for x, y, z in (a, b)
    ]
    for i in range(n):
        j = (i + 1) % n
        m.quad(rings[0][j], rings[0][i], rings[1][i], rings[1][j], col)


def panes(m, f, l, r, y0, y1, d, pitch, frame="2e3437", transom=None, tint=PANE):
    """Glass with real bars, set back by d."""
    face(m, f, l, r, y0, y1, 0.05 - d, tint, (0.95, 1.0, 1.12, 0.9))
    if m.lod:
        return
    n = max(1, round((r - l) / pitch))
    for i in range(n + 1):
        f.box(m, l + (r - l) * i / n, (y0 + y1) / 2, 0.09 - d, 0.07, y1 - y0, 0.1, frame)
    for y in (transom,) if isinstance(transom, float) else transom or ():
        f.box(m, (l + r) / 2, y, 0.09 - d, r - l, 0.06, 0.1, frame)


def slit(rail):
    m = Mesh()
    e = Wall(0, 0, 1, 0)
    face(m, e, -0.5, 0.5, 0, 1, 0.03, PANE, (0.8, 0.95, 1.1, 0.85))
    face(m, e, -0.5, 0.5, rail, rail + 0.014, 0.07, "2a3033")
    face(m, e, 0.12, 0.2, rail, 1, 0.07, "2a3033")
    face(m, e, -0.5, 0.5, 0, 0.18, 0.05, "343b3e")
    return m


def slits(m, f, u, n, y0, y1, pitch=1.16, d=0.42):
    """Tall lights between stone fins, inside one shared recess."""
    w = n * pitch
    if m.lod:
        return
    for i in range(n):
        x = u - w / 2 + (i + 0.5) * pitch
        m.instance(("slit", i % 2), lambda i=i: slit(0.3 + 0.32 * (i % 2)), f, x, y0, -d, 0.62, y1 - y0)
        if i:
            f.box(m, x - pitch / 2, (y0 + y1) / 2, -d / 2, pitch - 0.62, y1 - y0, d, STONE)


def engineering28(m):
    from precincts import entry, frontage

    a = m.axis

    def rect(u0, u1, d0, d1):
        return geo.Polygon([a.xy(u, d) for u, d in ((u0, d0), (u1, d0), (u1, d1), (u0, d1))])

    def sides(u0, u1, d0, d1):
        # Court front, street front, east end, west end. u runs right as seen.
        mid = (u0 + u1) / 2
        return (
            Wall(*a.xy(mid, d1), a.c, a.s, u1 - u0),
            Wall(*a.xy(mid, d0), -a.c, -a.s, u1 - u0),
            Wall(*a.xy(u0, (d0 + d1) / 2), -a.s, a.c, d1 - d0),
            Wall(*a.xy(u1, (d0 + d1) / 2), a.s, -a.c, d1 - d0),
        )

    deck, soffit, gap, roof = 3.9, 7.4, 12.1, 18.2
    low, high = (-21, 17.5, -14.3, 9), (-20, 13.4, -15.3, 8.2)
    # Podium in the surveyed outline, open to the court through one long window.
    f = frontage(m, m.x + m.door[0], m.z + m.door[1], 6)
    front = min(edges(m.p), key=lambda e: geo.LineString([e.xy(0), e.xy(e.w)]).distance(geo.Point(m.door)))
    wide = front.w - 4
    hall = (front, 2.6 + wide / 2, wide, -0.6, 3.35, 1.3)
    # Glass storey well inside the pilotis, its corners rounded.
    core = m.p.buffer(-2.6).intersection(rect(*low).buffer(-3.6)).buffer(-3).buffer(3, quad_segs=3)
    # The piloti floor is one level all round; the pavement outside is graded to it.
    m.block(m.p, -9, -0.6, "a9a8a2")
    # web-naver-01: the long window runs on round the front, right of the doors.
    more = []
    for e in edges(m.p.simplify(0.3)):
        x, z = e.xy(e.w / 2)
        u = (x - a.x) * a.c + (z - a.z) * a.s
        if e.w > 5.5 and -5 < u < 13 and e.c * a.c + e.s * a.s > 0.6:
            more.append((e, e.w / 2, e.w - 1.1, 0.1 if u < 4 else 0.75, 3.35, 1.1))
    carved(m, m.p, -0.6, deck, [hall, *more], STONE, roof="b3b1a9")
    for e, u, w, lo, hi, d in more:
        panes(m, e, u - w / 2, u + w / 2, lo + 0.05, hi, d - 0.04, 1.5, transom=2.45)
    door = (f.x - front.x) * front.c + (f.z - front.z) * front.s
    door = min(max(door, 5), 2.6 + wide - 2.6)
    for l, r in ((2.6, door - 2.4), (door + 2.4, 2.6 + wide)):
        if r - l > 0.5:
            panes(m, front, l, r, 0.05, 3.35, 1.26, 1.5, transom=2.45)
    entry(m, Wall(*front.xy(door), front.c, front.s), 4.2, depth=1.18, sign=False)
    for e in edges(m.p):
        if e.w > 7 and e.s * a.c - e.c * a.s != 0 and (e.c * a.c + e.s * a.s) > -0.5:
            e.box(m, e.w / 2, deck + 0.5, -0.2, e.w - 0.4, 1.0, 0.3, STONE)
    m.block(core, deck, soffit, PANE, underside=False)
    for e in edges(core) if not m.lod else ():
        n = max(1, round(e.w / 1.55))
        for i in range(n):
            e.box(m, i * e.w / n, (deck + soffit) / 2, 0.05, 0.08, soffit - deck, 0.12, "343a3c")
        e.box(m, e.w / 2, 6.3, 0.03, e.w, 0.07, 0.12, "343a3c")
    # The stair climbs behind that glass as a dark slope.
    run = max(
        (e for e in edges(core) if e.c * a.c + e.s * a.s > 0.9),
        key=lambda e: e.w,
    )
    m.beam(
        run.pt(run.w * 0.5, deck + 0.4, 0.09), run.pt(run.w - 0.3, soffit - 0.7, 0.09), 0.16, 0.75, "2f3638"
    )
    u0, u1, d0, d1 = low
    solid = m.p.buffer(-0.5)
    for u, d, lean in (
        [(u0 + 1.6 + i * 6.6, d1 - 1.3, 0) for i in range(6)]
        + [(u0 + 3 + i * 6.2, d0 + 1.2, 1.5 if i in (0, 5) else 0) for i in range(6)]
        + [(u0 + 1.3, -7.5, 0), (u0 + 1.3, 0.5, 0), (u1 - 1.4, -7, -1.3), (u1 - 1.4, 0.8, 0)]
    ):
        foot = a.pt(u + lean, deck, d)
        inside = solid.contains(geo.Point(foot[0], foot[2]))
        if not inside:
            foot = (foot[0], -4, foot[2])
        cylinder(m, foot, a.pt(u, soffit + 0.05, d), 0.36, "bdb5a3")
    # Lower box: slit lights, one deep picture window, long blank stone.
    court, street, east, west = sides(*low)
    y0, y1 = soffit + 0.75, gap - 0.7
    big = (soffit + 0.45, gap - 0.45)
    openings = [
        (court, -12.6, 13 * 1.16, y0, y1, 0.42),
        (court, 2.6, 12.2, *big, 1.5),
        (street, 5.2, 5.4, *big, 0.6),
        (east, -5.2, 7 * 1.16, y0, y1, 0.42),
        (east, 5.6, 6 * 1.16, y0, y1, 0.42),
        (west, 1, 7.4, *big, 0.6),
    ]
    carved(m, rect(*low), soffit, gap, openings, STONE, roof="aeada6")
    slits(m, court, -12.6, 13, y0, y1)
    slits(m, east, -5.2, 7, y0, y1)
    slits(m, east, 5.6, 6, y0, y1)
    # The glass turns: deep on the left, nearly flush on the right, tied by black rails.
    panes(m, court, -3.4, 3.4, *big, 1.45, 1.7, transom=soffit + 3.1)
    panes(m, court, 3.4, 8.6, *big, 0.3, 1.3, transom=soffit + 3.1)
    turn = Wall(*court.xy(3.4, -0.85), -a.s, a.c)
    face(m, turn, -0.6, 0.6, *big, 0.02, PANE)
    for y, t in ((big[0] - 0.2, 0.62), (big[1] + 0.06, 0.2)):
        court.box(m, 2.6, y, 0.03, 12.4, t, 0.12, "2b3134")
    for u in (-3.5, 3.4, 8.7):
        court.box(m, u, sum(big) / 2, 0 if u != 3.4 else -0.28, 0.16, big[1] - big[0], 0.14, "2b3134")
    panes(m, street, 2.6, 7.8, *big, 0.55, 1.7, transom=soffit + 1.6)
    panes(m, west, -2.6, 4.6, *big, 0.55, 1.8, transom=soffit + 3.1)
    # A dark glazed joint parts the two boxes.
    joint = rect(high[0] + 0.9, high[1] - 0.9, high[2] + 1.9, high[3] - 0.8)
    m.block(joint, gap, 13.25, "46555d", underside=False)
    for e in edges(joint) if not m.lod else ():
        n = round(e.w / 2)
        for i in range(n):
            e.box(m, (i + 0.5) * e.w / n, 12.68, 0.03, 0.08, 1.15, 0.1, "2b3134")
    for e in edges(rect(*low).buffer(-0.35, join_style=2)):
        if not m.lod:
            for y in (gap + 0.55, gap + 1.0):
                e.box(m, e.w / 2, y, 0, e.w, 0.05, 0.05, "8d9290")
            for i in range(round(e.w / 2.4) + 1):
                e.box(m, i * e.w / round(e.w / 2.4), gap + 0.5, 0, 0.05, 1.0, 0.05, "8d9290")
    court, street, east, west = sides(*high)
    y0, y1 = 13.95, roof - 0.75
    openings = [
        (court, -9.6, 11 * 1.16, y0, y1, 0.42),
        (court, 6, 18.4, 14.9, 17.3, 0.7),
        (street, -9.6, 8 * 1.16, y0, y1, 0.42),
        (street, 5.6, 19.4, 14.4, 17.3, 0.7),
        (east, -2.4, 9 * 1.16, y0, y1, 0.42),
        (east, 6.6, 1.5, y0, y1, 0.42),
        (west, 0, 13, 14.9, 17.3, 0.7),
    ]
    carved(m, rect(*high), 13.2, roof, openings, STONE)
    slits(m, court, -9.6, 11, y0, y1)
    slits(m, street, -9.6, 8, y0, y1)
    slits(m, east, -2.4, 9, y0, y1)
    panes(m, court, -3.2, 15.2, 14.9, 17.3, 0.65, 1.15, transom=15.7)
    panes(m, street, -4.1, 15.3, 14.4, 17.3, 0.65, 1.0, transom=15.3)
    panes(m, east, 5.85, 7.35, y0, y1, 0.38, 1.5, transom=15.1)
    panes(m, west, -6.5, 6.5, 14.9, 17.3, 0.65, 1.3, transom=15.7)
    lettering(m, east, "28", -9.9, 16.4, 0.1, 1.5, "2f4fa3")
    # Roof frame over the plant, seen above the slits.
    for u in range(-18, -5, 3):
        m.span((u, roof, 5.6), (u, roof + 1.7, 5.6), 0.14, 0.14, "4b4e50")
        m.span((u, roof, 0.6), (u, roof + 1.7, 0.6), 0.14, 0.14, "4b4e50")
    m.slab(-12, roof + 1.75, 3.1, 13.4, 0.16, 6, "5a5f60")
    m.slab(4, roof + 0.7, -6, 9, 1.4, 5, "b9bab5")
