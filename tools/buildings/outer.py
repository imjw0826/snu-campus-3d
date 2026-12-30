"""Halls on the outer roads, matched to photographs one face at a time."""

import shapely as geo
from detail import lettering
from elevations import face
from mesh import SIGN_BLUE, Mesh, Wall, edges
from precincts import ROOF, entry, frontage, recess
from punched import evenly, local, row

SILVER = "c9cccb"
STEEL = "4a4b49"


def awning():
    """A tilted shade over one light of a ribbon."""
    m = Mesh()
    e = Wall(0, 0, 1, 0)
    a, b = e.pt(-0.47, 1, 0.04), e.pt(0.47, 1, 0.04)
    c, d = e.pt(0.47, 0.62, 0.52), e.pt(-0.47, 0.62, 0.52)
    m.quad(d, c, b, a, "a5a8a6")
    m.quad(a, b, c, d, "5b5d5b")
    return m


def bar(m, e, u, y, d, w, h, t, col):
    """One of many equal bars, stored once."""

    def make():
        one = Mesh()
        Wall(0, 0, 1, 0).box(one, 0, 0, 0, 1, 1, t, col)
        return one

    m.instance(("bar", t, col), make, e, u, y, d, w, h)


def ribbon(m, e, left, right, y, h=1.35, pitch=1.6):
    """Low lights in one long strip, two in three with a shade."""
    if m.lod:
        face(m, e, left, right, y, y + h, 0.05, "6e7170")
        return
    n = max(1, round((right - left) / pitch))
    w = (right - left) / n
    items = [(left + (i + 0.5) * w, w - 0.05) for i in range(n)]
    row(m, e, y, h, items, "deep")
    for i, (u, v) in enumerate(items):
        if i % 3 != 2:
            m.instance("awning", awning, e, u, y, 0, v, h)
    e.box(m, (left + right) / 2, y + h + 0.08, 0.1, right - left + 0.2, 0.12, 0.24, "b4b7b5")


def joints(m, e, levels, tint="a4a7a6"):
    if not m.lod:
        for y in levels:
            face(m, e, 0.05, e.w - 0.05, y, y + 0.025, 0.013, tint)


def steel_door(m, f, u, floor, w=1.8, h=2.2, tint="6b756e"):
    f.box(m, u, floor + h / 2, 0.03, w + 0.16, h + 0.08, 0.1, "8c8f8a")
    f.box(m, u, floor + h / 2, 0.07, w, h, 0.08, tint)
    if m.lod:
        return
    if w > 1.3:
        f.box(m, u, floor + h / 2, 0.115, 0.025, h, 0.02, "3b3c3a")
    f.box(m, u + 0.12, floor + 1.02, 0.15, 0.04, 0.2, 0.08, "d2d3cf")
    f.box(m, u, floor - 0.12, 0.3, w + 0.5, 0.24, 0.62, "aaa89f")


def vent(m, f, u, y, w=1.3, h=0.55):
    f.box(m, u, y, 0.03, w, h, 0.08, "3b3c3a")
    if not m.lod:
        for k in range(4):
            bar(m, f, u, y - h / 2 + (k + 0.5) * h / 4, 0.09, w, 0.05, 0.07, "a3a59f")


def store120(m, p):
    """Hazardous goods store. No photograph; doors, vents and roof are estimates."""
    sides = sorted(edges(p), key=lambda e: e.w)
    m.block(p, -8, 3.0, "a5a096")
    m.block(p.buffer(0.22, join_style=2), 3.0, 3.24, "817f77", "767974")
    long = sides[-1]
    south = max(edges(p), key=lambda e: e.c)
    steel_door(m, south, south.w / 2, -0.3, 1.7)
    steel_door(m, long, 3.4, 0.12, 1.0)
    for e in edges(p):
        if e.w < 5:
            continue
        for u, _ in evenly(e.w, 3.3, 1.3):
            if e.w < 15 or abs(u - 3.4) > 1.4:
                vent(m, e, u, 2.55)
    if m.lod:
        return
    # Yellow warning plates by both doors.
    south.box(m, south.w / 2 + 1.15, 1.35, 0.03, 0.34, 0.44, 0.04, "c9a227")
    long.box(m, 4.4, 1.7, 0.03, 0.44, 0.44, 0.04, "c9a227")
    lettering(m, long, "120", long.w / 2, 1.7, 0.06, 0.42, "4e4a42")


def garage331(m):
    """Vehicle workshop. No photograph; two roller doors face the paved yard."""
    top = 5.9
    wall = "c3c4be"
    m.block(m.p, -8, 0.25, "8f8d86")
    m.block(m.p, 0.25, top, wall)
    from build import pitched

    pitched(m, top, 1.5, "a9adac")
    for e in edges(m.p):
        joints(m, e, (1.3, 2.6, 3.9, 5.2), "a9aaa4")
        west = e.w > 15 and e.s > 0.5
        if not west:
            if e.w > 15:
                row(m, e, 3.9, 1.0, evenly(e.w, 3.6, 2.4), "strip")
            continue
        for u in (3.1, 8.3):
            e.box(m, u, 2.15, 0.02, 4.5, 3.95, 0.16, "d8d6cc")
            e.box(m, u, 2.03, 0.08, 4.0, 3.6, 0.12, "8b908d")
            if m.lod:
                continue
            for k in range(14):
                bar(m, e, u, 0.35 + k * 0.255, 0.155, 3.96, 0.03, 0.04, "6d716e")
            e.box(m, u, 4.05, 0.25, 4.4, 0.5, 0.46, "9da19e")
            for s in (-1, 1):
                e.box(m, u + s * 2.15, 0.65, 0.2, 0.16, 0.9, 0.16, "c9a227")
        # Sill the vehicles cross, falling to the yard.
        m.beam(e.pt(5.7, 0.13, 0.05), e.pt(5.7, -0.02, 1.7), 0.22, 9.8, "a19f97")
        steel_door(m, e, 12.4, 0.62, 1.0)
        row(m, e, 3.6, 1.0, [(12.4, 1.8), (15.4, 1.8)], "strip")
    m.slab(2, top + 1.65, 0, 1.4, 0.9, 1.4, "b4b7b5")


def institute(m):
    """105 (north), 105-1 (along the road) and 105-2 (the tower over the south court)."""
    a = m.axis
    tower = m.rect(6.4, 7.58, 23.6, 11.04)
    old = m.rect(-16.25, 0, 21.7, 25.6)
    annex = m.rect(10.9, -5.4, 32.6, 15.1)
    for p in (tower, old, annex):
        m.block(p.difference(m.cut), -8, 0, "9b9a93")
    court = m.p.difference(geo.union_all([tower, old, annex]).buffer(0.02))
    m.block(court, -6, 1.0, "a8a69e", "b3b1a9")

    # 105-1/web-naver-01: two low window strips each side of a dark gabled shaft.
    m.block(annex, 0, 12.4, SILVER, ROOF)
    m.block(annex.buffer(0.1, join_style=2), 12.4, 12.65, "b7bab8", ROOF, underside=False)
    road = local(m, 10.9, -12.95, "z", -1)
    left = Wall(*road.xy(-16.3), road.c, road.s, 32.6)
    end = local(m, 27.2, -5.4, "x", 1)
    end = Wall(*end.xy(-7.55), end.c, end.s, 15.1)
    joints(m, left, (4.1, 7.2, 8.3, 11.0))
    joints(m, end, (4.1, 7.2, 8.3, 11.0))
    for y in (5.4, 9.1):
        ribbon(m, left, 1.2, 13.4, y)
        ribbon(m, left, 19.2, 31.4, y)
        ribbon(m, end, 1.2, 13.9, y)
        inner = local(m, 22.8, 2.15)
        ribbon(m, Wall(*inner.xy(-4.3), inner.c, inner.s, 8.6), 0.6, 8, y)
    road.box(m, 0, 8.3, 0.1, 3.5, 10.8, 0.7, "3f4a50")
    for s in (-1, 1):
        road.box(m, s * 1.8, 8.3, 0.15, 0.2, 10.8, 0.9, STEEL)
        m.beam(road.pt(s * 1.95, 13.6, -0.6), road.pt(0, 15.1, -0.6), 0.16, 2.3, STEEL)
    m.quad(
        road.pt(-1.8, 13.6, 0.45),
        road.pt(1.8, 13.6, 0.45),
        road.pt(0, 15, 0.45),
        road.pt(0, 15, 0.45),
        "3f4a50",
    )
    if not m.lod:
        for u in (-0.6, 0.6):
            bar(m, road, u, 10, 0.48, 0.07, 7.2, 0.08, "8d918f")
        for k in range(6):
            bar(m, road, 0, 7 + 1.3 * k, 0.48, 3.5, 0.07, 0.08, "8d918f")
    road.box(m, 0, 6.45, 1.5, 6.6, 0.42, 2.9, STEEL)
    for s in (-1, 1):
        road.box(m, s * 3.0, 4.6, 2.6, 0.24, 3.3, 0.24, STEEL)
    entry(m, road, 3.3, depth=-0.5, verified=True, sign=False, grade=3.02)
    lettering(m, road, "105-1", 0, 6.45, 2.98, 0.3, "e8e8e2")

    # 105/web-google-01: three strips over the road, a glass-block drum on the north end.
    m.block(old, 0, 16.0, SILVER, ROOF)
    m.block(old.buffer(0.1, join_style=2), 16.0, 16.3, "b7bab8", ROOF, underside=False)
    east = local(m, -16.25, -12.8, "z", -1)
    east = Wall(*east.xy(-10.85), east.c, east.s, 21.7)
    west = local(m, -16.25, 12.8)
    west = Wall(*west.xy(-10.85), west.c, west.s, 21.7)
    joints(m, east, (3.9, 7.7, 11.5, 14.7))
    for y in (5.0, 8.8, 12.6):
        ribbon(m, east, 1.0, 19.6, y)
        ribbon(m, west, 1.0, 20.7, y)
    ribbon(m, west, 1.0, 20.7, 1.2)
    north = local(m, -27.1, 0, "x", -1)
    for y in (4.7, 8.5, 12.3):
        for u in (-11.1, -9.7):
            north.box(m, u, y + 1, 0.02, 0.8, 2.0, 0.1, "4c5d66")
            if not m.lod:
                north.box(m, u, y - 0.06, 0.08, 0.95, 0.1, 0.2, "aeb1af")
    drum = geo.Point(north.xy(-6.2, 0.35)).buffer(1.6, quad_segs=3 if m.lod else 4)
    m.block(drum, -7, 17.4, "a3aaa2", "b9bcba")
    if not m.lod:
        for y in (3.4, 12.2):
            m.block(drum.buffer(0.07), y, y + (0.8 if y > 12 else 0.5), "c5c8c6", underside=False)
    north.box(m, 3.6, 8.4, 0.5, 3.0, 17.8, 1.3, "9a9d9b")
    north.box(m, 8.9, 8.2, 0.5, 7.2, 15.0, 1.3, "7a9ba6")
    for k in range(5):
        north.box(m, 8.9, 0.75 + 3.7 * k, 0.58, 7.35, 0.42, 1.36, "e0e2df")
    if not m.lod:
        for k in range(34):
            bar(m, north, 3.6, 0.9 + 0.49 * k, 1.2, 3.0, 0.1, 0.16, "d3d5d3")
        for i in range(6):
            bar(m, north, 5.4 + i * 1.4, 8.2, 1.17, 0.07, 15, 0.08, "d3d5d3")
        for i in range(9):
            bar(m, north, 3 + i * 1.1, 17.75, 0.2, 0.1, 0.2, 3.4, "dfe1de")
    for d in (-1.1, 1.5):
        north.box(m, 7.4, 17.55, d, 10.2, 0.16, 0.14, "dfe1de")

    # 105-2/web-naver-01: dark fins, a glass centre and a pale panelled head over
    # a deep porch. The annex on its right fixes the face to the south court.
    from precincts import skin

    back = Wall(*a.xy(6.4, 13.1), a.c, a.s)
    south = local(m, 18.2, 7.6, "x", 1)
    floor = 2.19
    ground = tower.difference(recess(m, back, 7.6, 1.45)).difference(m.cut)
    m.block(ground, 0, 6.2, "8a8d8b")
    skin(m, tower, 6.2, 26.0, 5, SILVER, "glass", 2.35)
    m.block(tower.buffer(0.08, join_style=2), 26.0, 26.4, "8a8d8b", ROOF)
    for i in range(7):
        bar(m, south, -5.35 + i * 0.78, (1 + 27.2 - 0.22 * i) / 2, 0.6, 0.26, 26.2 - 0.22 * i, 1.3, "565856")
    for i, lo, hi in ((0, 13, 21), (1, 7, 24), (3, 11, 19)):
        south.box(m, -4.96 + i * 0.78, (lo + hi) / 2, 0.3, 0.5, hi - lo, 0.5, "7b5746")
    south.box(m, 3.35, 20.3, 0.22, 4.4, 13.8, 0.5, "dfe3e1")
    south.box(m, 1.9, 4.2, 0.08, 7.0, 4.0, 0.2, "4a5a60")
    if not m.lod:
        for k in range(1, 9):
            y = 13.4 + k * 1.53
            face(m, south, 1.15, 5.55, y, y + 0.03, 0.48, "9ea2a0")
            for u in (1.9 + (k % 3) * 1.1,):
                face(m, south, u, u + 0.03, y - 1.53, y, 0.48, "9ea2a0")
        for y in (8.6, 10.2, 12.4):
            south.box(m, 2.6, y, 0.12, 5.9, 0.3, 0.26, "a9adab")
    porch = 2.7
    south.box(m, porch, 6.35, 1.9, 6.0, 0.9, 3.9, "b9bbb8")
    for u in (0.05, 5.35):
        south.box(m, u, (floor + 5.9) / 2, 3.5, 0.55, 5.9 - floor, 0.6, "5d5f5d")
    f = Wall(*south.xy(porch), south.c, south.s)
    f.box(m, 0, (1 + floor) / 2 - 0.4, 1.95, 6.4, floor - 0.2, 3.9, "b9b7ae")
    for i in range(6):
        h = (floor - 1) * (6 - i) / 7
        f.box(m, 0, 1 + h / 2 - 0.1, 4.06 + 0.34 * i, 6.4, h + 0.2, 0.36, "c7c5bc")
    # Railed terrace to the west of the steps.
    south.box(m, -3.0, 1.2, 2.9, 4.9, 2.3, 5.6, "cfcec7")
    entry(m, f, 4.2, depth=-0.2, verified=True, sign=False, grade=floor)
    lettering(m, f, "105-2", 0, 6.35, 3.9, 0.42, "45494a")
    if not m.lod:
        for y in (3.3,):
            south.box(m, -3.0, y, 5.6, 4.9, 0.05, 0.05, "8a8d8b")
        for i in range(5):
            bar(m, south, -5.35 + i * 1.18, 2.85, 5.6, 0.06, 1.0, 0.06, "8a8d8b")
    # The west stair meets the mapped footway; its face is not photographed.
    back.box(m, 0, 5.1, 1.04, 9, 0.42, 3.0, "b9bbb8")
    entry(m, back, 5, 1.19, 1.16, True, False)


def tooth():
    """One timber blade and the narrow light beside it, 3.2 m bay."""
    m = Mesh()
    e = Wall(0, 0, 1, 0)
    face(m, e, -0.16, 0.13, 0.05, 0.9, 0.03, "4e6670")
    face(m, e, -0.16, 0.13, 0.05, 0.3, 0.05, "8c9696")
    face(m, e, 0.13, 0.2, 0.05, 0.9, 0.04, "6d5a48")
    e.box(m, -0.24, 0.5, 0.55, 0.075, 1, 1.1, "86694f")
    e.box(m, 0.3, 0.5, 0.45, 0.06, 1, 0.9, "86694f")
    return m


def dental(m):
    """086/web-google-02 gives the whole south face; levels are scaled from it."""
    lo, hi = 8.2, 22.0
    pale = "d3ccbf"
    m.base(m.p, lo, 1.45, True)
    front = local(m, 0, -17, "z", -1)
    wall = local(m, 0, -14.4, "z", -1)
    # Hospital block at the west end.
    m.slab(29.8, (lo + hi) / 2, -1.4, 16.8, hi - lo, 31.2, pale)
    # Glazed court set eleven metres back behind the open frame.
    m.facade(m.rect(14.7, 3.5, 13.6, 20), lo, 21, 3, "glass", "8a8d8b", "9a9c98")
    m.slab(14.7, 21.2, 3.5, 13.6, 0.4, 20, "8a8a84")
    # Teaching wing.
    m.slab(-15.1, (lo + hi) / 2, -0.4, 46.2, hi - lo, 28.2, pale)
    m.slab(-15.1, hi + 0.1, -0.4, 46.2, 0.2, 28.2, "9a968c")
    front.box(m, 8.3, hi - 0.8, -1.4, 59.6, 1.6, 2.8, pale)
    front.box(m, 8.3, lo + 0.6, -1.4, 59.6, 1.2, 2.8, pale)
    front.box(m, 37.75, 15.1, -1.4, 0.8, 13.8, 2.8, pale)
    for y in (13.05, 16.85):
        front.box(m, 14.6, y, -1.25, 45.6, 0.2, 2.5, "8f7a63")
    bays = 14
    w = 45.2 / bays
    for j in range(3):
        y = 9.4 + 3.75 * j
        if m.lod:
            face(m, wall, -8, 37.4, y + 0.3, y + 3.2, 0.2, "6e665c")
            continue
        for i in range(bays):
            m.instance("tooth", tooth, wall, -7.9 + (i + 0.5) * w, y, 0.45, w, 3.65)
    # Low slatted loggia across the open bay.
    front.box(m, -14.7, 12.1, -1.3, 13.4, 0.16, 2.6, "8f7a63")
    for i in range(13 if not m.lod else 0):
        bar(m, front, -21 + i * 1.05, 10.7, -0.4, 0.14, 2.7, 0.5, "86694f")
    for u in (-18, -10):
        front.box(m, u, 4, -1.5, 0.75, 8.4, 0.75, "c9c7c0")
    # Slits stagger from floor to floor; one wide light closes each row.
    side_ = Wall(*front.xy(-29.8), front.c, front.s)
    end = local(m, 38.2, 0, "x", 1)
    for j, y in enumerate((9.5, 13.4, 17.3)):
        shift = 0.95 if j == 1 else 0
        for u in (-4.55, -2.75, -0.95):
            bar(m, side_, u + shift, y + 1.65, 0.0, 0.46, 3.3, 0.1, "4e6068")
        bar(m, side_, 5.4, y + 1.65, 0.0, 1.5, 3.3, 0.1, "4e6068")
        for z in (12.2, 9.8, 7.4, 1.6):
            bar(m, end, -z - shift, y + 1.65, 0.0, 0.46, 3.3, 0.1, "4e6068")
        end.box(m, 11.5, y - 0.35, 0.1, 7.2, 0.2, 0.5, "8f7a63")
    # Tall timber screen near the corner of the west end.
    end.box(m, 11.5, 15.2, -0.02, 7.2, 12, 0.1, "4c443c")
    for i in range(9 if not m.lod else 4):
        end.box(m, 8.1 + i * (0.85 if not m.lod else 2.2), 15.2, 0.25, 0.22, 12, 0.6, "9a6f4e")
    # Ribbed plant storey with its band of lights.
    m.slab(-14.8, 24.15, 1.5, 44.6, 4.2, 19, "78654f")
    roof = local(m, -14.8, -8, "z", -1)
    face(m, roof, -21.5, 21.5, 22.4, 23.7, 0.04, "5d6d72")
    for i in range(56 if not m.lod else 0):
        bar(m, roof, -22 + i * 0.8, 24.15, 0.12, 0.12, 4.2, 0.24, "8d785f")
    m.slab(-16, 26.45, 3, 40, 0.12, 12, "43423f")
    # Entrance hall under the hospital block.
    m.slab(26, 6.08, -14, 24.6, 3.82, 3.8, "75a1b1")
    m.slab(26, 8, -15.4, 25.15, 0.38, 3.2, "a9a398")
    for j in range(15, 38, 2):
        m.slab(j, 6.11, -15.96, 0.089, 3.89, 0.16, "d4cfbf")
    # Terrace over the lower ground; a railed stair runs up along its wall.
    m.slab(-24.6, 1.2, -16.6, 26.4, 9, 5.2, "bdbab1")
    rail = local(m, 0, -19.1, "z", -1)
    foot, head, low = 2.4, 11.4, 2.75
    n = 17
    for i in range(n if not m.lod else 0):
        t = (i + 0.5) / n
        top = low + (5.7 - low) * (i + 1) / n
        bar(m, rail, foot + (head - foot) * t, top - 1.2, -0.9, (head - foot) / n + 0.01, 2.4, 1.9, "bdbab1")
    if m.lod:
        m.beam(rail.pt(foot, low - 1, -0.9), rail.pt(head, 4.7, -0.9), 2, 1.9, "bdbab1")
    else:
        for d in (-1.8, 0):
            for h in (0.55, 1.0):
                m.beam(rail.pt(foot, low + h, d), rail.pt(head, 5.7 + h, d), 0.05, 0.05, "8a8d8b")
        for h in (0.55, 1.0):
            rail.box(m, 24.6, 5.7 + h, 0, 26.4, 0.05, 0.05, "8a8d8b")
        for i in range(18):
            bar(m, rail, 11.5 + i * 1.54, 6.2, 0, 0.05, 1.0, 0.05, "8a8d8b")
    from landmarks import portal, stairs

    stairs(m, 25, -19, 13, 1.19, 5.6)
    m.slab(25, 1, -13, 13, 0.38, 2, "d8d4c8")
    portal(m, 25, -13.08, (0, -1), 1.19, 7)


def chemical(m):
    """311/n-42a95868 looks at the southeast corner over the falling road."""
    stone, dark = "c6c7c3", "3b3f45"
    low, high = 10.4, 16.2
    f = frontage(m, -17, 1237.1, 7)
    hall = recess(m, f, 6.6, 2.3)
    m.block(m.p, -8, 0, "a5a49d")
    m.block(m.p.difference(hall), 0, 3.95, stone)
    m.block(m.p, 3.95, low, stone, ROOF)
    m.block(m.p.buffer(0.06, join_style=2), low, low + 0.3, "d6d7d3", "64686a", underside=False)
    x0, z0 = -22.5 - m.x, 1240 - m.z
    upper = m.p.difference(geo.box(x0, z0, x0 + 40, z0 + 60))
    green = "71a07f"
    m.block(upper, low, high, stone, green)
    m.block(upper.buffer(0.06, join_style=2), high, high + 0.3, "d6d7d3", green, underside=False)

    for e in edges(m.p):
        if e.w < 4.5:
            continue
        joints(m, e, (1.2, 4.35, 5.0, 8.4, 9.4), "a8a9a5")
        n = round(e.w / 3.5)
        items = [((i + 0.5) * e.w / n, 2.3) for i in range(n)]
        near = [s for s in items if hall.distance(geo.Point(e.xy(s[0]))) > 1.2]
        buried = -e.s < -0.5 or (e.c > 0.5 and e.x + m.x < -35) or e.c < -0.5
        if not buried:
            row(m, e, 0.6, 3.2, near, "ventlight")
        row(m, e, 5.5, 2.6, items, "ventlight")
    for e in edges(upper):
        mid = e.xy(e.w / 2)
        south = e.c > 0.5 and mid[1] + m.z > 1255
        if e.w < 2.5:
            continue
        corner = e.s < -0.5 and mid[1] + m.z > 1240
        if south or corner:
            # Two-tier green glazing turns the corner under the number.
            l, r = (0.25, e.w) if south else (0, 4.2)
            if corner:
                l, r = (0, 4.2)
            face(m, e, l, r, low + 0.35, high - 1.45, 0.06, "4f8079")
            e.box(m, (l + r) / 2, (low + high) / 2 - 0.5, 0.08, r - l, 0.4, 0.14, dark)
            for y in (low + 0.35, high - 1.45):
                e.box(m, (l + r) / 2, y, 0.08, r - l, 0.12, 0.18, dark)
            n = round((r - l) / 1.35)
            for i in range(n + 1 if not m.lod else 0):
                bar(m, e, l + (r - l) * i / n, (low + high) / 2 - 0.5, 0.1, 0.09, 4, 0.16, dark)
            if corner:
                row(m, e, low + 1.6, 1.4, [(u, 1.5) for u in range(7, int(e.w) - 1, 3)], "deep")
            continue
        row(m, e, low + 1.5, 1.6, evenly(e.w, 3.2, 1.7), "deep")
    # Shade blades step along the terrace.
    a, b = (-22.5 - m.x, 1263.6 - m.z), (-22.5 - m.x, 1241 - m.z)
    shade = Wall(a[0], a[1], 0, -1, a[1] - b[1])
    for d in (0.12, 3.6):
        shade.box(m, shade.w / 2, high - 1.7, d, shade.w, 0.2, 0.12, "8f9492")
    for i in range(19 if not m.lod else 0):
        bar(m, shade, 0.3 + i * 1.22, high - 1.55, 1.9, 0.09, 0.26, 3.7, "9ba09e")
    # Attic behind it.
    for x, z, X, Z, rise in ((-31, 1236, -23.6, 1250, 2.6), (-42.4, 1234.5, -37, 1243, 2.2)):
        m.block(geo.box(x - m.x, z - m.z, X - m.x, Z - m.z), high, high + rise, "b9bbb7", green)
    # The aerial shows a row of white plant screens along the west edge.
    for i in range(7):
        x, z = -38.4 - m.x, 1207 + i * 3.8 - m.z
        m.box(x, high + 0.95, z, 8.4, 1.3, 2.9, "dfe0dc")
    # Entrance two metres inside the wall, between round columns.
    inner = Wall(*f.xy(0, -2.3), f.c, f.s)
    inner.box(m, 0, 2, 0.05, 6.5, 3.9, 0.12, "41565c")
    for u in (-2.45, 2.45):
        m.block(geo.Point(f.xy(u, -0.35)).buffer(0.3, quad_segs=2 if m.lod else 4), 0, 3.95, "b4b5b1")
    f.box(m, 0, 4.15, 0.12, 6.8, 0.42, 0.5, dark)
    if not m.lod:
        m.block(hall.intersection(m.p), 0, 0.04, "a9a79f", underside=False)
    entry(m, f, 3.6, depth=2.1)
    sign = max((e for e in edges(m.p) if e.c > 0.5), key=lambda e: e.z)
    lettering(m, sign, "ICP", sign.w - 10.35, 9.35, 0.1, 0.78, SIGN_BLUE)
    lettering(m, sign, "화학공정 신기술연구소", sign.w - 5, 9.35, 0.1, 0.68, SIGN_BLUE)
    number = max((e for e in edges(upper) if e.c > 0.5), key=lambda e: e.z)
    lettering(m, number, "311", number.w - 1.9, high - 0.75, 0.1, 0.95, "5b6063")


MODELS = {"105": institute, "86": dental, "311": chemical, "331": garage331}


def fit(m):
    make = MODELS.get(m.n)
    if make:
        make(m)
    return bool(make)
