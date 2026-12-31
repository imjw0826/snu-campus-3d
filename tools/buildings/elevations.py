"""Measured footprint axes and estimated bay proportions from the stored campus views.
Local x follows the long survey axis unless the recorded box is rotated (30, 35).
"""

import itertools
from math import pi, sin

import shapely as geo
from detail import glazing, lettering
from mesh import Mesh, Wall, color, edges

LIME = "dedcd2"
STEEL = "4b4e50"
ROOF = "99988c"
# span, sill, head, solid fraction per jamb, backing, frame, glazing
BAYS = {
    "1": (6.25, 0.33, 0.78, 0.06, "5a4840", "eceade", "497272"),
    "2": (6.1, 0.33, 0.78, 0.057, "58473f", "eceade", "497272"),
    "3": (6.55, 0.33, 0.78, 0.07, "58473f", "e9e6da", "456a6a"),
    "5": (6.57, 0.33, 0.78, 0.09, "52423a", "ece9df", "45726f"),
    "6": (6.1, 0.36, 0.79, 0.069, "69574a", "ece6d8", "49696a"),
    "7": (6.72, 0.36, 0.79, 0.089, "5d4b41", "e6e2d6", "486665"),
    "9": (6.65, 0.32, 0.84, 0.055, "776356", "dcdcd4", "425961"),
    "10": (5.63, 0.29, 0.88, 0.048, "5f4b41", "e6e2d7", "53696e"),
    "11": (6.1, 0.33, 0.84, 0.052, "573d2f", "d6d1c1", "485d60"),
    "13": (6.32, 0.37, 0.82, 0.076, "796453", "cfcdc1", "40575d"),
    "15": (5.85, 0.1, 0.92, 0.012, "928f86", "c9c8be", "77949d"),
    "16": (4.53, 0.31, 0.79, 0.089, "cfd1d1", "dfe0de", "4a5b67"),
    "502": (6.75, 0.31, 0.8, 0.066, "a88a6e", "a48667", "647177"),
    "16-1": (4.2, 0.13, 0.97, 0.02, "38434a", "343f43", "627c8b"),
    "17": (4.5, 0.32, 0.83, 0.16, "7c5f50", "745343", "475966"),
    "20": (4.08, 0.1, 0.93, 0.055, "5b4942", "b78964", "55717a"),
    "21": (5.45, 0.3, 0.86, 0.086, "85746a", "dedbd3", "4e6166"),
    "22": (6.37, 0.34, 0.84, 0.053, "917a69", "dbd8cb", "506568"),
    "23": (7.1, 0.33, 0.78, 0.07, "54443d", "e9e8e0", "48696b"),
    "24": (5.99, 0.33, 0.79, 0.032, "614d43", "e4e3db", "637b81"),
    "25": (5.99, 0.33, 0.79, 0.032, "645047", "e4e3db", "637b81"),
    "26": (5.99, 0.33, 0.79, 0.032, "5f4c43", "e4e3db", "637b81"),
    "27": (5.99, 0.33, 0.79, 0.032, "6d564a", "e4e3db", "637b81"),
    "30": (5.65, 0.42, 0.86, 0.028, "ba6e4b", "e3e2da", "748c92"),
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
    if variant == "paired":
        lo, hi, jamb = 0.34, 0.82, 0.13
    if variant == "foyer":
        lo, hi, jamb, brick, trim, glass = 0.025, 0.95, 0.014, "364040", "b3b6af", "455c61"
    r = 0.5 - jamb
    # Pairs of punched lights in the old lecture halls, a narrow pivot
    # between fixed panes in the labs and deep stone reveals in social sciences.
    paired = variant in ("clerestory", "paired") or (n == "5" and variant == "normal")
    if paired or (n in ("16", "502") and variant != "foyer"):
        if paired:
            r = 0.35 if variant == "clerestory" else 0.41 if variant == "paired" else 0.43
        mid = 0.13 if variant in ("clerestory", "paired") else 0.05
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
            m.quad((a, hi - 0.03, 0.045), (b, hi - 0.03, 0.045), (b, hi, 0.2), (a, hi, 0.2), "504942")
            m.tone(0.45, 0.45, 0.85, 0.85)
            for t in (
                (0.5,) if paired else (0.18, 0.82) if n == "16" else (0.01, 0.25, 0.49, 0.51, 0.75, 0.99)
            ):
                x = a + t * (b - a)
                half = 0.014 if n == "502" else 0.007
                face(m, e, x - half, x + half, lo, hi, 0.068, "e6e6e0" if n == "502" else "acaba6")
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
            face(m, e, -0.49, -0.477, 0, 1, 0.205, "8b7055")
            for y in (lo, hi - 0.03):
                face(m, e, -r, r, y, y + 0.03, 0.07, "e6e6e0")
        else:
            e.box(m, -0.463, 0.5, 0.32, 0.074, 1, 0.32, trim)
            e.box(m, 0, 0.9, 0.24, 1, 0.2, 0.36, trim)
        return m
    shade = 0.64 if n in ("17", "21", "60", "35") else 0.34
    band = 0.8 if n in BRICK_HALLS | SCIENCE else 0.94 if n == "15" else 0.895
    cap = (
        0.74
        if n in ("5", "9", "10", "11", "21", "22", "23", "30", "33", "35", "60")
        else 0.2
        if n == "15"
        else 0.49
    )
    face(m, e, -r, r, lo, hi, 0.038, glass, (0.61, 0.91, 1.04, 0.63))
    face(m, e, -0.5, 0.5, 0, lo, 0.158, brick, (0.56, 0.61, 1, 0.92))
    face(m, e, -0.5, 0.5, hi, 1, 0.158, brick, (0.95, 1, 0.64, 0.55))
    for s in (-1, 1):
        x = s * r
        face(m, e, min(x, 0.5 * s), max(x, 0.5 * s), lo, hi, 0.158, brick)
        v = x - s * 0.013
        m.quad((v, lo, 0.045), (x, lo, 0.16), (x, hi, 0.16), (v, hi, 0.045), "4c4842")
        m.tone(0.55, 1.2, 1, 0.4)
    m.quad((-r, lo, 0.034), (r, lo, 0.034), (r, lo - 0.024, 0.29), (-r, lo - 0.024, 0.29), trim)
    m.quad((-r, hi - 0.03, 0.045), (r, hi - 0.03, 0.045), (r, hi, 0.18), (-r, hi, 0.18), "504e4a")
    m.tone(0.45, 0.45, 0.85, 0.85)
    lites = (
        6 if n in ("24", "15") else 3 if n in ("17", "20", "21", "23", "60") or variant == "clerestory" else 4
    )
    for i in range(1, lites):
        x = -r + 2 * r * i / lites
        face(m, e, x - 0.007, x + 0.007, lo, hi, 0.074, "a8aca4" if n not in ("17", "31", "16-1") else STEEL)
    face(m, e, -r, r, hi - (hi - lo) * 0.26, hi - (hi - lo) * 0.26 + 0.015, 0.078, "abb1ae")
    if n == "15":
        # Pale opaque panes under the lights; the round columns stand outside.
        face(m, e, -r, r, lo, lo + 0.24, 0.05, "b7c3c1")
        for u in (-0.167, 0.167):
            e.box(m, u, 0.5, 0.12, 0.022, 1, 0.12, "cfd1cd")
    elif n != "31":
        t = (0.42 if n in BRICK_HALLS else 0.31) / pitch
        face(m, e, -0.5, -0.5 + t, 0, 1, shade, trim, (0.9, 1, 1, 0.87))
        for u in (-0.5, -0.5 + t):
            m.quad((u, 0, 0.14), (u, 0, shade), (u, 1, shade), (u, 1, 0.14), trim)
    m.quad((-0.5, band, 0.15), (0.5, band, 0.15), (0.5, band, cap), (-0.5, band, cap), "87847f")
    face(m, e, -0.5, 0.5, band, 1, cap, trim, (0.87, 0.92, 1, 0.96))
    m.quad((-0.5, 1, 0.15), (0.5, 1, 0.15), (0.5, 1, cap), (-0.5, 1, cap), trim)
    if n in ("16-1", "35") and variant != "foyer":
        if variant == "screen":
            for a, b in ((-0.49, -0.2), (0.02, 0.31)):
                for j in range(14):
                    face(m, e, a, b, 0.08 + j * 0.056, 0.12 + j * 0.056, 0.73, "4f4640")
                for u in (a, b):
                    e.box(m, u, 0.49, 0.68, 0.018, 0.84, 0.15, "463e39")
        elif n == "16-1":
            for v in () if variant == "curtain" else (0.28, 0.35, 0.79):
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


def bars(n, count=16):
    """02 and 03-official: bars over a ground-floor light, in the same bay units
    as panel() so that they fill its opening and miss its mullions."""
    m = Mesh()
    e = Wall(0, 0, 1, 0)
    _, lo, hi, jamb = BAYS[n][:4]
    r = 0.5 - jamb
    for i in range(count):
        x = -r + 2 * r * (i + 0.5) / count
        face(m, e, x - 0.003, x + 0.003, lo, hi, 0.2, "e4e1d6")
    for t in (0.16, 0.77):
        y = lo + t * (hi - lo)
        face(m, e, -r, r, y, y + 0.021, 0.205, "e4e1d6")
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
            if end and not (
                n == "22" and y > 3 and geo.Point(e.xy(e.w / 2)).distance(geo.Point(m.door)) < 12
            ):
                deep = 0.94 if n in BRICK_HALLS | SCIENCE else 0.38
                e.box(m, e.w / 2, y + dy - deep / 2, 0.09, e.w + 0.08, deep, 0.24, trim)
                continue
            for j in range(bays):
                pos = e.xy((j + 0.5) * w)
                v = "normal"
                if hi > 10 and k >= count - (2 if n in ("1", "5", "23") else 1) and n in BRICK_HALLS | {"23"}:
                    v = "clerestory"
                elif n == "11" and k < count - 1 and lo:
                    v = "paired"
                elif n == "16-1" and abs(-e.s * m.axis.c + e.c * m.axis.s) < 0.7:
                    v = "curtain"
                # The long west side has timber screens south of the footbridge only.
                if n == "35" and pos[1] > (27 if -e.s < -0.8 else -8) and y > 3:
                    v = "screen"
                elif n == "35" and lo and k == count - 1:
                    v = "curtain"
                if n == "20" and j % 4 == 2:
                    v = "oriel"
                if n == "33" and (hi > 15 and k == count - 1):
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
                # The short returns beside a recessed door stay clear.
                if lo == 0 and k == 0 and e.w > 8 and n in ("1", "2", "3", "6", "7"):
                    m.instance("bars", lambda: bars(n), e, (j + 0.5) * w, y, 0.007, w, dy)
        if n in ("1", "2", "3", "5", "6", "7") and e.w > 8 and not end:
            # 03-official: downpipes in the pier corners.
            foot, top = lo - 0.4 if lo == 0 else lo, hi - 0.2 if lo else hi
            for j in range(1, bays, 3):
                if m.cut.distance(geo.Point(e.xy(j * w + 0.56))) > 0.8:
                    m.beam(
                        e.pt(j * w + 0.56, foot, 0.26), e.pt(j * w + 0.56, top, 0.26), 0.11, 0.11, "cfccc0"
                    )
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
    "22": (-43.8, -0.3, 7.4, 0.15, 1.6),
    "30": (-11.4, 26.9, 4.6, 0.22, 1.04),
    "30-2": (-6, 3, 4, 1.42, 0.96),
    "35": (-10.8, 12.7, 4, 0, 0.46),
    "50": (-6.5, -29.5, 4.4, 0.48, 0),
    "54": (1.48, 4.3, 7.4, 1.75, 3),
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


def distant_entry(m, f, width, depth, rise=0, grade=0):
    """Keep an identifiable entrance while the close mesh streams in."""
    y = grade + rise
    face(m, f, -width / 2, width / 2, y, y + 3, -depth, "385965")
    for u in (-width / 2, 0, width / 2):
        face(m, f, u - 0.055, u + 0.055, y, y + 3, 0.05 - depth, "aab2b2")
    face(m, f, -width / 2, width / 2, y + 2.4, y + 2.51, 0.05 - depth, "aab2b2")
    if rise:
        count = round(rise / 0.17)
        for i in range(count):
            h = rise * (1 - i / count)
            start = 0.68 + i * 0.32 if i else -depth
            end = 1 + i * 0.32
            f.box(
                m,
                0,
                grade + h / 2,
                (start + end) / 2,
                width + 0.87,
                h,
                end - start,
                "c6c3ba" if i % 2 else "b4b1a8",
            )


def broad_steps(m, f, rise, width, landing, low, tread):
    """Wide stone flight seated in the ground, treads falling away from the door."""
    count = round((rise - low) / 0.16)
    for i in range(count):
        top = rise - i * (rise - low) / count
        start, run = (0, landing) if i == 0 else (landing + (i - 1) * tread, tread)
        f.box(
            m,
            0,
            (top + low) / 2 - 0.45,
            start + run / 2,
            width,
            top - low + 0.9,
            run,
            ("a5a49f", "9c9b97")[i % 2],
        )


def music_court(m, f, rise):
    """54-web-naver-01: arcade and glazed wing beside the court entrance."""
    lettering(m, f, "SNU MUSIC", -0.3, rise + 3.28, 3.08, 0.3, "e4e6e4")
    out = 1 + 8 * 0.27
    for s in (-1, 1):
        f.box(m, s * 4.6, rise / 2 - 0.35, out / 2, 0.42, rise + 1, out, "a5a49f")
    f.box(m, 4.35, (rise + 3.1) / 2, 2.35, 0.62, rise + 3.1, 0.62, "51443d")
    from fronts import arches54

    arches54(m, f, "51443d", rise)
    wing = max(
        (e for e in edges(m.p.simplify(0.23)) if e.w > 14 and abs(e.c * f.c + e.s * f.s) < 0.6),
        key=lambda e: -geo.Point(e.xy(e.w)).distance(geo.Point(f.xy(0))),
    )
    for i in range(3):
        u = wing.w - 3.2 - i * 3.5
        face(m, wing, u - 1.5, u + 1.5, 1.9, 4.5, 0.05, "4d8076")
        for v in (-1.5, 0, 1.5):
            wing.box(m, u + v, 3.2, 0.08, 0.08, 2.6, 0.1, "33403d")
        wing.box(m, u, 3.7, 0.08, 3, 0.07, 0.1, "33403d")


def lobby(m, f, depth):
    from math import cos

    n = m.n
    _, _, width, rise, projection = FRONTS[n]
    if m.lod:
        if n == "920":
            distant_entry(m, f, width, depth - 0.72, rise)
        return
    # Keep the door ahead of the window frame on the recessed back wall.
    door = (
        0.72
        if n in ("135", "142", "66")
        else 0.36
        if n in ("21", "22", "30", "35", "4", "10-1", "68-1", "30-2", "16-1")
        else 0.72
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
    if n in ("50", "54"):
        landing, low = (1.1, -0.3) if n == "50" else (1, 0.3)
        broad_steps(m, f, rise, width + 2, landing, low, 0.36 if n == "50" else 0.27)
        if n == "54":
            music_court(m, f, rise)
    elif rise:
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
    f.box(m, 0, rise - 0.39, (door + 0.53) / 2, width + 0.4, 0.82, 0.64 - door, "aca89e")
    if rise and n not in ("50", "54"):
        f = Wall(*f.xy(0, shift), f.c, f.s)
        door -= shift
    if n in ("5", "9"):
        # Soffit and side reveals of the shaded, double-height approach.
        ceiling = 3.5
        f.box(m, 0, ceiling - 0.11, -depth / 2, width, 0.2, depth, "837a6e")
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
        lettering(m, f, "66", 0, lintel + 0.78, 2.56, 0.45, STEEL)
    if projection:
        tint = {"17": "373238", "142": "764b48", "54": "8e9294", "68-1": "434a4c"}.get(n, LIME)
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
                0.51 if n in ("10", "17", "54") else 0.24,
                projection + 0.35,
                tint,
            )
        if n == "21":
            # web-google-01: a deep white box carries the upper floor over the doors.
            f.box(m, 0, lintel + 0.95, 1.55, 8.3, 1.5, 3.3, "e3e1da")
            f.box(m, 0, lintel + 0.17, 1.55, 7.7, 0.1, 2.9, "4a4743")
            for u in (-4.0, 0, 4.0):
                f.box(m, u, lintel + 2.65, 0.95, 0.42, 2.1, 1.9, "e3e1da")
            f.box(m, 0, lintel + 3.75, 0.95, 8.5, 0.36, 1.95, "e3e1da")
            face(m, f, -3.8, 3.8, lintel + 1.7, lintel + 3.6, 0.16, "43565a", (0.75, 0.9, 1.0, 0.7))
            for u in (-2.7, -1.35, 1.35, 2.7):
                f.box(m, u, lintel + 2.65, 0.2, 0.07, 1.9, 0.08, "35393a")
            for i in range(-4, 5):
                f.box(m, i * 0.8, lintel - 0.04, 1.6, 0.084, 0.14, 2.91, "8f8b81")
            for i in range(4):
                f.box(m, 0, lintel - 0.05, 0.6 + i * 0.72, 7.67, 0.16, 0.085, "847f76")
        if n == "22":
            f.box(m, 0, lintel + 1.0, 0.62, width + 1.2, 0.9, 0.4, "dbd8cb")
            # n-e438a79c. The bridge crosses the right end of the beam.
            lettering(m, f, "22동", -2.1, lintel + 1.0, 0.85, 0.72, "2f4fa3")
            f.box(m, 0, 0, 1.35, width + 1.6, 0.28, 1.9, "c0bdb4")
            # Tall blue-framed light at its right, under and over the glazed bridge.
            face(m, f, 4.75, 7.45, 0.3, 14.2, 0.3, "4c6d72", (0.6, 0.7, 1.0, 0.9))
            for u in (4.75, 5.65, 6.55, 7.45):
                f.box(m, u, 7.25, 0.32, 0.09, 13.9, 0.16, "36456b")
            for k in range(9):
                f.box(m, 6.1, 0.35 + k * 1.72, 0.32, 2.7, 0.1, 0.16, "36456b")
        if n == "17":
            # n-5614b3de: black metal legs lean back to the head of the glazed bay.
            for s in (-1, 1):
                m.beam(f.pt(s * 4.1, 0, 3.1), f.pt(s * 3, 15.4, 0.9), 1.05, 0.75, "343231")
            f.box(m, 0, lintel + 1.15, 2.85, 7.9, 0.95, 0.5, "343231")
            lettering(m, f, "서울대학교", -2.24, lintel + 1.15, 3.14, 0.5, "d8b154")
            lettering(m, f, "법학전문대학원", 1.66, lintel + 1.15, 3.14, 0.5, "d8b154")
            for i in range(4):
                y = 6.6 + i * 2.5
                m.quad(
                    f.pt(-2.6, y, 2.2 - 0.14 * y),
                    f.pt(2.6, y, 2.2 - 0.14 * y),
                    f.pt(2.6, y + 2.2, 1.9 - 0.14 * y),
                    f.pt(-2.6, y + 2.2, 1.9 - 0.14 * y),
                    "5f8795",
                )
        if n == "30":
            lettering(m, f, "30 ENGINEERING", 0, lintel + 0.22, 1.2, 0.32, "904333")
        if n == "30-2":
            f.box(m, 0, lintel + 0.36, 0.5, 4.7, 0.3, 1.3, "8a8276")
            lettering(m, f, "공대간이식당", 0, lintel + 0.4, 1.2, 0.36, "f0efe9")
            for s in (-1, 1):
                f.box(m, s * 2.75, 0.55, 1.6, 0.3, 1.9, 2.2, "c2bfb6")
    if n in ("17", "920", "35", "10-1"):
        height = {"16-1": 6.1, "17": 15.1, "920": 7.65, "35": 14.7, "10-1": 14.55}[n]
        metal = STEEL if n in ("17", "920") else "afb6b5"
        for s in (-1, 1) if n != "920" else ():
            f.box(m, s * (width / 2 + 0.32), height / 2, 0.26, 0.57, height, 1.23, metal)
        if height - lintel > 0.5:
            face(m, f, -width / 2, width / 2, lintel + 0.24, height, 0.45, "4d7881")
            for x in (-1, 0, 1):
                f.box(m, x * width * 0.25, (height + lintel) / 2, 0.57, 0.096, height - lintel, 0.19, metal)
            for y in range(4, int(height) + 1, 3):
                f.box(m, 0, y, 0.62, width + 0.16, 0.18, 0.26, metal)
    if n == "10-1":
        # web-naver-01: pale band with the name, narrow door leaves below it.
        f.box(m, 0, lintel + 0.42, 0.72, width + 1.2, 0.72, 0.5, "d9dad5")
        lettering(m, f, "10-1", -1.95, lintel + 0.42, 0.99, 0.4, "2c3560")
        lettering(m, f, "교육정보관", 0.75, lintel + 0.42, 0.99, 0.46, "2c3560")
        for i in range(1, 8):
            if i % 2:
                f.box(m, -width / 2 + i * width / 8, rise + 1.3, door + 0.06, 0.07, 2.4, 0.12, "a5aaa6")
    if n == "920":
        # web-naver-01: level side path with steel rails joining the landing
        # from the right, and the blue board of the guard office on the left.
        f.box(m, 6.75, rise - 0.6, 2.6, 7.6, 1.2, 1.4, "b9b7ae")
        f.box(m, 3.4, rise - 0.6, 1.7, 0.95, 1.2, 3.2, "b9b7ae")
        for y in (0.5, 0.95):
            m.beam(f.pt(3, rise + y, 3.22), f.pt(10.5, rise + y, 3.22), 0.055, 0.055, STEEL)
        for i in range(6):
            f.box(m, 3 + i * 1.5, rise + 0.47, 3.22, 0.055, 0.96, 0.055, STEEL)
        f.box(m, -5.66, 5, 2.03, 3.5, 0.85, 0.14, "2166b5")
        lettering(m, f, "관악사방범센터", -5.66, 5, 2.12, 0.38, "f2f3f1")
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
        if n == "7":
            # 07-official: the landings stand in the gable beside hall 8.
            e = min(
                (e for e in edges(p.simplify(0.18)) if 19 < e.w < 24),
                key=lambda e: geo.Point(-20.6, 34.6).distance(geo.Point(e.xy(e.w / 2))),
            )
            f = Wall(*e.xy(e.w * 0.38), e.c, e.s)
        depth = 2.48 if n not in ("9", "5") else 3.3
        width = FRONTS[n][2] + 0.25 if n in FRONTS else 4.3
        # Stacked landings are about 2.5 m wide in 05, 06 and 07-official,
        # narrower than the lobby below them.
        # In 2 the door is in the long side, where the piers run straight up.
        slot = 2.5 if n in ("3", "5", "6", "7") else width
        g = Wall(*f.xy(5.4 if n == "5" else 0), f.c, f.s)
        ground = p.difference(recess(m, f, width, depth))
        p = p.difference(recess(m, g, slot, depth))
        for i in range(1, m.count):
            y = i * h / m.count
            f.box(
                m,
                0,
                y - 0.08,
                -depth / 2 + 0.28,
                width + 0.32,
                0.31,
                depth + (0.3 if slot < width else 0.92),
                LIME,
            )
            out = 1.1 if n in ("3", "6") else 0.32
            if slot < width:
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
    if n in ("10", "11"):
        from fronts import blades10, sign11

        if n == "10":
            blades10(m, f)
        elif not m.lod:
            sign11(m, h)
    if n == "1":
        # 01-official, seen from the lawn east of the gable: a glazed lift
        # shaft and a white stair frame stand at the corner towards hall 2.
        m.block(m.rect(-34.1, 13.9, 4.9, 6.9), -6, 20.9, "e4e6e4", "aeb2b0")
        m.block(m.rect(-31, 15.6, 5, 4.2), 0.9, 16.2, "3f5357", "dcd9cd")
        e = Wall(*m.axis.xy(-36.55, 10.45), -m.axis.s, m.axis.c)
        face(m, e, 0.5, 3.05, 1.2, 17.9, 0.12, "4c9490")
        for y in (4.9, 8.8, 12.7, 16.6):
            face(m, e, 3.4, 6.6, y - 3, y - 0.1, 0.06, "4b8488")
            if m.lod:
                continue
            for l, r in ((3.4, 4.15), (5.85, 6.6)):
                face(m, e, l, r, y - 3, y - 0.1, 0.12, "7d8482")
            for u in (4.15, 5.85):
                e.box(m, u, y - 1.55, 0.12, 0.08, 2.9, 0.16, "8f9694")
            e.box(m, 5, y - 2.1, 0.16, 1.7, 0.06, 0.06, "6a7371")
            e.box(m, 5, y + 0.4, 0.1, 3.9, 0.9, 0.3, "ebece8")
        face(m, e, 3.4, 6.6, 17.6, 20.1, 0.06, "4b8488")
        for u in (3.2, 6.8):
            e.box(m, u, 10.9, 0.1, 0.34, 20, 0.3, "ebece8")
        if not m.lod:
            for u in (0.5, 1.15, 2.4, 3.05):
                e.box(m, u, 9.55, 0.17, 0.07, 16.7, 0.12, "2f6d6b")
            for y in (4.4, 7.7, 11, 14.4, 17.9):
                e.box(m, 1.78, y, 0.17, 2.6, 0.09, 0.12, "2f6d6b")
            side = Wall(*m.axis.xy(-31.65, 10.45), -m.axis.c, -m.axis.s)
            for y in (13.6, 18.6):
                face(m, side, 1, 1.5, y, y + 1.1, 0.03, "4a5a60")
            m.slab(-31.6, 16.9, 9.6, 3.2, 0.2, 2, "e4e6e4")
        if not m.lod:
            # The pond gable carries the building number high on its corner.
            gable_end = max(
                (e for e in edges(m.p) if -e.s * m.axis.c + e.c * m.axis.s > 0.98), key=lambda e: e.w
            )
            lettering(m, gable_end, "1", 1.45, 13.84, 0.15, 0.86, "ede8db")
            for y in (3.9, 7.8, 11.7):
                for v in (0.44, 1.87, 3.24):
                    m.slab(31.3, y + 1.52, v, 0.14, 2.33, 0.087, "c3c3ba")
                m.slab(31.3, y + 2.1, 1.87, 0.15, 0.09, 2.86, "c3c3ba")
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
        # Glazed pair at the back of the landing, ahead of the window panels.
        start = len(m.vertices)
        f.box(m, 0, 1.62, -depth + 0.2, 4.1, 3.24, 0.4, "4c4a45")
        back = Wall(*f.xy(0, -depth), f.c, f.s)
        glazing(m, back, 3.6, 0, 0.43)
        for u in (-1.85, 0, 1.85):
            back.box(m, u, 1.5, 0.45, 0.1, 3, 0.14, "c3c5be")
        back.box(m, 0, 3, 0.45, 3.8, 0.1, 0.14, "c3c5be")
        back.box(m, 0, 0.02, 1.1, 4.1, 0.08, 1.6, "aca89e")
        if not m.lod:
            m.settle(start)
            m.doors.append(f.pt(0, 0.3 if n == "7" else 0, -depth + 0.43))


# Mostly pale clear glass; a few blues, two milky panes, one grey; "" is left open.
MOSAIC = [
    *("80a6ad", "7ba3a6", "", "80a6ad", "1580a8", "7ba3a6", "a9cbb8", "", "80a6ad", "2f8a96", "7ba3a6", ""),
    *("80a6ad", "2c6f96", "7ba3a6", "80a6ad", "", "5f605f", "80a6ad", "55a5b2", "7ba3a6", "a9cbb8", "80a6ad"),
]


def mosaic(m):
    # 4. The curtain wall bows towards the tree court; ground floor follows
    # the straight chord behind the edge of the slab.
    p = m.p
    m.block(p.buffer(-1, join_style=2), -8, 0, "9e9d93")
    m.facade(p.buffer(-1, join_style=2), 0, 3.9, 1, "shop", "577576", "bbc6c1")
    arc = [(x, 12.19 - 0.019 * (x + 1) ** 2) for x in range(-14, 15, 2)]
    shell = geo.Polygon([m.axis.xy(*q) for q in [(-15, -12), *arc, (15, -12)]])
    m.block(shell, 3.9, 18.3, "73939b" if m.lod else "3f5a61", ROOF)
    m.block(shell.buffer(0.66, join_style=2), 18.3, 18.68, LIME, ROOF)
    for e in edges(shell):
        nz = e.c * m.axis.c + e.s * m.axis.s
        if m.lod:
            for k in range(3):
                face(m, e, 0, e.w, 5 + k * 4.6, 7.4 + k * 4.6, 0.05, "8fa9ab")
            continue
        fine = nz > 0.5
        count = max(1, round(e.w / (1.16 if fine else 2.3)))
        rows = 12 if fine else 7
        w, h = e.w / count, 14.4 / rows
        # Inner sashes, seen where the outer screen is clear or left out.
        for i in range(count + 1 if not fine else round(e.w / 2.3) + 1):
            u = i * e.w / (count if not fine else round(e.w / 2.3) or 1)
            e.box(m, u, 11.12, 0.05, 0.07, 14.4, 0.1, "5b6a6c")
        for i in range(count):
            for k in range(rows):
                q = (round(e.x * 5 + e.z * 3) * 7 + i * 11 + k * 5 + k * i * 3 + k * k) % 23
                tint = MOSAIC[q]
                if not tint:
                    continue
                l, r = i * w + 0.035, (i + 1) * w - 0.035
                lo, hi = 3.92 + k * h + 0.03, 3.92 + (k + 1) * h - 0.03
                d, lean = 0.36, 0.2 if fine and q in (4, 13) else 0
                m.quad(e.pt(l, lo, d + lean), e.pt(r, lo, d + lean), e.pt(r, hi, d), e.pt(l, hi, d), tint)
        for k in range(rows + 1):
            e.box(m, e.w / 2, 3.9 + k * h, 0.3, e.w, 0.035, 0.09, "b3bcb8")
    f = entrance_axis(m)
    lobby(m, f, 1)
    for x in (-10, -4, 2, 8):
        z = 12.2 - 0.019 * (x + 1) ** 2
        m.span((x, 0, z), (x - 0.21, 3.3, z), 0.12, 0.12, LIME)
        m.span((x - 0.21, 3.3, z), (x + 0.24, 3.92, z), 0.12, 0.12, LIME)


def narrow(m):
    # 8. 08-official and 08-chio: a two-storey undercroft cuts through the west
    # corner and leaves a brick pier; storey-high dark slots shift on each floor.
    brick, metal, light = "66554a", "393a3b", "7391a5"
    from fronts import panels8

    step, deck, crown, top = 3.6, 7.32, 18.12, 21.9
    void = m.rect(1.25, -7.3, 15.5, 11.6).union(m.rect(-9, -4.7, 8, 6))
    m.block(m.p.difference(void), -8, deck, brick)
    m.block(m.p, deck, crown, brick, "8d8d88")
    m.block(void.intersection(m.p), deck - 0.16, deck - 0.02, metal)
    for x in range(-4, 9, 3):
        for z in (-10.5, -6, -3.3):
            if not m.lod:
                m.slab(x, deck - 0.2, z, 0.3, 0.05, 0.3, "f4efe2")
    walls = list(edges(m.p.simplify(0.3)))
    west = min(walls, key=lambda e: middle(m, e)[0])
    north = min(walls, key=lambda e: middle(m, e)[1])
    east = max(walls, key=lambda e: middle(m, e)[0])
    # Offsets from the left end of each wall, storey by storey; W is a wide light.
    rows = {
        west: (
            (
                (5.9, "w"),
                (8.3, "n"),
                (9.9, "n"),
                (11.4, "w"),
                (13.7, "w"),
                (15.2, "n"),
                (16.2, "n"),
                (17.5, "w"),
                (18.9, "n"),
                (19.8, "n"),
                (21.3, "w"),
                (23.3, "n"),
            ),
            (
                (9.1, "w"),
                (10.5, "n"),
                (11.8, "w"),
                (13.9, "n"),
                (15.3, "w"),
                (16.8, "n"),
                (18.2, "w"),
                (19.5, "n"),
                (21.2, "w"),
                (22.8, "n"),
            ),
            (
                (9.3, "w"),
                (11.3, "w"),
                (13.1, "n"),
                (14.4, "w"),
                (16, "n"),
                (17.3, "w"),
                (18.6, "n"),
                (19.6, "n"),
                (21.2, "w"),
                (23.1, "n"),
            ),
        ),
        north: (
            ((3.8, "n"), (9.5, "n"), (13.9, "w"), (18.6, "n")),
            ((3, "w"), (9, "n"), (12.9, "w"), (17.2, "n")),
            ((2.4, "n"), (8.2, "w"), (11.7, "n"), (14.8, "w"), (20, "n")),
        ),
        east: (
            ((3, "n"), (6, "w"), (10, "n"), (14, "w"), (18, "n"), (21, "w")),
            ((2.4, "w"), (6.6, "n"), (10.5, "w"), (15, "n"), (18.4, "w"), (22, "n")),
            ((3.2, "n"), (7, "w"), (11.6, "n"), (14.6, "w"), (19, "n"), (22, "w")),
        ),
    }
    for e, storeys in rows.items():
        for k, row in enumerate(storeys):
            y = deck + k * step
            for u, kind in row:
                w = 1.6 if kind == "w" else 0.62
                if u + w / 2 > e.w:
                    continue
                face(m, e, u - w / 2, u + w / 2, y + 0.1, y + step - 0.08, 0.03, metal)
                l, r = (u - 0.62 + 0.3 * (k % 2), u + 0.7) if kind == "w" else (u - 0.1, u + 0.22)
                face(m, e, l, r, y + 0.72, y + 3.1, 0.06, light)
                if m.lod:
                    continue
                for s in (-1, 1):
                    e.box(m, u + s * w / 2, y + step / 2, 0.07, 0.07, step - 0.2, 0.2, "2b2c2d")
                e.box(m, (l + r) / 2, y + 0.7, 0.1, r - l + 0.06, 0.06, 0.1, "2b2c2d")
                if kind == "w":
                    e.box(m, l, y + 1.9, 0.1, 0.06, 2.4, 0.1, "2b2c2d")
        panels8(m, e, storeys, deck, step, brick)
        for y in (deck, deck + step, deck + 2 * step, crown):
            e.box(m, e.w / 2, y, 0.2, e.w + 0.4, 0.17, 0.44, "303132")
    # Crown: brick piers against the sky around a set-back dark plant storey.
    sky = {
        west: (
            (5.1, 7.7),
            (8.7, 9.9),
            (10.8, 12.6),
            (13.5, 14.1),
            (15, 16.9),
            (17.8, 18.3),
            (19.1, 20.9),
            (21.4, 22.9),
        ),
        north: ((2, 2.7), (4, 6.2), (8, 8.7), (10.1, 12.6), (15.2, 17.4), (19.4, 20.7)),
    }
    for e in walls:
        last = 0
        for l, r in (*sky.get(e, ()), (e.w, e.w)):
            e.box(m, (last + l) / 2, (crown + top) / 2, -0.24, l - last, top - crown, 0.5, brick)
            last = r
        e.box(m, e.w / 2, top + 0.1, -0.2, e.w + 0.12, 0.26, 0.66, "303132")
    m.block(m.rect(1.6, 1.4, 16, 17), crown, top - 0.5, "4c4e50", "7c7f7e")
    m.block(
        geo.Point(m.axis.xy(-6.2, -6.4)).buffer(2.7, quad_segs=2 if m.lod else 6), crown, top - 0.3, "4a4c4e"
    )
    m.block(m.rect(-7, 7.6, 5.4, 6.4), crown, 24.7, "3f4041")
    # Angled metal oriel above the opening on the stair side.
    u, y, h = 6.35, deck + step, 2 * step
    for l, r, near, far in ((-1.35, 1.15, 0.3, 1.25), (1.15, 1.6, 1.25, 0)):
        a, b = u + l, u + r
        m.quad(
            west.pt(a, y, near), west.pt(b, y, far), west.pt(b, y + h, far), west.pt(a, y + h, near), metal
        )
        for v in (y, y + h):
            m.quad(west.pt(a, v, 0), west.pt(b, v, 0), west.pt(b, v, far), west.pt(a, v, near), "2b2c2d")
    m.quad(
        west.pt(u - 1.35, y, 0),
        west.pt(u - 1.35, y, 0.3),
        west.pt(u - 1.35, y + h, 0.3),
        west.pt(u - 1.35, y + h, 0),
        metal,
    )
    for v in (y + 0.9, y + 4.5):
        a, b, da, db = u - 1.05, u + 0.85, 0.44, 1.17
        m.quad(west.pt(a, v, da), west.pt(b, v, db), west.pt(b, v + 2.2, db), west.pt(a, v + 2.2, da), light)
        if not m.lod:
            m.beam(west.pt(a + 0.65, v, 0.71), west.pt(a + 0.65, v + 2.2, 0.71), 0.07, 0.07, "2b2c2d")
    # Lintel of the undercroft, blind masonry with open joints, one low light.
    west.box(m, 8, deck - 0.28, 0.08, 6.2, 0.62, 0.3, metal)
    north.box(m, 9.2, deck - 0.28, 0.08, 16, 0.62, 0.3, metal)
    face(m, west, 13.2, 14.6, 4.3, 7.1, 0.03, metal)
    face(m, west, 13.6, 14.4, 4.8, 6.8, 0.06, light)
    face(m, west, 15.2, 15.55, 4.3, 7.1, 0.03, metal)
    face(m, west, 23.4, 24.1, 4.4, 6.4, 0.03, metal)
    face(m, west, 12, 13.1, 0.2, 3.5, 0.03, metal)
    if not m.lod:
        west.box(m, west.w / 2 + 5.5, 3.72, 0.03, west.w - 11, 0.08, 0.06, "3a3936")
        for u in (12, 16.5, 18.7, 20.9, 23):
            west.box(m, u, 5.5, 0.02, 0.05, 3.5, 0.05, "3a3936")
        for u in (15.4, 17.6, 19.8, 22):
            west.box(m, u, 2, 0.02, 0.05, 3.4, 0.05, "3a3936")
    # Glazed lobby at the back of the undercroft.
    f = Wall(*m.axis.xy(1.2, -1.5), -m.axis.c, -m.axis.s)
    face(m, f, -5.6, 5.6, -0.6, deck - 0.2, 0.04, "5b7886")
    from detail import glazing

    if not m.lod:
        for u in range(-5, 6, 2):
            f.box(m, u, 3.2, 0.1, 0.1, 7.6, 0.14, "2b2c2d")
        f.box(m, 0, 2.75, 0.12, 11.2, 0.14, 0.2, "2b2c2d")
        glazing(m, f, 3.8, 0, 0.18)
        f.box(m, 0, 2.95, 0.7, 4.4, 0.16, 1.3, metal)
        lettering(m, west, "DOOSAN", 2.6, 3.1, 0.06, 0.34, "d9d7d0")
    m.doors.append(f.pt(0, 0, 0.18))
    # Courtyard side, unphotographed: a plain door on the mapped path.
    f = entrance_axis(m)
    f.box(m, 0, 1.35, 0.03, 2.4, 2.7, 0.1, metal)
    glazing(m, f, 2.1, 0, 0.1)
    f.box(m, 0, 2.9, 0.5, 3, 0.16, 1.2, metal)


def middle(m, e):
    """Midpoint of a wall in the survey axes."""
    x, z = e.xy(e.w / 2)
    x, z = x - m.axis.x, z - m.axis.z
    return x * m.axis.c + z * m.axis.s, -x * m.axis.s + z * m.axis.c


def pharmacy29(m):
    # Low tile wings and raised central stair. Facing estimated; no OSM door.
    from precincts import entry

    south = Wall(*m.axis.xy(0, 8.25), m.axis.c, m.axis.s)
    tile = "d9cdb5"
    if m.lod:
        m.block(m.p, -8, 5.96, tile, "b4ae9e")
    else:
        m.block(m.p, -8, -1.16, tile)
        m.block(m.p.difference(recess(m, south, 5.2, 2.3)), -1.16, 2.3, tile, underside=False)
        m.block(m.p, 2.3, 5.96, tile, "b4ae9e")
    m.slab(0, 7.42, 0, 13.6, 3.16, 15.64, "d7cab1")
    for s in (-1, 1):
        f = Wall(*m.axis.xy(0, s * 8.25), s * m.axis.c, s * m.axis.s)
        for j in range(-9, 10):
            if abs(j) < (3 if s == 1 else 2):
                continue
            face(m, f, j * 3.11 - 1.1, j * 3.11 + 1.1, 2.11, 4.43, 0.025, "454d50")
            if not m.lod:
                f.box(m, j * 3.11, 3.78, 0.078, 2.24, 0.11, 0.14, "705647")
                f.box(m, j * 3.11 + 1.46, 3.14, 0.13, 0.23, 4, 0.51, "e1d4b9")
                face(m, f, j * 3.11 - 1, j * 3.11 + 1, 0.2, 1, 0.02, "626a68")
        if s == 1:
            front29(m, f, entry)
            continue
        face(m, f, -1.79, 1.79, 4.3, 8.59, 0.06, "3a494b")
        for j in (-1, 0, 1):
            f.box(m, j * 0.91, 6.45, 0.15, 0.1, 4.31, 0.2, "8a5941")
            f.box(m, 0, 6.45 + j, 0.15, 3.65, 0.11, 0.2, "8a5941")


def front29(m, f, entry):
    """029/web-google-01: orange lattice with a light each side of it, over a deep
    square porch at the head of a flight of steps."""
    floor = -1.16
    face(m, f, -1.75, 1.75, 3.95, 7.5, 0.06, "39474a")
    for u in (-4.4, 4.4):
        for y0, y1 in ((5.75, 7.35), (1.9, 3.6)):
            face(m, f, u - 0.8, u + 0.8, y0, y1, 0.04, "454d50")
            f.box(m, u, y0 - 0.06, 0.1, 1.75, 0.1, 0.2, "e6dcc4")
            f.box(m, u, (y0 + y1) / 2, 0.07, 0.07, y1 - y0, 0.08, "705647")
        face(m, f, u - 0.8, u + 0.8, -0.8, 0.1, 0.04, "4a5254")
    # Portal: two broad piers and a deep head.
    f.box(m, 0, 2.95, 0.33, 7.1, 1.3, 1.1, "dacdb6")
    for u in (-3.08, 3.08):
        f.box(m, u, 0.0, 0.33, 0.95, 4.7, 1.1, "dacdb6")
    if m.lod:
        face(m, f, -2.6, 2.6, floor, 2.3, 0.06, "2f3638")
        return
    for t in (-1.75, -0.6, 0.6, 1.75):
        f.box(m, t, 5.72, 0.14, 0.11, 3.6, 0.17, "b5622f")
    for y in (3.98, 4.85, 5.72, 6.6, 7.48):
        f.box(m, 0, y, 0.14, 3.6, 0.11, 0.17, "b5622f")
    f.box(m, 0, 0.6, -2.26, 5.2, 3.4, 0.06, "33383a")
    entry(m, f, 4.2, depth=2.1, verified=True, sign=False, grade=floor)
    # Five steps end 1.3 m out from the wall.
    for i in range(5):
        top = floor - (i + 1) * 0.16
        f.box(m, 0, top - 0.5, 0.15 + i * 0.26, 5.4, 1.0, 0.26, "c3bdb0")
    # Tile courses in two tones.
    for y in range(-2, 6):
        for l, r in ((-31.2, -3.6), (3.6, 31.2)):
            face(m, f, l, r, y + 0.5, y + 0.54, 0.012, "aeb3ab")
    for y in (4.2, 5.4, 7.75, 8.6):
        for l, r in ((-6.75, -1.85), (1.85, 6.75)):
            face(m, f, l, r, y, y + 0.05, 0.012, "aeb3ab")
    lettering(m, f, "29", 0, 8.2, 0.09, 0.62, STEEL)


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
        m.block(m.p.buffer(1.18, join_style=2), h + 0.36, h + 0.64, LIME, "54744c")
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
    if n == "30":
        north_tower(m, h)
    if n == "16-1":
        h = 15.5
    dy = max(3.8, FRONTS[n][3] + 3.24)
    m.block(base, -8, 0, "968d82")
    if n == "30-2":
        cafe(m, base)
        lobby(m, f, depth)
        return
    if n == "16-1":
        core = m.p.buffer(-2.45, join_style=2)
        # The parking bay under the deck stays open; the glass floor above keeps its own slab.
        m.block(core.difference(m.rect(14.5, 0, 9.4, 40)), -8, 2.15, "5f615c")
        m.block(core, 1.95, 2.15, "9c9a92")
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
        m.block(base, 0, dy, "57362c")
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
        m.block(m.p, dy, 8.17, "57362c", ROOF)
        f.box(m, 0, 5.63, 0.45, 7.91, 3.4, 0.32, "436967")
        f.box(m, 0, 7.72, 0.42, 8.2, 0.92, 0.54, "563f37")
        lettering(m, f, "AGORIUM", 0, 7.73, 0.74, 0.53, LIME)
        from fronts import towers920

        towers920(m, f)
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
        from fronts import frame16

        frame16(m, f, dy, h)
    elif n == "22":
        for u in (-19, 31):
            # Stair window between two pale piers, storeys marked by blue steel.
            m.slab(u, h / 2, -10.72, 4, h, 0.5, "4f7372")
            for x in (-2.25, 2.25):
                m.slab(u + x, h / 2, -10.9, 0.55, h, 0.9, LIME)
            for j in range(9):
                m.slab(u, 0.4 + j * h / 9, -11.0, 4, 0.12, 0.16, "36456b")
            for x in (-1.95, -0.65, 0.65, 1.95):
                m.slab(u + x, h / 2, -11.0, 0.09, h, 0.14, "36456b")
    elif n == "35":
        m.slab(23, h + 1.49, 8, 6, 3.1, 12, "a2a49e")
        footbridge35(m, h)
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


def cafe(m, base):
    # web-naver photographs of 30-2: silver metal panels, a tall blank fascia,
    # and one long bowed ribbon of glass along the north side only.
    metal, line, frame = "9fa3a8", "7b8085", "e6e7e4"
    m.block(base, 0, 5.45, metal)
    m.block(m.p, 5.45, 5.61, metal, ROOF)
    m.block(m.p.buffer(0.09, join_style=2), 5.47, 5.65, "8b9095", ROOF)
    a = m.axis
    for e in edges(m.p):
        if not m.lod:
            for y in (1.45, 4.5, 5.0):
                face(m, e, 0, e.w, y, y + 0.03, 0.014, line)
        cut = [e.w * i / 40 for i in range(41)]
        run = []
        for u in cut:
            x, z = e.xy(u)
            x, z = (x - a.x) * a.c + (z - a.z) * a.s, (z - a.z) * a.c - (x - a.x) * a.s
            if z > 1.9 and -5 < x < 9 and e.c * a.c + e.s * a.s > 0.6:
                run.append(u)
        if len(run) > 1:
            l, r = run[0], run[-1]
            face(m, e, l, r, 1.7, 4.3, 0.05, "50646c")
            e.box(m, (l + r) / 2, 4.36, 0.2, r - l + 0.1, 0.14, 0.5, "80868a")
            e.box(m, (l + r) / 2, 1.62, 0.12, r - l + 0.1, 0.2, 0.28, "5b6064")
            if m.lod:
                continue
            for y in (2.1, 2.4, 3.75):
                e.box(m, (l + r) / 2, y, 0.09, r - l, 0.07, 0.1, frame)
            count = max(1, round((r - l) / 1.6))
            for i in range(count + 1):
                e.box(m, l + (r - l) * i / count, 3.0, 0.1, 0.09, 2.65, 0.14, frame)
        elif not m.lod and e.w > 3:
            for i in range(1, round(e.w / 3.2)):
                face(m, e, i * 3.2, i * 3.2 + 0.03, 0, 5.45, 0.014, line)
            if e.w > 7:
                face(m, e, e.w / 2 - 0.5, e.w / 2 + 0.5, 2.4, 3.5, 0.04, "50646c")
                for u in (-0.52, 0, 0.52):
                    e.box(m, e.w / 2 + u, 2.95, 0.07, 0.07, 1.16, 0.12, frame)


def north_tower(m, h):
    # web-naver photographs of 30-2 show this end of 30: a pale panelled stair
    # tower with a folded corner, and the brick bay with its own street door.
    from landmarks import fold_tower
    from precincts import entry

    f = Wall(*m.axis.xy(8.3, -33.85), -m.axis.c, -m.axis.s)
    fold_tower(
        m, (-4.3, 12.2, 33.2, 38.4), (4.9, 9.4, h + 2.1), "c3c5c4", (1.2, 4.8, 8.4, 12, 15.6), turn=True
    )
    if m.lod:
        return
    # The door frame stands clear of the basement piers behind it.
    f.box(m, 0, -1.1, 0.27, 6.9, 3.6, 0.58, "332f2d")
    f.box(m, 0, 1.25, 0.45, 7.2, 1.15, 0.9, "d9d8d1")
    lettering(m, f, "30 ENGINEERING", 0, 1.27, 0.92, 0.5, "b23a30")
    entry(m, f, 3.4, depth=-0.6, verified=True, sign=False, grade=-2.75)


def footbridge35(m, h):
    """35-web-google-02: glazed bay and canopied doors where the footbridge lands."""
    from precincts import frontage

    f = frontage(m, -10, 402.4, 10)
    for i in range(5):
        l = -4.6 + i * 1.84
        face(m, f, l, l + 1.84, 7.4, h - 0.1, 0.88, ("8096a0", "879ca6")[i % 2])
    if m.lod:
        return
    for i in range(6):
        f.box(m, -4.6 + i * 1.84, (h + 7.4) / 2, 0.92, 0.09, h - 7.4, 0.12, "c9ccc6")
    for j in range(5):
        f.box(m, 0, 7.45 + j * (h - 7.6) / 4, 0.92, 9.2, 0.09, 0.12, "c9ccc6")
    # Below the glass the porch is open and dark for two storeys.
    f.box(m, 0, 5.55, 0.75, 8.6, 3.5, 0.1, "3a4144")
    for y in (4.7, 5.9):
        f.box(m, 0, y, 0.84, 8.6, 0.08, 0.1, "aeb3b0")
    for s in (-1, 1):
        f.box(m, s * 4.66, h / 2, 0.55, 0.55, h, 1.1, "bdbcb5")
        m.beam(f.pt(s * 2.4, 6.9, 0.9), f.pt(s * 2.6, 3.85, 2.7), 0.09, 0.09, "c9ccc6")
    f.box(m, 0, 3.95, 1.2, 4.6, 0.55, 0.1, "d9d8d1")
    lettering(m, f, "ENGINEERING", 0, 3.96, 1.29, 0.42, "b23a30")
    floor = 0.75
    f.box(m, 0, floor + 1.45, 0.45, 4.3, 3, 0.9, "4c5658")
    glazing(m, f, 3.6, floor, 0.93)
    for u in (-1.86, 0, 1.86):
        f.box(m, u, floor + 1.4, 0.95, 0.12, 2.8, 0.14, "c9ccc6")
    f.box(m, 0, floor + 2.92, 1.75, 5, 0.16, 2.2, "969a98")
    # Sill block closes the joint to the deck.
    f.box(m, 0, floor - 0.35, 0.95, 4.3, 0.7, 1.1, "b9b7ae")
    m.doors.append(f.pt(0, floor, 0.95))


def timber_screen(m, f, h):
    """54-web-naver-01, 02: maroon slats hung over the top floor of the entrance wall."""
    e = min(
        (e for e in edges(m.p.simplify(0.23)) if e.c * f.c + e.s * f.s > 0.9),
        key=lambda e: geo.LineString([e.xy(0), e.xy(e.w)]).distance(geo.Point(f.xy(0))),
    )
    lo, hi, pitch = h - 0.95, h + 2.3, 1.72
    count = int((e.w - 3.4) / pitch)
    if m.lod:
        face(m, e, 2.6, 2.6 + count * pitch, lo, hi, 0.3, "45322f")
        return
    for y in (lo + 0.18, h + 0.75, hi - 0.3):
        e.box(m, 2.6 + count * pitch / 2, y, 0.3, count * pitch, 0.07, 0.07, "45322f")
    for i in range(count + 1):
        u = 2.6 + i * pitch
        for v in (-0.15, 0.15):
            e.box(m, u + v, (lo + hi) / 2, 0.42, 0.2, hi - lo, 0.09, "5a3632")
        if i == count:
            break
        window = i % 2 != 0
        if window:
            face(m, e, u + 0.5, u + 1.22, h + 0.4, h + 1.95, 0.05, "2f3b3f")
            for v in (0.5, 1.22):
                e.box(m, u + v, h + 1.17, 0.07, 0.09, 1.6, 0.14, "4b4039")
            for y in (0.4, 1.17, 1.95):
                e.box(m, u + 0.86, h + y, 0.07, 0.8, 0.08, 0.14, "4b4039")
        m.instance(("slats54", window), lambda w=window: slats54(w), e, u + 0.86, lo, 0, 1, 1)


def slats54(window):
    m = Mesh()
    f = Wall(0, 0, 1, 0)
    for j in range(7):
        v = j * 0.167 - 0.5
        # Slats stop at the sill where a window looks out.
        top = 1.5 if window and j in (3, 4, 5) else 3.17
        face(m, f, v - 0.05, v + 0.05, 0.05, top, 0.4, "5a3632")
    return m


def studios(m):
    # Blank kiln / studio elevations alternate with short bands of side lights.
    from punched import row

    n = m.n
    h = m.count * 3.88
    wall = {
        "50": "5d483f",
        "51": "604b42",
        "52": "584339",
        "52-1": "5f483e",
        "53": "7c6049",
        "54": "51443d",
        "55": "382d28",
    }[n]
    p = m.p
    base = p.difference(m.cut)

    def corner(e):
        return geo.Point(e.xy(e.w / 2)).distance(geo.Point(70.6 - m.x, -254 - m.z))

    if n in FRONTS:
        f = entrance_axis(m)
        base = base.difference(recess(m, f, FRONTS[n][2] + 0.32, 2.02))
        if n == "54" and not m.lod:
            from fronts import niches54

            base = base.difference(geo.union_all(niches54(f)))
        lobby(m, f, 2.02)
    elif n in ("52", "52-1"):
        base = p.buffer(-2.3, join_style=2)
        for e in edges(p):
            if e.w > 6:
                m.piers.append(e.xy(1.74, -0.32))
                e.box(m, 1.74, 2, -0.32, 0.69, 4.6, 0.66, wall)
        if n == "52":
            # The road above stands a storey over the lower floor. Carry the
            # brick down flush there instead of leaving an open pit.
            from build import elevation

            banked = []
            for e in edges(p):
                x, z = e.xy(e.w / 2, 1.5)
                if elevation(m.x + x, m.z + z) - m.grade() > 2.7:
                    banked.append(geo.Polygon([e.xy(0), e.xy(e.w), e.xy(e.w, -2.4), e.xy(0, -2.4)]))
            base = base.union(geo.union_all(banked).intersection(p)).buffer(0.01, join_style=2)
            base = base.buffer(-0.01, join_style=2)
    m.block(base, -8, 4.56, wall)
    if n in ("52", "52-1") and not m.lod:
        for e in edges(base):
            if 5 < e.w < 12:
                # Several returns are shorter than a shutter bay. Preserve
                # the opening behind the pier and leave the door path clear.
                for u in (e.w * 0.27, e.w * 0.73):
                    if geo.Point(e.xy(u)).distance(geo.Point(m.door)) < 5.4:
                        continue
                    face(m, e, u - 1, u + 1, 1.06, 3.38, 0.07, "697b79")
                    e.box(m, u, 2.22, 0.11, 0.08, 2.34, 0.12, "453d37")
                    e.box(m, u, 2.66, 0.11, 2, 0.08, 0.12, "453d37")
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
        if e.w < 8 or (index % 3 == 1 and e.w < 18):
            continue
        if n == "55" and corner(e) < 15:
            continue  # Blank brick beside the number.
        for i in range(3, int(e.w) - 2, {"52": 5, "52-1": 5, "54": 3}.get(n, 8)):
            if n in FRONTS and geo.Point(e.xy(i)).distance(geo.Point(f.xy(0))) < 5.7:
                continue
            for k in range(0 if n in ("52", "52-1") else 1, m.count):
                if k == 0 and (m.lod or base.distance(geo.Point(e.xy(i))) > 0.1):
                    continue
                y = 1.5 + k * 3.88
                if m.lod:
                    face(m, e, i - 1, i + 1, y, y + 1.75, 0.043, "4d5557")
                    continue
                # Squarish windows; every other one has a slit beside it.
                row(m, e, y, 1.75, [(i, 1 if n == "54" else 2.1)], "studio")
                if i % 2 and n != "54":
                    row(m, e, y, 1.75, [(i + 2, 0.55)], "studio")
    if n == "55":
        m.wall = m.trim = "4a4642"
        # web-naver-01: two long lights stacked beside the corner that carries the number.
        e = min(edges(p.simplify(0.23)), key=corner)
        for y, t in ((7.4, 1.9), (5.3, 1.2)):
            row(m, e, y, t, [(e.w * 0.62, 4.4)], "studio")
    if n == "54":
        m.block(p, h, h + 2.68, wall, ROOF)
        for e in edges(p):
            if e.w > 1:
                e.box(m, e.w / 2, h + 2.72, -0.05, e.w + 0.1, 0.12, 0.36, "a5a49f")
        timber_screen(m, f, h)
    else:
        m.top(p, h, False)
    if n in ("52", "52-1"):
        # Glazed doors on the brick base behind the undercroft; place estimated.
        from precincts import entry

        at = geo.Point(m.door)
        e = min(
            (e for e in edges(base) if e.w > 6),
            key=lambda e: geo.LineString([e.xy(0), e.xy(e.w)]).distance(at),
        )
        u = min(max(geo.LineString([e.xy(0), e.xy(e.w)]).project(at), 3), e.w - 3)
        # Stand between the outer piers, not behind one.
        u = min(
            (3 + 0.1 * j for j in range(int((e.w - 6) * 10) + 1)),
            key=lambda v: (
                any(
                    abs((x - e.x) * e.c + (z - e.z) * e.s - v) < 2.3
                    and geo.Point(e.xy(v)).distance(geo.Point(x, z)) < 5
                    for x, z in m.piers
                ),
                abs(v - u),
            ),
            default=u,
        )
        entry(m, Wall(*e.xy(u), e.c, e.s), 2.6, sign=False)
        if not m.lod:
            # Narrow projecting brick pilasters with regularly spaced vents.
            for side in edges(p.simplify(0.23)):
                if side.w < 8:
                    continue
                pos = 1.74
                side.box(m, pos, 8.06, 0.11, 0.71, 7.06, 0.36, wall)
                for j in range(9):
                    face(m, side, pos - 0.08, pos + 0.08, 4.97 + j * 0.73, 5.09 + j * 0.73, 0.31, "362f2a")
                if n == "52-1" and side.w > 15 and -side.s > 0.65:
                    lettering(m, side, n, side.w - 2.05, h - 0.78, 0.14, 0.65, "e4ddd3")
        if not m.lod:
            m.doors.append(e.pt(u, 0, 0.2))
            for sign in (-1, 1):
                c = u + sign * 2.22
                if 0.75 < c < e.w - 0.75:
                    face(m, e, c - 0.62, c + 0.62, 1.21, 3.26, 0.08, "738686")
                    e.box(m, c, 2.53, 0.13, 1.26, 0.08, 0.11, "3d3430")
            e.box(m, u, 3.44, 0.13, 3.63, 0.24, 0.49, "634e42")
            for side in (-1, 1):
                e.box(m, u + side * 1.48, 1.71, 0.08, 0.17, 3.42, 0.35, "67534b")
    elif n not in ("50", "54"):
        m.entry()


def utilities(m):
    n = m.n
    if n == "40":
        # web-google-01: brick below a deep white band. The short west wall has
        # one wide roller shutter under a thin canopy in its right-hand bay.
        lip, h = 4.35, 6.43
        m.block(m.p, -8, lip, "614637")
        m.block(m.p, lip, h, "d6d6d1", ROOF)
        for e in edges(m.p.simplify(0.5)):
            west = -e.s < -0.9
            piers = (
                (0.36, e.w * 0.55, e.w - 0.36)
                if e.w < 25
                else [0.36 + i * (e.w - 0.72) / 7 for i in range(8)]
            )
            for u in piers if not m.lod else piers[::7]:
                e.box(m, u, lip / 2 - 2, 0.1, 0.72, lip + 4, 0.34, "dcdcd7")
            e.box(m, e.w / 2, lip + 0.12, 0.12, e.w + 0.24, 0.3, 0.36, "dcdcd7")
            if west:
                u = e.w * 0.55 + 4.05
                face(m, e, u - 2.1, u + 2.1, 0, 3.75, 0.05, "8d9696")
                if not m.lod:
                    for i in range(1, 19):
                        e.box(m, u, i * 0.2, 0.08, 4.2, 0.035, 0.07, "a3aaa9")
                for v in (-2.17, 2.17):
                    e.box(m, u + v, 1.9, 0.11, 0.14, 3.8, 0.2, "6f7675")
                e.box(m, u, 3.97, 0.75, 5.1, 0.17, 1.5, "a9aca9")
                m.doors.append(e.pt(u, 0, 0.1))
            elif e.w > 25 and m.lod:
                face(m, e, 0.9, e.w - 0.9, 2.95, 4.1, 0.04, "4b5a5e")
            elif e.w > 25:
                # Clerestory over ventilation panels along the photographed side.
                for l, r in itertools.pairwise(piers):
                    face(m, e, l + 0.5, r - 0.5, 2.95, 4.1, 0.04, "4b5a5e")
                    face(m, e, l + 0.5, r - 0.5, 0.5, 2.75, 0.04, "8b7663")
                    for v in (0, 0.33, 0.67, 1) if not m.lod else ():
                        e.box(m, l + 0.5 + v * (r - l - 1), 3.52, 0.07, 0.07, 1.15, 0.08, "c9cbc6")
        return
    if n == "15-1":
        # web-google-01 looks at the wall towards the road: a two-storey porch on
        # tall white columns around the passage, a car deck under its left half.
        from punched import local

        white, porch = "dadbd6", m.rect(-30, -0.8, 7, 21.6)
        front = local(m, -31.62, 0, "x", -1)
        m.block(m.p.difference(m.cut).difference(porch), -8, 5.4, "c9cbc7")
        m.block(m.p.intersection(porch).difference(m.cut), -8, -0.75, "a5a9a8")
        m.block(m.p.difference(porch), 5.4, 8.7, white)
        m.block(m.p, 8.7, 14.65, white, "9aa09e")
        m.slab(-26.45, 7.05, -0.8, 0.12, 3.3, 21.4, "55727b")
        m.slab(-28.4, 5.3, 0.5, 4, 0.32, 5.4, white)
        for z, w in ((-7.1, 9), (6.6, 6.6)):
            m.slab(-26.45, 2.2, z, 0.12, 5.7, w, "5b757c")
            if not m.lod:
                for i in range(int(w / 1.5) + 1):
                    m.slab(-26.55, 3.9, z - w / 2 + i * 1.5, 0.12, 9.4, 0.09, "e3e4df")
                m.slab(-26.55, 5.4, z, 0.16, 0.4, w, "e3e4df")
        # Doors in the left glass, one beside the open driveway.
        from landmarks import portal

        portal(m, -26.75, -6.2, (-1, 0), -0.75, 3.6)
        if not m.lod:
            m.doors.append(m.axis.pt(-26.95, -0.75, -6.2))
        for z, w in ((-10.6, 2), (-3.1, 1.2), (4.1, 1.1), (6.2, 1.1), (9.2, 1.5)):
            m.slab(-31.1, 3.95, z, 1.25, 9.6, w, "e6e6e1")
        front.box(m, -0.8, 9, 0.25, 22.2, 0.7, 0.9, "e6e6e1")
        for u in (-7.4, 7):
            for i in range(4):
                front.box(m, u + (i - 1.5) * 1.55, 12, 0.02, 0.6, 2.7, 0.6, "4a565a")
        # Fit the parking strip to the slightly skewed wall. The signed
        # coordinates here are relative to the porch, not a full wall edge.
        edge = min(
            edges(m.p),
            key=lambda e: geo.LineString([e.xy(0), e.xy(e.w)]).distance(geo.Point(front.xy(-17.6))),
        )
        px, pz = front.xy(-17.6)
        offset = (px - edge.x) * edge.c + (pz - edge.z) * edge.s
        parking = Wall(*edge.xy(offset), edge.c, edge.s)
        face(m, parking, -5.3, 5.3, 1.54, 4.15, 0.06, "4d676f")
        if not m.lod:
            for j in range(8):
                parking.box(m, -5.3 + j * 10.6 / 7, 2.84, 0.11, 0.09, 2.62, 0.16, "b5bdbc")
            parking.box(m, 0, 1.49, 0.17, 10.91, 0.17, 0.44, white)
            for j in range(1, 6):
                front.box(m, 0.5, 5.42 + j * 0.53, -4.95, 5.52, 0.05, 0.12, "849696")
            for j in range(4):
                front.box(m, -2.28 + j * 1.85, 7.02, -4.93, 0.09, 3.3, 0.13, white)
            for j in range(4):
                face(m, parking, -8.4, 43.1, 9.8 + j * 1.22, 9.83 + j * 1.22, 0.024, "c7c9c6")
            for j in range(21):
                u = -7.9 + 2.52 * j
                face(m, parking, u, u + 0.026, 8.83, 14.64, 0.028, "c7c9c6")
            # Raised glass stair head and setback return behind the right parapet.
            m.slab(-19.5, 17.08, 18.4, 7.8, 4.86, 8.4, "b7c0c1")
            m.slab(-19.5, 19.57, 18.4, 8.1, 0.16, 8.7, white)
            m.slab(-23.45, 15.97, 18.4, 0.13, 2.58, 8.21, "7b939e")
            for j in range(6):
                m.slab(-23.54, 15.97, 14.33 + j * 1.63, 0.12, 2.58, 0.08, white)
            for j in range(2):
                m.slab(-23.54, 17.32 + j * 1.05, 18.4, 0.11, 0.07, 8.38, white)
        parking.box(m, 0, -0.1, 0.03, 10.6, 2.9, 0.1, "33383a")
        for i in range(4):
            parking.box(m, -5.1 + i * 3.4, -0.1, 0.1, 0.34, 3, 0.2, "c9cbc7")
        for e in edges(m.p):
            if e.w > 3:
                e.box(m, e.w / 2, 15.2, -0.12, e.w, 1.1, 0.05, "8fccbb")
        for e in edges(m.p):
            if e.w < 28 or geo.Point(e.xy(e.w / 2)).distance(geo.Point(front.xy(0))) < 3:
                continue
            face(m, e, e.w * 0.33, e.w * 0.69, 5.48, 7.5, 0.06, "546770")
            for u in (0.31, 0.71):
                if m.cut.distance(geo.Point(e.xy(e.w * u))) > 1.22:
                    e.box(m, e.w * u, 4, 0.46, 1.17, 8.52, 1.84, LIME)
            e.box(m, e.w * 0.51, 8, 0.7, e.w * 0.43, 0.95, 2.46, LIME)
            for i in range(4):
                face(m, e, e.w * 0.77 + i * 0.97, e.w * 0.77 + i * 0.97 + 0.39, 8.3, 12.56, 0.09, "62777e")
        return
    if n == "44-1":
        m.count -= 1  # the fourth storey is the set-back roof pavilion
    h = m.ordinary()
    if n == "42-1":
        m.slab(-8, h * 0.59, 0, 5.87, h * 1.21, 10.47, "c1a354")
        m.slab(-8, h * 1.12, 5.32, 5.99, 1.24, 0.41, "dedccf")
    if n == "44-1":
        bank(m, h)
        m.cap(m.p, h + 0.31, "728c78")


def bank(m, h):
    # 44-1-web-google-01: a bowed white front, slatted steel sunshades over both
    # window bands, columns before the bank, and a tilted green glass roof.
    def arc(x):
        return -10.4 + 0.004 * x * x

    pt, step = m.axis.pt, 8.8 if m.lod else 2.2
    xs = [-25.5 + i * step for i in range(round(44 / step) + 1)]
    bow = geo.Polygon(
        [m.axis.xy(x, arc(x)) for x in xs] + [m.axis.xy(18.5, -8.5), m.axis.xy(-25.5, -8.5)]
    ).buffer(0)
    m.block(bow, 3.75, h + 0.5, "dcdcd7", ROOF, underside=True)
    for i, (a, b) in enumerate(itertools.pairwise(xs)):
        p, q = m.axis.xy(b, arc(b)), m.axis.xy(a, arc(a))
        w = ((q[0] - p[0]) ** 2 + (q[1] - p[1]) ** 2) ** 0.5
        e = Wall(*p, (q[0] - p[0]) / w, (q[1] - p[1]) / w, w)
        for y in (4.75, 8.35):
            face(m, e, 0, w, y, y + 1.95, 0.04, "5b7680")
            top = y + 2.05
            if m.lod:
                e.box(m, w / 2, top, 0.55, w, 0.14, 1.1, "b9b8b2")
                continue
            e.box(m, w / 2, y - 0.05, 0.08, w, 0.1, 0.2, "c9cbc8")
            e.box(m, 0, y + 0.98, 0.1, 0.13, 1.96, 0.16, "e4e4df")
            e.box(m, w / 2, y + 0.98, 0.08, 0.07, 1.96, 0.1, "8d9294")
            m.beam(e.pt(0.05, top + 0.12, 0), e.pt(0.05, top - 0.12, 1.3), 0.07, 0.1, "d6d5cf")
            for j in range(6):
                e.box(m, w / 2, top + 0.08 - j * 0.045, 0.2 + j * 0.21, w, 0.035, 0.1, "a19c95")
        if not m.lod:
            # Slats hang down over the ground floor glazing.
            for j in range(5):
                e.box(m, w / 2, 3.7 - j * 0.17, 0.35 + j * 0.16, w, 0.04, 0.09, "8f8a84")
        if i % (1 if m.lod else 2) == 0 and i:
            m.slab(b, 1.6, arc(b) + 0.5, 0.55, 4.6, 0.55, "d5d5d0")
    m.block(m.rect(-4, 0.4, 37, 12), h, h + 2.5, "7b929a", ROOF)
    glass = [(17.5, 4.6, -9), (17.5, 4.6, 7.6), (-24, 2.55, 7.6), (-24, 2.55, -9)]
    m.quad(*(pt(x, h + y + 0.16, z) for x, y, z in glass), "74a67e")
    m.quad(*(pt(x, h + y, z) for x, y, z in reversed(glass)), "74a67e")
    m.span((17.5, h + 4.68, -9), (-24, h + 2.63, -9), 0.3, 0.16, "e0e0da")
    if not m.lod:
        for x in range(-24, 18, 2):
            y = h + 2.5 + (x + 24) * 2.05 / 41.5
            m.span((x, y, -9), (x, y, 7.6), 0.05, 0.1, "d2dcd6")
        for x in range(-22, 16, 4):
            m.slab(x, h + 1.25, -5.65, 0.1, 2.5, 0.12, "dcdcd7")


def refine(m):
    n = m.n
    if n in ("24", "25", "26", "27", "33") or m.b["number"] == "919":
        terraces(m)
    elif n in ("57", "131", "133"):
        institutes(m)
    elif n == "15":
        from fronts import law15

        law15(m)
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
            wing = wing.buffer(-1.7, join_style=2).buffer(1.7, quad_segs=3)
        y = k * 4.1
        col = "deded8" if n != "133" else "d6d9db"
        m.block(wing, y, y + 4.1, col, "858e93")
        for e in edges(wing):
            if e.w < 0.4:
                continue
            if n == "57" and k == m.count - 1:
                from punched import porthole

                count = max(1, round(e.w / 3.88))
                for i in range(count):
                    a, b = i * e.w / count, (i + 1) * e.w / count
                    if not m.lod and e.w > 12:
                        center = 0.73 * a + 0.27 * b
                        m.instance("round57", porthole, e, center, y + 3.04, 0.08, 0.76, 0.76)
                        face(m, e, a + 0.06, b - 0.06, y + 0.34, y + 1.27, 0.1, "7193ad")
                        e.box(m, a, y + 2.05, 0.12, 0.1, 4.1, 0.28, "a4acb2")
                    m.quad(
                        e.pt(a, y + 0.26, 0.07),
                        e.pt(b, y + 0.26, 0.07),
                        e.pt(b, y + 3.92, 0.07),
                        e.pt(b, y + 3.92, 0.07),
                        "5a7bea" if i % 3 else "6d89ea",
                    )
                continue
            sill = {"131": 1.85, "57": 1.59}.get(n, 1.05)
            high = {"131": 2.8, "57": 3.05}.get(n, 2.75)
            margin = min(e.w * 0.08, 1.4) if n != "133" else 0
            if n == "131" and e.w < 3:
                continue
            face(m, e, margin, e.w - margin, y + sill, y + high, 0.06, "537786" if n != "133" else "3b5266")
            if m.lod:
                continue
            for i in range(1, int(e.w) - 1, 2):
                e.box(
                    m,
                    i,
                    y + (sill + high) / 2,
                    0.11,
                    0.134,
                    high - sill,
                    0.19,
                    col if n != "133" else STEEL,
                )
            if n == "133":
                # The band stops at the door frame instead of crossing the leaves.
                at = (m.door[0] - e.x) * e.c + (m.door[1] - e.z) * e.s
                gap = k == 0 and geo.LineString([e.xy(0), e.xy(e.w)]).distance(geo.Point(m.door)) < 1
                for l, r in [(-0.09, at - 1.52), (at + 1.52, e.w + 0.09)] if gap else [(-0.09, e.w + 0.09)]:
                    if r - l > 0.2:
                        e.box(m, (l + r) / 2, y + sill - 0.21, 0.19, r - l, 0.38, 0.68, col)
            if n == "57":
                e.box(m, e.w / 2, y + 0.34, 0.1, e.w, 0.27, 0.44, "bac2c4")
    if n == "57":
        # The convex lecture hall faces the southwest road. Two broken
        # ribbons follow the curve above a shaded, column-supported base.
        west = max(edges(p), key=lambda e: e.w)
        center = Wall(*west.xy(west.w / 2), west.c, west.s)
        count = 8 if m.lod else 16
        section = [
            (i * 26 / count - 13, 0.31 + 4.1 * (1 - (2 * i / count - 1) ** 2)) for i in range(count + 1)
        ]
        arc = geo.Polygon([center.xy(x, d) for x, d in [(-13, -0.3), *section, (13, -0.3)]])
        m.block(arc, 3.84, 12.03, "d8d9d1", "b3b4b2")
        for j, ((x, z), (X, Z)) in enumerate(itertools.pairwise(section)):
            a, b = center.xy(x, z), center.xy(X, Z)
            w = ((X - x) ** 2 + (Z - z) ** 2) ** 0.5
            e = Wall(*a, (b[0] - a[0]) / w, (b[1] - a[1]) / w, w)
            if j in (0, count - 1):
                continue
            for y in (5.37, 9.47):
                # The ribbons break round the middle fin and stop short of the ends.
                run = (2, 3, 4, 5, 8, 9, 10, 11, 12, 13) if y < 9 else (3, 4, 5, 8, 9, 10, 11, 12)
                if (j if not m.lod else 2 * j) not in run:
                    continue
                gap = 0.49 if not m.lod and j in (4, 8, 12) else 0.04
                face(m, e, gap, w - 0.04, y, y + 1.28, 0.056, "718890")
                if not m.lod:
                    e.box(m, w / 2, y - 0.04, 0.06, w, 0.11, 0.22, "c5c7c2")
                    e.box(m, w / 2, y + 0.64, 0.08, 0.06, 1.28, 0.07, "acb5b6")
        if not m.lod:
            center.box(m, -1.6, 7.9, 4.36, 0.9, 9.6, 0.5, "d8d9d1")
            center.box(m, -1.6, 1, 3.4, 1.1, 5.7, 1.2, "d8d9d1")
        # The storey under the curve is walled in, with a shallow shaded gap.
        under = geo.Polygon([center.xy(x, max(d - 1.5, -0.3)) for x, d in section])
        m.block(under.buffer(0), -8, 3.84, "c6c7c1")
        from fronts import beak57

        beak57(m, p, h)
        eave = p.buffer(1.25, join_style=2, mitre_limit=1.3)
        front = geo.Polygon([center.xy(x, d) for x, d in ((-60, -0.7), (60, -0.7), (60, 9), (-60, 9))])
        if not m.lod:
            m.block(eave.difference(front), h, h + 0.49, LIME, "939d9c")
    m.entry()


def annex(m):
    n = m.n
    if n == "125-2":
        m.block(m.p, -8, 0, "827765")
        m.facade(m.p, 0, 7.73, 2, "brick", "8d5744", "754e43")
        m.slab(15.9, 3.65, -3.38, 8.3, 0.55, 9.3, "413932")
        m.slab(17.34, 1.69, -3.38, 0.61, 3.38, 6.32, "393e3b")
        f = Wall(*m.axis.xy(17.76, -3.38), m.axis.s, -m.axis.c)
        from precincts import entry

        entry(m, f, 3.46, verified=True, sign=False)
        f.box(m, 0, -0.26, 0.68, 6.62, 0.56, 1.99, "b4ad9c")
        for side in (-1, 1):
            face(m, f, side * 2.49 - 0.55, side * 2.49 + 0.55, 0.18, 3.16, 0.04, "556d72")
            f.box(m, side * 3.11, 1.67, 0.13, 0.21, 3.33, 0.5, "382f2a")
        if not m.lod:
            lettering(m, f, "125-2", 0, 3.67, 2.38, 0.31, "d3b487")
        for z in (-6.8, 0.04):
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
        from precincts import entry, flats, frontage

        if m.b["number"] == "919":
            front = frontage(m, 586.4, -371.3, 3.6)
            m.nook = recess(m, Wall(*front.xy(-0.6), front.c, front.s), 2.2, 1.5)
        for lo, hi, k in ((4.62, 22.62, 0), (22.62, 29.82, 1), (29.82, 33.42, 2)):
            wing = m.p.intersection(m.rect(-k * 3, -k * 3, 51 - k * 6, 44 - k * 6))
            flats(m, wing, lo, hi, round((hi - lo) / 3.6), ground=not k)
            m.block(wing.buffer(0.23, join_style=2), hi - 0.07, hi + 0.2, "d2d2ce", "8e918c")
        # web-naver-03: a door set back between square piers, the name on the beam
        # over it, then a round glazed corner. The wall it stands on is inferred.
        f = frontage(m, 586.4, -371.3, 3.6)
        bay = Wall(*f.xy(-0.6), f.c, f.s)
        bow = geo.Point(f.xy(1.55, -0.7)).buffer(1.05, quad_segs=5)
        m.block(bow, 0, 3.6, "4d6269", underside=False)
        m.block(bow.buffer(0.08), 3.5, 3.95, "d9d2c4")
        f.box(m, -2.03, 2.31, -0.3, 0.72, 4.62, 0.62, "cbbda5")
        bay.box(m, 0, 2.31, -1.62, 2.3, 4.62, 0.16, "9b9282")
        bay.box(m, 0, 3.98, -0.32, 2.36, 1.3, 0.72, "e6e2d8")
        entry(m, bay, 1.8, depth=1.42, sign=False)
        if not m.lod:
            for e in edges(bow):
                e.box(m, 0, 1.75, 0.02, 0.06, 3.5, 0.08, "5f6668")
            from detail import lettering

            lettering(m, bay, "B동", 0, 4.0, 0.09, 0.62, "2e3335")
        return
    if m.n == "33":
        wing = m.p.difference(m.rect(17, 10, 22, 8))
        m.block(wing, -8, 0, "898d88")
        m.facade(wing, 0, 7.4, 2)
        m.facade(m.p, 7.4, 18.2, 3)
        for x in (7.2, 17, 26.8):
            m.slab(x, 3.52, 8.54, 0.74, 7.82, 0.73, LIME)
        m.block(m.p.buffer(0.46, join_style=2), 18.2, 18.44, LIME, "949d99")
        # web-google-01: a black curtain-wall corner, and beside it a plain brick
        # end with two stacks of dark slot windows.
        m.slab(-2.12, 5.6, 6.3, 10.24, 25.7, 8.1, "232528")
        m.slab(-10.45, 5.6, 3.2, 7.1, 25.7, 1.1, "b86c49")
        for f, w in (
            (Wall(*m.axis.xy(-2.12, 10.35), m.axis.c, m.axis.s), 10.24),
            (Wall(*m.axis.xy(-7.24, 6.3), -m.axis.s, m.axis.c), 8.1),
        ):
            if m.lod:
                break
            for i in range(round(w / 1.35) + 1):
                f.box(m, -w / 2 + i * w / round(w / 1.35), 9.2, 0.012, 0.035, 18.4, 0.024, "4d5559")
            for i in range(1, 11):
                f.box(m, 0, i * 1.75, 0.012, w, 0.035, 0.024, "4d5559")
        f = Wall(*m.axis.xy(-10.45, 3.75), m.axis.c, m.axis.s)
        for u in (-1.5, 1.2):
            for k in range(5):
                f.box(m, u, 2.1 + k * 3.6, 0.02, 0.95, 2.3, 0.06, "2b3438")
                f.box(m, u, 3.6 + k * 3.6, 0.02, 0.95, 0.7, 0.05, "6b4634")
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
        if not i:
            m.cores.append(wing)
        m.facade(wing, 0 if i == 0 else 3.8 + (i - 1) * 3.6, 3.8 + i * 3.6, 1)
    h = 3.8 + (top - 1) * 3.6
    roof = wing.buffer(1.5, join_style=2)
    m.block(roof, h, h + 0.5, LIME, "54744c" if n != "25" else "9b9d98")
    for e in edges(roof.simplify(0.4)):
        e.box(m, e.w / 2, h + 0.98, -0.16, e.w, 0.25, 0.28, "dcd9cd")
        for j in range(0 if m.lod else round(e.w / 3.1) + 1):
            e.box(m, j * e.w / max(1, round(e.w / 3.1)), h + 0.7, -0.17, 0.4, 0.38, 0.22, "cfccc0")
    if n == "24":
        # Hung white blades between the bays, granite blocks under the sills.
        for i in range(top - 1):
            wing = m.p.buffer(-0.98 + 0.35 * i, join_style=2)
            for e in edges(wing.simplify(0.035)):
                if gable(m, e) or e.w < 4:
                    continue
                if not i:
                    e.box(m, e.w / 2, 0.62, 0.17, e.w, 1.24, 0.06, "6b675f")
                    continue
                bays = max(1, round(e.w / BAYS[n][0]))
                for j in range(bays):
                    y = 3.8 + i * 3.6 - 0.74
                    u = (j + 0.03) * e.w / bays
                    # Cast blade as tall as the window, thickened along its outer edge.
                    if m.lod:
                        m.quad(
                            e.pt(u, y, 0.3),
                            e.pt(u, y, 1.8),
                            e.pt(u, y - 2.45, 1.95),
                            e.pt(u, y - 2.45, 0.3),
                            "e6e5df",
                        )
                        continue
                    a, b = u, u + 0.14
                    for x in (a, b):
                        m.quad(
                            e.pt(x, y, 0.3),
                            e.pt(x, y, 1.8),
                            e.pt(x, y - 2.45, 1.95),
                            e.pt(x, y - 2.45, 0.3),
                            "dedcd4",
                        )
                    m.quad(
                        e.pt(a, y - 2.45, 0.3),
                        e.pt(b, y - 2.45, 0.3),
                        e.pt(b, y - 2.45, 1.95),
                        e.pt(a, y - 2.45, 1.95),
                        "b5b4ae",
                    )
                    m.beam(e.pt(u + 0.07, y, 1.8), e.pt(u + 0.07, y - 2.45, 1.95), 0.26, 0.2, "cfcdc4")
                e.box(m, e.w / 2, 3.8 + i * 3.6 - 0.62, 0.95, e.w, 0.2, 1.3, "e6e5df")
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
