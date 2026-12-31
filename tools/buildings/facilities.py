"""Photo-specific sections. Dimensions and hidden elevations are estimates in survey-box axes."""

from random import Random

import shapely as geo
from detail import lettering
from landmarks import GLASS, IVORY, ROOF, portal, stairs
from mesh import Wall, edges


def grandstand(m):
    # 149. The field is on +Z, below the uphill walk.
    # web-naver-04: under the stand runs a shaded passage behind a chest-high
    # tiled wall, with pairs of white steel doors to the store rooms.
    m.block(m.rect(0, -1.7, 24, 7.2), -12, -2.62, "bdb5a6")
    m.slab(0, -3.02, 2.95, 24, 0.95, 1.7, "a3a29b")
    for x in (-11.85, -4, 4, 11.85):
        m.slab(x, -4.8, 3.1, 0.3, 2.9, 1.4, "b5b2a8")
    for x, w in ((-10.6, 2.8), (-4, 5.6), (4, 5.6), (10.6, 2.8)):
        m.slab(x, -5.22, 3.68, w, 1.5, 0.2, "a3a29b")
    f = Wall(*m.axis.xy(0, 1.9), m.axis.c, m.axis.s)
    for u in (-9.05, -7.35, -0.85, 0.85, 7.35, 9.05):
        f.box(m, u, -4.88, 0.03, 1.02, 2.14, 0.08, "8d8c86")
        f.box(m, u, -4.89, 0.06, 0.9, 2.05, 0.08, "dfe1df")
        f.box(m, u, -3.62, 0.04, 1.02, 0.28, 0.08, "3a4447")
        if not m.lod:
            f.box(
                m, u + (0.34 if u in (-9.05, -0.85, 7.35) else -0.34), -4.93, 0.13, 0.05, 0.05, 0.1, "8c9091"
            )
            f.box(m, u + (1.1 if u in (-7.35, 0.85, 9.05) else -1.1), -3.62, 0.03, 0.62, 0.3, 0.06, "70787a")
    m.slab(0, -6.09, 5.8, 28, 0.31, 6.6, IVORY)
    for i in range(8):
        z = 3.42 - i * 1.08
        y = -2.38 + i * 0.455
        m.slab(0, (y - 2.67) / 2, z, 24, y + 2.67, 1.1, "ada99f")
        m.slab(0, y, z, 24, 0.12, 1.13, "dad7cc")
        for x in (-7.7, 0, 7.7):
            m.slab(x, y + 0.17, z - 0.17, 6.25, 0.29, 0.51, "768489")
        for x in (-3.85, 3.85):
            m.slab(x, y + 0.145, z - 0.27, 1.35, 0.28, 0.54, "c9c4b9")
    for s in (-1, 1):
        for i in range(40):
            y = -6 + (i + 1) * 0.17
            m.slab(13.06 * s, (y - 8) / 2, 5.5 - 0.287 * i, 2.02, y + 8, 0.31, "c6c1b7")
        m.span((14 * s, -5, 5.6), (14 * s, 1.8, -5.7), 0.08, 0.09, GLASS)

    lettering(m, Wall(*m.axis.xy(0, -5.5), -m.axis.c, -m.axis.s), "149", 0, 0.71, 1.05, 0.19, "3c4241")
    m.slab(0, 0.72, -5.51, 28, 0.28, 2, IVORY)
    for x in range(-12, 13, 4):
        m.slab(x, -2.2, 4.3, 0.085, 2.23, 0.085, GLASS)
        m.slab(x, 2.77, -4.42, 0.22, 4.28, 0.22, IVORY)
        m.span((x, 4.32, -5.5), (x, 5.11, 4.3), 0.26, 0.16, "bebfb9")
        m.span((x, 2.92, -4.42), (x, 4.73, -0.8), 0.17, 0.13, IVORY)
    for y in (-1.37, -1.87, -2.37):
        m.slab(0, y, 4.3, 24, 0.075, 0.085, GLASS)
    m.span((0, 4.6, -5.8), (0, 5.42, 4.65), 0.32, 25.8, "eeeae0")
    # Track paving lies about 2.6 m below the anchor and the uphill walk 4.1 m
    # above it, so the whole stand is set between those two levels.
    m.vertices[:] = [(x, y + 3.3, z) for x, y, z in m.vertices]


def learning(m):
    # 61. Solid ribbed end, a recessed stair lobby and teal reading rooms.
    hall = m.p.intersection(m.rect(-8, -12, 38, 40))
    glass = m.p.difference(hall)
    m.block(hall, -8, 16.6, "cacbc6", ROOF)
    m.block(glass, -8, 3.72, "989995")
    m.facade(glass, 3.72, 16.22, 3, "glass", "6da59f", "a7c1b7")
    for e in edges(hall):
        if e.w < 4:
            continue
        for i in range(1, int(e.w * 2), 3 if m.lod else 1):
            e.box(m, i * 0.5, 8.34, 0.105, 0.097, 16.63, 0.22, "a9afac")
    for x in (-17, -12, -7, -2, 3, 8):
        m.slab(x, 9.25, -30.54, 4.95, 12.75, 0.73, "4e8685")
        for i in (-2, 0, 2):
            m.slab(x + i, 9.25, -30.99, 0.087, 12.8, 0.13, "c3d3c7")
    for y in (3, 7.3, 11.5, 15.68):
        if y == 3:
            for x, w in ((-13, 13), (8.5, 4)):
                m.slab(x, y, -31.06, w, 0.19, 0.38, IVORY)
            continue
        m.slab(-4.5, y, -31.06, 30, 0.19, 0.38, IVORY)
    stairs(m, 0, -34, 8.7, 1.36, 2.65)
    m.slab(0, 0.64, -30.93, 11, 1.44, 1.58, IVORY)
    # web-google-01: doors behind a grey stone porch with the blue sign on it.
    portal(m, 0, -31.0, (0, -1), 1.36, 7.8)
    for s in (-1, 1):
        m.slab(s * 5.45, 2.2, -31.75, 2.1, 4.8, 2.3, "9fa2a1")
        if not m.lod:
            for i in (1.3, 2.6):
                m.slab(s * i, 2.88, -31.24, 0.13, 3.04, 0.12, "eef0ee")
    m.slab(0, 5.35, -31.75, 13, 1.75, 2.3, "9fa2a1")
    porch = Wall(*m.axis.xy(0, -32.92), -m.axis.c, -m.axis.s)
    lettering(m, porch, "CENTER FOR TEACHING & LEARNING", 0, 5.4, 0.04, 0.4, "2f4fa3")
    for x in (-19, 9):
        m.slab(x, 10, -32.1, 0.22, 13, 0.22, IVORY)
    for i in range(10):
        m.slab(-19 + i * 3.1, 16.82, -30.3, 0.19, 0.23, 6.3, IVORY)
    m.slab(-5, 16.84, -33.45, 29, 0.26, 0.23, IVORY)
    # Raised numerals on the blank west return.
    for z, y, w, h in [
        (-22, 13, 0.39, 3),
        (-26.5, 13, 0.39, 3),
        (-25.1, 12.28, 0.38, 1.6),
        (-25.8, 14.4, 1.78, 0.32),
        (-25.8, 13, 1.78, 0.32),
        (-25.8, 11.62, 1.78, 0.32),
    ]:
        m.slab(-21.68, y, z - 0.83, 0.72, h, w, "344757")


def international(m):
    m.block(m.rect(0, 0, 46, 10), -8, 0, "86847c")
    m.facade(m.rect(0, 0, 46, 10), 0, 3.96, 1, "shop", "4c504d", "323c3e")
    m.facade(m.rect(1, 0, 51, 13), 4, 8.47, 1, "glass", "455051", "353934")
    m.slab(0, 4, 0, 53, 0.39, 14.7, "2f3132")
    # Slots of sky through the black roof where it runs past the walls.
    slots = [m.rect(s * 27.9, z, 1.9, 1.5) for s in (-1, 1) for z in (-7.5, -4.5, -1.5, 1.5, 4.5, 7.5)]
    m.block(m.rect(0, 0, 59, 20.6).difference(geo.union_all(slots)), 8.4, 8.8, "2f3132")
    for x in range(-26, 27, 5):
        for s in (-1, 1):
            m.slab(x, 4.13, 7 * s, 0.21, 8.95, 0.22, "3b4141")
        m.slab(x, 8.25, 0, 0.14, 0.21, 20, "535753")
    for s in (-1, 1):
        m.slab(s * 24.65, 0.42, 0.2, 1.2, 5.12, 14.2, "8d857a")
        rubble(m, Wall(*m.axis.xy(s * 25.25, 0.2), s * m.axis.s, -s * m.axis.c), 7.1, -2.14, 2.98, s)
    f = Wall(*m.axis.xy(25.38, 0), m.axis.s, -m.axis.c)
    lettering(m, f, "CJ INTERNATIONAL CENTER", 0, 2.2, 0.06, 0.42, "f0ede4")
    for i, tint in enumerate(("e07b39", "d9a53a", "4f86c4")):
        f.box(m, -5.9 + 0.3 * i, 2.9 - 0.25 * (i % 2), 0.05, 0.36, 0.36, 0.08, tint)
    portal(m, 21.5, -5.32, (0, -1))


def power(m):
    m.block(m.p, -8, 9.8, "aa624e", "939280")
    for e in edges(m.p):
        if e.w < 5:
            continue
        count = round(e.w / 7)
        for i in range(count):
            u = (i + 0.5) * e.w / count
            e.box(m, i * e.w / count, 5, 0.24, 0.55, 10.35, 0.82, "dfcbaa")
            e.box(m, u, 8, 0.11, e.w / count * 0.85, 1.61, 0.29, "545d60")
            if i % 4 == 1:
                e.box(m, u, 2.43, 0.12, 4.82, 4.86, 0.34, "575451")
                if not m.lod:
                    for k in range(14):
                        e.box(m, u, 0.31 + k * 0.33, 0.32, 4.8, 0.05, 0.1, "88847a")
        for y in (5.4, 9.96):
            e.box(m, e.w / 2, y, 0.3, e.w + 0.22, 0.68, 0.95, "e2d1b5")
    m.slab(-19, 5.43, -17.08, 12, 8.74, 0.61, "6c5864")
    m.slab(-4, 11.61, -5, 16, 3.45, 13, "c7ac87")
    m.entry(6)


def research_park(m):
    if m.n == "945":
        m.base(m.p, 4.3, 2.3, True)
        # Northwest face towards the roundabout: recessed stair glazing
        # and narrow, uninterrupted slots between terracotta fins.
        from elevations import face
        from punched import local

        m.block(m.rect(0, 0, 33.6, 33.4), 4.3, 27.6, "497587")
        for sign in (-1, 1):
            f = local(m, sign * 16.8, 0, "x", sign)
            for u in (-1, 1):
                for center, width in ((6.34, 5.1), (11.27, 3.08), (15.67, 3.98)):
                    f.box(m, u * center, 15.94, 0.52, width, 23.28, 1.05, "744339")
                if not m.lod:
                    for x in (9.31, 13.25):
                        face(m, f, u * x - 0.38, u * x + 0.38, 4.32, 27.53, 0.06, "7ea1ad")
            face(m, f, -3.77, 3.77, 4.31, 27.57, 0.06, "719dae")
            if not m.lod:
                for j in range(7):
                    f.box(m, -3.75 + j * 1.25, 15.94, 0.14, 0.095, 23.28, 0.16, "4b5758")
                for j in range(1, 12):
                    y = 4.3 + j * 1.94
                    f.box(m, 0, y, 0.17, 7.53, 0.11 if j % 2 else 0.32, 0.21, "525e61")
                    if not j % 2:
                        for x in (-13.25, -9.31, 9.31, 13.25):
                            f.box(m, x, y, 0.13, 0.83, 0.6, 0.21, "4f4540")
            side = local(m, 0, 16.7 * sign, "z", sign)
            for x in (-10.4, 10.4):
                side.box(m, x, 15.94, 0.47, 13, 23.28, 1.07, "704038")
            if not m.lod:
                for j in range(6):
                    side.box(m, 0, 4.4 + j * 3.88, 0.07, 7.82, 0.22, 0.19, "737c7b")
                for x in (-2.6, -1.3, 0, 1.3, 2.6):
                    side.box(m, x, 15.94, 0.08, 0.08, 23.28, 0.14, "44505a")
        m.slab(0, 27.66, 0, 35.8, 0.28, 35.65, "857870")
    elif m.n == "942":
        m.base(m.p, 4, 1.46, False)
        # Recessed ribbon glazing. Keep the opaque spandrels outside
        # the renderer's glass classification to break up the interior lights.
        from elevations import face

        m.block(m.p, 4, 23.6, "354c4a", ROOF)
        for e in edges(m.p):
            if e.w < 2:
                continue
            for k in range(5):
                y = 4 + 3.92 * k
                face(m, e, 0, e.w, y + 0.64, y + 3.81, 0.04, "406b71")
                if not m.lod:
                    e.box(m, e.w / 2, y + 0.48, 0.09, e.w, 0.17, 0.22, "394845")
                    face(m, e, 0, e.w, y + 2.71, y + 2.79, 0.09, "354442")
            if not m.lod:
                count = round(e.w / 1.81)
                for j in range(count + 1):
                    e.box(m, e.w * j / count, 13.8, 0.09, 0.075, 19.6, 0.14, "425450")
        # Seen from the north-west court: stone tower and balconies at the outer
        # corner of the long wall, a second pair on the projecting left wing,
        # and a covered drive on columns under the glass between them.
        stone = "cabbab"
        m.slab(26.9, 9.9, 3.1, 5, 34.6, 6, stone)
        m.slab(23.7, 9.9, 1.6, 1.3, 32.2, 6, stone)
        m.slab(-8.6, 9.9, 13.9, 4.6, 33.4, 7, stone)
        m.slab(-19, 8, 15.7, 9, 28.5, 3.4, "c8b69f")
        m.slab(-29, 6, 15.7, 7, 24.5, 3.4, "c8b69f")
        for i in range(6):
            y = 0.1 + 3.92 * i
            m.slab(21.6, y, 6.2, 4.2, 0.36, 2.6, "decdb7")
            m.slab(21.6, y + 0.68, 7.44, 4.2, 1.05, 0.16, "decdb7")
        m.slab(7.6, 1.35, 5.75, 24, 5.3, 0.6, "3d6d77")
        m.slab(7.6, -1.5, 6.1, 24.6, 0.45, 1.6, "8f9a9a")
        m.slab(7.6, -4.6, 5.62, 23.6, 5.8, 0.3, "2f383b")
        for x in (-3, 3, 9, 15):
            m.slab(x, -4.8, 6.55, 0.75, 6.3, 0.75, "c9c5bb")
        if not m.lod:
            for i in range(13):
                m.slab(-4.4 + 2 * i, 1.35, 6.08, 0.07, 5.3, 0.08, "9fb0b0")
            for i in range(9):
                m.slab(-3 + 2.6 * i, -4.6, 5.8, 0.07, 5.8, 0.08, "9fa9a9")
    if m.n == "942":
        from precincts import entry, frontage

        f = frontage(m, 757, -619, 8)
        f.box(m, 0, -0.45, -0.76, 7.1, 8.27, 1.84, "628188")
        for j in range(-3, 4):
            f.box(m, j, 1.63, 0.24, 0.084, 3.85, 0.16, "bdc8c7")
        entry(m, f, 4.8, 0.34, -0.31, True, grade=-4.47)
        f.box(m, 0, -0.58, 1.27, 7.14, 0.38, 3.93, IVORY)
    if m.n != "942":
        m.entry(6)


def metal_labs(m):
    m.block(m.p, -8, 3.75, "817f79")
    m.block(m.p, 3.75, 16.5, "b3b5b4", ROOF)
    for e in edges(m.p):
        if e.w < 4:
            continue
        for i in range(1, 9):
            e.box(m, e.w / 2, 2 * i, 0.04, e.w, 0.035, 0.095, "8b9093")
        for j in range(2, int(e.w) - 1, 3):
            if not m.lod:
                e.box(m, j, 9.9, 0.04, 0.036, 12.8, 0.09, "858a89")
            for k in range(4):
                if k and (j + k) % 5 == 0:
                    continue
                e.box(m, j, 2.35 + 3.92 * k, 0.105, 1.36 if k else 2.25, 1.49, 0.21, "435863")
        if e.w > 17:
            e.box(m, e.w * 0.42, 8.7, 0.57, 3.75, 17.4, 1.65, "516b77")
            for i in range(5):
                e.box(m, e.w * 0.42, 3.9 * i, 0.89, 3.95, 0.19, 1.26, "bdbebb")
    m.entry()


def rubble(m, e, half, lo, hi, seed):
    """Random field stones in beige, ochre and grey over a mortar bed."""
    if m.lod:
        return
    rng = Random(seed)
    grid = [
        ((i + rng.uniform(0.1, 0.9)) * 0.86 - half, (j + rng.uniform(0.1, 0.9)) * 0.52 + lo)
        for i in range(int(2 * half / 0.86) + 1)
        for j in range(int((hi - lo) / 0.52) + 1)
    ]
    cells = geo.voronoi_polygons(geo.MultiPoint(grid)).geoms
    for cell in cells:
        stone = cell.intersection(geo.box(-half, lo, half, hi)).buffer(-0.035).simplify(0.05)
        if stone.is_empty or stone.area < 0.02:
            continue
        col = rng.choice(("b8a98f", "a8987d", "c4b8a2", "98948a", "b49a74", "a79f92"))
        d = rng.uniform(0.03, 0.09)
        pts = [e.pt(u, y, d) for u, y in geo.orient_polygons(stone).exterior.coords[:-1]]
        for i in range(1, len(pts) - 1, 2):
            m.quad(pts[0], pts[i], pts[i + 1], pts[min(i + 2, len(pts) - 1)], col)


def curtain(m):
    from elevations import face
    from precincts import entry
    from punched import evenly, row

    language = m.n == "137-1"
    m.base(m.p, 4.1, 1.47, True)
    if language:
        # Dark panels at the sides; the long front carries teal ribbons.
        m.block(m.p, 4.1, 19.7, "5b5a58", "8f938f")
    else:
        m.facade(m.p, 4.1, 19.7, 4, "glass", "677580", "ccd2cd")

    for e in edges(m.p):
        if e.w < 3:
            continue
        if language:
            front = e.w > 20 and e.c * m.axis.c + e.s * m.axis.s > 0
            for k in range(4):
                y = 4.1 + 3.9 * k
                if not front:
                    if e.w > 9:
                        row(m, e, y + 1.2, 1.7, evenly(e.w, 4, 1.8), "strip")
                    continue
                face(m, e, 0.5, e.w - 0.5, y + 0.95, y + 3.3, 0.06, "74a9a8")
                face(m, e, 0.5, e.w - 0.5, y + 0.1, y + 0.95, 0.05, "c3ccc9")
                for d in (0.05, 0.95, 2.55, 3.35):
                    e.box(m, e.w / 2, y + d, 0.12, e.w - 0.6, 0.12, 0.2, "bfc6c4")
                for i in range(1, int(e.w / 1.55) if not m.lod else 0):
                    e.box(m, i * 1.55, y + 2.1, 0.11, 0.08, 2.4, 0.14, "bfc6c4")
            for u in (0.25, e.w - 0.25) if front else ():
                e.box(m, u, 11.9, 0.2, 0.5, 15.8, 0.5, "8b9190")
            if front:
                e.box(m, e.w / 2, 4.02, 0.02, e.w, 0.5, 0.2, "4a4a49")
        for k in range(5 if not language else 0):
            e.box(m, e.w / 2, 4.1 + 3.9 * k, 0.36, e.w + 0.35, 0.32, 0.89, IVORY)
        if language:
            pass
        elif e.w > 15:
            e.box(m, e.w / 2, 2, -1.13, e.w - 0.3, 4, 0.36, "61808a")
            for i in range(int(e.w * 0.68)):
                e.box(m, 1 + i * 0.54, 11.81, 0.65, 0.19, 15.78, 1.16, "984b3d")
    if language:
        # web-google-01: dark parapet over the glass, corner porch with two
        # white posts and the institute's name on the stone lintel.
        ring = m.p.difference(m.p.buffer(-0.45, join_style=2))
        m.block(ring, 19.7, 21, "535250", "77787a")
        e = min(
            (e for e in edges(m.p) if e.w > 20),
            key=lambda e: geo.Point(m.door).distance(geo.LineString([e.xy(1), e.xy(e.w - 1)])) + (e.s > 0.5),
        )
        u = 3 if geo.Point(e.xy(0)).distance(geo.Point(m.door)) < 8 else e.w - 3
        f = Wall(*e.xy(u), e.c, e.s)
        entry(m, Wall(*f.xy(0, -1.3), f.c, f.s), 2.7, sign=False, grade=0.15)
        f.box(m, 0, 3.72, 0.1, 5.4, 0.95, 0.24, "4a4a49")
        for s in (-1, 1):
            f.box(m, s * 2.45, 1.6, 0.05, 0.6, 4.3, 0.6, "e6e5df")
        lettering(m, f, "언어교육원", 0, 3.74, 0.23, 0.5, "c9cac6")
        if not m.lod:
            m.doors.append(f.pt(0, 0.15, -1.1))
    else:
        e = Wall(
            *m.axis.xy(30.5, -8.2), -m.axis.c * 0.89 - m.axis.s * 0.456, -m.axis.s * 0.89 + m.axis.c * 0.456
        )
        e.box(m, 0, 2.05, -0.74, 10, 4.1, 0.41, "4a6269")
        for x in range(-5, 6):
            e.box(m, x, 2.05, -0.44, 0.08, 4.1, 0.18, IVORY)
        for x in (-5.54, 5.54):
            e.box(m, x, 2.01, 0.18, 0.35, 4.2, 0.36, IVORY)
        for i in range(4):
            e.box(m, 0, 0.24 - 0.062 * i, 0.16 + 0.35 * i, 8, 0.49 - 0.12 * i, 0.49, "bcbab4")


def spc(m):
    m.base(m.p, 4.72, 1.41, True)
    m.facade(m.p, 4.72, 19.62, 4, "ribbon", "bf7656", "984f39")
    m.facade(m.rect(34, -2, 9, 14), 0, 21.7, 5, "glass", "7099a7", "b5c1c1")
    for z in (-9.3, 5.3):
        m.slab(36, 11, z, 5.5, 22, 0.94, "c5744a")
    m.slab(35, 22, -2, 11, 0.44, 19, "dcd5c5")
    portal(m, 38.8, 0, (1, 0), 0, 5)


models = {
    "149": grandstand,
    "61": learning,
    "152": international,
    "68": power,
    "945": research_park,
    "942": research_park,
    "139": metal_labs,
    "137-1": curtain,
    "143": curtain,
    "203": spc,
}


# Only use a palette override when the stored exterior is visible.
finishes = {
    "15": ("glass", "95a4a6", "c7c5bb"),
    "17": ("pier", "907565", "bbaca2"),
    "18": ("brick", "985b4c", "a37865"),
    "20": ("glass", "655343", "b99165"),
    "21": ("pier", "b4aea1", "d9d6cb"),
    "23": ("brick", "736054", "bfb9a9"),
    "24": ("ribbon", "875748", "d6cfbf"),
    "49": ("pier", "d7d8d4", "bfbfba"),
    "924": ("pier", "795244", "95634d"),
}


def accents(m):
    n = m.n
    h = 3.8 + 3.6 * (m.count - 1)
    if n == "15":
        m.slab(-25, 12, 0, 8, 24, 19, "aeaaa1")
        m.slab(-25, 11.7, 9.65, 4, 23.4, 0.7, "405768")
        m.slab(0, h + 0.26, 0, 81, 0.5, 20.4, IVORY)
        from fronts import columns15

        columns15(m)
    elif n == "20":
        for e in edges(m.p):
            if e.w < 22:
                continue
            for i in range(1, int(e.w) - 1, 2):
                e.box(m, i, 9.5, 0.53, 0.37, 11.51, 1.37, "b48959")
            e.box(m, e.w / 2, 3.87, 0.69, e.w + 1, 0.46, 2.5, IVORY)
        m.slab(0, h + 1.91, 0, 25, 0.41, 25, IVORY)
        for side in (-1, 1):
            m.slab(0, h / 2 + 1, side * 10.68, 13, h + 1.86, 1.37, "556f78")
            if not m.lod:
                for x in range(-44, 46, 4):
                    if abs(x) < 8:
                        continue
                    for u in (-0.51, 0.51):
                        m.slab(x + u, 9.52, side * 10.82, 0.81, 10.78, 0.57, "3f4547")
        for s in (-1, 1):
            m.slab(s * 8, 9.58, 0, 0.33, 11.69, 21.99, "674d40")
            for x in range(13, 46, 4):
                m.slab(s * x, h + 1.17, 0, 0.19, 2.23, 0.31, "8b7c71")
                m.slab(s * x, h + 2.28, 0, 0.26, 0.26, 18.52, "c2b9aa")
            for z in (-8.8, 8.8):
                m.slab(s * 29.2, h + 2.25, z, 34, 0.27, 0.21, IVORY)
    elif n == "21":
        for e in edges(m.p):
            if e.w > 25:
                for j in range(2, int(e.w), 6):
                    if abs(j - e.w / 2) < 4.58:
                        continue
                    e.box(m, j, 7.4, 0.66, 0.73, 14.8, 1.62, "d3c9b9")
                    if not m.lod and j + 6 < e.w and abs(j + 3 - e.w / 2) > 4.58:
                        # Grey brick parts the upper lights into two; below them
                        # each bay keeps one narrower, deeper opening.
                        for k in (1, 2):
                            y = 4.08 + 3.507 * k + 1.75
                            e.box(m, j + 3, y, 0.1, 1.5, 3.1, 0.3, "77716c")
                            for s in (-2.3, 2.3):
                                e.box(m, j + 3 + s, y, 0.1, 0.7, 3.1, 0.3, "77716c")
                        e.box(m, j + 1.1, 5.85, 0.5, 0.36, 3.1, 1.1, "d3c9b9")
    elif n == "65":
        # web-naver-01: a deep dark porch under a ribbed metal band, stone on its
        # left, and the plum panel wall of the hall above. The doors stand at the
        # back of the void; its depth is estimated.
        m.slab(33.15, 3.83, 0, 0.3, 3.2, 17.2, "2f383a")
        m.slab(40.2, 6.05, 0, 8, 1.25, 24, "35393b")
        m.slab(38.1, 2.06, 0, 10.2, 0.37, 17.4, "aeaa9d")
        portal(m, 33.45, 0, (1, 0), 2.23, 7)
        m.slab(39.8, 3.5, 9.6, 4.6, 3.9, 1.7, "a9a493")
        m.slab(35.4, 9.1, -4.4, 3.2, 4.9, 15, "6b5753")
        if not m.lod:
            from elevations import face
            from punched import local

            band = local(m, 44.235, 0, "x", 1)
            for i in range(41):
                u = -11.9 + i * 0.595
                face(m, band, u - 0.03, u + 0.03, 5.44, 6.66, 0, "232526")
            # Dark lining over the doors and stone cheeks on both sides of the void.
            m.slab(33.36, 5.02, 0, 0.3, 0.86, 17.2, "262829")
            for s in (-1, 1):
                m.slab(36.1, 3.83, s * 8.5, 5.4, 3.24, 0.24, "a9a493")
            for i in range(1, 9):
                m.slab(37.01, 6.7 + i * 0.53, -4.4, 0.03, 0.03, 15, "4d3d3b")
            for z in (-7.5, -6, -4.6, 4.6, 6, 7.5):
                m.slab(33.34, 3.83, z, 0.1, 3.2, 0.09, "8d9694")
        for z in (-10, 10) if not m.lod else ():
            m.slab(41.2, 2.5, z, 4.8, 1.4, 1.32, "8b8271")
            m.slab(41.2, 3.25, z, 4.65, 0.27, 1.21, "79835b")
    if n == "16":
        wing = m.p.intersection(m.rect(61, 0, 66, 100))
        for p, y in ((wing, 16.3), (m.p.difference(wing), 20.2)):
            m.cap(p, y + 0.055, "54744c")


def roadside_science(m):
    # The long road elevation in the 502 photos belongs to this separate survey
    # outline. The service opening is aligned with the end of the lab wing.
    cut = m.rect(-36, 0, 9.6, 26)
    m.cut = m.cut.union(cut)
    from elevations import face, panel

    # The continuous road front is south of the service passage. Both
    # rows of lower lights stop at the ramp, including the overhead lintel.
    m.block(m.p.difference(cut), -10, 7.25, "bcb9b6")
    m.block(m.p, 7.25, 25.7, "b98b70", "787b75")
    porch = geo.Point(-311.7 - m.x, 31.5 - m.z)
    way500 = geo.Point(-302.1 - m.x, 82 - m.z)
    for e in edges(m.p):
        if e.w < 3:
            continue
        bays = max(1, round(e.w / 7))
        pitch = e.w / bays
        for k in range(5):
            y = 7.25 + 3.69 * k
            if m.lod:
                face(m, e, 0, e.w, y + 1.15, y + 2.95, 0.1, "676f71")
            else:
                for i in range(bays):
                    m.instance(
                        "science", lambda: panel("502", "normal"), e, (i + 0.5) * pitch, y, 0.015, pitch, 3.69
                    )
        for i in range(bays):
            j = i * pitch
            if (
                m.cut.intersects(geo.Point(e.xy(j)).buffer(0.94))
                or geo.Point(e.xy(j)).distance(geo.Point(-322 - m.x, 54 - m.z)) < 4.5
                or geo.Point(e.xy(j)).distance(way500) < 3.2
            ):
                continue
            m.beam(e.pt(j, -0.55, 1.53), e.pt(j, 7.27, 0.47), 0.95, 0.73, "c2bdb5")
            if pitch < 5.7 or m.cut.intersects(geo.LineString([e.xy(j), e.xy(j + pitch)])):
                continue
            u = j + pitch / 2
            for y, h in ((1.85, 1.48), (4.55, 0.68)):
                if (
                    geo.Point(e.xy(u)).distance(way500) < 5.5
                    or y < 3
                    and geo.Point(e.xy(u)).distance(porch) < 3
                ):
                    continue
                face(m, e, u - 2.61, u + 2.61, y - h / 2, y + h / 2, 0.03, "454a4c")
                if not m.lod:
                    for x in (-2.6, -1.31, 0, 1.31, 2.6):
                        face(m, e, u + x - 0.042, u + x + 0.042, y - h / 2, y + h / 2, 0.08, "c2c2bc")
                    e.box(m, u, y - h / 2 - 0.03, 0.12, 5.35, 0.09, 0.34, "e1dfd7")
        e.box(m, e.w / 2, 25.93, 0.26, e.w + 0.57, 0.51, 1.09, "877466")
    if m.lod:
        return
    from precincts import entry, frontage

    # rv-naver from019deg: windows run up to the ramp; right of it the floor is
    # dark glass behind the frame. The door in that glass is an estimate.
    f = frontage(m, -311.7, 31.5, 7)
    face(m, f, -3.2, 3.2, -1.3, 2.9, 0.04, "36454b")
    for i in range(6):
        f.box(m, -3.2 + i * 1.28, 0.8, 0.08, 0.09, 4.2, 0.12, "8d9694")
    f.box(m, 0, 3, 0.45, 6.7, 0.24, 0.9, "c2bdb5")
    entry(m, f, 2.56, sign=False, grade=-1.15)
    # Main way into 500 from the eastern road, through this link. Place estimated.
    east = frontage(m, -302.1, 82, 6)
    face(m, east, -2.9, 2.9, 0.2, 4.6, 0.06, "35424a")
    for u in (-2.9, -1.75, 1.75, 2.9):
        east.box(m, u, 2.8, 0.1, 0.1, 3.4, 0.14, "8d9694")
    east.box(m, 0, 4.55, 0.7, 6.6, 0.28, 1.5, "c2bdb5")
    entry(m, east, 3.2, depth=-0.12, verified=True, sign=False, grade=1.3)
    east.box(m, 0, 4.62, 1.5, 6.7, 0.78, 0.12, "d5d0c8")
    lettering(m, east, "500", 0, 4.62, 1.6, 0.52, "3f4345")
    # Warning stripes along both sides of the one-way ramp.
    for x in (-40.77, -31.23):
        for y, tint in ((-0.9, "d9a63a"), (-0.74, "4a3a34")):
            m.slab(x, y, 0, 0.05, 0.16, 19, tint)
