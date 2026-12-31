"""자동 검사: 기초·도로 높이·겹침·도로망·건물 앞 단차. 숫자만 출력한다."""
from common import *
import pickle, shapely, networkx as nx, sys
from shapely.geometry import LineString, Point, Polygon
from shapely.ops import unary_union
from shapely import STRtree
from scipy.ndimage import map_coordinates
M = np.load(W + 'mesh.npz'); V, TRI, TC, VQ = M['V'], M['tri'], M['tcls'], M['VQ']; code = pickle.load(open(W + 'code.pkl', 'rb')); inv = {v: k for k, v in code.items()}
net = pickle.load(open(W + 'net.pkl', 'rb')); LD = pickle.load(open(W + 'layers.pkl', 'rb')); G = np.load(W + 'ground.npz')['G']; H = json.load(open(W + 'out/head.json')); fail = 0
def rep(n, v, ok): global fail; fail += not ok; print(('통과 ' if ok else '실패 ') + n + ': ' + str(v))
gf = lambda x, z: map_coordinates(G, [(np.atleast_1d(z) - Z0) / 1.25, (np.atleast_1d(x) - X0) / 1.25], order=1, mode='nearest'); ROAD = [code[k] for k in ('road', 'side', 'ped', 'foot', 'lot', 'paved')]
P = V[TRI]; u_, v_ = P[:, 1] - P[:, 0], P[:, 2] - P[:, 0]; A = np.abs(u_[:, 0] * v_[:, 1] - u_[:, 1] * v_[:, 0]) / 2; T = shapely.polygons(P[:, :, :2]); big = A > 1e-4; tree = STRtree(T[big]); PB, CB = P[big], TC[big]
def height(pts, pick=max):  # 메시에서 읽은 높이(여러 면이면 pick)
    i, j = tree.query(shapely.points(pts), predicate='intersects'); a, b, c = PB[j, 0], PB[j, 1], PB[j, 2]; p = pts[i]; d = (b[:, 1] - c[:, 1]) * (a[:, 0] - c[:, 0]) + (c[:, 0] - b[:, 0]) * (a[:, 1] - c[:, 1]); u = np.clip(((b[:, 1] - c[:, 1]) * (p[:, 0] - c[:, 0]) + (c[:, 0] - b[:, 0]) * (p[:, 1] - c[:, 1])) / d, 0, 1); v = np.clip(((c[:, 1] - a[:, 1]) * (p[:, 0] - c[:, 0]) + (a[:, 0] - c[:, 0]) * (p[:, 1] - c[:, 1])) / d, 0, 1); h = u * a[:, 2] + v * b[:, 2] + (1 - u - v) * c[:, 2]; h = np.clip(h, PB[j, :, 2].min(1), PB[j, :, 2].max(1)); o = np.full(len(pts), np.nan)
    for k, q in zip(i, h): o[k] = q if np.isnan(o[k]) else pick(o[k], q)
    return o
WIDTH = {}; exec(open(os.path.dirname(os.path.abspath(__file__)) + '/observed.py').read())
# 1. 기초: 모델 바닥(manifest y=0 아래 최소 6m)과 둘레 지면
low = []; hang = []; bury = []; ent = []
for m in H['models']:
    b = next((b for b in net['buildings'] if ('way-' + b['id'] if b['id'][0].isdigit() else b['id'].replace('r', 'relation-', 1) if b['id'][0] == 'r' else b['id']) == m['id']), None)
    if b is None: continue
    ring = b['poly'].buffer(.6).exterior if hasattr(b['poly'].buffer(.6), 'exterior') else b['poly'].convex_hull.exterior; q = np.array([ring.interpolate(s).coords[0] for s in np.arange(0, ring.length, 1.5)]); q = q[(q[:, 0] > X0) & (q[:, 0] < X1) & (q[:, 1] > Z0) & (q[:, 1] < Z1)]
    if not len(q): continue
    g = gf(q[:, 0], q[:, 1]); base_ = m['y'] + m['min'][1]; low.append((float(g.min() - min(base_, H.get('plinth', {}).get(m['id'], 1e9))), m['id'], m['name'])); bury.append((float(np.median(g) - m['y']), m['id'], m['name']))
bad = [x for x in low if x[0] < .3]; rep('건물 기초가 둘레 지면보다 얕은 건물', f'{len(bad)} / {len(low)} (최소 여유 {min(low)[0]:.2f}m) {bad[:6]}', not bad)
# 2. 도로 정점과 표고면
dem = np.load(W + 'dem.npz'); m = np.isin(TC, [code['road']]); vi = np.unique(TRI[m]); d = V[vi, 2] - map_coordinates(dem['H'], [(V[vi, 1] - float(dem['z0'])) / 2.5, (V[vi, 0] - float(dem['x0'])) / 2.5], order=1); rep('도로 정점과 원 표고면 차이 중앙값/95%/최대(m)', f'{np.median(abs(d)):.2f} / {np.percentile(abs(d), 95):.2f} / {abs(d).max():.2f}', np.percentile(abs(d), 95) < 2.5); far = np.flatnonzero(abs(d) > 4); sp = []
for i in far[np.argsort(-abs(d[far]))]:
    if all(math.dist(V[vi[i], :2], q[:2]) > 40 for q in sp): sp.append((*np.round(V[vi[i], :2]).astype(int).tolist(), round(float(d[i]), 1)))
print('참고 4m 넘게 다른 도로 자리(5m 등고선 자료의 간격 안에서 추정한 곳):', len(far), sp[:12])
# 이음매: 모든 변이 두 면에 공유되거나(높이가 다르면 수직면) 건물·가장자리에 닿는다
key = np.round(V[:, :2] * 100).astype(int); e = {}
for t in TRI:
    for a, b in ((0, 1), (1, 2), (2, 0)): p, q = tuple(key[t[a]]), tuple(key[t[b]]); k = (min(p, q), max(p, q)); e[k] = e.get(k, 0) + 1
one = [k for k, c in e.items() if c == 1]; pts = np.array([[(a[0] + b[0]) / 200, (a[1] + b[1]) / 200] for a, b in one]); near = shapely.dwithin(LD['solid'].boundary, shapely.points(pts), .03) | (pts[:, 0] < X0 + .1) | (pts[:, 0] > X1 - .1) | (pts[:, 1] < Z0 + .1) | (pts[:, 1] > Z1 - .1); rep('지면 틈(건물·경계 밖의 홀로 남은 변)', int((~near).sum()), (~near).sum() == 0); print('틈 위치', pts[~near].round(1).tolist())
_p = V[TRI][:, :, :2]; _a = np.abs((_p[:, 1, 0] - _p[:, 0, 0]) * (_p[:, 2, 1] - _p[:, 0, 1]) - (_p[:, 1, 1] - _p[:, 0, 1]) * (_p[:, 2, 0] - _p[:, 0, 0])) / 2; e2 = {}
for t in TRI[_a > .02]:  # 넓이가 거의 없는 바늘꼴 면은 겹쳐 보이지 않는다
    for a, b in ((0, 1), (1, 2), (2, 0)): p, q = tuple(key[t[a]]), tuple(key[t[b]]); k = (min(p, q), max(p, q)); e2[k] = e2.get(k, 0) + 1
multi = sum(c > 2 for c in e2.values()); rep('면 겹침(한 변에 세 면 이상)', str(multi) + str([k for k, c in e.items() if c > 2][:3]), multi == 0)
hidden = TC != code['wall']; steep = P[np.isin(TC, ROAD)]; n = np.cross(steep[:, 1] - steep[:, 0], steep[:, 2] - steep[:, 0]); a = np.linalg.norm(n, axis=1); s = np.hypot(n[:, 0], n[:, 1]) / np.maximum(np.abs(n[:, 2]), 1e-9); s = s[a > .1]; rep('길 면 기울기 99.9%/최대', f'{np.percentile(s, 99.9):.2f} / {s.max():.2f}', np.percentile(s, 99.9) < .6)
# 3. 도로와 건물 겹침
B = unary_union([b['poly'] for b in net['buildings'] if not b['parent']]); pas = unary_union([LineString(p[2]).buffer(p[3] / 2 + .5, cap_style='square') for p in LD['passages']]); ov = LD['layers']['road'].intersection(B).difference(pas).area; rep('통과로가 아닌 도로·건물 겹침(m²)', round(ov, 2), ov < 1); ov = unary_union([LD['layers'][k] for k in ('stair', 'side', 'ped', 'foot')]).intersection(B).difference(pas).area; rep('통과로가 아닌 보행로·건물 겹침(m²)', round(ov, 2), ov < 1)
# 4. 도로망 연결
g = nx.Graph()
for w in net['ways']: nx.add_path(g, w['s'])
P_ = net['pts']; surf = unary_union([LD['layers'][k] for k in ('road', 'stair', 'side', 'ped', 'foot', 'paved', 'park', 'lot')]).buffer(.05); surf = max(surf.geoms, key=lambda q: q.area); yard = []; comp = sorted(nx.connected_components(g), key=len, reverse=True); main = comp[0]; camp = LD['camp']; iso = []; cut = []
for w in net['ways']:
    L = LineString(w['c'])
    if w['id'] not in BUILT and w['s'][0] not in main and L.length > 1 and camp.contains(L.centroid): (yard if surf.intersection(L).length > .8 * L.length else iso).append((w['id'], w['type'], [round(v) for v in w['c'][0]], round(L.length)))
rep('캠퍼스 안에서 본 도로망과 끊긴 길', f'{len(iso)} {iso[:12]}', not iso); print('참고 길 선은 끊겼지만 포장 마당으로 이어진 길:', yard)
car = nx.Graph(); 
for w in net['ways']:
    if not w['walk']: nx.add_path(car, w['s'])
cc = sorted(nx.connected_components(car), key=len, reverse=True); sm = [(round(float(P_[next(iter(c)), 0])), round(float(P_[next(iter(c)), 1])), len(c)) for c in cc[1:] if camp.contains(Point(P_[next(iter(c))]))]; print('참고 차도망에서 따로 떨어진 조각:', len(sm), sm)
# 5. 길을 따라 걸을 때의 단차(메시에서 직접)
g_ = {}; exec(open(os.path.dirname(os.path.abspath(__file__)) + '/observed_surface.py').read()); tz_ = unary_union([Polygon(p).buffer(.6) for p, *_ in TIERS]); shapely.prepare(tz_)  # 앉는 단은 뺀다
bad = []; worst = 0; tot = 0; SO = LD['solid']; shapely.prepare(SO)
for w in net['ways']:
    if w['bridge'] or w['t'].get('tunnel') == 'yes': continue
    L = LineString(w['c']); q = np.array([L.interpolate(s).coords[0] for s in np.arange(0, L.length, .5)]); q = q[(q[:, 0] > X0 + 1) & (q[:, 0] < X1 - 1) & (q[:, 1] > Z0 + 1) & (q[:, 1] < Z1 - 1)] if len(q) else q
    if len(q) < 2: continue
    h = height(q); dd = np.abs(np.diff(h)); dd[np.hypot(*np.diff(q, axis=0).T) > .8] = 0; tot += len(dd); lim = .75 if w['type'] == 'steps' else .55 if w['type'] in ('path', 'track') else .32
    dd = np.where((shapely.contains_xy(LD['layers']['stair'], *q[:-1].T) | shapely.contains_xy(LD['layers']['stair'], *q[1:].T)) & (-71000 < w['id'] < -70000), 0, dd)  # 자동으로 이은 선이 계단 모서리를 스치는 곳
    for k in np.flatnonzero((dd > lim) & ~shapely.contains_xy(tz_, *q[:-1].T)): bad.append((round(float(dd[k]), 2), w['type'], w['id'], [round(float(v)) for v in q[k]]))
    if np.isnan(h).any():
        nn = q[np.isnan(h)]; k = nn[~shapely.contains_xy(SO, nn[:, 0], nn[:, 1])]
        if len(k): bad.append(('구멍', w['type'], w['id'], [round(float(v)) for v in k[0]], len(k)))
bad.sort(key=lambda b: -b[0] if b[0] != '구멍' else -99); rep('길 위 급한 단차(0.5m 사이 32cm, 산길 55cm, 계단 75cm 초과) 지점', f'{len(bad)} / {tot}', len(bad) == 0); print(*bad[:25], sep='\n')
# 6. 건물 밑 통로: 머리 높이와 막힘(모형 삼각형에 광선을 쏜다)
raw = open(W + 'out/raw.bin', 'rb').read(); T = []; bad = []; nid = lambda i: i.replace('way-', '').replace('relation-', 'r'); low_ = 99
for m in H['models']: a = np.frombuffer(raw, '<u2', m['n'] * 6, m['at']).reshape(-1, 6)[:, :3] * m['s'] + m['o']; T.append((a * ([-1, 1, -1] if m.get('ry') else [1, 1, 1]) + [m['x'], m['y'], m['z']]).reshape(-1, 3, 3))
def hits(t, o, d): e1, e2 = t[:, 1] - t[:, 0], t[:, 2] - t[:, 0]; h = np.cross(d, e2); a = (e1 * h).sum(1); ok = abs(a) > 1e-9; f = 1 / np.where(ok, a, 1); s = o - t[:, 0]; u = f * (s * h).sum(1); q = np.cross(s, e1); v = f * (q @ d); r = f * (e2 * q).sum(1); return np.sort(r[ok & (u >= 0) & (v >= 0) & (u + v <= 1) & (r > 0)])
for p in H['passages']:
    if p['way'] in CUT: continue  # 앱이 도려내 그리는 통로는 walkcheck가 본다
    L = np.array(p['line']); ss = np.r_[0, np.cumsum(np.hypot(*np.diff(L, axis=0).T))]; pt = lambda s: np.array([np.interp(s, ss, L[:, 0]), np.interp(s, ss, L[:, 1])]); lo, hi = L.min(0) - 2, L.max(0) + 2; tr = np.concatenate([t[(t.min(1)[:, 0] < hi[0]) & (t.max(1)[:, 0] > lo[0]) & (t.min(1)[:, 2] < hi[1]) & (t.max(1)[:, 2] > lo[1])] for t in T]); q = np.array([pt(s) for s in np.arange(0, ss[-1] + .01, 1.)]); y = height(q); blk = 0; head_ = 99.
    for k, (a, h) in enumerate(zip(q, y)):
        if np.isnan(h): continue
        c = hits(tr, np.array([a[0], h + .3, a[1]]), np.array([0, 1., 0])); head_ = min(head_, c[0] + .3 if len(c) else 99)
        if k + 1 < len(q) and not np.isnan(y[k + 1]): r = hits(tr, np.array([a[0], h + 1.3, a[1]]), np.array([q[k + 1][0] - a[0], y[k + 1] - h, q[k + 1][1] - a[1]])); blk += len(r) > 0 and r[0] <= 1
    low_ = min(low_, head_)
    if head_ < 2.1 or blk: bad.append((p['way'], p['id'], round(float(head_), 1), int(blk)))
rep('건물 밑 통로가 막히거나 머리 높이 2.1m 미만', f"{len(bad)} / {len(H['passages'])} (최소 {low_:.1f}m) {bad}", not bad)
up = sorted(bury, reverse=True); print('둘레 지면 중앙값이 출입구보다 3m 넘게 높은 건물(1층 묻힘 후보):', len([b for b in up if b[0] > 3]), [(round(b[0], 1), b[1], b[2]) for b in up if b[0] > 3][:20]); dn = sorted(bury); print('3m 넘게 낮은 건물(기단 노출 후보):', len([b for b in dn if b[0] < -3]), [(round(b[0], 1), b[1], b[2]) for b in dn if b[0] < -3][:20])
# 6. 계단: 평지에 놓인 단, 찻길 위 계단, 끊긴 끝, 길보다 넓은 폭, 문 앞 난간. OK_는 사진이나 도면으로 확인한 예외
OK_ = {'납작': {167984623, 456487340, 'TERR'}, '끝': {482456410}}; ST_ = pickle.load(open(W + 'stairs.pkl', 'rb')); LY_ = LD['layers']; wy = net['ways']; ln_ = [LineString(wy[s_['wi']]['c']) for s_ in ST_]; er = {k: [] for k in ('납작', '찻길', '끝', '폭')}
soft = shapely.STRtree([g for k in ('road', 'side', 'ped', 'foot', 'paved', 'park', 'lot', 'trail', 'site', 'court', 'sandcourt', 'sand', 'lawn') if k in LY_ for g in getattr(LY_[k], 'geoms', [LY_[k]]) if not g.is_empty]); hard = unary_union([LY_['road'], LY_['lot']]); shapely.prepare(hard); fl_ = shapely.STRtree([Polygon(p) for _, p, _ in FLAT] + [Polygon(p) for p, _ in TIMBER] + [Polygon(q['p']) for q in PODIUM] + [Polygon(p) for p, _, c in TIER19 if c == 'ped']); Ltr = shapely.STRtree(ln_); terr = Polygon([TERR(-24, -4), TERR(10, -4), TERR(10, 38), TERR(-24, 38)])
for i, s_ in enumerate(ST_):
    w = wy[s_['wi']]; L = ln_[i]; run = s_['s1'] - s_['s0']; rise = abs(s_['h'][-1] - s_['h'][0]); a, b = L.interpolate(s_['s0']), L.interpolate(s_['s1'])
    if not (X0 < a.x < X1 and Z0 < a.y < Z1) or w['t'].get('tunnel') == 'yes': continue
    at_ = (w['id'], round(a.x), round(a.y)); intr = terr.contains(a) or terr.contains(b)
    if rise < .085 * run and s_['k'] > 1 and w['id'] not in OK_['납작'] and not intr: er['납작'].append(at_)
    if run > 6 and (v := shapely.ops.substring(L, s_['s0'] + 2.6, s_['s1'] - 2.6).buffer(w['w'] / 2 - .2, cap_style='flat').intersection(hard).area) > 1: er['찻길'].append((*at_, round(v, 1)))
    for p in (a, b):
        if min(p.distance(soft.geometries[soft.nearest(p)]), p.distance(fl_.geometries[fl_.nearest(p)]), min([ln_[j].distance(p) for j in Ltr.query(p.buffer(2)) if ST_[j]['wi'] != s_['wi']] or [9])) > .8 and shapely.distance(LD['solid'], p) > 1.2 and not (0 < (u_ := L.project(p) + (.6 if p is b else -.6)) < L.length and LY_['stair'].contains(L.interpolate(u_))) and not intr and w['id'] not in OK_['끝'] and not any(j != i and ST_[j]['wi'] == s_['wi'] and ln_[j].distance(p) < .1 and (abs(ST_[j]['s0'] - L.project(p)) < 3 or abs(ST_[j]['s1'] - L.project(p)) < 3) for j in range(len(ST_))): er['끝'].append((w['id'], round(p.x), round(p.y)))
    nb = [x['w'] for x in wy if x['walk'] and x['type'] in ('footway', 'pedestrian') and set(x['nodes']) & {w['nodes'][0], w['nodes'][-1]}] if w['id'] > 0 and w['w'] < 4 else []
    if nb and w['w'] > max(nb) + .3 and w['id'] not in WIDTH: er['폭'].append((*at_, w['w'], max(nb)))
for k, v in er.items(): rep('계단 ' + k, f'{len(v)} {v[:8]}', not v)
RL = shapely.STRtree([LineString(r) for r in pickle.load(open(W + 'rails.pkl', 'rb'))]); drs = [(m['id'], Point(m['origin']['x'] + d['x'], m['origin']['z'] + d['z'])) for m in json.load(open(OUT + 'buildings/manifest.json')) for d in (m.get('doors') or [m.get('entrance')])[:1] if d]; rd = [(i, round(p.x), round(p.y)) for i, p in drs if len(RL.query(p, predicate='dwithin', distance=2.0))]; rep('문 앞 2m 안의 난간', f'{len(rd)} {rd[:8]}', not rd)
print('실패 항목', fail); sys.exit(fail > 0)
