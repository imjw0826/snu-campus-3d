"""Road clearances, bridge thresholds and the upper engineering precinct."""

import itertools
from math import cos, pi, sin

import shapely as geo
from detail import lettering
from elevations import LIME, STEEL, face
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
    m.block(p, -8, 3.06, "9a9589", "70716c")
    m.block(p, 3.06, 3.26, "817f77", "767974")
    e = max(edges(p), key=lambda e: e.w)
    lettering(m, e, "120", e.w / 2, 2.25, 0.06, 0.38, "eee6d9")


def screen():
    m = Mesh()
    e = Wall(0, 0, 1, 0)
    face(m, e, -0.5, 0.5, 0, 1, 0.02, "44576a", (0.53, 0.68, 1.15, 0.86))
    for y in (0.01, 0.26, 0.51, 0.76):
        face(m, e, -0.5, 0.5, y, y + 0.016, 0.054, "29323b")
    e.box(m, -0.425, 0.5, 0.174, 0.15, 1, 0.35, "394552")
    m.quad((-0.37, 0, 0.36), (-0.23, 0, 0.07), (-0.23, 1, 0.07), (-0.37, 1, 0.36), "8797a1")
    face(m, e, 0.09, 0.32, 0, 1, 0.08, "708396", (0.32, 0.42, 0.95, 0.77))
    return m


def engineering300(m):
    # WGS84-derived footprint, world-aligned east pavilion. Dimensions
    # estimated from the two architectural views in review 4, figures 3,7.
    a = Wall(-m.x, -m.z, 1, 0)

    def rect(x, z, w, d):
        return translate(geo.box(x - w / 2, z - d / 2, x + w / 2, z + d / 2), -m.x, -m.z)

    box = rect(68.7, 993.5, 29.6, 37)
    core = rect(69.3, 992.7, 22.6, 29.2)
    m.block(core, -16, 0, "787774")
    m.facade(core, 0, 6.15, 1, "shop", "43505a", "363c42")
    m.block(box, 6.15, 24.45, "344555", "6d7579")
    m.block(box.buffer(0.18, join_style=2), 5.92, 6.25, "6d6863")
    for e in edges(box):
        bays = round(e.w / 1.37)
        for j in range(bays):
            u = (j + 0.5) * e.w / bays
            if not m.lod:
                m.instance("pressed-fin", screen, e, u, 6.18, 0.016, e.w / bays, 18.32)
            elif j % 2 == 0:
                face(m, e, u - 0.29, u + 0.29, 6.16, 24.45, 0.04, "7b888f")
        for i in range(round(e.w / 7)):
            x, z = e.xy((i + 0.5) * e.w / round(e.w / 7), -1.32)
            m.block(geo.Point(x, z).buffer(0.4, quad_segs=2), -12, 6, "373839")
        e.box(m, e.w / 2, 24.62, 0.03, e.w + 0.22, 0.42, 0.41, "6e7273")
    for i in range(3):
        a.box(m, 69, 25.44, 983 + i * 6, 11, 1.98, 4.5, "9ba09f")
        a.box(m, 69, 26.49, 983 + i * 6, 10, 0.13, 3.6, "676e70")
    # White oval volume within the rounded southern tip, clear of the bend.
    oval = scale(geo.Point(a.xy(59.7, 1024.5)).buffer(1, quad_segs=6), 11.4, 13.8)
    m.block(oval, -14, 3.3, "646e71")
    m.block(oval, 3.3, 9.1, "d8d8d1", "959692")
    for e in edges(oval):
        face(m, e, 0, e.w, 3.52, 4.47, 0.045, "657a83")
    m.block(rect(63, 1011, 10, 9), -12, 5.15, "515b62", "93989a")
    e = Wall(*a.xy(58, 1003), 0, 1)
    face(m, e, -3.1, 3.1, 0, 3.5, 0.03, "3d5057")
    for u in (-3, -1, 1, 3):
        e.box(m, u, 1.76, 0.09, 0.1, 3.5, 0.22, "bcb9b1")
    # Pedestrian deck and stairs are separate terrain meshes.


def curved_hall(m):
    # North atrium. Sweep a quarter-circle through the vertical section
    # between the street glazing and the recessed upper laboratory tower.
    a = m.axis
    z0, z1 = -19.5, 2.1
    section = [(67.15, -13), (67.15, -6.1), (67.15, -2.7), (67.15, 1.7)]
    for j in range(1, 11):
        t = pi * j / 20
        section.append((56.65 + 10.5 * cos(t), 1.7 + 12.2 * sin(t)))
    section.extend([(56.65, 17.5), (56.65, 21.4), (56.65, 24.5)])
    for k, ((x, y), (u, v)) in enumerate(itertools.pairwise(section)):
        m.quad(a.pt(x, y, z0), a.pt(x, y, z1), a.pt(u, v, z1), a.pt(u, v, z0), "4d969d" if k else "436e79")
        for z in (z0, z1):
            m.quad(a.pt(x, y, z), a.pt(u, v, z), a.pt(49, v, z), a.pt(49, y, z), "6599a3")
        if not m.lod:
            m.slab(x + 0.068, y + 0.06, (z0 + z1) / 2, 0.13, 0.12, z1 - z0, "2d4951")
            for j in range(13):
                t = z0 + (z1 - z0) * j / 12
                m.span((x + 0.07, y + 0.04, t), (u + 0.07, v + 0.04, t), 0.108, 0.106, "2b434b")
    # Opaque plinth behind the underside of the curved entrance, down to the slope.
    m.slab(58.19, -11.42, -8.7, 17.98, 5.4, 21.6, "777975")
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
        # Side wall of the curved hall seen across the deck.
        for j in range(9):
            x = 49.08 + j * 2.25
            top = 13.87 if x < 56.65 else 1.7 + 12.2 * (1 - ((x - 56.65) / 10.5) ** 2) ** 0.5
            m.slab(x, (top + 0.83) / 2, z0 - 0.06, 0.095, top - 0.83, 0.12, STEEL)
        for y in (1.73, 5.2, 8.7, 12.2):
            end = 56.65 + 10.5 * (1 - ((y - 1.7) / 12.2) ** 2) ** 0.5
            m.slab((49 + end) / 2, y, z0 - 0.07, end - 49, 0.17, 0.16, STEEL)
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
    m.slab(52.85, 24.53, -8.4, 7.78, 0.22, 21.4, "8a979a")
    m.slab(56.3, 18.53, 8.79, 25.33, 6.09, 13.7, "78828a")
    for height in (15.7, 17.52, 19.34, 21.23):
        m.slab(69.02, height, 8.76, 0.09, 0.052, 13.6, "56636c")
    for j in range(1, 7):
        m.slab(69.03, 18.5, 1.94 + j * 1.94, 0.086, 5.99, 0.047, "5c6972")
    m.slab(69.1, 18.8, 8.75, 0.22, 3.49, 11.8, "70777a")
    f = Wall(*a.xy(69.28, 8.2), a.s, -a.c)
    lettering(m, f, "301", 0, 19.9, 0.08, 1.63, LIME)


def bridge312(m):
    # The deck arrives at the short south return. Step the smaller wing
    # down towards the footbridge; avoid a pitched shed roof here.
    p = m.p
    main = p.intersection(m.rect(-9, -4, 19, 34))
    short = p.difference(main)
    m.block(p, -12, 0, "9b9992")
    for wing, levels in ((main, 6), (short, 4)):
        h = 3.85 * levels
        m.facade(wing, 0, h, levels, "ribbon", "d1d2ce", "999d9c")
        for e in edges(wing):
            if e.w < 4:
                continue
            for y in range(levels):
                e.box(m, e.w / 2, 3.85 * y + 0.28, 0.27, e.w + 0.29, 0.55, 0.7, "babdb9")
            if not m.lod:
                for i in range(0, int(e.w), 6):
                    e.box(m, i, h / 2 + 0.42, 0.46, 0.29, h + 0.84, 1.07, "dddeda")
        m.block(wing.buffer(0.28, join_style=2), h, h + 0.28, LIME, "939d9a")
    m.slab(-1, 12, -6, 4, 24, 7, "bfc1bf")
    portal(m, 3.7, 14.83, (0, 1), 0, 5.9)
    # Level landing in front of the doors.
    m.slab(3.7, -0.6, 16.25, 6.6, 1.2, 2.5, "b9b7ae")
    lettering(m, Wall(*m.axis.xy(-1, -2.4), m.axis.c, m.axis.s), "312", 0, 22.45, 0.15, 0.7, STEEL)
