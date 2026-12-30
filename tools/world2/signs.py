# 건물 벽 위쪽 귀퉁이의 동 번호 자리를 모형 면에서 찾는다: 창이 아닌 평평한 벽, 길에서 보이는 쪽. 숫자 크기와 자리는 사진의 관례를 따른 추정
import sys, os, json, pickle, math, numpy as np, shapely
from shapely.geometry import Polygon, Point, LineString
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *
import nav
net = pickle.load(open(W + 'net.pkl', 'rb')); LD = pickle.load(open(W + 'layers.pkl', 'rb')); man = {m['id'].replace('way-', '').replace('relation-', 'r'): m for m in json.load(open(OUT + 'buildings/manifest.json'))}
way = shapely.unary_union([LD['layers'][k] for k in ('road', 'side', 'ped', 'foot', 'paved')]); shapely.prepare(way); solid = LD['solid']; shapely.prepare(solid)
SKIP = {'252', '253', '254', 'gate', '301', '30-2', '125-2'}  # 연결동과, 모형에 숫자가 이미 있는 동
out = []; none = []
from concurrent.futures import ThreadPoolExecutor
def one(b):
    num = str(b['number'] or ''); m = man.get(b['id'])
    if not m or not num or num in SKIP or len(num) > 5 or not num.replace('-', '').isdigit(): return num, None
    T, C = nav.triangles(OUT + 'buildings/' + m['file'], colour=True); T = np.asarray(T).reshape(-1, 3, 3) + [m['origin']['x'], 0, m['origin']['z']]; C = np.asarray(C)[:, :3]
    n = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]); a = np.linalg.norm(n, axis=1); k = a > 1e-6; T, C, n = T[k], C[k], n[k] / a[k][:, None]
    glass = (C[:, 0] * 1.28 <= C[:, 2]) & (C.mean(1) < .34); p = b['poly'] if isinstance(b['poly'], Polygon) else max(b['poly'].geoms, key=lambda q: q.area); ring = np.array(shapely.geometry.polygon.orient(p.simplify(.4), 1).exterior.coords); c0 = np.array(p.centroid.coords[0]); ent = np.array([m['origin']['x'] + m['entrance']['x'], m['origin']['z'] + m['entrance']['z']]); cand = []
    for u, v in zip(ring, ring[1:]):
        L = math.dist(u, v)
        if L < 5: continue
        t = (v - u) / L; nn = np.array([t[1], -t[0]]); f = np.abs(n[:, 0] * nn[0] + n[:, 2] * nn[1]) > .97; s = (T[f][:, :, [0, 2]] - u) @ t; d = (T[f][:, :, [0, 2]] - u) @ nn; y = T[f][:, :, 1]; ok = (d.max(1) < 2.6) & (d.min(1) > -3.5) & (s.max(1) > 0) & (s.min(1) < L)
        front = (d.max(1) > .7) & (d.min(1) < 9) & (s.max(1) > 0) & (s.min(1) < L); FS, FD, FY = s[front], d[front].max(1), y[front]  # 벽 앞으로 나온 차양과 기둥
        s, d, y, g_, cc = s[ok], d[ok].mean(1), y[ok], glass[f][ok], C[f][ok]
        if not len(s): continue
        solid_top = y.max(); den = (y[:, 1] - y[:, 2]) * (s[:, 0] - s[:, 2]) + (s[:, 2] - s[:, 1]) * (y[:, 0] - y[:, 2]); den = np.where(abs(den) < 1e-9, 1e9, den)
        for H in ((1.25, 1.0, .8) if solid_top > 9 else (.8, .65)):
            w = .62 * H * len(num); 
            for side in (0, 1):
                for e in (.55, 1.1, 1.8, 2.8, 4.2):
                    s0 = e + w / 2 if side == 0 else L - e - w / 2
                    if not w / 2 + .3 < s0 < L - w / 2 - .3: continue
                    for dn in np.arange(.35, min(9, solid_top - 3.2), .3):
                        yc = solid_top - dn - H / 2; S = s0 + np.array([-1, -.5, 0, .5, 1]) * (w / 2 + .06); Yq = yc + np.array([-1, 0, 1]) * (H / 2 + .05); SS, YY = (q.ravel() for q in np.meshgrid(S, Yq))
                        l0 = ((y[:, 1] - y[:, 2])[:, None] * (SS - s[:, 2][:, None]) + (s[:, 2] - s[:, 1])[:, None] * (YY - y[:, 2][:, None])) / den[:, None]; l1 = ((y[:, 2] - y[:, 0])[:, None] * (SS - s[:, 2][:, None]) + (s[:, 0] - s[:, 2])[:, None] * (YY - y[:, 2][:, None])) / den[:, None]; ins = (l0 > -1e-4) & (l1 > -1e-4) & (l0 + l1 < 1.0001); dd = np.where(ins, d[:, None], -99); i = dd.argmax(0); q = dd[i, np.arange(15)]
                        if q.min() < -50 or np.ptp(q) > .07: continue
                        gl = g_[i].mean(); col = cc[i].mean(0)
                        if np.ptp(cc[i].mean(1)) > .2: continue
                        P = u + t * s0 + nn * (q.max() + .3); far = [P + nn * r for r in (3, 8, 16, 26)]; blocked = solid.intersects(LineString([P + nn * .5, P + nn * 12])); reach = min((r for r, z in zip((3, 8, 16, 26), far) if shapely.dwithin(way, Point(z), 2.5)), default=60)
                        sc = dn * .55 + gl * 14 + e * .35 + (8 if blocked else 0) + reach * .12 + 9 * bool(((FS.max(1) > s0 - w / 2) & (FS.min(1) < s0 + w / 2) & (FY.max(1) > yc - H / 2 - .45 * FD) & (FY.min(1) < yc + H / 2)).any()) - 2.2 * float(nn @ (ent - c0)) / (np.linalg.norm(ent - c0) + 1) + (1.25 - H) * 5 - min(L, 14) * .05 * (L < 26); cand.append((sc, float(P[0] - nn[0] * .3), yc, float(P[1] - nn[1] * .3), nn.tolist(), H, float(col.mean()), gl > .5)); break
    cand.sort(key=lambda q: q[0]); res = []
    for q in cand:
        if len(res) < 2 and all(np.dot(q[4], r[4]) < .5 for r in res) and (not res or q[0] < res[0][0] + 7) and not (q[7] and res): res.append(q)
    return num, [dict(id=m['id'], t=num, x=round(q[1], 2), y=round(float(q[2]), 2), z=round(q[3], 2), a=round(math.atan2(q[4][0], q[4][1]), 4), h=q[5], c=0 if q[6] < .47 or q[7] else 1) for q in res]
with ThreadPoolExecutor(6) as ex: R_ = list(ex.map(one, net['buildings']))
for num, r in R_:
    if r is None: continue
    if not r: none.append(num)
    out += r
json.dump(out, open(W + 'signs.json', 'w')); print('wall numbers', len(out), 'buildings', len({q['id'] for q in out}), 'none', none)
