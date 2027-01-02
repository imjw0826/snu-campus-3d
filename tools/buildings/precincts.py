"""Photo elevations fitted to the survey. Internal divisions and depths are estimates."""

import itertools
from math import cos, pi, sin

import shapely as geo
from carving import engineering28
from detail import CURTAINED, glazing, lettering
from elevations import distant_entry, face, recess
from landmarks import IVORY, ROOF, portal
from mesh import Mesh, Wall, edges


def frontage(m, x, z, width=4, p=None):
    """Choose a straight run near a world coordinate, clear of the corner."""
    pts = []
    for e in edges(m.p if p is None else p):
        if e.w < width:
            continue
        u = max(width / 2, min(e.w - width / 2, (x - m.x - e.x) * e.c + (z - m.z - e.z) * e.s))
        f = Wall(*e.xy(u), e.c, e.s)
        pts.append(((m.x + f.x - x) ** 2 + (m.z + f.z - z) ** 2, f))
    return min(pts, key=lambda pair: pair[0])[1]


def entry(m, f, width=4, rise=0, depth=0, verified=False, sign=True, *, grade=0):
    if m.lod:
        if m.n in ("915", "917", "923", "125-2", "135", "932"):
            distant_entry(m, f, width, depth - 0.16, rise, grade)
        return
    start = len(m.vertices)
    # Local approach grade can differ from the fixed survey anchor by a full floor.
    floor = grade + rise
    a = m.axis
    x, z = f.xy(0, -depth)
    x, z = x - a.x, z - a.z
    portal(
        m, x * a.c + z * a.s, z * a.c - x * a.s, (a.s * f.c - a.c * f.s, a.c * f.c + a.s * f.s), floor, width
    )
    if verified:
        m.doors.append(f.pt(0, floor, -depth))
    if rise:
        steps = round(rise / 0.17)
        f.box(
            m, 0, grade + rise / 2 - 0.1, 0.33 - depth / 2, width + 0.95, rise + 0.2, 0.74 + depth, "b9b7ae"
        )
        for i in range(steps):
            h = rise * (steps - i) / steps
            f.box(m, 0, grade + h / 2 - 0.12, 0.86 + 0.32 * i, width + 0.95, h + 0.24, 0.33, "c7c5bc")
        for s in [-1, 1]:
            u = s * (width / 2 + 0.49)
            m.beam(
                f.pt(u, floor + 0.83, 0.64), f.pt(u, grade + 0.84, 0.7 + steps * 0.32), 0.07, 0.09, "696e6c"
            )
    else:
        # Threshold slab down to paving that falls along the wall.
        f.box(m, 0, floor - 0.28, 0.3 - depth, width + 0.35, 0.56, 0.75, "b9b7ae")
    if sign and m.n:
        # Plate as wide as its number, clear of the door jamb.
        # Inside a porch it has to fit between the jamb and the return wall.
        # 42 has a corner pier 2.4 m from the door axis.
        size = 0.24 if depth > 0.5 else 0.28 if m.n == "42" else 0.34
        w = size * (len(m.n) + 1)
        out = 0.12 if 0 < depth <= 0.5 else 0.12 - depth
        u = width / 2 + (0.1 if depth > 0.5 else 0.16 if m.n == "42" else 0.36) + w / 2
        # 43-1 has a window beside the door; its plate hangs over the head.
        y = floor + (4.05 if m.n == "43-1" else 2.14)
        u = 0 if m.n == "43-1" else u
        f.box(m, u, y, out, w, size + 0.38, 0.23, "44474a" if m.n in CURTAINED else "354855")
        lettering(m, f, m.n, u, y, out + 0.14, size, "eceadf")
    m.settle(start)


def postern(m, f, floor, shell, width=2.44, out=1.05):
    """Small glazed lobby standing proud of a wall, with its sill on the paving."""
    if m.lod:
        return
    f.box(m, 0, floor + 1.38, out / 2, width + 0.8, 2.86, out, shell)
    g = Wall(*f.xy(0, out), f.c, f.s)
    g.box(m, 0, floor + 1.3, 0.02, width + 0.12, 2.6, 0.05, "2f3b3f")
    glazing(m, g, width, floor, 0.06)
    for u in (-width / 2 - 0.03, 0, width / 2 + 0.03):
        g.box(m, u, floor + 1.28, 0.1, 0.08, 2.56, 0.1, "c3c5be")
    g.box(m, 0, floor + 2.88, 0.35, width + 1.2, 0.16, 1.7, "8f9592")
    g.box(m, 0, floor - 0.4, 0.55, width + 0.8, 0.8, 1.1, "b9b7ae")
    m.doors.append(g.pt(0, floor, 0.1))


def light(m, e, w, h, sill=0.26, head=0.8, tint="66828c", trim="cecbc1"):
    # Thin cast shadows behind sill and lintel, two different reflection gradients.
    # The backing shows as a band of shade under the head and beside the returns.
    face(m, e, -w, w, sill - 0.04, head + 0.035, 0.024, "2b2b29")
    face(m, e, -w + 0.018, -0.012, sill, head - 0.028, 0.047, tint, (0.95, 1.12, 0.85, 0.66))
    face(m, e, 0.012, w - 0.018, sill, head - 0.028, 0.047, tint, (1.0, 1.1, 0.8, 0.85))
    face(m, e, -0.012, 0.012, sill, head, 0.051, trim)
    for s in (-1, 1):
        u = s * w
        v = s * (w - 0.02)
        m.quad(e.pt(v, sill, 0.05), e.pt(v, head, 0.05), e.pt(u, head, h), e.pt(u, sill, h), "83796e")
        m.tone(0.36, 0.26, 0.85, 1.05)
    e.box(m, 0, sill - 0.015, h / 2, 2 * w + 0.026, 0.03, h, trim)


def unit(style):
    m = Mesh()
    e = Wall(0, 0, 1, 0)
    if style == "brick":
        face(m, e, -0.22, 0.22, 0.01, 0.99, 0.01, "2f2926")
        face(m, e, -0.185, 0.185, 0.01, 0.29, 0.03, "ddd8cd")
        light(m, e, 0.165, 0.25, 0.31, 0.86, "52626a", "aaa698")
        face(m, e, -0.185, 0.185, 0.87, 0.99, 0.03, "ddd8cd")
        face(m, e, -0.18, 0.18, 0.68, 0.705, 0.076, "d1cbbf")
        # A full-height concrete strip stands on one side of every window.
        face(m, e, 0.212, 0.274, 0, 1, 0.27, "b9ada0")
        for u in (0.212, 0.274):
            m.quad(e.pt(u, 0, 0), e.pt(u, 1, 0), e.pt(u, 1, 0.27), e.pt(u, 0, 0.27), "a4988b")
            m.tone(0.5, 0.5, 1, 1)
    elif style == "bk":
        face(m, e, -0.5, 0.5, 0.03, 0.97, 0.018, "445560")
        face(m, e, -0.49, 0.03, 0.08, 0.86, 0.045, "c8774e")
        face(m, e, 0.045, 0.49, 0.11, 0.86, 0.05, "557482")
        face(m, e, -0.5, 0.5, 0.87, 0.98, 0.1, "dbd8cd")
        for x in (-0.49, 0.04, 0.26):
            face(m, e, x - 0.009, x + 0.009, 0.09, 0.87, 0.083, "c4c3ba")
    elif style == "ribbon":
        light(m, e, 0.496, 0.19, 0.29, 0.78, "687e82", "a6a6a0")
        face(m, e, -0.5, 0.5, 0.93, 0.95, 0.022, "8c8079")
    elif style == "cafe":
        light(m, e, 0.499, 0.16, 0.03, 0.985, "7ea69c", "e2e5df")
        face(m, e, -0.5, 0.5, 0.22, 0.25, 0.06, "e2e5df")
        face(m, e, -0.5, 0.5, 0.74, 0.77, 0.06, "e2e5df")
    elif style == "glass38":
        light(m, e, 0.499, 0.16, 0.03, 0.985, "17829a", "a9c4c4")
        face(m, e, -0.5, 0.5, 0.015, 0.21, 0.06, "16727f")
        face(m, e, -0.5, 0.5, 0.66, 0.679, 0.06, "a9c4c4")
    elif style == "glass":
        light(m, e, 0.499, 0.16, 0.03, 0.985, "6499ae", "bdc7c6")
        face(m, e, -0.5, 0.5, 0.015, 0.21, 0.06, "52737c")
        face(m, e, -0.5, 0.5, 0.66, 0.679, 0.06, "b7c6c5")
    elif style == "lab":
        light(m, e, 0.18, 0.11, 0.38, 0.72, "69787b", "a4aaa9")
        face(m, e, -0.5, -0.497, 0, 1, 0.016, "939694")
        face(m, e, -0.5, 0.5, 0, 0.009, 0.016, "919591")
    else:
        light(m, e, 0.28 if style == "sand" else 0.345, 0.18, 0.28, 0.79, "63777a", "c5b59f")
        face(m, e, -0.26, 0.26, 0.61, 0.634, 0.062, "c8c2b3")
    return m


def skin(m, p, lo, hi, count, wall, style, pitch=3.3, short=2.6, skip=None):
    m.block(p, lo, hi, wall, ROOF)
    dy = (hi - lo) / count
    for e in edges(p):
        if e.w < short or (skip and skip(e)):
            continue
        bays = max(1, round(e.w / pitch))
        w = e.w / bays
        for j in range(count):
            y = lo + j * dy
            if m.lod:
                if e.w > 8 and (j % 2 == 0 or count <= 4):
                    face(
                        m,
                        e,
                        0.38,
                        e.w - 0.38,
                        y + 0.29 * dy,
                        y + 0.75 * dy,
                        0.05,
                        "536d74" if style == "glass" else "726f68",
                    )
                continue
            for k in range(bays):
                m.instance(style, lambda: unit(style), e, (k + 0.5) * w, y, 0, w, dy)


def labs(m):
    if m.n == "139-1":
        # 139/rv-kakao. The pink tiled facade in 139-1/rv-naver is signed G132.
        # The road front stands on the upper pavement: a glazed hall is set back
        # under the long canopy, with the doors a third of the way along it.
        floor, wall = 2.48, "c3c8c8"
        f = frontage(m, 216, 530, 15)
        hall = recess(m, Wall(*f.xy(1.6), f.c, f.s), 13.4, 1.5)
        m.block(m.p.difference(m.cut), -9, 0, "868782")
        m.block(m.p, 0, floor, wall)
        m.block(m.p.difference(hall), floor, 5.75, wall)
        m.block(m.p, 5.75, 9.28, wall, ROOF)
        for e in edges(m.p):
            if e.w < 2.6:
                continue
            bays = max(1, round(e.w / 4.1))
            w = e.w / bays
            # Only the southwest side has open ground below the lower windows.
            for y in (0, 4.6) if e.s > 0.3 and e.c > 0.6 else (4.6,):
                if m.lod:
                    face(m, e, 0.38, e.w - 0.38, y + 1.4, y + 3.4, 0.05, "726f68")
                    continue
                for k in range(bays):
                    m.instance("lab", lambda: unit("lab"), e, (k + 0.5) * w, y, 0, w, 4.6)
        back = Wall(*f.xy(1.6, -1.5), f.c, f.s)
        back.box(m, 0, floor + 1.62, 0.04, 13.4, 3.24, 0.1, "4f5f64")
        for i in range(10 if not m.lod else 0):
            u = -6.7 + i * 1.489
            if abs(u + 1.6) > 2.1:
                back.box(m, u, floor + 1.62, 0.12, 0.07, 3.24, 0.1, "8f9492")
        f.box(m, 3.4, 5.96, 1.2, 17.6, 0.34, 3.0, "3b3c3a")
        for u in (-5.2, 0.4, 6, 11.6) if not m.lod else ():
            m.beam(f.pt(u, 7.4, 0.05), f.pt(u, 6.15, 2.4), 0.07, 0.07, "55575a")
        entry(m, f, 4, depth=1.3, verified=True, grade=floor)
        return
    m.base(m.p, 4, 1.55)
    skin(m, m.p, 4, 16, 3, "b28e81", "ribbon")
    for e in edges(m.p):
        if e.w < 14:
            continue
        for i in range(2, int(e.w), 6):
            m.block(geo.Point(e.xy(i, -0.54)).buffer(0.44, quad_segs=3), -7, 4, "dddbd2")
        for y in (4.2, 8.2, 12.2):
            e.box(m, e.w / 2, y, 0.4, e.w, 0.36, 1.13, "a08076")
    m.entry()


def museum83(m):
    m.base(m.p, 4.6, 1.7)
    skin(m, m.p, 4.6, 20.2, 4, "646963", "glass", 2.45)
    for e in edges(m.p):
        if e.w < 6:
            continue
        if m.lod:
            continue
        for h in (4.6, 8.5, 12.4, 16.3, 20.2):
            e.box(m, e.w / 2, h, 0.57, e.w + 0.17, 0.56, 1.55, IVORY)
        bays = max(1, round(e.w / 4.2))
        for j in range(bays):
            u = (j + 0.5) * e.w / bays
            m.beam(e.pt(u - 0.58, 4.52, 0.71), e.pt(u + 0.58, 20.4, 0.71), 0.4, 1.47, "dfded6")
    f = frontage(m, -12, -390, 6)
    entry(m, f, 4, depth=1.24)
    f.box(m, 0, 3.45, 0.31, 7.1, 0.32, 4.33, IVORY)
    for u in [-3, 3]:
        f.box(m, u, 0.55, 0.4, 0.17, 1.1, 0.9, "b5b6b0")


def dorm_light(shade):
    m = Mesh()
    e = Wall(0, 0, 1, 0)
    face(m, e, -0.5, 0.5, 0, 1, 0.02, "232c2d")
    face(m, e, -0.48, 0.48, 0.04, 0.91, 0.043, "598481", (0.95, 1.1, 0.7, 0.6))
    face(m, e, -0.48, 0.48, 0.84 - 0.15 * shade, 0.92, 0.056, "548575", (0.95, 0.9, 0.6, 0.55))
    for u in (-0.5, 0.5):
        m.quad(e.pt(u, 0, 0), e.pt(u, 1, 0), e.pt(u, 1, 0.21), e.pt(u, 0, 0.21), "826d59")
        m.tone(0.42, 0.3, 0.85, 1.05)
    face(m, e, -0.49, 0.49, 0.29, 0.34, 0.07, "ccc9bb")
    face(m, e, -0.018, 0.018, 0, 0.32, 0.07, "ccc9bb")
    for y in (0.08, 0.2):
        face(m, e, -0.5, 0.5, y, y + 0.019, 0.18, "a3a498")
    m.quad(e.pt(-0.54, 0, 0), e.pt(0.54, 0, 0), e.pt(0.54, 0, 0.26), e.pt(-0.54, 0, 0.26), "d3cfc1")
    face(m, e, -0.54, 0.54, -0.052, 0, 0.26, "bfb8a7")
    face(m, e, -0.49, 0.49, -0.13, -0.05, 0.013, "947555")
    return m


def dormitory(m, p, lo, hi, count, wall, blank=None, door=None, voids=None, plates=3):
    """Small separate windows; 904 to 906 fill some gaps with timber panels."""
    from punched import evenly, row

    m.block(p, lo, hi, wall, ROOF)
    dy = (hi - lo) / count
    for e in edges(p):
        if e.w < 3 or (blank and geo.Point(e.xy(e.w / 2)).distance(geo.Point(blank.xy(0))) < 1):
            continue
        if voids and voids.buffer(0.02).covers(geo.Point(e.xy(e.w / 2))):
            continue
        spots = evenly(e.w, 3.35, 1.6, margin=0.3)
        if m.n == "903" and e.s > 0.8:
            # web-naver-01: the short bay beyond the glazed strip is blank brick.
            spots = [(u, 1.6) for u in (1.9, 5.2, 8.3, 11.4, 14.5)] if e.w > 12 else []
            if not spots:
                continue
        if m.n == "905" and 10 < e.w < 12 and e.c < -0.8 and e.z < -40:
            spots = [(1.5, 1.4), (4.6, 1.4)]
        for j in range(0, count, 2 if m.lod else 1):
            y = lo + j * dy
            if m.n in ("900", "902", "903", "905") and not m.lod:
                for i, (u, w) in enumerate(spots):
                    if y < 3 and geo.Point(e.xy(u)).distance(geo.Point(door or m.door)) < 3.6:
                        continue
                    shade = (i * 7 + j * 3 + i * j) % 4
                    m.instance(
                        ("blind", shade), lambda shade=shade: dorm_light(shade), e, u, y + 0.87, 0, w, 1.57
                    )
            else:
                row(m, e, y + 0.95, 1.42, spots, "dorm906" if m.n == "906" else "dorm")
            if m.lod or m.n not in ("904", "905", "906"):
                continue
            for i, (a, b) in enumerate(itertools.pairwise(spots)):
                # Timber fills the gap between two lights, always in the same columns.
                if (j % plates == 0 and i % 4 < 2) or (j % 3 == 1 and i % 4 == 3):
                    face(m, e, a[0] + 0.8, b[0] - 0.8, y + 0.95, y + 2.37, 0.03, "6b513d")
        if not m.lod and e.w > 12 and m.n != "901":
            for u in (spots[0][0] - 1.36, spots[-1][0] + 1.36):
                e.box(m, u, (lo + hi) / 2, 0.09, 0.13, hi - lo, 0.13, "4b403a")


# Large precast panels of 915 to 917, without a brick pattern.
CAST = "c2aa99"


def tiled(m, p, lo, hi, count, wall):
    """Tile-clad towers with dark joints at each floor."""
    from punched import evenly, row

    m.block(p, lo, hi, wall, ROOF)
    dy = (hi - lo) / count
    for e in edges(p):
        if e.w < 3:
            continue
        for j in range(0, count, 2 if m.lod else 1):
            y = lo + j * dy
            row(m, e, y + 0.9, 1.5, evenly(e.w, 3.1, 1.4, margin=0.3), "tower")
            if not m.lod:
                face(m, e, 0, e.w, y, y + 0.05, 0.02, "6d5f55")


def chemistry69(m):
    """069/web-google-01, taken at the south-west corner. The long west wall is
    nearly blank brick under a louvred top; the south wall has open plant decks
    and one green glass slot. North and east walls are not photographed."""
    from punched import belt, evenly, row

    brick, cream, high = "a47c5e", "d8c6a4", 24.8
    corner = m.rect(-17.4, -9.6, 7.6, 5.6)
    ground = m.p.difference(m.cut)
    m.block(ground, -8, -0.6, "86664e")
    m.block(ground.difference(corner), -0.6, 4, brick, underside=False)
    west = Wall(*m.axis.xy(-4.5, -12.3), -m.axis.c, -m.axis.s)
    south = Wall(*m.axis.xy(-20.85, -0.65), -m.axis.s, m.axis.c)
    decks = [recess(m, Wall(*south.xy(-6.4), south.c, south.s), 5.4, 2.4)]
    m.block(m.p, 4, 9.2, brick, underside=True)
    void = m.p.difference(decks[0])
    for lo, hi, p in ((9.2, 11.9, void), (11.9, 13.3, m.p), (13.3, 16.0, void), (16.0, high, m.p)):
        m.block(p, lo, hi, brick, ROOF, underside=lo in (11.9, 16.0))
    for e in edges(m.p.simplify(0.05)):
        nx, nz = -e.s, e.c
        x, z = nx * m.axis.c + nz * m.axis.s, nz * m.axis.c - nx * m.axis.s
        if x < -0.7 and e.w > 15 or z < -0.7 and e.w > 25 or e.w < 2.6:
            continue
        for j in range(5):
            if not m.lod or j % 2 == 0:
                row(m, e, 5.25 + 4.16 * j, 1.75, evenly(e.w, 3.9, 2.3), "white")
    belt(m, m.p, high, 0.5, 0.28, "b98a68")
    # Louvres wrap the corner over the two upper storeys.
    for f, l, r in ((west, -16.3, 16.4), (south, -11.6, -1.2)):
        mid, w = (l + r) / 2, r - l
        face(m, f, l, r, 16.6, 23.3, 0.03, "4c463d")
        for k in range(3 if m.lod else 13):
            y = 16.7 + k * (3.2 if m.lod else 0.54)
            f.box(m, mid, y, 0.22, w, 1.5 if m.lod else 0.2, 0.34, cream)
        if m.lod:
            continue
        for i in range(round(w / 4.1) + 1):
            f.box(m, l + i * w / round(w / 4.1), 20, 0.12, 0.14, 6.7, 0.2, "8f8672")
        for y in (5.9, 9.1, 12.5, 15.9):
            f.box(m, mid, y, 0.03, w, 0.16, 0.1, cream)
    if m.lod:
        face(m, south, 1.4, 5.0, 0.5, high - 0.6, 0.05, "4f7d72")
        m.entry()
        return
    # Broad cream panels low on the west wall, leaving the door clear.
    at = min(((m.door[0] - west.x) * west.c + (m.door[1] - west.z) * west.s), 16)
    for i in range(7):
        u = -13.9 + i * 4.65
        if abs(u - at) > 3.4 and u < 12:
            face(m, west, u - 1.75, u + 1.75, 1.6, 5.2, 0.05, cream)
    # Columns of the open corner.
    for x, z in ((-20.2, -11.7), (-16.4, -11.7), (-20.2, -7.6)):
        m.slab(x, 1.6, z, 0.95, 4.9, 0.95, brick)
    # Plant decks: slab edge, rail and dark units inside.
    for y in (9.2, 13.3):
        south.box(m, -6.4, y + 0.05, 0.35, 6.2, 0.3, 1.1, cream)
        for h in (0.45, 0.8, 1.12):
            south.box(m, -6.4, y + h, 0.82, 6.2, 0.05, 0.05, "8a8c88")
        for i in range(5):
            south.box(m, -9.45 + i * 1.525, y + 0.62, 0.82, 0.05, 1.1, 0.05, "8a8c88")
        for i in range(3):
            south.box(m, -8.2 + i * 1.8, y + 0.95, -1.5, 1.2, 1.5, 0.9, "aeb1ac")
    # Full-height green slot, with a metal duct at its side.
    face(m, south, 1.4, 5.0, 0.6, high - 0.6, 0.05, "4f8f7c", (0.7, 0.8, 1.1, 0.95))
    for u in (1.4, 2.6, 3.8, 5.0):
        south.box(m, u, high / 2, 0.1, 0.09, high - 1.2, 0.14, "3c5a50")
    for k in range(16):
        south.box(m, 3.2, 0.9 + k * 1.52, 0.1, 3.6, 0.08, 0.12, "3c5a50")
    for u in (0.35, 0.8):
        south.box(m, u, 12.6, 0.24, 0.28, 23, 0.34, "b9bcb8")
    for j in range(5):
        for u in (7.0, 9.6):
            face(m, south, u - 0.6, u + 0.6, 5.3 + 4.16 * j, 6.9 + 4.16 * j, 0.03, "3f5b60")
    m.entry()


def loggia_doors():
    """917/web-naver-01: three framed lights of unequal width in a dark wall."""
    m = Mesh()
    e = Wall(0, 0, 1, 0)
    for u, w, tint in ((-2.3, 1.5, "4a666b"), (-0.35, 1.7, "2f454b"), (1.9, 1.9, "55737a")):
        face(m, e, u - w / 2, u + w / 2, 0.12, 2.5, 0.02, tint, (0.6, 0.8, 1.05, 0.85))
        for x in (u - w / 2, u, u + w / 2):
            e.box(m, x, 1.3, 0.05, 0.07, 2.5, 0.08, "15181a")
        e.box(m, u, 2.5, 0.05, w + 0.07, 0.07, 0.08, "15181a")
    return m


def iron_rail():
    m = Mesh()
    e = Wall(0, 0, 1, 0)
    for t in range(24):
        e.box(m, -3.22 + t * 0.28, 0.56, 0, 0.03, 1.02, 0.03, "33383a")
    for y in (0.12, 1.1):
        e.box(m, 0, y, 0, 6.6, 0.05, 0.06, "33383a")
    return m


def court917(m):
    """South court at 84.30 and terrace at 87.60, relative to north datum 79.72."""
    from punched import evenly, hole, row

    court, deck, dy = 4.58, 7.88, 3.14
    f = frontage(m, 485.5, -622.9, 12)
    slot = recess(m, f, 6.7, 2.6)
    # The top two storeys step back above the right-hand apartment stack.
    setback = recess(m, Wall(*f.xy(8.7), f.c, f.s), 10.7, 5.1)
    wall = CAST
    m.block(m.p, -10, 0, "968677")
    for shape, lo, hi, levels in (
        (m.p, 0, court, [0.35]),
        (m.p.difference(slot), court, deck + 5 * dy, [court] + [deck + j * dy for j in range(5)]),
        (m.p.difference(slot.union(setback)), deck + 5 * dy, deck + 7 * dy, [deck + 5 * dy, deck + 6 * dy]),
    ):
        m.block(shape, lo, hi, wall, ROOF)
        for e in edges(shape):
            if e.w < 3 or slot.buffer(0.02).covers(geo.Point(e.xy(e.w / 2))):
                continue
            spots = evenly(e.w, 2.77, 1.45, margin=0.18)
            for y in levels:
                if y <= court and e.c > 0.8:
                    continue
                if y < 1:
                    spots = [(u, w) for u, w in spots if geo.Point(e.xy(u)).distance(geo.Point(m.door)) > 5]
                    if e.c < -0.8 and not m.lod:
                        for u, w in spots:
                            m.instance(("hole", "tower", 0), lambda: hole("tower"), e, u, 1.38, 0, w, 1.85)
                        continue
                row(m, e, y + 0.82, 1.65, spots, "tower")
                if not m.lod:
                    face(m, e, 0, e.w, y + 0.12, y + 0.17, 0.02, "6d5f55")
    # Doors in dark frames at the back of the loggia, behind iron rails. The two
    # lower levels meet public paving.
    for j in range(8):
        y = court if j == 0 else deck + (j - 1) * dy
        f.box(m, 0, y + 1.5, -2.54, 6.68, 3.02, 0.15, "374e59" if m.lod else "232528")
        f.box(m, 0, y - 0.15, -1.12, 6.92, 0.3, 3.15, "e5e5dd")
        if m.lod:
            continue
        if j:
            m.instance("loggia", loggia_doors, f, 0, y, -2.46, 1, 1)
        if j > 1:
            m.instance("iron", iron_rail, f, 0, y, 0.42, 1, 1)
    top = deck + 7 * dy
    f.box(m, 0, top, -1.12, 6.92, 0.35, 3.15, IVORY)
    # White wall over the stack, steel frame beside it, plant on the high roof.
    f.box(m, 0, top + 0.95, 0.3, 6.92, 2.1, 0.24, IVORY)
    if not m.lod:
        steel = "7b8284"
        for u in (4.2, 6.4):
            for d in (-0.6, -2.8):
                f.box(m, u, top + 1.9, d, 0.09, 3.8, 0.09, steel)
        for k in range(5):
            y = top + 0.4 + k * 0.82
            for d in (-0.6, -2.8):
                f.box(m, 5.3, y, d, 2.2, 0.06, 0.06, steel)
            for u in (4.2, 6.4):
                f.box(m, u, y, -1.7, 0.06, 0.06, 2.2, steel)
        for i in range(7):
            f.box(m, -5.2 - i * 1.25, top + 0.62, -1.6, 0.95, 0.95, 0.8, "d3d6d5")
        for y in (0.55, 1.05):
            f.box(m, 8.8, deck + 5 * dy + y, 0.0, 10.4, 0.05, 0.05, steel)
        for i in range(8):
            f.box(m, 3.7 + i * 1.46, deck + 5 * dy + 0.52, 0.0, 0.05, 1.05, 0.05, steel)
    if not m.lod:
        for y in (court, deck):
            entry(m, f, 4.3, depth=2.16, grade=y, verified=y == court, sign=False)
        lettering(m, f, "917", 0, deck - 0.29, 0.5, 0.38, "363d40")
        f.box(m, 0, deck - 0.28, 0.28, 6.96, 0.57, 0.33, IVORY)
        for u in (-3.47, 3.47):
            f.box(m, u, court + 11.69, 0.2, 0.34, 23.38, 0.62, IVORY)
    north = frontage(m, m.x + m.door[0], m.z + m.door[1], 5)
    entry(m, north, 3.25, depth=-0.18)
    north.box(m, 0, -0.44, 0.74, 4.7, 0.88, 1.76, "bdb6a9")
    north.box(m, 0, 3.43, 0.77, 5.15, 0.29, 2.16, IVORY)


def strip903(m, e, height):
    """A recessed-looking brown field over a ledge, and a glazed strip in the corner."""
    face(m, e, 3.5, 15.6, 7.0, height - 0.1, 0.012, "8d6a55")
    e.box(m, 9.55, 6.95, 0.08, 12.1, 0.16, 0.24, "d9cbb4")
    e.box(m, 16.75, height / 2 + 0.2, 0.05, 1.5, height - 0.6, 0.16, "4c6a68")
    if m.lod:
        return
    for j in range(m.count + 1):
        e.box(m, 16.75, 0.3 + j * 3.14, 0.1, 1.54, 0.7, 0.14, "e2e2dc")
        e.box(m, 16.75, 1.9 + j * 3.14, 0.12, 1.5, 0.06, 0.1, "33353a")
    for u in (16.0, 17.5):
        e.box(m, u, height / 2 + 0.2, 0.12, 0.08, height - 0.6, 0.14, "dfe0da")


def balcony():
    """905/web-naver-01: white slab and cheek on the corner side, dark rail beside it."""
    m = Mesh()
    e = Wall(0, 0, 1, 0)
    white, iron = "e6e3dc", "3f3a36"
    face(m, e, -1.25, 0.75, 0.14, 2.35, 0.03, "4c4a47")
    face(m, e, -1.1, -0.35, 0.2, 2.2, 0.05, "55757a")
    e.box(m, 0, 0.02, 0.72, 3.3, 0.24, 1.44, white)
    e.box(m, 1.59, 0.64, 0.72, 0.12, 1.0, 1.44, white)
    e.box(m, 1.1, 0.64, 1.38, 1.0, 1.0, 0.12, white)
    for y in (0.62, 1.16):
        e.box(m, -0.5, y, 1.38, 2.2, 0.05, 0.05, iron)
    e.box(m, -1.6, 1.16, 0.7, 0.05, 0.05, 1.4, iron)
    for i in range(12):
        x = -1.6 + i * 0.2
        face(m, e, x - 0.018, x + 0.018, 0.14, 1.16, 1.4, iron)
        face(m, e, x + 0.018, x - 0.018, 0.14, 1.16, 1.38, iron)
    for i in range(6):
        z = 0.2 + i * 0.2
        for a, b in ((z - 0.018, z + 0.018), (z + 0.018, z - 0.018)):
            m.quad((-1.6, 0.14, a), (-1.6, 0.14, b), (-1.6, 1.16, b), (-1.6, 1.16, a), iron)
    return m


def balconies905(m, ground, height):
    """The end wall whose right return is two bays, a jog and the long court front."""
    e = min((e for e in edges(m.p) if 10 < e.w < 12), key=lambda e: e.z)
    for i in range(m.count - 1):
        y = ground + i * 3.14
        if m.lod:
            e.box(m, e.w - 1.68, y + 0.4, 0.72, 3.3, 0.9, 1.44, "bdb8b0")
        else:
            m.instance("balcony905", balcony, e, e.w - 1.68, y, 0, 1, 1)


def stack_doors():
    m = Mesh()
    e = Wall(0, 0, 1, 0)
    for u, w, tint in (
        (-2.05, 1.1, "58777c"),
        (-0.75, 1.2, "6d8b8d"),
        (0.6, 1.2, "4d696e"),
        (1.95, 1.2, "627f82"),
    ):
        face(m, e, u - w / 2, u + w / 2, 0.2, 2.62, 0.02, tint, (0.7, 0.85, 1.05, 0.9))
        for x in (u - w / 2, u + w / 2):
            e.box(m, x, 1.4, 0.05, 0.07, 2.6, 0.09, "dfe0da")
    e.box(m, 0, 2.1, 0.05, 5.2, 0.06, 0.09, "dfe0da")
    return m


def stack_guard():
    m = Mesh()
    e = Wall(0, 0, 1, 0)
    face(m, e, -3, 3, -0.13, 0.2, 0.06, "e4e1d8")
    for t in range(17):
        e.box(m, -2.95 + t * 0.369, 0.66, 0, 0.035, 0.92, 0.035, "555b5a")
    e.box(m, 0, 1.12, 0, 6.1, 0.06, 0.07, "555b5a")
    return m


def student(m):
    import punched
    from punched import evenly, row

    n = m.n
    if n in ("921", "922", "923", "924", "925"):
        rise = {"921": 0.34, "922": 0.68, "923": 1.19, "924": 1.36, "925": 0.17}[n]
        x, z = m.door
        f = frontage(m, x + m.x, z + m.z, 6)
        if n == "923":
            f = frontage(m, 646, -366, 7)
        # At the service lanes the flight and canopy fit *inside* the
        # footprint. A narrow strip beneath the steps remains solid.
        inset = {"922": 3.47, "924": 3.53}.get(n, 0)
        cut = recess(m, f, 5.66, 1.14 + inset)
        lower = m.p.difference(cut).difference(m.cut)
        soffit = 5.77 if n == "924" else 5.04
        wall = "4f3b33"
        m.block(lower, -9, soffit - 6.5, wall)
        skin(m, lower, soffit - 6.5, soffit, 2, wall, "brick", 3.35)
        if inset:
            m.block(m.p.intersection(cut), -8, 0, "aca598")
            f = Wall(*f.xy(0, -inset), f.c, f.s)
        skin(m, m.p, soffit, 4.85 + 3.25 * (m.count - 1), m.count - 1, wall, "brick", 3.35)
        top = 4.85 + 3.25 * (m.count - 1)
        for i, box in enumerate(punched.wings(m)):
            high = top
            if n == "922" and i == 1:
                # web-naver-01: the wing right of the doors is one storey taller.
                high += 3.25
                l, r, b, t = box
                wing = m.p.intersection(m.rect((l + r) / 2, (b + t) / 2, r - l, t - b))
                skin(m, wing, top, high, 1, wall, "brick", 3.35)
            punched.ridge(m, box, high, 0.24 * min(box[1] - box[0], box[3] - box[2]), "55504d", wall)
        entry(m, f, 3.56, rise, 0.86, n != "925")
        if not m.lod:
            for side in [-1, 1]:
                run = 1.15 + round(rise / 0.17) * 0.32
                f.box(m, side * 2.46, rise / 2 + 0.27, run / 2, 0.3, rise + 1.19, run, "deddd6")
                f.box(m, side * 2.21, 1.76 + rise, 2.14, 0.14, 3.51, 0.14, "dadacb")
            if n == "921":
                # web-naver-01: a second, much lower green roof curls
                # down over the rack to the left of the stair.
                profile = [
                    (-5.94, 0.86),
                    (-5.94, 1.95),
                    (-5.8, 2.42),
                    (-5.5, 2.73),
                    (-5.09, 2.87),
                    (-3.46, 2.87),
                    (-3.02, 2.7),
                    (-2.8, 2.35),
                ]
                for (u, y), (v, h) in itertools.pairwise(profile):
                    m.quad(f.pt(u, y, 0.35), f.pt(v, h, 0.35), f.pt(v, h, 5.21), f.pt(u, y, 5.21), "4e9d86")
                    for d in (0.36, 1.97, 3.58, 5.19):
                        m.beam(f.pt(u, y, d), f.pt(v, h, d), 0.08, 0.08, "b3b9ae")
                for d in (0.36, 1.97, 3.58, 5.19):
                    f.box(m, -5.94, 0.17, d, 0.1, 1.46, 0.1, "a9b2ac")
                f.box(m, -5.61, 0.14, 2.78, 0.48, 0.25, 4.96, "9c9f9a")
                for i in range(8):
                    d = 0.58 + i * 0.62
                    m.beam(f.pt(-5.8, 0.29, d), f.pt(-5.35, 0.85, d), 0.055, 0.055, "d4d6cb")
                    m.beam(f.pt(-5.35, 0.85, d), f.pt(-5.16, 0.13, d), 0.055, 0.055, "d4d6cb")
            if n in ("922", "924"):
                # web-naver-01 of both: a beige box over the doors, the green
                # barrel riding on top of it, white rails down the flight.
                f.box(m, 0, rise + 3.22, inset - 0.2, 5.3, 0.5, 2.6, "cbb393")
                for s in (-1, 1):
                    for j in range(7):
                        f.box(m, s * 2.46, rise + 1.2, 0.5 + j * 0.35, 0.05, 0.9, 0.05, "eceae2")
                    f.box(m, s * 2.46, rise + 1.66, 1.6, 0.08, 0.07, 2.5, "eceae2")
            if n in ("921", "922", "924"):
                for j in range(10):
                    a, b = j * pi / 10, (j + 1) * pi / 10

                    def pt(t, d):
                        return f.pt(2.55 * cos(t), rise + 3.42 + 0.83 * sin(t), d + max(0, inset - 1.4))

                    m.quad(pt(a, -0.45), pt(a, 2.77), pt(b, 2.77), pt(b, -0.45), "5fb596")
                    for d in (0.03, 1.39, 2.77):
                        m.beam(pt(a, d), pt(b, d), 0.085, 0.11, "3f8b6c")
                    if j % 2 == 0:
                        m.beam(pt(a, -0.45), pt(a, 2.77), 0.06, 0.06, "3c7b67")
            else:
                f.box(m, 0, rise + 3.48, 1.5, 5.3, 0.31, 3.85, "373736")
        return
    if n == "917":
        return court917(m)
    family = n in ("915", "916")
    arcade = n in ("904", "906")
    ground = 4.28 if arcade or n == "901" else 3.55
    height = ground + (m.count - 1) * 3.14
    plain = n in ("900", "902", "903", "905")
    base = m.p.buffer(-1.68 if arcade else 0 if plain else -0.33, join_style=2).difference(m.cut)
    # 903/web-naver-01: the doors stand between the second and third window columns.
    doorway = (483.06 - m.x, -107.1 - m.z) if n == "903" else m.door
    if n == "902":
        # web-naver-01: the door stands under the window column left of the balconies.
        stack = frontage(m, m.x + m.door[0], m.z + m.door[1], 6)
        doorway = stack.xy(-5.2, -3.3)
    porch = frontage(m, m.x + doorway[0], m.z + doorway[1], 5)
    if plain:
        # One brick from the paving up; the doors stand a metre inside the wall.
        base = base.difference(recess(m, porch, 3.7, 1.0))
        m.block(base, -10, 0, "9a7d63")
        dormitory(m, base, 0, ground, 1, "bb9d7d", door=doorway)
    elif arcade:
        # Rendered wall behind the piers, with ordinary windows and steel doors.
        m.block(base, -10, 0, "a99f8d")
        m.block(base, 0, ground, "b9ad98" if n == "906" else "d0c2a8", underside=False)
        if n == "906":
            # Plastered ceiling over the walk, darker than the brick above it.
            m.block(m.p, ground - 0.08, ground - 0.01, "8a8172")
        for e in edges(base):
            if e.w > 3:
                spots = evenly(e.w, 5, 1.7, margin=0.4)
                row(m, e, 1.05, 1.5, spots, "dorm906" if n == "906" else "dorm")
                if not m.lod:
                    for u, _ in spots[1::3]:
                        spot = geo.Point(e.xy(u + 2.1))
                        if u + 3 < e.w and spot.distance(geo.Point(m.door)) > 5:
                            e.box(m, u + 2.1, 1.05, 0.02, 1.0, 2.1, 0.08, "6f7a78")
    else:
        m.block(base, -10, 0, "91897e")
        skin(m, base, 0, ground, 1, "b7a088", "sand")
    if arcade:
        for e in edges(m.p):
            for i in range(2, int(e.w), 5):
                if not m.cut.intersects(geo.Point(e.xy(i)).buffer(0.7)):
                    e.box(m, i, (ground - 6) / 2, -0.46, 0.64, ground + 6, 0.64, IVORY)
    wall = CAST if family else "bf9f78" if n == "906" else "bb9d7d"
    p = m.p
    if family:
        p = m.p.intersection(m.rect(0, 0, m.w, m.d + 1))
        # Like 917, the short side looks into the court. Depth and bay width estimated.
        f = frontage(m, 488.6, -570.2, 9) if n == "915" else frontage(m, 477.9, -596.7, 9)
        p = p.difference(recess(m, f, 6.8, 2.05))
        upper = p.intersection(m.rect(-4, 0, m.w - 8, m.d + 1))
        tiled(m, p, ground, height - 6.28, m.count - 3, wall)
        tiled(m, upper, height - 6.28, height, 2, wall)
        f.box(m, 0, (height + ground) / 2, -1.82, 6.79, height - ground, 0.35, "354c57")
        for i in range(m.count):
            y = ground + i * 3.14
            f.box(m, 0, y - 0.13, -0.77, 6.96, 0.28, 2.84, IVORY)
            if i == m.count - 1 or m.lod:
                continue
            for u in (-2.25, -0.75, 0.75, 2.25):
                f.box(m, u, y + 1.52, -1.57, 0.08, 3.04, 0.16, "939998")
            face(m, f, -3.37, 3.37, y, y + 1.06, 0.47, "74949c")
            f.box(m, 0, y + 1.09, 0.47, 6.8, 0.09, 0.1, "5f4a40")
            for u in (-1.68, 0, 1.68):
                f.box(m, u, y + 0.53, 0.48, 0.055, 1.06, 0.08, "525e5e")
        for u in (-3.5, 3.5):
            f.box(m, u, (height + ground) / 2, 0.23, 0.25, height - ground, 0.65, IVORY)
        lettering(m, f, n, 0, ground - 0.15, 0.69, 0.23, "353939")
    else:
        if n == "901":
            f = frontage(m, 529, -214, 10)
            # web-naver-01: a blank tower stands ahead of the main wall, whose
            # first four window columns sit back in a dark brick void.
            tower = Wall(*f.xy(-0.5), f.c, f.s)
            void = recess(m, Wall(*f.xy(12.2, -5.63), f.c, f.s), 13.2, 1.7)
            low = ground + 6.28
            dormitory(m, p, ground, low, 2, wall, tower)
            mid = p.difference(void)
            liner = Wall(*f.xy(12.2, -7.33), f.c, f.s)
            liner.box(m, 0, (low + height - 6.28) / 2, 0.03, 13.2, height - 6.28 - low, 0.1, "77604f")
            if not m.lod:
                for y in range(3):
                    row(
                        m,
                        Wall(*liner.xy(-6.6, 0.09), f.c, f.s, 13.2),
                        low + y * 3.14 + 0.95,
                        1.42,
                        evenly(13.2, 3.1, 1.6),
                        "dorm",
                    )
            f.box(m, 3.2, (ground + height) / 2 + 0.6, 0.03, 1.05, height - ground - 1.4, 0.14, "51706f")
            for j in range(1, m.count - 1 if not m.lod else 0):
                f.box(m, 3.2, ground + j * 3.14, 0.08, 1.1, 0.62, 0.12, "d6d4ca")
                f.box(m, 3.2, ground + j * 3.14 + 1.5, 0.1, 1.05, 0.06, 0.08, "d6d4ca")
            dormitory(m, mid, low, height - 6.28, 3, wall, tower)
            dormitory(m, p, height - 6.28, height, 2, wall, tower)
            # White porch on two posts at the foot of the tower.
            f.box(m, -0.5, 7.7, 1.5, 11.4, 0.55, 3.2, "e6e3da")
            for u in (-5.6, 3.9):
                f.box(m, u, 5.9, 2.7, 0.55, 3.3, 0.55, "e6e3da")
            corners = [(-13, -1), (-13, 3.6), (9, 3.6), (9, -5.7), (5.02, -5.7), (5.02, -1)]
            hall = geo.Polygon([f.xy(u, d) for u, d in corners])
            m.block(hall, -8, 0.2, "796657")
            # The sign, recess and ramp all meet below the left tower pier.
            # Keep the opening clear of the curtain wall and of the tower base.
            lobby = Wall(*f.xy(-5.4, 3.6), f.c, f.s)
            notch = recess(m, lobby, 4.8, 2.64)
            m.block(hall.difference(notch), 0.2, 3.97, "53625c")
            m.block(hall, 3.97, 4.16, "79988a")
            f.box(m, -2, 4.28, 1.45, 23, 0.38, 5.71, "d4d3c8")
            f.box(m, 7.2, 4.28, -3.55, 4.4, 0.38, 4.3, "d4d3c8")
            if m.lod:
                return
            # Split the front run at the jambs so a partial pane cannot
            # intrude into either side of the opening.
            for e in edges(hall):
                if e.w < 3:
                    continue
                runs = [(0, 5.2), (10, 22)] if e.w > 21 else [(0, e.w)]
                for start, end in runs:
                    count = round((end - start) / 1.55)
                    span = (end - start) / count
                    for i in range(count):
                        u = start + (i + 0.5) * span
                        m.instance("cafe", lambda: unit("cafe"), e, u, 0.2, 0, span, 3.94)
            # The ground rises to the south. The last bay is reached from
            # the higher pavement, with a ramp down to the northern forecourt.
            entry(m, lobby, 3.75, depth=2.33, verified=True, sign=False, grade=0.88)
            lobby.box(m, 0, 0.47, -0.58, 4.84, 0.82, 4.18, "ada99d")
            lobby.box(m, 0, 3.92, 0.04, 4.86, 0.39, 0.14, "739287")
            for u in (-2.39, 2.39):
                lobby.box(m, u, 2.24, 0.06, 0.1, 2.8, 0.16, "dadcd2")
            m.beam(lobby.pt(2.38, 0.78, 0.76), lobby.pt(13.6, -0.07, 0.76), 0.2, 1.5, "afa99e")
            m.beam(lobby.pt(2.38, 1.8, 1.47), lobby.pt(13.6, 0.95, 1.47), 0.07, 0.07, "82817b")
            for j in range(7):
                lobby.box(m, 2.38 + 1.87 * j, 1.31 - 0.142 * j, 1.47, 0.06, 1, 0.06, "82817b")
            lettering(m, f, "SNU", -6.7, 4.28, 4.36, 0.32, "ffffff")
            lettering(m, f, "CAFETERIA", -4.4, 4.28, 4.36, 0.29, "295f96")
            return
        stacks = []
        if arcade or plain and n != "903":
            f = frontage(m, m.x + m.door[0], m.z + m.door[1], 6)
            stacks = [Wall(*f.xy(0.66), f.c, f.s) if n == "902" else f]
        if n == "906":
            # web-naver-01: a second glazed stack in the re-entrant corner over the
            # court door, and solid white balconies up the end of the north wing.
            stacks.append(frontage(m, 546.9, -274.4, 6.2))
        voids = geo.union_all([recess(m, q, 5.5, 1.4) for q in stacks]) if stacks else None
        shell = p.difference(voids) if voids else p
        if n == "906":
            # The range right of the corner is darker orange brick with broad plates.
            bar = m.rect(20, 0, 72.6, 80)
            dormitory(m, shell.difference(bar), ground, height, m.count - 1, wall, voids=voids)
            dormitory(
                m, shell.intersection(bar), ground, height, m.count - 1, "8f6c4c", voids=voids, plates=2
            )
        else:
            dormitory(m, shell, ground, height, m.count - 1, wall, voids=voids)
        if n == "903":
            strip903(m, next(e for e in edges(p) if e.s > 0.8 and e.w > 12), height)
        if n == "905":
            balconies905(m, ground, height)
        if n == "906":
            end = frontage(m, 527.3, -276.6, 3)
            for i in range(m.count - 1):
                y = ground + i * 3.14
                end.box(m, 0, y + 0.02, 0.66, 2.7, 0.24, 1.32, "ecebe4")
                end.box(m, 0, y + 0.33, 1.27, 2.7, 0.5, 0.1, "ecebe4")
                if m.lod:
                    continue
                face(m, end, -0.95, 0.95, y + 0.15, y + 2.35, 0.03, "4f7b7a")
                end.box(m, 0, y + 1.25, 0.06, 0.06, 2.2, 0.08, "dfe2dc")
                for u in (-1.3, 1.3):
                    end.box(m, u, y + 0.33, 0.66, 0.1, 0.5, 1.2, "ecebe4")
                end.box(m, 0, y + 1.12, 1.27, 2.7, 0.05, 0.05, "4b4e50")
                for t in range(8):
                    end.box(m, -1.3 + t * 0.371, y + 0.84, 1.27, 0.03, 0.56, 0.03, "4b4e50")
        for f in stacks:
            # Doors and side lights stand a passage behind the rail, in shade.
            f.box(m, 0, (height + ground) / 2, -1.36, 5.5, height - ground, 0.12, "36474c")
            for i in range(m.count - 1):
                y = ground + i * 3.14
                f.box(m, 0, y, 0.1, 6.11, 0.26, 3.0, IVORY)
                if m.lod:
                    continue
                f.box(m, 0, y + 2.86, -0.6, 5.5, 0.3, 1.5, "8b8577")
                m.instance("lobby", stack_doors, f, 0, y, -1.3, 1, 1)
                m.instance("guard", stack_guard, f, 0, y, 1.55, 1, 1)
    f = frontage(m, m.x + doorway[0], m.z + doorway[1], 5)
    grade = {"916": 0.26, "903": 0.25}.get(n, 0)
    if plain:
        # web-naver-01 of 900, 902 and 903: white lintel with the number and two
        # small washroom lights beside the opening.
        entry(m, f, 3.0, depth=0.86, sign=False, grade=grade, verified=n in ("902", "903"))
        f.box(m, 0, 3.22 + grade, 0.03, 4.3, 0.56, 0.3, "efeee8")
        if not m.lod:
            lettering(m, f, n, 0, 3.22 + grade, 0.2, 0.32, "4d7f97")
            if n == "902":
                # Shaded glazing behind the bicycle stand below the balconies.
                face(m, stacks[0], -2.7, 2.7, 0.3, 3.1, 0.03, "3f5457")
                for u in (-2.7, -1.35, 0, 1.35, 2.7):
                    stacks[0].box(m, u, 1.7, 0.06, 0.07, 2.8, 0.1, "dfe0da")
            e = min(
                edges(m.p), key=lambda e: geo.LineString([e.xy(0), e.xy(e.w)]).distance(geo.Point(f.x, f.z))
            )
            at = (f.x - e.x) * e.c + (f.z - e.z) * e.s
            for u in (3.0, 4.25, -3.0):
                if 0.5 < at + u < e.w - 0.5:
                    m.instance(("hole", "dorm", 0), lambda: punched.hole("dorm"), f, u, 1.5, 0, 0.7, 0.9)
        return
    if n == "906":
        court = frontage(m, 546.9, -274.4, 6.2)
        court.box(m, 0, (ground - 1.2) / 2, -1.68, 6.4, ground + 1.2, 0.08, "4b453d")
        entry(m, Wall(*court.xy(0, -1.62), court.c, court.s), 3.2, depth=-0.1, grade=-1.05, verified=True)
        court.box(m, 0, ground - 0.42, 0.02, 5.9, 0.55, 0.3, "e4e1d8")
    if n == "915":
        f.box(m, 0, -0.39, 0.58, 4.65, 0.78, 1.85, "b9b5ae")
        for u in (-2.19, 2.19):
            f.box(m, u, 1.52, 0.42, 0.34, 3.28, 1.54, "b59b81")
    if arcade:
        f.box(m, 0, 1.67, -0.81, 4.46, 3.44, 1.77, "516066")
    entry(m, f, 3.25, depth=-0.17 if arcade else 0.07, grade=grade, sign=n != "915")
    if n == "915":
        deck915(m)
        lettering(m, f, n, 0, 3.32, 1.74, 0.26, "343536")
    f.box(m, 0, 3.32 + grade, 0.69, 5.12, 0.31, 1.98, IVORY)


def terrace12(m, p, f):
    """012 photographs: the raised cafe terrace, set-back glass, rail and plaza stair."""
    deck, high = 4.12, 9.65
    room = p.buffer(-6.5)
    m.block(room, deck, high, "4c6470", underside=False)
    outer = p.buffer(-1.5, join_style=2)
    # The outdoor flight of the terrain layer arrives here from the north; its
    # landing runs through this gap in the rail.
    gap = geo.box(228 - m.x, 26.4 - m.z, 240 - m.x, 28.5 - m.z)
    for e in edges(outer):
        if m.lod:
            e.box(m, e.w / 2, deck + 0.55, 0, e.w, 0.9, 0.05, "a9afae")
            continue
        n = max(1, round(e.w / 1.5))
        for i in range(n):
            u = (i + 0.5) * e.w / n
            if gap.contains(geo.Point(e.xy(u))):
                continue
            m.instance("rail12", rail12, e, u, deck, 0, e.w / n, 1)
    if m.lod:
        return
    for e in edges(room):
        n = max(1, round(e.w / 1.9))
        for i in range(n):
            e.box(m, i * e.w / n, (deck + high) / 2, 0.04, 0.09, high - deck, 0.14, "3b4245")
        e.box(m, e.w / 2, deck + 2.5, 0.04, e.w, 0.08, 0.12, "3b4245")
    for z in (26.4, 28.5):
        # Short return rails from the gap to the edge of the slab.
        cross = geo.LineString([(200 - m.x, z - m.z), (m.x - m.x, z - m.z)])
        spots = [cross.intersection(q.exterior) for q in (p, outer)]
        a, b = (min(geo.get_coordinates(s), key=lambda c: c[0]) for s in spots)
        for y in (0.55, 1.02):
            m.beam((a[0], deck + y, a[1]), (b[0], deck + y, b[1]), 0.045, 0.045, "c9cdcc")
    lettering(m, f, "COLLEGE OF EDUCATION 12", 4.4, 3.91, 0.09, 0.36, "2f4fa3")
    # Cafe tables along the rail, dark discs in the ceiling.
    ring = p.buffer(-3.6).exterior
    for i in range(14):
        x, z = ring.interpolate(i / 14, normalized=True).coords[0]
        if gap.buffer(1).contains(geo.Point(x, z)):
            continue
        m.instance("cafe12", table12, Wall(x, z, 1, 0), 0, deck, 0, 1, 1)
        if i % 2:
            m.block(geo.Point(x, z).buffer(0.5, quad_segs=3), 9.5, 9.56, "2b2e30", underside=True)


def rail12():
    m = Mesh()
    e = Wall(0, 0, 1, 0)
    for y in (0.28, 0.5, 0.72, 1.05):
        e.box(m, 0, y, 0, 1, 0.035, 0.035, "c9cdcc")
    e.box(m, -0.5, 0.53, 0, 0.035, 1.06, 0.05, "c9cdcc")
    return m


def table12():
    m = Mesh()
    e = Wall(0, 0, 1, 0)
    e.box(m, 0, 0.72, 0, 0.8, 0.03, 0.8, "3a3c3d")
    e.box(m, 0, 0.36, 0, 0.06, 0.72, 0.06, "2c2e2f")
    for x, z in ((-0.85, 0), (0.85, 0), (0, 0.85), (0, -0.85)):
        e.box(m, x, 0.44, z, 0.44, 0.04, 0.44, "3a3c3d")
        e.box(m, x * 1.24, 0.66, z * 1.24, 0.04 if x else 0.44, 0.42, 0.44 if x else 0.04, "3a3c3d")
        e.box(m, x, 0.21, z, 0.05, 0.42, 0.05, "2c2e2f")
    return m


def education(m):
    # Round the street corner only, retaining the bent east wing of way 238936704.
    p = m.p.simplify(0.38).buffer(-2.35, quad_segs=3).buffer(2.35, quad_segs=3)
    core = p.buffer(-1.54, join_style=2).difference(m.cut)
    m.block(core, -9, 0, "928e87")
    skin(m, core, 0, 3.7, 1, "6d8182", "glass", 2.25)
    m.block(p, 3.7, 4.12, "bcb9ae", "9d9c95")
    terrace12(m, p, frontage(m, 234, 38.2, 5, p))
    for e in edges(m.p.simplify(1)):
        for i in range(3, int(e.w), 7):
            m.block(geo.Point(e.xy(i, -2.11)).buffer(0.43, quad_segs=3), 4.1, 9.81, "cecfc8")
    # The dark metal belly rounds up to the concrete storeys.
    for j in range(3):
        m.block(p.buffer(-1.4 + 0.71 * j, join_style=2), 9.54 + j * 0.42, 9.96 + j * 0.42, "777b7e")
    m.block(p, 10.8, 17.8, "56656a", ROOF)
    for e in edges(p):
        if m.lod:
            continue
        for h in (10.96, 14.3, 17.8):
            e.box(m, e.w / 2, h, 0.41, e.w + 0.17, 0.54, 1.19, IVORY)
        if e.w > 1.22:
            count = max(1, round(e.w / 3.13))
            for i in range(count):
                e.box(m, i * e.w / count, 14.4, 0.45, 0.35, 6.87, 1.44, IVORY)
    f = frontage(m, 234, 38.2, 5, core)
    entry(m, f, 4.1, 0, -0.23, True)
    f.box(m, 0, 3.4, 0.9, 5.2, 0.2, 2.4, "c2c7c2")


def hospital(m):
    # The relation spans the new hall and the brick return up to annex 80.
    hall = m.p.intersection(m.rect(17, 0, 36, m.d + 2))
    back = m.p.difference(hall)
    for p in [hall, back]:
        m.block(p, -9, 0, "817f7c")
    skin(m, back, 0, 14.5, 4, "985744", "ribbon")
    skin(m, hall, 0, 17.6, 4, "7295a1", "glass", 2.35)
    for e in edges(hall):
        if e.w < 5:
            continue
        for i in range(1, int(e.w), 4 if m.lod else 1):
            e.box(m, i, 9.75, 0.48, 0.14, 14, 0.78, "cfceca")
        e.box(m, e.w / 2, 17.2, 0.55, e.w + 0.23, 1.1, 1.56, IVORY)
        e.box(m, e.w / 2, 19, 1.61, e.w + 0.5, 0.27, 0.24, "ecece5")
        if not m.lod:
            for i in range(int(e.w)):
                m.beam(e.pt(i, 17.74, -0.4), e.pt(i, 19, 1.61), 0.12, 0.12, IVORY)
    entry(m, frontage(m, 29, -920, 6, hall), 5, depth=-0.24, sign=False)


def slender(m, p, lo, hi, count, wall):
    """Pairs of narrow windows in white rendered towers."""
    from punched import evenly, row

    m.block(p, lo, hi, wall, ROOF)
    dy = (hi - lo) / count
    for e in edges(p):
        if e.w < 3:
            continue
        for j in range(0, count, 2 if m.lod else 1):
            row(m, e, lo + j * dy + 0.8, 1.75, evenly(e.w, 4.4, 0.85, 2, 0.45, 0.3), "slim")
            if not m.lod:
                face(m, e, 0, e.w, lo + j * dy, lo + j * dy + 0.05, 0.015, "a9a8a2")


def flat(cooler):
    """One room of 919: coral above and below a wide light with a guard rail."""
    m = Mesh()
    e = Wall(0, 0, 1, 0)
    face(m, e, -0.5, 0.5, 0.0, 0.25, 0.02, "e0aa9d", (0.95, 0.95, 1, 1))
    face(m, e, -0.5, 0.5, 0.79, 1, 0.02, "e0aa9d", (0.95, 0.95, 1, 1))
    face(m, e, -0.34, 0.34, 0.25, 0.79, 0.03, "e6e6e0")
    face(m, e, -0.325, 0.325, 0.265, 0.775, 0.05, "5a7681", (0.8, 0.95, 1.1, 0.85))
    for x in (-0.11, 0.11):
        face(m, e, x - 0.008, x + 0.008, 0.265, 0.775, 0.07, "e6e6e0")
    face(m, e, -0.36, 0.36, 0.43, 0.445, 0.24, "4b4e50")
    for i in range(9):
        x = -0.355 + i * 0.08875
        face(m, e, x - 0.004, x + 0.004, 0.25, 0.43, 0.24, "4b4e50")
    e.box(m, 0, 0.243, 0.13, 0.74, 0.02, 0.26, "d8d5cb")
    if cooler:
        e.box(m, 0.2, 0.345, 0.45, 0.2, 0.17, 0.32, "d3d3cc")
        face(m, e, 0.13, 0.27, 0.28, 0.41, 0.63, "6d7170")
    return m


def flats(m, p, lo, hi, count, ground=True):
    """919: beige piers and sill walls below, white render with coral court bays above."""
    from build import elevation
    from punched import cellar, evenly, hole, row

    if ground:
        nook = getattr(m, "nook", geo.Polygon())
        low = p.difference(m.cut).difference(nook)
        core = low.buffer(-0.45, join_style=2)
        m.block(low, -9, 0, "a39a8b")
        cellar(m, low)
        m.block(core, 0, lo, "cfc3ae", underside=False)
        m.block(low, lo - 0.62, lo, "d9d2c4", underside=not m.lod)
        for e in edges(low):
            if e.w < 1.2 or nook.buffer(0.02).covers(geo.Point(e.xy(e.w / 2))):
                continue
            bays = max(1, round(e.w / 4.6))
            w = e.w / bays
            for i in range(bays + 1):
                u = min(max(i * w, 0.36), e.w - 0.36)
                e.box(m, u, lo / 2, -0.24, 0.72, lo, 0.52, "cbbda5")
            inner = Wall(*e.xy(0, -0.45), e.c, e.s, e.w)
            if m.lod:
                face(m, inner, 0.8, e.w - 0.8, 1.2, 2.7, 0.05, "6e7170")
                continue
            e.box(m, e.w / 2, 0.42, -0.35, e.w, 0.84, 0.24, "b9ad99")
            for i in range(bays):
                u = (i + 0.5) * w
                if i % 4 != 2:
                    x, z = inner.xy(u, 1.5)
                    sill = min(1.8, max(0.95, elevation(m.x + x, m.z + z) - m.grade() + 0.6))
                    if w > 2:
                        m.instance(
                            ("hole", "white", 0),
                            lambda: hole("white"),
                            inner,
                            u,
                            sill,
                            0,
                            w * 0.56,
                            2.72 - sill,
                        )
                    continue
                inner.box(m, u, 1.15, 0.24, 1.9, 2.3, 0.1, "59656a")
                inner.box(m, u, 1.15, 0.3, 0.05, 2.3, 0.05, "d5d7d2")
    m.block(p, lo, hi, "d8d6cf", ROOF)
    dy = (hi - lo) / count
    sides = [e for e in edges(p) if e.w >= 3]
    for e in sides:
        # The photographed court bays; other sides keep the narrow white lights.
        # The end over the B door shows one plain bay, then coral.
        end = m.b["number"] == "919" and 8 < e.w < 13 and e.c < -0.9
        coral = m.b["number"] == "919" and (end or e.w > 24) and (e.s > 0.5 or e.c < -0.5)
        if not coral:
            bays = evenly(e.w, 4.4, 0.85, 2, 0.45, 0.3)
            for j in range(0, count, 2 if m.lod else 1):
                row(m, e, lo + j * dy + 0.8, 1.75, bays, "slim")
        else:
            n = round((e.w - 1.2) / 3.9)
            w = (e.w - 1.2) / n
            for j in range(count):
                y = lo + j * dy
                if m.lod:
                    face(m, e, 0.6, e.w - 0.6, y - 0.75, y + 0.9, 0.04, "e0aa9d")
                    face(m, e, 0.9, e.w - 0.9, y + 0.9, y + 2.7, 0.05, "7d8385")
                    continue
                for i in range(n):
                    if i == 0 if end else i % 4 == 3:
                        row(m, e, y + 0.8, 1.75, [(0.6 + (i + 0.5) * w, 0.85)], "slim")
                        continue
                    c = (i * 3 + j * 5) % 7 < 3
                    m.instance(("flat", c), lambda c=c: flat(c), e, 0.6 + (i + 0.5) * w, y, 0, w, dy)
        if m.lod:
            continue
        for u in [0.45, e.w - 0.45] if not coral else [0.6 + (i + 0.06) * w for i in range(3, n, 4)]:
            e.box(m, u, (lo + hi) / 2, 0.1, 0.14, hi - lo, 0.14, "b9b8b1")
        face(m, e, 0, e.w, lo + dy - 0.5, lo + dy - 0.05, 0.012, "a9c3c4")


def refit(m):
    n = m.n
    if m.b["id"] == "439687815":
        daelim(m)
    elif n in ("125", "126", "127"):
        hoam(m)
    elif n in (
        "76",
        "97",
        "98",
        "121",
        "129",
        "130",
        "138",
        "153",
        "122-2",
        "122-4",
        "122-5",
        "122-7",
        "936",
        "941",
        "941-1",
        "43",
        "18",
        "19",
        "80-1",
        "44",
    ):
        hillside_wings(m)
    elif n == "48-1":
        m.ordinary()
        e = max(edges(m.p), key=lambda e: e.w)
        lettering(m, e, "48-1", e.w * 0.74, 2.85, 0.6, 0.49, "53514a")
    elif m.b["id"] == "r9741477":
        hospital(m)
    elif n == "80":
        m.base(m.p, 4, 1)
        skin(m, m.p, 4, 18.4, 4, "8e5142", "ribbon")
        m.entry()
    elif n == "919" and m.b["number"] != "919":
        flats(m, m.p, 4, 30.4, 8)
        for e in edges(m.p):
            if e.w < 14:
                continue
            for i in range(5, int(e.w), 14):
                e.box(m, i, 18, 0.11, 3.31, 29, 1.15, "dbd9d1")
                e.box(m, i, 17, 0.82, 1.69, 25.91, 0.35, "546e74")
                if not m.lod:
                    for j in range(8):
                        e.box(m, i, 4.18 + j * 3.31, 1, 1.7, 0.23, 0.19, "acaaa2")
        if m.b["name"] != "919D":
            m.entry()
    elif n in ("139-1", "132"):
        labs(m)
    elif n == "83":
        museum83(m)
    elif n in ("49", "101", "201", "69", "57-1", "113", "943", "946", "950"):
        research(m)
    elif n == "12":
        education(m)
    elif n == "28":
        engineering28(m)
    elif n in [
        "900",
        "901",
        "902",
        "903",
        "904",
        "905",
        "906",
        "915",
        "916",
        "917",
        "921",
        "922",
        "923",
        "924",
        "925",
    ]:
        student(m)
    else:
        return False
    return True


def garden_stair(m):
    """049/web-google-01: two flights round a stepped planter climb between the wings.

    The axis runs from the centre of the seats through the gap. Lengths estimated.
    """
    run = Wall(193 - m.x, -377.4 - m.z, 0.7634, 0.6459)
    across = Wall(run.x, run.z, -run.s, run.c)
    if m.lod:
        for u in (-2.05, 0, 2.05):
            a, b = Wall(*run.xy(7), across.c, across.s), Wall(*run.xy(21), across.c, across.s)
            up = 0.8 if u == 0 else 0
            m.beam(a.pt(u, up - 0.4), b.pt(u, up + 5.7), 0.8, 2, "4f6340" if up else "a5a49f")
        return
    count = 30
    for i in range(count):
        s, t = 7 + (i + 0.5) * 14 / count, 14 / count
        top = (i + 1) * 6.1 / count
        x, z = run.xy(s)
        step = Wall(x, z, across.c, across.s)
        for u in (-2.05, 2.05):
            step.box(m, u, top - 0.45, 0, 2.1, 0.9, t + 0.01, "a5a49f" if i % 2 else "9c9b97")
    for k in range(5):
        x, z = run.xy(8.5 + k * 2.7)
        bed = Wall(x, z, across.c, across.s)
        top = 1.15 + k * 1.18
        bed.box(m, 0, top - 0.8, 0, 2, 1.6, 2.7, "b5b3ab")
        bed.box(m, 0, top + 0.05, 0, 1.64, 0.14, 2.3, "4f6340")


def deck915(m):
    """916/web-naver-02 and 917/web-naver-02: the curved deck runs on to the road
    beside 915, with a glazed shop and columns under it.

    Its west edge meets the terrain deck at 87.60; the datum here is 85.22.
    Plan and depth are estimates.
    """
    court, top = -0.92, 2.38
    front = [(486.15, -593.8), (489.5, -592.2), (493, -590.9), (497, -589.8), (502.2, -588.8)]
    back = [(500.8, -583.1), (492, -585.2), (488.35, -587.4)]
    deck = geo.Polygon([(x - m.x, z - m.z) for x, z in front + back])
    inner = deck.intersection(
        geo.Polygon(
            [(x - m.x, z - m.z + 1.7) for x, z in front] + [(500 - m.x, -570 - m.z), (486 - m.x, -570 - m.z)]
        )
    ).intersection(geo.box(480 - m.x, -600 - m.z, 500.2 - m.x, -570 - m.z))
    m.block(deck, court - 7, court, "8f8d86", "b1afa7")
    m.block(inner, court, top - 0.5, "8f8a80", underside=False)
    m.block(deck, top - 0.5, top, "77756f", "82807a")
    dark = "3b3c3a"
    for e in edges(deck):
        a, b = e.xy(0), e.xy(e.w)
        west = {round(p[0] + m.x, 1) for p in (a, b)} <= {486.1, 486.2, 488.3, 488.4}
        if west or (m.lod and e.xy(e.w / 2)[1] + m.z > -586):
            continue  # open to the terrain deck
        e.box(m, e.w / 2, top - 0.24, 0.02, e.w + 0.04, 1.04, 0.28, dark)
        if m.lod:
            continue
        for y in (0.68, 1.1):
            e.box(m, e.w / 2, top + y, -0.05, e.w, 0.05, 0.05, "464846")
        n = max(1, round(e.w / 1.6))
        for i in range(n):
            e.box(m, (i + 0.5) * e.w / n, top + 0.68, -0.05, 0.05, 0.86, 0.05, "464846")
    for e in edges(inner):
        mid = e.xy(e.w / 2)[1] + m.z
        if e.w < 1 or mid > -586.4:
            continue
        face(m, e, 0.05, e.w - 0.05, court + 0.1, top - 0.62, 0.03, "4d6067")
        if not m.lod:
            for i in range(round(e.w / 1.5) + 1):
                e.box(m, min(e.w, i * 1.5), (court + top - 0.5) / 2, 0.06, 0.08, 2.8, 0.12, "c4c7c2")
    if m.lod:
        return
    for x, z in ((489.8, -591.5), (493.4, -590.2), (497.4, -589.2), (501.4, -588.2), (500.6, -584.2)):
        m.block(geo.Point(x - m.x, z - m.z).buffer(0.24, quad_segs=2), court, top - 0.5, "a9a69c")


def research(m):
    import fronts

    n = m.n
    if n == "49":
        # Cut all floors at the narrow reentrant corner. The old mitred
        # parapet spanned the gap by the stage, above the exposed stair.
        throat = geo.LineString([(193 - m.x, -378 - m.z), (206 - m.x, -367 - m.z)]).buffer(3.2, cap_style=3)
        p = m.p.difference(throat)
        fronts.arcade49(m, p)
        skin(m, p, 4, 11.7, 2, "d2cfc6", "sand", 4.05)
        skin(m, p, 11.7, 18.6, 2, "bfc5c4", "glass", 2.17)
        m.block(p.buffer(0.22, join_style=3), 18.6, 19.1, "d6d5cf", "82947e")
        entry(m, m.seat(frontage(m, 188.2, -397.5, 5, p))[0], 3.6)
        garden_stair(m)
    elif n == "101":
        tower = m.rect(-18, 10, 8.5, 13.5)
        body = m.p.difference(m.rect(-18, 9, 15, 19))
        m.base(body, 4.5, 1.5)
        skin(m, body, 4.5, 22.9, 5, "927260", "ribbon")
        m.block(tower, -9, 26.4, "a3765c", ROOF)
        lettering(m, Wall(*m.axis.xy(-18, 16.92), m.axis.c, m.axis.s), "101", 0, 24.42, 0.23, 1.16, IVORY)
        # Two columns of tall windows between dark floor beads.
        for i in range(5):
            y = 4.6 + i * 4.3
            m.slab(-18, y, 10, 8.66, 0.24, 13.66, "4a5557")
            for z, w in ((13.6, 1.7), (6.6, 0.8)):
                m.slab(-22.3, y + 2.4, z, 0.12, 3.1, w, "7d97a3")
            for x, w in ((-16.2, 1.7), (-20.8, 0.7)):
                m.slab(x, y + 2.4, 16.8, w, 3.1, 0.12, "7d97a3")
        for i in range(5):
            y = 4.5 + i * 3.68
            m.slab(-12, y + 1.52, 12, 5, 3, 5, "63848e")
            m.slab(-12, y, 12, 5, 0.32, 5.34, IVORY)
        m.slab(5, 2.14, 17.6, 30, 4.3, 3.7, "7e9ca1")
        m.slab(5, 4.35, 17.6, 31, 0.51, 4.1, IVORY)
        portal(m, 1, 19.67, (0, 1))
    elif n == "201":
        low = m.p.intersection(m.rect(16, 7, 18, 28))
        main = m.p.difference(low)
        m.block(m.p.difference(m.cut), -10, 0, "827e78")
        skin(m, main, 0, 21, 5, "5e8899", "glass", 2.32)
        skin(m, low, 0, 7.5, 2, "c5bfb2", "sand", 4.8)
        m.block(low.buffer(0.48, join_style=2), 7.5, 8.11, "aaa99e", ROOF)
        entry(m, frontage(m, -289, 346, 5), 4.34, depth=-0.32)
    elif n == "69":
        chemistry69(m)
    elif n == "57-1":
        administration(m)
    elif n == "113":
        trim, m.trim = m.trim, "77766f"
        m.base(m.p, 4.2, 1.5, True)
        m.trim = trim
        skin(m, m.p, 4.2, 17.6, 3, "a5a298", "ribbon", skip=lambda e: fronts.facing(m, e)[0] > 0.9)
        fronts.curtain113(m, max(edges(m.p.simplify(0.6)), key=lambda e: fronts.facing(m, e)[0] * e.w))
        fronts.corner113(m)
        f = frontage(m, -10, -555, 14)
        f.box(m, 0, 4.03, 1.82, 16, 0.48, 4.7, "bebbb2")
        f.box(m, 0, 11, 0.25, 15, 12.9, 0.5, "5f8f88")
        for j in range(1, 10 if not m.lod else 0):
            f.box(m, -7.5 + 1.5 * j, 11, 0.53, 0.08, 12.9, 0.1, "b9c8c3")
        for j in range(1, 9 if not m.lod else 0):
            f.box(m, 0, 4.6 + 1.45 * j, 0.53, 15, 0.08, 0.1, "b9c8c3")
        for u in (-7, 0, 7):
            f.box(m, u, -1.96, 3.18, 0.51, 12, 0.51, "aca79c")
        f.box(m, -1.92, 5.29, 4.09, 12, 0.15, 0.18, "838788")
        for j in range(-8, 5, 2):
            f.box(m, j, 4.75, 4.09, 0.09, 1, 0.11, "787d7d")
        if not m.lod:
            f.box(m, 0, 5.9, 0.23, 4, 3.24, 0.51, "405b63")
            for u in (-2, 0, 2):
                f.box(m, u, 5.9, 0.55, 0.11, 3.24, 0.17, IVORY)
        m.entry()
    elif n == "943":
        m.base(m.p, 4.4, 1.42)
        skin(m, m.p, 4.4, 25, 5, "638497", "glass", 2.54)
        for x in (-31, -9, 25):
            m.slab(x, 13, -9, 4.85, 26.5, 17.9, "dcdcd6")
        m.slab(11, 12.4, -17, 19, 24.9, 4.53, "4b85a3")
        for i in range(6):
            m.slab(11, i * 4.1 + 0.17, -19.33, 19, 0.14, 0.18, "c8d0ca")
        # The southern apron is 1.7 m above the survey anchor. The
        # location of the service entrance on this side is still inferred.
        m.slab(11, 5.52, -19.16, 13, 0.53, 6.6, IVORY)
        portal(m, 11, -19.59, (0, -1), 1.76, 6.36)
        m.slab(11, 1.37, -20.22, 7.1, 0.78, 1.6, "aea99d")
        # Northwest court: a lower glass lobby in the re-entrant corner.
        lobby = m.rect(-1.8, 7.45, 8.9, 5.5)
        m.block(lobby, -8, 8.6, "3d6478", ROOF)
        m.slab(-1.8, 3.52, 10.6, 10.1, 0.35, 5.7, IVORY)
        if not m.lod:
            for e in edges(lobby):
                for i in range(round(e.w / 1.5) + 1):
                    e.box(m, i * e.w / round(e.w / 1.5), 6.14, 0.04, 0.085, 4.93, 0.11, "bcc7c7")
                for y in (4.2, 4.53, 6.5, 8.6):
                    e.box(m, e.w / 2, y, 0.05, e.w, 0.09, 0.12, "ccd0cc")
            # The southern glazing has fine silvery pressure caps and
            # narrow operable transoms between full-height blue panes.
            south = Wall(*m.axis.xy(11, -19.3), -m.axis.c, -m.axis.s)
            for i in range(13):
                south.box(m, -9.5 + i * 19 / 12, 14.95, 0.15, 0.08, 19.96, 0.12, "c9d3d2")
            for j in range(1, 6):
                y = j * 4.1 + 0.17
                face(m, south, -9.48, 9.48, y + 0.09, y + 0.44, 0.04, "344959")
                for h in (y + 0.48, y + 2.31):
                    south.box(m, 0, h, 0.1, 19, 0.068, 0.11, "bcc6c5")
            for x in (-5.7, 2.1):
                m.slab(x, 1.09, 11.4, 0.55, 4.59, 0.63, IVORY)
            f = Wall(*m.axis.xy(-1.8, 10.36), m.axis.c, m.axis.s)
            entry(m, f, 5.2, rise=0.68, verified=True, sign=False, grade=-0.63)
            # On the canopy edge, clear of the two posts.
            f.box(m, 0, 3.52, 3.13, 1.5, 0.56, 0.1, "354855")
            lettering(m, f, "943", 0, 3.52, 3.2, 0.36, "eceadf")
            m.slab(-1.8, 0, 10.57, 6.4, 0.1, 1.1, "bdb9ae")
    elif n == "946":
        m.base(m.p, 4.2, 1.7, True)
        skin(m, m.p, 4.2, 43.8, 12, "867267", "bk", 3.33)
        for e in edges(m.p):
            if e.w < 9:
                continue
            count = max(1, round(e.w / 8.4))
            for i in range(count + 1):
                e.box(m, min(max(i * e.w / count, 0.3), e.w - 0.3), 24.2, 0.35, 0.6, 40.6, 0.75, "dddad1")
            e.box(m, e.w / 2, 44.5, 0.35, e.w, 1.1, 0.75, "dddad1")
        for z in (-35, 32):
            m.slab(-16, 22, z, 8, 45, 16.2, "d6d6d0")
            m.slab(-20.1, 22, z, 1, 41, 4.26, "698991")
            m.shut = m.shut.union(m.rect(-16, z, 9.4, 16.2))
        m.entry()
    elif n == "950":
        m.block(m.p, -10, 0, "a09f99")
        skin(m, m.p, 0, 21.4, 5, "d7d6ce", "sand", 3.73)
        m.cap(m.p, 21.44, "79907b")
        for x, z, w, d in ((9, 14, 19, 6), (41, 10, 13.6, 11)):
            p = m.rect(x, z, w, d)
            skin(m, p, 0, 21.13, 5, "63869a", "glass", 2.45)
            m.slab(x, 21.29, z, w + 0.53, 0.42, d + 0.46, IVORY)
            if not m.lod:
                for j in range(20):
                    m.slab(x, 1 + j * 1.02, z + d / 2 + 0.31, w, 0.127, 0.61, "a1afaf")
        m.slab(30, 2.55, 16, 13, 5.11, 7, IVORY)
        m.slab(30, 2.05, 19.56, 9.3, 4.11, 0.16, "727675")
        for j in range(14):
            m.slab(30, 0.25 + j * 0.28, 19.7, 9.27, 0.244, 0.17, "c7c8c1")
        for x in (16, 19, 22):
            m.slab(x, 5, 20, 0.11, 10, 0.11, "b5b7b7")
        portal(m, 9, 17.36, (0, 1), 0, 5.5)


def daelim(m):
    # Same outer ring and grade as the source 117/137-2 parent. The road
    # rises five metres between west court and east service end. The exposed
    # lower ground, west vestibule and window spacing are inferred.
    wall = "835443"
    p = m.p
    m.block(p, -12, 0, "968a7e")
    south = max((e for e in edges(p) if e.c > 0), key=lambda e: e.w)
    west = min(edges(p), key=lambda e: e.xy(e.w / 2)[0])
    for e in (south, west):
        span = e.w * 0.61 if e == south else e.w
        if not m.lod:
            for i in range(1, int(span) - 1, 3):
                face(m, e, i - 0.76, i + 0.76, -4.06, -1.53, 0.045, "597375")
                e.box(m, i, -4.12, 0.14, 1.68, 0.14, 0.37, "c2b7a9")
                e.box(m, i, -2.76, 0.09, 0.09, 2.63, 0.14, IVORY)
        e.box(m, span / 2, -0.24, 0.13, span, 0.52, 0.38, "bcb6ac")
    ground = p.difference(m.cut)
    m.block(ground, 0, 4.15, wall)
    skin(m, p, 4.15, 19.15, 4, wall, "ribbon", 3.15)
    for e in edges(p):
        if e.w < 25:
            continue
        bays = round(e.w / 6.6)
        for i in range(bays):
            u = (i + 0.5) * e.w / bays
            e.box(m, u, 2.04, 0.08, 4.82, 3.41, 0.22, "496570")
            if not m.lod:
                for j in (-1.53, 0, 1.53):
                    e.box(m, u + j, 2.08, 0.22, 0.081, 3.31, 0.16, "afa9a2")
                e.box(m, u, 3.11, 0.24, 4.86, 0.095, 0.17, "b8b2a6")
            e.box(m, u - e.w / bays / 2, 9.61, 0.31, 0.61, 19.24, 0.73, "754434")
        for i in range(5):
            e.box(m, e.w / 2, 4.15 + 3.75 * i, 0.18, e.w, 0.22, 0.53, "b3a599")
    m.block(p.buffer(0.41, join_style=2), 19.15, 19.59, "bfb8a8", "838980")
    m.slab(19, 10.42, -7.48, 5.8, 21, 3.2, "754b3d")
    m.slab(19, 11, -9.18, 2.41, 18, 0.29, "56717b")
    f = Wall(*south.xy(17), south.c, south.s)
    f.box(m, 0, -3.02, 0.29, 7.9, 4.25, 0.64, "536f74")
    f.box(m, 0, -1.52, 1.34, 8.71, 0.4, 3.1, "d1cabc")
    entry(m, f, 4.45, depth=-0.74, grade=-5.14, sign=False)
    lettering(m, f, "137-2", 0, -1.5, 2.94, 0.31, "4e423b")


def administration(m):
    # 57-1, official floor guide B2–5F. Follow the archived survey for the
    # gallery; position entrances on the three OSM nodes. Slope is from W2.
    north = max(edges(m.p), key=lambda e: e.w)
    m.block(m.p, -11, 0, "93897d")
    gallery = geo.Polygon(
        [north.xy(u, d) for u, d in [(1, 0.5), (north.w - 8, 0.5), (north.w - 8, -1.34), (1, -1.34)]]
    )
    p = m.p.difference(gallery)
    skin(m, p, 0, 18.4, 5, "9b664c", "sand", 3.86)
    n = north.w - 9
    for k in range(5):
        y = k * 3.68
        north.box(m, 1 + n / 2, y + 1.64, -1.08, n, 2.86, 0.36, "597172")
        north.box(m, 1 + n / 2, y + 0.16, -0.32, n, 0.34, 2.08, IVORY)
        if not m.lod:
            for j in range(26):
                north.box(m, 1 + j * n / 26, y + 1.71, -0.86, 0.098, 2.93, 0.11, "acb8b6")
            for j in range(3):
                north.box(m, 1 + n / 2, y + 0.51 + j * 0.29, 0.59, n, 0.14, 0.22, "e4e4dd")
    north.box(m, north.w - 4.3, 10.17, 0.18, 5.32, 20.37, 1.04, "976451")
    north.box(m, north.w - 4.3, 10.04, 0.79, 1.43, 17.32, 0.24, "526c72")
    m.block(m.p.buffer(0.3, join_style=2), 18.4, 18.79, "d9d4ca", ROOF)
    for e in edges(m.p):
        if e.w < 8 or e.w > 52:
            continue
        for y in (7.36, 14.72):
            e.box(m, e.w / 2, y, 0.16, e.w, 0.21, 0.46, "c1b7a8")
    for x, z, grade in [(112, -588.8, 0), (139.3, -559.5, 1.08), (151.8, -544, 5.09)]:
        f = frontage(m, x, z, 4.8)
        f.box(m, 0, grade + 1.63, 0.12, 5.25, 3.29, 0.47, "455f66")
        entry(m, f, 3.38, depth=-0.42, grade=grade, sign=False)
        f.box(m, 0, grade + 3.29, 0.64, 5.4, 0.26, 1.94, "c7c3ba")
        if not grade:
            lettering(m, f, "57-1", 0, 4.06, 1.25, 0.44, "eee9d5")


def hoam(m):
    # Counts from the tender. Ridge lines on 126/127 follow the survey
    # centreline; ridge rise and unseen room elevations are estimates.
    m.block(m.p, -8, 0, "887d72")
    if m.n == "125":
        skin(m, m.p, 0, 4.63, 1, "b9af9b", "glass")
        upper = m.p.buffer(-1.17, join_style=2)
        skin(m, upper, 4.63, 8.66, 1, "c7bcab", "ribbon")
        m.block(m.p.buffer(0.57, join_style=2), 4.57, 4.88, IVORY, "728674")
        m.block(upper.buffer(0.67, join_style=2), 8.66, 9.06, IVORY, "66806e")
        m.slab(0, 9.62, -6, 24, 1.15, 9, "718073")
        m.entry()
        return
    h = m.count * 3.14 + 0.6
    skin(m, m.p, 0, h, m.count, "ba9177", "sand", 3.1)
    spans = (
        [(-25.8, 25.8, 0, 0, 9.25)]
        if m.n == "126"
        else [(-37, -18, 3, -2, 7.55), (-18, 21, -2, 1.8, 10.65), (21, 36, 1.8, -3, 9.71)]
    )
    for l, r, z, t, w in spans:
        for side in [-1, 1]:
            pt = m.axis.pt
            m.quad(
                pt(l, h, z + side * w),
                pt(l, h + 2.15, z),
                pt(r, h + 2.15, t),
                pt(r, h, t + side * w),
                "9d543b" if side < 0 else "b56643",
            )
        for u, v in ((l, z), (r, t)):
            a = pt(u, h + 2.15, v)
            m.quad(pt(u, h - 0.06, v - w), a, a, pt(u, h - 0.06, v + w), "c0a490")
        m.span((l, h + 2.15, z), (r, h + 2.15, t), 0.22, 0.3, "733d31")
    m.entry()


def hillside_wings(m):
    # Grouped units are estimates where photos do not show the back.
    n = m.n
    apartment = n.startswith("122-") or n == "936"
    laboratory = n in ("129", "130", "138", "153", "43", "80-1", "97", "98")
    count = m.count
    height = (3.19 if apartment else 3.77) * count + 0.44
    p = m.p
    wall = {
        "76": "c6b39e",
        "18": "a57761",
        "19": "a2745d",
        "44": "a5a9a8",
        "941": "caa784",
        "941-1": "bb846b",
        "121": "bba88d",
    }.get(n, "cbc5b9" if apartment else "c1bdb4")
    m.block(p.difference(m.cut), -9, 0, "948b7e")
    if n == "44":
        m.block(p, 0, 8.5, wall, ROOF)
        for e in edges(p):
            if e.w > 12:
                face(m, e, 0.6, e.w - 0.6, 5.48, 7.43, 0.05, "58686e")
        m.entry()
        return
    skin(m, p, 0, height, count, wall, "ribbon" if laboratory else "sand", 3.7 if apartment else 3.31)
    m.block(p.buffer(0.31, join_style=2, mitre_limit=1.6), height, height + 0.42, "d4d0c7", ROOF)
    if not m.lod:
        for e in edges(p):
            if e.w < 13:
                continue
            for j in range(count):
                y = j * height / count
                if apartment:
                    if e.w < 19:
                        continue
                    e.box(m, e.w / 2, y + 0.18, 0.31, e.w, 0.3, 1.1, "deded5")
                    face(m, e, 0.45, e.w - 0.45, y + 0.33, y + 1.19, 0.8, "a4b3ad")
                elif laboratory:
                    e.box(m, e.w / 2, y + 0.27, 0.16, e.w, 0.16, 0.48, "dad9d3")
                else:
                    face(m, e, 0, e.w, y + 0.23, y + 0.28, 0.04, "9f9080")
    m.entry()
