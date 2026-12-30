"""Administration hall, student union and main library around the central lawn.

Masses of 60 and 63 follow a 2015 distant view of the campus from the west.
Their ground floors and the sides away from that view are estimates.
"""

from itertools import pairwise
from math import cos, pi, sin

import shapely as geo
from detail import glazing
from elevations import face
from mesh import Mesh, Wall, edges
from punched import evenly, row

CONCRETE = "bcb29d"
SHADE = "9d947f"
BRICK = "7d5144"
PLASTER = "d9d5c8"


def office_bay():
    """Window bay between two thin fins: x -.5 to .5, one clear storey high."""
    m, e = Mesh(), Wall(0, 0, 1, 0)
    face(m, e, -0.5, 0.5, 0.3, 1, 0, "46585c", (0.8, 1, 0.8, 0.5))
    face(m, e, -0.5, 0.5, 0, 0.3, 0.28, "b1a792", (0.95, 0.95, 1, 1))
    m.quad((-0.5, 0.3, 0), (-0.5, 0.3, 0.32), (0.5, 0.3, 0.32), (0.5, 0.3, 0), "c6bda9")
    for x in (-0.03, 0.24):
        face(m, e, x - 0.012, x + 0.012, 0.3, 1, 0.05, "2f3533")
    face(m, e, -0.44, 0.44, 0.8, 0.83, 0.05, "2f3533")
    face(m, e, -0.555, -0.445, 0, 1, 1.12, CONCRETE, (0.92, 0.96, 0.84, 0.8))
    for x, t in ((-0.555, 0), (-0.445, 1)):
        a, b = ((x, 0, 0), (x, 0, 1.12)), ((x, 1, 1.12), (x, 1, 0))
        m.quad(*(a + b if t else a[::-1] + b[::-1]), SHADE)
    return m


def drips(m, e, l, r, top, drop, tint, dark=0.6):
    """Rain marks start under the coping and fade within `drop` metres."""
    if m.lod:
        return
    face(m, e, l, r, top - drop, top, 0.012, tint, (1, 1, dark, dark + 0.05))


def cooler(m, x, z, y, r, col):
    """Low dome over a cooling tower."""
    n = 6 if m.lod else 14
    ring = [(r, 0), (r * 0.97, 0.45), (r * 0.62, 1.6), (r * 0.3, 2.1)]
    pt = m.axis.pt
    for (a, h), (b, k) in pairwise(ring):
        for i in range(n):
            s, t = 2 * pi * i / n, 2 * pi * (i + 1) / n
            m.quad(
                pt(x + a * cos(t), y + h, z + a * sin(t)),
                pt(x + a * cos(s), y + h, z + a * sin(s)),
                pt(x + b * cos(s), y + k, z + b * sin(s)),
                pt(x + b * cos(t), y + k, z + b * sin(t)),
                col,
            )
    m.block(geo.Point(m.axis.xy(x, z)).buffer(r * 0.3, quad_segs=2), y + 2.1, y + 2.4, "8d8678")


def administration(m):
    p = m.p
    slab = p.buffer(0.1, join_style=2)
    glass = p.buffer(-1.25, join_style=2)
    m.base(p, 5.2, 2.6, True)
    # Storey bands run past the glass and wrap the corners.
    levels = (5.2, 9.1, 13.0)
    m.block(glass, 5.2, 17, "46585c", underside=False)
    for y in levels:
        m.block(slab, y, y + 0.95, CONCRETE, "a59c88")
    m.block(slab, 16.85, 19, CONCRETE, "b9bcb8")
    for e in edges(slab):
        drips(m, e, 0, e.w, 19, 1.3, CONCRETE, 0.62)
        for y in levels:
            drips(m, e, 0, e.w, y + 0.95, 0.5, CONCRETE, 0.74)
        if not m.lod:
            # Casting joints of the coping.
            for i in range(1, round(e.w / 8.6)):
                u = i * e.w / round(e.w / 8.6)
                face(m, e, u - 0.02, u + 0.02, 16.85, 19, 0.02, "857d6c")
    for e in edges(p.simplify(0.3)):
        inner = Wall(*e.xy(0, -1.25), e.c, e.s, e.w)
        if e.w > 30:
            # Corner bays stay open; thin fins fill the rest.
            n = round((e.w - 12) / 2.42)
            w = (e.w - 12) / n
            for y in levels:
                for u in (3.6, e.w - 3.6):
                    inner.box(m, u, y + 1.37, 0.3, 4.9, 0.85, 0.28, "b1a792")
                if m.lod:
                    continue
                for j in range(n):
                    m.instance("office", office_bay, inner, 6 + (j + 0.5) * w, y + 0.95, 0, w, 2.95)
                inner.box(m, 6 + n * w, y + 2.4, 0.56, 0.26, 2.95, 1.12, CONCRETE)
                for u in (1.25, 2.9, 4.5, e.w - 4.5, e.w - 2.9, e.w - 1.25):
                    inner.box(m, u, y + 2.8, 0.05, 0.08, 2.1, 0.1, "2f3533")
            continue
        # End wall: brick field with slits, corner windows running round it.
        near = (
            e.xy(0)[0] * -m.axis.s + e.xy(0)[1] * m.axis.c
            > e.xy(e.w)[0] * -m.axis.s + e.xy(e.w)[1] * m.axis.c
        )
        l, r = (6.4, 16.9) if near else (e.w - 16.9, e.w - 6.4)
        poly = geo.Polygon([e.xy(l, -2.8), e.xy(r, -2.8), e.xy(r, -0.22), e.xy(l, -0.22)])
        m.block(poly.difference(m.cut), -8, 16.9, BRICK)
        skin = Wall(*e.xy(0, -0.22), e.c, e.s, e.w)
        slit = l + 3.2 if near else r - 3.2
        for y in (0.4, *levels):
            if not m.lod:
                row(m, skin, y + 1.35, 1.95, [(slit, 0.72)], "slit")
            elif y > 1:
                face(m, skin, slit - 0.36, slit + 0.36, y + 1.35, y + 3.3, 0.03, "3b4a4e")
        for y in levels:
            for a, b in ((1, l), (r, e.w - 1)):
                inner.box(m, (a + b) / 2, y + 1.37, 0.3, b - a, 0.85, 0.28, "b1a792")
                if m.lod:
                    continue
                count = max(2, round((b - a) / 1.7))
                for j in range(count + 1):
                    u = a + 0.05 + (b - a - 0.1) * j / count
                    inner.box(m, u, y + 2.8, 0.05, 0.08, 2.1, 0.1, "2f3533")
    roof(m)
    # Two glazed doorways under thin dark canopies, clear of the storey above.
    for u in (-5.48, 14.1):
        m.slab(u, 1.99, 8.89, 5.31, 4.19, 0.46, "485f68")
        for x in (-2.55, -1.29, 0, 1.29, 2.55):
            m.slab(u + x, 1.94, 9.16, 0.1, 4.04, 0.13, "a8adaa")
        for y in (0.21, 3.22):
            m.slab(u, y, 9.16, 5.35, 0.1, 0.13, "dcdad2")
        glazing(m, Wall(*m.axis.xy(u, 9.13), m.axis.c, m.axis.s), 5.1, 0, 0)
        m.slab(u, 3.48, 10.9, 6.4, 0.22, 3.6, "4a4c4a")
        for x in (-2.95, 2.95):
            m.slab(u + x, 1.2, 12.45, 0.16, 4.5, 0.16, "4a4c4a")
    for u in (-24, -21, -18):
        m.slab(u, 5.8, 14, 0.105, 13.8, 0.105, "b9bfbd")


def roof(m):
    """Plant court with four domed cooling towers, set back from the lawn side."""
    y = 19
    m.slab(-1.5, y + 1.85, -4, 15, 3.7, 6.6, "c0b69c")
    for x0, x1 in ((-15, -9), (6, 27)):
        x, w = (x0 + x1) / 2, x1 - x0
        for z in (-7.2, -0.8):
            m.slab(x, y + 3.3, z, w, 0.9, 0.45, "c0b69c")
        m.slab(x, y + 1.3, -4, w - 1, 2.6, 5, "4a4a45")
        n = max(1, round(w / 7))
        for i in range(n + 1):
            for z in (-7.2, -0.8):
                m.slab(x0 + i * w / n, y + 1.5, z, 0.5, 3, 0.5, "c0b69c")
        m.slab(x, y + 3.25, -4, w, 0.3, 6.2, "9f9682")
    for x in (-12, 9.8, 16.6, 23.4):
        cooler(m, x, -4, y + 3.75, 3.1, "d8cfb4")
    # Rows of condensers behind the coping.
    for x, w in ((-17.5, 10), (34, 9)):
        m.slab(x, y + 0.75, 3.4, w, 1.4, 1.3, "857a6d")
        if not m.lod:
            for i in range(int(w)):
                m.slab(x - w / 2 + 0.5 + i, y + 0.8, 4.08, 0.72, 0.85, 0.07, "4d4843")
    m.slab(1.5, y + 1.15, 5, 2.4, 2.3, 2.4, "5e5a53")


def union(m):
    """63: a tall white hall with a sloped skylight beside a low split block."""
    p = m.p
    t = Wall(-154.9 - m.x, 39.8 - m.z, -0.383, 0.924)

    def part(a, b, c, d):
        # u runs south along the west wall, v goes east into the building.
        return geo.Polygon([t.xy(u, -v) for u, v in ((a, c), (b, c), (b, d), (a, d))]).intersection(p)

    low, top, eave, crest = 4.6, 17, 20.9, 25.1
    hall = part(28.2, 70, 30.3, 110)
    north = part(-20, 15, -10, 70)
    middle = part(15, 28.2, 30, 70)
    terrace = p.difference(geo.union_all([hall, north, middle]).buffer(0.02, join_style=2))
    brown = "75594e"
    ground(m, p, low)
    m.block(terrace, low, low + 0.4, PLASTER, "a29d92")
    for part_ in (north, middle):
        m.block(part_, low, top - 0.75, PLASTER, brown)
        # Thick parapet round the brown roof.
        rim = part_.difference(part_.buffer(-0.65, join_style=2))
        m.block(rim, top - 0.75, top, "e0dccf")
    m.block(hall, low, eave, PLASTER, brown)
    skylight(m, t, hall, eave, crest, brown)
    for a, b, c, d, y in ((28.2, 36.2, 30.4, 38, 28.2), (28.2, 34, 38, 46, 30)):
        m.block(part(a, b, c, d).buffer(-0.01), eave - 0.1, y, "e2decf", brown)
    walls(m, north, middle, hall)
    if not m.lod:
        for poly, y in ((north, top), (middle, top), (hall, eave)):
            for e in edges(poly.simplify(0.05)):
                if e.w > 3 and geo.Point(e.xy(e.w / 2, 0.4)).distance(p) > 0.3:
                    drips(m, e, 0.02, e.w - 0.02, y, 1.6, PLASTER, 0.8)
        # Kitchen ducts on the low roof.
        q = t.pt(8, 0, -26)
        m.box(q[0], top + 0.9, q[2], 2.2, 1.9, 5, "a9aaa4", t.c, t.s)
        for v in (36, 39):
            q = t.pt(20, 0, -v)
            m.box(q[0], top + 0.6, q[2], 1, 1.8, 1.4, "b4b3aa", t.c, t.s)
    stair63(m)


def ground(m, p, h):
    """Shops face the plaza; the street sides are walls with grouped lights."""
    core = p.buffer(-1.1, join_style=2).difference(m.cut)
    m.cores.append(core)
    m.block(core, -8, h, "cfcabd")
    for e in edges(core.simplify(0.05)):
        if e.w < 4:
            continue
        x, _ = e.xy(e.w / 2, 2)
        plaza = (-e.s > 0.3 or e.c < -0.8) and x + m.x > -140
        if not plaza:
            row(m, e, 1.05, 2.2, evenly(e.w, 5.6, 1.55, 2, 0.12), "green")
            continue
        n = max(1, round(e.w / 5.2))
        w = e.w / n
        for j in range(n):
            u = (j + 0.5) * w
            face(m, e, u - w / 2 + 0.55, u + w / 2 - 0.55, 0.55, 3.55, 0.05, "4c6468")
            if m.lod:
                continue
            e.box(m, u, 0.28, 0.12, w - 1.1, 0.55, 0.24, "aca698")
            e.box(m, u, 3.62, 0.14, w - 0.9, 0.16, 0.28, "8e897c")
            for v in (-0.5, -0.17, 0.17, 0.5):
                e.box(m, u + v * (w - 1.1), 2.05, 0.09, 0.08, 3, 0.1, "d3d0c6")
            e.box(m, u, 2.75, 0.09, w - 1.1, 0.07, 0.1, "d3d0c6")
    for e in edges(p):
        if e.w < 6:
            continue
        n = max(1, round(e.w / 7))
        for j in range(n):
            u = (j + 0.5) * e.w / n
            if not m.cut.intersects(geo.Point(e.xy(u, -0.45)).buffer(0.45)):
                m.piers.append(e.xy(u, -0.45))
                e.box(m, u, (h - 7) / 2, -0.45, 0.7, h + 7, 0.7, PLASTER)


def skylight(m, t, hall, eave, crest, brown):
    """The hall roof falls to its south edge as one long glazed slope."""
    uv = [
        (
            (x - t.x) * t.c + (z - t.z) * t.s,
            (x - t.x) * t.s - (z - t.z) * t.c,
        )
        for x, z in hall.exterior.coords
    ]
    west, east = max(30.5, min(v for _, v in uv)), max(v for _, v in uv) - 0.1
    south = max(u for u, _ in uv) - 0.15
    ridge = south - 8.6
    pt = lambda u, y, v: t.pt(u, y, -v)
    box = geo.Polygon([t.xy(u, -v) for u, v in ((28.4, west), (ridge, west), (ridge, east), (28.4, east))])
    m.block(box, eave, crest, PLASTER, brown)
    for v, flip in ((west, False), (east, True)):
        a, b, c = pt(ridge, eave, v), pt(south, eave, v), pt(ridge, crest, v)
        m.quad(*((b, a, c, b) if flip else (a, b, c, a)), PLASTER)
    slope = lambda s, v, d=0: pt(ridge + (south - ridge) * s, crest + (eave - crest) * s + d, v)

    def strip(s0, s1, v0, v1, d, col):
        m.quad(slope(s0, v1, d), slope(s0, v0, d), slope(s1, v0, d), slope(s1, v1, d), col)

    strip(0, 1, west, east, 0, "8b8a82")
    # Weathered metal below, sunk lights with raised ribs above.
    strip(0.3, 0.86, west + 3, east - 3, 0.05, "3f4a4b")
    n = 5 if m.lod else 14
    span = (east - west - 6) / n
    for i in range(n + 1):
        v = west + 3 + i * span
        a, b = slope(0.27, v, 0.2), slope(0.89, v, 0.2)
        m.beam(a, b, 0.4, 0.34, "b5b3a8")
    if not m.lod:
        for s in (0.3, 0.86):
            m.beam(slope(s, west + 3, 0.2), slope(s, east - 3, 0.2), 0.3, 0.3, "b5b3a8")
        for s in (0.45, 0.6, 0.73):
            m.beam(slope(s, west + 3, 0.12), slope(s, east - 3, 0.12), 0.09, 0.1, "85877f")
    # Low kerb along the flat roof.
    m.beam(pt(ridge, crest + 0.15, west), pt(ridge, crest + 0.15, east), 0.4, 0.5, "dedacd")


def strip_window(m, e, u, y, w, h, lights):
    """Recessed ribbon with dark frames, sunk between plastered piers."""
    face(m, e, u - w / 2, u + w / 2, y, y + h, 0.03, "4b6b68", (0.85, 0.95, 0.75, 0.55))
    if m.lod:
        return
    for i in range(lights + 1):
        e.box(m, u - w / 2 + i * w / lights, y + h / 2, 0.07, 0.07, h, 0.1, "353d3b")
    e.box(m, u, y + h * 0.62, 0.07, w, 0.06, 0.1, "353d3b")
    # Surround stands proud, so the light sits in its own shadow.
    e.box(m, u, y - 0.1, 0.2, w + 0.3, 0.2, 0.4, "cbc6b8")
    e.box(m, u, y + h + 0.12, 0.24, w + 0.3, 0.24, 0.48, "e0dccf")


def walls(m, north, middle, hall):
    floors = (4.6, 8.7, 12.8)
    for poly in (north, middle, hall):
        for e in edges(poly.simplify(0.05)):
            mid = e.xy(e.w / 2, 0.6)
            if e.w < 4 or poly is not hall and hall.distance(geo.Point(mid)) < 0.2:
                continue
            if any(q is not poly and q.buffer(0.3).contains(geo.Point(mid)) for q in (north, middle, hall)):
                continue
            west = -e.s < -0.8
            south = e.c > 0.8
            stair = -e.s > 0.8 and poly is north
            if poly is not hall:
                if west and poly is north:
                    # Mostly blank, one ribbon near the north corner.
                    for y in floors[1:]:
                        strip_window(m, e, 4.4, y + 1.3, 5.2, 2, 4)
                    continue
                n = max(1, round(e.w / 6.6))
                w = e.w / n
                for y in floors:
                    for j in range(n):
                        u = (j + 0.5) * w
                        if (
                            stair
                            and y < 5
                            and geo.Point(e.xy(u)).distance(geo.Point(m.axis.xy(-17, -8.6))) < 8
                        ):
                            continue
                        strip_window(m, e, u, y + 1.25, w - 1.3, 2.15, 4)
                continue
            if west:
                # Two small lights high up, two deep balconies below.
                for u in (4.6, 8.1):
                    strip_window(m, e, u, 18.1, 2.4, 1.85, 2)
                for y in (13.7, 9.6):
                    for u in (3.6, 9.6):
                        face(m, e, u - 2.7, u + 2.7, y + 0.9, y + 3.2, 0.02, "3f4b49", (0.8, 0.8, 0.5, 0.5))
                        e.box(m, u, y + 0.45, 0.35, 5.6, 1, 0.7, "cfcabd")
                        if not m.lod:
                            e.box(m, u, y + 3.3, 0.35, 5.6, 0.16, 0.7, "cfcabd")
                            for v in (-2.7, 2.7):
                                e.box(m, u + v, y + 1.9, 0.35, 0.18, 2.9, 0.7, PLASTER)
                continue
            # Solid flanks: slim ribs and paired lights, estimated.
            n = max(1, round(e.w / 6.4))
            w = e.w / n
            for j in range(1, n):
                e.box(m, j * w, 12.75, 0.17, 0.55, 16.3, 0.34, "e0dccf")
            e.box(m, e.w / 2, 17.1, 0.1, e.w, 0.5, 0.2, "cbc6b8")
            for y in floors:
                for j in range(n):
                    if south and j % 3 == 1:
                        continue
                    strip_window(m, e, (j + 0.5) * w, y + 1.4, 2.5, 1.7, 2)


def stair63(m):
    m.slab(-18, 2.3, -6.55, 15, 4.6, 1.75, "8e5237")
    # Meet the landing at its outer edge rather than burying the last
    # three treads in the slab. Keep the plaza toe fixed.
    run = (16.38 - 9.33) / 26
    rise = 4.71 / 26
    white, silver = "dcdad2", "a8adaa"
    for j in range(26):
        m.slab(-17, (j + 1) * rise / 2, -16.38 + (j + 0.5) * run, 8.6, (j + 1) * rise, run, "c0bdb5")
    for u in (-21.4, -12.6):
        m.span((u, 1, -16.3), (u, 5.62, -9.33), 0.24, 0.22, white)
    m.slab(-17, 4.55, -8.23, 9.1, 0.32, 2.2, "d7d4ca")
    m.slab(-17, 6.3, -8.22, 7.9, 3.25, 0.9, "34515b")
    for u in (-20.8, -18.9, -17, -15.1, -13.2):
        m.slab(u, 6.3, -8.71, 0.14, 3.25, 0.14, white)
    m.slab(-17, 8.04, -9.3, 10, 0.36, 4, white)
    if not m.lod:
        for side in (-1, 1):
            m.slab(-17 + 4.09 * side, 6.27, -8.11, 0.27, 3.22, 1.19, "c9c2b5")
        m.slab(-17, 7.57, -8.74, 7.93, 0.5, 0.23, "465658")
        for u in (-21.19, -12.81):
            m.span((u, 0.76, -16.2), (u, 5.31, -9.46), 0.053, 0.053, silver)
            for j in range(0, 26, 5):
                m.slab(u, (j + 1) * rise + 0.39, -16.38 + (j + 0.5) * run, 0.067, 0.83, 0.067, silver)
        for j in range(26):
            m.slab(-17, (j + 1) * rise + 0.003, -16.34 + j * run, 8.54, 0.012, 0.048, "756e63")
    glazing(m, Wall(*m.axis.xy(-17, -8.69), -m.axis.c, -m.axis.s), 7.6, 4.71, 0)
    m.entry()
