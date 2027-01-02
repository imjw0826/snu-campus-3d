"""모형에서 문을 찾는다. 양문 손잡이 한 쌍의 자리에서 문 가운데, 바깥 방향, 문턱 높이를 얻는다(건물 좌표)."""
import json, os, numpy as np, scipy.sparse as sp
from scipy.sparse.csgraph import connected_components
from shapely.geometry import Point, Polygon
import nav
BAR = ((.735, .03, .78), (.63, .012, .85))  # 손잡이 길이, 허용 차, 문턱에서 손잡이 아래 끝까지


def find(path):
    T = np.asarray(nav.triangles(path), float).reshape(-1, 3, 3); u, i = np.unique(np.round(T.reshape(-1, 3), 3), axis=0, return_inverse=True); i = i.reshape(-1, 3)
    k, l = connected_components(sp.coo_matrix((np.ones(len(i) * 2), (np.r_[i[:, 0], i[:, 1]], np.r_[i[:, 1], i[:, 2]])), (len(u), len(u))), False)
    lo = np.full((k, 3), 1e9); hi = -lo; np.minimum.at(lo, l, u); np.maximum.at(hi, l, u); s = hi - lo; c = (lo + hi) / 2; thin = np.hypot(s[:, 0], s[:, 2]) < .17
    A = np.linalg.norm(np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]), axis=1) / 2; C = T.mean(1); out = []; used = set()
    for L, tol, down in BAR:
        ok = np.flatnonzero(thin & (abs(s[:, 1] - L) < tol))
        for a in ok:
            q = [j for j in ok if j != a and j not in used and abs(c[j, 1] - c[a, 1]) < .03 and .08 < np.hypot(*(c[j] - c[a])[[0, 2]]) < .9]
            if a in used or not q: continue
            j = min(q, key=lambda j: np.hypot(*(c[j] - c[a])[[0, 2]])); used |= {a, j}; t = (c[j] - c[a])[[0, 2]]; t = t / np.hypot(*t); n = np.array([t[1], -t[0]]); p = (c[a] + c[j])[[0, 2]] / 2; y = float(lo[a, 1]) - down
            d = C[:, [0, 2]] - p; f = (abs(d @ t) < 1) & (C[:, 1] > y + .3) & (C[:, 1] < y + 2) & (abs(d @ n) < .2) & (A > .3)  # 문짝 유리는 손잡이 안쪽에 있다
            m = float(np.median((d @ n)[f])) if f.any() else 0; out.append((p, -n if m > 0 else n, y))
    return out


def doors(folder, polys):
    """모형 id → [(문 가운데 xz, 바깥 방향, 문턱)] (세계 좌표 xz, 문턱은 건물 바닥 기준). 손잡이가 없는 모형은 적어 둔 문과 윤곽을 쓴다."""
    D = {}
    for m in json.load(open(folder + 'manifest.json')):
        o = np.array([m['origin']['x'], m['origin']['z']]); r = [(p + o, n, y) for p, n, y in find(folder + m['file'])]; b = polys.get(m['id'].replace('way-', '').replace('relation-', 'r'))
        if not r and b is not None:
            x = b.exterior if hasattr(b, 'exterior') else max(b.geoms, key=lambda g: g.area).exterior
            for d in m.get('doors') or []:
                p = o + [d['x'], d['z']]; s = x.project(Point(p)); a, c = (np.array(x.interpolate((s + v) % x.length).coords[0]) for v in (.4, -.4)); t = (a - c) / (np.hypot(*(a - c)) + 1e-9); n = np.array([t[1], -t[0]]); r.append((p, -n if b.contains(Point(p + n * .8)) else n, d.get('y', 0)))
        if r: D[m['id'].replace('way-', '').replace('relation-', 'r')] = r
    return D
