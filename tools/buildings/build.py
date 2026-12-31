"""Generate stand-alone campus meshes from the checked-in survey and photo profiles."""

import base64
import itertools
import json
import struct
from math import atan2, cos, hypot, pi, radians, sin
from pathlib import Path

import crossings
import elevations
import haedong
import shapely as geo
from detail import (
    CURTAINED,
    cooler,
    engineering_entrance,
    glazing,
    skylight,
    tower_skin,
)
from facilities import accents, finishes, models, roadside_science
from fittings import fit_out
from landmarks import special
from mesh import Mesh, Wall, edges, parts
from shapely.affinity import translate
from shapely.ops import nearest_points

special.update(models)
root = Path(__file__).resolve().parents[2]
out = root / "dist/world2/buildings"
(out / "lod").mkdir(parents=True, exist_ok=True)
source = (root / "dist/data/map-data.js").read_text(encoding="utf-8")


def dataset(name):
    value = source.split(f"export const {name} = ", 1)[1]
    return json.JSONDecoder().raw_decode(value)[0]


campus, profiles = dataset("campus"), dataset("profiles")
# The unnamed survey rectangle overlaps the 149 grandstand.
buildings = [b for b in campus["buildings"] if not b.get("parent") and b["id"] != "1469808348"]
buildings.append(
    {
        "number": "gate",
        "id": "gate",
        "name": "정문",
        "footprint": campus["gate"]["points"],
        "holes": [],
        "height": 17,
    }
)
records = {b["number"]: b for b in buildings if b["number"]}
dx = 111320 * cos(radians(37.46))
sx = dx / (111320 * cos(radians(campus["origin"][1])))
sz = 110950 / 111132


def project(x, z):
    return sx * x + dx * (campus["origin"][0] - 126.952), sz * z + 110950 * (37.46 - campus["origin"][1])


def polygon(b):
    return geo.Polygon(
        [project(*p) for p in b["footprint"]],
        [[project(*p) for p in r] for r in b["holes"]],
    )


sites = {n: polygon(b) for n, b in records.items()}
streets = [
    (r, geo.LineString([project(*p) for p in r["points"]]))
    for r in campus["streets"]
    if len(r["points"]) > 1 and not r.get("area")
]
walks = [l for r, l in streets if r["type"] in ("footway", "pedestrian", "steps", "path")]
tree = geo.STRtree(walks)
terrain = campus["terrain"]
samples = base64.b64decode(terrain["data"])


def elevation(x, z):
    u = ((x - dx * 0.0025) / sx - terrain["x0"]) / terrain["step"]
    v = ((z - 221.9) / sz - terrain["z0"]) / terrain["step"]
    i = max(0, min(terrain["cols"] - 2, int(u)))
    j = max(0, min(terrain["rows"] - 2, int(v)))
    t = max(0, min(1, u - i))
    s = max(0, min(1, v - j))

    def h(i, j):
        return struct.unpack_from("<H", samples, 2 * (j * terrain["cols"] + i))[0] * terrain["scale"]

    return (1 - t) * ((1 - s) * h(i, j) + s * h(i, j + 1)) + t * ((1 - s) * h(i + 1, j) + s * h(i + 1, j + 1))


doors = campus["features"]["entrance"]
# Storey counts and finishes read from the archive where possible. Unmeasured values are estimates.
floors = {
    "25-1": 6,
    "40": 1,
    "41": 2,
    "45": 2,
    "47": 3,
    "66": 2,
    "30-2": 1,
    "69": 6,
    "22": 4,
    "60": 5,
    "62": 6,
    "62-1": 7,
    "63": 6,
    "58": 4,
    "65": 2,
    "71-2": 3,
    "109": 3,
    "111": 2,
    "301": 15,
    "302": 10,
    "151": 5,
    "38": 5,
    "39": 6,
    "50": 3,
    "52": 3,
    "53": 4,
    "54": 3,
    "55": 3,
    "67": 3,
    "83": 5,
    "101": 6,
    "900": 7,
    "901": 8,
    "902": 8,
    "906": 8,
    "915": 9,
    "916": 9,
    "917": 9,
    "919": 9,
    "920": 2,
    "921": 4,
    "922": 4,
    "923": 4,
    "924": 4,
    "925": 4,
    "926": 4,
    "931": 5,
    "932": 5,
    "933": 5,
    "934": 5,
    "935": 5,
    "940": 8,
    "943": 6,
    "945": 7,
    # SNU 2023 energy audit tender 20231013237, schedule of buildings.
    # These are above-grade levels. Floor-to-floor dimensions are estimates.
    **dict.fromkeys(("44", "70", "125", "125-2", "139-1", "98"), 2),
    **dict.fromkeys(("52-1", "51", "84", "97", "121", "941"), 3),
    **dict.fromkeys(
        (
            "43-1",
            "32-1",
            "44-1",
            "68-1",
            "113",
            "141",
            "5",
            "6",
            "7",
            "10",
            "11",
            "13",
            "19",
            "23",
            "24",
            "80-1",
            "941-1",
        ),
        4,
    ),
    **dict.fromkeys(("135", "142", "9", "18", "26", "126", "129", "130", "153", "137-2", "20"), 5),
    **dict.fromkeys(("10-1", "17", "127", "138"), 6),
    # Register, Bongcheon san 4-2 and Sillim san 56-1. GSDS occupies 4F/5F of 43.
    "122-4": 5,
    "76": 2,
    "43": 5,
    # Estimates from gross areas in tender 20240824927 and mapped footprints.
    "122-7": 5,
    "936": 5,
    "500": 6,
    "502": 6,
    "300": 5,
    "71": 4,
    "8": 6,
}
# Paving in front of a door against the survey anchor, read from the merged terrain.
SILLS = {
    "15": 0.7,
    "32-1": 0.68,
    "7": 0.3,
    "43-1": -0.2,
    "57": -0.4,
    "80": -0.5,
    "220": 0.4,
    "925": -0.17,
    "941": -0.19,
    "r9741477": 1.1,
}
# Doors drawn at the mapped opening without a photograph of the threshold.
LISTED = ("1", "41", "47", "57", "222")
glass = "476270"
silver = "d6d9d5"
dark = "36434a"
white = "eae7da"
stone = "c9c4b7"
roof = "949b98"


def palette(n, b):
    if n in finishes:
        return finishes[n]
    profile = profiles.get(n, {})
    wall = profile.get("wall", "#c8c2b5").strip("#")
    if n in ("60", "62", "24", "34", "35", "29"):
        return "grid", "c4bba8", white
    if n in (
        "1",
        "2",
        "3",
        "5",
        "6",
        "7",
        "9",
        "10",
        "11",
        "12",
        "13",
        "18",
        "19",
        "22",
        "23",
        "25",
        "26",
        "27",
        "30",
        "31",
        "33",
        "36",
        "37",
    ):
        return "brick", wall if n not in ("30", "31", "33", "37") else "b67860", white
    if n in (
        "301",
        "302",
        "38",
        "4",
        "940",
        "943",
        "113",
        "16-1",
        "83",
        "71-2",
        "39",
        "86",
    ):
        return "glass", "678999", "b9c8c9"
    if n in ("8", "101", "67", "64", "28", "152"):
        return "fin", "9b7159" if n in ("8", "101", "67") else "aaa99f", "443e3c"
    if n == "25-1":
        return "ribbon", "a45741", "bbb8a7"
    if n in ("23", "26"):
        return "brick", "746354", white
    if n == "22":
        return "brick", "9a8474", "dacfb9"
    if n in (
        "58",
        "59",
        "59-1",
        "109",
        "50",
        "51",
        "52",
        "53",
        "54",
        "55",
        "920",
        "141",
        "142",
        "143",
    ):
        return "brick", "5a362f" if n == "58" else "93594b" if n == "109" else "805648", "d5cec0"
    if n.isdigit() and 900 <= int(n) < 940:
        k = int(n)
        if k < 919:
            return "dorm", "d7ad84" if k < 915 else "bf9982", "f3e4cf"
        if k == 919:
            return "dorm", "dddcd5", "adaea9"
        if k < 930:
            return "pier", "775146", "d6cbb7"
        return "ribbon", "ae6e53", "ddd8c8"
    if n in ("16", "63", "71", "65", "111", "70", "57"):
        return (
            "ribbon",
            {
                "16": "dcdedd",
                "63": "dededa",
                "65": "5f4f4c",
                "111": "825e4d",
                "71": "cabb9d",
            }.get(n, "d2cbbe"),
            "3d4042" if n == "65" else white,
        )
    if b.get("area", 0) < 200 or "저장" in b["name"]:
        return "utility", "b1b6b3", "747f82"
    if "아파트" in b["name"] or n == "946":
        return "dorm", "d7cabc", "f3eddf"
    if "실험" in b["name"] or n in ("316", "330", "331", "68"):
        return "shed", "a9afb0", "e1ded1"
    if "연구" in b["name"] or "공학" in b["name"]:
        return "ribbon", wall, "e2e4df"
    return "pier", wall, profile.get("trim", "#eceadf").strip("#")


def bay(kind, wall, trim, variant):
    # Unit bay. Opaque piers and deep lintels stand proud of the glazing plane.
    m = Mesh()

    def slab(x, y, w, h, d, t, c):
        # Only exposed faces and reveals. The wall closes the back.
        L, R = x - w / 2, x + w / 2
        B, T = y - h / 2, y + h / 2
        Z = d + t / 2
        m.quad((L, B, Z), (R, B, Z), (R, T, Z), (L, T, Z), c)
        if d == 0.025 or (w == 1 and h > 0.09):
            # Darken glazing under the head and the recessed edge of each sill.
            for i, factor in enumerate((0.72, 0.87, 1.12, 0.98) if d == 0.025 else (0.83, 0.88, 1, 1)):
                rgba = m.colors[-4 + i]
                m.colors[-4 + i] = tuple(min(255, round(v * factor)) for v in rgba[:3]) + (255,)
        if t < 0.08:
            return
        if w < 0.49:
            for u in (L, R):
                m.quad((u, B, Z), (u, B, 0), (u, T, 0), (u, T, Z), c)
        else:
            for v in (B, T):
                m.quad((L, v, Z), (R, v, Z), (R, v, 0), (L, v, 0), c)

    pane = ["496373", "557481", "384d5b", "68838a"][variant % 4]
    low, high, post, depth = {
        "grid": (0.25, 0.91, 0.046, 0.64),
        "brick": (0.29, 0.81, 0.13, 0.22),
        "dorm": (0.32, 0.76, 0.23, 0.19),
        "pier": (0.26, 0.86, 0.16, 0.34),
        "ribbon": (0.30, 0.84, 0.038, 0.22),
        "glass": (0.13, 0.98, 0.014, 0.085),
        "fin": (0.06, 0.99, 0.20, 0.40),
        "shop": (0.04, 0.97, 0.015, 0.14),
        "shed": (0.57, 0.88, 0.075, 0.16),
    }.get(kind, (0.3, 0.8, 0.11, 0.2))
    if kind == "fin" and variant % 2:
        post = 0.33
    if kind == "brick" and variant == 3:
        low = 0.41
    if kind == "glass" and variant % 2:
        pane = "6f919e"
    if kind == "glass":
        palette = {
            "568c90": ("488e94", "62a3a0", "43868c"),
            "6da59f": ("538c86", "629e98", "467f7b"),
            "334c56": ("354f58", "496770", "385962"),
        }.get(wall, ("7495a6", "819da9", "607f92"))
        pane = palette[variant % 3]
    elif kind == "fin":
        pane = ["2e3e4b", "425362", "202d36"][variant % 3]
    elif kind == "dorm":
        pane = ["548384", "6f9693", "45696b"][variant % 3]
    slab(0, (low + high) / 2, 1, high - low, 0.025, 0.04, pane)
    slab(0, low / 2, 1, low, 0.07, 0.14, wall)
    slab(0, (1 + high) / 2, 1, 1 - high, 0.07, 0.14, wall)
    for s in [-1, 1]:
        slab(s * (0.5 - post / 2), (low + high) / 2, post, high - low, 0.09, 0.18, wall)
    if kind in ("grid", "brick", "pier", "fin", "glass", "shed", "shop"):
        slab(
            -0.5 + 0.022,
            0.5,
            0.044,
            1,
            depth / 2 + 0.015,
            depth,
            trim if kind != "pier" else wall,
        )
    if kind in ("brick", "grid", "ribbon", "pier", "dorm"):
        slab(0, 0.965, 1, 0.07, 0.16, 0.32, trim if kind != "dorm" else wall)
    if kind != "fin":
        slab(
            0,
            (low + high) / 2,
            0.021,
            high - low,
            0.075,
            0.055,
            dark if kind != "shop" else silver,
        )
        slab(0, low + (high - low) * 0.71, 1 - 2 * post, 0.018, 0.07, 0.045, "889898")
    slab(0, low, 1 - 2 * post, 0.023, 0.13, 0.18, trim)
    # Reveal liners, shadowed returns and projecting drip caps. Open faces
    # are shared with the backing wall; the bead never crosses the glass.
    if kind in ("brick", "grid", "ribbon", "pier", "dorm", "shed"):
        reveal = max(0.23, depth - 0.06)
        for side in (-1, 1):
            u = side * (0.5 - post)
            v = u + side * 0.019
            m.quad(
                (u - side * 0.02, low, 0.05),
                (u - side * 0.02, high, 0.05),
                (v, high, reveal),
                (v, low, reveal),
                "596063",
            )
            m.tone(0.5, 0.36, 0.85, 1.05)
            m.quad(
                (v, low, reveal),
                (v, high, reveal),
                (v + side * 0.017, high, reveal + 0.012),
                (v + side * 0.017, low, reveal + 0.012),
                trim,
            )
        r = 0.5 - post
        m.quad(
            (-r, high - 0.035, 0.05),
            (r, high - 0.035, 0.05),
            (r, high + 0.017, reveal),
            (-r, high + 0.017, reveal),
            "494c4b",
        )
        m.tone(0.45, 0.45, 0.8, 0.8)
        m.quad(
            (-r, low, 0.06),
            (r, low, 0.06),
            (r, low - 0.019, reveal + 0.13),
            (-r, low - 0.019, reveal + 0.13),
            trim,
        )
        m.quad(
            (-r, low - 0.019, reveal + 0.13),
            (r, low - 0.019, reveal + 0.13),
            (r, low - 0.035, reveal + 0.13),
            (-r, low - 0.035, reveal + 0.13),
            "777873",
        )
    if kind in ("glass", "shop"):
        slab(0, 0.67, 1, 0.012, 0.084, 0.065, "435159")
    return m


def strips(m, p, h, col, t=0.18, w=0.25):
    for e in edges(p):
        e.box(m, e.w / 2, h, 0, e.w + 0.035, t, w, col)


class Model(Mesh):
    def __init__(self, b, lod):
        super().__init__()
        self.lod = lod
        self.b = b
        self.n = n = b["number"] or (
            b["name"] if b["name"].isdigit() else "919" if b["name"].startswith("919") else ""
        )
        self.doors = []
        self.cores, self.piers = [], []
        self.shut = geo.Polygon()
        if n == "303":
            haedong.configure(self)
            return
        poly = polygon(b)
        self.x, self.z = poly.centroid.coords[0]
        self.p = translate(poly, -self.x, -self.z)
        if n == "gate":
            a, bp = list(self.p.exterior.coords)[:2]
            angle = atan2(bp[1] - a[1], bp[0] - a[0])
            self.axis = Wall(0, 0, cos(angle), sin(angle))
            self.door = (0.0, -1.5)
            return
        box = b["box"]
        angle = box["angle"]
        cx, cz = project(*box["center"])
        self.axis = Wall(cx - self.x, cz - self.z, cos(angle), sin(angle))
        self.w, self.d = box["width"], box["depth"]
        self.kind, self.wall, self.trim = palette(n, b)
        if n in elevations.BAYS:
            self.wall, self.trim = elevations.BAYS[n][4:6]
        if n in ("42", "135", "69", "142", "920"):
            self.kind, self.wall, self.trim = (
                "brick",
                {"69": "b76440", "142": "aa7056", "920": "924f40"}.get(n, "926353"),
                "c2b5a6",
            )
        if n in ("41", "42-1", "45", "47", "44-1"):
            self.kind, self.wall, self.trim = "ribbon", "babbb9", "d3d4d2"
        # The single shared survey outline fits the 5,124 m² Daelim Hall.
        # 117 is a separate 184 m² pump house with no verified position here.
        self.count = floors.get(
            "137-2" if b["id"] == "439687815" else n,
            b.get("floors") or profiles.get(n, {}).get("floors") or max(1, round(b["height"] / 3.6)),
        )
        if b["id"] == "1437075588":  # OSM building:levels, (-614,-936)
            self.count = 1
        self.paths = []
        for r, l in streets:
            # These ways cross a footprint without a tunnel tag.
            if (
                not r.get("tunnel")
                and n not in ("302", "10-1", "60")
                and r["id"]
                not in (
                    "300587511",
                    "455018305",
                    "436516334",
                    "456487344",
                    "482456396",
                    "482456399",
                )
            ):
                continue
            if l.intersects(poly) and l.intersection(poly).length > 1:
                self.paths.append(
                    translate(l, -self.x, -self.z).buffer(3.65 if r["type"] == "service" else 2.55)
                )
        if b["id"] == "329398175":  # grand stair between 62 and 62-1 (world2 observed.py)
            stair = geo.LineString([(-15.5, 145.3), (8, 160)])
            self.paths.append(translate(stair, -self.x, -self.z).buffer(6.1, cap_style="square"))
        if n == "222":
            self.paths.append(crossings.path(self, streets, "1185265108").buffer(2.04, cap_style=3))
        if n == "59":
            west = geo.LineString([(58.6, -565.7), (41, -567), (28, -567)])
            self.paths.append(translate(west, -self.x, -self.z).buffer(2.86, cap_style=3))
            self.paths.append(crossings.path(self, streets, "1185328117").buffer(2.89, cap_style=3))
        elif n == "43-2":
            self.paths.append(crossings.path(self, streets, "1485386283").buffer(3.36, cap_style=3))
        self.cut = geo.union_all(self.paths)
        candidates = [(main, geo.Point(project(x, z))) for x, z, main, i in doors if i == b["id"]]
        if candidates:
            _, pt = min(
                candidates,
                key=lambda t: (-t[0], t[1].distance(walks[tree.nearest(t[1])])),
            )
        else:
            pt = nearest_points(poly.exterior, walks[tree.nearest(poly.exterior)])[0]
        self.door = nearest_points(self.p.exterior, geo.Point(pt.x - self.x, pt.y - self.z))[0].coords[0]

        # Survey roads are narrower than the visual mesh in these places.
        # Keep the original centroid and terrain sample when trimming the wall.
        for key, radius in {
            "11": [("456540230", 3.83)],
            "14": [("456540198", 3.21), ("167982827", 3.21)],
            # Both walls clear the stair that climbs the slot between 53 and 54.
            "53": [("460872143", 1.75)],
            "54": [("168003065", 3.16), ("460872143", 1.75)],
            "135": [("457001563", 3.82)],
            "44-1": [("456934305", 3.52)],
            "52": [("457199080", 3.18)],
            "55": [("456534589", 3.24)],
            "69": [("460919048", 3.39)],
            "81": [("424949430", 3.29)],
            "85": [("424949430", 3.64)],
            "105": [("424949441", 3.61)],
            "143": [("435329625", 3.31)],
            "924": [("482456401", 4.07)],
            "932": [("440451940", 3.89), ("440451840", 4.28)],
            "933": [("481901201", 4.27)],
            "934": [("481901201", 4.65)],
            "941": [("481787201", 3.42)],
        }.get(n, []):
            clear = crossings.path(self, streets, key).buffer(radius, quad_segs=4)
            self.p = max(parts(self.p.difference(clear)), key=lambda p: p.area)
        if n == "65":
            # The porch runs back under the hall to its glazed doors.
            self.cut = self.cut.union(self.rect(36.6, 0, 6.6, 17.2))
        if n == "310":
            self.cut = self.cut.union(self.rect(-1, -16.91, 19.5, 10))

    def grade(self):
        return elevation(self.x + self.door[0], self.z + self.door[1])

    def foundations(self):
        # Sample along long sides too. On steep slopes keep the lower floors
        # behind the same wall plane, with continuous basement spandrels.
        low = min(elevation(x + self.x, z + self.z) for x, z in self.p.segmentize(6).exterior.coords)
        depth = max(8, self.grade() - low + 6)
        if self.n in ("30", "55", "57-1", "221", "85", "502", "37"):
            from landmarks import basement

            basement(self)
        if depth < 8.05 or self.n == "149":
            return
        # 301 has basement glazing beneath -6. Extend only the slab and pier feet.
        if self.n == "301":
            self.vertices = [(x, -depth if y in (-8, -7) else y, z) for x, y, z in self.vertices]
        else:
            floor = -10.5 if self.n == "62-1" else -6
            self.vertices = [(x, -depth if y <= floor else y, z) for x, y, z in self.vertices]
        if self.lod or depth < 11 or self.n in ("55", "62-1", "301", "302"):
            return
        for e in edges(self.p):
            if e.w < 4:
                continue
            y = self.grade() - elevation(self.x + e.xy(e.w / 2)[0], self.z + e.xy(e.w / 2)[1])
            if y < 4:
                continue
            for level in range(1, int(y / 3.6) + 1):
                e.box(self, e.w / 2, -3.6 * level, -1.3, e.w, 0.34, 2.68, "797f7c")

    def rect(self, x, z, w, d):
        return geo.Polygon(
            [self.axis.xy(x + i * w / 2, z + j * d / 2) for i, j in [(-1, -1), (1, -1), (1, 1), (-1, 1)]]
        )

    def slab(self, x, y, z, w, h, d, col):
        self.axis.box(self, x, y, z, w, h, d, col)

    def span(self, a, b, w, t, col):
        self.beam(self.axis.pt(*a), self.axis.pt(*b), w, t, col)

    def facade(self, p, lo, hi, count, kind=None, wall=None, trim=None, *, roofed=False):
        if not self.lod and self.n in elevations.BAYS and kind not in ("shop", "glass", "utility"):
            elevations.courses(self, p, lo, hi, count)
            return
        kind = kind or self.kind
        wall = wall or self.wall
        trim = trim or self.trim
        h = (hi - lo) / count
        # For the distant ordinary shell the parapet is already the cap.
        if self.lod and roofed:
            for e in edges(p):
                self.quad(e.pt(0, lo), e.pt(e.w, lo), e.pt(e.w, hi), e.pt(0, hi), wall)
        else:
            self.block(p, lo, hi, wall, roof)
        for e in edges(p.simplify(0.007, preserve_topology=True)):
            if e.w < 1.65 or kind == "utility":
                continue
            # Never bridge a concavity with a row of windows.
            if geo.Point(e.xy(e.w * 0.5)).distance(p.boundary) > 0.08:
                continue
            if self.lod:
                if e.w > 4 and not (
                    self.n in elevations.BRICK_HALLS | elevations.SCIENCE and elevations.gable(self, e)
                ):
                    for k in range(count):
                        y = lo + (k + 0.56) * h
                        self.quad(
                            e.pt(0.25, y - h * 0.23, 0.12),
                            e.pt(e.w - 0.25, y - h * 0.23, 0.12),
                            e.pt(e.w - 0.25, y + h * 0.23, 0.12),
                            e.pt(0.25, y + h * 0.23, 0.12),
                            elevations.BAYS[self.n][-1] if self.n in elevations.BAYS else glass,
                        )
                continue
            pitch = {
                "glass": 1.77,
                "shop": 2.05,
                "grid": 3.08,
                "fin": 2.35,
                "dorm": 3.7,
                "shed": 4.2,
            }.get(kind, 3.26)
            num = max(1, round(e.w / pitch))
            pitch = e.w / num
            for k in range(count):
                for j in range(num):
                    v = (j * 17 + k * 7 + j * k) % 11
                    v = 3 if k == count - 1 and kind == "brick" else (1 if v < 3 else 2 if v == 5 else 0)
                    self.instance(
                        (kind, wall, trim, v),
                        lambda v=v: bay(kind, wall, trim, v),
                        e,
                        (j + 0.5) * pitch,
                        lo + h * k,
                        0.012,
                        pitch,
                        h,
                    )
            if kind in ("grid", "brick", "ribbon", "shop"):
                for k in range(count + 1):
                    t = 0.85 if kind == "grid" else 0.42
                    e.box(
                        self,
                        e.w / 2,
                        lo + k * h,
                        0.5 * t,
                        e.w + 0.12,
                        0.26 if kind == "grid" else 0.16,
                        t,
                        trim,
                    )

    def base(self, p, h, setback=0, piers=False):
        core = p.buffer(-setback, join_style=2) if setback else p
        if core.is_empty:
            core = p
        core = core.difference(self.cut)
        self.cores.append(core)
        self.block(core, -8, 0, "827f76")
        self.facade(core, 0, h, 1, "shop" if self.kind != "utility" else "utility", dark, silver)
        if piers:
            for e in edges(p):
                if e.w < 4:
                    continue
                n = max(1, round(e.w / (8.62 if self.n == "60" else 6.7)))
                for j in range(n):
                    u = (j + 0.5) * e.w / n
                    if self.n == "302" and self.rect(-21.6, -24.7, 2.7, 8.85).covers(
                        geo.Point(e.xy(u, -0.48))
                    ):
                        continue
                    if self.n == "143" and geo.Point(e.xy(u)).distance(geo.Point(7.5, 3.2)) < 3:
                        # The service road runs under this bay: stand at both kerbs.
                        for v in (0.45, e.w - 0.45):
                            e.box(self, v, (h - 7) / 2, -0.48, 0.66, h + 7, 0.66, self.trim)
                        continue
                    if self.n == "137-1" and geo.Point(e.xy(u)).distance(geo.Point(self.door)) < 4.5:
                        continue  # The corner porch has its own two posts.
                    if self.n == "60":
                        pier = geo.Point(e.xy(u, -0.48))
                        if any(self.rect(x, 11.45, 3.22, 5.92).covers(pier) for x in (-5.48, 14.1)):
                            continue
                    if not self.cut.intersects(geo.Point(e.xy(u, -0.48)).buffer(0.48)):
                        self.piers.append(e.xy(u, -0.48))
                        e.box(self, u, (h - 7) / 2, -0.48, 0.66, h + 7, 0.66, self.trim)

    def top(self, p, h, plant=True):
        if self.lod:
            return
        strips(self, p, h + 0.29, self.wall, 0.58, 0.22)
        strips(self, p, h + 0.6, self.trim, 0.075, 0.34)
        if not plant or self.n in (
            "15",
            "17",
            "18",
            "20",
            "21",
            "23",
            "24",
            "25-1",
            "43-1",
            "49",
            "65",
            "139-1",
            "140",
            "142",
        ):
            return
        safe = p.buffer(-3.5)
        for i, poly in enumerate(parts(safe)):
            if poly.area < 24 or i > 3:
                continue
            x, z = poly.representative_point().coords[0]
            a = self.axis
            w = min(9, max(3, poly.area**0.5 * 0.29))
            self.box(x, h + 1.27, z, w, 2.54, 4.4, self.wall, a.c, a.s)
            self.box(x, h + 2.60, z, w + 0.42, 0.18, 4.8, silver, a.c, a.s)
            frame = Wall(x, z, a.c, a.s)
            # Louvered service screen and fan housings. Keep ducts inside the parapet.
            if poly.area > 270:
                for side in (-1, 1):
                    frame.box(
                        self,
                        side * w * 0.33,
                        h + 2.93,
                        -0.96,
                        1.94,
                        0.62,
                        1.84,
                        "9ba1a0",
                    )
                    frame.box(
                        self,
                        side * w * 0.33,
                        h + 3.27,
                        -0.96,
                        1.58,
                        0.08,
                        1.49,
                        "525c5d",
                    )
                    for i in range(-3, 4):
                        frame.box(
                            self,
                            side * w * 0.33 + i * 0.22,
                            h + 3.34,
                            -0.96,
                            0.078,
                            0.08,
                            1.56,
                            "bec3be",
                        )
                frame.box(self, 0, h + 0.53, -2.47, w * 0.84, 0.84, 0.84, "9ea49e")
            for k in range(7):
                frame.box(self, 0, h + 0.67 + k * 0.17, 2.24, w * 0.64, 0.095, 0.14, dark)
            for k in range(2):
                frame.box(self, (k - 0.5) * 1.65, h + 3.04, 0, 1.32, 0.78, 1.3, "acb3ae")
                frame.box(self, (k - 0.5) * 1.65, h + 3.46, 0, 0.99, 0.08, 1, dark)

    def settle(self, start):
        """Move an entrance drawn since `start` to the paving measured in front of it."""
        dy = SILLS.get(self.n or self.b["id"], 0)
        if dy:
            self.vertices[start:] = [(x, y + dy, z) for x, y, z in self.vertices[start:]]

    def seat(self, f):
        """Doorway on the recessed ground-floor wall behind `f`, midway between piers.

        Returns the wall frame and how far the wall still lies behind it.
        """
        best = None
        for e in itertools.chain.from_iterable(edges(core.simplify(0.05)) for core in self.cores):
            if e.w < 3.3 or e.c * f.c + e.s * f.s < 0.97:
                continue
            u = (f.x - e.x) * e.c + (f.z - e.z) * e.s
            gap = (f.z - e.z) * e.c - (f.x - e.x) * e.s
            if not -0.1 < gap < 3.2:
                continue
            for j in range(-28, 29):
                v = u + j * 0.25
                if not 1.6 <= v <= e.w - 1.6:
                    continue
                at = geo.Point(e.xy(v))
                if self.shut.distance(at) < 1.7:
                    continue
                near = [q for q in self.piers if at.distance(geo.Point(q)) < 5]
                if any(abs((x - e.x) * e.c + (z - e.z) * e.s - v) < 1.95 for x, z in near):
                    continue
                if best is None or abs(j) < best[0]:
                    best = abs(j), Wall(*e.xy(v), e.c, e.s), gap
        if best is None:
            return f, 0
        # The tensioned roof of 302 is centred on its door.
        if self.n == "302":
            return f, max(0, best[2])
        if best[2] <= 0.7:
            return Wall(*best[1].xy(0, best[2]), f.c, f.s), max(0, best[2])
        return best[1], 0

    def entry(self, wide=5):
        if not self.lod:
            start = len(self.vertices)
            self.opening(wide)
            if self.n not in ("500", "502"):
                self.settle(start)

    def opening(self, wide):
        # Retain the surveyed grade anchor but fit the opening inside a straight wall.
        if self.n == "65":
            return
        point = geo.Point(self.door)
        if self.n == "500":
            point = geo.Point(-330 - self.x, 101 - self.z)
        if self.n == "502":
            point = geo.Point(-336 - self.x, 56 - self.z)
        if self.n == "13":
            # Clear of the glazed link that meets the brick wall at the corner.
            point = geo.Point(119.7 - self.x, 102.2 - self.z)
        if self.n == "946":
            # The stair towers close the west corner; the first open bay is south.
            point = geo.Point(539.8 - self.x, -541.5 - self.z)
        options = []
        for e in edges(self.p.simplify(0.08)):
            if e.w < 3.6:
                continue
            margin = min(e.w / 2, wide / 2 + 0.18)
            u = max(margin, min(e.w - margin, (point.x - e.x) * e.c + (point.y - e.z) * e.s))
            q = geo.Point(e.xy(u))
            if self.cut.intersects(q.buffer(1.52)):
                continue
            options.append((point.distance(q), u, e))
        if not options:
            return
        distance, u, e = min(options, key=lambda row: row[0])
        if distance > wide + 2:
            return
        f, gap = self.seat(Wall(*e.xy(u), e.c, e.s))
        wide = min(wide, e.w - 0.16)
        # A mapped opening on the photographed frontage, never a nearest-path guess.
        if self.n == "140" and any(
            bid == self.b["id"]
            and geo.Point(project(px, pz)).distance(geo.Point(self.x + f.x, self.z + f.z)) < 1.1
            for px, pz, _, bid in doors
        ):
            self.doors.append(f.pt(0, 0, 0.41))
        if self.n in ("500", "502"):
            from precincts import entry

            grade = -2.03 if self.n == "500" else -1
            f.box(self, 0, grade + 1.69, 0.32, 6.17, 3.43, 0.77, "606d6e")
            entry(self, f, 4.85, depth=-0.76, grade=grade)
            f.box(self, 0, 3.5 + grade, 1.04, 6.58, 0.31, 2.56, "b7b0a2")
            return
        # The main wall and canopy share an axis. Keep the curb clear.
        style = self.kind
        if self.n == "302":
            # The tensioned roof is generated with the engineering wing.
            f.box(self, 0, 1.73, 0.02 - gap / 2, 7.64, 3.44, 0.2 + gap, "425a61")
            glazing(self, f, 6.71, 0, 0.13)
            for u in (-3.43, 3.43):
                f.box(self, u, 1.73, 0.21, 0.17, 3.47, 0.31, "a7aaa5")
        elif style == "glass":
            f.box(self, 0, 3.14, 1.06, wide, 0.13, 2.6, "91b4b7")
            for i in (-1, 1):
                self.beam(
                    f.pt(i * wide * 0.37, 4, 0.07),
                    f.pt(i * wide * 0.37, 3.18, 2.25),
                    0.068,
                    0.068,
                    silver,
                )
        elif style == "brick":
            f.box(self, 0, 3.11, 0.66, wide, 0.32, 1.84, self.trim)
            for i in (-1, 1):
                f.box(self, i * 1.53, 1.49, 0.32, 0.25, 2.98, 0.78, self.wall)
        elif style in ("dorm", "pier"):
            f.box(
                self,
                0,
                3.16,
                0.45,
                wide,
                0.22,
                1.58,
                "87a59e" if self.n == "924" else self.trim,
            )
            f.box(self, 0, 0.055, 0.8, wide, 0.15, 1.65, "b9b1a3")
        elif style == "ribbon":
            f.box(self, 0, 3.02, 0.28, wide, 0.53, 0.77, self.trim)
            f.box(self, 0, 3.36, 0.54, wide + 0.11, 0.14, 1.31, dark)
        else:
            f.box(self, 0, 3.17, 0.35, wide, 0.19, 1.08, self.wall)
        if self.n in LISTED:
            self.doors.append(f.pt(0, SILLS.get(self.n, 0), 0.41))
        # A shallow framed pair replaces the box projecting through end walls.
        back = "27292a" if self.n in CURTAINED else "3e585e"
        f.box(self, 0, 1.45, 0.16 - gap / 2, 2.91, 2.91, 0.49 + gap, back)
        for i in (-1, 0, 1):
            f.box(self, i * 1.41, 1.45, 0.45, 0.095, 2.91, 0.13, silver)
        for i in (-1, 1):
            f.box(self, i * 0.18, 1.17, 0.55, 0.052, 0.63, 0.09, white)
        f.box(self, 0, 2.45, 0.45, 2.9, 0.09, 0.12, white)

    def ordinary(self):
        p = self.p
        n = self.n
        f = self.count
        raised = n in (
            "5",
            "8",
            "38",
            "39",
            "58",
            "63",
            "65",
            "83",
            "101",
            "111",
            "16-1",
            "16",
            "25-1",
            "71",
            "60",
            "62",
            "67",
            "916",
            "917",
        )
        h = 4.6 if raised or self.paths else 3.8
        if f > 1:
            if self.kind in ("brick", "dorm", "pier") and not raised:
                self.block(p.difference(self.cut), -8, 0, "827f76")
                self.facade(p.difference(self.cut), 0, h, 1)
            else:
                self.base(p, h, 1.65 if raised else 0.4, raised)
            height = h + 3.6 * (f - 1)
            upper = p.difference(self.cut) if n == "65" else p
            self.facade(upper, h, height, f - 1, roofed=True)
            if n == "65":
                self.block(p.intersection(self.cut), 5.44, height, "6b5753")
            self.block(
                p.buffer(0.62 if self.kind == "brick" else 0.25, join_style=2, mitre_limit=2),
                height,
                height + 0.24,
                self.trim,
                roof,
                underside=not self.lod,
            )
            if n in ("921", "922", "923", "924", "925", "931", "932", "933", "934", "935"):
                from landmarks import gable

                gable(self, height + 0.24)
            else:
                self.top(p, height + 0.24)
        else:
            height = 4.2 if self.kind == "shed" else 3.4
            self.block(p.difference(self.cut), -8, 0, "868175")
            self.facade(p.difference(self.cut), 0, height, 1)
            self.top(p, height, False)
        if self.kind in ("shed", "utility") and self.w * self.d < p.area * 1.25:
            pitched(self, height, 0.19 * min(self.d, 10), "b1b3b2")
        if n == "932":
            from landmarks import portal

            portal(self, 12, -8.86, (0, -1), 0.85)
            self.slab(12, 0.38, -8.41, 4.45, 1, 1.97, "a4a198")
            self.slab(12, 2.37, -8.34, 4.1, 3.12, 1.39, "405960")
        elif self.kind != "utility":
            self.entry()
        return height


def pitched(m, h, rise, col):
    """One ridge along local X, cut back where the survey outline has a notch."""
    a = m.axis
    flat = geo.transform(
        m.p.simplify(0.5),
        lambda q: (q - (a.x, a.z)) @ ((a.c, -a.s), (a.s, a.c)),
    )
    cuts = [-m.w / 2]
    for x in sorted(x for x, _ in flat.exterior.coords):
        if x - cuts[-1] > 1.5 and m.w / 2 - x > 1.5:
            cuts.append(x)
    cuts.append(m.w / 2)
    half = m.d / 2 + 0.25
    for i, (l, r) in enumerate(itertools.pairwise(cuts)):
        _, lo, _, hi = flat.intersection(geo.box(l + 0.2, -99, r - 0.2, 99)).bounds
        lo, hi = max(-half, lo - 0.25), min(half, hi + 0.25)
        lo, hi = -half if lo + half < 1.5 else lo, half if half - hi < 1.5 else hi
        L, R = l - 0.26 * (i == 0), r + 0.26 * (i == len(cuts) - 2)
        spots = sorted({lo, *([0] if lo < 0 < hi else []), hi})
        pt = m.axis.pt
        for z, Z in itertools.pairwise(spots):
            y, Y = (h + rise * (1 - abs(v) / half) for v in (z, Z))
            m.quad(pt(L, y, z), pt(R, y, z), pt(R, Y, Z), pt(L, Y, Z), col)
            for u in (L, R):
                m.quad(pt(u, h, z), pt(u, y, z), pt(u, Y, Z), pt(u, h, Z), stone)
            if not m.lod:
                for u in range(round(L), round(R) + 1, 5):
                    m.span((u, y, z), (u, Y, Z), 0.14, 0.13, silver)
        for z in (lo, hi):
            if abs(z) < half - 0.1:
                y = h + rise * (1 - abs(z) / half)
                m.quad(pt(L, h, z), pt(R, h, z), pt(R, y, z), pt(L, y, z), stone)


def vault(m, x, z, w, d, h, rise, col, segments=14):
    # Ribbed barrel or simple pitched roof, running along local X.
    for i in range(segments):
        a, b = pi * i / segments, pi * (i + 1) / segments
        lo, hi = z - d * 0.5 * cos(a), z - d * 0.5 * cos(b)
        y, Y = h + rise * sin(a), h + rise * sin(b)
        L, R = x - w / 2, x + w / 2
        pt = m.axis.pt
        m.quad(pt(L, y, lo), pt(R, y, lo), pt(R, Y, hi), pt(L, Y, hi), col)
        for u in (L, R):
            m.quad(
                pt(u, h, lo),
                pt(u, y, lo),
                pt(u, Y, hi),
                pt(u, h, hi),
                glass if segments > 2 else stone,
            )
        if not m.lod:
            for u in range(round(L), round(R) + 1, 5):
                m.span((u, y, lo), (u, Y, hi), 0.14, 0.13, silver)


def gate(m):
    # Two portal frames seen from the plaza, with return arms on the upright.
    for z in (-1.12, 1.12):
        for s in (-1, 1):
            m.span((s * 8.66, 0.23, z), (0, 9.26, z), 0.78, 0.54, "d9dad4")
            m.slab(s * 8.66, -3.91, z, 1.24, 8.46, 1, "999a91")
            if not m.lod:
                m.span((s * 8.39, 0.16, z), (0, 8.95, z), 0.075, 0.59, "92958e")
                for i in range(1, 8):
                    m.span(
                        (s * (8.66 * i / 8 - 0.24), 9.26 - i * 9.03 / 8 - 0.24, z),
                        (s * (8.66 * i / 8 + 0.24), 9.26 - i * 9.03 / 8 + 0.24, z),
                        0.024,
                        0.56,
                        "a3a5a4",
                    )
        m.slab(8.67, 8.56, z, 0.84, 17.12, 0.59, "dadbd6")
        m.slab(7.14, 16.84, z, 3.9, 0.62, 0.59, "dddeda")
        for y in (13.72, 11.83):
            m.slab(9.52, y, z, 2.35, 0.56, 0.59, "d4d5cf")
    for x, y in [
        (5.47, 16.84),
        (10.42, 13.72),
        (10.42, 11.83),
        (8.67, 16.84),
        (8.67, 9.5),
        (8.67, 4.7),
        (0, 9.26),
        (-8.65, 0.35),
        (8.65, 0.35),
    ]:
        m.slab(x, y, 0, 0.6, 0.57, 2.35, "c7c8c2")


SHEER, BRACE = "848d90", "a5b1ae"


def museum(m):
    m.door = m.axis.xy(-8, 0)
    # Keep the shared grade anchor, point the lifted end toward the southern plaza.
    m.axis = Wall(m.axis.x, m.axis.z, -m.axis.c, -m.axis.s)
    # web-google-01: plain slabs under the lifted end; the lawn squares of
    # web-google-04 lie further out on the plaza.
    m.slab(-20.4, 0.028, 0, 23.4, 0.226, 23.4, "c6c4b9")
    if not m.lod:
        for i in range(1, 7):
            m.slab(-32 + i * 3.34, 0.143, 0, 0.05, 0.01, 23.4, "a5a399")
            m.slab(-20.4, 0.143, -11.7 + i * 3.34, 23.4, 0.01, 0.05, "a5a399")
    core = m.rect(11, 0, 38, 18.6)
    m.base(core, 7)
    m.slab(-8, 2.23, -4.2, 1, 4.46, 9, white)
    # web-google-01: a black drawing on the white wall, lit glass doors to its
    # right and a glass balustrade along that side of the paving.
    from detail import lettering

    f = Wall(*m.axis.xy(-8.5, -4.2), -m.axis.s, m.axis.c)
    if not m.lod:
        ring = [f.pt(0.4 + 1.5 * cos(i * pi / 8), 1.75 + 0.75 * sin(i * pi / 8), 0.03) for i in range(17)]
        for a, b in itertools.pairwise(ring):
            m.quad(f.pt(0.4, 1.75, 0.03), b, a, a, "2d2d2e")
        f.box(m, 0.75, 1.8, 0.05, 0.6, 0.34, 0.03, "d9d8d3")
        lettering(m, f, "MUSEUM", 0.1, 3.0, 0.06, 0.42, "2d2d2e")
        for i in range(6):
            m.slab(-28.3 + i * 3.3, 0.62, 11.5, 3.2, 0.96, 0.05, "a9c4c0")
            m.slab(-29.9 + i * 3.3, 0.62, 11.5, 0.07, 1.02, 0.09, "b9bfbc")
        m.slab(-20, 1.13, 11.5, 20, 0.06, 0.1, "c9cdca")
    from landmarks import portal

    portal(m, -8.35, 3.1, (-1, 0), 0.14, 4.2)
    for i in range(7):
        m.slab(-8.62, 1.7, 1.1 + i * 0.667, 0.1, 3.1, 0.09, "eef0ec")
    pt = m.axis.pt
    m.slab(0, 20.16, 0, 60.6, 0.42, 24.65, "cdd2cf")
    # The lifted edge rises to the right, so the lower tier narrows across the front.
    lift = {-1: 8.3, 1: 11.5}
    for x, X, front, Y in [(-30, -8, 1, 3.7), (-8, 30, 0, 0.15)]:
        near = lift if front else {-1: 3.7, 1: 3.7}
        m.quad(pt(x, near[-1], -12), pt(X, Y, -12), pt(X, Y, 12), pt(x, near[1], 12), "8f918c")
        for s in [-1, 1]:
            y = near[s]
            z = s * 12
            m.quad(pt(x, y, z), pt(X, Y, z), pt(X, 20, z), pt(x, 20, z), SHEER)
            if m.lod:
                continue
            # Broad pale braces seen through the channel glass, flush with it.
            k = round((X - x) / 6)
            w = (X - x) / k
            for i in range(k):
                a, b = x + i * w, x + (i + 1) * w
                under = max(y + (Y - y) * i / k, y + (Y - y) * (i + 1) / k)
                bands = [(14.35, 19.6)] + ([(under + 0.5, 13.85)] if under < 11 else [])
                for lo, hi in bands:
                    (p, q) = ((a, lo), (b, hi)) if i % 2 else ((a, hi), (b, lo))
                    wide = 0.27 * hypot(w, hi - lo) / w
                    m.quad(
                        pt(p[0], p[1] - wide, z + s * 0.03),
                        pt(q[0], q[1] - wide, z + s * 0.03),
                        pt(q[0], q[1] + wide, z + s * 0.03),
                        pt(p[0], p[1] + wide, z + s * 0.03),
                        BRACE,
                    )
                foot = y + (Y - y) * i / k
                m.slab(a, (foot + 19.9) / 2, z + s * 0.02, 0.24, 19.9 - foot, 0.05, BRACE)
            for h in (4.6, 8.3, 14.1, 19.75):
                l = x if y <= h else x + (y - h) / (y - Y) * (X - x)
                if l < X - 1:
                    m.slab((l + X) / 2, h, z + s * 0.03, X - l, 0.13, 0.1, "b9c4bf")
        # Slanting clear windows cut across the storeys, larger one first.
        for s in (-1, 1):
            for corners in (
                ((8.0, 14.9), (16.6, 9.0), (17.6, 13.0), (15.0, 17.6)),
                ((1.6, 10.6), (3.7, 10.2), (3.5, 12.6), (2.0, 12.8)),
            ):
                if x < -20:
                    break
                z = s * 12.08
                m.quad(*(pt(u, v, z) for u, v in corners), "4c6470")
                if m.lod:
                    continue
                for (u, v), (U, V) in itertools.pairwise((*corners, corners[0])):
                    m.span((u, v, z), (U, V, z), 0.2, 0.16, "c9d2ce")
                (a, b), (c, d), (e, f), (g, h) = corners
                for t in (0.25, 0.5, 0.75) if e - a > 4 else ():
                    m.span(
                        (a + (c - a) * t, b + (d - b) * t, z),
                        (g + (e - g) * t, h + (f - h) * t, z),
                        0.09,
                        0.1,
                        "c9d2ce",
                    )
    # The low north end keeps flush glass. At the lifted south end the frame
    # stands clear of darker glass in two tiers (web-google-01, 04).
    m.quad(pt(30, 0.15, -12), pt(30, 0.15, 12), pt(30, 20, 12), pt(30, 20, -12), SHEER)
    for y in (0.3, 8.3, 19.85) if m.lod else (0.3, 4.6, 8.3, 11.4, 14.5, 17.2, 19.85):
        m.slab(30.04, y, 0, 0.1, 0.13 if 1 < y < 19 else 0.3, 24, "b9c4bf")
    for j in range(0, 5, 2 if m.lod else 1):
        m.slab(30.02, 10.07, -12 + j * 6, 0.05, 19.85, 0.24, BRACE)
    mid, head, back = 14.1, 19.75, -29.9

    def foot(z):
        return 8.6 + (z + 12) * 3.2 / 24

    m.quad(
        pt(back, foot(-11.8) - 0.25, -11.8),
        pt(back, foot(11.8) - 0.25, 11.8),
        pt(back, 20, 11.8),
        pt(back, 20, -11.8),
        "7d868a",
    )
    m.span((-29.75, foot(-12.05), -12.05), (-29.75, foot(12.05), 12.05), 0.6, 0.5, "a9b3ae")
    for y, h in ((mid, 0.42), (head, 0.5)):
        m.slab(-29.8, y, 0, 0.5, h * 0.7, 24.1, "b3bfbb")
    for j in range(7):
        z = -11.85 + j * 3.95
        m.slab(back, (foot(z) + head) / 2, z, 0.05, head - foot(z), 0.34, "aebbb7")
        if j == 6:
            continue
        for lower in (True, False):
            lo, hi = (0.3, mid - 0.25) if lower else (mid + 0.25, head - 0.3)
            ends = (z + 0.3, z + 3.65)
            low = [foot(v) + lo if lower else lo for v in ends]
            a, b = (hi, low[1]) if j % 2 == 0 else (low[0], hi)
            # The frame stands behind the channel glass, so it lies flat under its ribs.
            t = 0.21 * hypot(3.35, b - a) / 3.35
            x = back - 0.02
            m.quad(
                pt(x, a - t, z + 0.3),
                pt(x, b - t, z + 3.65),
                pt(x, b + t, z + 3.65),
                pt(x, a + t, z + 0.3),
                "aebbb7",
            )
        if not m.lod:
            for i in range(12):
                v = z + (i + 0.5) * 3.95 / 12
                low, x = foot(v), back - 0.035
                m.quad(
                    pt(x, low, v - 0.02),
                    pt(x, low, v + 0.02),
                    pt(x, head, v + 0.02),
                    pt(x, head, v - 0.02),
                    "8b9698",
                )
    # A slanting window opens towards the corner at the right of the front.
    view = ((9.0, 15.1), (11.75, 15.5), (11.75, 17.4), (9.0, 16.3))
    m.quad(*(pt(-30.12, y, z) for z, y in view), "4c6470")
    for (z, y), (Z, Y) in () if m.lod else itertools.pairwise((*view, view[0])):
        m.span((-30.1, y, z), (-30.1, Y, Z), 0.2, 0.24, white)
    # Skylights, placed from the aerial view.
    for ring in (
        [(-203.6, -720.4), (-196.6, -717.2), (-198.8, -711.2), (-205.6, -714.2)],
        [(-188.2, -692.2), (-178.0, -702.4), (-176.6, -695.6), (-186.0, -690.4)],
    ):
        light = geo.Polygon([(x - m.x, z - m.z) for x, z in ring]).intersection(m.rect(0, 0, 59, 23))
        m.block(light, 20.37, 20.6, "9aa29e", "5a706f")
    for z in (-7, 7):
        m.slab(-8.2, 2, z, 0.48, 4.2, 2.5, white)


def kwanjeong(m):
    # Fitted to web-google-01, web-naver-01 and web-naver-02. The survey outline
    # stops at u=64. All three views, and the winter shadow, put the clad south
    # block and its stone podium about 18 m further out. Origin is unchanged.
    granite, taupe = "545453", "968b7a"
    south, inner, soffit = 82, 50, -1.4
    pier = m.rect(-47.6, 0, 7, 10.2)
    gallery = m.rect(-20, -0.2, 48.2, 12.8)
    screen = m.rect(13, 0, 18, 10.2)
    podium = m.rect((61 + south - 1.2) / 2, -0.2, south - 62.2, 10.6).difference(m.cut.buffer(0.4))
    # web-naver-02: the lower doors stand inside a square hole in the dark stone.
    mouth = Wall(*m.axis.xy(72.6, 5.1), m.axis.c, m.axis.s)
    from carving import carved

    carved(m, podium, -11, soffit, [(mouth, 0, 9.4, -8.75, -4.15, 1.7)], granite, roof=granite)
    for p, h in ((pier, 18), (screen, 14)):
        m.block(p, -11, h, granite)
    m.block(gallery, -11, 1.1, granite)
    m.facade(gallery, 1.1, 9.2, 2, "glass", "568c90", dark)
    m.slab(-20, 9.42, -0.2, 48.6, 0.5, 13.6, "c9c7bf")
    # Stone transfer beam, drawn in from the folded skin above.
    m.block(m.rect(2.5, 0, 107, 10.2), 13.6, 16.7, granite)
    m.block(m.rect(2.5, 0, 106, 9.6), 16.7, 18, "333c40")
    m.block(m.rect(-20, 0, 48, 7), 9.6, 13.6, "39434a")
    # The aerial view gives the skin about a fifth of its length in depth, more than
    # the mapped outline. It is widened over the rear lawn only, 18 m up. Estimate.
    bar = m.rect((south - 63.8) / 2, -2.6, south + 63.8, 18.5)
    block = m.rect((south + inner) / 2, 0, south - inner, 13.3)
    m.block(bar, 18, 34.5, taupe, "9d9f9c")
    # Headroom where the outdoor stair climbs out under the rear half.
    lift, notch = soffit + 2 * 35.9 / 13.5, 59.5
    m.block(
        block.difference(m.rect((inner + notch) / 2 - 1, -3.25, notch - inner + 2, 10.5)), soffit, lift, taupe
    )
    m.block(block, lift, 18.01, taupe)
    m.slab((south - 63.8) / 2, 34.72, -2.6, south + 64, 0.4, 19, "6a6d6f")
    for x in (-25, 12):
        dest = translate(sites["62"], -m.x, -m.z)
        ray = geo.LineString([m.axis.xy(x, 6), m.axis.xy(x, 23)])
        length = ray.interpolate(0).distance(dest) + 1
        m.facade(m.rect(x, 6 + length / 2, 5, length), 4.4, 8.55, 1, "glass")
        m.slab(x, 4.4, 6 + length / 2, 5.55, 0.35, length, white)
    if m.lod:
        # Every other column of lights sits half a storey higher, as in the
        # cladding itself, so the weave survives across the campus.
        for p, lo, rows in ((bar, 18, 5), (block, soffit, 6)):
            for e in edges(p):
                cols = round(e.w / 3.4)
                w = e.w / cols
                for i in range(cols):
                    for j in range(rows):
                        y = lo + 0.7 + j * 2.95 + 1.45 * (i % 2)
                        u = (i + 0.5) * w
                        half = 1.1 if e.w < 20 else 0.8
                        q = ((-half, 0), (half, 0), (half, 1.85), (-half, 1.85))
                        m.quad(*(e.pt(u + a, y + b, 0.1) for a, b in q), "4b4c50")
        return
    from detail import lettering
    from elevations import face
    from precincts import entry

    def flip(t):
        t.vertices = [(-x, y, z) for x, y, z in t.vertices]
        return t

    def scale(kind):
        # Two folded facets. Metal steps out over its lower half; the return
        # holds a light and a panel, half a module out of step next door.
        t = Mesh()
        near, far, step = 0.52, 0.05, 0.74
        fold = 0.02
        end = kind.startswith("end")
        if end:
            # n-e59c8a77, web-naver-02: glass shows between the panels from the plaza.
            # On the short face the folds turn that way, shallower, with wider lights.
            near, fold = 0.36, -0.12

        def leaf(lo, hi, out, tint):
            t.quad((-0.5, lo, far), (fold, lo, near + out), (fold, hi, near + out), (-0.5, hi, far), tint)

        if kind.endswith("close"):
            leaf(0, 1, 0, "bbae99")
            t.quad((fold, 0, near), (0.5, 0, far), (0.5, 1, far), (fold, 1, near), "857b6b")
            t.quad((-0.5, 0, 0), (0.5, 0, 0), (0.5, 0, far), (fold, 0, near), "6d6559")
            return flip(t) if end else t
        light = kind != "deep"
        leaf(0, 0.5, 0, "cbbfad" if light else "b3a691")
        leaf(0.5, 1, 0.2, "bfb29d" if light else "d0c5b3")
        t.quad((-0.5, 0.5, far), (fold, 0.5, near), (fold, 0.5, near + 0.2), (-0.5, 0.5, far), "3b352e")
        t.quad((fold, 0.5, 0.2), (fold, 0.5, near + 0.2), (fold, 1, near + 0.2), (fold, 1, 0.2), "6a6154")
        t.quad(
            (fold, step, near),
            (0.5, step, far),
            (0.5, 1, far),
            (fold, 1, near),
            "7f7565" if light else "938876",
        )
        t.quad(
            (fold, 0, 0.2),
            (0.5, 0, 0.03),
            (0.5, step, 0.03),
            (fold, step, 0.2),
            "4e79a8" if light else "466a90",
        )
        t.quad((fold, 0, 0.2), (fold, 0, near), (fold, step, near), (fold, step, 0.2), "675e52")
        t.quad((fold, step, 0.2), (0.5, step, 0.03), (0.5, step, far), (fold, step, near), "3b352e")
        return flip(t) if end else t

    def clad(e, lo, hi, rows, left=0, right=0, end=""):
        cols = round((e.w - left - right) / 2.42)
        w = (e.w - left - right) / cols
        # Solid closing courses above and below the perforated field.
        for i in range(cols):
            u = left + (i + 0.5) * w
            shift = 0.5 * (i % 2)
            dy = (hi - lo) / (rows + 1.5)
            shut = end + "close"
            m.instance(shut, lambda: scale(end + "close"), e, u, lo, 0.01, w, dy * (0.5 + shift))
            m.instance(
                shut, lambda: scale(end + "close"), e, u, hi - dy * (1 - shift), 0.01, w, dy * (1 - shift)
            )
            for j in range(rows):
                tint = end or ("light" if (i + 2 * j) % 5 < 3 else "deep")
                m.instance(
                    tint, lambda tint=tint: scale(tint), e, u, lo + dy * (0.5 + shift + j), 0.01, w, dy
                )

    for e in edges(bar):
        x = (e.xy(e.w / 2)[0] - m.axis.x) * m.axis.c + (e.xy(e.w / 2)[1] - m.axis.z) * m.axis.s
        if e.w < 20:
            clad(e, 18, 34.5, 5, end="end" if x > 0 else "")
            continue
        side = (e.c * m.axis.c + e.s * m.axis.s) > 0
        run = south - inner
        clad(e, 18, 34.5, 5, 0 if side else run, run if side else 0)
        if side:
            clad(e, soffit, 34.5, 12, e.w - run, 0)
        else:
            clad(e, 18, 34.5, 5, 0, e.w - run)
    for e in edges(block):
        x = (e.xy(e.w / 2)[0] - m.axis.x) * m.axis.c + (e.xy(e.w / 2)[1] - m.axis.z) * m.axis.s
        if e.w < 20:
            inside = x < inner + 1
            clad(e, lift if inside else soffit, 18, 4 if inside else 6, end="" if inside else "end")
        elif (e.c * m.axis.c + e.s * m.axis.s) < 0:
            clad(e, soffit, 18, 6, 0, e.w - (south - notch))
            clad(e, lift, 18, 4, south - notch, 0)
    for x in range(-57, 78, 9):
        m.slab(x, 35.1, -2.6, 0.5, 0.16, 18.4, "8d9091")
    # Standing-seam roof between the plant at both ends.
    for i in range(int((south + 61) / 1.5)):
        x = -61.5 + i * 1.5
        a, b, c, d = (
            (m.axis.pt(u, y, -11.55), m.axis.pt(u, y, 6.35))
            for u, y in ((x - 0.08, 34.9), (x - 0.08, 35.08), (x + 0.08, 35.08), (x + 0.08, 34.9))
        )
        for (p, P), (q, Q) in ((a, b), (b, c), (c, d)):
            m.quad(p, P, Q, q, "8d9091")
    for x in (-57, south - 8):
        m.slab(x, 35.9, -2.6, 9, 2.2, 11, "a4a5a2")
        for i in range(4):
            m.slab(x - 3.3 + i * 2.2, 37.3, -2.6, 1.5, 0.7, 7, "bfc1be")
    # Running stone courses on the exposed supports.
    for p, h in ((pier, 18), (podium, soffit), (screen, 14)):
        for e in edges(p):
            if e.w < 3:
                continue
            for k in range(1, int((h + 9) / 1.8)):
                y = h - k * 1.8
                gap = (mouth.x - e.x) * e.c + (mouth.z - e.z) * e.s
                if (
                    p is podium
                    and geo.Point(e.xy(gap)).distance(geo.Point(mouth.x, mouth.z)) < 0.2
                    and y < -4.1
                ):
                    # The courses stop at the jambs of the lower doorway.
                    for l, r in ((0, gap - 4.7), (gap + 4.7, e.w)):
                        e.box(m, (l + r) / 2, y, 0.012, r - l, 0.05, 0.03, "565451")
                    continue
                e.box(m, e.w / 2, y, 0.012, e.w, 0.05, 0.03, "565451")
    end = Wall(*m.axis.xy(-51.1, 0), -m.axis.s, m.axis.c)
    for y in (5.2, 8.7, 12.2):
        for u in (-1.6, -0.8, 0, 0.8, 1.6):
            face(m, end, u - 0.36, u + 0.36, y, y + 1.05, 0.05, "9b8a63")
    # Splayed opening of the lower entrance, with the raised name stone.
    f = Wall(*m.axis.xy(72.6, 5.1), m.axis.c, m.axis.s)
    ground = -8.75
    for u, w in ((-5.0, 0.6), (5.0, 0.6)):
        f.box(m, u, ground + 2.4, 0.1, w, 4.8, 0.4, "4f4d4a")
    f.box(m, 0, ground + 4.85, 0.1, 10.6, 0.5, 0.4, "4f4d4a")
    outer, f = f, Wall(*f.xy(0, -1.6), f.c, f.s)
    m.quad(
        *(outer.pt(u, ground + 0.02, d) for u, d in ((-4.7, 0.3), (4.7, 0.3), (4.7, -1.7), (-4.7, -1.7))),
        "8a8883",
    )
    for u in (-3.2, 0, 3.2):
        glazing(m, Wall(*f.xy(u), f.c, f.s), 3.1, ground, 0.16)
    f.box(m, 0, ground + 3.05, 0.2, 9.3, 0.12, 0.2, "c3c5c2")
    # web-naver-02 has an exhibition banner here; model the fanlight behind it.
    face(m, f, -4.6, 4.6, ground + 3.15, ground + 4.55, 0.12, "34474f")
    for u in (-3.2, 0, 3.2):
        f.box(m, u, ground + 3.85, 0.17, 0.09, 1.4, 0.1, "8b9090")
    m.doors.append(f.pt(0, ground, 0.2))
    f = outer
    f.box(m, -7.4, ground + 3.2, 0.1, 2.6, 0.95, 0.16, "4c4a45")
    lettering(m, f, "관정도서관", -7.4, ground + 3.35, 0.2, 0.36, "c7a45c")
    lettering(m, f, "KWANJEONG", -7.4, ground + 2.95, 0.2, 0.18, "c7a45c")
    f.box(m, 7.6, ground + 1.3, 1.5, 3, 2.7, 0.45, "5c5a57")
    lettering(m, f, "관정관", 7.6, ground + 2, 1.74, 0.62, "d5d2ca")
    f = Wall(*m.axis.xy(-40, -6.66), -m.axis.c, -m.axis.s)
    entry(m, f, 5, depth=-0.3, sign=False)


def engineering(m):
    first = m.n == "301"
    p = m.p
    if first:
        tower = p.intersection(m.rect(-42, 0, 57, 50))
        wing = p.difference(tower)
        bridge = None
        h = 58.4
        floors = 15
    else:
        # The aerial shows the main block stopping short of the north end, where
        # a slim tower stands on a low podium. Their heights follow the shadows.
        tower = p.intersection(m.rect(0, -14, 50, 50))
        podium = p.intersection(m.rect(0, -46, 50, 14))
        wing = p.intersection(m.rect(0, 38, 50, 30))
        bridge = p.difference(geo.union_all([tower, wing, podium]))
        h = 40.6
        floors = 10
    if first:
        slot = m.rect(61, 0, 24, 48)
        wing = wing.difference(slot)
        p = p.difference(slot)
    m.base(p, 5.2, 0.83, True)
    if first:
        # Southern tower stands uphill of the lab wing. Expose successive
        # basement courses along the descent instead of a blank concrete plinth.
        for e in edges(wing):
            if e.w < 5:
                continue
            x, z = e.xy(e.w / 2)
            if z + m.z < 1061:
                continue
            levels = min(13, max(0, round((m.grade() - elevation(x + m.x, z + m.z)) / 3.6)))
            for j in range(levels):
                e.box(m, e.w / 2, -1.7 - j * 3.6, -0.76, e.w, 1.78, 0.25, "53656d")
                e.box(m, e.w / 2, -3.45 - j * 3.6, -0.6, e.w, 0.3, 0.6, "9fa29d")
    tower_skin(m, tower, h, floors - 1)
    eave, levels = (17.2, 3) if first else (24.8, 5)
    m.facade(wing, 5.2, eave, levels, "ribbon", "b5bdbe", silver)
    m.cap(wing, eave + 0.03, "cfd1cc")
    m.top(wing, eave, False)
    if bridge is not None:
        m.facade(bridge, 5.2, 19.4, 4, "glass")
        m.cap(bridge, 19.43, "a9adab")
        m.block(m.rect(-4, 39, 29, 14), 24.8, 27.6, "d3d4cf", "d9dad5")
        tower_skin(m, podium, 16.6, 3)
        slim = m.rect(-2.6, -46.2, 27, 5.4)
        tower_skin(m, slim, 32, 7)
        m.top(slim, 32, False)
        # The long glazed barrel of the main roof drops to the slim tower.
        skylight(m, Wall(*m.axis.xy(-2.4, -14.6), -m.axis.s, m.axis.c), 49, 6.6, h, 2)
        m.slab(12.6, h + 1.2, -2.6, 9.6, 2.4, 25, "d3d4cf")
        for z in (-10.6, -2.4, 5.8):
            cooler(m, 12.8, z, h + 2.4, 2.4)
        m.slab(11.4, h + 1.5, -21.5, 5.4, 3, 7.6, "dcddd8")
        for x, z in ((-13, -30), (-13, 2)):
            m.slab(x, h + 0.6, z, 2, 1.2, 1.4, "b4b8b5")
    else:
        crossings.curved_hall(m)
        skylight(m, Wall(*m.axis.xy(-44, 0), -m.axis.s, m.axis.c), 27, 7, h, 1.9)
        for x, z in ((36.7, 12), (24, 12)):
            cooler(m, x, z, eave)
        for x, z in ((49, 6), (43, 6), (36, 6), (16, 6), (49, -7), (42, -7), (30, -7)):
            m.slab(x, eave + 0.7, z, 0.8, 1.4, 0.8, "9aa09e")
        for x, z in ((-19, 11), (-52, 12), (-57, -13), (-22, -2), (-23, 5)):
            m.slab(x, h + 0.7, z, 1.5, 1.4, 1.3, "9aa09e")
    m.top(tower, h, False)
    for e in edges(tower.simplify(0.4)):
        if e.w < 24:
            continue
        for s in (-1, 1) if not first and e.w > 45 else ():
            u = e.w * (0.5 + s * 0.27)
            e.box(m, u, (5 + h) / 2, 0.3, 1.65, h - 5, 0.56, "293844")
            if not m.lod:
                for j in range(floors - 1):
                    e.box(
                        m,
                        u,
                        5.5 + (h - 5.2) * j / (floors - 1),
                        0.73,
                        1.45,
                        0.69,
                        0.42,
                        "899599",
                    )
        if not m.lod and not first:
            for y in (h + 0.1, h + 2.58):
                e.box(m, e.w / 2, y, 0, e.w, 0.16, 0.22, white)
            k = round(e.w / 2.6)
            for i in range(k):
                m.beam(
                    e.pt(i * e.w / k, h + 0.15 + 2.42 * (i % 2)),
                    e.pt((i + 1) * e.w / k, h + 2.57 - 2.42 * (i % 2)),
                    0.14,
                    0.18,
                    white,
                )
        if m.lod and not first:
            k = round(e.w / 5.2)
            for i in range(2 * k):
                l, r = (0.1, 2.6) if i % 2 else (2.6, 0.1)
                a, b = e.pt(i * e.w / k / 2, h + l), e.pt((i + 1) * e.w / k / 2, h + r)
                m.quad(a, b, (b[0], b[1] + 0.3, b[2]), (a[0], a[1] + 0.3, a[2]), white)
            m.quad(e.pt(0, h + 2.45), e.pt(e.w, h + 2.45), e.pt(e.w, h + 2.75), e.pt(0, h + 2.75), white)
    if first:
        m.door = m.axis.xy(-44, -20)
    if not first:
        m.entry(10)
        if not m.lod:
            # Close the gap between the two existing tension rods and the
            # shallow generic awning, without moving the grade reference.
            m.slab(-23.08, 3.48, -24.7, 2.94, 0.19, 8.72, "819899")
            m.slab(-24.51, 3.49, -24.7, 0.14, 0.23, 8.88, "495962")
            for i in range(-4, 5):
                m.slab(-23.08, 3.59, -24.7 + i, 2.95, 0.067, 0.08, "455358")
        # 302 has two mapped thresholds but lacks photographic confirmation.
        for i in range(3):
            m.slab(-22.15 - i * 0.44, -0.09 - i * 0.14, -24.7, 1.4, 0.18, 9.1, "c0beb8")
        for s in (-1, 1):
            m.span(
                (-21.82, 4.52, -24.7 + 4 * s),
                (-24.45, 3.52, -24.7 + 4 * s),
                0.09,
                0.11,
                "566266",
            )
    if not first and not m.lod:
        for z in range(-44, 46, 7):
            for x in (-21.35, 18.23) if z < 10 else (-18.12, 21.21):
                if m.p.contains(geo.Point(m.axis.xy(x, z))):
                    m.slab(x, 5.13, z, 0.34, 0.07, 1.17, "e6e2d8")
    if first:
        engineering_entrance(m)
    else:
        for i in range(5):
            for s in (-1, 1):
                m.span(
                    (-19, 5.2 + i * 3.8, 35 + 3 * s),
                    (-19, 9 + i * 3.8, 35 - 3 * s),
                    0.26,
                    0.31,
                    "a74436",
                )


def passage(m, p, rise=0, clear=None):
    # Span between floor levels that exist above grade on both buildings.
    rise = max(0, rise)
    m.facade(p, 4.6 + rise, 11.7 + rise, 2, "shop", "88999b", white)
    m.block(p, 4.28 + rise, 4.6 + rise, stone)
    m.block(p, 11.7 + rise, 12.04 + rise, white, roof)
    for e in edges(p):
        if e.w < 9:
            continue
        e.box(m, e.w / 2, 8.1 + rise, 0, e.w, 0.32, 0.72, white)
        for u in [2, e.w - 2]:
            if clear and geo.Point(e.xy(u, -0.5)).distance(geo.Point(clear[0] - m.x, clear[1] - m.z)) < 4.6:
                u += 7.5 if u < e.w / 2 else -7.5  # Not in front of the doors of 22.
            e.box(m, u, -1 + rise / 2, -0.5, 0.48, 11 + rise, 0.48, stone)


def link(m, other):
    a = m.p
    b = translate(sites[other], -m.x, -m.z)
    u, v = nearest_points(a, b)
    if u.distance(v) < 0.1:
        p = u.buffer(2.85, quad_segs=2)
    else:
        # Extend past each facade to avoid a corner-only contact.
        p = geo.LineString([u, v]).buffer(2.7, cap_style=3)
    passage(m, p, min(3.6, Model(records[other], True).grade() - m.grade()))


def north58(m):
    """058/web-naver-01, web-google-02: unbroken dark brick, a parapet that drops
    at the bay, a tower over the left end, and one folded bay between small lights
    under white hoods."""
    from elevations import face

    brick, glass, hood = "4f2f29", "4f8d90", "e4e3dc"
    f = Wall(*m.axis.xy(17, -42.3), -m.axis.c, -m.axis.s)
    # u runs right as seen from the square; the porch is centred on 0.
    f.box(m, -9.0, 11.95, 0.0, 17.6, 11.7, 0.9, brick)
    f.box(m, 12.4, 11.45, 0.0, 25.2, 10.7, 0.9, brick)
    for u, w in ((-13.85, 8.0), (17.45, 15.2)):
        f.box(m, u, 2.9, 0.0, w, 6.5, 0.9, brick)
    m.block(m.rect(28.6, -36.6, 12.4, 10.4), 16.65, 20.6, brick, "8d8a84")
    f.box(m, -9.0, 17.86, 0.0, 17.8, 0.14, 1.0, "3b231f")
    f.box(m, 12.4, 16.86, 0.0, 25.3, 0.14, 1.0, "3b231f")
    if m.lod:
        f.box(m, 0, 12.6, 0.8, 5, 2.9, 1.3, glass)
        return
    # Sparse lights: one left of the bay, pairs with hoods far right.
    for u, y, w in ((-12.5, 11.4, 1.5), (9.2, 11.3, 1.2), (13.2, 11.3, 1.5), (15.1, 11.3, 1.5)):
        face(m, f, u - w / 2, u + w / 2, y - 1.0, y + 1.0, 0.47, glass, (0.6, 0.7, 1.05, 0.95))
        f.box(m, u, y - 1.04, 0.5, w + 0.1, 0.1, 0.14, "3c4a4c")
        f.box(m, u, y + 0.35, 0.49, w, 0.06, 0.06, "2f3a3c")
    for u, y in ((19.6, 11.3), (22.2, 11.3), (13.2, 7.6), (19.6, 7.6), (15.1, 2.2), (20.0, 2.2)):
        face(m, f, u - 0.75, u + 0.75, y - 0.9, y + 0.9, 0.47, glass, (0.6, 0.7, 1.05, 0.95))
        f.box(m, u, y + 0.3, 0.49, 1.5, 0.06, 0.06, "2f3a3c")
    for u in (14.15, 20.9):
        f.box(m, u, 12.5, 0.62, 4.4, 0.24, 0.5, hood)

    def prism(u, lo, hi, half, out):
        # Two panes meeting at a mullion that stands out from the wall.
        tip, l, r = f.pt(u, lo, 0.45 + out), f.pt(u - half, lo, 0.45), f.pt(u + half, lo, 0.45)
        rise = hi - lo
        up = [(q[0], q[1] + rise, q[2]) for q in (tip, l, r)]
        m.quad(l, tip, up[0], up[1], glass)
        m.quad(tip, r, up[2], up[0], "3f7478")
        for a, b in zip((tip, l, r), up, strict=True):
            m.beam(a, b, 0.11, 0.11, "dfe2dd")
        for y in (lo, (lo + hi) / 2, hi):
            for s in (-1, 1):
                m.beam(f.pt(u + s * half, y, 0.45), f.pt(u, y, 0.45 + out), 0.09, 0.09, "dfe2dd")
        for y, t in ((lo - 0.3, 0.55), (hi + 0.25, 0.5)):
            shape = [f.xy(u - half - 0.12, 0.4), f.xy(u + half + 0.12, 0.4), f.xy(u, 0.62 + out)]
            m.block(geo.Polygon(shape), y - t / 2, y + t / 2, hood)

    prism(0, 10.9, 13.7, 1.75, 1.7)
    prism(0, 14.5, 17.3, 1.15, 1.2)
    f.box(m, 0, 18.0, 0.5, 2.7, 0.9, 1.5, hood)
    for s in (-1, 1):
        for i in range(2):
            u = s * (2.5 + i * 0.85)
            face(m, f, u - 0.36, u + 0.36, 11.2, 13.2 - i * 0.5, 0.48, glass, (0.6, 0.7, 1.05, 0.95))
        f.box(m, s * 3.25, 13.45, 0.72, 3.0, 0.4, 0.75, hood)
    # The same motif, smaller, high on the tower.
    t = Wall(*m.axis.xy(28.6, -41.85), -m.axis.c, -m.axis.s)
    face(m, t, -1.0, 1.0, 17.9, 19.6, 0.06, glass, (0.6, 0.7, 1.05, 0.95))
    t.box(m, 0, 19.8, 0.5, 2.7, 0.24, 1.1, hood)
    from detail import lettering

    lettering(m, f, "58", -15.4, 15.6, 0.52, 1.5, "d9d8d2")


def cafe111(m, p):
    """111/n-a7e2270c, web-google-01, web-naver-02: a brick end, a long shopfront
    with its door near the open corner, and a white post under the raised floor.
    The back wall is not photographed."""
    from carving import cylinder
    from elevations import face

    steel, brick = "62696c", "7d5141"
    m.block(p, -8, 0, "8d8a82")
    room = m.rect(-1.0, -0.5, 13.8, 7.6)
    m.block(room, 0, 3.65, "3c5358", underside=False)
    m.block(m.rect(-6.5, 0, 2.85, 8.68), 0, 3.65, brick, underside=False)
    m.block(p.buffer(0.45, join_style=2), 3.65, 4.05, steel)
    m.facade(p, 4.05, 7.45, 1, "shop", "4a4a48", "565a5a")
    m.block(p.buffer(0.75, join_style=2), 7.45, 7.72, steel, "8f9290")
    front = Wall(*m.axis.xy(0, 3.3), m.axis.c, m.axis.s)
    if m.lod:
        return
    for e in edges(p):
        # n-a7e2270c, n-c59913a3: weathered posts all along, slats only in the upper
        # third, and clear glass where the corner opens to the road.
        ends = [(x - m.axis.x) * m.axis.c + (z - m.axis.z) * m.axis.s for x, z in (e.xy(0), e.xy(e.w))]
        n = max(2, round(e.w / 1.55))
        for i in range(n + 1):
            e.box(m, i * e.w / n, 5.75, 0.24, 0.11, 3.35, 0.34, "685a4e")
        if min(ends) > 6:
            continue
        l = 3.6 if ends[0] > ends[1] and ends[0] > 6 else 0
        r = e.w - (3.6 if ends[1] > ends[0] and ends[1] > 6 else 0)
        for k in range(6):
            e.box(m, (l + r) / 2, 6.28 + k * 0.16, 0.2, r - l, 0.05, 0.1, "b08a5e")
    for e in edges(room):
        count = max(1, round(e.w / 1.25))
        for i in range(count + 1):
            e.box(m, i * e.w / count, 1.85, 0.04, 0.07, 3.6, 0.1, "2e3336")
        for y in (0.1, 0.95, 2.55):
            e.box(m, e.w / 2, y, 0.04, e.w, 0.07, 0.1, "2e3336")
    # Thin sign board under the soffit; the tenant's name is left off.
    from detail import lettering

    front.box(m, 0.2, 3.2, 0.5, 8.6, 0.5, 0.12, "272523")
    lettering(m, front, "CAFE", -1.4, 3.2, 0.58, 0.4, "e9dcb8")
    end = Wall(*m.axis.xy(7.9, 0), m.axis.s, -m.axis.c)
    lettering(m, end, "CAFE", 0, 3.85, 0.49, 0.26, "f0efe8")
    # The round plate behind the upper glass, blank because its tenant is unchecked.
    disc = [front.pt(5.6 + 0.62 * cos(i * pi / 8), 5.85 + 0.62 * sin(i * pi / 8), 1.22) for i in range(17)]
    for a, b in itertools.pairwise(disc):
        m.quad(front.pt(5.6, 5.85, 1.22), a, b, b, "e8dfc4")
    # The door stands forward of the glass, level with the terrace of the corner.
    from precincts import entry

    door = Wall(*m.axis.xy(4.5, 3.75), m.axis.c, m.axis.s)
    face(m, door, -1.5, 1.5, 0, 3.6, -0.1, "2b3032")
    entry(m, door, 2.5, depth=-0.05, verified=True, sign=False)
    face(m, door, -1.25, 1.25, 3.02, 3.6, 0.16, "2b2624")
    for x, z in ((7.2, 3.5), (7.2, -3.5)):
        cylinder(m, m.axis.pt(x, 0, z), m.axis.pt(x, 3.68, z), 0.24, "dddcd6", 12)


def halls(m):
    n = m.n
    p = m.p
    if n in ("60", "63"):
        from centre import administration, union

        (administration if n == "60" else union)(m)
    elif n == "58":
        m.door = m.axis.xy(17, -41.65)
        void = m.rect(17, -39, 19, 17)
        m.cut = void
        m.base(p, 6, 1.05, True)
        m.facade(p, 6, 16.65, 3)
        m.top(p, 16.65)
        m.slab(17, 6.09, -42, 21, 0.58, 4, white)
        from landmarks import portal

        m.slab(17, 3, -30.86, 19, 6, 0.46, "60858a")
        for x in range(9, 26, 2):
            m.slab(x, 2.84, -31.17, 0.12, 5.62, 0.2, white)
        portal(m, 17, -31.42, (0, -1), 0, 5)
        # Dark brick closes the porch left of the glass, with a notice board on it.
        m.slab(23.4, 3, -31.1, 6.4, 6, 0.5, "41261f")
        if not m.lod:
            m.slab(23.2, 1.9, -31.4, 3.4, 1.3, 0.12, "3a3f42")
        m.slab(17, 0.01, -37.5, 17.6, 0.18, 13, "a76e5b")
        for x in range(9, 26, 2):
            m.slab(x, 0.112, -37.5, 0.075, 0.04, 13, "d4b7a3")
        for z in range(-44, -30, 2):
            m.slab(17, 0.112, z, 17.6, 0.04, 0.074, "d4b7a3")
        for s in (-1, 1):
            m.slab(17 + s * 9.34, 2.94, -36, 1, 6, 12, "472a25")
        if not m.lod:
            from detail import lettering

            for x in (10, 24):
                m.block(geo.Point(m.axis.xy(x, -41.8)).buffer(0.53, quad_segs=5), -6, 5.98, "d4d2c7")
            lettering(m, Wall(*m.axis.xy(17, -44.14), -m.axis.c, -m.axis.s), "58", 0, 6.09, 0, 0.47, "423f39")
        # The round recess above the entry is visible from the plaza.
        centre = geo.Point(m.axis.xy(17, -37))
        well = centre.buffer(2.73, quad_segs=4 if m.lod else 12)
        m.block(m.rect(17, -37, 18.4, 9).difference(well), 5.3, 6.02, "ede9df")
        m.block(well, 5.95, 6.04, "8c8579")
        if not m.lod:
            m.block(well.difference(centre.buffer(2.62, quad_segs=12)), 5.24, 5.32, "b9afa4")
        if not m.lod:
            for x in (11, 23):
                for z in (-39, -35):
                    m.slab(x, 5.23, z, 0.36, 0.1, 1.51, "f1eddb")
        if m.lod:
            for x in (10, 24):
                m.slab(x, -0.45, -42, 0.76, 13.1, 0.76, white)
        north58(m)
    elif n == "16":
        low = p.intersection(m.rect(61, 0, 66, 100))
        high = p.difference(low)
        # The street photographs show window rows down to the ground floor.
        # The mapped walk cuts under the corner of the wing.
        walk = geo.LineString([m.axis.xy(-72.5, -33), m.axis.xy(-51, -24.4), m.axis.xy(-47.4, -23)])
        ground = p.difference(walk.buffer(1.8, cap_style=2))
        m.block(ground, -8, 0, "a3a5a4")
        m.facade(ground, 0, 4.65, 1, "pier", "dcdedd", "c4c6c5")
        m.facade(high, 4.65, 20.2, 4, "pier", "dcdedd", "c4c6c5")
        for e in edges(high):
            if e.w < 24:
                continue
            e.box(m, e.w * 0.24, 10.35, 0.58, 6.7, 20.5, 1.52, "dcdedd")
            e.box(m, e.w * 0.24, 10.72, 1.39, 1.48, 18.86, 0.29, "485968")
            for j in range(4):
                e.box(m, e.w * 0.24, 4.65 + j * 3.87, 1.6, 1.65, 0.31, 0.62, "b8b6b0")
        m.facade(low, 4.65, 16.3, 3)
        m.top(high, 20.2)
        m.top(low, 16.3)
        m.facade(p.intersection(m.rect(-76, -18, 22, 40)), 20.2, 24.3, 1, "glass")
        for e in edges(p):
            if e.w < 19:
                continue
            x, z = e.xy(e.w / 2)
            u = (x - m.axis.x) * m.axis.c + (z - m.axis.z) * m.axis.s
            if abs(u) > 74:
                h = 24.6 if u < 0 else 17.3
                for side in (-1, 1):
                    e.box(
                        m,
                        e.w * (0.5 + side * 0.295),
                        h / 2,
                        0.89,
                        e.w * 0.41,
                        h,
                        2.47,
                        "d7d4cb",
                    )
                e.box(m, e.w / 2, h / 2, 1.08, e.w * 0.186, h, 1.56, "485964")
                for i in range(1, int(h / 4) + 1):
                    e.box(m, e.w / 2, 4 * i, 1.96, e.w * 0.186, 0.28, 0.38, "adaea8")
            elif e.w > 36:
                for j in range(1, 5):
                    e.box(m, e.w / 2, 4.72 + j * 3.84, 0.62, e.w, 0.47, 1.41, "d7d3c7")
        # 16-reference-2: stair volume on the east wall facing 17, with a blue strip.
        near = geo.Point(m.axis.xy(50, -19.9))
        f = min(edges(p.simplify(0.3)), key=lambda e: geo.LineString([e.xy(0), e.xy(e.w)]).distance(near))
        f.box(m, 10.2, 7, 1.1, 7.6, 22, 2.6, "dcdedd")
        f.box(m, 7.4, 8, 2.44, 0.9, 19, 0.1, "2c4fa8")
        f.box(m, 17.2, 7.2, 0.35, 6.4, 18.2, 0.8, "dcdedd")
        for k in range(4):
            for u in (15.6, 18.7):
                f.box(m, u, 2.6 + k * 3.88, 0.77, 0.62, 1.5, 0.06, "4a5b67")
            f.box(m, 12.4, 3 + k * 3.88, 2.42, 0.5, 1.4, 0.06, "4a5b67")
        m.entry(9)
    elif n == "71":
        m.base(p, 5, 2, True)
        m.facade(p, 5, 9.2, 1)
        m.block(p, 9.2, 13.3, "cfc3a9", roof)
        m.top(p, 13.3, False)
        arena = m.rect(-1, -11, 75, 61)
        m.facade(arena, 13.3, 17.7, 1, "shop")
        vault(m, -1, -11, 77, 63, 17.7, 4.8, "bfc4c0")
        m.slab(0, 22.4, -11, 49, 1.9, 6, "a0b6b8")
        m.slab(0, 23.52, -11, 50, 0.36, 6.8, "e0e2db")
        m.entry(14)
    elif n == "71-2":
        m.base(p, 4.5, 1.6, True)
        m.facade(p, 4.5, 12.8, 2, "glass", "4c8184", "7ca1a4")
        vault(m, 0, 0, 86, 44, 12.8, 8.9, "bfbdb1", 24)
        for s in (-1, 1):
            x = s * 43.06
            for j in range(24):
                a, b = pi * j / 24, pi * (j + 1) / 24
                m.span(
                    (x, 12.8 + 8.9 * sin(a), -22 * cos(a)),
                    (x, 12.8 + 8.9 * sin(b), -22 * cos(b)),
                    0.54,
                    1.08,
                    "ded8c7",
                )
                m.span(
                    (x, 12.8 - 8.1 * sin(a), -22 * cos(a)),
                    (x, 12.8 - 8.1 * sin(b), -22 * cos(b)),
                    0.54,
                    1.08,
                    "ded8c7",
                )
            for i in range(-19, 20, 2):
                r = (1 - (i / 22) ** 2) ** 0.5
                m.slab(x + s * 0.11, 12.8 + 0.4 * r, i, 0.13, 17 * r, 0.12, "9db6af")
                m.slab(x - s * 0.01, 12.8 + 0.4 * r, i, 0.08, 17 * r, 2, "427676")
            for i in range(-3, 4):
                m.slab(
                    x + s * 0.19,
                    12.8 + i * 2.1,
                    0,
                    0.12,
                    0.15,
                    42 * (1 - (i / 4) ** 2) ** 0.5,
                    "76a29d",
                )
        m.entry(9)
    elif n == "111":
        cafe111(m, p)
    elif n in ("916", "917"):
        # Stepped shoulders on opposite sides of the recessed balcony stack.
        m.base(p, 4.1, 0.6)
        m.facade(p, 4.1, 22.1, 5)
        for side in (-1, 1):
            cap = p.intersection(m.rect(side * 14, 0, 9, 32))
            if cap.area < 10:
                continue
            h = 25.65 if side > 0 else 29.2
            m.facade(cap, 22.1, h, 1 if side > 0 else 2)
            m.top(cap, h, False)
        crown = p.intersection(m.rect(0, 0, 19, 32))
        m.facade(crown, 22.1, 32.75, 3)
        m.top(crown, 32.75, False)
        for s in (-1, 1):
            m.slab(0, 16.6, s * 13.2, 8, 32.8, 1.7, "334247")
            for j in range(9):
                y = 4.1 + j * 3.57
                m.slab(0, y, s * 14.02, 8.35, 0.35, 2.75, "e1ddcf")
                if j < 8:
                    m.slab(0, y + 0.63, s * 15.28, 8.1, 0.94, 0.12, "688e96")
                    m.slab(0, y + 1.16, s * 15.28, 8.1, 0.09, 0.16, white)
        m.entry(6)
    elif n == "109":
        m.base(p, 4)
        m.facade(p, 4, 7.7, 1)
        m.facade(p, 7.7, 12.1, 1, "glass", "517f74", dark)
        m.top(p, 12.1)
        m.slab(0, 3.86, -13.46, 36, 0.35, 3.6, "a29580")
        m.slab(0, 5.14, -15.2, 36, 0.14, 0.14, dark)
        for i in range(-17, 18, 2):
            m.slab(i, 4.5, -15.2, 0.09, 1.25, 0.09, dark)
        m.entry()
    else:
        h = m.ordinary()
        if n == "23":
            # Broad white fascia projecting past the paired lab windows.
            m.block(p.buffer(1.12, join_style=2), h + 0.2, h + 0.69, "e1e0d5", roof)
            if not m.lod:
                from detail import lettering

                for e in edges(p):
                    if e.w > 35 and e.c > 0:
                        lettering(m, e, "23", e.w * 0.76, h + 0.44, 1.16, 0.41, "29384b")
        if n in ("23", "25", "27"):
            for e in edges(p):
                if e.w < 15:
                    continue
                e.box(m, e.w / 2, h + 1.24, 0, e.w, 0.09, 0.085, dark)
                if not m.lod:
                    for j in range(0, int(e.w), 3):
                        e.box(m, j, h + 0.81, 0, 0.064, 0.85, 0.064, dark)
        if n in ("921", "922", "923", "924", "925", "926"):
            for e in edges(p):
                if e.w < 6:
                    continue
                num = max(1, round(e.w / 4.6))
                w = e.w / num
                for j in range(num):
                    u = (j + 0.5) * w
                    e.box(m, u, h / 2, 0.59, w * 0.39, h, 0.84, "78594c")
                    e.box(m, u - w * 0.19, h / 2, 0.75, 0.14, h, 0.64, "613e38")
                e.box(m, e.w / 2, h + 0.15, 0.26, e.w + 0.45, 0.48, 1.93, "d4c9b5")
        if n in ("931", "932", "933", "934", "935"):
            for e in edges(p):
                if e.w < 10:
                    continue
                if e.w < 20:
                    e.box(m, e.w / 2, h * 0.5, 0.48, e.w, h, 0.83, "895c4c")
                    continue
                num = round(e.w / 6)
                for j in range(num):
                    u = e.w * (j + 0.5) / num
                    e.box(m, u, h / 2, 0.38, 1.2, h, 0.84, "895342")
                    for k in range(5):
                        y = 1.95 + 3.6 * k
                        e.box(m, u - 1.93, y, 0.27, 2.54, 2.65, 0.39, "73a7ac")
                        e.box(m, u - 1.93, y - 1.37, 0.45, 2.61, 0.21, 0.73, white)
                        if not m.lod:
                            for i in range(10):
                                a, b = 2 * pi * i / 10, 2 * pi * (i + 1) / 10
                                m.quad(
                                    e.pt(u, y, 0.82),
                                    e.pt(u + 0.37 * cos(a), y + 0.37 * sin(a), 0.82),
                                    e.pt(u + 0.37 * cos(b), y + 0.37 * sin(b), 0.82),
                                    e.pt(u, y, 0.82),
                                    "375763",
                                )
        if n in (
            "900",
            "901",
            "902",
            "903",
            "904",
            "905",
            "906",
            "918",
            "919",
            "931",
            "932",
            "933",
            "934",
            "935",
        ):
            e = max(edges(p), key=lambda e: e.w)
            u = e.w * 0.36
            e.box(m, u, h / 2, 1.03, 4.3, h, 1.7, "304852")
            for s in (-1, 1):
                e.box(m, u + s * 2.35, h / 2, 1.1, 0.55, h + 1.7, 2.55, m.wall)
            for k in range(1, m.count + 1):
                y = 3.8 + 3.6 * (k - 1)
                e.box(m, u, y, 1.55, 4.9, 0.24, 3.2, m.trim)
                e.box(m, u, y + 0.75, 3, 4.65, 0.85, 0.21, "9daead")
        if n == "65":
            from elevations import face
            from punched import local

            m.slab(10, h + 0.32, 0, 56, 0.64, 36, "51443c")
            for s in (-1, 1):
                m.slab(10, 5.96, s * 16.63, 55, 3.1, 0.4, "504d4c")
                m.slab(10, 4.64, s * 16.9, 55, 0.52, 1.1, "34383c")
                side = local(m, 10, s * 16.99, "z", s)
                for j in range(0 if m.lod else 26):
                    face(m, side, 2 * j - 25.03, 2 * j - 24.97, 4.9, 7.5, 0, "383836")
        if n == "25-1":
            m.slab(20, 3.41, -18, 21, 6.83, 1.7, "9d513d")
            m.slab(20, 3.02, -18.92, 14, 6.04, 0.42, "2c4650")
            m.slab(20, 6.23, -20, 17, 0.52, 5, stone)
            for u in (14, 26):
                m.slab(u, 2.7, -21.6, 0.78, 7, 0.78, stone)
        if n == "26":
            for s in (-1, 1):
                m.slab(s * 14, h / 2, 0, 0.83, h, 19.85, "746559")
                m.slab(s * 14.5, h / 2, 0, 0.22, h, 3.5, "34454a")
                for i in range(1, m.count):
                    m.slab(s * 14.93, i * 3.6, 0, 1.86, 0.31, 4.61, white)
                    m.slab(s * 15.82, i * 3.6 + 0.55, 0, 0.1, 1.15, 4.6, stone)
        if n in ("25", "26", "27"):
            for e in edges(p):
                if e.w < 15:
                    continue
                u = e.w * 0.44
                e.box(m, u, h * 0.47, 0.44, 4.1, h * 0.94, 0.64, "59797d")
                for s in (-1, 1):
                    e.box(m, u + s * 2.18, h * 0.5, 0.49, 0.27, h, 1.01, white)
                for j in range(1, m.count):
                    e.box(m, u, j * 3.6, 0.83, 4.32, 0.22, 0.35, stone)
        if n == "46":
            from math import sqrt

            pt = p.representative_point()
            for i in range(10):
                m.block(
                    pt.buffer(3 * sqrt(1 - (i / 10) ** 2)),
                    h + i * 0.3,
                    h + i * 0.3 + 0.31,
                    "dbdfdc",
                )
            # The rounded corner stays glazed; the door sits on the flat wall
            # beside it. No photograph shows it, so it is not listed.
            from precincts import postern
            from punched import local

            postern(m, local(m, 4.12, 6.1, "x"), 0.12, "c9ccca", 1.9)
            m.doors.clear()


def build(m):
    import outer
    import outskirts
    import precincts
    import punched

    n = m.n
    if n == "gate":
        gate(m)
    elif n == "120":
        crossings.service(m, streets)
    elif n == "300":
        crossings.engineering300(m)
    elif n == "312":
        crossings.bridge312(m)
    elif n == "43-2":
        m.block(m.p.difference(m.cut), -12, 7.14, "aaa99e")
        m.facade(m.p, 7.14, 16.9, 3, "ribbon", "bdb6a7", "d8d8ce")
        m.top(m.p, 16.9)
    elif n == "151":
        museum(m)
    elif m.b["id"] == "329398248":
        roadside_science(m)
    elif outskirts.fit(m) or outer.fit(m) or punched.fit(m) or precincts.refit(m) or elevations.refine(m):
        pass
    elif n in special:
        special[n](m)
    elif n == "62-1":
        kwanjeong(m)
    elif n in ("301", "302"):
        engineering(m)
    elif n in ("252", "253", "254"):
        passage(m, m.p, clear=(-75.4, 193.3) if n == "253" else None)
    else:
        halls(m)
    from landmarks import finish

    finish(m)
    outskirts.crown(m)
    side_doors(m)
    if n == "39" and not m.lod:
        # The low doorway left of the stair comes after the main door above it.
        m.doors.append(m.axis.pt(-15.2, -0.32, 46.55))
    fit_out(m)
    if n != "gate":
        accents(m)
    # Where the survey labels a connector inside another footprint, own it
    # on the first hall. Other bridges follow mapped pedestrian ways.
    for a, b in [("1", "2"), ("6", "7"), ("51", "52")]:
        if n == a:
            link(m, b)
    for ident, a, b, y in bridges:
        if n != a:
            continue
        line = next(l for r, l in streets if r["id"] == ident)
        points = list(line.coords)
        if sites[a].distance(geo.Point(points[0])) > sites[a].distance(geo.Point(points[-1])):
            points.reverse()
        if b:
            for idx, building in ((0, a), (-1, b)):
                p, q = nearest_points(sites[building], geo.Point(points[idx]))
                if p.distance(q) > 0.1:
                    points[idx] = p.coords[0]
        path = translate(geo.LineString(points), -m.x, -m.z)
        if not y:
            passage(
                m,
                path.buffer(1.85, cap_style=3),
                min(3.6, Model(records[b], True).grade() - m.grade()),
            )
        else:
            if b:
                y = max(y, Model(records[b], True).grade() - m.grade() + 3.75)
            else:
                y = Model(records["43-1"], True).grade() + 11.4 - m.grade()
            deck = path.buffer(1.24, cap_style=3, join_style=2)
            m.block(deck, y - 0.39, y, "939b99")
            if ident == "435329616":
                m.facade(deck, y, y + 2.95, 1, "glass", "859ca1", "b8c5c5")
                m.block(deck.buffer(0.13), y + 2.95, y + 3.18, white)
                continue
            if ident.startswith("148538628") and b:
                for idx, bid in ((0, a), (-1, b)):
                    poly = translate(sites[bid], -m.x, -m.z)
                    point = geo.Point(path.coords[idx])
                    e = min(
                        edges(poly),
                        key=lambda e: geo.LineString([e.xy(0), e.xy(e.w)]).distance(point),
                    )
                    anchor = nearest_points(point, poly.exterior)[1]
                    f = Wall(anchor.x, anchor.y, e.c, e.s)
                    f.box(m, 0, y + 1.44, 0.93, 3, 2.9, 2.1, "394947")
                    for u in (-1.46, 0, 1.46):
                        f.box(m, u, y + 1.44, 2.02, 0.09, 2.9, 0.15, white)
                    f.box(m, 0, y + 3, 1.27, 3.64, 0.26, 3, white)
                    f.box(m, 0, y - 0.14, 1, 3.33, 0.27, 2.6, white)
            for e in edges(deck):
                if e.w < 3:
                    continue
                e.box(m, e.w / 2, y + 1, 0, e.w, 0.1, 0.1, dark)
                for i in range(round(e.w / 1.4) + 1):
                    e.box(m, i * e.w / round(e.w / 1.4), y + 0.5, 0, 0.065, 1, 0.065, dark)


def side_doors(m):
    """Doors where a mapped footway ends at a wall. No photograph shows them."""
    from precincts import frontage, postern

    x, z, floor, shell = {
        "22": (-83, 236.4, 2.1, "dbd8cb"),
        "35": (-2.7, 429.6, -2.15, "c9c6bd"),
    }.get(m.n, (0, 0, 0, None))
    if shell:
        postern(m, frontage(m, x, z, 4), floor, shell)


# Way, owner, destination (None denotes a junction), estimated deck height.
bridges = [
    ("167983607", "2", "3", 0),
    ("167983610", "3", "5", 0),
    ("167606288", "22", "56", 7.5),
    ("435329616", "20", "143", 4.2),
    ("1485386284", "34", "36", 12.75),
    ("1485386285", "43-1", "34", 11.4),
    ("1485386286", "36", "37", 4.1),
]


def coords(x, z):
    return {"x": round(x, 3), "z": round(z, 3)}


def main():
    from outskirts import NAMES

    manifest = []
    for lod in (True, False):
        dest = out / "lod" if lod else out
        totals = [0, 0, 0]
        largest = (0, "")
        for b in [
            *buildings,
            {"id": "new-303", "number": "303", "name": "해동첨단공학관"},
        ]:
            key = b["id"]
            if key.isdecimal():
                key = "way-" + key
            elif key.startswith("r"):
                key = "relation-" + key[1:]
            m = Model(b, lod)
            if m.n == "303":
                haedong.haedong(m)
            else:
                build(m)
                m.foundations()
            filename = key + ".glb"
            counts = m.save(dest / filename)
            totals = [x + y for x, y in zip(totals, counts)]
            largest = max(largest, (counts[0], filename))
            if not lod:
                name = (b["number"] + "동 " if b["number"] and m.n != "gate" else "") + NAMES.get(
                    key, b["name"]
                )
                manifest.append(
                    {
                        "id": key,
                        "file": filename,
                        "name": name,
                        "origin": coords(m.x, m.z),
                        "entrance": coords(*m.door),
                        "doors": [dict(coords(x, z), y=round(y, 3)) for x, y, z in m.doors],
                    }
                )
        print(
            dest,
            len(buildings) + 1,
            "triangles, bytes, draws",
            totals,
            "peak triangles",
            largest,
            flush=True,
        )
    (out / "manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n")


if __name__ == "__main__":
    main()
