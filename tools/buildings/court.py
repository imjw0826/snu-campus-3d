"""34 and the raised court between 34, 36 and 37 (paving 113.6 m above sea level)."""

import itertools
from math import cos, pi, sin

import shapely as geo
from detail import lettering
from mesh import Mesh, Wall, edges

FRAME, PANEL, BRICK, BOX = "aeaba3", "60656a", "54453e", "434546"


def light():
    """Square window set in a dark reveal, one casement narrower."""
    m = Mesh()
    m.quad((-0.5, 0, 0.02), (0.5, 0, 0.02), (0.5, 1, 0.02), (-0.5, 1, 0.02), "1f2224")
    for l, r in ((-0.44, -0.17), (-0.14, 0.44)):
        m.quad((l, 0.07, 0.05), (r, 0.07, 0.05), (r, 0.9, 0.05), (l, 0.9, 0.05), "4f6473")
        m.tone(1, 1.1, 0.75, 0.6)
    return m


def rib():
    m = Mesh()
    m.quad((-0.5, 0, 0.07), (0.5, 0, 0.07), (0.5, 1, 0.07), (-0.5, 1, 0.07), "55585a")
    m.quad((0.5, 0, 0), (0.5, 0, 0.07), (0.5, 1, 0.07), (0.5, 1, 0), "33363a")
    return m


def pane(m, e, u, y, w, h, d=0.02):
    if m.lod:
        a, b = u - w / 2, u + w / 2
        m.quad(
            e.pt(a, y, d + 0.05),
            e.pt(b, y, d + 0.05),
            e.pt(b, y + h, d + 0.05),
            e.pt(a, y + h, d + 0.05),
            "465a67",
        )
    else:
        m.instance("34-light", light, e, u, y, d, w, h)


def engineering34(m):
    """Photographs 034/web-google-01, -02 and -04, street views 036 and 43-1.

    A ribbed box on round columns closes the south end over a deck at 119.3 m.
    The rest is a two-storey concrete grid over one flat storey and brick.
    """
    a = m.axis
    deck, soffit, top = 9.26, 12.6, 19.8
    rows, eave = (6.15, 10.2, 14.25), 18.3
    south, split, north = -25.3, -12.4, 25

    def wall(x, z, side):
        """Frame on a face looking along local x (e/w sign) or z."""
        c, s = {"+z": (a.c, a.s), "-z": (-a.c, -a.s), "+x": (a.s, -a.c), "-x": (-a.s, a.c)}[side]
        return Wall(*a.xy(x, z), c, s)

    def area(x, X, z, Z):
        return m.rect((x + X) / 2, (z + Z) / 2, X - x, Z - z)

    main = area(split, north, -12.6, 12.6)
    m.block(area(south, split, -13, 13), -8, deck - 0.06, BRICK, "9a978f")
    m.block(main, -8, 10.2, BRICK)
    m.block(area(split, north, -12.75, 0), rows[0], 10.2, PANEL)
    m.block(area(split, north - 0.5, -12.1, 12.1), 10.2, eave, PANEL, "8d8f87")
    length = north - split
    for side, z, count, levels in (("+z", 12.1, 8, rows[1:]), ("-z", -12.1, 10, rows[1:])):
        f = wall((split + north) / 2, z, side)
        bay = length / count
        for y in (*levels, eave):
            f.box(m, 0, y, 0.75, length + 0.2, 0.34, 1.9, FRAME)
        for j in range(count + 1):
            f.box(m, j * bay - length / 2, (levels[0] + eave) / 2, 0.75, 0.26, eave - levels[0], 1.86, FRAME)
        for j, y in itertools.product(range(count), levels):
            u = (j + 0.5) * bay - length / 2
            pane(m, f, u + 0.2, y + 1.0, 1.95, 1.85)
            if not m.lod:
                f.box(m, u, y + 0.82, 0.02, bay, 0.05, 0.03, "4a4f53")
    f = wall((split + north) / 2, -12.75, "-z")
    f.box(m, 0, rows[0], 0.25, length + 0.1, 0.3, 0.9, FRAME)
    for j in range(10):
        pane(m, f, (j - 4.5) * length / 10 + 0.2, rows[0] + 1.25, 1.9, 1.7)
    g = wall((split + north) / 2, -12.6, "-z")
    for j in range(5):
        if j != 0:
            pane(m, g, (j - 2) * 7.2, 3.75, 5, 1.2)
    f = wall((split + north) / 2, 12.6, "+z")
    for j in range(6):
        pane(m, f, (j - 2.5) * 6, 8.95, 3.1, 0.8)
    # North gable: light panels with slits, a steel stair and a brick foot.
    f = wall(north, 0, "+x")
    f.box(m, 0, 13.4, -0.2, 26.4, 10.1, 0.7, FRAME)
    for j, y in itertools.product((-7, -1, 5, 8), (10.6, 14.6)):
        pane(m, f, j, y, 0.62, 2.5, 0.16)
    if not m.lod:
        for y in (12.3, 15.6):
            f.box(m, 0, y, 0.16, 26.4, 0.04, 0.02, "85837d")
        for u, v, y, Y in ((9.4, 4, 14.4, 18.2), (4, 9.4, 10.6, 14.4)):
            d = 1 if u > v else 2.1
            m.beam(f.pt(u, y, d), f.pt(v, Y, d), 0.16, 1, "8d9294")
            m.beam(f.pt(u, y + 1, d + 0.5), f.pt(v, Y + 1, d + 0.5), 0.06, 0.06, "8d9294")
        for u, y in ((9.9, 14.4), (3.5, 18.2), (3.5, 10.6)):
            f.box(m, u, y, 1.4, 1.3, 0.14, 2.4, "8d9294")
        for u in (3, 10.4):
            f.box(m, u, 9, 2.6, 0.12, 18, 0.12, "8d9294")
    # Ribbed box over the open deck.
    box = area(south, split + 0.3, -13, 13)
    m.block(box, soffit, top, BOX, "8d8f87")
    core = area(-20.4, split, -8, 9.4)
    m.block(core, deck - 0.1, soffit, "3d4144")
    for x, z in ((-24.2, 11.9), (-24.2, 2.2), (-24.2, -6.5), (-24.2, -12), (-14.4, 11.9)):
        m.block(geo.Point(a.xy(x, z)).buffer(0.42, quad_segs=2 if m.lod else 4), 2, soffit, "b3b1a9")
    band = (13.9, 17.5)
    for e in edges(box):
        ax = (e.xy(e.w / 2)[0] - a.x) * a.c + (e.xy(e.w / 2)[1] - a.z) * a.s
        front = ax < south + 0.5
        if not m.lod and ax < split:
            n = round(e.w / 0.6)
            for j in range(n):
                u = (j + 0.5) * e.w / n
                if front and 0.8 < u < 21.2:
                    m.instance("34-rib", rib, e, u, soffit, 0.01, 0.06, band[0] - soffit)
                    m.instance("34-rib", rib, e, u, band[1], 0.01, 0.06, top - band[1])
                else:
                    m.instance("34-rib", rib, e, u, soffit, 0.01, 0.06, top - soffit)
        for y in (soffit + 0.1, top):
            e.box(m, e.w / 2, y, 0.02, e.w + 0.1, 0.2, 0.18, "3f4245")
    f = wall(south, 0, "-x")
    for l, r, y, Y, tint in ((-12.2, 8.2, *band, "2b3034"),):
        m.quad(f.pt(l, y, 0.03), f.pt(r, y, 0.03), f.pt(r, Y, 0.03), f.pt(l, Y, 0.03), tint)
        n = 13
        for j in range(n):
            u, v = l + (r - l) * j / n + 0.06, l + (r - l) * (j + 1) / n - 0.06
            for low, high, glass in ((y + 0.1, y + 1.5, "485d6b"), (y + 1.6, Y - 0.1, "a7b4b8")):
                m.quad(
                    f.pt(u, low, 0.06), f.pt(v, low, 0.06), f.pt(v, high, 0.06), f.pt(u, high, 0.06), glass
                )
        f.box(m, (l + r) / 2, Y + 0.12, 0.35, r - l + 0.3, 0.3, 0.75, "6b6f72")
    f = wall(0, 13, "+z")
    f.box(m, -15, 15.6, 0.03, 1.7, 2.3, 0.1, "24282b")
    pane(m, f, -15, 14.6, 1.4, 2, 0.09)
    lettering(m, f, "34", -23.2, top - 1.55, 0.16, 1.75, "e9e9e5")
    # Glazed lobby beside the corner column.
    from precincts import entry

    door = wall(-20.4, 6.7, "-x")
    door.box(m, 0, deck + 1.55, 0, 4.9, 3.1, 0.12, "2f3a40")
    entry(m, door, 4.2, grade=deck, verified=True)
    # Roof garden, raking solar panels towards the court, plant room.
    m.block(m.rect(-7.5, 5, 6, 7), eave, eave + 2.6, "c9c8c2", "a9aaa5")
    m.slab(8, eave + 0.3, 10.2, 32, 0.6, 2.2, "5d6e3d")
    m.slab(22.6, eave + 0.3, 0, 2.4, 0.6, 18, "5d6e3d")
    m.slab(10, eave + 0.22, 5.6, 20, 0.1, 6, "7a6353")
    m.slab(9, eave + 0.45, -1.5, 13, 0.9, 6.6, "5b6d74")
    for x in (-6, 5, 16):
        m.span((x - 4.2, eave + 1.7, -9), (x + 4.2, eave + 0.75, -9), 0.14, 4.6, "33475a")
    if not m.lod:
        for e in edges(area(south + 0.2, split, -12.8, 12.8)):
            for y in (0.45, 0.95):
                e.box(m, e.w / 2, top + y, 0, e.w, 0.05, 0.05, "9a9d9d")
        for e in edges(area(split, north - 0.3, -12.8, 12.8)):
            for y in (0.7, 1.15):
                e.box(m, e.w / 2, eave + y, 0, e.w, 0.05, 0.05, "9a9d9d")
    pergola(
        m,
        [(-69, 441), (-66.4, 448), (-65.2, 455), (-65.3, 462), (-66.8, 469), (-70, 475.5), (-74.5, 480.5)],
        3.56,
    )
    m.entry(3.6)


def pergola(m, line, paving):
    """Slatted steel and timber canopy on single round posts. World coordinates."""
    path = geo.LineString([(x - m.x, z - m.z) for x, z in line])
    curve = len(line) > 2
    n = max(2, round(path.length / (6 if m.lod else 2.4))) if curve else 1
    if curve:  # Chaikin rounding keeps the survey points off the outline.
        pts = list(path.coords)
        for _ in range(2):
            pts = [
                pts[0],
                *(
                    (p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t)
                    for p, q in itertools.pairwise(pts)
                    for t in (0.25, 0.75)
                ),
                pts[-1],
            ]
        path = geo.LineString(pts)
    head, half = paving + 4.35, 1.35
    pts = [path.interpolate(i / n, normalized=True).coords[0] for i in range(n + 1)]
    outer, inner = (list(path.offset_curve(s * half).coords) for s in (1, -1))
    outer, inner = geo.LineString(outer), geo.LineString(inner)
    pairs = [
        [ring.interpolate(i / n, normalized=True).coords[0] for ring in (outer, inner)] for i in range(n + 1)
    ]
    for (p, q), (P, Q) in itertools.pairwise(pairs):
        for y, tint in ((head, "7d5f42"), (head + 0.32, "6e7475")):
            m.quad((p[0], y, p[1]), (P[0], y, P[1]), (Q[0], y, Q[1]), (q[0], y, q[1]), tint)
        for b, B in ((p, P), (q, Q)):
            m.beam((b[0], head + 0.2, b[1]), (B[0], head + 0.2, B[1]), 0.46, 0.2, "5d6264")
            if not m.lod:
                # Dark lower chord of the side truss, under the timber.
                m.beam((b[0], head - 0.24, b[1]), (B[0], head - 0.24, B[1]), 0.1, 0.1, "3b3f41")
    if not m.lod:
        k = round(path.length / 0.45)
        for i in range(k + 1):
            p, q = (ring.interpolate(i / k, normalized=True).coords[0] for ring in (outer, inner))
            m.beam((p[0], head - 0.05, p[1]), (q[0], head - 0.05, q[1]), 0.1, 0.07, "8a6b4c")
    k = round(path.length / 6.6)
    for i in range(k + 1):
        x, z = path.interpolate(1.6 + (path.length - 3.6) * i / k).coords[0]
        m.block(geo.Point(x, z).buffer(0.17, quad_segs=1 if m.lod else 2), paving - 1.5, head, "8f9597")
        if not m.lod:
            s = path.project(geo.Point(x, z)) / path.length
            p, q = (ring.interpolate(s, normalized=True).coords[0] for ring in (outer, inner))
            m.beam((p[0], head - 0.2, p[1]), (q[0], head - 0.2, q[1]), 0.24, 0.16, "3b3f41")
    # Louvred frame that closes the south end.
    a, b = pts[-1], pts[-2]
    f = Wall(*a, *((a[i] - b[i]) / geo.Point(a).distance(geo.Point(b)) for i in (0, 1)))
    for u, d in ((-1.7, -1.2), (-1.7, 1.2), (0, -1.2), (0, 1.2)):
        f.box(m, u, paving + 1.9, d, 0.14, 4.9, 0.14, "4a4642")
    if m.lod:
        for d in (-1.2, 1.2):
            f.box(m, -0.85, paving + 2.2, d, 1.7, 4.3, 0.21, "6b625a")
    else:
        for i in range(24):
            for d in (-1.2, 1.2):
                f.box(m, -0.85, paving + 0.35 + i * 0.17, d, 1.7, 0.05, 0.08, "75695d")


def stage(m, paving):
    """White platform folded up on both sides of a low ribbed drum (036/web-google-01)."""
    top = {
        "a": (-87, 0.25, 471),
        "b": (-77.4, 0.7, 470.4),
        "c": (-76.4, 1.25, 478),
        "d": (-86.2, 0.45, 480),
        "p": (-83.6, 1.45, 477.6),
        "q": (-80.2, 0.42, 474.2),
    }
    v = {k: (x - m.x, paving + y, z - m.z) for k, (x, y, z) in top.items()}
    for i, j, k in ("aqp", "abq", "bcq", "qcp", "cdp", "dap"):
        m.quad(v[i], v[j], v[k], v[k], "d6d5cf")
    for i, j in ("ab", "bc", "cd", "da"):
        p, q = v[i], v[j]
        m.quad((p[0], paving - 1, p[2]), (q[0], paving - 1, q[2]), q, p, "bdbcb6")
    c, r = (-79.4 - m.x, 475.3 - m.z), 1.9
    n = 10 if m.lod else 20
    ring = [(c[0] + r * cos(2 * pi * i / n), c[1] + r * sin(2 * pi * i / n)) for i in range(n)]
    drum = geo.Polygon(ring)
    m.block(drum, paving, paving + 1.22, "6a6d6c", "4d504f")
    if not m.lod:
        for e in edges(drum):
            for t in (0.25, 0.75):
                e.box(m, e.w * t, paving + 0.85, 0.05, 0.1, 0.76, 0.1, "7f8382")
