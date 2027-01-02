"""Road clearances, bridge thresholds and the upper engineering precinct."""

import itertools
from math import cos, pi, sin

import shapely as geo
from detail import lettering
from elevations import LIME, STEEL, face
from fronts import ends312, undercroft300
from landmarks import portal
from mesh import Mesh, Wall, edges
from shapely.affinity import scale, translate


def path(m, streets, key):
    return translate(next(l for r, l in streets if r["id"] == key), -m.x, -m.z)


def service(m, streets):
    # 120. Keep the original grade sample. Only a small shed fits between
    # the road and the footway. Its shape and height are unverified.
    p = m.p
    for key, r in (("389629977", 4.05), ("424949441", 4.05), ("777628598", 1.55)):
        p = p.difference(path(m, streets, key).buffer(r))
    p = p.simplify(0.08).intersection(m.rect(0, 0, 17, 7))
    from outer import store120

    store120(m, p)


def fin():
    """Dark metal band between two strips of mirror glass, full height."""
    m = Mesh()
    m.quad((-0.5, 0, 0.16), (0.5, 0, 0.16), (0.5, 1, 0.16), (-0.5, 1, 0.16), "3f3e40")
    for u in (-0.5, 0.5):
        m.quad((u, 0, 0), (u, 0, 0.16), (u, 1, 0.16), (u, 1, 0), "2b2b2d")
    return m


def engineering300(m):
    """Mirror and dark bands run unbroken over a box carried on black columns.

    Magazine views of the plaza (review 15, no. 4). Plan dimensions estimated.
    The paving under the box is 178.6 m, its underside 183 m above sea level.
    """
    a = Wall(-m.x, -m.z, 1, 0)

    def rect(x, z, w, d):
        return translate(geo.box(x - w / 2, z - d / 2, x + w / 2, z + d / 2), -m.x, -m.z)

    box = rect(68.7, 993.5, 29.6, 37)
    core = rect(69.3, 992.7, 22.6, 29.2)
    deck, under, top, black = 4.43, 8.83, 27.1, "2f3032"
    m.block(core, -16, 0, "787774")
    m.facade(core, 0, deck, 1, "shop", "3a3f43", black)
    m.block(box, deck - 0.5, deck - 0.04, "8f8d87", "9b9891")
    m.facade(core, deck, under, 1, "shop", "2f3438", black)
    m.block(box, under, top, "9aa5aa", "6d7579")
    m.block(box.buffer(0.18, join_style=2), under - 0.2, under + 0.12, "55555a")
    for i, e in enumerate(edges(box)):
        bays = round(e.w / 1.62)
        pitch = e.w / bays
        for j in range(bays):
            width = (0.62, 0.86, 0.74, 0.98, 0.7)[(j * 3 + i) % 5]
            u = (j + 0.5) * pitch
            if m.lod:
                face(m, e, u - width / 2, u + width / 2, under, top, 0.05, "3f3e40", (1, 1, 1, 1))
            else:
                m.instance("300", fin, e, u, under + 0.02, 0.01, width, top - under)
        for k in range(1, 5):
            y = under + k * (top - under) / 5
            e.box(m, e.w / 2, y, 0.03, e.w, 0.07, 0.06, "4a5257")
        n = round(e.w / 7)
        for j in range(n):
            x, z = e.xy((j + 0.5) * e.w / n, -1.32)
            m.block(geo.Point(x, z).buffer(0.45, quad_segs=2 if m.lod else 3), -12, under, black)
        e.box(m, e.w / 2, top + 0.12, 0.03, e.w + 0.22, 0.3, 0.41, "4b4d50")
        if e.s < -0.5 or e.c < -0.5:
            lettering(m, e, "300", e.w - 2.4, top - 1.35, 0.24, 1.1, "e6e8e8")
    for i in range(3):
        a.box(m, 69, top + 0.95, 983 + i * 6, 11, 1.7, 4.5, "6f7375")
    for s in (-1, 1):
        a.box(m, 69 + s * 9, top + 0.9, 993.5, 0.12, 1.5, 30, black)
    # Oval pavilion: zinc sheets with standing seams over a glazed ground floor.
    zinc = "8e9092"
    oval = scale(geo.Point(a.xy(59.7, 1024.5)).buffer(1, quad_segs=6), 11.4, 13.8)
    sill, eave = 7.9, 11.7
    m.block(oval, -14, deck, "77787a")
    m.block(oval.buffer(-0.35), deck, sill, "4c6168")
    m.block(oval, sill, eave, zinc, "8b8e8c")
    for e in edges(oval):
        n = round(e.w / 0.66)
        for i in range(n if not m.lod else 0):
            m.instance("seam", seam, e, i * e.w / n, sill, 0, 1, eave - sill)
        for y in (deck + 0.1, sill - 0.06):
            e.box(m, e.w / 2, y, -0.25, e.w, 0.14, 0.24, black)
        for i in range(2):
            e.box(m, i * e.w / 2, (deck + sill) / 2, -0.27, 0.09, sill - deck, 0.2, black)
    # Link to the main box, and the plain metal porch beside the glazing.
    m.block(rect(63, 1011, 10, 9), -12, 8.2, zinc, "8b8e8c")
    m.block(rect(51.4, 1034.4, 5.4, 5), 0, 10.2, zinc, "8b8e8c")
    e = Wall(*a.xy(58, 1003), 0, 1)
    face(m, e, -3.1, 3.1, deck, deck + 3.5, 0.03, "3d5057")
    for u in (-3, -1, 1, 3):
        e.box(m, u, deck + 1.76, 0.09, 0.1, 3.5, 0.22, "bcb9b1")
    undercroft300(m)
    # Pedestrian deck and stairs are separate terrain meshes.


def seam():
    m = Mesh()
    m.quad((-0.02, 0, 0.05), (0.02, 0, 0.05), (0.02, 1, 0.05), (-0.02, 1, 0.05), "6e7072")
    m.quad((0.02, 0, 0), (0.02, 0, 0.05), (0.02, 1, 0.05), (0.02, 1, 0), "606264")
    return m


def curved_hall(m):
    """North end of 301: glazed vault, blind slate walls and a sloping glass skirt."""
    a = m.axis
    z0, z1, eave = -19.4, 15.6, 17.2
    teal, line = "35808f", "1f4048"
    # Blind panel box behind the skirt, with its two outer corners cut back.
    plan = [(49, z0), (58.2, z0), (59, z0 + 0.8), (59, z1 - 0.8), (58.2, z1), (49, z1)]
    m.block(geo.Polygon([a.xy(*q) for q in plan]), 5.2, eave, "5d6168", "cfd1cc")
    # Skirt section: eaves of the blind wall, lower edge, foot.
    skirt = [(58.4, 10), (67, 3.4), (67, -13)]
    for (x, y), (u, v) in itertools.pairwise(skirt):
        m.quad(a.pt(x, y, z0), a.pt(x, y, z1), a.pt(u, v, z1), a.pt(u, v, z0), teal if y > 5 else "3f7079")
    for z in (z0, z1):
        m.quad(a.pt(49, 5.2, z), a.pt(58.4, 10, z), a.pt(67, 3.4, z), a.pt(67, -13, z), teal)
        m.quad(a.pt(49, 5.2, z), a.pt(67, -13, z), a.pt(49, -13, z), a.pt(49, -13, z), teal)
        m.quad(a.pt(49, 5.2, z), a.pt(58.4, 5.2, z), a.pt(58.4, 10, z), a.pt(58.4, 10, z), "5d6168")
    # Round-headed glass front, standing forward of the wall on the skirt.
    zc, r, front = -0.7, 4.2, 62.4
    foot = 10 - (front - 58.4) / 8.6 * 6.6
    n = 6 if m.lod else 12
    arc = [(zc - r * cos(pi * i / n), eave + r * sin(pi * i / n)) for i in range(n + 1)]
    glass = "6c9f98"
    m.quad(
        a.pt(front, foot, zc - r),
        a.pt(front, foot, zc + r),
        a.pt(front, eave, zc + r),
        a.pt(front, eave, zc - r),
        glass,
    )
    for (z, y), (w, v) in itertools.pairwise(arc):
        m.quad(a.pt(front, eave, zc), a.pt(front, y, z), a.pt(front, v, w), a.pt(front, v, w), glass)
        m.quad(a.pt(-12.4, y, z), a.pt(front, y, z), a.pt(front, v, w), a.pt(-12.4, v, w), "5a929c")
        m.span((front, y, z), (front, v, w), 0.3, 0.42, line)
        if not m.lod:
            for i in range(1, 21):
                x = front - i * 74.8 / 21
                m.span((x, y + 0.03, z), (x, v + 0.03, w), 0.09, 0.09, "3f5358")
    for s in (-1, 1):
        z = zc + s * r
        m.quad(a.pt(58.9, foot, z), a.pt(front, foot, z), a.pt(front, eave, z), a.pt(58.9, eave, z), glass)
        m.slab(front, (foot + eave) / 2, z, 0.42, eave - foot, 0.3, line)
        m.slab(23, eave + 0.2, z + s * 0.12, 71, 0.44, 0.3, "b9bdb9")
    if not m.lod:
        for i in (-1, 0, 1):
            m.slab(front + 0.05, (foot + eave) / 2, zc + i * r / 2, 0.09, eave - foot, 0.09, line)
        for i in range(1, 8):
            y = foot + (eave - foot) * i / 7
            m.slab(front + 0.05, y, zc, 0.09, 0.08, 2 * r, line)
            for s in (-1, 1):
                m.slab((front + 59) / 2, y, zc + s * (r + 0.03), front - 59, 0.08, 0.08, line)
        for i in range(1, 12):
            t = pi * i / 12
            z, y = -cos(t), sin(t)
            inner = 0.45 if i % 2 else 0
            m.span(
                (front + 0.05, eave + y * r * inner, zc + z * r * inner),
                (front + 0.05, eave + y * r, zc + z * r),
                0.08,
                0.08,
                line,
            )
            if i % 2 == 0:
                for k in (0.45, 0.74):
                    m.span(
                        (front + 0.05, eave + k * r * sin(t - pi / 6), zc - k * r * cos(t - pi / 6)),
                        (front + 0.05, eave + k * r * y, zc + k * r * z),
                        0.08,
                        0.08,
                        line,
                    )
        # Raking mullions and purlins of the skirt.
        bays = 16
        for i in range(bays + 1):
            z = z0 + (z1 - z0) * i / bays
            m.span((58.4, 10.05, z), (67.03, 3.45, z), 0.11, 0.1, line)
            m.slab(67.05, -3.5, z, 0.12, 13.8, 0.1, line)
        for i in range(8):
            m.slab(58.4 + 8.6 * i / 7, 10.05 - 6.6 * i / 7, (z0 + z1) / 2, 0.1, 0.1, z1 - z0, line)
        for y in (1.2, -1.2, -3.6, -6, -8.4):
            m.slab(67.05, y, (z0 + z1) / 2, 0.12, 0.1, z1 - z0, line)
        for z in (z0 - 0.04, z1 + 0.04):
            for i in range(1, 8):
                x = 49 + i * 2.25
                top = 5.2 if x < 58.4 else 10 - (x - 58.4) / 8.6 * 6.6
                m.slab(x, (top - 9) / 2, z, 0.1, top + 9, 0.08, line)
            for y in (2.6, -0.1, -2.6, -5.4, -8.2):
                m.slab((49 + 67) / 2, y, z, 18, 0.1, 0.08, line)
    f = Wall(*a.xy(59, zc), a.s, -a.c)
    lettering(m, f, "301", 8.2, 15.1, 0.05, 1.05, "e8e8e4")
    lettering(m, f, "ENGINEERING", 14.3, 15.1, 0.05, 0.6, "b3282a")
    # Opaque plinth under the glass, down to the slope.
    m.slab(58.1, -11.42, (z0 + z1) / 2, 18, 5.4, z1 - z0 + 0.2, "777975")
    # Shared deck y=190.50 meets the west side of 301 (base y=193.20).
    # These access leaves are estimated. Do not add to photographed doors.
    landing = Wall(20.22 - m.x, 1072.5 - m.z, 0, 1)
    # Keep the whole joint closed along the oblique west wall. The deck
    # ends at x=19.9, and the next paved court starts at z=1083.2.
    landing.box(m, -3.05, -3, -1.45, 27.7, 0.6, 3.54, "a6a59d")
    landing.box(m, 0, -1.08, -0.67, 8.72, 3.24, 1.52, "44646e")
    for j in range(-4, 5):
        landing.box(m, j, -1.08, 0.17, 0.086, 3.24, 0.14, LIME)
    landing.box(m, 0, 0.64, 0.04, 9.44, 0.22, 1.67, "b4b3ac")
    landing.box(m, 0, -0.15, 0.21, 8.1, 0.11, 0.12, "b5bebc")
    if not m.lod:
        from detail import glazing

        glazing(m, landing, 4, -2.7, 0.27)
        landing.box(m, 8.47, -1.35, -0.97, 8.24, 2.7, 1.26, "4b6570")
        for j in range(6):
            landing.box(m, 4.48 + j * 1.58, -1.35, -0.26, 0.12, 2.7, 0.18, "a6b2b4")
        # Join the mapped western opening to up301 at y=190.40. The survey
        # fixes the position but does not show the doors or canopy in detail.
        west = Wall(19.8 - m.x, 1089.64 - m.z, 0, 1)
        west.box(m, 0, -3.08, -0.69, 9.4, 0.56, 2.66, "aba99e")
        west.box(m, 0, -1.09, -0.54, 8.15, 3.42, 1.72, "40616a")
        west.box(m, 0, 0.79, 0.82, 9.36, 0.36, 2.94, "c1c2ba")
        for u in (-4.12, -2.15, 2.15, 4.12):
            west.box(m, u, -1.09, 0.38, 0.15, 3.42, 0.23, "a8b4b6")
        for u in (-4.47, 4.47):
            west.box(m, u, -1.08, 1.82, 0.23, 3.4, 0.23, "939c9b")
        glazing(m, west, 4.18, -2.8, 0.38)
        west.box(m, 0, -0.26, 0.47, 8.25, 0.1, 0.13, STEEL)
        for j in range(1, 11):
            landing.box(m, -16.5 + j * 2.5, -2.696, -0.04, 0.023, 0.012, 0.77, "696f6c")


def bridge312(m):
    # The deck arrives at the short south return. Step the smaller wing
    # down towards the footbridge; avoid a pitched shed roof here.
    p = m.p
    # web-naver-01: white precast panels, twin blue-grey steel channels at every
    # floor, steel posts running past the parapet, brown sash only between the
    # posts of the long walls, and roofs that step down as railed terraces.
    from landmarks import rail
    from punched import row

    main = p.intersection(m.rect(-9, -4, 19, 34))
    low = p.difference(main).intersection(m.rect(0, 13, 60, 20.6))
    short = p.difference(main).difference(low)
    white, steel, floor = "d9d8d2", "858f99", 3.85
    m.block(p, -12, 0, "9b9992")
    for wing, levels in ((main, 6), (short, 4), (low, 3)):
        h = floor * levels
        m.block(wing, 0, h, white)
        m.block(wing, h, h + 0.06, white, "939d9a")
        for e in edges(wing):
            if e.w < 2.5:
                continue
            if wing is low and -e.s * m.axis.s + e.c * m.axis.c > 0.9 and e.w > 5:
                # Bridge side: a blank panel beside one window bay.
                ends312(m, e, levels, floor, white)
                for k in range(levels):
                    row(m, e, floor * k + 0.75, 2.05, [(2.9, 4.0)], "brown")
                if not m.lod:
                    e.box(m, 5.4, h / 2 + 0.5, 0.42, 0.36, h + 1, 0.46, "a3abb2")
                    rail(m, e, h + 0.66, 0, "8d9499")
                continue
            blank = e.w < 11
            bays = max(1, round(e.w / 6))
            for k in range(1, levels + 1):
                if m.lod:
                    e.box(m, e.w / 2, floor * k - 0.37, 0.13, e.w + 0.26, 0.8, 0.27, steel)
                    continue
                for y in (-0.62, -0.12):
                    e.box(m, e.w / 2, floor * k + y, 0.13, e.w + 0.26, 0.3, 0.27, steel)
                e.box(m, e.w / 2, floor * k - 0.37, 0.06, e.w + 0.1, 0.24, 0.12, "4c545b")
            if not m.lod:
                e.box(m, e.w / 2, h + 0.36, -0.1, e.w, 0.6, 0.2, white)
            if not blank:
                for k in range(levels):
                    row(
                        m,
                        e,
                        floor * k + 0.75,
                        2.05,
                        [((i + 0.5) * e.w / bays, e.w / bays - 1.5) for i in range(bays)],
                        "brown",
                    )
            if m.lod:
                continue
            rail(m, e, h + 0.66, 0, "8d9499")
            for y in range(1, levels * 4):
                if y % 4 and blank:
                    face(m, e, 0, e.w, y * floor / 4, y * floor / 4 + 0.035, 0.014, "a3a29c")
            for i in range(bays + 1):
                u = min(max(i * e.w / bays, 0.35), e.w - 0.35)
                e.box(m, u, h / 2 + 0.5, 0.32, 0.36, h + 1, 0.42, "a3abb2")
    m.slab(-1, 7.7, -6, 4, 39.6, 7, white)
    for k in range(6, 8):
        m.slab(-1, floor * k - 0.62, -6, 4.26, 0.3, 7.26, steel)
        m.slab(-1, floor * k - 0.12, -6, 4.26, 0.3, 7.26, steel)
    portal(m, 3.7, 14.83, (0, 1), 0, 5.9)
    # Level landing in front of the doors.
    m.slab(3.7, -0.6, 16.25, 6.6, 1.2, 2.5, "b9b7ae")
    lettering(m, Wall(*m.axis.xy(-1, -2.4), m.axis.c, m.axis.s), "312", 0, 25.05, 0.15, 0.9, STEEL)
    lettering(m, Wall(*m.axis.xy(1, -6), m.axis.s, -m.axis.c), "312", 0, 25.05, 0.15, 1.1, STEEL)
