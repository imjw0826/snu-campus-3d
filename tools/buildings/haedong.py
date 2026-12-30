"""303. OSM parking boundary way 424912282 (ODbL) and Copernicus Sentinel-2
2019/2026 comparison. Estimated wing divisions, uncertainty 5–10 m, deck level 190.5 m.

The shared terrain owns the pedestrian deck, road bridge, planting and parking.
"""

import shapely as geo
from detail import bevel_box
from landmarks import portal
from mesh import Mesh, Wall, edges
from shapely.affinity import translate

WINGS = [
    geo.Polygon(ring)
    for ring in (
        [
            (-70, 1100),
            (-32, 1096),
            (-14, 1090),
            (-14, 1095),
            (-21.5, 1108.5),
            (-49, 1113.5),
            (-70, 1113.5),
        ],
        [(-42, 1072), (-15, 1072), (-14, 1090), (-32, 1096), (-42, 1097)],
        # Bent round the court. Its far end closes the north side of the yard.
        [
            (-70, 1052),
            (-34, 1048.5),
            (-14.5, 1051),
            (-14, 1072),
            (-34, 1072),
            (-38, 1063.5),
            (-70, 1066),
        ],
    )
]
FOOTPRINT = geo.union_all(WINGS)


def opening(narrow):
    m = Mesh()
    e = Wall(0, 0, 1, 0)
    # Prototype scaled to the actual bay width.
    t = 0.13 if narrow else 0.069
    m.quad(
        (-0.5, 1.035, 0.155),
        (0.5, 1.035, 0.155),
        (0.5, 3.165, 0.155),
        (-0.5, 3.165, 0.155),
        "576f7a",
    )
    e.box(m, 0, 2.1, 0.178, t * 0.58, 2.13, 0.088, "acb5b7")
    e.box(m, 0, 1, 0.196, 1 + t * 1.5, 0.124, 0.45, "cdd2d3")
    for side in (-1, 1):
        e.box(m, side * (0.5 + t * 0.35), 2.09, 0.19, t, 2.2, 0.46, "e5e6e3")
    return m


def panel_wall(m, p, bottom, floors):
    h = floors * 3.72
    m.block(p, bottom, bottom + h, "d8d9d6", "a5adaf")
    for e in edges(p):
        bays = max(1, round(e.w / 2.47))
        w = e.w / bays
        for k in range(floors):
            y = bottom + 3.72 * k
            e.box(m, e.w / 2, y + 0.09, 0.064, e.w, 0.18, 0.19, "b9bfc0")
            if m.lod:
                m.quad(
                    e.pt(0.1, y + 1, 0.11),
                    e.pt(e.w - 0.1, y + 1, 0.11),
                    e.pt(e.w - 0.1, y + 3, 0.11),
                    e.pt(0.1, y + 3, 0.11),
                    "738991",
                )
                continue
            for j in range(bays):
                u = (j + 0.5) * w
                key = (j * 5 + k * 3 + j * k) % 13
                if key in (0, 4):
                    continue
                width = w * (0.33 if key in (2, 7, 9) else 0.65)
                narrow = key in (2, 7, 9)
                m.instance(
                    ("303", narrow),
                    lambda narrow=narrow: opening(narrow),
                    e,
                    u,
                    y,
                    0,
                    width,
                    1,
                )
        e.box(m, e.w / 2, bottom + h + 0.25, 0, e.w + 0.19, 0.55, 0.31, "e3e3df")


def haedong(m):
    south, center, north = [translate(p, -m.x, -m.z) for p in WINGS]
    # The podium is deliberately cut back behind the public road. Keep
    # the service bay open on the east side, below the bridge abutment.
    for wing in (north, south, center):
        base = wing.buffer(-1.26 if wing is north else -0.84, join_style=2)
        if wing is north:
            base = base.difference(m.rect(-14, 1060, 4, 6.4))
        m.block(base, -14, 0, "a5a29a")
        m.block(wing, -0.35, 0.08, "b6b4ac")
        m.facade(wing.buffer(-0.59, join_style=2), 0.08, 3.89, 1, "shop", "71848a", "4d5c65")
    panel_wall(m, south, 3.89, 5)
    # The high corner kicks out over the recessed glass ground floor.
    tip = north
    m.slab(-15, 3.7, 1061, 2.1, 0.45, 21, "bbbcb8")
    panel_wall(m, tip, 3.89, 4)
    from precincts import skin

    skin(m, center, 3.89, 21.95, 5, "558698", "glass", 2.15)
    for e in edges(center):
        for y in (4, 7.6, 11.2, 14.8, 18.4, 22.13):
            e.box(m, e.w / 2, y, 0.19, e.w + 0.12, 0.16, 0.51, "40596c")
    for j in range(4):
        for i in range(6):
            x, z = -32 + i * 3.25, 1086.2 + j * 2.21 - i * 0.82
            if not center.contains(geo.Point(m.axis.xy(x, z))):
                continue
            m.span((x, 22.91, z - 0.94), (x, 22.22, z + 0.94), 0.12, 3.14, "30495e")
            m.slab(x, 22.33, z, 1.76, 0.68, 0.15, "818789")
    # Lower door and concrete reveal beneath the road crossing.
    m.slab(-15.1, -3, 1060, 1.83, 6, 6.5, "686968")
    portal(m, -14, 1060, (1, 0), -6, 3.3)
    for z in (1057.51, 1062.45):
        for k in range(17):
            m.slab(-14.03, -5.84 + 0.214 * k, z, 0.21, 0.115, 1.54, "92918b")
    m.slab(-14.7, 1.88, 1068, 1.3, 3.79, 6.1, "53646b")
    portal(m, -14, 1068, (1, 0), 0, 3.39)
    for wing in (south, north):
        for e in edges(wing):
            if e.w > 20 or e.w < 7 or e.s > -0.55:
                continue
            bevel_box(m, e, e.w / 2, -0.3, 0.045, e.w, 0.82, 0.28, 0.04, "854b3d")
            if not m.lod:
                for i in range(1, int(e.w * 5)):
                    e.box(m, i * 0.2, -0.3, 0.22, 0.066, 0.8, 0.12, "a56855")


def configure(m):
    # Published anchor of the model; it stays put when the footprint is refined.
    m.x, m.z = -37.432, 1083.764
    m.axis = Wall(-m.x, -m.z, 1, 0)
    m.p = translate(FOOTPRINT, -m.x, -m.z)
    m.cut = geo.GeometryCollection()
    m.w, m.d = 60, 70
    m.kind, m.wall, m.trim = "glass", "dfdfdd", "bec2be"
    m.count = 6
    m.door = m.axis.xy(-14, 1068)
