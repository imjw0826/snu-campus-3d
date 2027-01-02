"""64 and 67, told apart by the name on the porch of 64 in the street photos."""

import itertools

import shapely as geo
from carving import carved, panes
from detail import lettering
from elevations import ROOF, face
from mesh import Mesh, Wall, edges

TIMBER = "654c39"
CAST = "d5d3ca"


def slat(kind):
    """One narrow bay of a timber storey, in metres of depth."""
    m = Mesh()
    e = Wall(0, 0, 1, 0)
    if kind < 3:
        tint = ("c3cdc4", "56666a", "4a4f50")[kind]
        face(m, e, -0.5, 0.5, 0, 1, 0.03, tint, (0.95, 1, 1.05, 0.95))
        if kind == 2:
            for i in range(9):
                face(m, e, -0.5, 0.5, 0.05 + i * 0.105, 0.09 + i * 0.105, 0.05, "6b6f6d")
        e.box(m, -0.42, 0.5, 0.26, 0.15, 0.985, 0.5, TIMBER)
    elif kind == 3:
        face(m, e, -0.5, 0.5, 0, 1, 0.03, "4d5b5f")
        e.box(m, 0.06, 0.5, 0.16, 0.66, 0.985, 0.1, TIMBER)
    else:
        # Close-set boards on the court side, each turned a little off the wall.
        face(m, e, -0.5, 0.5, 0, 1, 0.03, "33302d")
        for a, b, y, d in ((-0.48, -0.04, 0, 0.3), (0.02, 0.46, 0.0, 0.22)):
            m.quad(e.pt(a, y, d), e.pt(b, y, d - 0.16), e.pt(b, 0.985, d - 0.16), e.pt(a, 0.985, d), TIMBER)
            m.quad(e.pt(a, y, 0.03), e.pt(a, y, d), e.pt(a, 0.985, d), e.pt(a, 0.985, 0.03), "4e3a2c")
    return m


def communication(m):
    """IBK Communication Center: a timber cube over a cast concrete porch."""
    from precincts import entry

    sides = list(edges(m.p.simplify(0.4)))
    street = min(sides, key=lambda e: abs(e.c - 0.696) + abs(e.s - 0.718))
    end = min(sides, key=lambda e: abs(e.c + 0.72) + abs(e.s - 0.694))
    lo, tier, count = 3.7, 3.9, 4
    top = lo + tier * count
    m.block(m.p, -9, lo, "aaa89f")
    m.block(m.p, lo, top, "3a3936", ROOF, underside=False)
    for e in sides:
        if e.w < 3:
            continue
        glazed = e is street
        n = round(e.w / (1.06 if glazed else 1.25))
        w = e.w / n
        for j in range(count):
            y = lo + j * tier
            if m.lod:
                face(m, e, 0, e.w, y + 0.05, y + tier - 0.1, 0.05, "8b8478" if glazed else TIMBER)
                for i in range(j % 2, n, 4) if glazed else ():
                    face(m, e, i * w, (i + 1.4) * w, y + 0.05, y + tier - 0.1, 0.09, TIMBER)
                continue
            for i in range(n):
                # Every storey deals the same boards and panes in another order.
                kind = (0, 3, 1, 0, 2, 3, 0, 1, 3, 2, 1)[(i * 4 + j * 7 + i * j) % 11] if glazed else 4
                m.instance(("slat", kind), lambda kind=kind: slat(kind), e, (i + 0.5) * w, y, 0, w, tier)
            if not glazed:
                face(m, e, 0, e.w, y + 0.03, y + 0.1, 0.31, "b9b4a8")
        e.box(m, e.w / 2, top + 0.12, -0.1, e.w, 0.24, 0.3, "5a5650")
    # Porch: a white slab-and-wall frame running out past the corner to the north.
    f, g = street, -1.0
    porch = geo.Polygon([f.xy(u, d) for u, d in ((-7.5, -9), (0, -9), (0, 0.35), (-7.5, 0.35))])
    m.block(porch, -9, g, "a09d94")
    frame = Wall(*f.xy(0, 0.35), f.c, f.s)
    carved(
        m,
        porch.union(
            geo.Polygon([f.xy(u, d) for u, d in ((-0.1, -0.2), (12, -0.2), (12, 0.35), (-0.1, 0.35))])
        ),
        g,
        lo,
        [(frame, 2.2, 18.2, 0.05, 2.95, 0.5)],
        CAST,
        roof="b9b6ac",
    )
    frame.box(m, -5.8, 1.5, -0.4, 2.1, 2.9, 0.1, "4b4e50")
    if not m.lod:
        for i in range(12):
            frame.box(m, -5.8, 0.2 + i * 0.235, -0.32, 2.1, 0.07, 0.08, "74787a")
        for u, w, d in ((-3.4, 2.4, 0.42), (-0.9, 2.4, 0.42), (1.7, 2.4, 0.3), (4.2, 2.4, 0.3)):
            face(m, frame, u - w / 2, u + w / 2, 0.08, 2.92, -d, "c0d0c4", (0.95, 0.95, 1.03, 1.03))
            frame.box(m, u + w / 2, 1.5, -0.3, 0.07, 2.9, 0.1, "4b4e50")
        panes(m, frame, 9.7, 11.3, 0.05, 2.95, 0.3, 1.7)
    x, z = m.door
    door = (x - f.x) * f.c + (z - f.z) * f.s
    entry(m, Wall(*frame.xy(door), f.c, f.s), 4.0, depth=0.3, sign=False)
    lettering(m, frame, "IBK", -5.6, 3.33, 0.05, 0.42, "55524c")
    # Glass guard and the wedge roof over the terrace.
    if not m.lod:
        for a, b in (((-7.4, 0.25), (0, 0.25)), ((-7.4, -8.9), (-7.4, 0.25))):
            m.quad(
                f.pt(a[0], lo, a[1]),
                f.pt(b[0], lo, b[1]),
                f.pt(b[0], lo + 1.05, b[1]),
                f.pt(a[0], lo + 1.05, a[1]),
                "93aeb0",
            )
            m.beam(f.pt(a[0], lo + 1.08, a[1]), f.pt(b[0], lo + 1.08, b[1]), 0.05, 0.05, "8d9290")
    m.block(
        geo.Polygon([f.xy(u, d) for u, d in ((-4.6, -9.5), (0, -11), (0, -2.4), (-0.6, -2.4))]),
        lo + 3.5,
        lo + 3.95,
        CAST,
    )
    face(m, end, end.w - 11, end.w - 2.6, lo + 0.05, lo + 3.45, 0.42, "4f6067")
    # Open stair up the slope along the street front, boards below it.
    a, b = 12.4, f.w - 0.6
    rise = lo - 0.1
    steps = 7 if m.lod else 20
    for i in range(steps):
        u = a + (b - a - 1.8) * (i + 0.5) / steps
        y = rise * (i + 1) / steps
        f.box(m, u, y - 0.2, 1.35, (b - a - 1.8) / steps + 0.02, 0.4, 2.1, "bcbab1")
    f.box(m, b - 0.9, rise - 0.2, 1.35, 1.9, 0.4, 2.1, "bcbab1")
    for d in (0.28, 2.45):
        m.beam(f.pt(a - 0.2, 0.05, d), f.pt(b - 1.8, rise + 0.1, d), 0.5, 0.18, CAST)
        if not m.lod:
            m.quad(
                f.pt(a, 0.3, d),
                f.pt(b - 1.8, rise + 0.3, d),
                f.pt(b - 1.8, rise + 1.15, d),
                f.pt(a, 1.15, d),
                "8fb0b2",
            )
    for i in range(0 if m.lod else 14):
        u = a + 2.6 + i * 0.72
        h = rise * (u - a) / (b - a - 1.8) - 0.35
        f.box(m, u, (h - 1) / 2, 2.2, 0.14, h + 1, 0.4, TIMBER)


def dure(m):
    """67: grey stone, two blue ribbons and a bowed glass hall toward the avenue."""
    from precincts import entry, frontage

    stone, metal, top = "8e9592", "aab0b0", 11.4
    sides = [e for e in edges(m.p.simplify(0.05)) if e.w > 6.5]
    openings = []
    for e in sides:
        w = e.w - 3.4 if e.w > 12 else e.w - 1.8
        openings.append((e, e.w / 2, w, 7.9, 10.3, 0.55))
        front = e.c * 0.75 + e.s * 0.66 > 0.5 and e.w > 12
        near = geo.Point(m.door).distance(geo.LineString([e.xy(0), e.xy(e.w)])) < 5
        if not near:
            openings.append((e, e.w * (0.68 if front else 0.5), w * (0.55 if front else 1), 3.5, 5.7, 0.55))
        if e.w > 25:
            openings.append((e, e.w / 2, w, 0.3 if e.s > 0 else -0.5, 2.0, 0.45))
    m.block(m.p, -9, -0.5, "8d918e")
    carved(m, m.p, -0.5, top, openings, stone)
    for e, u, w, y0, y1, d in openings:
        panes(m, e, u - w / 2, u + w / 2, y0, y1, d - 0.05, 1.5, "46535c", y0 + 0.65, "4f7488")
    # Light metal storey set back over the upper ribbon.
    crown = m.p.buffer(-2.2, join_style=2)
    m.block(crown, top, top + 3.1, metal, ROOF, underside=False)
    for e in edges(m.p):
        if m.lod or e.w < 4:
            continue
        for y in (top + 0.5, top + 1.0):
            e.box(m, e.w / 2, y, -0.2, e.w, 0.05, 0.05, "8d9290")
        for i in range(round(e.w / 2.6) + 1):
            e.box(m, i * e.w / round(e.w / 2.6), top + 0.5, -0.2, 0.05, 1, 0.05, "8d9290")
    # Bowed hall at the avenue corner: radius fitted by eye to the photos.
    corner = geo.Point(-223.4 - m.x, -384.1 - m.z)
    inner = min((e for e in sides), key=lambda e: geo.Point(e.xy(0)).distance(corner))
    centre = geo.Point(inner.xy(1.5, -7.2))
    hall = centre.buffer(9.6, quad_segs=9).difference(m.p.buffer(-0.3, join_style=2))
    hall = max(hall.geoms, key=lambda p: p.area) if hall.geom_type == "MultiPolygon" else hall
    m.block(hall, -9, -4.4, "8d918e")
    m.block(hall, -4.4, 1.3, "4f7488", underside=False)
    for y, h, out in ((1.3, 0.55, 0.45), (-1.7, 0.4, 0.12)):
        m.block(hall.buffer(out), y, y + h, "d3d6d3", "b3b8b6")
    for e in edges(hall) if not m.lod else ():
        if centre.distance(geo.Point(e.xy(e.w / 2))) < 9:
            continue
        for v in (0, e.w / 2):
            e.box(m, v, -1.55, 0.03, 0.07, 5.7, 0.1, "d3d8d8")
        for y in (-3.3, 0.0):
            e.box(m, e.w / 2, y, 0.03, e.w, 0.06, 0.1, "d3d8d8")
    for e, other in itertools.pairwise(sides):
        if abs(e.c * other.c + e.s * other.s) > 0.85 and e.w < 20 and e.s > 0:
            e.box(m, e.w * 0.3, 4.4, 0.35, 3.4, 5.4, 0.3, "e7e8e4")
    f = frontage(m, m.x + m.door[0], m.z + m.door[1], 4.4)
    f.box(m, 0, 3.55, 0.9, 5.6, 0.35, 2.4, "d3d6d3")
    entry(m, f, 3.4, sign=False)
