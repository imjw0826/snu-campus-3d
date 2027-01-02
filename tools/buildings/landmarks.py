"""Local X/Z coordinates refer to the survey box of each hall, in metres."""

import itertools

import shapely as geo
from court import engineering34, pergola, stage
from detail import lettering
from mesh import Mesh, Wall, edges
from social import communication, dure

IVORY = "dedbd0"
ROOF = "898a80"
GLASS = "506f76"


def rail(m, e, y, d, metal=IVORY):
    e.box(m, e.w / 2, y + 1, d, e.w + 0.08, 0.145, 0.13, metal)
    if m.lod:
        return
    e.box(m, e.w / 2, y + 0.46, d, e.w, 0.046, 0.05, metal)
    count = max(1, round(e.w / 1.62))
    for j in range(count):
        e.box(m, j * e.w / count, y + 0.5, d, 0.096, 1, 0.11, metal)


def column(m, x, z, h, r=0.52, col="c2bfb1"):
    m.block(geo.Point(m.axis.xy(x, z)).buffer(r, quad_segs=3 if m.lod else 6), -8, h, col)


def window_bay():
    # web-naver-01: near-square light between projecting fins, no brick tones.
    from elevations import face

    a, e = Mesh(), Wall(0, 0, 1, 0)
    face(a, e, -0.4, 0.4, 0.06, 0.94, 0.09, "23494a", (0.8, 1, 0.8, 0.4))
    for x, w in ((0.04, 0.03), (-0.4, 0.03), (0.4, 0.03)):
        face(a, e, x - w / 2, x + w / 2, 0.04, 0.96, 0.12, "4b463d")
    face(a, e, -0.4, 0.4, 0.92, 1, 0.12, "4b463d")
    for x in (-0.46, 0.46):
        s = 1 if x > 0 else -1
        face(a, e, x - 0.04, x + 0.04, 0, 1, 0.72, "9c927f", (1, 1, 0.75, 0.75))
        a.quad(
            (x - s * 0.04, 0, 0.72),
            (x - s * 0.04, 0, 0),
            (x - s * 0.04, 1, 0),
            (x - s * 0.04, 1, 0.72),
            "746b5d",
        )
    a.quad((-0.5, 0.02, 0), (0.5, 0.02, 0), (0.5, 0, 0.62), (-0.5, 0, 0.62), "a89f8d")
    return a


def band_rib():
    """Concrete rib down the face of a parapet, under a window pier."""
    a, e = Mesh(), Wall(0, 0, 1, 0)
    from elevations import face

    face(a, e, -0.12, 0.12, 0, 0.93, 0.17, "a39c8d", (0.95, 0.95, 0.8, 0.8))
    for x in (-0.12, 0.12):
        q = ((x, 0, 0), (x, 0, 0.17), (x, 0.93, 0.17), (x, 0.93, 0))
        a.quad(*(q if x > 0 else q[::-1]), "827968")
    return a


def library(m):
    p = m.p
    # Cantilever the full stack over a dark recessed base. Keep the mapped crossing clear.
    core = p.intersection(m.rect(-1, 0, 84, 65))
    m.base(core, 9.6, 4)
    # Six levels: the reading rooms behind the pilotis have an
    # intermediate floor, visible in the lower ribbon along the stair.
    for e in edges(core.buffer(-4, join_style=2).difference(m.cut)):
        if e.w > 9:
            e.box(m, e.w / 2, 3.54, 0.17, e.w, 0.64, 0.61, "8e8779")
            e.box(m, e.w / 2, 7.2, 0.17, e.w, 0.7, 0.61, "a49c8b")
    # Only the outer glazing is visible in the archive. Group the long
    # passage walls into bays without inventing interiors or mapped doors.
    if not m.lod:
        for e in edges(core.buffer(-4, join_style=2).difference(m.cut)):
            if e.w < 6 or geo.Point(e.xy(e.w / 2)).distance(m.cut) > 0.03:
                continue
            count = max(1, round(e.w / 7.5))
            for i in range(count):
                w = e.w / count
                u = (i + 0.5) * w
                e.box(m, u, 0.52, 0.22, w - 0.03, 1.1, 0.53, "98917f")
                e.box(m, u, 4.82, 0.21, w - 0.03, 0.52, 0.48, "aaa392")
                e.box(m, u - w / 2, 3.5, 0.26, 0.35, 7, 0.51, "b5ae9d")
                if i % 3 == 1:
                    e.box(m, u, 2.82, 0.36, 2.29, 1.64, 0.15, "a9b7ad")
                    e.box(m, u, 3.69, 0.45, 2.46, 0.12, 0.28, "5b554b")
    for e in edges(p):
        if e.w < 6:
            continue
        bays = max(1, round(e.w / 8))
        for j in range(bays):
            u = (j + 0.5) * e.w / bays
            if geo.Point(e.xy(u, -2.15)).distance(geo.Point(m.axis.xy(-12, -33))) < 5:
                continue
            if m.cut.distance(geo.Point(e.xy(u, -2.15))) > 0.95:
                e.box(m, u, 0.9, -2.15, 1.28, 17.5, 1.32, "b7b1a2")
    # Three hanging floors above the double-height pilotis, then a deep blank
    # parapet. Counted in web-naver-01 and n-589c483a.
    from elevations import face

    # The parapets stand in front of the glass, with short ribs under every pier.
    skin = p.buffer(0.62, join_style=2)
    wall = p.buffer(-0.3, join_style=2)
    row, base, head = 4.1, 9.6, 23.5
    m.block(wall, base + 0.1, head, "7d7565", ROOF, underside=False)
    bands = [(base, base + 1.6)] + [(base + k * row, base + k * row + 2.3) for k in (1, 2)]
    for k, (lo, hi) in enumerate(bands):
        m.block(skin, lo, hi, "979184", "858075", underside=k == 0)
    m.block(skin, base + 3 * row + 0.1, 25.1, "857f72", ROOF)
    for e in edges(skin):
        if m.lod:
            for k in range(3):
                y = base + k * row + (1.6 if not k else 2.3)
                face(m, e, 0.5, e.w - 0.5, y, base + (k + 1) * row, -0.3, "2f5a59")
            continue
        n = max(1, round(e.w / 2.65))
        w = e.w / n
        # Water marks begin at each coping and die out about a metre down.
        for lo, hi in bands:
            face(m, e, 0, e.w, hi - 0.85, hi, 0.012, "979184", (1, 1, 0.45, 0.5))
        face(m, e, 0, e.w, 23.9, 24.75, 0.012, "857f72", (1, 1, 0.46, 0.5))
        face(m, e, 0, e.w, 24.75, 25.1, 0.012, "3d3b35", (1, 0.9, 1.0, 1.1))
        for j in range(n):
            for k, (_, hi) in enumerate(bands):
                h = base + (k + 1) * row - hi + (0.1 if k == 2 else 0)
                m.instance("library", window_bay, e, (j + 0.5) * w, hi, -0.86, w, h)
            if not j:
                continue
            for lo, hi in bands:
                m.instance("rib", band_rib, e, j * w, lo, 0, 1, hi - lo)
        rail(m, e, 24.5, -0.35, "a09a8b")
    for x in (-22, 20):
        m.slab(x, 26.6, 1, 21, 3, 18, "cbc7ba")
        m.slab(x, 28.15, 1, 21.6, 0.2, 18.5, IVORY)
    m.slab(-12, 5.65, -37, 18, 0.83, 12, "bcae98")
    for x in (-19.5, -4.5):
        m.slab(x, -1.28, -41.4, 1.25, 13.1, 1.25, "a99c8a")
    portal(m, -12, -30.35, (0, -1), 0, 9)
    from detail import fascia

    fascia(m, -12, -43, 5.65, -1, "62", 18, 12, 0.61)
    for z in (-25, 25):
        if m.lod:
            m.slab(0, 25.6, z, 71.8, 1.17, 3.5, "8d8880")
            continue
        for x in range(-32, 33, 8):
            m.slab(x, 25.4, z, 7.8, 0.77, 3.46, "87847b")
            m.slab(x, 25.84, z, 7.97, 0.13, 3.59, "bdb6a7")
            for dx in (-2, 0, 2):
                m.slab(x + dx, 25.97, z, 1.63, 0.19, 2.65, "676763")
                # Flush roof grille strips have only an exposed upper face.
                for i in range(5):
                    t = z - 1 + i * 0.5
                    m.quad(
                        *(
                            m.axis.pt(x + dx + u, 26.09, t + v)
                            for u, v in ((-0.75, -0.045), (-0.75, 0.045), (0.75, 0.045), (0.75, -0.045))
                        ),
                        "a9a89f",
                    )


def window_bars(width, height):
    m = Mesh()
    e = Wall(0, 0, 1, 0)
    for t in (-0.5, -0.25, 0, 0.25, 0.5):
        e.box(m, t * width, 0, 0.2, 0.075, height, 0.1, "b0ada1")
    e.box(m, 0, -height / 2, 0.23, width + 0.15, 0.12, 0.47, "b1aa9b")
    return m


def humanities(m):
    from punched import row

    p = m.p
    n = m.n
    wall = "68564b" if n not in ("36", "37") else "54453e"
    h = 15.6 if n not in ("36", "37") else 18.9
    count = 4 if n not in ("36", "37") else 5
    m.block(p.difference(m.cut), -8, 3.85, wall)
    m.cores.append(p)
    m.block(p, 3.85, h, wall, ROOF)
    for e in edges(p):
        if e.w < 3:
            continue
        if e.w < 15:
            e.box(m, 0.24, h / 2, 0.37, 0.47, h, 0.74, IVORY)
            for k in range(count):
                e.box(m, e.w / 2, k * h / count, 0.22, e.w, 0.43, 0.56, IVORY)
            if n == "36":
                for k in range(count):
                    row(m, e, k * h / count + 1.35, 1.56, [(e.w * 0.53, e.w * 0.5)], "strip")
            continue
        bays = max(1, round(e.w / 6.45))
        w = e.w / bays
        for j in range(bays + 1):
            u = w * j
            bottom = 3.85 if m.cut.distance(geo.Point(e.xy(u))) < 0.65 else 0
            e.box(m, u, (h + bottom) / 2, 0.33, 0.45, h - bottom, 0.75, IVORY)
            m.piers.append(e.xy(u))
            if n in ("36", "37") and not m.lod:
                m.beam(e.pt(u, h - 1.45, 0.37), e.pt(u, h, 1.31), 0.39, 0.44, IVORY)
        for k in range(count):
            y = k * h / count
            if k or not m.cut.intersects(geo.LineString([e.xy(0), e.xy(e.w)])):
                e.box(m, e.w / 2, y + 0.17, 0.38, e.w + 0.23, 0.51, 0.87, IVORY)
            for j in range(bays):
                if n == "37" and k == 0 and (e.xy((j + 0.5) * w)[1] > 26):
                    continue
                if k == 0 and m.cut.intersects(geo.LineString([e.xy(j * w), e.xy((j + 1) * w)])):
                    continue
                u = (j + 0.5) * w
                width = w * (0.66 if k == count - 1 and n != "36" else 0.88)
                height = 1.14 if k == count - 1 and n != "36" else 1.76
                e.box(m, u, y + 2.36, 0.09, width, height, 0.15, "455e63")
                if m.lod:
                    continue
                size = round(width, 1), height
                m.instance(("bars", size), lambda size=size: window_bars(*size), e, u, y + 2.36, 0, 1, 1)
    m.block(p.buffer(1.45, join_style=2), h, h + 0.52, IVORY, ROOF)
    for e in edges(p.buffer(0.82, join_style=2)):
        rail(m, e, h + 0.52, 0)
    if n == "37":
        m.slab(-38.83, 9.48, 0, 0.94, 19, 26.4, "cecabe")
        m.slab(-39.42, 9.46, -3, 0.27, 18.86, 15, "54453e")
        for y in (7.6, 11.4, 15.2):
            m.slab(-39.62, y, -3, 0.47, 0.52, 15, IVORY)
            m.slab(-39.7, y - 1.64, -2.7, 0.19, 1.65, 9.7, GLASS)
        m.slab(35.45, 11.85, 11.45, 7.42, 23.7, 5.22, IVORY)
        pergola(m, [(-90.6, 443), (-86.8, 479.5)], 3.57)
    if n == "36":
        # rv-naver-2025-09-from249deg: the white stair tower is square above and
        # chamfered below, with a folded triangular soffit at the change.
        fold_tower(
            m, (-31.5, -26, 1.5, 15.3), (11.7, 15.2, 23.2), "dcdcd7", [1.3 + j * 3.78 for j in range(1, 5)]
        )
        portal(m, -31.73, 8, (-1, 0))
        stage(m, 2.54)
        return
    m.entry()


def fold_tower(m, box, levels, wall, sills, turn=False):
    """Stair tower, square above and chamfered below, with a folded soffit between."""
    from elevations import face
    from punched import row

    l, r, back, front = box
    low, high, top = levels
    way = -1 if turn else 1
    c, s = m.axis.c * way, m.axis.s * way

    def xy(x, z):
        return m.axis.xy(x * way, z * way)

    def pt(x, y, z):
        return m.axis.pt(x * way, y, z * way)

    cut = min(3.6, (front - back) * 0.62)
    a, b = (l, front - cut), (l + min(2.4, r - l), front)
    foot = geo.Polygon([xy(l, back), xy(r, back), xy(r, front), xy(*b), xy(*a)])
    m.block(foot, -8, high, wall)
    m.block(geo.Polygon([xy(l, back), xy(r, back), xy(r, front), xy(l, front)]), high, top, wall, ROOF)
    tip, A, B = pt(l, high, front), pt(a[0], low, a[1]), pt(b[0], low, b[1])
    m.quad(A, tip, pt(a[0], high, a[1]), A, wall)
    m.quad(B, pt(b[0], high, b[1]), tip, B, wall)
    m.quad(A, B, tip, A, "a5a6a2")
    side = Wall(*xy(l, back), -s, c, front - back)
    end = Wall(*xy(l, front), c, s, r - l)
    wide = r - l > 8
    for y in sills:
        row(m, side, y, 1.54, [((front - back) * 0.17, min(2.9, (front - back) * 0.28))], "strip")
        if y + 1.6 > high or wide:
            row(m, end, y, 1.54, [(u, 1.5) for u in ((5.2, r - l - 2.6) if wide else (4.3,))], "strip")
    if not m.lod:
        y = 0.9
        while y < top:
            for e, u in ((side, 0 if y > high else a[1] - back), (end, 0 if y > high else b[0] - l)):
                face(
                    m, e, 0 if e is side else u, u or e.w if e is side else e.w, y, y + 0.04, 0.012, "9b9c98"
                )
            y += 1.2


def ground_glare(m, e, l, r, d):
    """Paving mirrored in the foot of dark glass; it fades out at hip height."""
    from elevations import face

    face(m, e, l, r, 0.26, 1.35, d, "4d4f48", (1.1, 1.1, 0.5, 0.5))


def archive(m):
    # The raised reading pavilion sits on a planted one-storey archive podium.
    m.block(m.p, -8, 4.5, "62625e", "98988a")
    for e in edges(m.p):
        # Granite lintel, a course of grey brick, granite coping, then the rail.
        e.box(m, e.w / 2, 4.86, 0, e.w, 0.72, 0.42, "55483f")
        e.box(m, e.w / 2, 5.28, 0, e.w + 0.1, 0.14, 0.56, "85847e")
        rail(m, e, 5.34, 0, "8d9290")
        if e.w > 16:
            e.box(m, e.w / 2, 4.05, 0.28, e.w, 0.9, 0.5, "85847e")
            e.box(m, e.w / 2, 1.73, 0.15, e.w * 0.86, 2.98, 0.25, "2a3237")
            if not m.lod:
                ground_glare(m, e, e.w * 0.07, e.w * 0.93, 0.29)
            for i in range(2, int(e.w) - 1, 3):
                # The eastern porch has its own glazing and mullions.
                x, z = e.xy(i)
                dx, dz = x - m.axis.x, z - m.axis.z
                if dx * m.axis.c + dz * m.axis.s > 34 and -11 < dz * m.axis.c - dx * m.axis.s < 22:
                    continue
                e.box(m, i, 1.75, 0.3, 0.09, 2.98, 0.12, "4b4e50")
    m.slab(15, 3.46, -29.6, 34, 0.76, 4.4, "6b6b67")
    m.slab(32, 3.74, 4, 9, 0.56, 25, "6b6b67")
    portal(m, 35.24, 5.5, (1, 0), 0, 8.4)
    # Deep shade right under the stone band, and dark walls closing both ends.
    m.slab(35.3, 3.36, 5.5, 0.9, 0.3, 32.4, "232528")
    for z in (-9.4, 20.4):
        m.slab(35.35, 1.7, z, 1.0, 3.5, 2.6, "3a3a38")
    if not m.lod:
        for i in range(8):
            m.slab(35.47, 1.52, 1.3 + i * 1.2, 0.09, 3.04, 0.07, "5d625f")
    if m.lod:
        from elevations import distant_entry

        distant_entry(m, Wall(*m.axis.xy(35.24, 5.5), m.axis.s, -m.axis.c), 6.4, -0.22)
    for z in (-4.7, 15.7):
        # n-e3d484ae: glazing runs on beside the doors, under a tiled eave.
        m.slab(34.95, 1.75, z, 0.5, 3.4, 12, "262a2b")
        if not m.lod:
            # Reflections only in the panes beside the doors.
            m.slab(35.2, 1.85, 5.5 + (z - 5.5) * 0.66, 0.06, 2.9, 4.6, "26333a")
            from elevations import face

            sheet = Wall(*m.axis.xy(35.24, z), m.axis.s, -m.axis.c)
            ground_glare(m, sheet, -6, 6, 0)
            for y in (0.8, 1.3, 1.8, 2.3, 2.8):
                face(m, sheet, -6, 6, y - 0.018, y + 0.018, 0.03, "5d625f")
        m.slab(35.25, 0.06, z, 0.5, 0.3, 12, "5c5c58")
        for i in range(9 if not m.lod else 0):
            m.slab(35.24, 1.75, z - 6 + 1.5 * i, 0.1, 3.3, 0.09, "5d625f")
        m.slab(35.1, 5.42, z, 1.5, 0.2, 12.3, "424648")
        if not m.lod:
            pt = m.axis.pt
            for i in range(36):
                a, b = z - 5.95 + i * 0.334, z - 5.77 + i * 0.334
                foot, top = [pt(35.83, 5.5, v) for v in (a, b)], [pt(35.83, 5.67, v) for v in (a, b)]
                back = [pt(34.37, 5.5, v) for v in (a, b)], [pt(34.37, 5.67, v) for v in (a, b)]
                m.quad(*foot, *reversed(top), "4b4e50")
                m.quad(*top, *reversed(back[1]), "4b4e50")
                for j in (0, 1):
                    m.quad(foot[j], top[j], back[1][j], back[0][j], "4b4e50")
    # Broad stone fascia with three raised characters above the doors.
    m.slab(36.25, 4.12, 5.5, 0.5, 1.05, 25, "85847e")
    m.slab(36.3, 3.56, 5.5, 0.7, 0.12, 25.2, "5c5c58")
    name = Wall(*m.axis.xy(36.5, 5.5), m.axis.s, -m.axis.c)
    for i, ch in enumerate("奎章閣"):
        lettering(m, name, ch, 1.9 * (i - 1), 4.12, 0.05, 0.78, "2b2a28")
    m.slab(-20, 6.4, 16, 23, 4, 21, "938d82")
    m.slab(-20, 8.52, 16, 24, 0.37, 22, "5c5c55")
    for x in (-27, -21, -15):
        m.slab(x, 8.88, 16, 3.6, 0.55, 15, "799997")
    m.slab(6, 7.7, 0, 20, 6.4, 24, "525854")
    for x in (-6, 6, 18):
        for z in (-17, -7, 7, 17):
            column(m, x, z, 11, 0.88, "c1bdae")
    for y, h, w, d, col in [
        (10.2, 1.8, 33, 45, "635f59"),
        (11.1, 1.35, 32, 44, "36484b"),
        (12.36, 1.28, 33, 45, "746e65"),
        (14.3, 2.7, 31, 43, "38474b"),
    ]:
        p = m.rect(6, 0, w - 7, d - 7).buffer(3.5, quad_segs=6)
        m.block(p, y - h / 2, y + h / 2, col)
        if y == 14.3:
            for e in edges(p):
                for i in range(int(e.w)):
                    e.box(m, i, 14.3, 0.12, 0.12, 2.7, 0.26, "9a8f7c")
    for j in range(3):
        m.slab(6, 15.8 + j * 0.36, 0, 30 + 2 * j, 0.39, 46 + 2 * j, "625f56")

    # Hipped roof with both cambered rafters and swept corner eaves.
    def roofpoint(s, t, v):
        x, z = s * 18.5, t * 27
        ridge = 6 * t
        return m.axis.pt(
            6 + x * (1 - v),
            17.25 + 5.4 * v * v + 0.7 * (abs(s * t) ** 4) * (1 - v) ** 3,
            z * (1 - v) + ridge * v,
        )

    for side in range(4):

        def pt(u, v, side=side):
            s, t = [(u, -1), (1, u), (-u, 1), (-1, -u)][side]
            return roofpoint(s, t, v)

        steps = 12 if m.lod else 42
        for i in range(steps):
            a, b = 2 * i / steps - 1, 2 * (i + 1) / steps - 1
            for j in range(6):
                u, v = j / 6, (j + 1) / 6
                m.quad(pt(a, u), pt(b, u), pt(b, v), pt(a, v), "565754" if i % 2 else "595b58")
            m.beam(pt(a, 0), pt(b, 0), 0.85, 0.56, "484946")
            if not m.lod:
                w = 0.05 / (18.5 if side % 2 == 0 else 27)
                rows = []
                for j in range(7):
                    (x, y, z), (X, Y, Z) = pt(a - w, j / 6), pt(a + w, j / 6)
                    rows.append(((x, y, z), (x, y + 0.05, z), (X, Y + 0.05, Z), (X, Y, Z)))
                for low, high in itertools.pairwise(rows):
                    for k in range(3):
                        m.quad(low[k], low[k + 1], high[k + 1], high[k], "74736c")
        for j in range(6):
            m.beam(pt(1, j / 6), pt(1, (j + 1) / 6), 0.37, 0.42, "454944")
    # web-google-01: gables stand above the hipped ends, so the ridge runs long.
    for k in range(4):
        u, v = 0.55 + 0.45 * k / 4, 0.55 + 0.45 * (k + 1) / 4
        for s in (-1, 1):
            l, r = (6 + s * 18.5 * (1 - u), 17.3 + 5.4 * u * u), (6 + s * 18.5 * (1 - v), 17.3 + 5.4 * v * v)
            pt = m.axis.pt
            m.quad(pt(*l, -13.6), pt(*l, 13.6), pt(*r, 13.6), pt(*r, -13.6), "575855")
            for z in (-13, 13):
                m.quad(pt(l[0], 18.6, z), pt(*l, z), pt(*r, z), pt(r[0], 18.6, z), "a39b8e")
            for z in (-13.6, 13.6):
                m.beam(pt(*l, z), pt(*r, z), 0.4, 0.36, "454944")
            for i in range(19 if not m.lod else 0):
                m.beam(pt(*l, 1.5 * i - 13.5), pt(*r, 1.5 * i - 13.5), 0.075, 0.095, "74736c")
    m.slab(6, 22.85, 0, 0.52, 0.51, 27.6, "444743")
    for x, z, w, d in [(7, -24, 34, 5), (27, 3, 5, 32), (-18, -6, 12, 15)]:
        m.slab(x, 4.74, z, w, 0.47, d, "737e51")


def shutters():
    a = Mesh()
    a.box(0, 0.5, 0, 1, 1, 0.12, "5c554b")
    for i in range(15):
        y = (i + 0.15) / 15
        a.quad((-0.5, y, 0.075), (0.5, y, 0.075), (0.5, y + 0.043, 0.165), (-0.5, y + 0.043, 0.165), "8d8271")
    for s in (-1, 1):
        a.box(0.479 * s, 0.5, 0.12, 0.042, 1, 0.18, "7b7164")
    return a


def slat():
    a, e = Mesh(), Wall(0, 0, 1, 0)
    a.quad(e.pt(-0.5, 0, 0.715), e.pt(0.5, 0, 0.715), e.pt(0.5, 1, 0.715), e.pt(-0.5, 1, 0.715), "85796a")
    for u in (-0.5, 0.5):
        a.quad(e.pt(u, 0, 0.5), e.pt(u, 0, 0.715), e.pt(u, 1, 0.715), e.pt(u, 1, 0.5), "85796a")
    return a


def balcony():
    """Fin, mullion and transom of one bay, a unit wide."""
    a, e = Mesh(), Wall(0, 0, 1, 0)
    e.box(a, 0, 2, 0.58, 0.056, 3.49, 1.17, "b1ada3")
    e.box(a, 0.5, 2, 0.29, 0.024, 3.4, 0.19, "c2c0b9")
    e.box(a, 0.5, 2.96, 0.29, 1, 0.075, 0.19, IVORY)
    return a


def linked_front(m, e, u, v):
    """039/web-naver-01 and 02: a glazed link over the stair between two wings.

    Returns True for the walls of the front slot and of the court behind it.
    Which side of the hall this is, and the depths, are estimates.
    """
    from elevations import face

    if not (-11 < u < 4.6 and v > 25) or v > 46:
        return False
    pane, line = "5b737a", "c9cbc4"
    solid = u < -10 and v > 40
    link = abs(v - 40) < 0.1
    if solid:
        # Raw concrete with one tall stair light.
        for k in range(5):
            face(m, e, e.w * 0.38, e.w * 0.62, 8.3 + 3.89 * k, 11.3 + 3.89 * k, 0.04, pane)
            if not m.lod:
                for t in (0.38, 0.5, 0.62):
                    e.box(m, e.w * t, 9.8 + 3.89 * k, 0.06, 0.07, 3, 0.12, line)
        return True
    face(m, e, 0.15, e.w - 0.15, 8.5, 26.3, 0.04, pane)
    if link:
        e.box(m, e.w / 2, 7.93, 0.16, e.w, 1.2, 0.32, "a9a598")
        if not m.lod:
            lettering(m, e, "ENGINEERING", e.w * 0.52, 8.0, 0.36, 0.62, "9c2a20")
    for k in range(0, 5, 2 if m.lod else 1):
        e.box(m, e.w / 2, 8.45 + 3.89 * k, 0.08, e.w, 0.34 if link else 0.2, 0.2, line)
        if not m.lod:
            e.box(m, e.w / 2, 9.5 + 3.89 * k, 0.07, e.w, 0.07, 0.12, line)
    if not m.lod:
        n = round(e.w / 1.5)
        for i in range(n + 1):
            u = min(max(0.05, i * e.w / n), e.w - 0.05)
            face(m, e, u - 0.04, u + 0.04, 8.45, 26.35, 0.13, line)
    return True


def passage39(m):
    return m.rect(-3, 29, 15, 19)


def research(m):
    # The aerial view shows a court behind the front range, so only a narrow
    # link crosses the stair. The front slot leaves a gap beside each wing.
    p = m.p.difference(m.rect(-3, 44, 15, 8)).difference(m.rect(-3, 30.5, 15, 10))
    from elevations import face

    foot = (
        m.p.buffer(-1.75, join_style=2)
        .difference(m.rect(11, -39, 39, 18))
        .difference(m.rect(-14, 40, 36, 17))
        .difference(passage39(m))
    )
    m.base(foot, 7.35)
    m.block(p, 7.35, 26.8, "8c887e", "94938c")
    for x in (-22, -8, 7, 23):
        for z in (-43, -35):
            column(m, x, z, 7.6, 0.59)
    # web-naver-02: past the top step the way runs under the link, over the open court
    # and under the main range. Its length and the glazed end are estimated.
    m.block(passage39(m), -8, 4.62, "aaa499", "d9d2c2")
    if not m.lod:
        # Concrete on the left with two small lights, columns off the middle of the way.
        m.slab(-10.35, 5.98, 29, 0.3, 2.74, 18.9, "8f8b82")
        for z in (36.2, 33.6):
            m.slab(-10.18, 6.2, z, 0.06, 0.9, 0.6, "2e3436")
        for x, z in ((-0.3, 36.4), (-0.3, 24.6), (-7.6, 24.6)):
            m.block(geo.Point(m.axis.xy(x, z)).buffer(0.5, quad_segs=3), 4.6, 7.4, "aaa79c")
    for x, z in ((-25, 34), (-16, 34), (-25, 44), (-16, 44), (-11.2, 44), (-11.2, 37.6), (5.0, 37.6)):
        column(m, x, z, 7.6, 0.59)
    # The front deck opens around the stair, which stays under the overhang.
    m.slab(-12, 4.35, 35.55, 34, 0.57, 4.1, "aaa499")
    for x, w in ((-19.1, 19.8), (3.15, 3.7)) if not m.lod else ():
        m.slab(x, 4.35, 38.45, w, 0.57, 1.7, "aaa499")
    for x, w in ((-19.9, 18.2), (3.2, 3.6)):
        m.slab(x, 4.35, 42.9, w, 0.57, 7.2, "aaa499")
        m.slab(x, 4.73, 45, w, 0.23, 2.7, "738554")
    # web-naver-01: a low doorway with its own sign left of the stair.
    low = Wall(*m.axis.xy(-15.2, 46.3), m.axis.c, m.axis.s)
    low.box(m, 0, 1.6, -0.2, 8.6, 5, 0.4, "4a5254")
    low.box(m, 0, 3.86, 0.35, 9, 1.5, 0.75, "a59b8c")
    portal(m, -15.2, 46.55, (0, 1), -0.32, 5.6)
    if not m.lod:
        lettering(m, low, "39", -3.55, 3.86, 0.76, 0.68, "2c2c2d")
        lettering(m, low, "ENGINEERING", 0.95, 3.86, 0.76, 0.5, "b3261c")
    m.slab(9, 4.28, -38, 42, 0.58, 17, "b5aea2")
    m.slab(10, 4.63, -44, 39, 0.18, 3, "809569")
    for e in edges(p):
        x, z = e.xy(e.w / 2)
        a = m.axis
        u, v = (x - a.x) * a.c + (z - a.z) * a.s, (z - a.z) * a.c - (x - a.x) * a.s
        if e.w < 3 or linked_front(m, e, u, v):
            continue
        east = u > 26 and e.w > 9
        if east or (u < -26 and v > 30) or (abs(v) > 43 and e.w < 18):
            # Weathered battens from floor to parapet, framed in raw concrete.
            shade, concrete = "85796a", "c6c2b8"
            e.box(m, e.w / 2, 17.05, 0.23, e.w, 19.4, 0.55, shade if m.lod else "5c554b")
            if (east and v < -30) or (e.w > 9 and v > 30 and not east):
                lettering(m, e, "39", e.w * 0.47, 24.4, 0.93, 1.66, IVORY)
            # The wings behind the first one have window strips between battens.
            strips = [e.w * t for t in (0.25, 0.5, 0.75)] if east and v > -30 else []
            for t in strips:
                e.box(m, t, 17.05, 0.4, 1.5, 19.4, 0.5, "d5d6d1")
                for k in range(5):
                    face(m, e, t - 0.6, t + 0.6, 8.3 + 3.89 * k, 10.4 + 3.89 * k, 0.67, "4f656e")
                    if not m.lod:
                        e.box(m, t + 0.1, 9.35 + 3.89 * k, 0.69, 0.06, 2.1, 0.06, "c9ccca")
            if not m.lod:
                n = round(e.w / 0.34)
                for j in range(n):
                    at = (j + 0.5) * e.w / n
                    if all(abs(at - t) > 0.86 for t in strips):
                        m.instance("slat", slat, e, at, 7.35, 0, 0.15, 19.4)
            for y in (7.55, 26.65):
                e.box(m, e.w / 2, y, 0.63, e.w + 0.82, 0.58, 1.4, concrete)
            for j in (0, e.w):
                e.box(m, j, 17, 0.66, 0.52, 19.7, 1.4, concrete)
            continue
        bays = max(1, round(e.w / 3.75))
        w = e.w / bays
        outside = abs(v) > 44 or abs(u) > 25
        if m.lod:
            for k in range(5):
                y = 7.35 + 3.89 * k
                m.quad(
                    e.pt(0, y + 0.45, 0.1),
                    e.pt(e.w, y + 0.45, 0.1),
                    e.pt(e.w, y + 3.75, 0.1),
                    e.pt(0, y + 3.75, 0.1),
                    "627478",
                )
            if outside:
                for j in range(bays):
                    u = (j + 0.32) * w
                    face(m, e, u - w * 0.175, u + w * 0.175, 7.35, 26.65, 0.56, "85796a")
            continue
        for k in range(5):
            y = 7.35 + 3.89 * k
            e.box(m, e.w / 2, y + 0.18, 0.64, e.w + 0.12, 0.4, 1.63, "c6c2b8")
            e.box(m, e.w / 2, y + 2, 0.12, e.w, 3.52, 0.21, "58717a")
            if outside:
                rail(m, e, y + 0.36, 1.36, "918677")
            for j in range(bays):
                m.instance("balcony", balcony, e, j * w, y, 0, w, 1)
                if outside:
                    center = (j + 0.31 + 0.36 * ((j + k) % 2)) * w
                    m.instance("shutter", shutters, e, center, y + 0.39, 1.08, w * 0.43, 3.39)
        e.box(m, e.w / 2, 26.98, 0.5, e.w + 0.2, 0.77, 1.92, "c6c2b8")
    for z in (-29, -1, 27):
        m.slab(15, 13.7, z, 4.5, 27.4, 5, "ccc6b7")
        m.slab(17.35, 14, z, 0.24, 24, 2, GLASS)


def welfare(m):
    p = m.p
    m.block(p, -8, 4.8, "b47d62")
    m.block(p, 4.8, 11.6, "d1bead", ROOF)
    tower = p.intersection(m.rect(1, 6.2, 51, 21.5))
    m.block(tower, 11.6, 23.8, "c9bfb0", ROOF)
    for e in edges(p):
        if e.w < 4:
            continue
        for y in (6.88, 9.68):
            e.box(m, e.w / 2, y, 0.12, e.w * 0.82, 1.05, 0.31, "525554")
        e.box(m, e.w / 2, 11.75, 0.04, e.w + 0.18, 0.36, 0.63, "bbab98")
    for e in edges(tower):
        if e.w < 2:
            continue
        bays = max(1, round(e.w / 2.55))
        w = e.w / bays
        for y in (13.7, 17.74, 21.78):
            e.box(m, e.w / 2, y, 0.11, e.w, 3.56, 0.24, "53656d")
            for j in range(bays):
                e.box(
                    m,
                    j * w,
                    y,
                    0.45,
                    (1.52, 0.42, 0.64, 1.11, 0.36)[(j + int(y / 4)) % 5],
                    3.9,
                    1.03,
                    "d8d2c6",
                )
                if not m.lod:
                    e.box(m, (j + 0.5) * w, y + 0.82, 0.29, w, 0.084, 0.17, IVORY)
            e.box(m, e.w / 2, y + 1.86, 0.52, e.w + 0.42, 0.49, 1.18, IVORY)
    m.slab(0, 24.22, 6.1, 49.5, 0.79, 22.6, "d9d0bf")
    m.slab(4, 25.47, 6, 15, 2.04, 9, "b1a79a")
    m.slab(-21.5, 6, -11, 7.3, 12.1, 11.65, "ba8267")
    m.slab(17, 3, -16.95, 12, 6, 0.46, "45545a")
    m.entry(8)


def museum70(m):
    # Upper masses carry green roofs with long skylights in the aerial view.
    stone, green = "cbc3b8", "54744c"
    m.block(m.p, -8, 5.45, stone, ROOF)
    # Forecourt looking east: a glazed slot between a blind wall and the drum.
    m.slab(-35.61, 2.47, -6.3, 0.55, 4.96, 16.5, "344049")
    for z in range(-14, 3, 4 if m.lod else 2):
        m.slab(-36, 2.26, z, 0.38, 4.51, 0.16, "ada499")
    # web-google-01/03: three bays; the doors fill only the middle one, between grey piers.
    portal(m, -36.32, -5.5, (-1, 0), 0, 6.6)
    for z in (-9.4, -1.6):
        m.slab(-36.5, 2.26, z, 0.9, 4.51, 0.8, "8f8d88")
    name = Wall(*m.axis.xy(-39.2, -6.5), -m.axis.s, m.axis.c)
    for i, ch in enumerate("박물관"):
        lettering(m, name, ch, 1.35 * (i - 1), 5.06, 0.05, 0.62, "9a7b45")
    if not m.lod:
        # One flat face of white-framed doors under the beam.
        for i in range(7):
            m.slab(-36.56, 1.52, -8.8 + i * 1.1, 0.1, 3.04, 0.11, "f0f1ee")
        for y in (0.12, 2.42, 3.06):
            m.slab(-36.57, y, -5.5, 0.08, 0.13, 6.7, "f0f1ee")
        for z, w in ((-12.1, 4.6), (0.2, 2.8)):
            m.slab(-36.1, 2.5, z, 0.36, 0.12, w, "e4e6e2")
        # Pair of handrails at the right-hand end of the landing.
        for z in (-0.7, 0.5):
            for y in (0.5, 0.92):
                m.slab(-38.5, y, z, 2.2, 0.05, 0.05, "55595a")
            for x in (-37.42, -39.58):
                m.slab(x, 0.45, z, 0.05, 0.98, 0.05, "55595a")
    m.slab(-36.87, 5.05, -6.5, 4.65, 1.13, 17.2, stone)
    m.slab(-36.9, 5.79, -6.5, 4.87, 0.4, 17.44, "4f4038")
    m.slab(-27.1, 5.39, -22, 17, 2.8, 15.6, stone)
    m.slab(-3, 7.3, -21, 32, 4.4, 17.2, "bdb5aa")
    for s in (-1, 1):
        m.span((-3, 9.5, -21 + s * 8.9), (-3, 11.6, -21), 0.3, 33, green)
    for x in (-18.9, 12.9):
        a, b, c = (m.axis.pt(x, 9.4, -29.6), m.axis.pt(x, 9.4, -12.4), m.axis.pt(x, 11.5, -21))
        m.quad(a, b, c, c, "bdb5aa")
    m.slab(-3, 11.75, -21, 26, 0.5, 2.6, "7fa0a6")
    m.slab(-2, 6.71, 15, 40, 3.4, 23, "c3bbb0")
    drum = geo.Point(m.axis.xy(-35.35, 9.02)).buffer(8.16, quad_segs=6 if m.lod else 16)
    m.block(drum, 0, 14.35, stone)
    m.block(drum.buffer(0.25), 14.35, 14.77, "6a6a62", green)
    for k in range(12):
        x = -35 + k * 4.25
        h = 8.7 + 5.65 * (1 - k / 12) ** 2
        tip = 8.7 + 5.65 * (1 - (k + 1) / 12) ** 2
        end = x + 4.25
        pt = m.axis.pt
        for z in (0.9, 17.1):
            m.quad(pt(x, 5, z), pt(end, 5, z), pt(end, tip, z), pt(x, h, z), stone)
        m.quad(pt(x, h, 0.9), pt(x, h, 17.1), pt(end, tip, 17.1), pt(end, tip, 0.9), stone)
        m.span((x, h + 0.15, 9), (end, tip + 0.15, 9), 0.32, 16.5, green)
        m.span((x, h + 0.68, 10), (end, tip + 0.68, 10), 0.88, 4, "55656b")
        if not m.lod:
            for y in range(2, int(h), 2):
                m.slab(x + 2.13, y, 0.86, 4.26, 0.025, 0.1, "a59d92")
    m.slab(16, 7.07, 9, 0.1, 3.66, 16.2, stone)
    if not m.lod:
        for k in range(1, 9):
            m.block(drum.buffer(0.033), k * 1.6, k * 1.6 + 0.026, "a59d92")
    m.slab(17, 6, -20, 15, 1.1, 9, "8d9796")


special = {
    "36": humanities,
    "37": humanities,
    "62": library,
    "103": archive,
    "70": museum70,
    "75": welfare,
    "34": engineering34,
    "39": research,
}


def stairs(m, x, z, w, h, run):
    count = max(2, round(h / 0.17))
    for k in range(count):
        rise = h * (k + 1) / count
        m.slab(
            x,
            rise / 2 - 0.15,
            z + (k + 0.5) * run / count,
            w,
            rise + 0.3,
            abs(run) / count + 0.015,
            {"39": "8c877e", "74": "7f6552"}.get(m.n, "bdb8ad"),
        )
        if m.n == "39":
            m.slab(x, rise + 0.017, z + (k + 0.5) * run / count, w, 0.044, abs(run) / count, "d7ceba")
    for s in (-1, 1):
        m.span((x + s * w / 2, 0.85, z), (x + s * w / 2, h + 0.85, z + run), 0.11, 0.1, "77756d")


def basement(m):
    if m.n == "55":
        return  # web-naver-01: the brick runs down into the planting.
    # A continuous lower course remains visible only on the downhill side.
    for e in edges(m.p):
        if e.w < 5:
            continue
        if not m.cut.is_empty and m.cut.intersects(geo.LineString([e.xy(0), e.xy(e.w)])):
            continue
        e.box(m, e.w / 2, -2.6, -0.38, e.w, 5.21, 1.04, "9c988d")
        bays = max(1, round(e.w / 4.1))
        for j in range(bays):
            u = (j + 0.5) * e.w / bays
            door = j == bays // 2 and e.w > 14
            e.box(m, u, -1.98 if door else -1.45, 0.19, 2.72, 2.95 if door else 1.43, 0.15, "43545a")
            if m.lod:
                continue
            e.box(m, u, -1.98 if door else -1.45, 0.31, 0.095, 2.94 if door else 1.43, 0.12, IVORY)
            e.box(m, u, -0.58 if door else -2.23, 0.52, 3.08, 0.16, 1.21 if door else 0.78, "c4bbaa")
            e.box(m, j * e.w / bays, -2.52, 0.24, 0.28, 5.04, 0.41, "aaa79d")
        e.box(m, e.w / 2, -3.6, 0.25, e.w, 0.32, 0.51, "b9b7ad")


def agriculture(m):
    # The survey ring includes the yard. Two white-roofed teaching bars
    # are linked at the ends, with an open roundel on the central paving.
    for side in (-1, 1):
        p = m.p.intersection(m.rect(side * 31.8, 0, 30.4, 69))
        m.base(p, 4.45, 1.27, True)
        m.facade(p, 4.45, 23.5, 5, "pier", "c3c0ae", "e5e3d8")
        m.block(p.buffer(0.34, join_style=2), 23.5, 24.1, IVORY, "e5e4dc")
        for z in (-19, 18):
            m.slab(side * 31.8, 25.35, z, 11, 2.6, 8, "c7c8bc")
            m.slab(side * 31.8, 26.78, z, 11.34, 0.27, 8.36, "f8f7ee")
        for i in range(6):
            m.slab(side * 32, 24.61, -9 + 3 * i, 6.5, 0.92, 1.9, "9a9e99")
    m.slab(0, -3.91, -7, 35, 8, 51, "c1bbae")
    for z in (-27, 14):
        m.facade(m.rect(0, z, 35, 6), 4.5, 8.7, 1, "glass")
        m.slab(0, 8.86, z, 35, 0.35, 6.55, IVORY)
        for x in (-12, 12):
            column(m, x, z, 4.55)
    c = geo.Point(m.axis.xy(0, -5))
    m.block(c.buffer(7), 0.09, 0.23, "8b9b77")
    m.block(c.buffer(5.4).difference(c.buffer(3.7)), 0.21, 0.69, "dbd6c6")
    m.block(c.buffer(2.64), 0.2, 0.55, "858b8b")
    m.entry(7)


def business(m):
    # Subtract the tower from the classroom wing so the dark face reaches the lobby.
    wing = m.p.intersection(m.rect(-9, -13, 97, 28))
    tower = m.rect(12, -11.45, 30, 32.9)
    # Drop the sliver left between the tower and the outline: it hid the lobby doors.
    wing = (
        wing.difference(tower.buffer(0.04, join_style=2)).buffer(-0.3, join_style=2).buffer(0.3, join_style=2)
    )
    m.block(wing.difference(m.cut), -9, 5.5, "b0ada4")
    m.facade(wing, 5.5, 21.5, 4, "ribbon", "aea99e", "c0bbb2")
    m.block(wing, 21.5, 22, IVORY, ROOF)
    low = m.p.intersection(m.rect(-4, 15, 40, 28))
    # The path enters from the east and reaches the lobby at its inner end.
    m.block(low.difference(m.cut), -10, 5.2, "b1aa9d")
    m.block(low, 5.2, 7.4, "c5c0b6", ROOF)
    for e in edges(low):
        for y in (6, 7):
            e.box(m, e.w / 2, y, 0.04, e.w + 0.1, 0.043, 0.095, "918d84")
    m.block(m.rect(12, -10, 24, 24).difference(m.cut), -8, 0, "878378")
    m.facade(m.rect(12, -10, 24, 24).difference(m.cut), 0, 5.26, 1, "shop", "72969c", "b1b6b2")
    m.slab(8, 2.63, -23.45, 20, 5.26, 3.05, "76979b")
    for x in range(-2, 19, 2):
        m.slab(x, 2.63, -25.04, 0.099, 5.26, 0.17, "c7c9c3")
    for x in (-0.8, 15.7):
        column(m, x, -26.82, 5.46, 0.65, "dbd8cc")
    portal(m, 7.4, -25.29, (0, -1), 0, 6.3)
    m.slab(8, -3.94, -26.2, 20, 8.15, 3.92, "afafa5")
    m.slab(7.4, 5.21, -26.5, 21.2, 0.26, 2.94, "cfcbbf")
    # web-google-01: black glass that mirrors the sky; the joints barely show.
    m.block(tower, 5.26, 31.3, "1d2734", "686d71")
    for e in edges(tower):
        if m.lod:
            continue
        for y in range(6, 32, 2):
            e.box(m, e.w / 2, y, 0.02, e.w, 0.035, 0.05, "252e3a")
        for j in range(2, 30, 2):
            e.box(m, j, 18.28, 0.02, 0.035, 26, 0.05, "252e3a")
    # Inclined limestone blade flanking the glass and the column-supported overhang.
    m.span((28.2, -7, -19), (25.4, 32.2, -19), 2.82, 15, "c6c3b9")
    m.slab(22, 15.8, -27.56, 9.4, 32.6, 1.85, "c0bdb5")
    for z in (-10, -3):
        column(m, 25.96, z, 5.45, 0.54, "e0dcd1")
    from precincts import entry, frontage

    x, z = m.axis.xy(5, 1)
    entry(m, frontage(m, x + m.x, z + m.z, 3.8, m.rect(12, -10, 24, 24).difference(m.cut)), 3.63, sign=False)
    portal(m, 24.35, -6, (1, 0), 0, 6)
    m.slab(25.84, 0.012, -6, 4, 0.16, 10, "b9b6ad")


def engineer_house(m):
    # SNU FIP facility1: gabled clerestory, glazing and V trusses.
    m.base(m.p, 4.9, 2.4)
    m.slab(0, 4.95, 0, 66, 0.45, 32.6, IVORY)
    pt = m.axis.pt
    for s in (-1, 1):
        for x, X in [(-32, -8), (-8, 8), (8, 32)]:
            m.quad(
                pt(x, 5, s * 13),
                pt(X, 5, s * 13),
                pt(X, 16, 0),
                pt(x, 16, 0),
                "7f868e" if x == -8 else "938e83",
            )
        if not m.lod:
            # Seams lie on top of the panel plane; grey-blue cells stay
            # below the glass threshold in the shared material.
            for j in range(1, 17):
                t = j / 17
                m.slab(0, 5.055 + 11 * t, s * (13.06 - 13 * t), 16, 0.046, 0.06, "93999f")
            for x in range(-7, 8, 2):
                m.span((x, 5.05, s * 13.05), (x, 16.05, s * 0.05), 0.052, 0.044, "91979c")
        for x in range(-32, 33, 2):
            m.span((x, 5, s * 13), (x, 16, 0), 0.11, 0.095, IVORY)
        for x in range(-30, 31, 6):
            support = -12.2 if s < 0 and -12 <= x <= 18 else s * 14.1
            if s < 0 and -6 <= x < 6:
                continue
            for sign in (-1, 1):
                m.span((x, -0.2, support), (x + sign * 2.65, 4.9, support), 0.36, 0.42, IVORY)
            if abs(x) > 8:
                m.span((x, 5.1, s * 13), (x, 8.4, s * 9.1), 0.12, 2.7, "c8d8db")
                m.span((x, 13.1, s * 3.7), (x + 3, 16, 0), 0.35, 0.28, IVORY)
                m.span((x + 3, 16, 0), (x + 6, 13.1, s * 3.7), 0.35, 0.28, IVORY)
        m.slab(0, 16.1, 0, 65, 0.4, 0.52, IVORY)
        m.quad(pt(32 * s, 5, -13), pt(32 * s, 16, 0), pt(32 * s, 5, 13), pt(32 * s, 5, 13), "435761")
        for j in range(-11, 12, 2):
            height = 11 * (1 - abs(j) / 13)
            m.slab(32.06 * s, 5 + height / 2, j, 0.18, height, 0.14, IVORY)
    m.slab(-1.2, 6.15, -15.3, 22, 0.55, 9.4, "d4d3c7")
    m.slab(-1.2, 5.84, -15.3, 21.6, 0.1, 9, "77736a")
    if not m.lod:
        # web-google-01: the doors stand clear between the middle two posts.
        for x in (-12.4, -5.5, 3.1, 10):
            m.slab(x, 2.6, -19.2, 0.34, 6.4, 0.42, "d9d8ce")
        # Red name over the doors, and the blue board on the kerb of the island.
        from detail import lettering

        head = Wall(*m.axis.xy(-1.2, -12.6), -m.axis.c, -m.axis.s)
        head.box(m, 0, 3.86, 0.05, 6.9, 0.86, 0.14, "e6e2d6")
        lettering(m, head, "ENGINEERING", 0, 3.86, 0.13, 0.46, "9c2f2b", flat=True)
        board = Wall(*m.axis.xy(2.8, -25.6), -m.axis.c, -m.axis.s)
        board.box(m, 0, 0.98, 0, 1.2, 2.36, 0.12, "2b5bbd")
        board.box(m, 0, -0.12, 0, 1.34, 0.3, 0.5, "1b3f86")
        lettering(m, board, "310", 0, 1.62, 0.07, 0.34, "f1f3f4", flat=True)
        for y, w in ((1.16, 0.8), (1.0, 0.56)):
            board.box(m, 0, y, 0.065, w, 0.05, 0.02, "f1f3f4")
    portal(m, -1.2, -12.37, (0, -1), 0, 6.54)
    m.doors.append(m.axis.pt(-1.2, 0, -12.37))


def science502(m):
    passage = m.rect(9, 0, 9, 34)
    # Turn into the transverse passage from the road facade (way-329398248).
    m.cut = m.cut.union(passage).union(m.rect(21, 6.6, 25, 9.6))
    base = m.p.difference(m.cut)
    m.block(base, -8, 6.8, "a9a9ad")
    for e in edges(base):
        if e.w < 9:
            continue
        e.box(m, e.w / 2, 3.2, 0.07, e.w * 0.79, 1.7, 0.21, "3c474d")
        for j in range(0 if m.lod else round(e.w * 0.395) + 1):
            e.box(m, e.w * 0.105 + j * 2, 3.2, 0.2, 0.09, 1.7, 0.08, "dfe0dc")
        for j in range(1, int(e.w), 4):
            if geo.Point(e.xy(j)).distance(geo.Point(-336 - m.x, 56 - m.z)) < 4 or m.cut.intersects(
                geo.Point(e.xy(j)).buffer(0.95)
            ):
                continue
            m.beam(e.pt(j, -0.65, 1.14), e.pt(j, 6.83, 0.29), 0.85, 0.65, "b7b7ba")
    m.facade(m.p, 6.8, 27.2, 6, "ribbon", "a88a6e", "a48667")
    for x in (-30.5, 30.5):
        for i in range(6):
            m.slab(x, 7.51 + 3.4 * i, 0, 1.41, 1.43, 29.1, "a88a6e")
            m.slab(x, 9.17 + 3.4 * i, 0, 1.17, 1.91, 27.4, "46555a")
    # The ramp from the road turns here; its far wall is a dark service front.
    m.slab(4.53, -0.7, 6.6, 0.05, 14.6, 9.4, "33383a")
    # Dark cornice and a set-back grey top floor.
    m.block(m.p.buffer(0.45, join_style=2), 27.2, 27.6, "45423f", ROOF)
    m.block(m.p.buffer(-3, join_style=2), 27.6, 30.6, "9b9ea0", ROOF)
    m.entry()


def history(m):
    """Raise the hall so its photographed lower lobby meets the survey plaza."""
    start = len(m.vertices)
    old = {k: len(v[1]) for k, v in m.instances.items()}
    storeys14(m)
    dy = 5.75
    m.vertices[start:] = [(x, y + dy, z) for x, y, z in m.vertices[start:]]
    for k, (_, tr, _, _) in m.instances.items():
        i = old.get(k, 0)
        tr[i:] = [(x, y + dy, z) for x, y, z in tr[i:]]
    m.doors = [(x, y + dy, z) for x, y, z in m.doors]


def storeys14(m):
    """14. The concrete box overhangs the lower west entrance; the glazed hall
    beside the stair closes under a cranked concrete beam (14-official)."""
    from detail import glazing
    from elevations import face

    concrete, brick, blade, steel = "bcb8b0", "6d574c", "846a5f", "37393a"
    base, top, floor = 6.8, 20.0, -5.75
    a = m.axis
    # Solid lower storeys, set back behind the west terrace.
    m.block(m.rect(2.2, 0, 50.4, 22.4), -12, base, concrete)
    m.block(m.rect(-25, 0, 5, 23), -12, -0.2, concrete, "b9ad98")
    m.block(m.rect(-24, 0, 9.6, 23.6), 2.95, base, concrete)
    m.facade(m.p.buffer(-1.3, join_style=2), base, top, 3, "brick", brick, "d9d6cc")
    # Terrace glass, box window and formwork vents on the short face.
    end = Wall(*a.xy(-23, -11.2), -a.s, a.c)
    face(m, end, 0.2, 22.2, -0.2, 2.95, 0.05, "5a7480")
    short = Wall(*a.xy(-28.8, -11.8), -a.s, a.c)
    face(m, short, 4, 20.6, 4.25, 5.35, 0.03, "7393a6")
    south = Wall(*a.xy(-23, 11.2), a.c, a.s)
    outline = ((0, 2.95), (26.5, 2.95), (38.5, 0.3))
    for (l, hl), (r, hr) in itertools.pairwise(outline):
        m.quad(
            south.pt(l, floor - 0.3, 0.1),
            south.pt(r, floor - 0.3, 0.1),
            south.pt(r, hr, 0.1),
            south.pt(l, hl, 0.1),
            "64828f",
        )
        m.quad(
            south.pt(l, hl, 0.12),
            south.pt(r, hr, 0.12),
            south.pt(r, base, 0.12),
            south.pt(l, base, 0.12),
            "d3d8d8",
        )
        m.beam(south.pt(l, hl, 0.3), south.pt(r, hr, 0.3), 0.62, 0.7, "cbc8c0")
    face(m, south, 38.5, 49.8, -4, base, 0.1, "4d626c")
    for u in (40, 44.4, 48.8):
        south.box(m, u, 1, 0.45, 0.8, 12, 0.8, "cbc8c0")
    face(m, south, 5, 25, 4.55, 6.1, 0.15, "4f646d")
    # Back wall towards the wood.
    north = Wall(*a.xy(27, -11.2), -a.c, -a.s)
    for y, Y in ((1.1, 3), (4.5, 6)):
        face(m, north, 3, 46, y, Y, 0.03, "5b737e")
    for side in (-1, 1):
        for k in range(3):
            m.slab(0, base + 4.4 * k, side * (m.d / 2 - 0.25), m.w + 0.3, 0.5, 2.3, "cfccc4")
        m.slab(0, top + 0.05, side * (m.d / 2 - 0.25), m.w + 0.3, 0.5, 2.3, "cfccc4")
        for i in range(37 if not m.lod else 0):
            m.slab(
                -27.2 + i * 1.51,
                (base + top) / 2,
                side * (m.d / 2 + 0.35),
                0.13,
                top - base - 0.4,
                0.95,
                blade,
            )
    if not m.lod:
        # Closer blades screen the north half of the short face.
        for i in range(13):
            m.slab(-27.7, (base + top) / 2 + 2.2, -11.2 + i * 0.95, 0.95, 8.6, 0.12, blade)
        for i in range(8):
            short.box(m, 4 + (i + 0.5) * 16.6 / 8, 4.8, 0.06, 0.06, 1.1, 0.08, steel)
        for u in (3, 8.7, 14.4, 20.1):
            short.box(m, u, 6.1, 0.02, 0.35, 0.35, 0.05, "2b2d2e")
        for u in (0, 2.2, 6.6, 11, 15.4, 19.8, 22.2):
            end.box(m, u, 1.4, 0.12, 0.12, 3.1, 0.16, steel)
        deck = Wall(*a.xy(-27.5, -11.4), -a.s, a.c)
        for y in (0.15, 0.4, 0.65, 0.95):
            deck.box(m, 11.4, y, -0.05, 22.8, 0.045, 0.045, "9ba1a2")
        for i in range(17):
            deck.box(m, i * 1.42, 0.37, -0.05, 0.05, 1.2, 0.05, "9ba1a2")
        for u in (17.4, 20.3):
            deck.box(m, u, -2.6, 0.02, 0.75, 0.75, 0.05, "26282a")
        for i in range(27):
            u = 0.1 + i * 1.47
            hi = 2.95 if u < 26.5 else 2.95 - (u - 26.5) * 2.65 / 12
            south.box(m, u, (floor + hi) / 2, 0.16, 0.08, hi - floor, 0.12, "8f9a9d")
        for y in (-3.8, -1.9, 0.2):
            south.box(m, 13, y, 0.15, 26, 0.07, 0.1, "8f9a9d")
        for i in range(1, 9):
            south.box(m, i * 2.9, 3.9, 0.15, 0.04, 1.3, 0.05, "8a9092")
    # Lower entrance under the corner of the box.
    f = Wall(*south.xy(3.6, 0.12), south.c, south.s)
    f.box(m, 0, floor + 1.35, 0.06, 6.4, 2.75, 0.14, steel)
    glazing(m, f, 5.8, floor, 0.16)
    f.box(m, 1.4, floor + 3.35, 1.25, 12.4, 0.34, 2.6, steel)
    m.doors.append(f.pt(0, floor, 0.16))
    portal(m, -22.9, -6.5, (-1, 0), -0.2, 4)
    # Open sixth-floor terrace behind columns, glass room at the north-west.
    m.block(m.rect(0, 0, 55, 23), top, top + 0.25, "cfccc4", "9c8a78")
    m.slab(-15, 21.95, 0, 22, 3.5, 18, "5d7682")
    m.slab(15, 21.95, -5, 16, 3.5, 7, brick)
    for x in (-3, 5.5, 14, 22.5, 26.6):
        for z in (-10.6, 10.6):
            m.slab(x, 22, z, 0.75, 3.6, 0.75, "c6c3bb")
    if not m.lod:
        for z in (-11.2, 11.2):
            for y in (20.75, 21.05, 21.35):
                m.slab(12, y, z, 31, 0.04, 0.04, "50575a")
        for x in range(-25, -4, 2):
            for z in (-9.05, 9.05):
                m.slab(x, 21.95, z, 0.09, 3.5, 0.12, steel)
    m.block(m.rect(0, 0, 59.5, 27.2), 23.7, 24.05, "bab7af", "8d918f")
    m.block(m.rect(0, 0, 59.9, 27.6), 24.05, 24.4, "98a2a5", "8d918f")


def memorial(m):
    m.block(m.p, -8, 14.6, "cfbcaa", ROOF)
    for e in () if m.lod else edges(m.p):
        for k in range(1, 8):
            e.box(m, e.w / 2, 2 * k, 0, e.w, 0.034, 0.09, "94887a")
        for k in range(1, int(e.w), 2):
            e.box(m, k, 7.3, 0, 0.039, 14.6, 0.096, "a99a8a")
    m.slab(15, 3, -6.7, 9, 6, 1.22, "41535b")
    m.slab(16, 6, -7.8, 10, 0.36, 3.1, BRASS)
    for x in (9, 15):
        m.slab(x, 3, -12, 0.3, 6, 0.3, BRASS)
    m.slab(12, 6, -12, 6.3, 0.4, 0.43, BRASS)
    for i, r in enumerate([1.5, 1.34, 1.26, 1.17, 1.08, 0.86, 0.58, 0.23]):
        m.block(
            geo.Point(m.axis.xy(12, -12)).buffer(r, quad_segs=2 if m.lod else 7),
            2 + i * 0.49,
            2.51 + i * 0.49,
            "525146",
        )
    # The door follows the tangent of the stone arc, opposite the courtyard.
    e = min(
        edges(m.p), key=lambda e: geo.LineString([e.xy(0), e.xy(e.w)]).distance(geo.Point(m.axis.xy(0, 16)))
    )
    u = e.w / 2
    m.doors.append(e.pt(u, 3.32, 0.64))
    e.box(m, u, 6.13, 0.24, 7.6, 5.99, 0.62, "283538")
    for j in range(-15, 16):
        if abs(j) > 7:
            e.box(m, u + j * 0.24, 6.13, 0.61, 0.1, 6.04, 0.31, "657175")
    for j in (-1, 0, 1):
        e.box(m, u + 1.75 * j, 4.84, 0.64, 0.11, 3.32, 0.16, IVORY)
    e.box(m, u, 3.17, 1.57, 8, 0.31, 3.8, "b9afa0")
    # web-google-01: black name board across the grille, bars above it, and a
    # pale tilted plate leading up to the sill.
    e.box(m, u, 6.95, 0.86, 6, 0.95, 0.2, "2a2a2c")
    if not m.lod:
        lettering(m, e, "근대법학교육백주년기념관", u, 6.95, 0.98, 0.42, "c9a254")
        for j in range(-7, 8):
            e.box(m, u + j * 0.24, 8.3, 0.61, 0.1, 1.7, 0.31, "657175")
        for j in (-0.5, 0.5):
            e.box(m, u + 1.75 * j, 4.4, 0.62, 0.09, 2.45, 0.1, "3b3c3a")
            e.box(m, u + 0.36 * j, 4.35, 0.75, 0.05, 0.7, 0.07, "c9cbc6")
        e.box(m, u, 5.68, 0.64, 3.5, 0.12, 0.16, IVORY)
        a, b, c, d = (
            e.pt(u + x, y, z)
            for x, y, z in ((-1.7, 3.12, 5.4), (1.7, 3.12, 5.4), (1.7, 3.36, 3.4), (-1.7, 3.36, 3.4))
        )
        m.quad(a, b, c, d, "dcdcd8")


BRASS = "514638"


def arts(m):
    from fronts import prism74, wing74

    wing74(m)
    # web-google-01: white wall with three deep slits right of the timber steps,
    # a long glazed wing falling back on the left.
    for i, e in enumerate(edges(m.p)):
        fx, fz = -e.s * m.axis.c + e.c * m.axis.s, e.c * m.axis.c + e.s * m.axis.s
        front, wing = fz < -0.9 and fx > 0, fz < -0.9 and fx < 0
        if front:
            continue
        elif wing:
            e.box(m, e.w / 2 + 1, 2.4, 0.06, e.w - 3, 4.1, 0.2, "3e5358")
            for j in range(0 if m.lod else 14):
                e.box(m, 2.6 + j * (e.w - 3.2) / 13, 2.4, 0.18, 0.09, 4.1, 0.14, "c9cdca")
            for y in (1.7, 3.2, 4.5) if not m.lod else ():
                e.box(m, e.w / 2 + 1, y, 0.18, e.w - 3, 0.07, 0.12, "c9cdca")
            continue
        else:
            slits = [(j, 1.2) for j in range(3, int(e.w), 5)]
        for u, w in slits:
            e.box(m, u, 3.5, 0.03, w, 3.5, 0.1, "33403f")
            for s in (-1, 1) if not m.lod else ():
                e.box(m, u + s * (w / 2 + 0.07), 3.5, 0.17, 0.16, 3.72, 0.36, "e0d5c3")
            if not m.lod:
                e.box(m, u, 5.33, 0.17, w + 0.3, 0.16, 0.36, "e0d5c3")
                e.box(m, u, 1.67, 0.17, w + 0.3, 0.16, 0.36, "e0d5c3")
    m.block(m.p.intersection(m.rect(0, 6, 43, 25)), 6.1, 13.4, "995d4d", ROOF)
    top = m.axis.pt(-4, 15, -1)
    ring = [m.axis.pt(x, 6.2, z) for x, z in [(-14, -10), (6, -10), (6, 8), (-14, 8)]]
    for a, b in zip(ring, ring[1:] + ring[:1]):
        m.quad(a, b, top, top, "577681")
        m.beam(a, top, 0.23, 0.24, IVORY)
        for step in range(1, 5):
            m.beam(tuple(x + (y - x) * step / 5 for x, y in zip(a, b)), top, 0.07, 0.08, "b3bdbc")
    prism74(m)
    stairs(m, -8, -17.5, 15, 2.45, 5)
    m.slab(-8, 3.95, -12.85, 10, 3.3, 0.73, "3b5358")
    portal(m, -8, -13.25, (0, -1), 2.45, 4.4)
    for x in (-13, -11.6, -4.4, -3) if not m.lod else ():
        m.slab(x, 3.95, -13.26, 0.1, 3.2, 0.12, "c9cdca")


def veterinary(m):
    m.base(m.p, 4.3, 0.74)
    m.facade(m.p, 4.3, 21, 5, "pier", "d1c6b0", "e4dfd2")
    m.top(m.p, 21)
    m.facade(m.rect(-28, 19, 8, 11), 0, 24, 6, "glass", "34777e", "537578")
    m.facade(m.rect(-22, 6, 8.5, 26), 6, 13.4, 2, "glass", "387e82", "3c6669")
    m.slab(-22, 5.72, 6, 9, 0.57, 26.4, IVORY)
    for side in (-1, 1):
        for k in range(4):
            y = 1.29 * (k + 1)
            m.slab(-38.53 + k * 3.35, y / 2, 6 + side * 6.51, 3.37, y + 0.6, 0.95, "b4a98e")
            m.slab(-38.53 + k * 3.35, y + 0.32, 6 + side * 6.51, 3.38, 0.16, 0.99, "728157")
    for j in range(29):
        rise = (j + 1) * 0.18
        m.slab(-40 + j * 0.46, rise / 2, 6, 0.49, rise, 12, "b6af9f")
    portal(m, -32.18, 19, (-1, 0), 0.95, 4.4)


def language(m):
    m.base(m.p, 3.95, 0.35)
    m.facade(m.p, 3.95, 16.25, 3, "brick", "613f35", "835948")
    m.top(m.p, 16.25)
    m.facade(m.rect(-9, 1.9, 8, 3), 5.6, 17.6, 3, "glass", "51727a", "536566")
    path = geo.LineString([m.axis.xy(-9, 2.5), m.axis.xy(8.3, 10.4)])
    bridge = path.buffer(2.16, cap_style=2)
    m.facade(bridge, 7.5, 11.45, 1, "glass")
    m.block(path.buffer(2.32, cap_style=2), 7.12, 7.5, IVORY)
    from precincts import entry, frontage

    f = frontage(m, 107, -742, 6)
    # The court is level with the datum: doors, piers and canopy all start there.
    entry(m, f, 4.45, depth=-0.85, verified=True)
    f.box(m, 0, 3.62, 0.96, 6.8, 0.47, 2.8, "543f32")
    for side in (-1, 1):
        f.box(m, side * 2.9, 1.7, 0.6, 0.6, 3.4, 1.5, "724535")
    from math import cos, pi, sin

    for i in range(14):
        a, b = i * pi / 14, (i + 1) * pi / 14
        m.beam(
            f.pt(3.18 * cos(a), 14.6 + 1.97 * sin(a), 0.89),
            f.pt(3.18 * cos(b), 14.6 + 1.97 * sin(b), 0.89),
            0.43,
            0.7,
            "80503c",
        )


def park(m):
    m.base(m.p, 4.1, 0.48)
    for k, w in enumerate((113, 79, 49, 29)):
        p = m.p.intersection(m.rect(-1, 0, w, 60))
        m.facade(p, 4.1 + 7.4 * k, 11.5 + 7.4 * k, 2, "glass", "292c2e", "1d2932")
    for x in (-9, 0, 9):
        tower = geo.Polygon([m.axis.xy(x + u, z) for u, z in [(-5, 1), (0, 9), (5, 1), (0, -6)]])
        m.facade(tower, 0, 34.4, 9, "glass", "1d2022", "161d23")
    for x in (-6, 0, 6):
        m.slab(x, 18.4, 8.7, 1.03, 32.2, 2.1, "1c262e")
    # Skirt of glass: steep front slope with hipped ends, seen from the drive.
    pt = m.axis.pt
    hi = [pt(-20, 13.6, 7), pt(14, 13.6, 7)]
    lo = [pt(-27, 6.6, 21), pt(21, 6.6, 21)]
    m.quad(lo[0], lo[1], hi[1], hi[0], "c3cfd2")
    for a, b, x, y in ((lo[0], hi[0], -27, -20), (hi[1], lo[1], 21, 14)):
        m.quad(pt(x, 6.6, 7), a, b, b, "c3cfd2") if x < 0 else m.quad(b, pt(x, 6.6, 7), a, a, "c3cfd2")
    for i in range(17 if not m.lod else 0):
        t = i / 16
        m.span((-27 + 48 * t, 6.72, 21), (-20 + 34 * t, 13.72, 7), 0.13, 0.13, IVORY)
    for j in range(1, 6 if not m.lod else 1):
        t = j / 6
        m.span(
            (-27 + 7 * t, 6.72 + 7 * t, 21 - 14 * t), (21 - 7 * t, 6.72 + 7 * t, 21 - 14 * t), 0.1, 0.1, IVORY
        )
    m.slab(-3, 6.5, 21, 48.4, 0.4, 0.4, IVORY)
    m.slab(-3, 4, 12, 39, 0.45, 16, "b8b6b0")
    portal(m, -3, 11.7, (0, 1), 4.2, 8)
    # Dark lobby front under the slope, well behind the eave.
    m.slab(-3, 6.26, 8, 30, 4.1, 7.25, "292c2e")
    for i in range(13 if not m.lod else 0):
        x = -18 + i * 2.5
        if abs(x + 3) > 4.5:
            m.slab(x + 1.25, 5.75, 11.64, 2.3, 2.7, 0.04, "2a3d47" if i % 3 else "1f2f38")
            m.slab(x, 6.0, 11.7, 0.1, 3.6, 0.12, "111416")
    for x in (-16, 16):
        column(m, x, 15, 9.68, 0.29, BRASS)


def gable(m, h):
    flip = m.d > m.w
    w, d = sorted([m.w, m.d], reverse=True)

    def pt(x, y, z):
        return m.axis.pt(z, y, x) if flip else m.axis.pt(x, y, z)

    for s in (-1, 1):
        r = w / 2 + 0.55
        t = s * (d / 2 + 0.73)
        m.quad(
            pt(-r, h, t),
            pt(r, h, t),
            pt(r, h + 3, 0),
            pt(-r, h + 3, 0),
            "a6593d" if m.n in ("931", "932", "933", "934", "935") else "554a43",
        )
        m.beam(pt(-r, h, t), pt(r, h, t), 0.28, 0.32, IVORY)
        m.quad(pt(s * r, h, -d / 2), pt(s * r, h, d / 2), pt(s * r, h + 3, 0), pt(s * r, h + 3, 0), m.wall)


def pitched(m):
    f = m.count
    h = 3.8 + 3.6 * (f - 1)
    m.block(m.p, -8, 0, "847d72")
    if m.n == "926":
        from elevations import face

        m.block(m.p, 0, h, "443830", ROOF)
        for e in edges(m.p):
            if e.w < 18:
                continue
            count = round(e.w / 3.54)
            w = e.w / count
            if m.lod:
                for j in range(count):
                    face(m, e, j * w + 0.35, j * w + 1.5, 0.8, h - 0.44, 0.05, "374649")
                continue
            for j in range(count):
                u = j * w + 0.88
                if geo.Point(e.xy(u)).distance(geo.Point(m.door)) < 2.65:
                    start = 3.66
                else:
                    start = 0
                face(m, e, u - 0.68, u + 0.68, start + 0.24, h - 0.28, 0.05, "2a2524")
                for k in range(int(start / 3.6), f):
                    y = k * 3.6
                    face(m, e, u - 0.57, u + 0.57, y + 0.76, y + 3.02, 0.08, "536974", (0.95, 1.1, 0.7, 0.55))
                    e.box(m, u, y + 2.54, 0.11, 1.12, 0.08, 0.14, "ada99c")
                    e.box(m, u, y + 0.62, 0.15, 1.32, 0.19, 0.42, "aba394")
                e.box(m, j * w + (w + 1.6) / 2, (h + start) / 2, 0.25, w - 1.66, h - start, 0.58, "4d3e33")
            e.box(m, e.w / 2, h - 0.09, 0.26, e.w, 0.27, 0.84, "958e83")
    else:
        m.facade(m.p, 0, h, f)
    gable(m, h)
    if m.n == "926":
        for k in range(f):
            m.slab(-16.4, 3.6 * k, 0, 3.5, 0.32, 8.3, IVORY)
            side = (-1) ** k
            m.span(
                (-18.32, 3.6 * k + 0.46, -3.3 * side),
                (-18.32, 3.6 * k + 4.06, 3.3 * side),
                1.37,
                0.41,
                "f0ede6",
            )
            for z in (-4, 4):
                m.slab(-16.9, 3.6 * k + 0.55, z, 4.15, 1.25, 0.35, "f1ede5")
                m.slab(-16.9, 3.6 * k, z, 4.15, 0.29, 1.55, IVORY)
            for i in range(0 if m.lod else 19):
                m.slab(-16.4, 3.6 * k + i * 3.6 / 19, (i - 9) * 0.36 * (-1) ** k, 2, 0.19, 0.41, IVORY)
        for z in (-4, 4):
            m.slab(-16.5, h / 2, z, 0.3, h, 0.36, IVORY)
    m.entry()


def finish(m):
    n = m.n
    if n == "39":
        # The first step stands three metres back from the road (web-naver-02):
        # steel rails on the left, a solid concrete parapet on the right.
        stairs(m, -4, 46.0, 10.4, 4.63, -8.4)
        m.span((1.3, 0.3, 46.0), (1.3, 4.93, 37.6), 1.25, 0.26, "aaa499")
        if not m.lod:
            m.span((-9.3, -0.15, 46.0), (-9.3, 4.48, 37.6), 0.4, 0.24, "aaa499")
        for y in (0.45, 0.68, 0.91, 1.14) if not m.lod else ():
            m.span((-9.3, y, 46.0), (-9.3, y + 4.63, 37.6), 0.05, 0.05, "8f9496")
        for i in range(7 if not m.lod else 0):
            m.slab(-9.3, 0.55 + i * 0.772, 46 - i * 1.4, 0.06, 1.2, 0.06, "8f9496")
        m.doors.append(m.axis.pt(-2.5, 4.63, 19.95))
        m.slab(-2.5, 6, 19.55, 9, 2.8, 0.43, GLASS)
        for x in (-5.5, -3.5, -1.5, 0.5):
            m.slab(x, 6, 19.95, 0.12, 2.76, 0.22, IVORY)
    if n == "220":
        # Lower street frontage, keep the mapped vehicle passage open.
        for e in edges(m.p):
            if e.w < 10:
                continue
            for i in range(2, int(e.w) - 1, 4):
                x, _ = e.xy(i)
                if x + m.x > 168 or m.cut.intersects(geo.LineString([e.xy(i - 2, 0.65), e.xy(i + 2, 0.65)])):
                    continue
                e.box(m, i, -1.67, -0.49, 4, 3.31, 1.22, "b2a998")
                e.box(m, i, -1.18, 0.21, 2.89, 1.24, 0.21, "516465")
                e.box(m, i, -1.18, 0.35, 0.09, 1.25, 0.14, IVORY)
                e.box(m, i, -1.91, 0.33, 3.38, 0.22, 0.61, IVORY)
        m.axis.box(m, 22.8, -0.14, 27, 5.4, 0.44, 6.7, "b6b2a8")
    if n == "62-1":
        m.slab(-20, 9.71, 0, 46, 0.08, 6, "8d8b84")
    if n in ("22", "23", "31", "35", "221"):
        h = 3.8 + (m.count - 1) * 3.6 + 0.24
        m.cap(m.p, h + 0.04, "728675" if n in ("22", "23", "30", "31") else "a5a195")
        for e in edges(m.p):
            if e.w < 21:
                continue
            if n in ("35", "221"):
                for j in range(4, int(e.w) - 3, 6):
                    m.beam(e.pt(j, h + 0.17, -6), e.pt(j, h + 1.32, -2), 0.18, 4.95, "42566a")
                    e.box(m, j, h + 0.44, -3, 0.24, 0.94, 0.21, "888c85")
            elif n == "22":
                for j in range(5, int(e.w) - 5, 11):
                    e.box(m, j, h + 0.65, -3.5, 3.6, 1.31, 2.3, "c2c6bd")
                    e.box(m, j, h + 1.33, -3.5, 2.67, 0.14, 1.7, "757f78")
            else:
                e.box(m, e.w / 2, h + 0.19, -2.4, e.w - 4, 0.36, 2.46, "839261")


special.update(
    {
        "200": agriculture,
        "59": business,
        "310": engineer_house,
        "502": science502,
        "14": history,
        "84": memorial,
        "74": arts,
        "85": veterinary,
        "137": language,
        "940": park,
        "926": pitched,
    }
)


def portal(m, x, z, normal, floor=0, width=4):
    # Glazed door pair on a wall with local normal (nx,nz). No curbside posts.

    nx, nz = normal
    a = m.axis
    e = Wall(*a.xy(x, z), a.c * nz + a.s * nx, a.s * nz - a.c * nx)
    # Only photo-located openings are exported; 303 is supplied separately
    # by the terrain survey and its two doors are still estimates.
    if m.n in ("58", "61", "65", "70", "86", "103", "152", "203", "301", "940") or (
        m.n == "59" and normal == (1, 0)
    ):
        m.doors.append(e.pt(0, floor, 0))
    from detail import CURTAINED

    back = "262422" if m.n in CURTAINED else "26292a" if m.n in ("103", "301", "940") else "31505b"
    e.box(m, 0, floor + 1.52, 0, width, 3.04, 0.34, back)
    # The later porch of 22 carries its number where this canopy would cut through.
    if m.n not in ("301", "70", "103", "151") and not (m.n == "22" and width == 2.1):
        e.box(m, 0, floor + 3.14, 0.39, width + 0.48, 0.21, 1.25, "a5a9a5")
    if m.lod:
        return
    from detail import bevel_box, glazing

    glazing(m, e, width, floor, 0.185)
    for u in (-width / 2, 0, width / 2):
        e.box(m, u, floor + 1.52, 0.2, 0.11, 3.04, 0.15, "ced2ca")

    for side in (-1, 1):
        bevel_box(m, e, side * (width / 2 + 0.094), floor + 1.52, 0.145, 0.17, 3.04, 0.46, 0.028, "7f8785")
    e.box(m, 0, floor + 0.045, 0.13, width, 0.09, 0.51, "a6aaa6")
    e.box(m, 0, floor + 2.48, 0.22, width, 0.051, 0.22, "485456")
    if width > 5:
        for u in (-width * 0.25, width * 0.25):
            e.box(m, u, floor + 1.51, 0.22, 0.083, 3, 0.13, "9eabaa")


def pharmacy(m):
    # Tile-clad rounded stair landing and a narrower penthouse.
    tile = "dfbea4"
    p = m.rect(0, -1, 14, 10).buffer(2.5, quad_segs=6)
    m.block(m.rect(0.7, -1, 14, 10), -8, 4, "987d69")
    # The door sits back between two tiled cheeks; the left one has its own light.
    portal(m, -5.5, 4, (0, 1), 0.89, 3.0)
    for x, w in ((-8.3, 2.2), (-2.75, 2.1)):
        m.slab(x, 1.0, 4.95, w, 6, 1.95, tile)
    m.slab(-5.5, 0.38, 5.45, 3.7, 1.02, 3.55, "bcaa94")
    for j in range(3):
        m.slab(-5.5, 0.73 - j * 0.16, 7.43 + j * 0.34, 3.65, 0.21, 0.37, "cfb89e")
    m.block(p, 4, 12.3, tile, ROOF)
    m.block(p.buffer(-1.65), 12.3, 15.45, "e1c6b2", ROOF)
    for e in edges(p):
        for y in (4.1, 8.1, 12.26):
            e.box(m, e.w / 2, y, 0.055, e.w + 0.06, 0.18, 0.23, "a7bcc2")
        if e.w < 2 or m.lod:
            continue
        for j in range(1, int(e.w * 2)):
            e.box(m, j * 0.5, 8.15, 0.006, 0.014, 8, 0.022, "bca28f")
    # web-google-01: the front bay is rounded, and its lights follow the curve.
    segs = 2 if m.lod else 5
    bay = m.rect(-4.2, 5.2, 5.4, 1.6).buffer(1.9, quad_segs=segs)
    m.block(bay, 4, 9.7, tile, ROOF)
    band = bay.buffer(0.04, quad_segs=5).intersection(m.rect(-4.2, 9.1, 12, 6.4))
    m.block(band, 5.35, 7.0, "33565a", underside=False)
    for e in edges(bay) if not m.lod else ():
        for y in (4.08, 5.1, 7.25, 9.6):
            e.box(m, e.w / 2, y, 0.05, e.w + 0.05, 0.16, 0.2, "a7bcc2" if y != 9.6 else "8f9ba0")
        x, z = e.xy(0)
        x, z = x - m.axis.x, z - m.axis.z
        if z * m.axis.c - x * m.axis.s > 5.9:
            e.box(m, 0, 6.17, 0.08, 0.09, 1.66, 0.12, "20282a")
            if e.w > 3:
                for u in (1.35, 2.7, 4.05):
                    e.box(
                        m,
                        u,
                        6.17,
                        0.08,
                        0.5 if u == 2.7 else 0.09,
                        1.66,
                        0.12,
                        tile if u == 2.7 else "20282a",
                    )
                e.box(m, e.w / 2, 5.9, 0.07, e.w, 0.07, 0.1, "20282a")
    for z in (-3, 1):
        for y in (6.1, 10.3):
            m.slab(-9.53, y, z, 0.16, 1.76, 3.65, "405b59")
    m.slab(4.6, 10.3, 6.52, 2.6, 1.7, 0.1, "385558")
    # Thin treads on two raking beams: the space below the flight stays open.
    for i in range(18 if not m.lod else 0):
        y = 1.02 + (i + 1) * 0.17
        m.slab(-3.1 + (i + 0.5) * 0.365, y - 0.13, 7.55, 0.38, 0.26, 2.2, "d0beab")
    m.slab(-2.9, 0.5, 7.55, 0.8, 1.5, 2.2, "bcaa94")
    for z in (6.42, 8.68):
        m.span((-3.1, 1.36, z), (3.47, 4.42, z), 1.1, 0.19, "f1dfcd")
    landing = geo.Point(m.axis.xy(5.9, 7.1)).buffer(2.8, quad_segs=2 if m.lod else 8)
    m.block(landing, 3.76, 4.1, IVORY)
    # A drum of rendered wall stands round the landing, open towards the flight.
    ring = landing.difference(landing.buffer(-0.2)).difference(m.rect(3.0, 7.5, 2.6, 2.2))
    m.block(ring.difference(m.p.buffer(-1.0)), 3.5, 5.2, "f0dccc")
    portal(m, 5.47, 6.55, (0, 1), 4.1, 2.6)
    column(m, 6.4, 7.9, 4, 0.42, "c9b8a4")
    # Curved gallery one floor above, turning the corner of the block.
    upper = p.buffer(1.25, quad_segs=segs).difference(p).intersection(m.rect(9.6, 4.4, 5.6, 7.4))
    m.block(upper, 7.9, 8.2, IVORY)
    lip = p.buffer(1.25, quad_segs=segs).difference(p.buffer(1.07, quad_segs=segs))
    m.block(lip.intersection(m.rect(9.6, 4.4, 5.6, 7.4)), 7.7, 9.25, "f0dccc")
    m.slab(8.62, 9.35, 0.9, 0.14, 2.3, 1.2, "33454a")


def economics(m):
    # The south-west roadway clips the survey corner. Keep the lobby behind the two overhangs.
    foot = m.p.intersection(m.rect(-1, -2, 46, 24))
    m.block(foot, -8, 6.8, "7e807c")
    for x in (-21, -15, -9, -3, 3, 9, 15):
        m.slab(x, 3.4, 10.06, 5.92, 6.77, 0.15, "516970")
        for i in (-2, 0, 2):
            m.slab(x + i, 3.4, 10.19, 0.11, 6.8, 0.14, "a8b2b1")
    portal(m, 10, 10.32, (0, 1), 0, 4.5)
    for x in (-21, -4, 17):
        column(m, x, 11.45, 7, 0.36, IVORY)
    for x, w, z, d in ((-16, 21, -0.7, 30), (13, 25, -1.4, 28)):
        wing = m.rect(x, z, w, d)
        m.block(wing, 6.8, 19.8, "999fa0", "797f7f")
        for e in edges(wing):
            dx, dz = e.xy(e.w / 2)
            rear = (dz - m.axis.z) * m.axis.c - (dx - m.axis.x) * m.axis.s < -10
            for k in range(1, 10 if not m.lod else 1):
                e.box(m, e.w / 2, 6.8 + 1.3 * k, 0.026, e.w, 0.045, 0.07, "717979")
            for j in range(1, round(e.w / 2) if not m.lod else 1):
                e.box(m, j * 2, 13.3, 0.026, 0.034, 13, 0.07, "737b7c")
            if rear or abs(e.w - d) < 0.1:
                for y in (14.4, 18):
                    e.box(m, e.w / 2, y, 0.086, e.w * 0.78, 1.54, 0.14, "435761")
                    for j in range(1, round(e.w * 0.78 / 2)):
                        e.box(m, e.w * 0.11 + j * 2, y, 0.18, 0.09, 1.57, 0.14, "b3b8b5")
    m.slab(-2.5, 12.35, -1, 7, 11.7, 24, "374f58")
    for y in (7, 10.8, 14.6, 18.4):
        m.slab(-2.5, y, 11.2, 6.3, 0.29, 1.3, "a2a7a4")
    for i in range(10):
        m.slab(1 + i * 0.66, 13.3, 13.36, 0.15, 13, 1.48, "d3d4d1")


def hillside_window():
    from elevations import face

    m = Mesh()
    e = Wall(0, 0, 1, 0)
    face(m, e, -0.36, 0.36, 1, 3.24, 0.06, "463e3b", (0.9, 1.0, 0.55, 0.45))
    face(m, e, -0.33, 0.33, 1.09, 3.02, 0.09, "72949c", (0.95, 1.1, 0.7, 0.6))
    e.box(m, 0, 2.1, 0.12, 0.023, 2.1, 0.1, "bdb5a6")
    e.box(m, 0, 1.05, 0.17, 0.74, 0.11, 0.44, "c3b8a5")
    return m


def skin_axis(m, f, u, d):
    x, z = f.xy(u, d)
    x, z = x - m.axis.x, z - m.axis.z
    return x * m.axis.c + z * m.axis.s, z * m.axis.c - x * m.axis.s


def hillside(m):
    from elevations import face

    # Approximate upper grade at each bay from the integrated site sections.
    h = m.count * 3.85
    m.block(m.p.difference(m.cut), -8, 3.85, "948476")
    m.block(m.p, 3.85, h, "a37560", ROOF)
    # web-naver-01: the lift tower stands two storeys over the wings.
    from precincts import entry, frontage

    f = frontage(m, m.x + m.door[0], m.z + m.door[1], 11)
    tower = Wall(*f.xy(3.46, 0.53), f.c, f.s)
    tower.box(m, 0, h / 2 + 3.5, -5.2, 8.46, h + 7, 10.4, "c9ab8a")
    tower.box(m, 0, h + 7.2, -5.2, 8.81, 0.45, 10.71, "d8c4a8")
    for j in range(7 if not m.lod else 0):
        y = 9.85 + j * 3.85
        face(m, tower, -2.96, -1.48, y, y + 1.7, 0.03, "56737e")
        tower.box(m, -2.22, y + 0.85, 0.06, 0.065, 1.7, 0.09, "b5a692")
    lettering(m, tower, "918", -2.22, h + 5.6, 0.12, 1.3, "f0ece0")
    for e in edges(m.p):
        if e.w < 1:
            continue
        # Only the long room fronts are tiled. The ends are plain beige render.
        end = e.w < 17 and not (m.lod and e.w < 3)
        bays = max(1, round(e.w / (5.4 if end else 3.5)))
        w = e.w / bays
        if end:
            face(m, e, 0, e.w, 3.85 if e.w > 9.5 and e.w < 13 else 0, h, 0.02, "cdae8d", (0.94, 0.94, 1, 1))
            if not m.lod:
                for k in range(1, m.count):
                    face(m, e, 0, e.w, k * 3.85 + 0.3, k * 3.85 + 0.33, 0.03, "a78c70")
        elif not m.lod:
            # Continuous beams and piers instead of one solid per room.
            for k in range(1, m.count):
                e.box(m, e.w / 2, k * 3.85 + 0.08, 0.08, e.w, 0.31, 0.6, "cfb393")
            for j in range(0, bays, 2):
                e.box(m, j * w + 0.17, (h + 3.85) / 2, 0.13, 0.29, h - 3.85, 0.54, "d6b899")
        for j in range(bays):
            u = (j + 0.5) * w
            dx, dz = e.xy(u, 1)
            a = m.axis
            x, z = (dx - a.x) * a.c + (dz - a.z) * a.s, (dz - a.z) * a.c - (dx - a.x) * a.s
            grade = max(0, min(13, 6.85 - 0.42 * z + max(0, abs(x) - 29) * 0.15))
            if z > 11 and x > 15:
                grade = 0 if x > 21 else 2.4
            wall = "83604f"
            for k in range(m.count):
                y = k * 3.85
                if not k and m.cut.intersects(geo.Point(e.xy(u)).buffer(w / 2)):
                    continue
                buried = y + 1.18 < grade + 0.42
                if m.lod:
                    if not buried and e.w > 3:
                        m.quad(
                            e.pt(u - w * 0.41, y + 1.2, 0.14),
                            e.pt(u + w * 0.41, y + 1.2, 0.14),
                            e.pt(u + w * 0.41, y + 2.95, 0.14),
                            e.pt(u - w * 0.41, y + 2.95, 0.14),
                            "50616a",
                        )
                    continue
                if not end:
                    face(m, e, u - w / 2, u + w / 2, y, y + 3.85, 0.03, "988e81" if buried else wall)
                if buried or (end and j % 2 and bays > 2):
                    continue
                # The windows flank a dark vertical panel between pairs.
                center = u + (0.08 if j % 2 == 0 else -0.08) * w
                m.instance("room918", hillside_window, e, center, y, 0, w, 1)
        e.box(m, e.w / 2, h, 0.15, e.w + 0.26, 0.48, 0.92, IVORY)
    m.top(m.p, h, False)
    # The hall runs on along the turning circle: four piers, tall lights on two
    # floors and a segmental crown. Its exact length on this side is estimated.
    from carving import carved, panes

    side = frontage(m, 555.6, -56.4, 14)
    hall = Wall(*f.xy(-9.92, 1.06), f.c, f.s)
    corner = (hall.x - side.x) * side.c + (hall.z - side.z) * side.s
    out = (hall.z - side.z) * side.c - (hall.x - side.x) * side.s + 0.4
    shape = geo.Polygon([side.xy(corner + q, d) for q, d in ((0, -0.3), (-15, -0.3), (-15, out), (0, out))])
    skin = Wall(*side.xy(corner - 7.5, out), side.c, side.s)
    bays = [(-4.95, 4.1), (-0.1, 4.1), (4.75, 4.1)]
    m.block(shape, -8, 0, "a89272")
    holes = [(skin, u, w, 4.25, 7.2, 0.5) for u, w in bays]
    # Below the two left lights the hall stands open: cars park between round
    # posts, with dark glass well behind. Its depth is estimated.
    holes += [(skin, *bays[2], 0.75, 3.45, 0.5), (skin, -2.5, 9.0, 0.02, 3.5, 3.6)]
    carved(m, shape, 0, 7.95, holes, "d4b897")
    for u, w in bays:
        panes(m, skin, u - w / 2, u + w / 2, 4.25, 7.2, 0.45, 1.37, "473c36", (5.0, 5.75, 6.5), "67818a")
    u, w = bays[2]
    panes(m, skin, u - w / 2, u + w / 2, 0.75, 3.45, 0.45, 1.37, "473c36", 2.7, "516571")
    if not m.lod:
        panes(m, skin, -6.9, 1.9, 0.1, 3.4, 3.5, 1.5, "3a3532", 2.6, "262a2b")
        face_floor = [skin.pt(u, 0.03, d) for u, d in ((-7, 0), (2, 0), (2, -3.6), (-7, -3.6))]
        m.quad(*face_floor, "9b9a95")
        for u in (-6.75, -2.5):
            column(m, *skin_axis(m, skin, u, -0.45), 3.6, 0.27, "cbb193")
    for i in range(4 if m.lod else 10):
        n = 4 if m.lod else 10
        u, v = (-5 + 9.6 * t / n for t in (i, i + 1))
        y, Y = (9.2 - 0.054 * (t + 0.2) ** 2 for t in (u, v))
        m.quad(
            skin.pt(u, 7.9, -0.5), skin.pt(v, 7.9, -0.5), skin.pt(v, Y, -0.5), skin.pt(u, y, -0.5), "c4a888"
        )
        m.quad(skin.pt(u, y, -0.5), skin.pt(v, Y, -0.5), skin.pt(v, Y, -1.6), skin.pt(u, y, -1.6), "b8a28b")
    # Two-storey glazed hall in a beige frame around the mapped door.
    # Three tall lights, with the door under the right-hand light.
    # The shallow segmental roof is set back behind the parapet.
    f = Wall(*f.xy(-4.85), f.c, f.s)
    sand = "d4b897"
    f.box(m, 1.0, -0.04, -2.47, 12.1, 15.92, 7.04, sand)
    count = 6 if m.lod else 12
    for i in range(count):
        u = -4.6 + 10.8 * i / count
        v = u + 10.8 / count
        y, Y = (9.23 - 0.045 * (t - 0.8) ** 2 for t in (u, v))
        m.quad(f.pt(u, y, 0.46), f.pt(v, Y, 0.46), f.pt(v, Y, -6), f.pt(u, y, -6), "b8a28b")
        m.quad(f.pt(u, 7.91, 0.46), f.pt(v, 7.91, 0.46), f.pt(v, Y, 0.46), f.pt(u, y, 0.46), sand)
        m.quad(f.pt(v, 7.91, -6), f.pt(u, 7.91, -6), f.pt(u, y, -6), f.pt(v, Y, -6), sand)
    for u in (-3.25, 0.8, 4.85):
        face(m, f, u - 1.71, u + 1.71, 4.01, 7.07, 1.07, "67818a")
        if not m.lod:
            for y in (4.01, 5.03, 6.05, 7.07):
                f.box(m, u, y, 1.12, 3.45, 0.085, 0.1, "473c36")
            for x in (-1.7, 0, 1.7):
                f.box(m, u + x, 5.54, 1.12, 0.09, 3.12, 0.1, "473c36")
    if not m.lod:
        for u in (-3.25, 0.8):
            face(m, f, u - 1.71, u + 1.71, 0.09, 3.27, 1.07, "516571")
            for y in (1.09, 2.17, 3.27):
                f.box(m, u, y, 1.12, 3.43, 0.08, 0.12, "463733")
            f.box(m, u, 1.66, 1.12, 0.09, 3.28, 0.12, "463733")
        for u in (-1.21, 2.82):
            f.box(m, u, 3.56, 1.08, 0.49, 7.12, 0.11, "895e49")
        face(m, f, -1.8, 2.9, 8.07, 8.23, 0.5, "554d44")
        entry(m, Wall(*f.xy(4.85, 1.35), f.c, f.s), 3.15, verified=True)


special.update({"141": pharmacy, "223": economics, "918": hillside, "67": dure, "64": communication})


def glass38(m):
    core = m.rect(0, 0, 61, 40)
    # Behind the round columns the lower floors are glass as well, dark under the soffit.
    m.block(core, -9, 0, "85867f")
    m.facade(core, 0, 4.7, 1, "shop", "3d5f68", "8f9a99")
    if not m.lod:
        m.block(core, 4.7, 5.3, "1f5a63")
    m.facade(core, 5.3, 8.2, 1, "glass", "2b7480", "7d8b90")
    for e in edges(m.p):
        for i in range(3, int(e.w), 8):
            x, z = e.xy(i, -0.84)
            if geo.Point(x, z).distance(geo.Point(m.door)) > 2.6:
                m.block(geo.Point(x, z).buffer(0.45, quad_segs=3 if m.lod else 6), -8, 8.3, IVORY)
    m.block(m.p, 8.2, 8.67, "adbabb")
    from precincts import skin

    skin(m, m.p, 8.67, 23.4, 4, "3fa3ad", "glass38", 2.8)
    for e in edges(m.p):
        for j in range(5):
            e.box(m, e.w / 2, 8.68 + j * 3.68, 0.17, e.w, 0.13, 0.4, "93a8a8")
    m.top(m.p, 23.4, False)
    portal(m, 3, -20.54, (0, -1), 0, 5.6)
    m.slab(3, 3.39, -23, 7, 0.25, 6, "afbebd")


special.update({"38": glass38})
