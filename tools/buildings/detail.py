"""Fabrication details in metres. Repeated facade parts share one glTF prototype."""

import itertools
from math import cos, pi, sin

import shapely as geo
from mesh import Mesh, Wall, color, edges

# Strokes on a 4 by 6 grid. Characters are extruded, not slices from photographs.
STROKES = {
    "B": "0600303142333303 3344453606",
    "-": "0343",
    "S": "400003434606",
    "U": "00064640",
    "C": "40000646",
    "D": "00304145360600",
    "H": "0006 4046 0343",
    "L": "000646",
    "A": "06004046 0343",
    "F": "060040 0333",
    "T": "0040 2026",
    "O": "0040460600",
    "M": "0600234046",
    "0": "0040460600",
    "1": "112026 0636",
    "2": "004043030646",
    "3": "00404606 0343",
    "4": "000343 4046",
    "5": "400003434606",
    "6": "400006464303",
    "7": "004016",
    "8": "0040460600 0343",
    "9": "064640000343",
    "E": "40000646 0333",
    "N": "06004640",
    "&": "461120310305162644",
    "G": "400006464323",
    "P": "06003041423303",
    "I": "0040 2026 0646",
    "J": "4045360605",
    "K": "0006 400346",
    "W": "0016233640",
    "V": "002640",
    "R": "0600404303 2346",
}


# Strokes on a 10 by 10 grid for the Korean name stones.
HANGUL = {
    "관": "105053 3335 0565 8086 8393 272989",
    "정": "0050 3104 3164 8085 6282 466677786949383746",
    "도": "80101484 5458 0898",
    "서": "3009 3169 8089 5484",
    "동": "80202484 5457 0797 3829495968583838",
    "울": "2030413213203020 0494 4446 16868717 171989",
    "대": "41111747 6069 9099 6494",
    "학": "2040 0161 3324353433 8085 8393 178789",
    "교": "20808184 3537 6567 0797",
    "법": "0004444002 0242 5282 8085 16198986 1787",
    "전": "0050 2105 2145 5382 8086 171989",
    "문": "1080841410 0696 4648 181989",
    "언": "20100104153544413020 8085 5383 171989",
    "어": "20100206183846423020 8089 5585",
    "육": "302122336372716030 0494 3436 6466 178789",
    "박": "1014 4044 1242 1444 7075 7292 177779",
    "물": "1081831310 0494 4446 16868717 171989",
    "奎": "1282 404204 4284 2575 1787 0999 4549",
    "章": "4041 1181 2232 6263 0393 2474772724 2575 0898 4749",
    "閣": "0009 0040 4043 0141 0343 9099 5090 5053 5191 5393 4426 3565 6527 4578 3767693937",
    "국": "108084 0595 5557 178789",
    "제": "0050 3104 3164 6169 9099 5565",
    "보": "2025 7075 2272 2575 5558 0898",
    "근": "108083 0595 171989",
    "백": "1014 4044 1242 1444 6065 9095 6393 178789",
    "주": "1080 5014 5084 0696 5659",
    "년": "101555 7076 4272 4474 171989",
    "기": "105017 8089",
    "념": "101454 7075 4171 4373 1686891916",
    "악": "20100103144443413020 7075 7292 178789",
    "사": "3009 3169 8089 8595",
    "방": "1014 4044 1242 1444 7075 7292 466677786949383746",
    "범": "1014 4044 1242 1444 8085 5282 1686891916",
    "센": "2105 2145 6066 9096 4363 171989",
    "터": "50101858 1454 8089 5484",
    "화": "2040 0161 3324353433 3638 0868 8089 8495",
    "공": "108083 5457 0797 3829495968583838",
    "신": "3005 3165 8086 171989",
    "술": "4013 4173 0494 4446 16868717 171989",
    "연": "20100104153544413020 8085 5282 5484 171989",
    "구": "108084 0696 5659",
    "소": "4004 4184 5558 0898",
    "간": "105014 8085 8393 171989",
    "이": "20100106183846423020 8089",
    "식": "3005 3165 8085 178789",
    "당": "41111545 8085 8393 466677786949383746",
    "원": "3021234353615030 0565 3537 9087 7494 171999",
}


def lettering(m, frame, label, u, y, d, height, tint, *, flat=False):
    if m.lod:
        return
    for i, ch in enumerate(label):
        grid = 9 if ch in HANGUL else 6
        step = height / grid
        half = grid // 2 if grid == 9 else 2
        for line in (HANGUL.get(ch) or STROKES.get(ch, "")).split():
            pts = [
                frame.pt(
                    u
                    + (i - (len(label) - 1) / 2) * height * (1.15 if grid == 9 else 1)
                    + (int(x) - half) * step,
                    y + (grid / 2 - int(t)) * step,
                    d,
                )
                for x, t in zip(line[::2], line[1::2])
            ]
            for a, b in itertools.pairwise(pts):
                if flat:
                    # Painted strokes for signs only read from far below.
                    run = [(q[0] - frame.x) * frame.c + (q[2] - frame.z) * frame.s for q in (a, b)]
                    dx, dy = run[1] - run[0], b[1] - a[1]
                    t = step * 0.45 / max(1e-6, (dx * dx + dy * dy) ** 0.5)
                    m.quad(
                        frame.pt(run[0] - dy * t, a[1] + dx * t, d),
                        frame.pt(run[0] + dy * t, a[1] - dx * t, d),
                        frame.pt(run[1] + dy * t, b[1] - dx * t, d),
                        frame.pt(run[1] - dy * t, b[1] + dx * t, d),
                        tint,
                    )
                    continue
                start = len(m.indices)
                m.beam(a, b, step * 0.88, step * 0.65, tint)
                # The side of each stroke towards the wall is never seen.
                depth = [
                    sum(m.vertices[i][2] * frame.c - m.vertices[i][0] * frame.s for i in m.indices[k : k + 6])
                    for k in range(start, len(m.indices), 6)
                ]
                if depth:
                    k = start + 6 * depth.index(min(depth))
                    del m.indices[k : k + 6]
                # Nor are its two ends, a couple of centimetres across.
                way = [q - p for p, q in zip(a, b)]
                for k in range(len(m.indices) - 6, start - 1, -6):
                    along = [sum(m.vertices[i][j] * way[j] for j in range(3)) for i in m.indices[k : k + 6]]
                    if max(along) - min(along) < 1e-3 * sum(v * v for v in way) ** 0.5:
                        del m.indices[k : k + 6]


def bevel_box(m, e, u, y, d, w, h, t, r, col):
    # Chamfered perimeter, with the reveal permanently darker than the cap.
    r = min(r, w * 0.4, h * 0.4, t * 0.45)

    def ring(inset, z):
        return [
            e.pt(u + i * (w * 0.5 - inset), y + j * (h * 0.5 - inset), z)
            for i, j in ((-1, -1), (1, -1), (1, 1), (-1, 1))
        ]

    front = ring(r, d + t / 2)
    mid = ring(0, d + t / 2 - r)
    back = ring(0, d - t / 2)
    m.quad(*front, col)
    for j in range(4):
        k = (j + 1) % 4
        m.quad(front[j], front[k], mid[k], mid[j], col)
        m.quad(mid[j], mid[k], back[k], back[j], col)
        dark = tuple(round(v * 0.58) for v in color(col)[:3]) + (255,)
        m.colors[-2:] = [dark, dark]


def unitized(raised, first):
    # Photo 301: black pressure caps around three horizontal lites, recessed
    # spandrel, two continuous vertical slots on the canopy side.
    m = Mesh()
    for i, (lo, hi) in enumerate(((0, 0.27), (0.27, 0.635), (0.635, 1))):
        tint = ("5a7b95" if raised else "36495a") if not i else "7d9ebb"
        if first:
            tint = "98a2a6" if not i else "9aa5aa"
        m.quad((-0.5, lo, 0.025), (0.5, lo, 0.025), (0.5, hi, 0.025), (-0.5, hi, 0.025), tint)
        for j, factor in enumerate((0.88, 0.93, 0.74, 0.67)):
            m.colors[-4 + j] = tuple(round(c * factor) for c in color(tint)[:3]) + (255,)
        # Continuous dark horizontal beads along each tier of silver lites.
        # Hide the backs against the glass, keep a shadow below the sill.
        h = 0.022 if not i else 0.013
        m.quad((-0.5, lo, 0.107), (0.5, lo, 0.107), (0.5, lo + h, 0.107), (-0.5, lo + h, 0.107), "28323a")
        m.quad((-0.5, lo, 0.028), (0.5, lo, 0.028), (0.5, lo, 0.107), (-0.5, lo, 0.107), "252e32")
    m.box(-0.483, 0.5, 0.078, 0.034, 1, 0.14, "30393d" if first else "263039")
    return m


def skylight(m, f, length, width, y, rise, col="5a929c", steps=8):
    """Glazed barrel along the frame's own axis, on the roof at y."""
    n = 4 if m.lod else steps
    arc = [(-width / 2 * cos(pi * i / n), y + rise * sin(pi * i / n)) for i in range(n + 1)]
    for (d, h), (D, H) in itertools.pairwise(arc):
        a, b = -length / 2, length / 2
        m.quad(f.pt(a, h, d), f.pt(b, h, d), f.pt(b, H, D), f.pt(a, H, D), col)
        for u in (a, b):
            m.quad(f.pt(u, y, d), f.pt(u, h, d), f.pt(u, H, D), f.pt(u, y, D), col)
        if not m.lod:
            k = round(length / 2.6)
            for i in range(k + 1):
                u = a + i * length / k
                m.beam(f.pt(u, h + 0.03, d), f.pt(u, H + 0.03, D), 0.09, 0.09, "3f5358")
    if not m.lod:
        for d, h in arc[1:-1:2]:
            f.box(m, 0, h + 0.03, d, length, 0.07, 0.07, "3f5358")
    for s in (-1, 1):
        f.box(m, 0, y + 0.2, s * (width / 2 + 0.12), length, 0.44, 0.3, "b9bdb9")


def cooler(m, x, z, y, r=2.1):
    """Round cooling tower with a dark fan throat."""
    p = geo.Point(m.axis.xy(x, z))
    q = 2 if m.lod else 4
    m.block(p.buffer(r, quad_segs=q), y, y + 1.9, "c4c7c4", "c9ccc8")
    m.cap(p.buffer(r * 0.74, quad_segs=q), y + 1.93, "2f3436")
    if not m.lod:
        m.cap(p.buffer(r * 0.2, quad_segs=2), y + 1.96, "b4b8b5")
        m.slab(x, y + 1.97, z, r * 1.4, 0.03, 0.16, "8b908e")
        m.slab(x, y + 1.97, z, 0.16, 0.03, r * 1.4, "8b908e")


def tower_skin(m, tower, h, levels):
    from elevations import face

    first = m.n == "301"
    m.block(tower, 5.2, h, "2f3a42", "cfd1cc")
    for e in edges(tower.simplify(0.4)):
        if e.w < 0.6:
            continue
        n = max(1, round(e.w / (2.17 if first else 1.64)))
        w = e.w / n
        dy = (h - 5.2) / levels
        for k in range(levels):
            y = 5.2 + k * dy
            if m.lod:
                # The same three tiers of lites, with the dark caps left open.
                for lo, hi, tint in (
                    ((0.02, 0.98, "8f989c"),) if first else ((0.03, 0.25, "3f5768"), (0.29, 0.98, "6b87a1"))
                ):
                    face(m, e, 0, e.w, y + lo * dy, y + hi * dy, 0.13, tint, (1, 1, 1, 1))
                continue
            for i in range(n):
                raised = first or (i + 3 * k) % 11 > 1
                m.instance(
                    ("unit", raised),
                    lambda raised=raised: unitized(raised, first),
                    e,
                    (i + 0.5) * w,
                    y,
                    0.01,
                    w,
                    dy,
                )
            if not first:
                e.box(m, e.w / 2, y + 0.09, 0.12, e.w + 0.09, 0.14, 0.26, "8497a4")
        if m.lod:
            for i in range(1, n):
                face(m, e, i * w - 0.09, i * w + 0.09, 5.2, h, 0.17, "39434a", (1, 1, 1, 1))
        for u in (0, e.w):
            e.box(m, u, (h + 5.2) / 2, 0.12, 0.15, h - 5.2, 0.27, "4f5f65")


def engineering_entrance(m):
    from elevations import face
    from landmarks import portal

    # Main west entrance at the mapped 301 door, below the central glazing.
    e = Wall(*m.axis.xy(-44, -20.35), -m.axis.c, -m.axis.s)
    portal(m, -44, -20.35, (0, -1), 0, 13)
    for u in (-8.3, 8.3):
        e.box(m, u, 1.84, 0.09, 3.4, 3.72, 0.29, "323536")
    for u in (*range(-10, -6), *range(7, 11)):
        e.box(m, u, 1.86, 0.29, 0.064, 3.73, 0.16, "6a7071")
    # n-fdcaf4da: everything under the porch reads dark, with black posts by the doors.
    e.box(m, 0, 4.2, 0.12, 20, 1.9, 0.5, "2a2c2c")
    for u in (-6.75, 6.75):
        e.box(m, u, 1.84, 0.3, 0.42, 3.72, 0.4, "232525")
    if not m.lod:
        for u in (-5, -3, -1, 1, 3, 5):
            e.box(m, u, 1.14, 0.432, 0.056, 0.72, 0.087, "d6d6c8")
        # Black beam from the outer post back to the wall; the ends stay open.
        for u in (-8.9, 8.9):
            e.box(m, u, 3.82, 3.97, 0.5, 0.38, 5.49, "313a39")
    # Recesses run from the soffit to the parapet. Floor edges stop at each jamb.
    # The photograph counts eight lites between them, as wide as the porch roof.
    for u in (-9.66, 9.66):
        e.box(m, u, 31.76, 0.12, 1.89, 53.1, 0.37, "21303b")
        for side in (-1, 1):
            e.box(m, u + side * 0.92, 31.8, 0.46, 0.15, 53.2, 0.86, "34414b")
        for k in range(14):
            y = 5.2 + k * 3.8
            face(m, e, u - 0.8, u + 0.8, y + 0.135, y + 1.385, 0.4, "57717f")
            e.box(m, u, y + 1.38, 0.68, 1.84, 0.18, 1.15, "454b4e")
            e.box(m, u, y + 1.25, 1.22, 1.84, 0.5, 0.14, "30363a")
    for k in range(1, 14):
        y = 5.7 + k * 3.8
        face(m, e, -8.6, 8.6, y - 0.17, y + 0.17, 0.2, "3a4045")
    # Sloping glass canopy, eight lights wide, spreading towards the fascia.
    pt = m.axis.pt
    wall, eave = 8.72, 10.4
    hips = (
        [(-44 + s * eave, 4.48, -27.48) for s in (-1, 1)],
        [(-44 + s * wall, 8.41, -19.88) for s in (-1, 1)],
    )
    m.quad(pt(*hips[0][0]), pt(*hips[0][1]), pt(*hips[1][1]), pt(*hips[1][0]), "7d918b")
    for i in range(0, 9, 2 if m.lod else 1):
        x, X = -44 - eave + i * eave / 4, -44 - wall + i * wall / 4
        m.span((x, 4.59, -27.48), (X, 8.52, -19.88), 0.16, 0.11, "33444b")
        if i % 2 == 0:
            m.span((x, 4.15, -27.42), (x, 4.15, -20), 0.15, 0.14, "45565b")
    for j in range(1, 5):
        half = eave + (wall - eave) * j / 5
        m.slab(-44, 4.61 + 0.786 * j, -27.48 + 1.52 * j, half * 2, 0.09, 0.11, "364b51")
    # n-fdcaf4da: the glass folds down over both ends of the porch.
    for s in (-1, 1):
        a, b = pt(-44 + s * eave, 4.48, -27.48), pt(-44 + s * wall, 8.41, -19.88)
        c = pt(-44 + s * (eave + 0.35), 4.2, -19.88)
        m.quad(a, b, c, c, "7d918b")
        for p, q in ((a, b), (b, c), (c, a)):
            m.beam(p, q, 0.13, 0.13, "33444b")
    bevel_box(m, e, 0, 4.01, 7.17, 21.1, 1.07, 0.39, 0.071, "283639")
    for u in (-8.9, 8.9):
        m.beam(e.pt(u * 1.07, -1.2, 7.1), e.pt(u, 4, 6.66), 0.44, 0.44, "2a2b2b")
    lettering(m, e, "301", -3.75, 4.01, 7.43, 0.5, "e2e2da")
    lettering(m, e, "ENGINEERING", 0.85, 4.01, 7.43, 0.46, "d89b4a")
    for i in range(3):
        e.box(m, 0, -0.09 - 0.152 * i, 1.55 + i * 0.51, 12 + i * 0.43, 0.19, 3.17 + i * 0.56, "bab7ad")


# The renderer hangs bedroom curtains behind every pane of these halls, so their
# shared doors use a neutral dark tone that it does not read as glass.
CURTAINED = {str(n) for n in (*range(900, 907), *range(915, 920), *range(921, 927), *range(931, 937))}


def glazing(m, e, width, floor, d):
    """Pair doors at the centre, fixed sidelights in the wider vestibules."""
    if m.lod:
        return
    from elevations import face

    leaf = min(1.22, width / 2)
    for side in (-1, 1):
        for l, r in ((0, leaf), (leaf, width / 2)):
            if r - l < 0.12:
                continue
            left, right = sorted((side * l, side * r))
            face(
                m,
                e,
                left + 0.04,
                right - 0.04,
                floor + 0.12,
                floor + 2.49,
                d,
                "2d2f30" if m.n in CURTAINED else "46585f" if m.n in ("103", "301", "940") else "7197a4",
                (0.41, 0.54, 0.89, 0.62),
            )
            for y, h in ((1.07, 0.075), (1.2, 0.025)):
                face(m, e, left + 0.05, right - 0.05, floor + y, floor + y + h, d + 0.013, "bed2ce")
            e.box(m, (left + right) / 2, floor + 0.13, d + 0.031, r - l, 0.17, 0.055, "969f9e")
        if width / 2 > leaf + 0.12:
            e.box(m, leaf * side, floor + 1.26, d + 0.048, 0.085, 2.5, 0.096, "b5bcb9")
        for y in (0.86, 1.44):
            e.box(m, side * 0.22, floor + y, d + 0.071, 0.067, 0.067, 0.14, "5b6464")
        e.box(m, side * 0.22, floor + 1.15, d + 0.137, 0.051, 0.73, 0.064, "e2dfd4")
    e.box(m, 0, floor + 2.5, d + 0.035, width, 0.084, 0.08, "bdc2ba")


def fascia(m, x, z, y, direction, label, width, depth, h):
    if m.lod:
        return
    a = m.axis
    e = Wall(*a.xy(x, z), direction * a.c, direction * a.s)
    lettering(m, e, label, 0, y, 0.045, h, "343d40")
    # Recessed joints along the soffit and a drip edge under the front cap.
    e.box(m, 0, y - h * 0.68, -0.057, width, 0.045, 0.12, "797a75")
    for i in range(1, round(width / 1.55)):
        u = width * (i / round(width / 1.55) - 0.5)
        e.box(m, u, y - h * 0.68, -depth / 2, 0.029, 0.041, depth, "928d84")
