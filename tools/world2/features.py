"""지면 메시에 얹는 것: 노면 표시, 난간, 구름다리, 가로등, 나무, 원경 지형. raw 폴더로 내보낸다."""
from common import *
import pickle, shapely, time, collections
from shapely.geometry import LineString, Polygon, Point, box
from shapely.ops import unary_union, linemerge
from shapely import STRtree
from scipy.ndimage import map_coordinates, gaussian_filter
from rasterio.features import rasterize
from rasterio.transform import Affine
T0 = time.time(); log = lambda *a: print(f'[{time.time() - T0:5.1f}s]', *a, flush=True)
net = pickle.load(open(W + 'net.pkl', 'rb')); ways = net['ways']; BLD = net['buildings']; TOP = [b for b in BLD if not b['parent']]
LD = pickle.load(open(W + 'layers.pkl', 'rb')); LY = LD['layers']; code = pickle.load(open(W + 'code.pkl', 'rb')); M = np.load(W + 'mesh.npz'); V, TRI, TC, VQ, FC = M['V'], M['tri'], M['tcls'], M['VQ'], M['fcls']
G = np.load(W + 'ground.npz')['G']; GS = 1.25; dem = np.load(W + 'dem.npz'); H0 = dem['H']
exec(open(os.path.dirname(os.path.abspath(__file__)) + '/observed.py').read().replace('WIDTH.update({', 'WIDTH = dict({'))
def gf(x, z): r = map_coordinates(G, [(np.atleast_1d(z).astype(float) - Z0) / GS, (np.atleast_1d(x).astype(float) - X0) / GS], order=1, mode='nearest'); return r if np.ndim(x) else float(r[0])
b0 = lambda x, z: map_coordinates(H0, [(np.asarray(z, float) - float(dem['z0'])) / 2.5, (np.asarray(x, float) - float(dem['x0'])) / 2.5], order=1, mode='nearest')
for n in ['white', 'yellow', 'metal', 'dark', 'deck', 'wood_deck', 'lamp', 'far', 'fartown', 'green', 'redpave', 'guard']: code.setdefault(n, len(code))
P3, C3, N3 = [], [], []   # 삼각형 묶음: 꼭짓점, 재질, 법선(없으면 면에서)
def tri3(a, c, n=None):
    a = np.asarray(a, float).reshape(-1, 3, 3); P3.append(a); C3.append(np.full(len(a), c)); nn = np.cross(a[:, 1] - a[:, 0], a[:, 2] - a[:, 0]); nn /= np.maximum(np.linalg.norm(nn, axis=1), 1e-12)[:, None]; N3.append(np.repeat(nn[:, None], 3, 1) if n is None else np.asarray(n, float).reshape(-1, 3, 3))
def quad(a, b, c_, d, c): tri3([a, b, c_, a, c_, d], c)
def beam(a, b, w, h, c, up=(0, 1, 0)):
    a, b = np.array(a, float), np.array(b, float); t = b - a; l = np.linalg.norm(t)
    if l < 1e-4: return
    t /= l; u = np.array(up, float); s = np.cross(t, u); k = np.linalg.norm(s)
    if k < 1e-3: s = np.array([1., 0, 0]); k = 1
    s = s / k * w / 2; v = np.cross(s, t); v = v / np.linalg.norm(v) * h / 2
    q = [a - s - v, a + s - v, a + s + v, a - s + v, b - s - v, b + s - v, b + s + v, b - s + v]
    for i, j, m, n in ((0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7), (3, 2, 1, 0), (4, 5, 6, 7)): quad(q[i], q[j], q[m], q[n], c)
def tube(a, b, r0, r1, c, n=6):
    a, b = np.array(a, float), np.array(b, float); t = (b - a) / np.linalg.norm(b - a); u = np.cross(t, [0, 0, 1.] if abs(t[2]) < .9 else [1., 0, 0]); u /= np.linalg.norm(u); v = np.cross(t, u); an = np.arange(n + 1) / n * 2 * np.pi; d = np.cos(an)[:, None] * u + np.sin(an)[:, None] * v
    for i in range(n): tri3([a + d[i] * r0, a + d[i + 1] * r0, b + d[i + 1] * r1, a + d[i] * r0, b + d[i + 1] * r1, b + d[i] * r1], c, [d[i], d[i + 1], d[i + 1], d[i], d[i + 1], d[i]])
# ---- 노면 표시: 도로 삼각형에 겹쳐 잘라 정확히 붙인다 ----
rt = np.flatnonzero(TC == code['road']); RP = V[TRI[rt]]; RT = shapely.polygons(RP[:, :, [0, 2]]) if V.shape[1] == 3 and False else shapely.polygons(np.stack([RP[:, :, 0], RP[:, :, 1]], -1)); rtree = STRtree(RT)
road = LY['road']; DEC = []
pt_ = np.flatnonzero(np.isin(TC, [code['ped'], code['paved']])); PP = V[TRI[pt_]]; ptree = STRtree(shapely.polygons(PP[:, :, :2])); PT_ = shapely.polygons(PP[:, :, :2])
def paint(gs, c, rtree=rtree, RT=RT, RP=RP, up=.006):
    gs = [q for g in gs for q in (getattr(g, 'geoms', [g])) if q.geom_type == 'Polygon' and q.area > .01]
    if not gs: return
    gs = np.array(gs, dtype=object); i, j = rtree.query(gs, predicate='intersects'); I = shapely.intersection(gs[i], RT[j])
    for g, k in zip(I, j):
        if g.geom_type != 'Polygon' or g.area < 1e-4: continue
        p = np.array(g.exterior.coords)[:-1]; a, b, c_ = RP[k]; d = (b[1] - c_[1]) * (a[0] - c_[0]) + (c_[0] - b[0]) * (a[1] - c_[1])
        if abs(d) < 1e-9: continue
        u = ((b[1] - c_[1]) * (p[:, 0] - c_[0]) + (c_[0] - b[0]) * (p[:, 1] - c_[1])) / d; v = ((c_[1] - a[1]) * (p[:, 0] - c_[0]) + (a[0] - c_[0]) * (p[:, 1] - c_[1])) / d; y = u * a[2] + v * b[2] + (1 - u - v) * c_[2] + up
        q = np.c_[p[:, 0], y, p[:, 1]]; n = np.cross(q[1] - q[0], q[2] - q[0])
        if n[1] < 0: q = q[::-1]
        DEC.append((np.stack([np.repeat(q[:1], len(q) - 2, 0), q[1:-1], q[2:]], 1), c))
deg = collections.defaultdict(set); cars = [w for w in ways if not w['walk'] and not w['bridge'] and w['t'].get('tunnel') != 'yes']
for w in cars:
    for n in w['nodes']: deg[n].add(w['id'])
def ln(t):
    try: return int(t.get('lanes', 0))
    except ValueError: return 0
crossings = []
for w in ways:
    if w['t'].get('footway') == 'crossing':
        g = LineString(w['c']).intersection(road)
        crossings += [q for q in getattr(g, 'geoms', [g]) if q.geom_type == 'LineString' and q.length > 3.2]
have = unary_union([g.buffer(5) for g in crossings]) if crossings else Polygon()
carL = [LineString(w['c']) for w in cars]; ct = STRtree(carL)
for e in osm():  # 점으로만 찍힌 횡단보도
    if e['type'] == 'node' and e.get('tags', {}).get('highway') == 'crossing' and X0 < e['p'][0][0] < X1 and Z0 < e['p'][0][1] < Z1:
        p = Point(e['p'][0]); 
        if have.contains(p): continue
        k = ct.nearest(p); L = carL[k]
        if L.distance(p) > 3 or L.length < 6: continue
        s = L.project(p); a, b = L.interpolate(max(0, s - 2)), L.interpolate(min(L.length, s + 2)); d = np.array([b.x - a.x, b.y - a.y]); d /= np.hypot(*d); r = cars[k]['w'] / 2 + 2; g = LineString([(p.x - d[1] * r, p.y + d[0] * r), (p.x + d[1] * r, p.y - d[0] * r)]).intersection(road)
        crossings += [q for q in getattr(g, 'geoms', [g]) if q.geom_type == 'LineString' and q.length > 3 and q.distance(p) < 1]
bars = []; stop = []
for g in crossings:
    a, b = np.array(g.coords[0]), np.array(g.coords[-1]); L = np.hypot(*(b - a)); d = (b - a) / L; p = Point(*(a + b) / 2); k = ct.nearest(p); s = carL[k].project(p); u, v = carL[k].interpolate(max(0, s - 1)), carL[k].interpolate(s + 1); t = np.array([v.x - u.x, v.y - u.y]); t = t / (np.hypot(*t) + 1e-9)
    if abs(t @ d) > .75: t = np.array([-d[1], d[0]])
    n = int((L - .5) / .9); o = (L - n * .9 + .45) / 2
    for i in range(n):
        c0 = a + d * (o + i * .9); q = [c0 - t * 1.7, c0 + d * .45 - t * 1.7, c0 + d * .45 + t * 1.7, c0 + t * 1.7]; bars.append(Polygon(q))
    stop.append((a, b, t, d, L))
paint(bars, code['white']); XA = unary_union([LineString(g.coords).buffer(3.4, cap_style='flat') for g in crossings]) if crossings else Polygon()
lines = {'yellow': [], 'white': []}
for wi, w in enumerate(cars):
    n = ln(w['t']); big = w['type'] in ('secondary', 'primary', 'tertiary', 'trunk'); one = w['t'].get('oneway') == 'yes'
    if n < 2 and not big and w['id'] not in LINED: continue
    L = LineString(w['c'])
    if L.length < 5: continue
    cut = [XA]
    for q in (w['nodes'][0], w['nodes'][-1], *w['nodes'][1:-1]):  # 갈림목에서는 선을 비운다
        o = [v for v in cars if v['id'] in deg[q] and v['id'] != w['id'] and q in v['nodes'][1:-1] or (v['id'] in deg[q] and v['id'] != w['id'] and len(deg[q]) > 2)]
        if o: p = net['pts'][w['s'][0]] if q == w['nodes'][0] else net['pts'][w['s'][-1]] if q == w['nodes'][-1] else w['p'][w['nodes'].index(q)]; cut.append(Point(p).buffer(max(v['w'] for v in o) / 2 + 2.2))
        if q in w['nodes'][1:-1] and any(v['id'] != w['id'] and v['id'] in deg[q] for v in cars): v_ = max(v['w'] for v in cars if v['id'] in deg[q] and v['id'] != w['id']); cut.append(Point(w['p'][w['nodes'].index(q)]).buffer(v_ / 2 + 2.2))
    cut = unary_union(cut); n = max(n, 2 if not one else 1)
    off = lambda o: L.offset_curve(o) if abs(o) > .01 else L
    def dash(g, on, gap):
        out = []
        for q in getattr(g, 'geoms', [g]):
            s = 0
            while s < q.length: out.append(shapely.ops.substring(q, s, min(q.length, s + on))); s += on + gap
        return out
    if not one:
        for o in (-.13, .13): lines['yellow'].append(off(o).difference(cut).buffer(.06, cap_style='flat'))
    lw = (w['w'] - .7) / n
    for i in range(1, n):
        if not one and i == n / 2: continue
        lines['white'] += [q.buffer(.06, cap_style='flat') for q in dash(off(-w['w'] / 2 + .35 + i * lw).difference(cut), 3, 4) if q.length > .5]
    ex = road.boundary
    for s in (-1, 1): lines['yellow' if not big else 'white'].append(off(s * (w['w'] / 2 - .32)).difference(cut).buffer(.055, cap_style='flat'))
inner = road.buffer(-.2)
for k, g in lines.items(): paint([q.intersection(inner) for q in g if not q.is_empty], code[k])
sl = []
for a, b, t, d, L in stop:
    for sg in (-1, 1):
        lo, hi = (0.4, .5) if sg * (t[0] * d[1] - t[1] * d[0]) > 0 else (.5, .6); m = a + d * L * (.52 if sg * (t[0] * d[1] - t[1] * d[0]) < 0 else .04); e = a + d * L * (.96 if sg * (t[0] * d[1] - t[1] * d[0]) < 0 else .48); o = t * sg * 3.6
        if L > 6: sl.append(Polygon([m + o, e + o, e + o + t * sg * .35, m + o + t * sg * .35]))
paint(sl, code['white'])
# 정문 광장: 문양, V자 연못, 북쪽 소나무 화단, 숲 쪽 낮은 담(사진을 보고 정한 추정 치수)
on = lambda gs, c, u=.006: paint(gs, code[c], ptree, PT_, PP, u); gx0, gz0 = -318.5, -706.5; disc = lambda r: Point(gx0 + 1, gz0 + 15).buffer(r, 32)
on([disc(5.6).difference(disc(5.1)), disc(4.3).difference(disc(4.05)), disc(3.4).difference(unary_union([box(gx0 - 1.5 + i * 1.8, gz0 + 12.4 + j * 1.8, gx0 - .1 + i * 1.8, gz0 + 13.8 + j * 1.8) for i in range(3) for j in range(3)]))], 'dark')
for a_ in range(0, 360, 20): q_ = math.radians(a_); on([LineString([(gx0 + 1 + math.cos(q_) * 4.4, gz0 + 15 + math.sin(q_) * 4.4), (gx0 + 1 + math.cos(q_ + .12) * 5.0, gz0 + 15 + math.sin(q_ + .12) * 5.0)]).buffer(.13)], 'dark')
vv = Polygon([(gx0 - 3.6, gz0 + 23), (gx0 + 6.4, gz0 + 23), (gx0 + 5.2, gz0 + 42), (gx0 + 3.6, gz0 + 42)]); on([vv.buffer(.35, join_style='mitre').difference(vv)], 'dark'); on([vv], 'water'); on([box(-329.5, -750, -322.5, -743).difference(box(-329, -749.5, -323, -743.5))], 'dark'); on([box(-329, -749.5, -323, -743.5)], 'grass')
log('decals', len(DEC), 'crossings', len(crossings))
# ---- 계단 난간, 옹벽 위 난간 ----
def railing(p, y, h=1.0, c='metal', gap=1.8, bars=1):
    p = np.asarray(p, float); y = np.asarray(y, float); s = np.r_[0, np.cumsum(np.hypot(*np.diff(p, axis=0).T))]
    if s[-1] < .6: return
    k = max(1, int(round(s[-1] / gap))); t = np.linspace(0, s[-1], k + 1); q = np.c_[np.interp(t, s, p[:, 0]), np.interp(t, s, y), np.interp(t, s, p[:, 1])]; cc = code[c]
    for a in q: beam(a - [0, .12, 0], a + [0, h, 0], .045, .045, cc, (1, 0, 0))
    for a, b in zip(q, q[1:]):
        beam(a + [0, h, 0], b + [0, h, 0], .06, .045, cc)
        for i in range(1, bars + 1): beam(a + [0, h * i / (bars + 1), 0], b + [0, h * i / (bars + 1), 0], .025, .025, cc)
solidp = LD['solid']; shapely.prepare(solidp); nst = 0
for w in ways:
    if w['type'] != 'steps' or w['bridge'] or w['t'].get('tunnel') == 'yes': continue
    L = LineString(w['c']); rise = abs(w['h'][-1] - w['h'][0])
    if L.length < 2 or rise < .9 or not (X0 < w['c'][0][0] < X1 and Z0 < w['c'][0][1] < Z1): continue
    ss = np.r_[0, np.cumsum([math.dist(a, b) for a, b in zip(w['c'], w['c'][1:])])]
    for o in ((-1, 1) if w['w'] < 6 else (-1, 0, 1)):
        g = L.offset_curve(o * (w['w'] / 2 - .12)) if o else L; g = g.difference(unary_union([solidp, road]))
        for q in getattr(g, 'geoms', [g]):
            if q.geom_type != 'LineString' or q.length < 1.2: continue
            t = np.arange(0, q.length, 1.5).tolist() + [q.length]; pp = [q.interpolate(a) for a in t]; railing([(a.x, a.y) for a in pp], [np.interp(L.project(a), ss, w['h']) + .08 for a in pp], .92); nst += 1
up = [code[k] for k in ('side', 'foot', 'ped', 'paved', 'road', 'park', 'court', 'sandcourt')]; nr = 0; VN = []
for a1, b1, a2, b2, d, f1, f2 in VQ:
    a1, b1, a2, b2, f1, f2 = map(int, (a1, b1, a2, b2, f1, f2)); hi, lo, fh = (f1, f2, f1) if V[a1, 2] + V[b1, 2] > V[a2, 2] + V[b2, 2] else (f2, f1, f2); A, B = ((a1, b1) if hi == f1 else (a2, b2)); 
    if d > .9 and FC[hi] in up and math.dist(V[A, :2], V[B, :2]) > .3 and FC[lo] != code['stair']: railing(V[[A, B], :2], V[[A, B], 2], 1.05, 'metal', 2.0, 2); nr += 1
for L in LD['walls']:  # 땅과 땅 사이 옹벽: 윗단이 길 가까이면 난간
    t = np.arange(0, L.length, 2.).tolist() + [L.length]; run = []; Lb = L.buffer(.01)
    for s in t:
        p = L.interpolate(s); q = L.interpolate(min(L.length, s + .3)) if s < L.length - .3 else L.interpolate(s - .3); d = np.array([q.x - p.x, q.y - p.y]); d /= np.hypot(*d) + 1e-9; n = np.array([-d[1], d[0]]); a, b = gf(p.x + n[0] * 1.9, p.y + n[1] * 1.9), gf(p.x - n[0] * 1.9, p.y - n[1] * 1.9)
        if abs(a - b) > 1.2: sg = 1 if a > b else -1; run.append((p.x + sg * n[0] * .32, p.y + sg * n[1] * .32, max(a, b)))
        else:
            if len(run) > 1: railing([r[:2] for r in run], [r[2] for r in run], 1.05, 'metal', 2, 2); nr += 1
            run = []
    if len(run) > 1: railing([r[:2] for r in run], [r[2] for r in run], 1.05, 'metal', 2, 2); nr += 1
wp = [(-299.4, -737), (-297.6, -715), (-295.2, -690), (-293.2, -662)]
for a, b in zip(wp, wp[1:]):
    k = 6
    for i in range(k): p_, q_ = [np.array(a) + (np.array(b) - np.array(a)) * t for t in (i / k, (i + 1) / k)]; beam((p_[0], gf(*p_) + .45, p_[1]), (q_[0], gf(*q_) + .45, q_[1]), .55, 1.9, code['deck'])
log('stair rails', nst, 'edge rails', nr)
# ---- 구름다리 ----
BR = []
for w in ways:
    if not w['bridge'] or w['id'] in BUILT or not (X0 < w['c'][0][0] < X1 and Z0 < w['c'][0][1] < Z1): continue
    p, h = np.array(w['c']), np.array(w['h']); wood = w['t'].get('bridge') == 'boardwalk' or w['type'] == 'path'; r = w['w'] / 2; c = code['wood_deck' if wood else 'deck']; th = .22 if wood else .55
    t = np.gradient(p, axis=0); t /= np.hypot(*t.T)[:, None] + 1e-9; n = np.c_[-t[:, 1], t[:, 0]]; L, R = p - n * r, p + n * r; y = h + .03
    for i in range(len(p) - 1):
        q = lambda s, k, dy: (s[k][0], y[k] + dy, s[k][1])
        quad(q(R, i, 0), q(R, i + 1, 0), q(L, i + 1, 0), q(L, i, 0), code['road'] if not w['walk'] else c); quad(q(L, i, -th), q(L, i + 1, -th), q(R, i + 1, -th), q(R, i, -th), c); quad(q(L, i, 0), q(L, i + 1, 0), q(L, i + 1, -th), q(L, i, -th), c); quad(q(R, i, -th), q(R, i + 1, -th), q(R, i + 1, 0), q(R, i, 0), c)
    for s in (L, R): railing(s, y, 1.1, 'metal' if not wood else 'wood_deck', 1.8, 3)
    LL = LineString(p)
    if LL.length > 16:
        for s in np.arange(9, LL.length - 7, 11):
            q = LL.interpolate(s); yy = np.interp(s, np.r_[0, np.cumsum(np.hypot(*np.diff(p, axis=0).T))], y); g = float(gf(q.x, q.y))
            if yy - g > 2.4 and not shapely.contains_xy(road.buffer(.6), q.x, q.y): tube((q.x, g - .5, q.y), (q.x, yy - th, q.y), .32, .32, code['deck'], 10)
    BR.append((w['id'], round(LL.length, 1), [round(float(a), 1) for a in (h[0], h[-1])], [round(float(a - b), 1) for a, b in zip(h, gf(p[:, 0], p[:, 1]))][:: max(1, len(p) // 4)]))
log('bridges', len(BR)); print(*BR, sep='\n')
# ---- 가로등 ----
rng = np.random.default_rng(7); man = json.load(open(OUT + 'buildings/manifest.json')); doors = unary_union([Point(m['origin']['x'] + m['entrance']['x'], m['origin']['z'] + m['entrance']['z']).buffer(7) for m in man]); occ = unary_union([doors, LY['road'], LY['stair'], LD['solid'].buffer(1.2), LY['water']]); shapely.prepare(occ); lamps = []
mainr = [w for w in cars if ln(w['t']) >= 2 or w['type'] in ('secondary', 'primary')]
for w in mainr + [w for w in ways if w['type'] in ('pedestrian',) and not w['bridge']]:
    L = LineString(w['c']); s = 12
    while s < L.length - 4:
        sd = 1 if int(s / 28) % 2 else -1; o = w['w'] / 2 + (.55 if not w['walk'] else -.2); a, b = L.interpolate(s), L.interpolate(s + .5); d = np.array([b.x - a.x, b.y - a.y]); d /= np.hypot(*d) + 1e-9; n = np.array([-d[1], d[0]]) * sd; p = np.array([a.x, a.y]) + n * o
        if X0 < p[0] < X1 and Z0 < p[1] < Z1 and not shapely.contains_xy(occ, *p) and all(math.dist(p, q) > 16 for q in lamps):
            lamps.append(tuple(p)); y = float(gf(*p)); walk = w['walk']; H = 4.2 if walk else 7.5; x, z = p
            tube((x, y - .3, z), (x, y + .5, z), .11, .1, code['dark'], 8); tube((x, y + .5, z), (x, y + H, z), .075, .05, code['dark'], 8)
            if walk: tube((x, y + H, z), (x, y + H + .1, z), .24, .26, code['dark'], 10); tube((x, y + H - .32, z), (x, y + H, z), .1, .2, code['lamp'], 10)
            else: e = p - n * 1.5; tube((x, y + H - .05, z), (e[0], y + H + .25, e[1]), .045, .035, code['dark'], 6); f_ = p - n * 2.1; beam((e[0], y + H + .26, e[1]), (f_[0], y + H + .3, f_[1]), .26, .09, code['dark']); beam((e[0], y + H + .205, e[1]), (f_[0], y + H + .245, f_[1]), .2, .03, code['lamp'])
        s += 28
log('lamps', len(lamps))
# ---- 나무 ----
vg = np.load(W + 'veg.npz'); nd, ch = vg['nd'], vg['ch']; sm = lambda a, x, z: map_coordinates(a, [(np.atleast_1d(z) - Z0) / 2 - .5, (np.atleast_1d(x) - X0) / 2 - .5], order=1, mode='nearest')
from pyproj import Transformer
s2 = np.load(W + 'raw/s2.npz'); w_ = lambda b: s2['20260131' + b].astype(float); ndw = (w_('nir') - w_('red')) / np.maximum(1, w_('nir') + w_('red')); tt = s2['t']; tf = Transformer.from_crs(4326, 32652, always_xy=True)
def winter(x, z): lo, la = lonlat(x, z); u, v = tf.transform(lo, la); return map_coordinates(ndw, [(v - tt[5]) / tt[4] - .5, (u - tt[2]) / tt[0] - .5], order=1, mode='nearest')
block = unary_union([LY[k] for k in ('road', 'stair', 'side', 'ped', 'foot', 'water', 'turf', 'court', 'sandcourt', 'tartan', 'sand', 'park')] + [LD['solid']]); hardb = unary_union([doors, block.buffer(.9), LY['paved'].buffer(.3), LY['trail'].buffer(.4), LD['solid'].buffer(3.4), unary_union(LD['walls']).buffer(.8)]); shapely.prepare(hardb)
step = 5.2; gx, gz = np.meshgrid(np.arange(X0, X1, step), np.arange(Z0, Z1, step)); x = (gx + rng.uniform(-.5, .5, gx.shape) * step * .95).ravel(); z = (gz + rng.uniform(-.5, .5, gx.shape) * step * .95).ravel()
c_, n_ = sm(ch, x, z), sm(nd, x, z); W1 = LY['wood']; shapely.prepare(W1); inw = shapely.contains_xy(W1, x, z); prob = np.where(inw, .93, np.where(n_ > .6, .75, np.where(n_ > .48, .62, np.where(n_ > .36, .42, np.where(n_ > .28, .2, 0))))); lawn = unary_union([Polygon(e['p']).buffer(0) for e in osm() if e['type'] == 'way' and len(e.get('p', [])) > 3 and (e['id'] in LAWN or e.get('tags', {}).get('landuse') in ('grass', 'meadow'))]); prob = np.where(inw, prob, prob * .72); prob = np.where(shapely.contains_xy(lawn.buffer(-2.5), x, z), .035, prob); ok = (rng.random(len(x)) < prob) & ~shapely.contains_xy(hardb, x, z); x, z, c_, inw = x[ok], z[ok], c_[ok], inw[ok]
hgt = np.where(inw, np.clip(c_ * .95 + 3.2, 6, 17), np.clip(c_ * .9 + 6, 6.5, 13)) * rng.uniform(.82, 1.18, len(x)); wv = winter(x, z); pine = rng.random(len(x)) < np.clip((wv - .30) / .25, .08, .92); sp_ = np.where(pine, 2, np.where(rng.random(len(x)) < .55, 0, 3)); T = [np.c_[x, z, hgt, sp_]]
# 가로수: 차도 바깥 2~3m, 8m 간격
st = []; 
for w in mainr:
    L = LineString(w['c']); gk = w['t'].get('lanes') in ('4', '2')
    for sd in (-1, 1):
        for s in np.arange(4, L.length, 8.0):
            a, b = L.interpolate(s), L.interpolate(min(L.length, s + .5)); d = np.array([b.x - a.x, b.y - a.y]); d /= np.hypot(*d) + 1e-9; p = np.array([a.x, a.y]) + np.array([-d[1], d[0]]) * sd * (w['w'] / 2 + .95)
            if X0 < p[0] < X1 and Z0 < p[1] < Z1 and not shapely.contains_xy(occ, *p) and sm(nd, *p) > .27: st.append((*p, rng.uniform(7, 10.5), 1 if (int(p[0] // 160) + int(p[1] // 200)) % 3 else 0))
from scipy.spatial import cKDTree
if st:
    st = np.array(st); keep = []; tr = cKDTree(st[:, :2]); dead = set(); XB = XA.buffer(2)
    for i in range(len(st)):
        if i in dead or XB.contains(Point(st[i, :2])): continue
        keep.append(i); dead.update(tr.query_ball_point(st[i, :2], 5.5))
    st = st[keep]; d, _ = cKDTree(st[:, :2]).query(T[0][:, :2]); T = [T[0][d > 4.5], st]
T = np.concatenate(T + [np.array([[-326., -746.5, 6.5, 2]])]); T = np.c_[T[:, 0], gf(T[:, 0], T[:, 1]) - .12, T[:, 1], T[:, 2], T[:, 3]]
# 관목: 길가와 건물 앞 화단
gx, gz = np.meshgrid(np.arange(X0, X1, 1.7), np.arange(Z0, Z1, 1.7)); x = (gx + rng.uniform(-.4, .4, gx.shape)).ravel(); z = (gz + rng.uniform(-.4, .4, gx.shape)).ravel(); nearc = unary_union([LY[k] for k in ('road', 'side', 'ped', 'foot', 'stair')]).buffer(2.4); nearb = LD['solid'].buffer(3.2); zone = unary_union([nearc, nearb]).difference(unary_union([block.buffer(.55), LY['paved'], LY['trail'].buffer(1), LD['solid'].buffer(.7), unary_union(LD['walls']).buffer(1.6)])); shapely.prepare(zone); SLP = np.hypot(*np.gradient(G, GS))
from scipy.ndimage import zoom
nn = gaussian_filter(rng.random((300, 180)), 1.0); nn = (nn - nn.mean()) / nn.std(); patch = map_coordinates(nn, [(z - Z0) / 9.4, (x - X0) / 8.6], order=1); ok = shapely.contains_xy(zone, x, z) & (patch > .15) & (sm(nd, x, z) > .24) & (map_coordinates(SLP, [(z - Z0) / GS, (x - X0) / GS], order=1) < .6); x, z = x[ok], z[ok]; SH = np.c_[x, gf(x, z) - .06, z, rng.uniform(.7, 1.35, len(x)), np.full(len(x), 4)]
log('trees', len(T), collections.Counter(T[:, 4]), 'shrubs', len(SH)); T = np.concatenate([T, SH])
# ---- 원경 지형 ----
from PIL import Image
import urllib.request
def terrarium(Z=12):
    f = W + 'raw/terr.npz'
    if os.path.exists(f): return np.load(f)['a'], np.load(f)['o']
    n = 2**Z; tx = lambda lon: (lon + 180) / 360 * n; ty = lambda lat: (1 - math.asinh(math.tan(math.radians(lat))) / math.pi) / 2 * n; a0, a1, b0_, b1 = int(tx(126.84)), int(tx(127.07)), int(ty(37.55)), int(ty(37.36)); R = []
    for j in range(b0_, b1 + 1): R.append(np.concatenate([np.array(Image.open(urllib.request.urlopen(f'https://s3.amazonaws.com/elevation-tiles-prod/terrarium/{Z}/{i}/{j}.png', timeout=30)).convert('RGB')).astype(float) for i in range(a0, a1 + 1)], 1))
    a = np.concatenate(R); a = a[..., 0] * 256 + a[..., 1] + a[..., 2] / 256 - 32768; o = np.array([a0, b0_, n]); np.savez(f, a=a, o=o); return a, o
ta, to = terrarium()
def far_h(x, z): lo, la = lonlat(x, z); u = ((lo + 180) / 360 * to[2] - to[0]) * 256; v = ((1 - np.arcsinh(np.tan(np.radians(la))) / math.pi) / 2 * to[2] - to[1]) * 256; return map_coordinates(ta, [v - .5, u - .5], order=1, mode='nearest')
ng = json.load(open(W + 'raw/ngii.json')); q = np.concatenate([np.c_[np.array(e['p'])[::4], np.full(len(e['p'][::4]), float(e['r']['HEIGHT']))] for e in ng['dem1L']]); from scipy.interpolate import LinearNDInterpolator
_, ui = np.unique((q[:, :2] / 12).astype(int), axis=0, return_index=True); q = q[ui]; NI = LinearNDInterpolator(q[:, :2], q[:, 2])
def ring(g0, g1, step, inner):
    xs, zs = np.arange(g0[0], g0[1] + 1, step), np.arange(g1[0], g1[1] + 1, step); X, Zz = np.meshgrid(xs, zs); return X, Zz
FAR = []
for (bx, st_, hole) in (((-1600, 1600, -1760, 2200), 20, (X0, X1, Z0, Z1)), ((-7200, 7200, -7200, 7200), 160, (-1600, 1600, -1760, 2240))):
    X, Zz = np.meshgrid(np.arange(bx[0], bx[1] + 1, st_), np.arange(bx[2], bx[3] + 1, st_)); F = far_h(X, Zz)
    if st_ == 20: a = NI(X, Zz); ed = np.minimum.reduce([X - bx[0], bx[1] - X, Zz - bx[2], bx[3] - Zz]) / 200; k = np.clip(ed, 0, 1); Y = np.where(np.isnan(a), F, a * k + F * (1 - k)); inside = (X > X0 - 1) & (X < X1 + 1) & (Zz > Z0 - 1) & (Zz < Z1 + 1); Y[inside] = b0(X[inside], Zz[inside]) ; deep = (X > X0 + 1) & (X < X1 - 1) & (Zz > Z0 + 1) & (Zz < Z1 - 1); Y[deep] -= 6
    else: Y = F; deep = (X > hole[0]) & (X < hole[1]) & (Zz > hole[2]) & (Zz < hole[3]); Y = np.where(deep, Y - 25, Y)
    lo, la = lonlat(X, Zz); u, v = tf.transform(lo, la); a2 = s2['20260531nir'].astype(float); r2 = s2['20260531red'].astype(float); N = (a2 - r2) / np.maximum(1, a2 + r2); r_, c2 = (v - tt[5]) / tt[4] - .5, (u - tt[2]) / tt[0] - .5; nv = map_coordinates(gaussian_filter(N, .7), [r_, c2], order=1, mode='constant', cval=-9); slope = np.hypot(*np.gradient(Y, st_)); nv = np.where(nv < -1, np.where(slope > .13, .7, .2), nv)
    H_, W_ = X.shape; idx = np.arange(H_ * W_).reshape(H_, W_); cxm = (X[:-1, :-1] + X[1:, 1:]) / 2; czm = (Zz[:-1, :-1] + Zz[1:, 1:]) / 2; keep = ~((cxm > hole[0] + st_) & (cxm < hole[1] - st_) & (czm > hole[2] + st_) & (czm < hole[3] - st_)); a, b, c__, d = idx[:-1, :-1][keep], idx[:-1, 1:][keep], idx[1:, 1:][keep], idx[1:, :-1][keep]; tr_ = np.r_[np.c_[a, d, c__], np.c_[a, c__, b]]; gy, gx_ = np.gradient(Y, st_); nm = np.dstack([-gx_, np.ones_like(Y), -gy]); nm /= np.linalg.norm(nm, axis=2)[..., None]
    FAR.append(dict(p=np.dstack([X, Y, Zz]).reshape(-1, 3), n=nm.reshape(-1, 3), t=tr_, veg=np.clip((nv - .3) / .3, 0, 1).ravel()))
    if st_ == 20:  # 산의 나무: 성기게 심되 크게
        x = rng.uniform(bx[0], bx[1], 52000); z = rng.uniform(bx[2], bx[3], 52000); out = ~((x > X0) & (x < X1) & (z > Z0) & (z < Z1)); x, z = x[out], z[out]; vv = map_coordinates(nv, [(z - bx[2]) / st_, (x - bx[0]) / st_], order=1); ok = vv > .55; x, z = x[ok], z[ok]; y = map_coordinates(Y, [(z - bx[2]) / st_, (x - bx[0]) / st_], order=1); wv = winter(x, z); pn = rng.random(len(x)) < np.clip((wv - .30) / .25, .08, .92); FT = np.c_[x, y - .3, z, rng.uniform(8.5, 13, len(x)), np.where(pn, 2, np.where(rng.random(len(x)) < .55, 0, 3))]
T = np.concatenate([T, FT]); log('far trees', len(FT))
# ---- 그늘(큰 규모 AO): 건물·나무 높이면에서 ----
nzz, nxx = G.shape; tfm = Affine(GS, 0, X0 - GS / 2, 0, GS, Z0 - GS / 2); ob = G.copy(); hmap = rasterize([(b['poly'], b['h']) for b in TOP], (nzz, nxx), transform=tfm, dtype='float32'); ob = np.where(hmap > 0, G + hmap, G); tm = map_coordinates(np.where(ch > 4, ch, 0) * .8, [np.arange(nzz)[:, None] * GS / 2 * np.ones((1, nxx)), np.arange(nxx)[None] * GS / 2 * np.ones((nzz, 1))], order=1, mode='nearest'); 
occm = np.zeros_like(G)
for r, wt in ((2.5, .3), (7, .4), (18, .35)): occm += wt * np.clip((gaussian_filter(ob, r / GS / 1.6) - G) / (r * .8), 0, 1)
AO = np.clip(1 - occm * .95 - np.clip(tm / 20, 0, .16), .25, 1)
def ao(x, z): return map_coordinates(AO, [(z - Z0) / GS, (x - X0) / GS], order=1, mode='nearest')
# ---- 지면 꼭짓점 ----
gy, gx_ = np.gradient(gaussian_filter(G, .6), GS)
def gn(x, z): a, b = map_coordinates(gx_, [(z - Z0) / GS, (x - X0) / GS], order=1, mode='nearest'), map_coordinates(gy, [(z - Z0) / GS, (x - X0) / GS], order=1, mode='nearest'); n = np.c_[-a, np.ones_like(a), -b]; return n / np.linalg.norm(n, axis=1)[:, None]
P = V[TRI][:, :, [0, 2, 1]]; fn = np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0]); l = np.linalg.norm(fn, axis=1); okt = l > 1e-6
vn = np.zeros((len(V), 3)); wall = TC == code['wall']
for k in range(3): np.add.at(vn, TRI[~wall][:, k], fn[~wall])
vn /= np.maximum(np.linalg.norm(vn, axis=1), 1e-9)[:, None]; N = vn[TRI]; N[wall] = (fn / np.maximum(l, 1e-9)[:, None])[wall][:, None]; m = TC == code['stair']; N[m] = [0, 1, 0]
tri3(P[okt], 0, N[okt]); C3[-1] = TC[okt]
q1, q2, qc = [], [], []
hs = {'kerb': 0, 'riser': 0, 'retain': 0}; RET = []
q3 = []
for (a1, b1, a2, b2, d, f1, f2), sd in zip(VQ, M['vside']):
    a1, b1, a2, b2, f1, f2 = map(int, (a1, b1, a2, b2, f1, f2)); sd = -sd
    if V[a1, 2] + V[b1, 2] < V[a2, 2] + V[b2, 2]: a1, b1, a2, b2, f1, f2 = a2, b2, a1, b1, f2, f1; sd = -sd
    q3.append(sd)
    # f2 가 낮은 쪽. 낮은 면에서 보이게 감는다. a→b 방향은 ku<kv 정렬이라 면의 위치로 판정
    A, B, C_, D_ = V[a1][[0, 2, 1]], V[b1][[0, 2, 1]], V[b2][[0, 2, 1]], V[a2][[0, 2, 1]]; cf = (FC[f1], FC[f2]); nm = 'riser' if code['stair'] in cf and d < .32 else 'kerb' if d < .3 else 'retain'; hs[nm] += 1; q1.append((A, B, C_, D_)); q2.append(f2); qc.append(code[nm])
    if nm == 'retain': RET.append((d, math.dist(A[[0, 2]], B[[0, 2]]), *A, FC[f1], FC[f2]))
first = {}; 
order = np.argsort(TC, kind='stable'); print(hs)
q1 = np.array(q1); n = np.cross(q1[:, 1] - q1[:, 0], [0, 1, 0]); n /= np.maximum(np.linalg.norm(n, axis=1), 1e-9)[:, None]; sg = np.array(q3); n *= sg[:, None]; Q = q1.copy(); Q[:, 2:, 1] -= .02
T1 = np.where((sg > 0)[:, None, None], Q[:, [0, 3, 2]], Q[:, [0, 2, 3]]); T2 = np.where((sg > 0)[:, None, None], Q[:, [0, 2, 1]], Q[:, [0, 1, 2]])
for t in (T1, T2):
    nn = np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0]); bad = (nn * n).sum(1) < 0; t[bad] = t[bad][:, [0, 2, 1]]; tri3(t, 0, np.repeat(n[:, None], 3, 1)); C3[-1] = np.array(qc)
print('retaining quads length', round(sum(r[1] for r in RET)), 'max h', max(r[0] for r in RET), 'worst', [(round(r[0], 1), round(r[2]), round(r[4]), r[5], r[6]) for r in sorted(RET, key=lambda r: -r[0])[:12]])
# ---- 내보내기 ----
P, C, N = np.concatenate(P3), np.concatenate(C3), np.concatenate(N3); R = W + 'out/'; os.makedirs(R, exist_ok=True)
def dump(name, P, C, N, tile):
    A = np.clip(ao(P[..., 0].ravel(), P[..., 2].ravel()), 0, 1).reshape(P.shape[:2]); cx = np.floor((P[..., 0].mean(1) - X0) / tile).astype(int); cz = np.floor((P[..., 2].mean(1) - Z0) / tile).astype(int); k = cz * 1000 + cx; o = np.argsort(k, kind='stable'); P, C, N, A, k = P[o], C[o], N[o], A[o], k[o]
    np.savez(R + name, P=P.reshape(-1, 3).astype('f4'), C=np.repeat(C, 3).astype('u1'), N=N.reshape(-1, 3).astype('f4'), A=A.ravel().astype('f4'), k=np.repeat(k, 3).astype('i4'))
dump('ground.npz', P, C, N, 140.0); D = np.concatenate([d[0] for d in DEC]); dn = np.cross(D[:, 1] - D[:, 0], D[:, 2] - D[:, 0]); dn /= np.maximum(np.linalg.norm(dn, axis=1), 1e-9)[:, None]; dump('paint.npz', D, np.concatenate([np.full(len(d[0]), d[1]) for d in DEC]), np.repeat(dn[:, None], 3, 1), 280.0)
np.savez(R + 'trees.npz', T=T.astype('f4')); np.savez(R + 'far.npz', **{f'{k}{i}': v for i, f_ in enumerate(FAR) for k, v in f_.items()}); pickle.dump(code, open(W + 'code.pkl', 'wb')); pickle.dump(lamps, open(W + 'lamps.pkl', 'wb'))
log('ground tris', len(P), 'paint tris', len(D), 'trees', len(T))
