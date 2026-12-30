"""Things added to a finished wall: downpipes, bars, cooling units, the porch of 22.

Positions along the wall are estimates unless a photo is named.
"""

import shapely as geo
from detail import lettering
from elevations import BAYS, face, gable
from mesh import Mesh, Wall, edges

BEAM = "dbd8cb"


def cooler():
    m = Mesh()
    e = Wall(0, 0, 1, 0)
    e.box(m, 0, 0.5, 0.19, 1, 1, 0.34, "cfcfc8")
    face(m, e, -0.42, 0.2, 0.1, 0.9, 0.37, "5d6163")
    e.box(m, 0, -0.06, 0.19, 1.05, 0.08, 0.36, "6d7170")
    return m


def bars(n=16):
    m = Mesh()
    e = Wall(0, 0, 1, 0)
    for i in range(n):
        x = -0.5 + (i + 0.5) / n
        face(m, e, x - 0.0035, x + 0.0035, 0, 1, 0.2, "e4e1d6")
    for y in (0.02, 0.5, 0.96):
        face(m, e, -0.5, 0.5, y, y + 0.02, 0.205, "e4e1d6")
    return m


def humanities_walls(m):
    """02-official: bars at ground level. 03-official: pipes in the pier corners."""

    pitch, sill, head = BAYS[m.n][:3]
    base = 4.6 if m.n in ("5", "8") else 3.8
    h = base + 3.6 * (m.count - 1)
    for e in edges(m.p.simplify(0.035)):
        if e.w < 18 or gable(m, e):
            continue
        bays = max(1, round(e.w / pitch))
        w = e.w / bays
        for j in range(bays):
            if j % 3 == 1 and m.cut.distance(geo.Point(e.xy(j * w + 0.56))) > 0.8:
                m.beam(
                    e.pt(j * w + 0.56, -0.4, 0.26), e.pt(j * w + 0.56, h - 0.2, 0.26), 0.11, 0.11, "cfccc0"
                )
            spot = geo.Point(e.xy((j + 0.5) * w))
            if m.cut.intersects(spot.buffer(w / 2)) or spot.distance(geo.Point(m.door)) < w:
                continue
            if m.n not in ("5",):
                m.instance("bars", bars, e, (j + 0.53) * w, sill * base, 0, w * 0.84, (head - sill) * base)
        if m.n == "7":
            # rv-naver-2010-09: units in a row on the white band under the top floor.
            for i in range(round(e.w / 2.1)):
                if i % 5 != 4:
                    m.instance("cooler", cooler, e, 1.2 + i * 2.1, h - 3.6 - 0.62, 0.5, 0.84, 0.58)
            m.beam(e.pt(0.5, h - 3.78, 0.55), e.pt(e.w - 0.5, h - 3.78, 0.55), 0.07, 0.07, "a9aba6")


def porch22(m):
    """n-e438a79c: wide dark doors under a deep beam, left of a barred stair window."""
    from build import elevation
    from precincts import entry, frontage

    f = frontage(m, -77.9, 225.4, 9.7)
    x, z = f.xy(0, 1.5)
    grade = min(2.1, max(1.7, elevation(m.x + x, m.z + z) - m.grade()))
    top = grade + 2.72
    # The porch clears the floor band, which stands 0.75 m off the wall.
    f.box(m, 0, (grade + top) / 2 - 0.3, 0.5, 8.6, top - grade + 0.6, 1.0, "39424a")
    front = Wall(*f.xy(0, 1.0), f.c, f.s)
    face(m, front, -4.1, 4.1, grade, top, 0.02, "3f5058", (0.8, 0.9, 1.05, 0.9))
    f.box(m, 0, top + 0.62, 0.75, 9.6, 1.24, 1.5, BEAM)
    for u in (-4.55, 4.55):
        f.box(m, u, (grade + top) / 2 - 0.4, 0.75, 0.5, top - grade + 0.8, 1.5, BEAM)
    f.box(m, 0, grade - 0.35, 1.4, 9.6, 0.7, 1.6, "b9b7ae")
    if m.lod:
        return
    for i in range(9):
        u = -4.1 + i * 1.025
        front.box(m, u, (grade + top) / 2, 0.05, 0.07, top - grade, 0.09, "8f9694")
    front.box(m, 0, top - 0.42, 0.05, 8.2, 0.07, 0.09, "8f9694")
    lettering(m, f, "22동", 0.6, top + 0.62, 1.53, 0.95, "2f4fa3")
    entry(m, Wall(*f.xy(0, 0.94), f.c, f.s), 2.1, grade=grade, verified=True, sign=False)


def garage502(m):
    """rv-naver-2025-09: louvres, wall units and drainpipes over the service road."""
    for e in edges(m.p):
        if e.w < 20:
            continue
        for i in range(3, int(e.w) - 2, 8):
            if m.cut.intersects(geo.Point(e.xy(i)).buffer(1.6)):
                continue
            face(m, e, i - 1.3, i + 1.3, 5.25, 5.75, 0.05, "5d6163")
            for j in range(4):
                face(m, e, i - 1.3, i + 1.3, 5.3 + j * 0.115, 5.35 + j * 0.115, 0.08, "c9c9c6")
            if i % 16 == 3:
                m.instance("cooler", cooler, e, i + 0.4, 0.5, 0.3, 1.25, 0.95)
            m.beam(e.pt(i + 2.9, 0, 0.14), e.pt(i + 2.9, 27, 0.14), 0.12, 0.12, "8f8a76")


def fit_out(m):
    if m.n == "22":
        porch22(m)
    if m.lod:
        return
    if m.n in ("1", "2", "3", "5", "6", "7"):
        humanities_walls(m)
    elif m.n == "502":
        garage502(m)
    elif m.n == "16":
        from punched import cellar

        cellar(m, m.p.difference(m.cut))
    elif m.n == "25-1":
        slab = m.p.intersection(m.rect(0, -7.9, 72, 21.4))
        for e in edges(slab):
            for i in range(4, int(e.w) - 3, 9) if e.w > 20 else ():
                for j in range(5):
                    if (i + 3 * j) % 4 < 2:
                        m.instance("cooler", cooler, e, i, 5.0 + 3.64 * j, 0.05, 0.95, 0.65)
