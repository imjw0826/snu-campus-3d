"""Outer halls massed from the archived aerial tiles.

Outlines, roof divisions and roof colours are read from the tiles. Unless a
photograph is named, storey heights, openings and wall materials are estimates.
"""

import itertools
from math import cos, pi

import shapely as geo
from detail import lettering
from elevations import face, panel
from mesh import Mesh, Wall, edges, orient
from outer import bar, steel_door, vent
from precincts import frontage
from punched import evenly, hole, local, row

MINT, TEAL, PALE = "7fac8c", "8db5a8", "bfbeb7"


def mass(m, p, lo, hi, wall, roof, rim=0.45, edge=None):
    """A solid with a parapet standing round its own roof colour."""
    if p.is_empty:
        return
    m.block(p, lo, hi, wall, roof)
    if rim and not m.lod:
        ring = p.difference(p.buffer(-0.32, join_style=2))
        m.block(ring, hi, hi + rim, edge or wall, underside=False)


def lights(m, p, floors, h, pitch, w, style, hide=None, least=4, group=1, *, level=False):
    """Openings on the open sides of one mass; `hide` holds its taller neighbours."""
    for e in edges(p.simplify(0.05)):
        if e.w < least or (hide is not None and hide.contains(geo.Point(e.xy(e.w / 2, 0.3)))):
            continue
        for j, y in enumerate(floors):
            # Vertices six metres down belong to the footing.
            if m.lod and (y < -5.5 or (len(floors) > 4 and j % 2)):
                continue
            spots = evenly(e.w, pitch, w, group)
            if level and not m.lod:
                # The yard is graded flat here, below the older survey heights.
                for u, v in spots:
                    m.instance(("hole", style, 0), lambda: hole(style), e, u, y, 0, v, h)
            else:
                row(m, e, y, h, spots, style)


def world(m, *points):
    return geo.Polygon([(x - m.x, z - m.z) for x, z in points])


def arched(m, p, h, rise, col, wall, bands=6, sharp=False):
    """Roof bent (or ridged) across the local X axis, cut to any convex outline."""
    a = m.axis
    flat = geo.transform(p, lambda q: (q - (a.x, a.z)) @ ((a.c, -a.s), (a.s, a.c)))
    _, lo, _, hi = flat.bounds
    mid, half = (lo + hi) / 2, (hi - lo) / 2
    bands = 2 if sharp else 4 if m.lod else bands

    def y(v):
        t = min(1, abs(v - mid) / half)
        return h + rise * (1 - t if sharp else cos(t * pi / 2) ** 0.7)

    cuts = [lo + (hi - lo) * i / bands for i in range(bands + 1)]
    for v, w in itertools.pairwise(cuts):
        part = flat.intersection(geo.box(-999, v, 999, w))
        if part.geom_type != "Polygon" or part.area < 0.01:
            continue
        pts = [a.pt(u, y(d), d) for u, d in list(orient(part, 1).exterior.coords)[:-1]]
        for i in range(1, len(pts) - 1, 2):
            m.quad(pts[0], pts[i], pts[i + 1], pts[min(i + 2, len(pts) - 1)], col)
    ring = list(orient(flat, 1).exterior.coords)
    for (u, v), (s, t) in itertools.pairwise(ring):
        if abs(t - v) < 0.2:
            continue
        stops = sorted({0, 1, *(q for q in ((c - v) / (t - v) for c in cuts) if 0.001 < q < 0.999)})
        for q, r in itertools.pairwise(stops):
            (e, f), (g, k) = ((u + (s - u) * o, v + (t - v) * o) for o in (q, r))
            m.quad(a.pt(e, h, f), a.pt(g, h, k), a.pt(g, y(k), k), a.pt(e, y(f), f), wall)


def hipped(m, x, z, w, d, h, rise, col):
    pt = m.axis.pt
    tip = pt(x, h + rise, z)
    ring = [pt(x + i * w / 2, h, z + j * d / 2) for i, j in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    for a, b in zip(ring, ring[1:] + ring[:1]):
        m.quad(a, b, tip, tip, col)


def plant(m, *items, col="b9bdba"):
    """Roof machinery (x, z, width, depth, height, level)."""
    if not m.lod:
        for x, z, w, d, h, y in items:
            m.slab(x, y + h / 2, z, w, h, d, col)


# --- 66 and the bridge over its yard ---------------------------------------


def bridge66(m):
    """The aerial and OSM 436516329 (layer 1) show the link; the drive passes below."""
    deck = world(m, (205.9, 366.7), (221.3, 369.7), (220.5, 374.0), (205.1, 371.0))
    m.block(deck, 4.15, 7.2, "d6d3ca", "d9dad6")
    for e in edges(deck):
        if e.w < 8:
            continue
        face(m, e, 0.9, e.w - 0.9, 5.15, 6.6, 0.03, "56707d")
        e.box(m, e.w / 2, 4.25, 0.08, e.w, 0.3, 0.2, "b9b7ae")
        for i in range(8 if not m.lod else 0):
            e.box(m, 0.9 + i * (e.w - 1.8) / 7, 5.87, 0.06, 0.09, 1.5, 0.12, "c9ccca")


def cadets(m):
    wall = "d6d3ca"
    top = 11.2
    mass(m, m.p, -9, top, wall, "d9dad6", 0.5)
    lights(m, m.p, (1.0, 4.7, 8.4), 1.7, 3.5, 2.0, "white", level=True)
    plant(m, (-13, 3.4, 5.4, 4.6, 2.6, top), (2, -2, 2.4, 1.6, 1.1, top), col=wall)
    m.entry(4)


# --- Science park on Nakseongdae-ro -----------------------------------------


def exhibition(m):
    """The 97 m hall of the science park. Mapped only in part; full length from the aerial."""
    body = world(m, (624, -992.5), (721, -978.8), (718.8, -954), (621.4, -967.6))
    eave = world(m, (621.4, -967.6), (712.6, -954.9), (711.9, -949.4), (620.6, -962.2))
    a, b = (624, -992.5), (721, -978.8)
    size = geo.Point(a).distance(geo.Point(b))
    f = Wall(721 - m.x, -978.8 - m.z, (a[0] - b[0]) / size, (a[1] - b[1]) / size, size)
    south = Wall(620.6 - m.x, -962.2 - m.z, 0.9903, 0.1388, 92.2)
    stone = "cfcfc9"
    mass(m, body, -7, 9.4, stone, "b4bab9", 0.35, "c4c9c8")
    m.block(eave, -7, 0.1, "a9a79f")
    m.block(eave, 5.6, 6.1, "d9dbd8", "c9cecc")
    wall = Wall(*south.xy(0, -5.45), south.c, south.s, 92)
    # Glazed promenade under the south eave, solid exhibition walls behind.
    face(m, wall, 5, 88, 0.4, 5.4, 0.05, "56707d")
    for i in range(16):
        south.box(m, 3 + i * 5.75, 2.8, -0.5, 0.42, 5.6, 0.42, "d9dbd8")
    for i in range(36 if not m.lod else 0):
        bar(m, wall, 5 + i * 2.37, 2.9, 0.1, 0.08, 5, 0.1, "c9ccca")
    # North wall: tall slots between panels and the visitors' doors.
    for i in range(9):
        u = 8 + i * 10.4
        face(m, f, u - 0.6, u + 0.6, 1.2, 8.4, 0.04, "56707d")
        if not m.lod:
            f.box(m, u + 5.2, 4.7, 0.02, 0.12, 9.2, 0.08, "a9aaa4")
    # Roof light over the middle of the hall, in a raised frame.
    x, z = f.xy(52.5, -13.2)
    for w, d, y, col in ((41, 14, 9.75, "d3d6d4"), (39.6, 12.6, 10.0, "2f4a58")):
        m.box(x, y - 0.15, z, w, 0.5, d, col, -f.c, -f.s)
    top = Wall(x, z, -f.c, -f.s)
    for i in range(5 if not m.lod else 0):
        top.box(m, -16 + 8 * i, 10.3, 0, 0.3, 0.2, 12.6, "d3d6d4")
    for d in (-3.2, 0, 3.2) if not m.lod else ():
        top.box(m, 0, 10.3, d, 39.6, 0.2, 0.24, "d3d6d4")
    if not m.lod:
        lettering(m, f, "과학전시관", 88, 7.1, 0.12, 1.2, "4a5660")
    m.p = geo.union_all([body, eave])
    m.entry(5)


def annex_science(m):
    """The square hall beside it, with the green glazing seen under its south eave."""
    top = 7.6
    mass(m, m.p, -7, top, "cfcfc9", "b4bab9", 0.35, "c4c9c8")
    lights(m, m.p, (4.4,), 1.5, 5.2, 3.6, "strip", level=True)
    for e in edges(m.p):
        if e.c > 0.7:
            face(m, e, 1.5, e.w - 1.5, 0.3, 3.6, 0.05, "4c7a70")
            e.box(m, e.w / 2, 4.0, 1.2, e.w, 0.25, 2.6, "e0e1dc")
            for i in range(8 if not m.lod else 0):
                e.box(m, 1.5 + i * (e.w - 3) / 7, 1.95, 0.08, 0.1, 3.4, 0.12, "dfe2dc")
    m.entry(4)


def roadside_shed(m):
    """Single-storey sheds in the fields; the tiles show split metal roofs and short shadows."""
    long = max(edges(m.p), key=lambda e: e.w)
    low = m.b["id"] == "ov-208331a7"
    halves = [m.p] if low else [m.rect(-9.3, 0, 16.6, 20.2), m.rect(9.3, 0, 16.6, 20.2)]
    if not low:
        m.block(m.rect(0, 0, 3, 17), -7, 2.9, "9a9c97", "6c7272")
    for k, p in enumerate(halves):
        h = 3.4 if low else 4.0
        m.block(p, -7, h, "bdbdb4" if low else "b7bab6", "aab2b4")
        if not low:
            arched(m, p.buffer(0.3, join_style=2), h, 1.15, "aab2b4", "b7bab6", sharp=True)
        lights(m, p, (1.5,), 1.0, 5.4, 1.8, "strip", halves[1 - k] if not low else None)
    near = long if low else max(edges(halves[1]), key=lambda e: e.w)
    steel_door(m, near, near.w * 0.72, 0.1, 2.6, 2.5, "7b8580")
    m.entry(2.6)


# --- Faculty flats 122-1 to 122-7 --------------------------------------------


def veranda(shade):
    """122-3/rv-naver: railed balcony, white slabs, green-tinted sashes set well back."""
    m = Mesh()
    e = Wall(0, 0, 1, 0)
    face(m, e, -0.47, 0.47, 0.1, 0.93, 0.02, "2e3738")
    for i, (l, r) in enumerate(((-0.46, -0.16), (-0.14, 0.15), (0.17, 0.46))):
        tint = ("5b8784", "4d7274", "6d9893")[(i + shade) % 3]
        face(m, e, l, r, 0.13, 0.86, 0.05, tint, (0.95, 1.1, 0.7, 0.6))
    for x in (-0.15, 0.16):
        face(m, e, x - 0.012, x + 0.012, 0.1, 0.9, 0.08, "e2e4de")
    face(m, e, -0.47, 0.47, 0.62, 0.645, 0.08, "e2e4de")
    e.box(m, 0, 0.05, 0.4, 1, 0.1, 0.8, "dad9d1")
    for x in (-0.49, 0.49):
        m.quad(e.pt(x, 0, 0), e.pt(x, 1, 0), e.pt(x, 1, 0.78), e.pt(x, 0, 0.78), "cfcec6")
        m.tone(0.55, 0.45, 0.95, 1)
    face(m, e, -0.48, 0.48, 0.4, 0.418, 0.78, "4b5150")
    for i in range(13):
        x = -0.468 + i * 0.078
        face(m, e, x - 0.005, x + 0.005, 0.1, 0.4, 0.78, "4b5150")
    return m


def faculty(m):
    n = m.n
    if n in ("122-2", "122-4"):
        # The street end is cut on the skew, as the tiles show; blunt its tip.
        m.p = m.p.intersection(m.rect(-15 if n == "122-4" else -9, 0, 70 if n == "122-4" else 37, 40))
        tip = {"122-2": 10.2, "122-4": 22.6}[n]
        m.p = m.p.intersection(m.rect(tip - 50, 0, 100, 40))
    elif n == "122-5":
        m.p = m.p.intersection(m.rect(0, -1.6, 40, 13.4))
    elif n == "122-3":
        m.p = m.rect(0.9, -0.3, 65.6, 13.2)
    storeys = {"122-1": 6, "122-3": 6, "122-6": 5}.get(n, 5)
    dy, first = 2.95, 1.05
    h = first + dy * storeys + 0.3
    white, tile = "d8d6ce", "b3a28c"
    m.block(m.p, -9, first, "9b978e")
    m.block(m.p, first, h, white, underside=False)
    m.block(m.p.buffer(0.45, join_style=2, mitre_limit=1.5), h, h + 0.24, "4a4d4c", underside=not m.lod)
    arched(m, m.p.buffer(0.3, join_style=2, mitre_limit=1.5), h + 0.24, 2.5, "bcc1bf", white)
    from build import elevation

    for e in edges(m.p.simplify(0.05)):
        if e.w < 5:
            continue
        along = abs(e.c * m.axis.c + e.s * m.axis.s) > 0.9
        if m.lod:
            for j in range(0, storeys, 2):
                face(m, e, 0.8, e.w - 0.8, first + j * dy + 0.4, first + j * dy + 2.6, 0.05, "6c7a77")
            continue
        bays = max(1, round(e.w / 3.7))
        w = e.w / bays
        for i in range(bays):
            u = (i + 0.5) * w
            # Two balconies, then one bay of tile with an ordinary window.
            plain = not along or i % 3 == 2
            if plain:
                face(m, e, u - w * 0.42, u + w * 0.42, first + 0.1, h - dy - 0.2, 0.03, tile)
            for j in range(storeys):
                y = first + j * dy
                x, z = e.xy(u, 1)
                if elevation(m.x + x, m.z + z) - m.grade() > y + 0.9:
                    continue
                if plain:
                    row(m, e, y + 1.0, 1.35, [(u, 2.1)], "dorm")
                elif j or geo.Point(e.xy(u)).distance(geo.Point(m.door)) > 3.6:
                    shade = (i * 5 + j * 7) % 3
                    m.instance(("veranda", shade), lambda s=shade: veranda(s), e, u, y, 0, w * 0.97, dy)
    # Stair heads break the roof line.
    for x in range(-24, 25, 12) if not m.lod else ():
        if m.p.contains(geo.Point(m.axis.xy(x, 0)).buffer(3)):
            m.slab(x, h + 2.7, -1.2, 5.6, 0.9, 1.5, "9da3a2")
    m.entry(3.2)


# --- Hoam: convention centre and guest house ----------------------------------


def convention(m):
    """125-1: stepped green roofs, a glazed trough, the great hall and a curved lobby."""
    brick, stone = "94705e", "cfc8b9"
    west = m.rect(-18.2, -12, 16, 17.4)
    north = m.rect(4, -14.6, 28.4, 12.2)
    tower = m.rect(20, -12.5, 6.6, 16.4).intersection(m.p)
    middle = m.rect(-0.6, -3.6, 19.6, 9.8)
    hall = m.p.intersection(m.rect(16.2, 8.2, 20.2, 25))
    south = m.p.intersection(m.rect(-2.2, 10.9, 16.6, 19.2))
    m.block(m.p, -9, 0.4, "8d857b")
    mass(m, west, 0.4, 7.2, brick, MINT)
    mass(m, north, 0.4, 11.4, brick, MINT)
    mass(m, tower, 0.4, 15.2, stone, MINT)
    mass(m, middle, 0.4, 9.6, brick, MINT)
    mass(m, south, 0.4, 12.2, brick, MINT)
    m.block(hall, 0.4, 14.4, brick)
    m.block(hall.buffer(0.5, join_style=2, mitre_limit=1.5), 14.4, 14.9, stone, "8d9f97")
    hipped(m, 16.2, 8.2, 19.6, 23.4, 14.9, 3.6, "8d9f97")
    # The dark trough between the two north roofs, crossed by white frames.
    m.slab(4, 11.55, -14.9, 24, 0.5, 3.4, "3c5560")
    for i in range(9 if not m.lod else 0):
        m.slab(-7 + i * 2.75, 11.95, -14.9, 0.3, 0.5, 4.2, "e3e5e1")
    # Quarter-round glass lobby on the garden corner.
    drum = geo.Point(m.axis.xy(-6.4, 16.4)).buffer(5.6, quad_segs=3 if m.lod else 7)
    m.block(drum, -9, 5.4, stone)
    m.block(drum, 5.4, 11.2, "4c7480", underside=False)
    if not m.lod:
        m.block(drum.buffer(0.35), 11.2, 11.7, stone, "a9b9bd")
    for e in edges(drum) if not m.lod else ():
        e.box(m, 0, 8.3, 0.03, 0.09, 5.8, 0.12, "dfe3e0")
    # Glazed foyer along the forecourt, banquet windows above it.
    front = local(m, -3, -20.7, "z", -1)
    front.box(m, 0, 2.5, 0.06, 42, 4.2, 0.12, "4c6d79")
    front.box(m, 0, 4.9, 1.1, 43, 0.4, 2.4, stone)
    for i in range(15 if not m.lod else 0):
        front.box(m, -21 + 3 * i, 2.5, 0.16, 0.12, 4.2, 0.12, "d5d7d2")
    # entry() sets the doors at the far end of this wall. The last post steps aside
    # so that both leaves stay in view; no photograph shows this front.
    door = 20.48
    for i in range(8 if not m.lod else 0):
        u = -20.5 + i * 5.86
        if abs(u - door) < 2.93:
            u = door - 3.1
        front.box(m, u, 2.3, 1.9, 0.42, 4.7, 0.42, stone)
    if not m.lod:
        front.box(m, door, 0.02, 1.3, 5.4, 0.12, 2.4, "b9b3a6")
    shut = geo.union_all([north, tower, hall, middle, south])
    lights(m, north, (6.6,), 3.0, 4.6, 2.9, "deep", shut)
    lights(m, tower, (6.6, 10.8) if not m.lod else (10.8,), 2.4, 3.2, 1.6, "deep", shut)
    lights(m, hall, (9.8,), 2.8, 5.0, 1.5, "deep", shut)
    lights(m, south, (8.4,), 2.2, 4.4 if not m.lod else 6.6, 2.6, "deep", shut)
    lights(m, west, (1.6,), 3.4, 4.4, 2.8, "deep", geo.union_all([north, middle]), 6)
    m.entry(5)


def guesthouse(m):
    """125-2/web-google-01: brick range, dark canopy, stone-backed glass drum on its right."""
    brick, band = "97634d", "744538"
    wing = m.p.intersection(m.rect(0, 5.4, 34.2, 12.8))
    head = m.p.intersection(m.rect(8.6, -4, 17, 15.6))
    p = geo.union_all([wing, head])
    m.p = p
    m.block(p, -8, 0, "827765")
    mass(m, p, 0, 7.7, brick, MINT, 0.5)
    for e in edges(p):
        if e.w < 3 or m.lod:
            continue
        e.box(m, e.w / 2, 6.75, 0.03, e.w, 0.22, 0.09, band)
        spots = evenly(e.w, 4.4, 2.0)
        for u, w in spots:
            e.box(m, u, 6.15, 0.2, w + 0.5, 0.4, 0.42, "d8cfbd")
            e.box(m, u, 4.05, 0.12, w + 0.4, 0.3, 0.3, "d8cfbd")
    lights(m, p, (4.25,), 1.7, 4.4, 2.0, "deep", least=3)
    lights(
        m, p.difference(m.rect(17, -3.4, 4, 9)), (1.0,) if not m.lod else (), 2.1, 4.4, 2.0, "deep", least=3
    )
    m.slab(15.9, 3.65, -3.38, 8.3, 0.75, 9.3, "33302d")
    m.slab(17.34, 1.69, -3.38, 0.61, 3.38, 6.32, "393e3b")
    f = Wall(*m.axis.xy(17.76, -3.38), m.axis.s, -m.axis.c)
    from precincts import entry

    entry(m, f, 3.46, verified=True, sign=False)
    f.box(m, 0, -0.26, 0.68, 6.62, 0.56, 1.99, "b4ad9c")
    if not m.lod:
        lettering(m, f, "125-2", 0, 3.67, 2.38, 0.31, "d3b487")
    for z in (-6.8, 0.04) if not m.lod else ():
        m.slab(19.33, 1.78, z, 0.29, 3.62, 0.29, "4a4b49")
    centre = geo.Point(m.axis.xy(14.6, -9.9))
    drum = centre.buffer(3.1, quad_segs=2 if m.lod else 6)
    m.block(drum, -8, 9.7, "4d5f66", "6d7576")
    if not m.lod:
        m.block(drum.buffer(0.18), 9.7, 10.1, "cbc4b5")
    # Stone wraps the half towards the canopy.
    stone = drum.buffer(0.14).intersection(m.rect(14.6, -7.9, 9, 3.6))
    if not m.lod:
        m.block(stone, -1, 9.7, "cbc4b5")
    for e in edges(drum) if not m.lod else ():
        e.box(m, 0, 4.85, 0.04, 0.09, 9.7, 0.1, "33383a")
        for y in (0.6, 3.6, 6.6):
            e.box(m, e.w / 2, y, 0.04, e.w, 0.1, 0.1, "33383a")


# --- Gymnasium 71 -------------------------------------------------------------


def gymnasium(m):
    p = m.p
    cream = "cfc3a9"
    m.base(p, 5, 2, True)
    m.facade(p, 5, 9.2, 1)
    arena = m.rect(-1, -11, 77, 63)
    mass(m, p.difference(arena), 9.2, 13.3, cream, "a7aaa7")
    m.facade(arena, 9.2, 17.2, 1, "shop") if m.lod else m.block(arena, 9.2, 14.2, cream)
    if not m.lod:
        for e in edges(arena):
            row(m, e, 14.35, 2.5, evenly(e.w, 3.9, 3.7), "strip")
        m.block(arena.buffer(-0.12, join_style=2), 14.2, 17.2, "8f9391")
    m.block(arena.buffer(0.7, join_style=2), 17.2, 18.1, "b7bcbb", "98a0a2")
    # Eight long roof lights run side by side; the tiles show no barrel here.
    for i in range(8):
        z = -29.6 + i * 5.3
        if m.lod:
            m.slab(-1, 18.4, z, 46, 0.6, 2.4, "cfcdbf")
            continue
        for s in (-1, 1):
            pt = m.axis.pt
            m.quad(
                pt(-24, 18.1, z + s * 1.5),
                pt(22, 18.1, z + s * 1.5),
                pt(22, 19.0, z),
                pt(-24, 19.0, z),
                "d5d3c6" if s < 0 else "a9aca3",
            )
            for x in (-24, 22):
                m.quad(pt(x, 18.1, z), pt(x, 18.1, z + s * 1.5), pt(x, 19, z), pt(x, 19, z), "8e918c")
    m.entry(14)


# --- 316 structures laboratory, 330 power plant -------------------------------


def structures(m):
    """Offices at the west, the ridged test hall, and a small store at the east."""
    pale, metal = "cfd0cb", "b4b9b8"
    office = m.rect(-27.6, 0.2, 29, 26.8)
    hall = m.rect(7.2, -3.7, 40.8, 28)
    front = m.rect(7.2, 13.9, 40.8, 7.2)
    store = m.rect(36.2, -9.6, 11.8, 16)
    link = m.rect(28.9, -9.6, 3, 7)
    top = 8.4
    mass(m, office, -9, top, pale, PALE, 0.7)
    lights(m, office, (-6.4, -2.7, 1.0, 4.7), 2.0, 3.4, 3.1, "strip", hall)
    # A light court sinks into the office roof.
    m.slab(-25.5, top + 0.1, 1.2, 15, 0.5, 6.6, "4b5457")
    plant(m, (-26, -5.6, 12, 1.4, 1.2, top), (-32, 8.6, 1.9, 1.9, 1.5, top), (-28.6, 8.6, 1.9, 1.9, 1.5, top))
    m.block(hall, -9, 10.2, metal)
    arched(m, hall.buffer(0.45, join_style=2), 10.2, 4.6, "a6a9a5", metal, sharp=True)
    m.block(front, -9, 5.2, pale, PALE)
    for e in edges(hall):
        for y in (1.2, 5.6, 9.2) if not m.lod else ():
            e.box(m, e.w / 2, y, 0.03, e.w, 0.1, 0.08, "8f9695")
        if e.w > 35:
            row(m, e, 7.4, 1.5, evenly(e.w, 5.1, 4.2), "strip")
            for i in range(9 if not m.lod else 0):
                e.box(m, 0.4 + i * 5, 4.4, 0.08, 0.34, 11.6, 0.2, "9aa09f")
        elif e.s * m.axis.c - e.c * m.axis.s < 0:
            # Crane door in the gable facing the store.
            e.box(m, e.w * 0.55, 9.0, 0.05, 6.4, 1.4, 0.12, "6b7677")
    south = max(edges(front), key=lambda e: e.w * (e.c * m.axis.c + e.s * m.axis.s))
    south.box(m, 9, 1.3, 0.06, 5.2, 4.6, 0.14, "77817f")
    for k in range(11 if not m.lod else 0):
        bar(m, south, 9, -0.7 + k * 0.4, 0.16, 5.1, 0.04, 0.05, "5d6664")
    row(m, south, 1.2, 1.7, [(u, 2.6) for u in (15.5, 19.5, 23.5, 27.5)], "strip")
    m.block(store, -9, 9.6, metal, PALE)
    m.block(link, -9, 8, pale, PALE)
    vent(m, max(edges(store), key=lambda e: e.w), 8, 8.4, 2.6, 0.8)
    if not m.lod:
        lettering(m, south, "316", south.w - 4.5, 4.3, 0.12, 0.9, "4a5660")
    m.entry(3.6)


def powerhouse(m):
    """330: a plant building. Two parallel ranges with ducts in the trough between them."""
    wall, dark = "c4c5bf", "6b7473"
    east = m.rect(-4.2, -6.9, 55.2, 17.4)
    trough = m.rect(0, 4.9, 63.6, 6.4)
    west = m.rect(0, 11.85, 63.6, 7.5)
    mass(m, east, -8, 11.2, wall, PALE, 0.5)
    mass(m, west, -8, 9.4, wall, "c6c8c3", 0.5)
    m.block(trough, -8, 6.6, "a9aca8", "777d7d")
    for z in (3.6, 5.6):
        m.slab(-2, 7.4, z, 44, 1.0, 1.0, "b9bdba")
    for i in range(5 if not m.lod else 0):
        m.slab(-22 + i * 9.5, 12.0, -11.6, 2.5, 1.6, 2.2, "d5d7d3")
        m.slab(-22 + i * 9.5, 12.85, -11.6, 1.7, 0.12, 1.5, "3b4041")
    m.slab(-4, 11.6, -5.2, 50, 0.3, 0.5, "9da2a0")
    for x in (24, 27.6) if not m.lod else ():
        stack = geo.Point(m.axis.xy(x, 11.8)).buffer(0.8, quad_segs=2 if m.lod else 3)
        m.block(stack, 9.4, 14.6, "b7bbb8", "33383a")
    for e in edges(m.p.simplify(0.1)):
        if e.w < 7 or m.lod:
            continue
        for y in (3.9, 7.6) if not m.lod else ():
            e.box(m, e.w / 2, y, 0.03, e.w, 0.14, 0.08, "a3a6a0")
        n = max(1, round(e.w / 7.8))
        for i in range(n):
            u = (i + 0.5) * e.w / n
            near = geo.Point(e.xy(u)).distance(geo.Point(m.door))
            # Louvres high up, roller doors at the yard, hardly a window.
            e.box(m, u, 7.1, 0.03, 3.6, 1.7, 0.1, dark)
            for k in range(6 if not m.lod else 0):
                bar(m, e, u, 6.4 + k * 0.28, 0.1, 3.5, 0.08, 0.08, "aeb3ae")
            yard = e.c * m.axis.c + e.s * m.axis.s > 0.7
            if yard and i % 3 == 1 and near > 6:
                e.box(m, u, 2.0, 0.05, 4.2, 4.0, 0.14, "8b918c")
                for k in range(10 if not m.lod else 0):
                    bar(m, e, u, 0.3 + k * 0.39, 0.15, 4.1, 0.04, 0.05, "6d716e")
            elif yard and near > 5:
                row(m, e, 1.5, 1.1, [(u, 2.4)], "strip")
    m.entry(3.2)


# --- Natural sciences wings behind the long spine ------------------------------


def science_wing(m):
    """500 and its twin: one facade for all wings, stepping down to the stream at the west."""
    wall = "b98b70"
    top, storey = 22.3, 3.69
    body = m.p.intersection(m.rect(20, 0, 90, 60))
    steps = [
        (m.p.intersection(m.rect(-27.2, 0, 4.4, 60)), top - storey),
        (m.p.intersection(m.rect(-34.4, 0, 10, 60)), top - 2 * storey),
    ]
    mass(m, body, -8, top, wall, "b3b2a8", 0.5, "c9c2b6")
    for p, h in steps:
        mass(m, p, -8, h, wall, "8d8377", 0.4, "c9c2b6")
    for i in range(7 if not m.lod else 0):
        # Leaning blades shade the two west terraces.
        z = -11 + i * 3.6
        m.span((-32.2, top - 2 * storey + 0.3, z), (-25.2, top - 0.3, z), 0.22, 0.7, "c9c6bc")
    for x, w in ((-15.2, 13), (12.5, 34)):
        for z in (-8.2, 8.2):
            m.slab(x, top + 0.75, z, w, 1.5, 7.2, "c5c0b4")
    m.slab(-15.2, top + 0.2, 0, 13, 0.3, 8.6, "5f7568")
    plant(m, (6, 0, 8, 5, 2.2, top), (20, 0, 7, 4, 1.4, top))
    for e in edges(m.p.simplify(0.1)):
        if e.w < 8:
            continue
        n = max(1, round(e.w / 6.75))
        w = e.w / n
        for i in range(n):
            u = (i + 0.5) * w
            x, _ = e.xy(u, -0.5)
            local_x = (x - m.axis.x) * m.axis.c + (e.xy(u, -0.5)[1] - m.axis.z) * m.axis.s
            limit = top - 2 * storey if local_x < -29.4 else top - storey if local_x < -25 else top
            for k in range(-1, 6):
                y = 0.15 + storey * k
                if y + storey > limit + 0.1 or (m.lod and k % 2):
                    continue
                if m.lod:
                    if i == 0 and limit == top or i == 1:
                        face(m, e, u, e.w - 0.6, y + 1.15, y + 2.95, 0.06, "676f71")
                        break
                    continue
                m.instance("science", lambda: panel("502", "normal"), e, u, y, 0.015, w, storey)
    m.entry(5)


# --- Samsung laboratory in the research park ------------------------------------


def samsung(m):
    """Two blocks joined by a low terrace, each closed at the west by a leaning lattice."""
    silver, dark, orange = "d0d2cf", "3f5a66", "c07a45"
    north = m.p.intersection(m.rect(5.4, 50, 60, 33))
    link = m.p.intersection(m.rect(-10.6, 22, 60, 24))
    south = m.p.intersection(m.rect(-10.6, -26, 60, 72))
    blocks = ((north, 15.6, "d9d7cf"), (south, 8.2, "6f7675"))
    for p, h, roof in blocks:
        m.block(p, -9, h, dark, roof)
        ring = p.buffer(0.5, join_style=2).difference(p.buffer(-0.9, join_style=2))
        m.block(ring, h - 0.2, h + 0.7, "e2e2dc", underside=not m.lod)
        for e in edges(p.simplify(0.1)):
            if e.w < 5:
                continue
            y = -7.4
            while y < h - 1:
                # White slab edges and long glazing down to the falling ground.
                if not (m.lod and y < -5.5):
                    e.box(m, e.w / 2, y, 0.12, e.w, 0.8, 0.34, silver)
                y += 7.5 if m.lod else 3.75
            for i in range(round(e.w / 3.1) + 1 if not m.lod else 0):
                u = i * e.w / round(e.w / 3.1)
                bar(m, e, u, (h - 7.4) / 2, 0.08, 0.1, h + 7.4, 0.14, "9ba3a5")
    mass(m, link, -9, 0.6, silver, "b9ae9c", 0.9, "c9c4b7")
    oval = geo.Point(m.axis.xy(-6, 27.5)).buffer(6.4, quad_segs=3 if m.lod else 6)
    m.block(oval.intersection(m.p), 0.6, 1.7, "e2e2dc", "6f9f7c", underside=not m.lod)
    if not m.lod:
        lights(m, link, (-6.6, -2.9), 2.2, 3.4, 3.1, "strip", geo.union_all([north, south]))
    # Ribbed dark roof with two pale walkways; machine courts on the tall block.
    for i in range(12 if not m.lod else 0):
        m.slab(-10.8, 8.35, -56 + i * 5.2, 31, 0.3, 0.3, "5a6061")
    for z in (-42, -14) if not m.lod else ():
        m.slab(-10.8, 8.45, z, 31, 0.3, 1.6, "bfc2bf")
    m.slab(5.4, 15.8, 50, 30, 0.4, 19, "a39a88")
    plant(m, (18, 50, 5.4, 24, 2.6, 15.6), (-6, 50, 4, 14, 1.6, 15.6), (4, 45, 9, 4, 2.2, 15.6), col="e4e5e1")
    # The lattices lean out from the roof edge towards the lower road.
    for x0, x1, z0, h, foot in ((-28, 6.6, -65.6, 8.2, -7), (-17.6, 28.6, 33.8, 15.6, 1.4)):
        n = 9
        out = 0.2 if foot < 0 else 6.5
        inner, outer = (z0 + 9, z0 + out) if foot < 0 else (z0 + 0.4, z0 - out)
        for i in range(n + 1 if not m.lod else 0):
            x = x0 + (x1 - x0) * i / n
            m.span((x, h + 0.9, inner), (x, foot, outer), 0.2, 0.24, "cfd2cf")
        for k in range(6 if not m.lod else 0):
            t = k / 5
            y, z = h + 0.9 + (foot - h - 0.9) * t, inner + (outer - inner) * t
            m.span((x0, y, z), (x1, y, z), 0.16, 0.2, orange if k in (1, 2) else "cfd2cf")
    m.entry(5)


# --- Houses, nurseries and small institutes ---------------------------------------


def residence(m):
    """121: low flat-roofed volumes in a garden, not one long hall."""
    cream, deck = "cdbfa6", "8f7f6d"
    parts = [
        (m.rect(-13.6, -4.6, 13.2, 7.8), 9.4),
        (m.rect(-1, -4.4, 11.4, 7.4), 7.4),
        (m.rect(-10.8, 4, 15.6, 8.2), 7.8),
        (m.rect(3.4, 3, 12, 7), 5.6),
        (m.rect(16, 2.4, 13.4, 8.4), 3.6),
    ]
    every = geo.union_all([p for p, _ in parts])
    for i, (p, h) in enumerate(parts):
        mass(m, p, -8, h, cream if i % 2 == 0 else "b98d73", deck, 0.55, "ded5c3")
        others = geo.union_all([q for j, (q, _) in enumerate(parts) if j != i])
        lights(
            m,
            p,
            [y for y in (-1.6, 1.3, 5.1 if h < 9 else 6.2) if y < h - 1.8],
            1.5,
            3.9,
            2.3,
            "brown",
            others,
            5,
        )
    # Garden wall with a timber gate towards the street.
    yard = m.p.buffer(-0.2, join_style=2)
    wall = yard.difference(yard.buffer(-0.3, join_style=2)).difference(m.rect(23.4, 5, 3, 5.4))
    m.block(wall.difference(every), -8, 1.7 if not m.lod else 1.5, "a99a86")
    m.p = max(
        getattr(every.buffer(0.4, join_style=2), "geoms", [every.buffer(0.4, join_style=2)]),
        key=lambda p: p.area,
    )
    gate = local(m, 23.5, 5, "x", 1)
    gate.box(m, 0, 2.55, 0, 6, 0.3, 1.3, deck)
    for u in (-2.6, 2.6):
        gate.box(m, u, 1.1, 0, 0.5, 3, 0.5, cream)
    m.entry(2.4)


def nursery(m):
    """941 and 941-1: two bright low storeys round a court. Walls and play yard are estimates."""
    old = m.n == "941"
    wall = "d9c7a2" if old else "d8d2c2"
    h = 6.9
    if old:
        north = m.p.intersection(m.rect(-14, 0, 30, 60))
        south = m.p.difference(north.buffer(0.01))
        for p, y in ((north, h), (south, h - 2.6)):
            m.block(p, -9, y, wall)
            m.block(p.buffer(0.5, join_style=2, mitre_limit=1.6), y, y + 0.35, "7d5f4c", "8a6d5a")
        lights(m, north, (1.0, 4.3), 1.6, 3.6, 2.3, "white", south)
        lights(m, south, (1.0,), 1.9, 3.6, 2.6, "white", north)
        yard = [m.axis.xy(18, 5.2)]
    else:
        mass(m, m.p, -9, h, wall, "aeb4b3", 0.5, "e6e2d8")
        lights(m, m.p, (1.0, 4.3), 1.6, 3.6, 2.3, "white")
        yard = [m.axis.xy(4, 1)]
    hues = ("d9a441", "c8664a", "6f9f6a", "d9a441")
    for e in edges(m.p.simplify(0.1)):
        if e.w < 9 or m.lod:
            continue
        for i in range(int(e.w / 3.6) - 1):
            e.box(m, 3.4 + i * 3.6, 0.55, 0.04, 0.8, 3.0, 0.1, hues[i % 4])
    if not old and not m.lod:
        # Court enclosed by the plan: sail, climbing frame and a low fence.
        x, z = yard[0]
        f = Wall(x, z, m.axis.c, m.axis.s)
        for u, d in ((-3, -3), (3, -3), (3, 3), (-3, 3)):
            f.box(m, u, 1.6, d, 0.14, 3.4, 0.14, "e6e2d8")
        m.quad(
            f.pt(-3.4, 3.3, -3.4), f.pt(3.4, 2.7, -3.4), f.pt(3.4, 3.3, 3.4), f.pt(-3.4, 2.7, 3.4), "d9a441"
        )
        f.box(m, 7, 0.9, 0, 1.6, 0.16, 1.6, "c8664a")
        m.beam(f.pt(7.8, 1.0, 0), f.pt(10.6, 0.1, 0), 0.7, 0.1, "6f9f6a")
        for u, d in ((6.3, -0.7), (7.7, -0.7), (6.3, 0.7), (7.7, 0.7)):
            f.box(m, u, 1.1, d, 0.12, 2.3, 0.12, "e6e2d8")
    m.entry(3)


def institute150(m):
    """Emeritus building: dark metal roofs in steps, white cores between, a round stair."""
    wall = "cfcabd"
    parts = [
        (m.rect(-18, 0, 18.2, 21.2), 12.6),
        (m.rect(-0.4, 0, 17, 21.2), 14.6),
        (m.p.intersection(m.rect(18, 4.7, 19.8, 11.8)), 10.6),
    ]
    for i, (p, h) in enumerate(parts):
        m.block(p, -9, h, wall)
        arched(m, p.buffer(0.4, join_style=2), h, 1.7, "73797a", wall, sharp=True)
        others = geo.union_all([q for j, (q, _) in enumerate(parts) if j != i])
        lights(m, p, [1.1 + 3.6 * k for k in range(-1, 4) if 3.6 * k + 3 < h], 1.6, 3.2, 1.7, "blind", others)
    for x, h in ((-8.9, 15.6), (8.1, 16.2)):
        m.slab(x, h / 2, 2, 1.3, h, 17, "e2e2dc")
    drum = geo.Point(m.axis.xy(2.4, 9.8)).buffer(3.1, quad_segs=3 if m.lod else 6)
    m.block(drum, -9, 15.2, "5d7f88", PALE)
    for y in (3.6, 7.2, 10.8, 14.9) if not m.lod else ():
        m.block(drum.buffer(0.1), y - 0.2, y + 0.2, "e2e2dc")
    m.entry(4)


def lotte(m):
    """152-1: white roof round a long glass barrel."""
    top = 22.4
    mass(m, m.p, -8, top, "cfc9bb", PALE, 0.6, "e2e2dc")
    lights(m, m.p, [1.0 + 3.7 * k for k in range(6)], 1.9, 3.7, 2.9, "stone", least=5, level=True)
    glassy = m.rect(-3.4, -2.2, 26, 8.6)
    m.block(glassy, top, top + 1, "e2e2dc", underside=False)
    arched(m, glassy, top + 1, 3.0, "4f8189", "5d8d94")
    for i in range(7 if not m.lod else 0):
        x = -16.2 + i * 4.27
        m.slab(x, top + 2.55, -2.2, 0.18, 3.1, 0.18, "e2e2dc")
    plant(m, (18.6, 8.2, 7, 3.4, 2.4, top), (-14, -10.6, 10, 2.8, 1.6, top))
    m.entry(5)


def woojung(m):
    """153: the tiles show three columns of small square openings down each cream wall."""
    top = 18.6
    mass(m, m.p, -8, top, "d3ccba", "b9b4a6", 0.6, "dcd6c7")
    lights(m, m.p, [1.0 + 3.5 * k for k in range(-1, 5)], 1.45, 2.7, 1.3, "deep")
    high = m.p.intersection(m.rect(-18, 0, 24, 30)).buffer(-3.4, join_style=2)
    m.block(high, top, top + 2.8, "c9c2b1", "8e8a80")
    plant(m, *((-18 + 3.2 * i, 0, 1.3, 9, 1.3, top + 2.8) for i in range(4)))
    for x, z in ((8, -2), (14, 2)):
        m.slab(x, top + 0.1, z, 4.4, 0.4, 5, "5c5f58")
    m.entry(5)


def precision(m):
    """313: two pale roofs, one lower, crowded with machinery."""
    low = m.p.intersection(m.rect(-19, -4, 17, 40))
    high = m.p.difference(low)
    tops = ((low, 11.6), (high, 15.2))
    for p, h in tops:
        mass(m, p, -8, h, "c9cac5", PALE, 0.6)
    lights(m, high, [1.0 + 3.7 * k for k in range(4)], 1.8, 3.6, 3.3, "strip", low)
    lights(m, low, [1.0 + 3.7 * k for k in range(3)], 1.8, 3.6, 3.3, "strip", high)
    m.slab(12, 15.4, 2, 11, 0.6, 9, "555c5c")
    plant(
        m,
        (-19, -5, 6.4, 2, 1.8, 11.6),
        (0, -8, 5.4, 3.2, 2.2, 15.2),
        (12, -9.4, 6, 2.4, 1.6, 15.2),
        (22, -8, 3, 3, 2, 15.2),
        (-3, 3, 3.6, 6, 2.6, 15.2),
        (22, 8, 3, 4, 1.4, 15.2),
    )
    m.entry(4)


def motors(m):
    """314: planted roofs step down along the bank."""
    parts = [
        (m.p.intersection(m.rect(-30, 0, 21, 60)), 11.2),
        (m.p.intersection(m.rect(-2.6, 0, 33.8, 60)), 14.9),
        (m.p.intersection(m.rect(27.4, 0, 26.2, 60)), 11.2),
    ]
    for i, (p, h) in enumerate(parts):
        mass(m, p, -8, h, "bfc2bf", "84795a" if i != 1 else "7f8f63", 0.8, "d9dad6")
        others = geo.union_all([q for j, (q, _) in enumerate(parts) if j != i and parts[j][1] >= h])
        lights(m, p, [1.0 + 3.7 * k for k in range(-1, 4) if 3.7 * k + 3 < h], 2.1, 3.4, 3.1, "strip", others)
    m.slab(2, 16.3, -5, 8, 2.6, 6, "c9cac5")
    plant(m, (-33, 4, 5, 4, 1.4, 11.2), (27, 4, 4, 5, 1.6, 11.2))
    m.entry(4)


def vaccine_annex(m):
    """IVI annex: a pale roof, a machine court down one side and a lower glazed end."""
    end = m.p.intersection(m.rect(-19.6, 0, 7, 40))
    body = m.p.difference(end)
    top = 14.9
    mass(m, body, -8, top, "d3d3cd", PALE, 0.6)
    mass(m, end, -8, 7.6, "5b7c86", "9aa5a5", 0.5, "d3d3cd")
    lights(m, body, [1.1 + 3.7 * k for k in range(4)], 1.75, 3.4, 1.6, "stone", end)
    lights(m, body.intersection(end.buffer(3)), (8.5, 12.2), 1.75, 3.4, 1.6, "stone", body)
    m.slab(3, top + 0.15, 7.4, 22, 0.6, 4.4, "565c5c")
    plant(m, *((-4 + 4.4 * i, 7.4, 2.6, 2.4, 1.6, top) for i in range(5)))
    m.entry(4)


def hut(m):
    """Small boxes among the 919 courts: glazed stair heads, or vent shafts if tiny."""
    big = m.b["id"] in ("ov-803772d1", "ov-23e9885b")
    if big:
        m.block(m.p, -7, 0.3, "a9a79f")
        m.block(m.p.buffer(-0.25, join_style=2), 0.3, 2.9, "4c7a70", underside=False)
        m.block(m.p.buffer(0.02, join_style=2), 2.9, 3.2, "dfe2dc", "6f9f8c")
        for e in edges(m.p):
            for i in range(5 if not m.lod else 0):
                e.box(m, i * e.w / 4, 1.6, -0.2, 0.12, 2.6, 0.12, "dfe2dc")
        if m.b["id"] == "ov-23e9885b":
            # The footway runs along the west side, so the door opens on the court.
            anchor, m.door = m.door, (4.2, 0)
            m.entry(2.2)
            m.door = anchor
        else:
            m.entry(2.2)
        return
    m.block(m.p, -7, 1.5, "b1aea4", "8f9290")
    for e in edges(m.p):
        if e.w > 2.5:
            vent(m, e, e.w / 2, 0.95, e.w * 0.7, 0.6)


# --- Roofs over halls that keep their walls ------------------------------------------


def shelf(m, p, y, roof, edge="d9dad6", rim=0.5):
    """Lay a roof colour and a kerb over an existing flat top."""
    m.cap(p.buffer(-0.3, join_style=2), y + 0.05, roof)
    if rim and not m.lod:
        m.block(p.difference(p.buffer(-0.35, join_style=2)), y, y + rim, edge, underside=False)


def crown(m):
    """Roof divisions read from the tiles, added after the walls are up."""
    n = m.n
    if n == "66":
        bridge66(m)
    elif n == "942":
        shelf(m, m.p, 23.6, MINT)
        plant(m, (-22, 6, 6, 5, 2.4, 23.6), (4, -8, 9, 4, 1.8, 23.6))
    elif n == "945":
        for z, d, y in ((-7.9, 19.4, 28.3), (11.4, 12, 28.0)):
            m.slab(0, (27.8 + y) / 2, z, 35.4, y - 27.8, d, "857870")
            m.cap(m.rect(0, z, 34.4, d - 1), y + 0.04, MINT)
        m.slab(0, 27.84, 3.6, 35, 0.1, 3.4, "4b4a48")
        plant(m, (-6, -8, 12, 4, 1.7, 28.3), (9, 11, 5, 5, 1.5, 28.0))
    elif n in ("900", "901", "902", "903", "904", "905", "906"):
        h = (4.28 if n in ("901", "904", "906") else 3.55) + (m.count - 1) * 3.14
        shelf(m, m.p, h, PALE, "d9c3a6", 0.7)
        for x, z, w, d in {
            "904": ((0, -19, 6, 5), (20.6, 6, 5, 7)),
            "905": ((-24, 0, 5, 7), (18, -8, 7, 5), (-6, -14, 5, 5)),
            "906": ((-10, -10, 8, 5), (18, -10, 8, 5), (-25, 6, 5, 7)),
        }.get(n, ((-3, -1, 6.4, 5), (5, 3, 4, 4))):
            m.slab(x, h + 1.45, z, w, 2.9, d, "c9a988" if not m.lod else "d3bfa4")
            if not m.lod:
                m.slab(x, h + 2.98, z, w + 0.4, 0.16, d + 0.4, "e6e4dc")
    elif n == "920":
        top = 8.17
        shelf(m, m.p, top, PALE, "684438")
        for x, z, w, d in ((-9.9, -8.6, 13, 13.4), (9.3, 6.2, 12, 16)):
            if not m.lod:
                m.slab(x, top + 0.2, z, w, 0.4, d, "5a4a42")
            hipped(m, x, z, w + 0.6, d + 0.6, top + 0.4, 2.5, "6d706f")
        m.slab(9.4, top + 1.1, -12.6, 11, 2.2, 8, "dcdbd4")
        # Back walls: small lights and service doors, all estimated.
        for e in edges(m.p):
            back = e.s < -0.4 or e.c < -0.5
            if e.w < 5 or not back:
                continue
            row(m, e, 5.1, 1.1, evenly(e.w, 3.6, 1.2), "brown")
            row(m, e, 1.5, 1.1, evenly(e.w, 3.6, 1.2)[1:], "brown")
        east = max((e for e in edges(m.p) if e.s < -0.8), key=lambda e: e.w)
        if not m.lod:
            steel_door(m, east, east.w * 0.3, -0.7, 1.8, 2.3)
    elif n == "220":
        h = (4.6 if m.paths else 3.8) + 3.6 * (m.count - 1) + 0.24
        wall = "cfcabd"
        for x, z, w, d, rise, roof in (
            (-24, -25.2, 41, 21.4, 0.5, MINT),
            (32, -49.5, 24, 19, 3.6, "a9aca8"),
            (32, -28, 24, 20, 0.5, MINT),
            (8.6, -20, 21, 38, 1.2, MINT),
            (8.6, 18, 21, 36, 4.2, "7f8686"),
            (22, 49.5, 42, 17, 0.5, MINT),
            (32, 12.6, 21, 17, 2.4, "a9aca8"),
        ):
            if m.lod and rise < 1:
                continue
            p = m.p.intersection(m.rect(x, z, w, d)).buffer(-0.5, join_style=2)
            m.block(p, h, h + rise, wall, roof, underside=False)
            if rise > 3:
                lights(m, p, (h + 1,), 1.6, 3.4, 3.0, "strip", least=12)
        plant(m, *((-34 + 5 * i, -25, 2.6, 8, 1.5, h + 0.5) for i in range(4)), (30, 49, 9, 4, 1.8, h + 0.5))
    elif n == "85":
        h = 21.0
        m.cap(m.p.buffer(-0.5, join_style=2), h + 0.06, TEAL)
        for x, z, w, d, rise in ((-12, 27.6, 15, 14, 3.2), (14, -20, 26, 9, 2.2), (-3, 5, 9, 18, 1.4)):
            p = m.p.intersection(m.rect(x, z, w, d))
            m.block(p, h, h + rise, "d1c6b0", TEAL if rise < 3 else PALE, underside=False)
    elif m.b["id"] == "329398248":
        m.cap(m.p.buffer(-0.6, join_style=2), 26.25, "d3d1c8")


# --- 311 north wing ---------------------------------------------------------------------


def north311(m):
    """The aerial shows a pale wing across the north end, set lower and farther west."""
    stone = "d3d4cf"
    wing = world(m, (-56.5, 1190), (-15.5, 1190), (-15.5, 1204.9), (-31, 1204.9), (-31, 1209), (-56.5, 1209))
    wing = wing.difference(m.p.buffer(0.02))
    head = wing.intersection(world(m, (-28, 1188), (-10, 1188), (-10, 1206), (-28, 1206)))
    rest = wing.difference(head)
    mass(m, rest, -8, 9.6, stone, PALE, 0.7)
    mass(m, head, -8, 11.4, stone, PALE, 0.7)
    lights(m, rest, (5.6,), 1.8, 3.4, 2.2, "ventlight", geo.union_all([m.p, head]))
    lights(m, head, (-1.6, 2.2, 6.0), 1.8, 3.4, 2.2, "ventlight", geo.union_all([m.p, rest]))
    if not m.lod:
        m.box(-54 - m.x, 10.5, 1198 - m.z, 3, 1.8, 5, "b9bdba")
    for x, z in ((-49, 1197), (-42, 1197), (-37, 1201)) if not m.lod else ():
        m.box(x - m.x, 10.4, z - m.z, 3.4, 1.6, 2.2, "b9bdba")
    f = frontage(m, -50, 1209, 5, wing)
    steel_door(m, f, 0, 4.6, 1.9, 2.3)


MODELS = {
    "71": gymnasium,
    "121": residence,
    "125-1": convention,
    "125-2": guesthouse,
    "150": institute150,
    "152-1": lotte,
    "153": woojung,
    "313": precision,
    "314": motors,
    "316": structures,
    "330": powerhouse,
    "500": science_wing,
    "941": nursery,
    "941-1": nursery,
    "436516328": cadets,
    "179742153": science_wing,
    "439707874": vaccine_annex,
    "700872151": samsung,
    "ov-33757d9b": exhibition,
    "ov-437b0f96": annex_science,
    "ov-37d903c2": roadside_shed,
    "ov-208331a7": roadside_shed,
    **dict.fromkeys((f"122-{i}" for i in range(1, 8)), faculty),
    # Blocks D, E and H of the same flats carry no number in the survey.
    **dict.fromkeys(("439707887", "439707888", "439707891"), faculty),
    **dict.fromkeys(
        ("ov-3e67f41c", "ov-72273dcb", "ov-89cc5b4c", "ov-803772d1", "ov-302859f9", "ov-23e9885b"), hut
    ),
}

# Names the survey leaves blank, so that the search finds them.
NAMES = {"ov-33757d9b": "서울시 과학전시관", "ov-437b0f96": "서울시 과학전시관 별관"}


def fit(m):
    make = MODELS.get(m.n) or MODELS.get(m.b["id"])
    if make:
        make(m)
    return bool(make)
