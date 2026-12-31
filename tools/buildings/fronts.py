"""Street fronts matched to their photographs so each hall reads at walking height."""

import itertools
from math import pi, sin

import shapely as geo
from carving import carved, cylinder, panes
from detail import lettering
from elevations import ROOF, STEEL, face
from mesh import Mesh, Wall, edges


def facing(m, e):
    """Outward normal of a wall in the survey axes."""
    a = m.axis
    return -e.s * a.c + e.c * a.s, e.c * a.c + e.s * a.s


def curtain113(m, e):
    """113/rv-naver from248deg: black-railed glass hung over a dark shop floor at the west corner."""
    lo, hi = 3.35, 17.9
    e.box(m, e.w / 2, (lo + hi) / 2, 0.3, e.w + 0.5, hi - lo, 0.62, "3b525b")
    e.box(m, e.w / 2, hi + 0.12, 0.3, e.w + 0.6, 0.26, 0.74, "2b3032")
    if m.lod:
        return
    for y in (3.5, 4.4, 7.7, 8.3, 8.9, 12, 12.6, 16.5, 17.1):
        e.box(m, e.w / 2, y, 0.63, e.w + 0.54, 0.13, 0.12, "20282b")
    n = round(e.w / 1.8)
    for i in range(n + 1):
        e.box(m, i * e.w / n, (lo + hi) / 2, 0.62, 0.05, hi - lo, 0.06, "2c3639")
    # The shops below stay dark, a timber screen closing the uphill end.
    e.box(m, e.w / 2, 1.7, -1.42, e.w - 3.2, 3.3, 0.1, "2b3133")
    for i in range(1, 7):
        e.box(m, 1.6 + i * (e.w - 3.2) / 7, 1.7, -1.34, 0.1, 3.3, 0.1, "8b9290")
    e.box(m, e.w - 3.4, 1.7, -1.2, 3.2, 3, 0.12, "5d4637")
    # A raw concrete blade rises over the glazed corner.
    m.beam(e.pt(e.w - 1, hi + 0.2, -0.3), e.pt(e.w * 0.45, hi + 0.2, -0.3), 0.3, 0.5, "77746c")
    m.beam(e.pt(e.w, hi + 1.5, -0.3), e.pt(e.w * 0.45, hi + 0.3, -0.3), 0.3, 0.6, "77746c")


def corner113(m):
    """Stair slot, rounded metal shaft and deep concrete bays round the corner, up the road."""
    raw, metal = "8b8880", "8f989d"
    m.slab(23.3, 10.7, -13.35, 2.6, 14.4, 0.42, "3b525b")
    for y in (7.6, 9.1, 12, 13.4, 16.5) if not m.lod else ():
        m.slab(23.3, y, -13.6, 2.6, 0.13, 0.06, "20282b")
    c = m.axis.xy(20.6, -13.3)
    m.block(geo.Point(c).buffer(0.95, quad_segs=2 if m.lod else 5), 3.6, 18.1, metal, "6d7376")
    for y in (7.9, 12.2, 16.9):
        m.slab(9.2, y, -14.3, 13, 1.1, 2, raw)
    for x in (2.9, 9.2, 15.5):
        m.slab(x, 12.4, -14.1, 0.45, 10, 1.7, raw)
    if not m.lod:
        for y in range(5, 18, 2):
            m.block(geo.Point(c).buffer(0.98, quad_segs=5), y, y + 0.06, "6d7579")


def arcade49(m, p):
    """49/web-google-01: pale wall set back behind round columns, small barred lights, deep shade."""
    from punched import evenly, hole

    core = p.buffer(-1.9, join_style=2).difference(m.cut)
    m.cores.append(core)
    m.block(core, -8, 4, "c9c6bd", underside=False)
    door = geo.Point(188.2 - m.x, -397.5 - m.z)
    for e in edges(core.simplify(0.15)):
        if m.lod:
            if e.w > 5:
                face(m, e, 0.8, e.w - 0.8, 1.2, 2.7, 0.05, "7b8383")
            continue
        for u, w in evenly(e.w, 4.1, 1.9, margin=0.5) if e.w > 3 else ():
            if geo.Point(e.xy(u)).distance(door) > 5:
                m.instance(("hole", "barred", 0), lambda: hole("barred"), e, u, 1.1, 0, w, 1.6)
    for e in edges(p.simplify(0.15)):
        n = max(1, round(e.w / 5.6))
        for i in range(n):
            q = e.xy((i + 0.5) * e.w / n, -0.62)
            at = geo.Point(q)
            if e.w < 3 or m.cut.distance(at) < 0.7 or not p.contains(at):
                continue
            if any(at.distance(geo.Point(o)) < 2.6 for o in m.piers):
                continue
            m.piers.append(q)
            cylinder(m, (q[0], -8, q[1]), (q[0], 4.02, q[1]), 0.46, "d3d0c8", 12)


def niches54(f):
    return [
        geo.Polygon([f.xy(u + s, d) for s, d in ((-2.3, 0.3), (2.3, 0.3), (2.3, -1.8), (-2.3, -1.8))])
        for u in (8.6, 14.2)
    ]


def arches54(m, f, wall, rise):
    """54/web-naver-01, 02: shaded segmental arches carry the wall right of the doors."""
    top, spring, n = 4.56, rise + 1.95, 8
    for u in (8.6, 14.2):
        niche = geo.Polygon(
            [f.xy(u + s, d) for s, d in ((-2.3, 0), (2.3, 0), (2.3, -1.85), (-2.3, -1.85))]
        ).intersection(m.p)
        m.block(niche, -8, rise + 0.05, "77716a", "8f8b82")
        back = Wall(*f.xy(u, -1.78), f.c, f.s)
        face(m, back, -2.3, 2.3, rise, top, 0, "3a302c")
        face(m, back, -1.5, 1.5, rise + 0.6, rise + 2.1, 0.04, "39464b")
        for v in (-1.5, -0.5, 0.5, 1.5):
            back.box(m, v, rise + 1.35, 0.07, 0.09, 1.5, 0.1, "2c2826")
        arc = [(u - 2.3 + 4.6 * i / n, spring + 0.66 * sin(pi * i / n)) for i in range(n + 1)]
        for (a, y), (b, z) in itertools.pairwise(arc):
            m.quad(f.pt(a, y, 0), f.pt(b, z, 0), f.pt(b, top, 0), f.pt(a, top, 0), wall)
            m.quad(f.pt(a, y, -0.6), f.pt(b, z, -0.6), f.pt(b, z, 0), f.pt(a, y, 0), "392f2b")
            m.beam(f.pt(a, y + 0.13, 0.03), f.pt(b, z + 0.13, 0.03), 0.1, 0.26, "3d312c")
        for s in (-1, 1):
            f.box(m, u + s * 2.45, (rise + spring) / 2, 0.06, 0.42, spring - rise, 0.16, wall)


def law15(m):
    """15-official: round steel columns, bundled slim lights, a glazed top floor under a long eave."""
    from elevations import courses

    h = 3.8 + 3.6 * (m.count - 1)
    m.base(m.p, 3.8, 0.4)
    if m.lod:
        m.facade(m.p, 3.8, h - 3.6, m.count - 2, roofed=True)
        m.cap(m.p, h - 3.6, ROOF)
    else:
        courses(m, m.p, 3.8, h - 3.6, m.count - 2)
        m.block(m.p.buffer(0.3, join_style=2), h - 3.75, h - 3.5, "d5d6d1", "a9aaa4")
    crown = m.p.buffer(-1.5, join_style=2)
    m.block(crown, h - 3.6, h, "c3c5c0")
    for e in edges(crown.simplify(0.05)):
        if e.w < 4:
            continue
        face(m, e, 0.4, e.w - 0.4, h - 3.2, h - 0.5, 0.05, "7393a0")
        for i in range(round(e.w / 2) + 1 if not m.lod else 0):
            e.box(m, i * e.w / round(e.w / 2), h - 1.85, 0.08, 0.06, 2.7, 0.1, "c9ccc8")
        if not m.lod:
            e.box(m, e.w / 2, h - 2.3, 0.08, e.w, 0.06, 0.1, "c9ccc8")
    m.entry()


def columns15(m):
    top = 3.8 + 3.6 * (m.count - 2)
    for s in (-1, 1):
        for i in range(0, 14, 2 if m.lod else 1):
            x = -38.7 + i * 77.4 / 13
            cylinder(m, m.axis.pt(x, -0.4, s * 9.0), m.axis.pt(x, top + 0.3, s * 9.0), 0.3, "c6c9c9", 6)


def fin16():
    m = Mesh()
    f = Wall(0, 0, 1, 0)
    face(m, f, -0.055, 0.055, 0, 1, 0.72, "30383c")
    for x in (-0.055, 0.055):
        m.quad((x, 0, 0), (x, 0, 0.72), (x, 1, 0.72), (x, 1, 0), "262d30")
    return m


def rubble10():
    """One metre of coursed stone, three courses high."""
    m = Mesh()
    f = Wall(0, 0, 1, 0)
    face(m, f, -0.5, 0.5, 0, 1, 0, "b3a489")
    for k in range(3):
        if k:
            face(m, f, -0.5, 0.5, k / 3 - 0.014, k / 3 + 0.014, 0.012, "7d7260")
        x = -0.25 + 0.5 * (k % 2)
        face(m, f, x - 0.015, x + 0.015, k / 3, (k + 1) / 3, 0.012, "7d7260")
    return m


def frame16(m, f, dy, h):
    """16-1/web-google-01: one wide concrete picture frame, dark fins down the sides,
    and a railed deck over the parking bay."""
    pale = "dedcd2"
    for e in edges(m.p.simplify(0.6)):
        nx, _ = facing(m, e)
        if nx > 0.9:
            for y, t in ((dy, 1.0), (10.52, 0.85), (h, 1.0)):
                e.box(m, e.w / 2, y, 0.71, e.w + 1, t, 1.93, pale)
            for u in (0.1, e.w - 0.1):
                e.box(m, u, (dy + h) / 2, 0.68, 0.7, h - dy + 0.9, 2, pale)
        elif nx < -0.9:
            for y in (dy, h):
                e.box(m, e.w / 2, y, 0.3, e.w + 0.4, 0.8, 0.8, pale)
        else:
            for y in (dy, h):
                e.box(m, e.w / 2, y, 0.3, e.w + 0.4, 0.75, 0.9, "cfcdc4")
            # The frame returns as one blank panel, then the fins begin.
            q = [e.xy(u) for u in (0, e.w)]
            along = [(x - m.axis.x) * m.axis.c + (z - m.axis.z) * m.axis.s for x, z in q]
            start = 2.4 if along[0] > along[1] else e.w - 2.4
            e.box(m, start, (dy + h) / 2, 0.36, 5, h - dy, 0.9, pale)
            for i in range(round((e.w - 5.2) / 0.85) if not m.lod else 0):
                u = i * 0.85 + (5.3 if start < 5 else 0.4)
                m.instance("fin16", fin16, e, u, dy + 0.35, 0.06, 1, h - dy - 0.7)
    # Deck, open underneath, cut away for the flight of steps.
    deck = m.p.intersection(m.rect(14.5, 0, 9, 40)).buffer(0.75, join_style=2)
    stair = geo.Polygon([f.xy(u, d) for u, d in ((-2.95, 3), (2.95, 3), (2.95, -1.5), (-2.95, -1.5))])
    deck = deck.difference(stair)
    m.block(deck, 1.86, 2.22, "c9c6bc", "b5b2a8")
    for e in edges(deck):
        if e.w < 1.4 or facing(m, e)[0] < -0.9:
            continue
        if geo.Point(e.xy(e.w / 2)).distance(geo.Point(f.xy(0, -1.5))) < 0.5:
            continue  # Head of the steps.
        e.box(m, e.w / 2, 1.98, 0.03, e.w, 0.52, 0.1, pale)
        for y in (2.7, 3.0, 3.25) if not m.lod else ():
            e.box(m, e.w / 2, y, -0.08, e.w, 0.05, 0.05, STEEL)
        for i in range(round(e.w / 2.4) + 1 if not m.lod else 0):
            e.box(m, i * e.w / max(1, round(e.w / 2.4)), 2.74, -0.08, 0.05, 1.04, 0.05, STEEL)


def wing74(m):
    """74/web-google-01: concrete wing beside the steps, three deep lights and a railed terrace."""
    pale = "d3ccbf"
    ext = geo.Polygon(
        [m.axis.xy(x, z) for x, z in ((-15.7, -12), (-15.7, -17.4), (-27.7, -18.9), (-27.7, -14))]
    )
    body = geo.union_all([m.p, ext]).buffer(0.02, join_style=2)
    front = min(
        (e for e in edges(body.simplify(0.1)) if e.w > 9),
        key=lambda e: geo.Point(e.xy(e.w / 2)).distance(geo.Point(m.axis.xy(-21.7, -18.2))),
    )
    cuts = [(front, front.w * t, w, 1.55, 5.0, 0.75) for t, w in ((0.2, 0.95), (0.55, 1.25), (0.82, 1.25))]
    carved(m, body, -8, 6.1, cuts, pale)
    for e, u, w, lo, hi, d in cuts if not m.lod else ():
        panes(m, e, u - w / 2, u + w / 2, lo, hi, d - 0.03, 2, frame="4a4f50", transom=lo + 1.1)
    side = min(edges(ext), key=lambda e: abs(e.w - 5.4))
    for e in (front, side) if not m.lod else ():
        for y in (6.5, 6.9, 7.3):
            e.box(m, e.w / 2, y, -0.15, e.w, 0.04, 0.04, STEEL)
        for i in range(round(e.w / 1.5) + 1):
            e.box(m, i * e.w / round(e.w / 1.5), 6.7, -0.15, 0.05, 1.2, 0.05, STEEL)


def prism74(m):
    """The folded glass roof runs from its peak down to the landing beside the doors."""
    pt = m.axis.pt
    peak, foot = pt(-4, 15, -1), pt(-3.6, 2.5, -14.2)
    left, right = pt(6, 6.2, -10), pt(-11.6, 6.0, -13.6)
    shoulder = pt(-4.4, 7.2, -13.0)
    for a, b, c, col in (
        (peak, left, foot, "577681"),
        (peak, foot, shoulder, "e2e4e2"),
        (peak, shoulder, right, "5f7f8a"),
    ):
        m.quad(a, b, c, c, col)
        m.quad(a, c, b, b, col)
    for a, b in ((peak, foot), (peak, left), (left, foot), (peak, shoulder), (peak, right), (shoulder, foot)):
        m.beam(a, b, 0.2, 0.22, "e6e7e4")
    for i in range(1, 6) if not m.lod else ():
        a, b = (tuple(p + (q - p) * i / 6 for p, q in zip(peak, r)) for r in (left, foot))
        m.beam(a, b, 0.06, 0.07, "b3bdbc")


def beak57(m, p, h):
    """57/rv-naver from242deg, from249deg: the panel front climbs into a raking point at its
    right end and rolls down at the left. Rise and overhang are estimated."""
    west = max(edges(p), key=lambda e: e.w)
    panel, w = "d5d8da", west.w
    # u runs to the right as seen from the road.
    crest = [(0, 0), (2.5, 0.9), (7, 1.7), (16, 2.5), (34, 4.1), (w, 5.6), (w + 6, 6.2)]
    base = [(0, 0), (2.5, 0), (7, 0), (16, 0), (34, 0), (w, -4), (w + 6, 5.7)]
    for ((a, y), (b, z)), ((_, s), (_, t)) in zip(itertools.pairwise(crest), itertools.pairwise(base)):
        for d, col in ((0.13, panel), (-0.6, "bfc3c4")):
            m.quad(
                west.pt(a, h + s, d), west.pt(b, h + t, d), west.pt(b, h + z, d), west.pt(a, h + y, d), col
            )
        m.quad(
            west.pt(a, h + y, 0.2),
            west.pt(b, h + z, 0.2),
            west.pt(b, h + z, -0.7),
            west.pt(a, h + y, -0.7),
            "a7acae",
        )
        if b > w:
            m.quad(
                west.pt(a, h + s, 0.13),
                west.pt(b, h + t, 0.13),
                west.pt(b, h + t, -0.6),
                west.pt(a, h + s, -0.6),
                "8f9496",
            )


def towers920(m, f):
    """920/web-naver-01: brick towers splay in to the glass; a red-edged canopy hangs over the doors."""
    brick, dark = "5b382e", "2d3a3d"
    for s in (-1, 1):
        ring = [(3.1, -0.6), (3.1, 0.55), (4.55, 1.86), (7.3, 1.86), (8.7, 0.3), (8.7, -0.6)]
        tower = geo.Polygon([f.xy(s * u, d) for u, d in ring])
        m.block(tower, -2, 8.84, brick, "6d6a64")
        f.box(m, s * 5.92, 6.3, 1.88, 1.15, 2.2, 0.12, dark)
        f.box(m, s * 5.92, 4.75, 1.88, 1.15, 0.7, 0.1, "dcdad2")
        f.box(m, s * 5.92, 2.75, 1.88, 1.15, 3.1, 0.12, dark)
        if m.lod:
            continue
        for y in (5.7, 6.55, 2.1, 3.3):
            f.box(m, s * 5.92, y, 1.95, 1.15, 0.07, 0.08, "1f2729")
        inner = min(
            (e for e in edges(tower) if 1.7 < e.w < 2.2),
            key=lambda e: geo.Point(e.xy(e.w / 2)).distance(geo.Point(f.xy(0))),
        )
        for lo, hi, col in ((5.5, 6.9, dark), (2.75, 5.0, "e0deda"), (1.35, 2.7, dark)):
            inner.box(m, inner.w / 2, (lo + hi) / 2, 0.02, 0.62, hi - lo, 0.1, col)
    if m.lod:
        return
    y, red = 4.35, "b83a2a"
    m.quad(
        f.pt(-3.3, y, 0.7), f.pt(3.3, y, 0.7), f.pt(3.3, y + 0.25, 2.7), f.pt(-3.3, y + 0.25, 2.7), "9fc0ba"
    )
    m.beam(f.pt(-3.4, y + 0.25, 2.7), f.pt(3.4, y + 0.25, 2.7), 0.12, 0.2, red)
    for i in range(5):
        u = -3.3 + i * 1.65
        m.beam(f.pt(u, y, 0.6), f.pt(u, y + 0.25, 2.7), 0.07, 0.12, red)
    for s in (-1, 1):
        m.beam(f.pt(s * 1.65, 6.2, 0.6), f.pt(s * 1.65, y + 0.3, 2.3), 0.05, 0.05, "c9ccc8")
        m.beam(f.pt(s * 3.3, 6.0, 0.6), f.pt(s * 3.3, y + 0.3, 2.3), 0.05, 0.05, "c9ccc8")


def blades10(m, f):
    """10-official: white blades part the middle floor left of the porch, stone below its sills."""
    white = "e6e2d7"
    e = min(
        (e for e in edges(m.p.simplify(0.16)) if e.w > 20 and e.c * f.c + e.s * f.s > 0.95),
        key=lambda e: geo.LineString([e.xy(0), e.xy(e.w)]).distance(geo.Point(f.xy(0))),
    )
    door = (f.x - e.x) * e.c + (f.z - e.z) * e.s
    bay = e.w / max(1, round(e.w / 5.63))
    for i in range(round(e.w / bay) + 1):
        u = i * bay
        if -14.5 < u - door < -2.6:
            e.box(m, u, 5.75, 0.75, 0.26, 3.1, 1.5, white)
            if not m.lod and u - door < -6:
                e.box(m, u + bay / 2, 5.75, 0.75, 0.2, 3.1, 1.5, white)
        elif 3 < u - door < 15 and not m.lod:
            e.box(m, u, 5.75, 0.55, 0.22, 3.1, 1.1, white)
    if m.lod:
        return
    e.box(m, (door - 3.2) / 2, 7.35, 0.8, door - 3.2, 0.2, 1.6, white)
    for l, r in ((0.3, door - 3.4), (door + 3.4, e.w - 0.3)):
        if r - l < 1:
            continue
        n = round((r - l) / 1.2)
        for i in range(n):
            m.instance("rubble10", rubble10, e, l + (i + 0.5) * (r - l) / n, 0, 0.21, (r - l) / n, 1.05)
    # Slotted parapet of the landing over the canopy.
    for i in range(9):
        f.box(m, -2.4 + i * 0.6, 7.95, 0.52, 0.16, 0.62, 0.12, "5a554d")


def sign11(m, h):
    """11-official, rv-naver from111deg: the college name stands on the eaves above the road."""
    for e in edges(m.p.simplify(0.5)):
        if e.w > 28 and e.s < 0:
            lettering(m, e, "COLLEGE OF EDUCATION 11", e.w - 9.5, h + 0.28, 1.31, 0.46, "3a4c8c", flat=True)


def panels8(m, e, storeys, deck, step, brick):
    """08-chio-official: some brick panels stand proud between the slots and show a dark edge."""
    for k, row in enumerate(storeys):
        y = deck + k * step
        ends = [(u - (0.8 if t == "w" else 0.31), u + (0.8 if t == "w" else 0.31)) for u, t in row]
        for i, ((_, l), (r, _)) in enumerate(itertools.pairwise(ends)):
            if (i + k) % 2 or r - l < 0.8:
                continue
            e.box(m, (l + r) / 2, y + step / 2, 0.17, r - l - 0.1, step - 0.2, 0.34, brick)
            for u in (l + 0.03, r - 0.03) if not m.lod else ():
                e.box(m, u, y + step / 2, 0.18, 0.05, step - 0.2, 0.36, "232425")
