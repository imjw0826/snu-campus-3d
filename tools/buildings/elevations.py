"""Measured footprint axes and estimated bay proportions from the stored campus views.
Local x follows the long survey axis unless the recorded box is rotated (30, 35).
"""

import shapely as geo
from detail import lettering
from mesh import Mesh, Wall, color, edges

LIME = "dedcd2"
STEEL = "474e52"
ROOF = "99988c"
# span, sill, head, solid fraction per jamb, backing, frame, glazing
BAYS = {
    "1": (6.25, 0.33, 0.78, 0.06, "604e47", "eceade", "497272"),
    "2": (6.1, 0.33, 0.78, 0.057, "5e4d46", "eceade", "497272"),
    "3": (6.55, 0.33, 0.78, 0.07, "5e4d47", "e9e6da", "456a6a"),
    "5": (6.57, 0.33, 0.78, 0.09, "584741", "ece9df", "45726f"),
    "6": (6.1, 0.36, 0.79, 0.069, "725a48", "ece6d8", "49696a"),
    "7": (6.72, 0.36, 0.79, 0.089, "664e40", "e6e2d6", "486665"),
    "9": (6.65, 0.32, 0.84, 0.055, "776356", "dcdcd4", "425961"),
    "10": (5.63, 0.29, 0.88, 0.048, "8a7161", "e6e2d7", "53696e"),
    "11": (6.1, 0.33, 0.84, 0.052, "875d47", "d6d1c1", "485d60"),
    "13": (6.32, 0.37, 0.82, 0.076, "796453", "cfcdc1", "40575d"),
    "15": (5.85, 0.14, 0.91, 0.03, "928f86", "c9c8be", "77949d"),
    "16": (4.53, 0.31, 0.79, 0.089, "cfd1d1", "dfe0de", "4a5b67"),
    "502": (6.75, 0.31, 0.8, 0.066, "bc8b6c", "a47760", "647177"),
    "16-1": (4.2, 0.13, 0.97, 0.02, "38434a", "343f43", "627c8b"),
    "17": (4.5, 0.32, 0.83, 0.16, "956954", "885d47", "475966"),
    "20": (4.08, 0.1, 0.93, 0.055, "5b4942", "b78964", "55717a"),
    "21": (5.45, 0.3, 0.86, 0.086, "85746a", "dedbd3", "4e6166"),
    "22": (6.37, 0.34, 0.84, 0.053, "917a69", "dbd8cb", "506568"),
    "23": (7.1, 0.33, 0.78, 0.07, "54443d", "e9e8e0", "48696b"),
    "24": (5.99, 0.33, 0.79, 0.032, "645047", "e4e3db", "637b81"),
    "25": (5.99, 0.33, 0.79, 0.032, "645047", "e4e3db", "637b81"),
    "26": (5.99, 0.33, 0.79, 0.032, "5f4c43", "e4e3db", "637b81"),
    "27": (5.99, 0.33, 0.79, 0.032, "6d564a", "e4e3db", "637b81"),
    "30": (5.65, 0.31, 0.89, 0.028, "ba6e4b", "e3e2da", "748c92"),
    "31": (5.4, 0.38, 0.78, 0.012, "dedfda", "d7dbd7", "394f5a"),
    "33": (5.93, 0.34, 0.87, 0.034, "b86c49", "dbd9d2", "61818b"),
    "35": (4.9, 0.09, 0.96, 0.018, "94948e", "d6d7d1", "718687"),
    # General structural proportions only. No dedicated photo of 60 or 63.
    "60": (2.87, 0.3, 0.88, 0.02, "c1bcb0", "d3cfc4", "3f525c"),
    "63": (5.8, 0.27, 0.85, 0.05, "d0d2cf", "e4e4de", "4f6b75"),
}
BRICK_HALLS = {"1", "2", "3", "5", "6", "7", "9", "10", "11", "13"}
SCIENCE = {"23", "24", "25", "26", "27"}


def gable(m, e):
    """End wall of a long hall. Survey outlines split the long sides into short
    collinear runs, so judge by direction instead of length."""
    if m.n in ("22", "30"):
        return e.w < 25
    return abs(e.c * m.axis.c + e.s * m.axis.s) < 0.7


def face(m, e, left, right, bottom, top, z, tint, light=(0.83, 0.94, 0.75, 0.57)):
    m.quad(e.pt(left, bottom, z), e.pt(right, bottom, z), e.pt(right, top, z), e.pt(left, top, z), tint)
    rgba = color(tint)
    for i, scale in enumerate(light):
        m.colors[-4 + i] = tuple(min(255, round(c * scale)) for c in rgba[:3]) + (255,)


def panel(n, variant):
    """One bay, in floor units. The wall closes the back of each return."""
    m = Mesh()
    e = Wall(0, 0, 1, 0)
    pitch, lo, hi, jamb, brick, trim, glass = BAYS[n]
    if variant == "clerestory":
        lo, hi, jamb = 0.4, 0.76, 0.168
    if variant == "curtain":
        lo, hi, jamb, brick, trim, glass = 0.05, 0.97, 0.013, "384754", "39464b", "52677a"
    if variant == "foyer":
        lo, hi, jamb, brick, trim, glass = 0.025, 0.95, 0.014, "364040", "b3b6af", "455c61"
    r = 0.5 - jamb
    # Pairs of punched lights in the old lecture halls, a narrow pivot
    # between fixed panes in the labs and deep stone reveals in social sciences.
    paired = variant == "clerestory" or (n == "5" and variant == "normal")
    if paired or (n in ("16", "502") and variant != "foyer"):
        if paired:
            r = 0.35 if variant == "clerestory" else 0.43
        mid = 0.13 if variant == "clerestory" else 0.05
        face(m, e, -0.5, 0.5, 0, lo, 0.19, brick, (0.64, 0.75, 1, 0.97))
        face(m, e, -0.5, 0.5, hi, 1, 0.19, brick, (0.91, 0.93, 0.67, 0.59))
        for a, b in ((-r, -mid), (mid, r)) if paired else ((-r, r),):
            face(m, e, a, b, lo, hi, 0.038, glass, (0.55, 0.89, 1, 0.51))
            for x in (a, b):
                m.quad(
                    (x, lo, 0.038),
                    (x, lo, 0.19),
                    (x, hi, 0.19),
                    (x, hi, 0.038),
                    "685951" if paired else "76716e",
                )
            m.quad((a, lo, 0.03), (b, lo, 0.03), (b, lo, 0.23), (a, lo, 0.23), trim)
            m.quad((a, hi, 0.03), (b, hi, 0.03), (b, hi, 0.2), (a, hi, 0.2), "504942")
            for t in (0.5,) if paired else (0.18, 0.82) if n == "16" else (0.42, 0.56):
                x = a + t * (b - a)
                face(m, e, x - 0.007, x + 0.007, lo, hi, 0.068, "acaba6")
            face(m, e, a, b, hi - 0.084, hi - 0.069, 0.069, "9d9f99")
        if paired:
            face(m, e, -mid, mid, lo, hi, 0.19, brick)
        for a, b in ((-0.5, -r), (r, 0.5)):
            face(m, e, a, b, lo, hi, 0.19, brick)
        if n == "16":
            for y in (0.15, 0.88):
                face(m, e, -0.5, 0.5, y, y + 0.013, 0.2, "908c87")
            face(m, e, -0.49, -0.481, 0, 1, 0.204, "888380")
        elif n == "502":
            face(m, e, -0.49, -0.477, 0, 1, 0.205, "926952")
        else:
            e.box(m, -0.463, 0.5, 0.32, 0.074, 1, 0.32, trim)
            e.box(m, 0, 0.9, 0.24, 1, 0.2, 0.36, trim)
        return m
    shade = 0.64 if n in ("17", "21", "60", "35") else 0.34
    band = 0.8 if n in BRICK_HALLS | SCIENCE else 0.895
    cap = 0.74 if n in ("5", "9", "10", "11", "21", "22", "23", "30", "33", "35", "60") else 0.49
    face(m, e, -r, r, lo, hi, 0.038, glass, (0.61, 0.91, 1.04, 0.63))
    face(m, e, -0.5, 0.5, 0, lo, 0.158, brick, (0.56, 0.61, 1, 0.92))
    face(m, e, -0.5, 0.5, hi, 1, 0.158, brick, (0.95, 1, 0.64, 0.55))
    for s in (-1, 1):
        x = s * r
        face(m, e, min(x, 0.5 * s), max(x, 0.5 * s), lo, hi, 0.158, brick)
        m.quad((x, lo, 0.038), (x, lo, 0.16), (x, hi, 0.16), (x, hi, 0.038), "4c4842")
    m.quad((-r, lo, 0.034), (r, lo, 0.034), (r, lo - 0.024, 0.29), (-r, lo - 0.024, 0.29), trim)
    m.quad((-r, hi, 0.034), (r, hi, 0.034), (r, hi, 0.18), (-r, hi, 0.18), "504e4a")
    lites = 3 if n in ("17", "20", "21", "23", "60") or variant == "clerestory" else 4
    for i in range(1, lites):
        x = -r + 2 * r * i / lites
        face(m, e, x - 0.007, x + 0.007, lo, hi, 0.074, "a8aca4" if n not in ("17", "31", "16-1") else STEEL)
    face(m, e, -r, r, hi - (hi - lo) * 0.26, hi - (hi - lo) * 0.26 + 0.015, 0.078, "abb1ae")
    if n != "31":
        t = (0.42 if n in BRICK_HALLS else 0.31) / pitch
        face(m, e, -0.5, -0.5 + t, 0, 1, shade, trim, (0.9, 1, 1, 0.87))
        for u in (-0.5, -0.5 + t):
            m.quad((u, 0, 0.14), (u, 0, shade), (u, 1, shade), (u, 1, 0.14), trim)
    m.quad((-0.5, band, 0.15), (0.5, band, 0.15), (0.5, band, cap), (-0.5, band, cap), "87847f")
    face(m, e, -0.5, 0.5, band, 1, cap, trim, (0.87, 0.92, 1, 0.96))
    m.quad((-0.5, 1, 0.15), (0.5, 1, 0.15), (0.5, 1, cap), (-0.5, 1, cap), trim)
    if n in ("16-1", "35") and variant != "foyer":
        if variant == "screen":
            for j in range(16):
                face(m, e, -0.48, -0.11, 0.1 + j * 0.048, 0.133 + j * 0.048, 0.73, "736960")
            for u in (-0.48, -0.11, 0.47):
                e.box(m, u, 0.49, 0.68, 0.018, 0.82, 0.15, "716962")
        elif n == "16-1":
            for v in (0.28, 0.35, 0.79):
                m.quad(
                    (-0.5, v, 0.13), (0.5, v, 0.13), (0.5, v + 0.023, 0.91), (-0.5, v + 0.023, 0.91), "29363b"
                )
        else:
            e.box(m, 0.11, 0.49, 0.46, 0.028, 0.82, 0.73, trim)
    if n == "20" and variant == "oriel":
        e.box(m, 0, 0.5, 0.42, 0.67, 0.76, 0.64, "556e7a")
        for u in (-0.31, 0, 0.31):
            face(m, e, u - 0.009, u + 0.009, 0.12, 0.88, 0.752, STEEL)
    if n in SCIENCE - {"23"}:
        m.quad((-0.5, 0.88, 0.17), (0.5, 0.88, 0.17), (0.5, 0.65, 0.79), (-0.5, 0.65, 0.79), trim)
    return m


def courses(m, p, lo, hi, count):
    n = m.n
    pitch, _, _, _, brick, trim, _glass = BAYS[n]
    m.block(p, lo, hi, brick, ROOF)
    dy = (hi - lo) / count
    for e in edges(p.simplify(0.035)):
        if e.w < 2:
            continue
        end = n in BRICK_HALLS | SCIENCE | {"22", "30", "60"} and gable(m, e)
        bays = max(1, round(e.w / pitch))
        w = e.w / bays
        for k in range(count):
            y = lo + k * dy
            if end and n in SCIENCE - {"23"}:
                continue  # one unbroken brick field on the photographed gables
            if end:
                deep = 0.94 if n in BRICK_HALLS | SCIENCE else 0.38
                e.box(m, e.w / 2, y + dy - deep / 2, 0.09, e.w + 0.08, deep, 0.24, trim)
                continue
            for j in range(bays):
                pos = e.xy((j + 0.5) * w)
                v = "normal"
                if hi > 10 and k >= count - (2 if n in ("1", "5", "23") else 1) and n in BRICK_HALLS | {"23"}:
                    v = "clerestory"
                if n == "35" and pos[1] > -8 and y > 3:
                    v = "screen"
                if n == "20" and j % 4 == 2:
                    v = "oriel"
                if n == "33" and ((hi > 15 and k == count - 1) or pos[0] < -7):
                    v = "curtain"
                if n == "17" and k == count - 1 and hi > 10:
                    v = "curtain"
                if lo == 0 and k == 0 and n in ("35", "15", "20", "5", "9", "16-1", "23"):
                    v = "foyer"
                if (
                    y < 3
                    and not m.cut.is_empty
                    and m.cut.intersects(geo.LineString([e.xy(j * w), e.xy((j + 1) * w)]))
                ):
                    continue
                m.instance(("course", v), lambda v=v: panel(n, v), e, (j + 0.5) * w, y, 0.007, w, dy)
        for x in (0, e.w):
            e.box(m, x, (hi + lo) / 2, 0.22, 0.36, hi - lo, 0.57, trim)


# Photographic entrance type, facade anchor in local survey axes, clear opening,
# rise above the apron, canopy depth. Horizontal distances are estimates.
FRONTS = {
    "4": (3, 10.25, 4.8, 0, 0),
    "5": (-39.6, -4.2, 10.8, 0, 0),
    "8": (11.65, 4.3, 5.9, 0, 0),
    "9": (-39.7, -0.4, 7.4, 0, 0),
    "10": (9, -10.1, 6, 0.13, 3.25),
    "10-1": (0.4, 11.8, 6, 0, 0),
    "16-1": (18, -4.6, 4.8, 2.24, 0),
    "17": (26.1, -3.4, 5, 0, 2.15),
    "21": (0, 10.55, 6.8, 0.84, 3.07),
    "22": (-43.8, -0.3, 5.1, 0.15, 1.14),
    "30": (-11.4, 26.9, 4.6, 0.22, 1.04),
    "30-2": (-6, 3, 4, 0.68, 0.96),
    "35": (-10.8, 12.7, 4, 0, 0.46),
    "50": (-6.5, -29.5, 4.4, 0.48, 0),
    "54": (2, 25.4, 8.7, 1.26, 2.65),
    "66": (15, 19.2, 4.6, 1.08, 2.53),
    "68-1": (27.25, 0, 6.4, 0.31, 3.08),
    "135": (-14.4, 9.6, 4.65, 1.01, 2.1),
    "142": (3, 2.9, 3.5, 0.72, 1.56),
    "920": (-8.6, 9, 5.4, 0.69, 0),
}


def entrance_axis(m):
    x, z, width, _rise, _projection = FRONTS[m.n]
    q = geo.Point(m.axis.xy(x, z))
    candidates = []
    for e in edges(m.p.simplify(0.16)):
        if e.w < width:
            continue
        u = max(width / 2, min(e.w - width / 2, (q.x - e.x) * e.c + (q.y - e.z) * e.s))
        f = Wall(*e.xy(u), e.c, e.s)
        candidates.append((geo.Point(f.xy(0)).distance(q), f))
    return min(candidates, key=lambda row: row[0])[1]


def recess(m, f, w, depth):
    return geo.Polygon(
        [f.xy(x, z) for x, z in ((-w / 2, 1.3), (w / 2, 1.3), (w / 2, -depth), (-w / 2, -depth))]
    )


def lobby(m, f, depth):
    from math import cos, pi, sin

    n = m.n
    _, _, width, rise, projection = FRONTS[n]
    if m.lod:
        return
    # Keep the door ahead of the window frame on the recessed back wall.
    door = (
        0.72
        if n in ("135", "142", "66")
        else 0.36
        if n in ("21", "22", "30", "35", "4", "10-1", "68-1", "30-2", "16-1")
        else 0.08
    ) - depth
    m.doors.append(f.pt(0, rise, door))
    lintel = rise + 3.01
    # Glazed fanlight and the shadow of the return behind the outer frame.
    f.box(m, 0, rise + 1.52, door - 0.16, width + 0.22, 3.14, 0.26, "28373c")
    pairs = 2 if width > 5 else 1
    for i in range(2 * pairs):
        l = -width / 2 + i * width / (pairs * 2)
        r = l + width / (pairs * 2)
        face(m, f, l + 0.047, r - 0.047, rise + 0.11, lintel - 0.5, door, "567985", (0.35, 0.69, 1.01, 0.52))
        f.box(m, l, rise + 1.46, door + 0.075, 0.09, 2.94, 0.145, "a5aaa6")
        f.box(m, (l + r) / 2, rise + 0.13, door + 0.044, r - l, 0.19, 0.082, STEEL)
        face(m, f, l + 0.05, r - 0.05, rise + 1.33, rise + 1.37, door + 0.013, "c3d4d2")
        pull = l + 0.18 if i % 2 else r - 0.18
        if n not in ("50", "135", "142"):
            for y in (0.84, 1.52):
                f.box(m, pull, rise + y, door + 0.08, 0.065, 0.067, 0.16, "677577")
        if n in ("4", "21", "54", "35", "10-1", "30-2"):
            f.box(m, pull, rise + 1.18, door + 0.17, 0.052, 0.82, 0.069, "c0c4be")
            f.box(m, (l + r) / 2, rise + 1.11, door + 0.018, r - l, 0.074, 0.018, "99a293")
        elif n in ("50", "135", "142"):
            f.box(m, (l + r) / 2, rise + 0.53, door + 0.035, r - l - 0.1, 1, 0.052, "515755")
            f.box(m, (l + r) / 2, rise + 1.15, door + 0.14, 0.82, 0.065, 0.11, LIME)
        else:
            f.box(m, l + 0.18 if i % 2 else r - 0.18, rise + 1.18, door + 0.17, 0.054, 0.85, 0.092, LIME)
    f.box(m, width / 2, rise + 1.46, door + 0.075, 0.09, 2.94, 0.145, "a5aaa6")
    for y in (lintel - 0.49, lintel):
        f.box(m, 0, y, door + 0.065, width + 0.15, 0.12, 0.18, "b0b1a7")
    if rise:
        steps = max(1, round(rise / 0.16))
        shift = 2.03 if n == "16-1" else 0.39 if n == "66" else 0
        f = Wall(*f.xy(0, -shift), f.c, f.s)
        door += shift
        for i in range(steps):
            top = rise * (1 - i / steps)
            f.box(m, 0, top / 2 - 0.06, 0.59 + i * 0.338, width + 0.68, top + 0.12, 0.36, "c0bdb4")
        for s in (-1, 1):
            x = s * (width / 2 + 0.45)
            m.beam(f.pt(x, rise + 0.25, 0.48), f.pt(x, 0.24, 0.64 + steps * 0.338), 0.22, 0.49, LIME)
            if rise > 1.6:
                m.beam(f.pt(x, rise + 1.02, 0.48), f.pt(x, 1.01, 0.64 + steps * 0.338), 0.07, 0.08, STEEL)
                for j in (0, steps):
                    f.box(m, x, rise * (1 - j / steps) + 0.54, 0.48 + j * 0.338, 0.06, 1, 0.06, STEEL)
    f.box(m, 0, rise - 0.09, (door + 0.53) / 2, width + 0.4, 0.22, 0.64 - door, "aca89e")
    if rise:
        f = Wall(*f.xy(0, shift), f.c, f.s)
        door -= shift
    if n in ("5", "9", "8"):
        # Soffit and side reveals of the shaded, double-height approach.
        ceiling = 7.22 if n == "8" else 3.5
        f.box(m, 0, ceiling - 0.11, -depth / 2, width, 0.2, depth, "837a6e")
        if n == "8":
            face(m, f, -width / 2, width / 2, 3.03, 7.14, door, "364954")
            for u in (-2, 0, 2):
                f.box(m, u, 5, door + 0.1, 0.08, 4.2, 0.12, STEEL)
        for s in (-1, 1):
            x = s * (width / 2 + 0.065)
            m.quad(
                f.pt(x, 0, 0.02),
                f.pt(x, ceiling, 0.02),
                f.pt(x, ceiling, -depth),
                f.pt(x, 0, -depth),
                "564d46",
            )
    if n == "50":
        # Reveal of the recessed round-headed brick door.
        for i in range(14):
            a, b = i * pi / 14, (i + 1) * pi / 14
            m.beam(
                f.pt(2.42 * cos(a), 2.64 + 1.59 * sin(a), 0.08),
                f.pt(2.42 * cos(b), 2.64 + 1.59 * sin(b), 0.08),
                0.3,
                0.36,
                "794f42",
            )
            m.quad(
                f.pt(2.34 * cos(a), 2.64 + 1.51 * sin(a), 0.02),
                f.pt(2.34 * cos(b), 2.64 + 1.51 * sin(b), 0.02),
                f.pt(2.34 * cos(b), 2.64 + 1.51 * sin(b), door),
                f.pt(2.34 * cos(a), 2.64 + 1.51 * sin(a), door),
                "5e413c",
            )
    if n == "66":
        for s in (-1, 1):
            f.box(m, s * 2.81, lintel / 2, 2.08, 0.46, lintel, 0.42, LIME)
            m.beam(f.pt(0, lintel + 1.48, 1.15), f.pt(s * 3.41, lintel + 0.04, 1.15), 0.22, 2.92, "e5e3da")
        m.quad(
            f.pt(-3.18, lintel, 2.4),
            f.pt(3.18, lintel, 2.4),
            f.pt(0.02, lintel + 1.33, 2.4),
            f.pt(-0.02, lintel + 1.33, 2.4),
            "d8d6cc",
        )
        lettering(m, f, "66", 0, lintel + 0.51, 2.52, 0.45, STEEL)
    if projection:
        tint = {"17": "373238", "142": "764b48", "54": "8c9e9e", "68-1": "434a4c"}.get(n, LIME)
        if n == "68-1":
            for i in range(12):
                x = -4 + i * 2 / 3
                f.box(m, x, lintel + 0.14, 1.1, 0.68, 0.18, 3.8 - 0.064 * x * x, tint)
        else:
            f.box(
                m,
                0,
                lintel + 0.26,
                projection / 2 - 0.1,
                width + 1.17,
                0.51 if n in ("10", "21", "17") else 0.24,
                projection + 0.35,
                tint,
            )
        if n == "21":
            for i in range(-4, 5):
                f.box(m, i * 0.8, lintel - 0.04, 1.6, 0.084, 0.14, 2.91, "8f8b81")
            for i in range(4):
                f.box(m, 0, lintel - 0.05, 0.6 + i * 0.72, 7.67, 0.16, 0.085, "847f76")
        if n == "30":
            lettering(m, f, "30 ENGINEERING", 0, lintel + 0.22, 1.2, 0.32, "904333")
        if n == "30-2":
            f.box(m, 0, lintel + 0.63, 0.89, 4.45, 0.61, 0.15, "887763")
            lettering(m, f, "30 2", 0, lintel + 0.63, 1, 0.36, LIME)
    if n in ("16-1", "17", "920", "35", "10-1"):
        height = {"16-1": 6.1, "17": 15.1, "920": 7.65, "35": 14.7, "10-1": 14.55}[n]
        metal = STEEL if n in ("17", "920") else "afb6b5"
        for s in (-1, 1):
            f.box(m, s * (width / 2 + 0.32), height / 2, 0.26, 0.57, height, 1.23, metal)
        if height - lintel > 0.5:
            face(m, f, -width / 2, width / 2, lintel + 0.24, height, 0.45, "4d7881")
            for x in (-1, 0, 1):
                f.box(m, x * width * 0.25, (height + lintel) / 2, 0.57, 0.096, height - lintel, 0.19, metal)
            for y in range(4, int(height) + 1, 3):
                f.box(m, 0, y, 0.62, width + 0.16, 0.18, 0.26, metal)
    if n == "16-1":
        f.box(m, 0, rise - 0.23, -1.97, width + 0.55, 0.42, 0.78, LIME)


def humanities(m):
    n = m.n
    h = 15.6 if n in ("1", "2", "3") else 3.8 + (m.count - 1) * 3.6
    if n in ("1", "2", "3"):
        m.count = 4
    p = m.p
    f = entrance_axis(m) if n in FRONTS else None
    end = n in ("2", "3", "5", "6", "7", "9", "10")
    if end:
        if not f:
            e = min(
                (e for e in edges(p.simplify(0.18)) if e.w > 6),
                key=lambda e: geo.Point(m.door).distance(geo.LineString([e.xy(0), e.xy(e.w)])),
            )
            f = Wall(*e.xy(e.w / 2), e.c, e.s)
        depth = 2.48 if n not in ("9", "5") else 3.3
        width = FRONTS[n][2] + 0.25 if n in FRONTS else 4.3
        # Stacked landings are about 2.5 m wide in 05, 06 and 07-official,
        # narrower than the lobby below them.
        slot = 2.5 if n in ("2", "3", "5", "6", "7") else width
        g = Wall(*f.xy(5.4 if n == "5" else 0), f.c, f.s)
        ground = p.difference(recess(m, f, width, depth))
        p = p.difference(recess(m, g, slot, depth))
        for i in range(1, m.count):
            y = i * h / m.count
            f.box(m, 0, y - 0.08, -depth / 2 + 0.28, width + 0.32, 0.31, depth + (0.3 if slot < width else 0.92), LIME)
            out = 1.1 if n in ("3", "6") else 0.32
            g.box(m, 0, y + 0.02, out / 2, slot + 0.3, 0.2, out, LIME)
            g.box(m, 0, y + 0.5, out, slot + 0.3, 0.92, 0.16, "e3e0d5")
            for side in (-1, 1) if out > 1 else ():
                g.box(m, side * (slot / 2 + 0.07), y + 0.5, out / 2, 0.16, 0.92, out, "e3e0d5")
            if not m.lod:
                face(m, g, -slot / 2, slot / 2, y + 0.15, y + 3.26, -depth + 0.06, "40505a")
    else:
        ground = p
    m.block(ground.difference(m.cut), -8, 0, "888274")
    dy = h / m.count
    for q, lo, hi, k in ((ground.difference(m.cut), 0, dy, 1), (p, dy, h, m.count - 1)):
        if m.lod:
            m.facade(q, lo, hi, k)
        else:
            courses(m, q, lo, hi, k)
    # The eaves reach almost 2 m past the wall, with a slotted concrete rail.
    out = 1.85 if n in ("1", "2", "3", "5", "6", "7") else 1.28
    roof = m.p.buffer(out, join_style=2, mitre_limit=1.7)
    m.block(roof, h, h + 0.55, BAYS[n][5], "818879")
    for e in edges(roof.simplify(0.4)):
        e.box(m, e.w / 2, h + 1.03, -0.16, e.w, 0.26, 0.3, "dcd9cd")
        if not m.lod:
            for j in range(round(e.w / 3.1) + 1):
                e.box(m, j * e.w / max(1, round(e.w / 3.1)), h + 0.74, -0.17, 0.42, 0.38, 0.24, "cfccc0")
    if not m.lod:
        for e in edges(m.p.simplify(0.5)):
            if e.w > 28:
                for j in range(2, int(e.w), 6):
                    e.box(m, j, h - 0.25, out / 2, 0.24, 0.5, out, BAYS[n][5])
    if n == "1":
        # 01-official: green glazed stair rises above the courtyard eave.
        m.slab(-28, 8.95, 9.7, 5.65, 17.90, 5.74, "428d88")
        if not m.lod:
            for x in (-30.78, -28, -25.22):
                m.slab(x, 8.98, 12.62, 0.27, 17.96, 0.36, LIME)
            for j in range(4):
                m.span((-30.62, 0.3 + j * 3.7, 12.59), (-25.38, 3.6 + j * 3.7, 12.59), 0.14, 0.1, "9db2ad")
            m.slab(-28, 17.96, 9.7, 5.98, 0.26, 6.03, LIME)
        for j in range(5):
            m.slab(-28, 3.7 * j, 9.7, 5.86, 0.32, 5.94, LIME)
        # n-b34f3844: three narrow landings on the solid pond gable.
        for y in (3.9, 7.8, 11.7):
            m.slab(31.41, y, 1.9, 2.23, 0.28, 3.88, LIME)
            m.slab(32.46, y + 0.47, 1.9, 0.16, 0.91, 3.88, "b4aa99")
            if not m.lod:
                m.slab(31.18, y + 1.34, 1.9, 0.18, 2.57, 3.12, "394d52")
                m.slab(32.48, y + 1.14, 1.9, 0.095, 0.08, 3.91, STEEL)
                for j in range(8):
                    m.slab(32.48, y + 1, 0.08 + j * 0.52, 0.043, 0.27, 0.048, STEEL)
                for v in (0, 3.8):
                    m.slab(31.86, y + 0.53, v, 1.39, 0.95, 0.14, "c3baa9")
    if n in FRONTS:
        lobby(m, f, depth)
    elif not end:
        m.entry()
    else:
        face(m, f, -1.84, 1.84, 0.05, 3.12, -depth + 0.1, "415664")
        f.box(m, 0, 1.55, -depth + 0.19, 0.1, 3.05, 0.16, LIME)


def mosaic(m):
    # 4. The curtain wall bows towards the tree court; ground floor follows
    # the straight chord behind the edge of the slab.
    p = m.p
    m.block(p.buffer(-1, join_style=2), -8, 0, "9e9d93")
    m.facade(p.buffer(-1, join_style=2), 0, 3.9, 1, "shop", "577576", "bbc6c1")
    arc = [(x, 12.19 - 0.019 * (x + 1) ** 2) for x in range(-14, 15, 2)]
    shell = geo.Polygon([m.axis.xy(*q) for q in [(-15, -12), *arc, (15, -12)]])
    m.block(shell, 3.9, 18.3, "73939b", ROOF)
    m.block(shell.buffer(0.66, join_style=2), 18.3, 18.68, LIME, ROOF)
    for e in edges(shell):
        count = max(1, round(e.w / 1.93))
        w = e.w / count
        if m.lod:
            continue
        for i in range(count):
            e.box(m, i * w, 11.12, 0.11, 0.06, 14.44, 0.17, "8f9f9f")
            for k in range(10):
                q = (round(e.x * 3 + e.z) + i * 7 + k * 3 + k * i) % 17
                tint = ("337a90", "57989e", "7db4b2", "a0b7af", "577480", "87a3a8", "456069")[
                    min(q, 6) if q < 7 else 5
                ]
                face(m, e, i * w + 0.03, (i + 1) * w - 0.03, 3.92 + k * 1.43, 5.3 + k * 1.43, 0.08, tint)
        for k in range(11):
            e.box(m, e.w / 2, 3.9 + k * 1.43, 0.12, e.w, 0.048, 0.17, "c0c5bf")
    f = entrance_axis(m)
    lobby(m, f, 1)
    for x in (-10, -4, 2, 8):
        z = 12.2 - 0.019 * (x + 1) ** 2
        m.span((x, 0, z), (x - 0.21, 3.3, z), 0.12, 0.12, LIME)
        m.span((x - 0.21, 3.3, z), (x + 0.24, 3.92, z), 0.12, 0.12, LIME)


def narrow(m):
    # 8. Two-storey opening, spandrel strips and paired projecting lights.
    f = entrance_axis(m)
    p = m.p.difference(recess(m, f, 6.22, 7.45))
    m.block(p, -8, 7.32, "8a6852")
    m.block(m.p, 7.32, 21.76, "927058", ROOF)
    for e in edges(m.p.simplify(0.3)):
        if e.w > 7:
            for i in range(1, int(e.w), 3):
                e.box(m, i, 22.94, 0, 1.15, 2.42, 0.65, "927058")
            e.box(m, e.w / 2, 24.14, 0, e.w + 0.29, 0.26, 0.69, "343436")
    lobby(m, f, 7.45)
    f.box(m, 0, 7.14, 0.32, 7.08, 0.42, 1.04, "2f3034")
    for e in edges(m.p.simplify(0.2)):
        if e.w < 5:
            continue
        for k in range(4):
            e.box(m, e.w / 2, 7.35 + k * 3.59, 0.085, e.w, 0.19, 0.3, "3e3937")
            for i in range(2, int(e.w) - 2, 3):
                width = (0.62, 1.5, 0.95, 0.5)[(i // 3 + 2 * k) % 4]
                y = 7.51 + k * 3.59
                face(m, e, i - width / 2, i + width / 2, y, y + 3.32, 0.09, "33383c")
                if width > 0.9:
                    face(m, e, i - width / 2 + 0.12, i + width / 2 - 0.12, y + 0.9, y + 2.9, 0.11, "7591a4")
                if not m.lod:
                    for s in (-1, 1):
                        e.box(m, i + s * width / 2, y + 1.68, 0.15, 0.08, 3.41, 0.3, "2f3134")
    f.box(m, 2.04, 10.92, 0.46, 2.12, 7.24, 1.09, "364458")
    f.box(m, 2.04, 11, 1.04, 1.79, 6.63, 0.15, "64828b")
    m.slab(-5, 23.1, 0, 7, 2.7, 9, "3a3d40")


def pharmacy29(m):
    # Low tile wings and raised central stair. Facing estimated; no OSM door.
    m.block(m.p, -8, 5.96, "d9cdb5", "b4ae9e")
    m.slab(0, 7.42, 0, 13.6, 3.16, 15.64, "d7cab1")
    for s in (-1, 1):
        f = Wall(*m.axis.xy(0, s * 8.25), s * m.axis.c, s * m.axis.s)
        for j in range(-9, 10):
            if abs(j) < 2:
                continue
            face(m, f, j * 3.11 - 1.1, j * 3.11 + 1.1, 2.11, 4.43, 0.025, "454d50")
            if not m.lod:
                f.box(m, j * 3.11, 3.78, 0.078, 2.24, 0.11, 0.14, "705647")
                f.box(m, j * 3.11 + 1.46, 3.14, 0.13, 0.23, 4, 0.51, "e1d4b9")
                face(m, f, j * 3.11 - 1, j * 3.11 + 1, 0.2, 1, 0.02, "626a68")
        face(m, f, -1.79, 1.79, 4.3, 8.59, 0.06, "3a494b")
        for j in (-1, 0, 1):
            f.box(m, j * 0.91, 6.45, 0.15, 0.1, 4.31, 0.2, "8a5941")
            f.box(m, 0, 6.45 + j, 0.15, 3.65, 0.11, 0.2, "8a5941")
        f.box(m, 0, 4.29, 0.26, 6.85, 0.72, 1.3, "dacdb6")
        for u in (-3, 3):
            f.box(m, u, 2.02, 0.31, 0.74, 4.11, 1.24, "dacdb6")
        face(m, f, -2.58, 2.58, 0.38, 4, 0.05, "383e41")
        if s == 1:
            from precincts import entry

            entry(m, f, 4, 0.51, -0.32, True, False, grade=-2.49)
            f.box(m, 0, 2.61, 0.17, 4.72, 2.88, 0.25, "617476")
            for x in (-2, 0, 2):
                f.box(m, x, 2.57, 0.36, 0.12, 2.94, 0.21, LIME)
            lettering(m, f, "29", 0, 9.24, 0.09, 0.62, STEEL)


def stepped(m):
    n = m.n
    f = entrance_axis(m)
    depth = {
        "10-1": 1.4,
        "16-1": 2.4,
        "17": 1.48,
        "21": 1.1,
        "35": 0.62,
        "920": 2.35,
        "135": 0.81,
        "142": 0.55,
        "68-1": 0.77,
        "66": 1.06,
    }.get(n, 0.73)
    base = m.p.difference(recess(m, f, FRONTS[n][2] + 0.24, depth)).difference(m.cut)
    h = 3.8 + 3.6 * (m.count - 1)
    if n == "30":
        m.block(m.p.buffer(1.18, join_style=2), h + 0.36, h + 0.64, LIME, "798b7f")
        if not m.lod:
            for z in range(-24, 25, 8):
                m.slab(-4.4, h + 1.18, z, 3.14, 1.08, 2.1, "bcbfb5")
                for x in (-5.18, -3.64):
                    m.slab(x, h + 1.76, z, 1.26, 0.085, 1.65, "676d6c")
            m.slab(-6.3, h + 0.86, 0, 0.43, 0.48, 51, "a5a89d")
        for e in edges(m.p):
            if not m.lod:
                for x in range(1, int(e.w), 4):
                    e.box(m, x, h + 0.99, 0, 0.23, 1.06, 0.23, LIME)
                e.box(m, e.w / 2, h + 1.47, 0, e.w, 0.17, 0.3, LIME)
    if n == "16-1":
        h = 15.5
    dy = max(3.8, FRONTS[n][3] + 3.24)
    m.block(base, -8, 0, "968d82")
    if n == "30-2":
        m.block(base, 0, 4.12, "719092")
        m.block(m.p.buffer(0.42, join_style=2), 4.12, 4.63, LIME, ROOF)
        lobby(m, f, depth)
        return
    if n == "16-1":
        core = m.p.buffer(-2.45, join_style=2)
        m.block(core, -8, 2.15, "767870")
        m.facade(core, 2.15, 5.58, 1, "shop", "617982", "acb3af")
        for e in edges(m.p):
            for i in range(1, int(e.w), 7):
                if geo.Point(e.xy(i)).distance(geo.Point(f.xy(0))) > 4.3:
                    e.box(m, i, 2.65, -0.45, 0.5, 5.68, 0.52, LIME)
        dy = 5.58
    elif n == "66":
        m.block(base, 0, dy, "c4b8a1")
        for e in edges(base):
            if e.w > 8:
                for j in range(2, int(e.w) - 1, 3):
                    face(m, e, j - 1, j + 1, 1.3, 3, 0.08, "52636a")
    elif n == "920":
        m.block(base, 0, dy, "603c31")
        f.box(m, 0, 5.72, 0.03, 7, 3.7, 0.49, "4e756f")
    else:
        m.facade(base, 0, dy, 1, "shop" if n in ("10-1", "35", "68-1") else m.kind)
    if n == "10-1":
        from precincts import skin

        low = m.p.intersection(m.rect(18, 0, 22, 51)).buffer(-2.7).buffer(2.7, quad_segs=4)
        high = m.p.difference(m.rect(18, 0, 22, 51))
        skin(m, low, dy, 10.85, 2, "c0c7c3", "ribbon")
        skin(m, high, dy, 22.01, 5, "dbddd5", "ribbon")
        m.slab(-5, 12.76, 11.63, 4.48, 18.87, 1.24, "e2e1d9")
        f.box(m, 0, 7.2, 0.18, 5.69, 6.3, 0.52, "688c95")
    elif n == "920":
        m.block(m.p, dy, 8.17, "684438", ROOF)
        f.box(m, 0, 5.63, 0.45, 7.91, 3.4, 0.32, "436967")
        f.box(m, 0, 7.72, 0.42, 8.2, 0.92, 0.54, "563f37")
        lettering(m, f, "AGORIUM", 0, 7.73, 0.74, 0.53, LIME)
        for side in (-1, 1):
            f.box(m, side * 5.66, 4.34, 0.48, 3.52, 9, 2.77, "704939")
            f.box(m, side * 5.66, 4.37, 1.89, 1.09, 7.55, 0.18, "303b40")
            for i in range(4):
                f.box(m, side * 5.66, 1.64 + i * 1.74, 2, 0.99, 0.095, 0.12, "947464")
    else:
        m.facade(m.p, dy, h, m.count - 1)
        m.block(m.p.buffer(0.47 if n != "21" else 1.24, join_style=2), h, h + 0.37, m.trim, ROOF)
    if n in ("21", "22"):
        for e in edges(m.p):
            if e.w > 25:
                e.box(m, e.w / 2, h + 0.94, 0, e.w, 0.08, 0.08, "a7a698")
                if not m.lod:
                    for i in range(0, int(e.w), 3):
                        e.box(m, i, h + 0.6, 0, 0.08, 0.65, 0.08, LIME)
    if n == "16-1":
        for e in edges(m.p):
            for y in (dy, 10.52, h):
                e.box(m, e.w / 2, y, 0.71, e.w + 1, 0.94, 1.93, LIME)
            for u in (0.28, e.w - 0.28):
                e.box(m, u, (dy + h) / 2, 0.68, 0.93, h - dy, 2, LIME)
    elif n == "22":
        for u in (-19, 31):
            m.slab(u, h / 2, -10.9, 4, h, 0.84, "658685")
            for j in range(6):
                m.slab(u, j * 1.81, -11.35, 4, 0.11, 0.14, STEEL)
            m.slab(u - 5, 3.38, -11.4, 7, 0.36, 3.31, LIME)
    elif n == "35":
        m.slab(23, h + 1.49, 8, 6, 3.1, 12, "a2a49e")
    elif n == "68-1":
        for s in (-1, 1):
            f.box(m, s * 7.3, h / 2, 0.47, 2.7, h, 1.68, "d8cbbb")
        f.box(m, 0, h - 0.51, 0.57, 16.9, 1.16, 1.62, "e1dace")
        face(m, f, -5.98, 5.98, dy, h - 1.14, 0.8, "426765")
    elif n == "17":
        f.box(m, 0, (h + 3.8) / 2, 0.56, 6, h - 3.8, 1.82, "41424a")
        face(m, f, -2.79, 2.79, 4.3, h - 0.21, 1.49, "68848d")
        for i in range(7):
            f.box(m, 0, 4.31 + i * 2.81, 1.57, 5.87, 0.16, 0.19, STEEL)
    lobby(m, f, depth)


def studios(m):
    # Blank kiln / studio elevations alternate with short bands of side lights.
    n = m.n
    h = m.count * 3.88
    wall = {
        "50": "624438",
        "51": "64473b",
        "52": "5d4036",
        "52-1": "65483c",
        "53": "74533e",
        "54": "715045",
        "55": "52392f",
    }[n]
    p = m.p
    base = p.difference(m.cut)
    if n in FRONTS:
        f = entrance_axis(m)
        base = base.difference(recess(m, f, FRONTS[n][2] + 0.32, 2.02))
        lobby(m, f, 2.02)
    elif n in ("52", "52-1"):
        base = p.buffer(-2.3, join_style=2)
        for e in edges(p):
            if e.w > 6:
                e.box(m, 1.74, 2, -0.32, 0.69, 4.6, 0.66, wall)
    m.block(base, -8, 4.56, wall)
    if n in ("52", "52-1") and not m.lod:
        for e in edges(base):
            if e.w < 12:
                continue
            face(m, e, 1, 5, 0.05, 3.57, 0.07, "797977")
            for j in range(15):
                face(m, e, 1, 5, 0.12 + j * 0.219, 0.15 + j * 0.219, 0.1, "514d49")
            for i in range(7, int(e.w) - 1, 4):
                face(m, e, i - 1.3, i + 1.3, 1.11, 3.34, 0.07, "5b696c")
                e.box(m, i, 2.18, 0.11, 0.14, 2.31, 0.16, "c2b4a0")
    m.block(p, 4.56, h, wall, "807d73")
    for index, e in enumerate(edges(p.simplify(0.23))):
        if e.w < 8 or index % 3 == 1:
            continue
        for i in range(3, int(e.w) - 2, 5 if n in ("52", "52-1") else 8):
            if n in FRONTS and geo.Point(e.xy(i)).distance(geo.Point(f.xy(0))) < 5.7:
                continue
            for k in range(1, m.count):
                y = 1.74 + k * 3.88
                face(m, e, i - 1.37, i + 1.37, y, y + 1.56, 0.043, "4d5557")
                if not m.lod:
                    e.box(m, i, y + 0.78, 0.082, 0.1, 1.62, 0.11, "645a54")
                    e.box(m, i, y, 0.12, 2.96, 0.12, 0.34, "a19b8e")
    if n == "54":
        for e in edges(p.simplify(0.23)):
            if e.w < 9:
                continue
            m.quad(
                e.pt(0, h - 1, 0.72),
                e.pt(e.w, h - 1, 0.72),
                e.pt(e.w, h + 2.7, -0.59),
                e.pt(0, h + 2.7, -0.59),
                "69414a",
            )
            if not m.lod:
                for i in range(0, int(e.w), 2):
                    m.beam(e.pt(i, h - 1, 0.81), e.pt(i, h + 2.75, -0.5), 0.14, 0.19, "835058")
        m.block(p.buffer(-0.59, join_style=2), h, h + 2.68, "674449", ROOF)
    else:
        m.top(p, h, False)
    if n not in ("50", "54", "52", "52-1"):
        m.entry()


def utilities(m):
    n = m.n
    if n == "40":
        m.block(m.p, -8, 4.9, "614637")
        m.block(m.p, 4.9, 6.43, "cececa", ROOF)
        for e in edges(m.p):
            if e.w < 12:
                continue
            for i in (0.04, 0.48, 0.93):
                e.box(m, e.w * i, 2.53, 0.23, 0.72, 5.07, 0.63, LIME)
            e.box(m, e.w / 2, 4.91, 0.27, e.w + 0.31, 0.57, 0.77, LIME)
            e.box(m, e.w * 0.27, 2.13, 0.04, 5.7, 4.26, 0.13, "636b6a")
            if not m.lod:
                for i in range(1, 22):
                    face(m, e, e.w * 0.27 - 2.8, e.w * 0.27 + 2.8, i * 0.19, i * 0.19 + 0.042, 0.14, "a3aaa9")
        return
    if n == "15-1":
        m.block(m.p.difference(m.cut), -8, 5.4, "a5a9a8")
        m.block(m.p, 5.4, 14.65, "dadbd6", "9aa09e")
        for e in edges(m.p):
            if e.w < 28:
                continue
            face(m, e, e.w * 0.33, e.w * 0.69, 5.48, 7.5, 0.06, "546770")
            for u in (0.31, 0.71):
                if m.cut.distance(geo.Point(e.xy(e.w * u))) > 1.22:
                    e.box(m, e.w * u, 4, 0.46, 1.17, 8.52, 1.84, LIME)
            e.box(m, e.w * 0.51, 8, 0.7, e.w * 0.43, 0.95, 2.46, LIME)
            for i in range(4):
                face(m, e, e.w * 0.77 + i * 0.97, e.w * 0.77 + i * 0.97 + 0.39, 8.3, 12.56, 0.09, "62777e")
        return
    h = m.ordinary()
    if n == "42-1":
        m.slab(-8, h * 0.59, 0, 5.87, h * 1.21, 10.47, "c1a354")
        m.slab(-8, h * 1.12, 5.32, 5.99, 1.24, 0.41, "dedccf")
    if n == "44-1":
        for k in range(1, 5):
            for i in range(12):
                x = -24 + 4 * i
                z = -10.69 + 0.004 * x * x
                m.span(
                    (x, k * 3.65, z), (x + 4, k * 3.65, -10.69 + 0.004 * (x + 4) ** 2), 0.34, 3.07, "d1d0c4"
                )
                if not m.lod:
                    m.span(
                        (x, k * 3.65 + 0.62, z - 1.37),
                        (x + 4, k * 3.65 + 0.62, -12.06 + 0.004 * (x + 4) ** 2),
                        0.91,
                        0.079,
                        "719591",
                    )
        m.cap(m.p, h + 0.31, "728c78")


def refine(m):
    n = m.n
    if n in ("24", "25", "26", "27", "33") or m.b["number"] == "919":
        terraces(m)
    elif n in ("57", "131", "133", "311"):
        institutes(m)
    elif n in ("122-3", "125-2"):
        annex(m)
    elif n in BRICK_HALLS:
        humanities(m)
    elif n == "4":
        mosaic(m)
    elif n == "8":
        narrow(m)
    elif n == "29":
        pharmacy29(m)
    elif n in ("50", "51", "52", "52-1", "53", "54", "55"):
        studios(m)
    elif n in FRONTS:
        stepped(m)
    elif n in ("40", "41", "42", "42-1", "44-1", "45", "47", "69", "15-1"):
        utilities(m)
    else:
        return False
    return True


def institutes(m):
    n = m.n
    p = m.p
    if n == "131":
        p = p.buffer(-2.2, join_style=2).buffer(2.2, quad_segs=4)
    h = 4.1 * m.count
    m.block(p, -8, 0, "888780")
    for k in range(m.count):
        wing = p
        if n == "133":
            wing = p.intersection(m.rect(k * 3.2, 0, 51 - k * 6.4, 24))
        y = k * 4.1
        col = "deded8" if n != "133" else "d6d9db"
        m.block(wing, y, y + 4.1, col, "858e93")
        for e in edges(wing):
            if e.w < 0.4:
                continue
            if n == "57" and k == m.count - 1:
                count = max(1, round(e.w / 3.88))
                for i in range(count):
                    a, b = i * e.w / count, (i + 1) * e.w / count
                    u, v = (a, b) if i % 2 else (b, a)
                    m.quad(
                        e.pt(u, y + 0.26, 0.07),
                        e.pt(v, y + 0.26, 0.07),
                        e.pt(v, y + 3.92, 0.07),
                        e.pt(v, y + 3.92, 0.07),
                        "657ea1" if i % 3 else "8297bb",
                    )
                continue
            sill = {"131": 1.62, "57": 1.59, "311": 0.95}.get(n, 1.4)
            high = 3.05 if n in ("131", "57") else 3.88
            margin = min(e.w * 0.08, 1.4) if n != "133" else 0
            face(m, e, margin, e.w - margin, y + sill, y + high, 0.06, "537786" if n != "133" else "3b5266")
            if m.lod:
                continue
            for i in range(1, int(e.w) - 1, 2 if n != "311" else 3):
                e.box(
                    m,
                    i,
                    y + (sill + high) / 2,
                    0.11,
                    0.134 if n != "311" else 0.56,
                    high - sill,
                    0.19,
                    col if n != "133" else STEEL,
                )
            if n == "133":
                e.box(m, e.w / 2, y + sill - 0.21, 0.19, e.w + 0.18, 0.38, 0.68, col)
            if n == "57":
                e.box(m, e.w / 2, y + 0.34, 0.1, e.w, 0.27, 0.44, "bac2c4")
    if n == "311":
        m.slab(-13, h + 1.47, 4, 22, 3.05, 12, "d5d9d6")
        m.slab(-13, h + 2.1, 10.05, 21, 1.23, 0.15, "578a8f")
        m.slab(-13, h + 3.09, 4, 23, 0.26, 13, LIME)
    if n == "57":
        arc = geo.Polygon(
            [m.axis.xy(x, 8.8 + 4.24 * (1 - (x / 18) ** 2)) for x in range(-18, 19, 3)]
            + [m.axis.xy(18, 7), m.axis.xy(-18, 7)]
        )
        m.block(arc, 3.84, 10.2, "d8d9d1", "b3b4b2")
        for e in edges(arc):
            if e.w < 4:
                face(m, e, 0, e.w, 6.69, 7.99, 0.054, "68868f")
        m.block(p.buffer(1.25, join_style=2, mitre_limit=1.3), h, h + 0.49, LIME, "939d9c")
    m.entry()


def annex(m):
    n = m.n
    if n == "125-2":
        m.block(m.p, -8, 0, "827765")
        m.facade(m.p, 0, 7.73, 2, "brick", "8d5744", "754e43")
        m.slab(15.9, 3.65, -7.25, 8.3, 0.55, 9.3, "413932")
        m.slab(17.34, 1.85, -7.34, 0.61, 3.64, 6.32, "415a5e")
        for z in (-10.73, -3.88):
            m.slab(19.33, 1.78, z, 0.29, 3.62, 0.29, STEEL)
        return
    m.ordinary()
    for e in edges(m.p):
        if e.w < 27:
            continue
        for i in range(4, int(e.w) - 3, 8):
            for k in range(1, m.count):
                y = k * 3.6 + 0.2
                e.box(m, i, y, 0.58, 5.91, 0.2, 1.36, LIME)
                face(m, e, i - 2.91, i + 2.91, y + 0.17, y + 1.13, 1.21, "a7b8b0")
                if not m.lod:
                    e.box(m, i, y + 1.15, 1.22, 5.94, 0.08, 0.09, STEEL)
                    e.box(m, i + 2.25, y + 0.72, 0.74, 0.93, 0.74, 0.49, "b4b4af")


def terraces(m):
    # Preserve the two ground passages of 919 as the upper wings step back.
    if m.n == "919":
        m.block(m.p.difference(m.cut), -10, 0, "aaa79f")
        m.facade(m.p.difference(m.cut), 0, 4.62, 1, "shop", "b9b0ac", "c7c1b9")
        for lo, hi, k in ((4.62, 22.62, 0), (22.62, 29.82, 1), (29.82, 33.42, 2)):
            wing = m.p.intersection(m.rect(-k * 3, -k * 3, 51 - k * 6, 44 - k * 6))
            m.facade(wing, lo, hi, round((hi - lo) / 3.6), "dorm", "c6c5c1", "b5b4ae")
            m.block(wing.buffer(0.23, join_style=2), hi - 0.07, hi + 0.2, "d2d2ce", "8e918c")
        m.entry()
        return
    if m.n == "33":
        wing = m.p.difference(m.rect(17, 10, 22, 8))
        m.block(wing, -8, 0, "898d88")
        m.facade(wing, 0, 7.4, 2)
        m.facade(m.p, 7.4, 18.2, 3)
        for x in (7.2, 17, 26.8):
            m.slab(x, 3.52, 8.54, 0.74, 7.82, 0.73, LIME)
        m.block(m.p.buffer(0.46, join_style=2), 18.2, 18.44, LIME, "949d99")
        m.entry()
        return
    # 24 to 27: every storey steps out past the one below, white frame, brown
    # spandrels, brick ends with a stack of balconies, deep slotted eaves.
    n, top = m.n, m.count
    m.block(m.p.buffer(0 if n == "26" else -0.98, join_style=2), -8, 0, "81796e")
    for i in range(top):
        # The photographed ends of 26 are flush from bottom to top.
        wing = m.p.buffer(0 if n == "26" else -0.98 + 0.35 * min(i, 3), join_style=2)
        if n == "24" and i == top - 1:
            wing = wing.difference(m.rect(-39, 0, 14, 28))
        m.facade(wing, 0 if i == 0 else 3.8 + (i - 1) * 3.6, 3.8 + i * 3.6, 1)
    h = 3.8 + (top - 1) * 3.6
    roof = wing.buffer(1.5, join_style=2)
    m.block(roof, h, h + 0.5, LIME, "718878")
    for e in edges(roof.simplify(0.4)):
        e.box(m, e.w / 2, h + 0.98, -0.16, e.w, 0.25, 0.28, "dcd9cd")
        for j in range(0 if m.lod else round(e.w / 3.1) + 1):
            e.box(m, j * e.w / max(1, round(e.w / 3.1)), h + 0.7, -0.17, 0.4, 0.38, 0.22, "cfccc0")
    if n == "24":
        m.slab(-36.54, 11.28, 0, 8.81, 0.26, 22.25, "8a9787")
    for e in edges(m.p.simplify(0.6)):
        if not gable(m, e) or e.w < 12 or (n == "24" and e.xy(e.w / 2)[1] < 0):
            continue
        for i in range(1, top):
            y = 3.8 + (i - 1) * 3.6
            e.box(m, e.w / 2, y + 0.02, 0.65, 3.1, 0.2, 1.5, LIME)
            e.box(m, e.w / 2, y + 0.5, 1.34, 3.1, 0.75, 0.13, "e3e0d5")
            if not m.lod:
                face(m, e, e.w / 2 - 1.2, e.w / 2 + 1.2, y + 0.12, y + 2.5, 0.16, "4f6568")
                for s in (-1, 1):
                    e.box(m, e.w / 2 + s * 1.5, y + 0.5, 0.65, 0.12, 0.75, 1.3, "e3e0d5")
    if not m.lod and n in ("24", "25"):
        for x in range(-28, 40, 6):
            for z in (-7, 6):
                m.span((x, h + 1.12, z - 1.54), (x, h + 0.42, z + 1.54), 0.16, 5.17, "43596a")
                m.slab(x, h + 0.65, z - 1, 3.67, 0.74, 0.14, "919897")
    m.entry()
