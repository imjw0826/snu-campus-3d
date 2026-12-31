"""World-axis glTF. Static surfaces share a mesh, repeated bays share a local prototype."""

import json
import struct
from functools import lru_cache
from math import atan2, cos, hypot, sin

import mapbox_earcut as ear
import numpy as np
from shapely.geometry.polygon import orient


@lru_cache(None)
def color(hexcode):
    return tuple(round(255 * ((n / 255 + 0.055) / 1.055) ** 2.4) for n in bytes.fromhex(hexcode)) + (255,)


SIGN_BLUE = "2f4fa3"  # finish.js keeps this one blue opaque


@lru_cache(None)
def metal(hexcode):
    """The shared finish reads blue greys as glass. Keep slender frames opaque."""
    r, g, b = bytes.fromhex(hexcode)
    red, _, blue, _ = color(hexcode)
    if hexcode == SIGN_BLUE or red * 1.28 > blue or red + color(hexcode)[1] + blue > 268:
        return hexcode
    mean = round((r + 2 * g + b) / 4)
    return bytes((mean, mean, min(255, mean + 2))).hex()


def parts(p):
    if p.geom_type == "Polygon":
        if not p.is_empty and p.area > 0.01:
            yield orient(p, -1)
    elif hasattr(p, "geoms"):
        for child in p.geoms:
            yield from parts(child)


def edges(p):
    for poly in parts(p):
        for ring in (poly.exterior, *poly.interiors):
            for a, b in zip(ring.coords, list(ring.coords)[1:]):
                dx, dz = b[0] - a[0], b[1] - a[1]
                w = hypot(dx, dz)
                if w > 0.01:
                    yield Wall(a[0], a[1], dx / w, dz / w, w)


class Wall:
    def __init__(self, x, z, c, s, w=0):
        self.x, self.z, self.c, self.s, self.w = x, z, c, s, w

    def xy(self, u, d=0):
        return self.x + self.c * u - self.s * d, self.z + self.s * u + self.c * d

    def pt(self, u, y, d=0):
        x, z = self.xy(u, d)
        return x, y, z

    def box(self, m, u, y, d, w, h, t, col):
        start = len(m.indices)
        m.box(*self.pt(u, y, d), w, h, t, col, self.c, self.s)
        back = d - t / 2
        if len(m.indices) > start and (
            (m.lod and back < 0.021 < d + t / 2) or (w * h < 4 and -0.06 < back < 0.021)
        ):
            # Trim fixed to the wall: its back is never seen.
            del m.indices[-24:-18]


class Mesh:
    lod = False

    def __init__(self):
        self.vertices = []
        self.colors = []
        self.indices = []
        self.instances = {}

    def quad(self, a, b, c, d, col):
        i = len(self.vertices)
        self.vertices.extend((a, b, c, d))
        self.colors.extend([color(col)] * 4)
        if a != b and b != c:
            self.indices.extend((i, i + 1, i + 2))
        if a != d and c != d:
            self.indices.extend((i, i + 2, i + 3))

    def tone(self, *scales):
        """Shade the corners of the last quad, for the fall of light into a reveal."""
        for i, k in enumerate(scales):
            rgba = self.colors[-4 + i]
            self.colors[-4 + i] = tuple(min(255, round(v * k)) for v in rgba[:3]) + (255,)

    def box(self, x, y, z, w, h, t, col, c=1, s=0):
        slim = sorted((w, h, t))[1]
        if self.lod and slim < 0.2:
            return  # Under a pixel at the distance where this level is shown.
        if slim < 0.3:
            col = metal(col)
        a, b = c * w / 2, s * w / 2
        e, f = -s * t / 2, c * t / 2
        i = len(self.vertices)
        for Y in (y - h / 2, y + h / 2):
            self.vertices.extend(
                [
                    (x - a - e, Y, z - b - f),
                    (x + a - e, Y, z + b - f),
                    (x + a + e, Y, z + b + f),
                    (x - a + e, Y, z - b + f),
                ]
            )
        self.colors.extend([color(col)] * 8)
        self.indices.extend(
            i + k
            for k in (
                0,
                1,
                2,
                0,
                2,
                3,
                4,
                7,
                6,
                4,
                6,
                5,
                0,
                4,
                5,
                0,
                5,
                1,
                1,
                5,
                6,
                1,
                6,
                2,
                2,
                6,
                7,
                2,
                7,
                3,
                3,
                7,
                4,
                3,
                4,
                0,
            )
        )
        bottom, top = y - h / 2 < -5, False
        if h > 1 and max(w, t) < 0.16:
            # The ends of a slender mullion or post are never seen.
            bottom = top = True
        if bottom:  # Buried feet of piers and foundations included.
            del self.indices[-36 : -24 if top else -30]

    def beam(self, a, b, w, t, col):
        if self.lod and max(w, t) < 0.2:
            return
        if max(w, t) < 0.3:
            col = metal(col)
        delta = np.subtract(b, a)
        n = np.linalg.norm(delta)
        if n < 0.001:
            return
        axis = delta / n
        side = np.cross(axis, (0, 1, 0) if abs(axis[1]) < 0.999 else (1, 0, 0))
        side /= np.linalg.norm(side)
        up = np.cross(axis, side) * w / 2
        side *= t / 2
        corners = [
            tuple(p + u * side + v * up) for p in (a, b) for u, v in ((1, 1), (1, -1), (-1, -1), (-1, 1))
        ]
        for k in range(4):
            j = (k + 1) % 4
            self.quad(corners[k], corners[j], corners[j + 4], corners[k + 4], col)
        if n > 0.4 and max(w, t) < 0.26:
            # The ends of a slender rail or mullion are never seen.
            return
        self.quad(*corners[:4], col)
        self.quad(*corners[4:], col)

    def cap(self, p, y, col, down=False):
        for poly in parts(p):
            rings = [list(r.coords)[:-1] for r in (poly.exterior, *poly.interiors)]
            v = np.array([pt for ring in rings for pt in ring], dtype=float)
            tri = ear.triangulate_float64(v, np.cumsum(list(map(len, rings)), dtype=np.uint32))
            i = len(self.vertices)
            self.vertices.extend((x, y, z) for x, z in v)
            self.colors.extend([color(col)] * len(v))
            self.indices.extend(((tri if down else tri[::-1]) + i).tolist())

    def block(self, p, lo, hi, col, roof=None, *, underside=True):
        self.cap(p, hi, roof or col)
        if lo > 0 and underside:
            self.cap(p, lo, col, True)
        for e in edges(p):
            self.quad(e.pt(0, lo), e.pt(e.w, lo), e.pt(e.w, hi), e.pt(0, hi), col)

    def instance(self, key, make, e, u, y, d, w, h):
        if key not in self.instances:
            self.instances[key] = (make(), [], [], [])
        _, tr, rot, sc = self.instances[key]
        tr.append(e.pt(u, y, d))
        a = -atan2(e.s, e.c) / 2
        rot.append((0, sin(a), 0, cos(a)))
        sc.append((w, h, 1))

    def save(self, path):
        # Quantize to 5 mm. Four shorts per position keep strides 4-byte aligned.
        binary = bytearray()
        views = []
        acc = []
        meshes = []
        nodes = []

        def add(arr, kind, typ, normalized=False, bounds=True):
            arr = np.ascontiguousarray(arr)
            v = {
                "buffer": 0,
                "byteOffset": len(binary),
                "byteLength": arr.nbytes,
            }
            if kind == "VEC3" and typ == 5122:
                v["byteStride"] = 8
            views.append(v)
            binary.extend(arr.tobytes())
            binary.extend(bytes(-len(binary) % 4))
            a = {"bufferView": len(views) - 1, "componentType": typ, "count": len(arr), "type": kind}
            if normalized:
                a["normalized"] = True
            if kind == "VEC3" and bounds:
                a.update(min=arr.min(axis=0)[:3].tolist(), max=arr.max(axis=0)[:3].tolist())
            acc.append(a)
            return len(acc) - 1

        tris = 0
        for m, tr, rot, sc in [(self, None, None, None), *self.instances.values()]:
            # Walls repeat their corners. Shading is flat, so equal vertices can be shared.
            # Repeated parts use the full short range; their instance scale undoes it.
            grid = 200 if not tr else 32000 / np.abs(np.array(m.vertices)).max()
            p = np.rint(np.array(m.vertices) * grid).astype("<i4")
            rgba = np.array(m.colors, "u1")
            _, first, shared = np.unique(
                np.column_stack((p, rgba)), axis=0, return_index=True, return_inverse=True
            )
            order = np.argsort(first)
            rank = np.empty_like(order)
            rank[order] = np.arange(len(order))
            p, rgba = p[first[order]], rgba[first[order]]
            corners = rank[shared.reshape(-1)][np.array(m.indices).reshape(-1, 3)]
            a, b, c = corners.T
            keep = (a != b) & (b != c) & (c != a)
            if not tr and p[:, 1].min() < -1200:
                # Undersides of the footings, six metres down, are never seen.
                keep &= p[corners][:, :, 1].max(axis=1) > p[:, 1].min()
            corners = corners[keep].reshape(-1)
            node = {"mesh": len(meshes)}
            if tr:
                attrs = {
                    k: add(
                        (np.array(a) / (grid if k == "SCALE" else 1)).astype("<f4"), kind, 5126, bounds=False
                    )
                    for k, a, kind in [
                        ("TRANSLATION", tr, "VEC3"),
                        ("ROTATION", rot, "VEC4"),
                        ("SCALE", sc, "VEC3"),
                    ]
                }
                node["extensions"] = {"EXT_mesh_gpu_instancing": {"attributes": attrs}}
            else:
                assert np.abs(p).max() < 32766, path
                node["scale"] = [0.005] * 3
            pos = add(np.pad(p.astype("<i2"), ((0, 0), (0, 1))), "VEC3", 5122)
            nodes.append(node)
            colors = add(rgba, "VEC4", 5121, True)
            size, typ = ("u1", 5121) if len(p) < 255 else ("<u2", 5123) if len(p) < 65535 else ("<u4", 5125)
            idx = add(corners.astype(size), "SCALAR", typ)
            meshes.append(
                {
                    "primitives": [
                        {"attributes": {"POSITION": pos, "COLOR_0": colors}, "indices": idx, "material": 0}
                    ]
                }
            )
            tris += len(corners) // 3 * (len(tr) if tr else 1)
        ext = ["KHR_mesh_quantization"] + (["EXT_mesh_gpu_instancing"] if self.instances else [])
        data = {
            "asset": {
                "version": "2.0",
                "copyright": "Map geometry © OpenStreetMap contributors, ODbL / Overture Maps",
            },
            "extensionsUsed": ext,
            "extensionsRequired": ext,
            "scene": 0,
            "scenes": [{"nodes": list(range(len(nodes)))}],
            "nodes": nodes,
            "meshes": meshes,
            "materials": [
                {
                    "doubleSided": True,
                    "pbrMetallicRoughness": {"metallicFactor": 0, "roughnessFactor": 0.77},
                }
            ],
            "buffers": [{"byteLength": len(binary)}],
            "bufferViews": views,
            "accessors": acc,
        }
        header = json.dumps(data, separators=(",", ":")).encode()
        header += b" " * (-len(header) % 4)
        path.write_bytes(
            struct.pack("<4sIII4s", b"glTF", 2, 28 + len(header) + len(binary), len(header), b"JSON")
            + header
            + struct.pack("<I4s", len(binary), b"BIN\0")
            + binary
        )
        return tris, path.stat().st_size, len(nodes)
