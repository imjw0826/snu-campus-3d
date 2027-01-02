"""지면 메시에 얹는 것: 노면 표시, 난간, 구름다리, 가로등, 나무, 원경 지형. raw 폴더로 내보낸다."""
from common import *
import pickle, shapely, time, collections
from shapely.geometry import LineString, Polygon, Point, box
from shapely.ops import unary_union, linemerge
from shapely import STRtree
from scipy.spatial import ConvexHull
from scipy.ndimage import map_coordinates, gaussian_filter
from rasterio.features import rasterize
from rasterio.transform import Affine
T0 = time.time(); log = lambda *a: print(f'[{time.time() - T0:5.1f}s]', *a, flush=True)
net = pickle.load(open(W + 'net.pkl', 'rb')); ways = net['ways']; BLD = net['buildings']; TOP = [b for b in BLD if not b['parent']]
LD = pickle.load(open(W + 'layers.pkl', 'rb')); LY = LD['layers']; code = pickle.load(open(W + 'code.pkl', 'rb')); M = np.load(W + 'mesh.npz'); V, TRI, TC, VQ, FC = M['V'], M['tri'], M['tcls'], M['VQ'], M['fcls']
G = np.load(W + 'ground.npz')['G']; GS = 1.25; dem = np.load(W + 'dem.npz'); H0 = dem['H']
for f_ in ('observed.py', 'observed_surface.py'): exec(open(os.path.dirname(os.path.abspath(__file__)) + '/' + f_).read().replace('WIDTH.update({', 'WIDTH = dict({'))
TIERS += [(p, w_[4], 'retain') for p, w_ in zip(WELLP, WELL)] + [(p, y, 'timber') for p, y in TIMBER] + [(q['p'], q['y'], q['c']) for q in PODIUM] + [(p, y, 'grass') for p, y in PLANT] + [([(c[0] + r * math.cos(a), c[1] + r * math.sin(a)) for a in np.linspace(0, 2 * math.pi, 40)[:-1]], y, 'grass') for c, r, y in ROUND] + TIER19; POND += POND19; FLAT += [(f'pad{n}', p, y) for p, y, n in net['pads'] + net['aprons']]
def gf(x, z): r = map_coordinates(G, [(np.atleast_1d(z).astype(float) - Z0) / GS, (np.atleast_1d(x).astype(float) - X0) / GS], order=1, mode='nearest'); return r if np.ndim(x) else float(r[0])
b0 = lambda x, z: map_coordinates(H0, [(np.asarray(z, float) - float(dem['z0'])) / 2.5, (np.asarray(x, float) - float(dem['x0'])) / 2.5], order=1, mode='nearest')
for n in ['white', 'yellow', 'metal', 'dark', 'deck', 'wood_deck', 'lamp', 'far', 'fartown', 'green', 'redpave', 'guard', 'darkstone', 'rock', 'canopy', 'greystone', 'fin', 'glass', 'shutter', 'timber', 'carwhite', 'cardark', 'carblue', 'tyre', 'signblue', 'clear', 'granite', 'orange', 'guidepink', 'guideblue', 'bluestone', 'bluestone2', 'fall', 'corten', 'slate', 'mall', 'field', 'crop']: code.setdefault(n, len(code))
THINB = {code[k] for k in ('orange', 'yellow', 'metal', 'dark', 'lamp', 'green', 'fin', 'canopy', 'glass', 'shutter', 'wood_deck', 'tyre', 'guard', 'kerb', 'retain', 'wall', 'clear')}
P3, C3, N3 = [], [], []   # 삼각형 묶음: 꼭짓점, 재질, 법선(없으면 면에서)
def tri3(a, c, n=None):
    a = np.asarray(a, float).reshape(-1, 3, 3); P3.append(a); C3.append(np.full(len(a), c)); nn = np.cross(a[:, 1] - a[:, 0], a[:, 2] - a[:, 0]); nn /= np.maximum(np.linalg.norm(nn, axis=1), 1e-12)[:, None]; N3.append(np.repeat(nn[:, None], 3, 1) if n is None else np.asarray(n, float).reshape(-1, 3, 3))
def quad(a, b, c_, d, c): tri3([a, b, c_, a, c_, d], c)
BEAM = []  # 가는 막대는 양 끝과 굵기만 보내고 앱에서 펼친다
def beam(a, b, w, h, c, up=(0, 1, 0)):
    a, b = np.array(a, float), np.array(b, float); t = b - a; l = np.linalg.norm(t)
    if l < 1e-4: return
    ax = next((i for i, e in enumerate(((0, 1, 0), (1, 0, 0), (0, 0, 1))) if tuple(up) == e), None)
    if ax is not None and c in THINB and max(w, h) < 3.9 and l < 100: BEAM.append((*a, *b, w, h, c, ax)); return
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
pt_ = np.flatnonzero(np.isin(TC, [code['ped'], code['paved'], code['lot']])); PP = V[TRI[pt_]]; ptree = STRtree(shapely.polygons(PP[:, :, :2])); PT_ = shapely.polygons(PP[:, :, :2])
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
for a, b in CROSS: g = LineString([a, b]).intersection(road); crossings += [q for q in getattr(g, 'geoms', [g]) if q.geom_type == 'LineString' and q.length > 3.2]
have = unary_union([g.buffer(5) for g in crossings]) if crossings else Polygon()
carL = [LineString(w['c']) for w in cars]; ct = STRtree(carL)
for e in osm():  # 점으로만 찍힌 횡단보도
    if e['type'] == 'node' and e.get('tags', {}).get('highway') == 'crossing' and X0 < e['p'][0][0] < X1 and Z0 < e['p'][0][1] < Z1:
        p = Point(e['p'][0]); 
        if have.contains(p) or any(p.distance(Point(q)) < 6 for q in NOCROSS): continue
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
lines = {'yellow': [], 'white': []}; JX = unary_union([Polygon(p).buffer(1) for p in JUNCTION])
for wi, w in enumerate(cars):
    n = ln(w['t']); big = w['type'] in ('secondary', 'primary', 'tertiary', 'trunk'); one = w['t'].get('oneway') == 'yes'
    if n < 2 and not big and w['id'] not in LINED: continue
    L = LineString(w['c'])
    if L.length < 5: continue
    cut = [XA, Polygon(PAVE39)]
    for q in (w['nodes'][0], w['nodes'][-1], *w['nodes'][1:-1]):  # 갈림목에서는 선을 비운다
        o = [v for v in cars if v['id'] in deg[q] and v['id'] != w['id'] and q in v['nodes'][1:-1] or (v['id'] in deg[q] and v['id'] != w['id'] and len(deg[q]) > 2)]
        if o: p = net['pts'][w['s'][0]] if q == w['nodes'][0] else net['pts'][w['s'][-1]] if q == w['nodes'][-1] else w['p'][w['nodes'].index(q)]; cut.append(Point(p).buffer(max(v['w'] for v in o) / 2 + 2.2))
        if q in w['nodes'][1:-1] and any(v['id'] != w['id'] and v['id'] in deg[q] for v in cars): v_ = max(v['w'] for v in cars if v['id'] in deg[q] and v['id'] != w['id']); cut.append(Point(w['p'][w['nodes'].index(q)]).buffer(v_ / 2 + 2.2))
    cut = unary_union(cut); n = max(n, 2 if not one else 1); bay = w['id'] in BAYS
    off = lambda o: L.offset_curve(o) if abs(o) > .01 else L
    def dash(g, on, gap):
        out = []
        for q in getattr(g, 'geoms', [g]):
            s = 0
            while s < q.length: out.append(shapely.ops.substring(q, s, min(q.length, s + on))); s += on + gap
        return out
    if not one:
        for o in (() if w['id'] in PACKED else (0,) if bay else (-.13, .13)): lines['yellow'].append(off(o).difference(cut).buffer(.075 if bay else .06, cap_style='flat'))
    lw = (w['w'] - .7) / n
    if bay:  # 차로 바깥은 주차·정차 칸
        for s in (-1, 1):
            g_ = off(s * (w['w'] / 2 - 2.2)).difference(cut).difference(NOBAY); lines['white'] += [q.buffer(.055, cap_style='flat') for q in getattr(g_, 'geoms', [g_]) if q.length > 1]
            for q in getattr(g_, 'geoms', [g_]):
                for t_ in np.arange(.4, q.length, 6.0): a_, b_ = q.interpolate(t_), q.interpolate(min(q.length, t_ + .2)); c_ = np.array([a_.x, a_.y]); e_ = L.interpolate(L.project(a_)); d_ = c_ - (e_.x, e_.y); d_ /= np.hypot(*d_) + 1e-9; lines['white'].append(LineString([c_, c_ + d_ * 2.0]).buffer(.05, cap_style='flat'))
    for i in range(1, n if not bay else 1):
        if not one and i == n / 2: continue
        lines['white'] += [q.buffer(.06, cap_style='flat') for q in dash(off(-w['w'] / 2 + .35 + i * lw).difference(cut), 3, 4) if q.length > .5]
    ex = road.boundary
    for s in (-1, 1): lines['yellow' if not big else 'white'].append(off(s * (w['w'] / 2 - .32)).difference(cut).difference(JX).buffer(.055, cap_style='flat'))
inner = road.buffer(-.2)
for k, g in lines.items(): paint([q.intersection(inner) for q in g if not q.is_empty], code[k])
sl = []
for a, b, t, d, L in stop:
    for sg in (-1, 1):
        lo, hi = (0.4, .5) if sg * (t[0] * d[1] - t[1] * d[0]) > 0 else (.5, .6); m = a + d * L * (.52 if sg * (t[0] * d[1] - t[1] * d[0]) < 0 else .04); e = a + d * L * (.96 if sg * (t[0] * d[1] - t[1] * d[0]) < 0 else .48); o = t * sg * 3.6
        if L > 6: sl.append(Polygon([m + o, e + o, e + o + t * sg * .35, m + o + t * sg * .35]))
paint(sl, code['white'])
for a, b, w_ in HUMP:  # 노란색과 흰색 사선을 번갈아 칠한 과속방지턱
    a, b = np.array(a), np.array(b); l_ = np.hypot(*(b - a)); d = (b - a) / l_; t = np.array([-d[1], d[0]]) * w_ / 2; inr = road.buffer(-.3)
    for i, s in enumerate(np.arange(-w_ / 2, l_, .75)): paint([Polygon([a + d * s - t, a + d * (s + .75) - t, a + d * (s + .75 + w_ / 2) + t, a + d * (s + w_ / 2) + t]).intersection(inr)], code['yellow' if i % 2 else 'white'])
# 정문 광장: 문양, V자 연못, 북쪽 소나무 화단, 숲 쪽 낮은 담(사진을 보고 정한 추정 치수)
on = lambda gs, c, u=.006: paint([t for g in gs for q in getattr(g, 'geoms', [g]) if q.geom_type == 'Polygon' and q.area > .01 for t in (shapely.constrained_delaunay_triangles(q).geoms if len(q.exterior.coords) > 5 or q.interiors else [q])], code[c], ptree, PT_, PP, u); gx0, gz0 = -318.5, -706.5; disc = lambda r: Point(gx0 + 1, gz0 + 15).buffer(r, 32)
ex, ez = gx0 + 1, gz0 + 14.6; leaf = lambda x, z, a, l, w: Polygon([(x + math.cos(a) * l * math.cos(t) - math.sin(a) * w * math.sin(t), z + math.sin(a) * l * math.cos(t) + math.cos(a) * w * math.sin(t)) for t in np.linspace(0, 2 * math.pi, 13)[:-1]])
sh_ = lambda k: Polygon([(x * k, y * k) for x, y in ((-3.1, -2.6), (0, -3.1), (3.1, -2.6), (3.1, 1.6), (1.7, 3.0), (0, 3.6), (-1.7, 3.0), (-3.1, 1.6))])
def glyphs(txt, h, sx=1.0, idx=6):
    """글자를 다각형으로: 가운데가 (0, 0), 글자 높이 h, 아래가 +y"""
    from PIL import Image, ImageDraw, ImageFont
    import cv2
    f = ImageFont.truetype('/System/Library/Fonts/AppleSDGothicNeo.ttc', 180, index=idx); w = int(f.getlength(txt)) + 40; im = Image.new('L', (w, 260)); ImageDraw.Draw(im).text((20, 20), txt, 255, font=f); a = np.array(im) > 127; r = np.flatnonzero(a.any(1)); c = np.flatnonzero(a.any(0)); k = h / (r[-1] - r[0]); m = ((c[0] + c[-1]) / 2, (r[0] + r[-1]) / 2)
    cs, hi = cv2.findContours(a.astype('u1'), cv2.RETR_CCOMP, cv2.CHAIN_APPROX_SIMPLE); out = []
    for i, q in enumerate(cs):
        if hi[0][i][3] >= 0 or len(q) < 3: continue
        hs = []; j = hi[0][i][2]
        while j >= 0: hs.append(cs[j][:, 0]) if len(cs[j]) > 3 else 0; j = hi[0][j][0]
        g = Polygon(q[:, 0], hs).buffer(0).simplify(2.0); out += [v for v in getattr(g, 'geoms', [g]) if v.area > 20]
    return shapely.transform(unary_union(out), lambda p: (p - m) * [k * sx, k])
# 문양: 밖에서 안을 볼 때 바로 선다(항공 사진). 방패 속 '샤', 아래에 펼친 책과 글, 뒤로 엇갈린 펜과 횃불
_em = lambda g: shapely.transform(g, lambda p: [ex, ez] - p); _tr = lambda g, x, y: shapely.affinity.translate(g, x, y)
book = Polygon([(-3.9, .1), (-2.0, -.12), (0, .16), (2.0, -.12), (3.9, .1), (3.9, 2.55), (2.0, 2.33), (0, 2.6), (-2.0, 2.33), (-3.9, 2.55)]); arms = []
for sg in (-1, 1): arms += [LineString([(sg * 1.2, .6), (sg * 4.3, -3.5)]).buffer(.26, cap_style='flat'), LineString([(sg * -2.2, 2.2), (sg * -3.4, 3.9)]).buffer(.2, cap_style='flat')]
arms += [Polygon([(4.05, -3.75), (4.75, -3.2), (5.1, -4.6)]), Polygon([(-3.8, -3.3), (-4.9, -4.0), (-4.7, -4.7), (-4.35, -4.4), (-4.15, -5.3), (-3.7, -4.5), (-3.35, -4.3)])]
light = unary_union([_tr(glyphs('샤', 1.9, 1.15), 0, -1.45), _tr(glyphs('VERI', .72, 1.0), -1.95, .72), _tr(glyphs('LUX', .72, 1.0), 1.95, .72), _tr(glyphs('TAS', .72, 1.0), -1.95, 1.72), _tr(glyphs('MEA', .72, 1.0), 1.95, 1.72), box(-.06, .2, .06, 2.5)])
on([_em(unary_union([sh_(1.0).difference(book.buffer(.2)), book, sh_(1.2).difference(sh_(1.1)).difference(book.buffer(.2)), unary_union(arms).difference(unary_union([sh_(1.3), book.buffer(.2)]))]).difference(light))], 'darkstone')
for sg in (-1, 1):  # 월계 가지
    for k in range(13):
        q_ = math.radians(82 - k * 11.5); px, pz = sg * 6.0 * math.cos(q_), 6.0 * math.sin(q_); tn = math.atan2(-math.cos(q_), sg * math.sin(q_))
        on([_em(leaf(px + math.cos(tn + v) * .42, pz + math.sin(tn + v) * .42, tn + v, .62, .19)) for v in (-.62, .62)], 'darkstone')
GP = Polygon([(-336, -800), (-300, -800), (-296, -640), (-340, -640)]); RL = np.random.default_rng(4)
on([box(-360, z_, -280, z_ + .22).difference(unary_union([Point(ex, ez).buffer(7.4), box(gx0 - 5, gz0 + 22, gx0 + 8, gz0 + 44)])) for z_ in np.arange(gz0 - 62, gz0 + 60, 7.75)], 'deck')
for _ in range(90):  # 바닥에 흩어진 나뭇잎꼴 짙은 돌
    x_, z_ = RL.uniform(-345, -290), RL.uniform(gz0 - 62, gz0 + 62)
    if math.dist((x_, z_), (ex, ez)) > 8.5 and not box(gx0 - 5, gz0 + 21, gx0 + 8, gz0 + 44).contains(Point(x_, z_)): on([leaf(x_, z_, RL.uniform(0, 3.1), .55, .2)], 'darkstone')
vv = Polygon([(gx0 - 3.6, gz0 + 23), (gx0 + 6.4, gz0 + 23), (gx0 + 5.2, gz0 + 42), (gx0 + 3.6, gz0 + 42)]); on([vv.buffer(1.0, join_style='mitre').difference(vv)], 'darkstone'); on([vv], 'water'); pickle.dump(list(vv.exterior.coords), open(W + 'pool.pkl', 'wb')); _sl = box(-329.2, -749.6, -322.8, -743.2); _gr = unary_union([_sl.buffer(.55, join_style='mitre')] + [box(-326 + a - 1.0, -746.4 + b - .8, -326 + a + 1.0, -746.4 + b + .8) for a, b in ((-3.6, -1.6), (-3.7, 1.7), (3.7, -1.9), (3.6, 1.2), (-1.8, 3.6), (1.6, 3.7), (.4, -3.3))]); on([_gr.difference(_sl)], 'grass')  # 소나무 화단: 푸른 돌판과 들쭉날쭉한 풀 띠(항공 사진)
on([_sl], 'dark'); _bs = [(i, j) for i in range(4) for j in range(4)]; [on([box(-329.2 + i * 1.6 + .02, -749.6 + j * 1.6 + .02, -327.6 + i * 1.6 - .02, -748.0 + j * 1.6 - .02) for i, j in _bs if (i * 7 + j * 5 + i * j) % 3 == m_], c_, .012) for m_, c_ in enumerate(('bluestone', 'bluestone2', 'greystone'))]
for a, b in zip(((-327, -747.4), (-325, -747.4), (-325, -745.4), (-327, -745.4)), ((-325, -747.4), (-325, -745.4), (-327, -745.4), (-327, -747.4))): [beam((a[0], gf(*a) + h_, a[1]), (b[0], gf(*b) + h_, b[1]), .04, .04, code['dark']) for h_ in (.28, .55)]; beam((a[0], gf(*a) - .1, a[1]), (a[0], gf(*a) + .58, a[1]), .05, .05, code['dark'], (1, 0, 0))
# 정문 찻길의 나가는 두 차로: 하늘색·분홍 유도선, 방면 글자, 화살표(항공 사진 순서대로. 간격은 추정)
_gw = next(w for w in cars if w['id'] == 1586974139); _gl = np.array(_gw['c'])[:, :2]; _gl = LineString(_gl if _gl[0][1] > _gl[-1][1] else _gl[::-1]); _sx = _gl.project(Point(-343.3, -730)); _lw = (_gw['w'] - .7) / 4
def _gp(s, o):
    a, b, c = (np.array(_gl.interpolate(max(0, min(_gl.length, s + k))).coords[0]) for k in (-1.5, 1.5, 0)); d = (b - a) / np.hypot(*(b - a)); return c + np.array([-d[1], d[0]]) * o
def _gm(g, s, o): return shapely.transform(g, lambda p: np.array([_gp(s - y, o + x) for x, y in p]))
_ge = lambda s: [Polygon([(-.5, .35), (0, -.25), (.5, .35), (.5, .75), (0, .15), (-.5, .75)])]
for o_, c_, t1, t2, sg in ((_lw / 2, 'guideblue', ('신림동',), ('신림역',), -1), (_lw * 1.5, 'guidepink', ('서울대', '입구역'), ('관악구청',), 1)):
    for s0, s1 in ((_sx - 118, _sx - 72), (_sx - 58, _sx - 24)):
        if s1 < 6: continue
        s0 = max(4, s0); q_ = np.arange(s0, s1, 2.0); paint([Polygon([_gp(a, o_ - .24), _gp(a, o_ + .24), _gp(a + 2.02, o_ + .24), _gp(a + 2.02, o_ - .24)]) for a in q_], code[c_], up=.007); paint([t for a in np.arange(s0 + 5, s1, 9.0) for t in shapely.constrained_delaunay_triangles(_gm(shapely.affinity.scale(_ge(0)[0], .46, 1.0, origin=(0, 0)), a, o_)).geoms], code['white'], up=.011)
    for tx, s_ in ((t1, _sx - 65), (t2, _sx - 19)):
        for i, t_ in enumerate(tx): g_ = glyphs(t_, 1.0); w_ = g_.bounds[2] - g_.bounds[0]; g_ = shapely.affinity.scale(g_, 2.5 / w_, 2.5, origin=(0, 0)); paint([t for q in getattr(g_, 'geoms', [g_]) for t in shapely.constrained_delaunay_triangles(_gm(q.simplify(.02), s_ + (len(tx) - 1) * 1.6 - i * 3.2, o_)).geoms], code['white'], up=.008)
    ar = unary_union([box(-.08, -.6, .08, 2.4), Polygon([(-.08, -.6), (-.08, -.95), (sg * .75, -1.25), (sg * .75, -.95), (.08, -.6)]).buffer(0), Polygon([(sg * .7, -1.65), (sg * 1.25, -1.05), (sg * .7, -.6)])]); paint([t for q in getattr(ar, 'geoms', [ar]) for t in shapely.constrained_delaunay_triangles(_gm(q, _sx - 11, o_)).geoms], code['white'], up=.008)
# 교차로의 흰 점선 유도선(항공 사진. 곡선은 추정)
_bz = lambda a, b, c: LineString([(np.array(a) * (1 - t) ** 2 + 2 * np.array(b) * t * (1 - t) + np.array(c) * t * t) for t in np.linspace(0, 1, 25)]); _dl = []
for a, b, c in (((-343.6, -737), (-344.5, -770), (-374, -790)), ((-340.6, -737), (-341, -774), (-372, -795)), ((-337.6, -737), (-334.5, -752.5), (-312.5, -760.5)), ((-365.5, -765), (-351, -758), (-349.6, -737)), ((-368, -779), (-347, -772), (-346.6, -737))):
    L_ = _bz(a, b, c).intersection(road.buffer(-.5)); _dl += [shapely.ops.substring(q, s, s + .6).buffer(.075, cap_style='flat') for q in getattr(L_, 'geoms', [L_]) if q.geom_type == 'LineString' for s in np.arange(0, q.length - .6, 1.2)]
paint(_dl, code['white'], up=.007)
for x_, z_ in ((-11, 2.6), (-12.4, 1.2), (-10.4, -2.4), (-11.9, -2.9), (-13.2, -.9), (11.2, 2.7), (12.5, 1.1), (11.0, -2.6), (12.3, -2.2), (13.4, .3)):  # 정문 다리 둘레의 낮은 돌기둥
    p_ = (gx0 + x_, gz0 + z_)
    if road.distance(Point(p_)) > .6: beam((p_[0], gf(*p_) - .1, p_[1]), (p_[0], gf(*p_) + (.75 if x_ % 2 < 1 else .95), p_[1]), .42, .42, code['deck'], (1, 0, 0))
# 30-2동 북쪽 갈림길: 밝은 돌과 짙은 돌의 동심원을 길바닥에 깐다(사진 30-2/web-google-02에서 굽은 창 앞 길 한가운데에 있다. 가운데와 크기는 추정)
_rc = Point(-100.4, 293.9); _rs = lambda r0, r1: _rc.buffer(r1, 40).difference(_rc.buffer(r0, 40) if r0 else Polygon()).intersection(LY['road'].buffer(-.12))
_n0 = len(DEC)
for k_, c_ in ((0, 'greystone'), (1, 'darkstone')): paint([t for r_ in range(k_, 7, 2) for q in [_rs(.9 * r_ + .6 * (r_ > 0), .9 * r_ + 1.5)] for g in getattr(q, 'geoms', [q]) if g.geom_type == 'Polygon' for t in shapely.constrained_delaunay_triangles(g).geoms], code[c_])
on([Point(ROUND18[0]).buffer(ROUND18[1] - .1, 24).difference(Point(ROUND18[0]).buffer(.8, 12))], 'greystone'); on([Point(ROUND18[0]).buffer(r_ + .16, 24).difference(Point(ROUND18[0]).buffer(r_ - .16, 24)) for r_ in (1.5, 2.6, 3.7)], 'darkstone', .012)
_t = np.concatenate([d[0] for d in DEC[_n0:]]); _t = np.cross(_t[:, 1] - _t[:, 0], _t[:, 2] - _t[:, 0]).sum(0); DEC[_n0:] = [(*d, _t / np.linalg.norm(_t)) for d in DEC[_n0:]]  # 한 장처럼 반사하도록 면 방향을 하나로 둔다
# 58동 앞마당: 붉은 벽돌 사이에 밝은 판석을 격자로 깐 길(사진)
A58, B58 = np.array((-44.6, -625.2)), np.array((-24., -623.6)); t58 = (B58 - A58) / np.hypot(*(B58 - A58)); n58 = np.array((-t58[1], t58[0])); at58 = lambda t, d: tuple(A58 + t58 * t + n58 * d); rect58 = lambda t0, t1, d0, d1: Polygon([at58(t0, d0), at58(t1, d0), at58(t1, d1), at58(t0, d1)])
stones = [rect58(t + .1, t + 1.70, d + .075, d + 1.065) for t in np.arange(0, 20.4, 1.8) for d in (-3.42, -2.28, -1.14, 0, 1.14, 2.28)]
on([rect58(0, 20.6, -3.45, 3.45).difference(unary_union(stones))], 'redpave'); on(stones, 'granite')
# 미술관 앞 광장: 돌판 사이에 잔디 칸을 섞는다(사진 151/web-google-04. 칸 크기는 추정)
mq = Polygon(MUSEUM); m0 = np.array((-184., -663.)); mu = np.array((.454, .891)); mv = np.array((-.891, .454)); mr = np.random.default_rng(12); on([q for i in range(-30, 17) for j in range(-14, 15) if (i + j) % 2 == 0 and mr.random() < min(.80, .98 + i * .032) for c in [m0 + mu * i * 1.25 + mv * j * 1.55] for q in [Polygon([c + mu * .6 * a + mv * .75 * b for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))])] if mq.contains(q)], 'grass')
# 운동장 선: 종합운동장 레인과 경기장, 다른 잔디 축구장
gt_ = np.flatnonzero(np.isin(TC, [code[k] for k in ('turf', 'tartan', 'court', 'sandcourt', 'park', 'lot')])); GP_ = V[TRI[gt_]]; GT_ = shapely.polygons(GP_[:, :, :2]); gtree = STRtree(GT_); line_ = lambda gs: paint([t for g in gs for q in getattr(g, 'geoms', [g]) if q.geom_type == 'Polygon' for t in shapely.constrained_delaunay_triangles(q).geoms], code['white'], gtree, GT_, GP_)
line_([oval(ST_R + .15 + i * ST_W).boundary.buffer(.035) for i in range(7)] + [LineString([STAD(-ST_H, ST_R), STAD(-ST_H, ST_R + 6 * ST_W)]).buffer(.05)])
def soccer(at, L, W, clip):
    """at(길이 방향, 폭 방향) 좌표로 경기장 선을 긋는다. 큰 경기장 비율을 작은 운동장에 맞춘다."""
    k = min(1, W / 62)
    L, W = L / 2, W / 2; seg = [[(-L, -W), (L, -W), (L, W), (-L, W), (-L, -W)], [(0, -W), (0, W)], [(9.15 * k * math.cos(a), 9.15 * k * math.sin(a)) for a in np.linspace(0, 2 * math.pi, 33)]]
    for s in (-1, 1): seg += [[(s * L, -20.1 * k), (s * (L - 16.5 * k), -20.1 * k), (s * (L - 16.5 * k), 20.1 * k), (s * L, 20.1 * k)], [(s * L, -9.1 * k), (s * (L - 5.5 * k), -9.1 * k), (s * (L - 5.5 * k), 9.1 * k), (s * L, 9.1 * k)], [(s * (L - 11 * k - 9.15 * k * math.cos(a)), 9.15 * k * math.sin(a)) for a in np.linspace(-.927, .927, 13)]]
    line_([LineString([at(*q) for q in g]).buffer(.06, cap_style='square', join_style='mitre').intersection(clip) for g in seg])
    for s in (-1, 1):  # 골대
        y_ = gf(*at(s * L, 0)); a, b, c_, d = (np.array([*at(s * (L + dl), o)]) for dl, o in ((0, -3.2), (0, 3.2), (1.4, 3.2), (1.4, -3.2))); p3 = lambda q, h: (q[0], y_ + h, q[1]); [tube(p3(u, u_), p3(v, v_), .055, .055, code['white'], 6) for u, u_, v, v_ in ((a, 0, a, 2.3), (b, 0, b, 2.3), (a, 2.3, b, 2.3), (a, 2.3, d, .05), (b, 2.3, c_, .05), (c_, .05, d, .05))]
soccer(STAD, 73.0, 44.4, ST_FIELD); line_([LineString([STAD(*q) for q in ((-3, -4), (2.6, 0), (-3, 4))]).buffer(.45, cap_style='flat', join_style='mitre'), LineString([STAD(-.4, -.4), STAD(-4.6, .2)]).buffer(.4, cap_style='flat')])
for e in osm():
    if e['type'] != 'way' or e.get('tags', {}).get('sport') != 'soccer' or e['tags'].get('leisure') != 'pitch' or e['id'] == 383385116 or len(e['p']) < 4: continue
    q = Polygon(e['p']).buffer(0); r = np.array(q.minimum_rotated_rectangle.exterior.coords)[:4]; u, v = r[1] - r[0], r[2] - r[1]
    if np.hypot(*u) < np.hypot(*v): u, v = v, u
    a, b = np.hypot(*u), np.hypot(*v); m_ = r.mean(0)
    if a > 30 and q.area > .75 * a * b and X0 < m_[0] < X1 and Z0 < m_[1] < Z1:
        u, v = u / a, v / b; m_ = np.array(q.centroid.coords[0]); at_ = lambda s, o, m_=m_, u=u, v=v: tuple(m_ + u * s + v * o); a, b = a - 4, b - 4
        while not q.buffer(-1).contains(Polygon([at_(s * a / 2, o * b / 2) for s, o in ((-1, -1), (1, -1), (1, 1), (-1, 1))])): a, b = a * .985, b * .985
        soccer(at_, a, b, q); print('pitch', e['id'], round(a), round(b), m_.round())
log('decals', len(DEC), 'crossings', len(crossings))
# ---- 계단 난간, 옹벽 위 난간 ----
RAILS = []; RAIL3 = []
# 문 앞은 비운다: 문 둘레 2.6m 와 문에서 바깥으로 4.5m 복도
_so = shapely.STRtree(list(getattr(LD['solid'], 'geoms', [LD['solid']]))); _aa = np.arange(0, 2 * math.pi, math.pi / 24)
def _axis(p):  # 문에서 건물 바깥으로 가장 트인 쪽
    b_ = _so.geometries[_so.nearest(p)]; q = b_.exterior.interpolate(b_.exterior.project(p)); near = unary_union(_so.geometries[_so.query(q.buffer(5))]); ray = [LineString([(q.x + .3 * math.cos(a), q.y + .3 * math.sin(a)), (q.x + 4.5 * math.cos(a), q.y + 4.5 * math.sin(a))]) for a in _aa]
    f = np.array(shapely.length(shapely.intersection(np.array(ray), near))) < .05; n = len(f); k = max(range(n), key=lambda i: next((d for d in range(n // 2) if not (f[(i + d) % n] and f[(i - d) % n])), n)); return ray[k]
_dc = lambda p: _axis(p).buffer(1.0)
_dp = [Point(m_['origin']['x'] + e_['x'], m_['origin']['z'] + e_['z']) for m_ in json.load(open(OUT + 'buildings/manifest.json')) for e_ in (m_.get('doors') or [m_.get('entrance')])[:1] if e_] + [Point(v[0]) for v in ENTRY.values()]
_dp = [p for p in _dp if X0 < p.x < X1 and Z0 < p.y < Z1]; DOORC = unary_union([p.buffer(2.6) for p in _dp] + [_dc(p) for p in _dp]); shapely.prepare(DOORC); _dcp = np.array(getattr(DOORC, 'geoms', [DOORC])); _dct = shapely.STRtree(_dcp); DOORB = DOORC.buffer(1.5)
# 문 앞 통로: 폭 4m, 길이 10m. 주차한 차, 게시판, 그늘막, 차막이, 나무, 관목이 모두 여기를 비켜 선다
def _dv(p):
    a, b = [np.array(q) for q in _axis(p).coords]; return LineString([a, a + (b - a) / np.hypot(*(b - a)) * 10]).buffer(2.0)
STARTS = starts(json.load(open(OUT + 'buildings/manifest.json')), net['buildings']); DOORV = unary_union([DOORC.buffer(.6)] + [_dv(p) for p in _dp] + [LineString(v).buffer(2.0) for v in STARTS.values()]); shapely.prepare(DOORV)
_ww = [w for w in ways if w['walk'] and w['type'] != 'steps' and not w['bridge'] and w['t'].get('tunnel') != 'yes']; _wl = [LineString(w['c']) for w in _ww]; _wt = STRtree(_wl)
def railing(p, y, h=1.0, c='metal', gap=1.8, bars=1, cut=1):
    p = np.asarray(p, float); y = np.asarray(y, float); L_ = LineString(p)
    if cut < 2 and L_.length > .1:  # 같은 높이로 지나는 보행로의 폭만큼 비운다
        s0_ = np.r_[0, np.cumsum(np.hypot(*np.diff(p, axis=0).T))]; gone = []
        for i in _wt.query(L_, predicate='intersects'):
            w, l = _ww[i], _wl[i]; x_ = l.intersection(L_).representative_point(); s_ = l.project(x_); hw_ = float(np.interp(s_, np.r_[0, np.cumsum([math.dist(a, b) for a, b in zip(w['c'], w['c'][1:])])], w['h']))
            if .6 < s_ < l.length - .6 and abs(hw_ - float(np.interp(L_.project(x_), s0_, y))) < 1.3: gone.append(shapely.ops.substring(l, s_ - 2, s_ + 2).buffer(min(w['w'] / 2, 1.5), cap_style='flat'))
        if gone:
            d_ = L_.difference(unary_union(gone))
            for g_ in getattr(d_, 'geoms', [d_]):
                if g_.length > .8: a = np.array(g_.coords); railing(a, np.interp([L_.project(Point(v)) for v in a], s0_, y), h, c, gap, bars, 2 if not cut else 3)
            return
    if cut in (1, 3) and DOORC.intersects(L_):
        s0_ = np.r_[0, np.cumsum(np.hypot(*np.diff(p, axis=0).T))]
        d_ = L_.difference(_dcp[_dct.query(L_)[0]] if len(_dct.query(L_)) == 1 else unary_union(_dcp[_dct.query(L_)]))
        for g_ in getattr(d_, 'geoms', [d_]):
            if g_.length > .8: a = np.array(g_.coords); railing(a, np.interp([L_.project(Point(v)) for v in a], s0_, y), h, c, gap, bars, 2)
        return
    RAILS.append(L_); RAIL3.append(np.c_[p, np.broadcast_to(y, len(p))]); s = np.r_[0, np.cumsum(np.hypot(*np.diff(p, axis=0).T))]
    if s[-1] < .6: return
    k = max(1, int(round(s[-1] / gap))); t = np.linspace(0, s[-1], k + 1); q = np.c_[np.interp(t, s, p[:, 0]), np.interp(t, s, y), np.interp(t, s, p[:, 1])]; cc = code[c]
    for a in q: beam(a - [0, .12, 0], a + [0, h, 0], .045, .045, cc, (1, 0, 0))
    for a, b in zip(q, q[1:]):
        beam(a + [0, h, 0], b + [0, h, 0], .06, .045, cc)
        for i in range(1, bars + 1): beam(a + [0, h * i / (bars + 1), 0], b + [0, h * i / (bars + 1), 0], .025, .025, cc)
solidp = LD['solid']; shapely.prepare(solidp); nst = 0; STP = pickle.load(open(W + 'stairs.pkl', 'rb')); prof = collections.defaultdict(list); [prof[q['wi']].append(q) for q in STP]
def cheek(L, o, hs, c, w=.34, up=.42):
    """계단 옆 난간벽: 단 묶음에서는 비스듬히, 참에서는 평평하게 간다."""
    n = int(L.length / .4) + 1; t = np.linspace(0, L.length, n); a, b = L.offset_curve(o - w / 2 * np.sign(o)), L.offset_curve(o + w / 2 * np.sign(o)); p = np.array([a.interpolate(x, normalized=True).coords[0] for x in t / L.length]); q = np.array([b.interpolate(x, normalized=True).coords[0] for x in t / L.length]); y = np.array([hs(x) for x in t]) + up; at = lambda r, i, h: (r[i][0], h, r[i][1])
    free = [not (shapely.contains_xy(solidp, *p[i]) or shapely.contains_xy(road, *p[i])) for i in range(n)]
    for i in range(n - 1):
        if not (free[i] and free[i + 1]): continue
        j = i + 1; lo = min(y[i], y[j]) - 1.9; quad(at(p, i, y[i]), at(p, j, y[j]), at(q, j, y[j]), at(q, i, y[i]), c); quad(at(p, i, lo), at(p, j, lo), at(p, j, y[j]), at(p, i, y[i]), c); quad(at(q, i, y[i]), at(q, j, y[j]), at(q, j, lo), at(q, i, lo), c)
        if i == 0 or not free[i - 1]: quad(at(p, i, lo), at(p, i, y[i]), at(q, i, y[i]), at(q, i, lo), c)
        if j == n - 1 or not free[min(j + 1, n - 1)]: quad(at(p, j, y[j]), at(p, j, lo), at(q, j, lo), at(q, j, y[j]), c)
for wi, w in enumerate(ways):
    if w['type'] != 'steps' or w['bridge'] or w['t'].get('tunnel') == 'yes': continue
    L = LineString(w['c']); rise = abs(w['h'][-1] - w['h'][0]); t_ = w['t']
    if L.length < 2 or rise < .9 or not (X0 < w['c'][0][0] < X1 and Z0 < w['c'][0][1] < Z1): continue
    ss = np.r_[0, np.cumsum([math.dist(a, b) for a, b in zip(w['c'], w['c'][1:])])]; ps, ph = (np.concatenate([q[k] for q in prof[wi]]) for k in 'sh') if prof[wi] else (ss, np.array(w['h'])); hs = lambda x: float(np.interp(x, ps, ph))
    if t_.get('cheek'): [cheek(L, sg * (w['w'] / 2 + .1), hs, code[t_['cheek']]) for sg in (-1, 1)]
    for o in (t_['rail'] if 'rail' in t_ else (-t_['bench'], 0, t_['bench']) if t_.get('bench') else (0,) if t_.get('cheek') else (-1, 1) if w['w'] < 6 else (-1, 0, 1)):  # 옆, 가운데 난간
        o = o if t_.get('bench') else o * (w['w'] / 2 - .12)
        g = L.offset_curve(o) if o else L; g = g.difference(unary_union([solidp, road, DOORC])); runs_ = [LineString([L.interpolate(v) for v in np.linspace(q['s'][0], q['s'][-1], max(2, int((q['s'][-1] - q['s'][0]) / .5)))]).buffer(w['w'] / 2 + .05, cap_style='flat') for q in prof[wi]]; ll_ = [LineString([L.interpolate(p['s'][-1]), L.interpolate(q['s'][0])]).buffer(w['w'] / 2 + .05, cap_style='flat').buffer(.02) for p, q in zip(prof[wi], prof[wi][1:]) if q['s'][0] - p['s'][-1] > .05]; g = g.intersection(unary_union(runs_ + ll_).buffer(.02)).difference(LD['open'] if o else Polygon()) if runs_ else g  # 난간은 디딤판이 있는 데와 중간 참에만, 옆길 입구는 비운다
        for q in getattr(g, 'geoms', [g]):
            if q.geom_type != 'LineString' or q.length < 1.2: continue
            t = np.arange(0, q.length, 1.0).tolist() + [q.length]; pp = [q.interpolate(a) for a in t]; railing([(a.x, a.y) for a in pp], [hs(L.project(a)) + .08 for a in pp], .92, gap=1.0 if rise / L.length > .2 else 1.8); nst += 1
up = [code[k] for k in ('side', 'foot', 'ped', 'paved', 'lot', 'road', 'park', 'court', 'sandcourt')]; nr = 0; VN = []
DZ = unary_union([LineString(m['c']).buffer(m['w'] / 2 + next(w['w'] for w in ways if w['id'] == g[1]) + 1.2, cap_style='square') for g in MERGED for m in ways if m['id'] == g[0]] + [Polygon(p).buffer(.6) for p in NORAIL] + [LineString([a_, b_]).buffer(w_ / 2) for a_, b_, _, _, w_, _ in STEPBR])  # 찻길 다리 자리: 상판 난간은 따로 만든다
for a1, b1, a2, b2, d, f1, f2 in VQ:
    a1, b1, a2, b2, f1, f2 = map(int, (a1, b1, a2, b2, f1, f2)); hi, lo, fh = (f1, f2, f1) if V[a1, 2] + V[b1, 2] > V[a2, 2] + V[b2, 2] else (f2, f1, f2); A, B = ((a1, b1) if hi == f1 else (a2, b2)); 
    if d > .9 and FC[hi] in up and math.dist(V[A, :2], V[B, :2]) > .3 and FC[lo] != code['stair'] and not DZ.contains(Point(*(V[A, :2] + V[B, :2]) / 2)) and not DOORC.contains(Point(*(V[A, :2] + V[B, :2]) / 2)): railing(V[[A, B], :2], V[[A, B], 2], 1.05, 'metal', 2.0, 2); nr += 1
for L in LD['walls']:  # 땅과 땅 사이 옹벽: 윗단이 길 가까이면 난간
    t = np.arange(0, L.length, 2.).tolist() + [L.length]; run = []; Lb = L.buffer(.01)
    for s in t:
        p = L.interpolate(s); q = L.interpolate(min(L.length, s + .3)) if s < L.length - .3 else L.interpolate(s - .3); d = np.array([q.x - p.x, q.y - p.y]); d /= np.hypot(*d) + 1e-9; n = np.array([-d[1], d[0]]); a, b = gf(p.x + n[0] * 1.9, p.y + n[1] * 1.9), gf(p.x - n[0] * 1.9, p.y - n[1] * 1.9)
        if abs(a - b) > 1.2 and not DZ.contains(p): sg = 1 if a > b else -1; run.append((p.x + sg * n[0] * .32, p.y + sg * n[1] * .32, max(a, b)))
        else:
            if len(run) > 1: railing([r[:2] for r in run], [r[2] for r in run], 1.05, 'metal', 2, 2); nr += 1
            run = []
    if len(run) > 1: railing([r[:2] for r in run], [r[2] for r in run], 1.05, 'metal', 2, 2); nr += 1
RNG = np.random.default_rng(11); PHI = (1 + 5 ** .5) / 2; IV = np.array([(-1, PHI, 0), (1, PHI, 0), (-1, -PHI, 0), (1, -PHI, 0), (0, -1, PHI), (0, 1, PHI), (0, -1, -PHI), (0, 1, -PHI), (PHI, 0, -1), (PHI, 0, 1), (-PHI, 0, -1), (-PHI, 0, 1)], float); IV /= np.linalg.norm(IV[0]); IF = np.array([(0, 11, 5), (0, 5, 1), (0, 1, 7), (0, 7, 10), (0, 10, 11), (1, 5, 9), (5, 11, 4), (11, 10, 2), (10, 7, 6), (7, 1, 8), (3, 9, 4), (3, 4, 2), (3, 2, 6), (3, 6, 8), (3, 8, 9), (4, 9, 5), (2, 4, 11), (6, 2, 10), (8, 6, 7), (9, 8, 1)])
ST_ = np.concatenate([np.stack([a, (a + b) / 2, (a + c_) / 2, b, (b + c_) / 2, (a + b) / 2, c_, (a + c_) / 2, (b + c_) / 2, (a + b) / 2, (b + c_) / 2, (a + c_) / 2]) for a, b, c_ in IV[IF]]); ST_ /= np.linalg.norm(ST_, axis=1)[:, None]; ROCKS = []
def rock(x, y, z, r, c='rock'):
    """모난 자연석: 구를 몇 개의 평면으로 깎아 납작하게 눕힌다."""
    v = ST_.copy()
    for _ in range(7): n = RNG.normal(size=3); n /= np.linalg.norm(n); d = RNG.uniform(.62, .88); k = v @ n; v -= np.clip(k - d, 0, None)[:, None] * n
    a = RNG.uniform(0, 6.3); v *= [r * RNG.uniform(.9, 1.35), r * RNG.uniform(.55, .8), r * RNG.uniform(.75, 1.05)]; v = np.unique(np.round(np.c_[v[:, 0] * math.cos(a) - v[:, 2] * math.sin(a), v[:, 1], v[:, 0] * math.sin(a) + v[:, 2] * math.cos(a)], 3), axis=0)
    h = ConvexHull(v); t = v[h.simplices]; e = h.equations[:, :3]; bad = (np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0]) * e).sum(1) < 0; t[bad] = t[bad][:, [0, 2, 1]]
    up_ = t[:, :, 1].max(1) > -r * .35; t, e = t[up_], np.round(e[up_], 1); e /= np.linalg.norm(e, axis=1)[:, None]; tri3(t + [x, y, z], code[c], np.repeat(e[:, None], 3, 1)); ROCKS.append((x, z, r))
PONDS = [(a, l) for a, l in LD['water'] if a.centroid.distance(Point(10, -72)) < 40]
for a, l in PONDS:
    r_ = a.exterior; s_ = 0
    while s_ < r_.length:  # 물가 돌: 크기와 잠긴 깊이, 빛깔이 제각각이고 군데군데 흙 둔덕이 끼어든다
        q = r_.interpolate(s_); f_ = .5 + .5 * math.sin(s_ * .33 + 1.1) * math.cos(s_ * .121)
        if f_ < .22: s_ += RNG.uniform(1.4, 2.4); continue
        R_ = RNG.uniform(.26, .5) + RNG.random() ** 2.2 * 1.0 * f_; rock(q.x + RNG.uniform(-.25, .25), l + R_ * RNG.uniform(-.22, .3), q.y + RNG.uniform(-.25, .25), R_, 'darkstone' if RNG.random() < .3 else 'rock')
        if RNG.random() < .4: n_ = Point(q).buffer(1); w_ = RNG.uniform(.5, 1.0); e_ = r_.interpolate(s_ + w_); c_ = a.centroid; k_ = .7 / max(1, math.dist((c_.x, c_.y), (e_.x, e_.y))); rock(e_.x + (c_.x - e_.x) * k_, l - .10, e_.y + (c_.y - e_.y) * k_, RNG.uniform(.25, .45), 'darkstone')
        s_ += R_ * RNG.uniform(1.3, 2.3)
    for lo_, hi_, n_ in ((1.0, 2.2, 46), (2.2, 7.5, 34)):  # 둑 위로 흩어진 돌, 남쪽 비탈에 많다
        out = a.buffer(hi_).difference(a.buffer(lo_)).difference(unary_union([solidp.buffer(.8), road, LY['ped'], LY['side'], LY['foot'].buffer(.4), LY['stair'].buffer(.5), LY['trail'].buffer(.3)])); b_ = out.bounds; n = 0
        while n < n_:
            x, z = RNG.uniform(b_[0], b_[2]), RNG.uniform(b_[1], b_[3])
            if shapely.contains_xy(out, x, z) and (z > -68 or x > 14 or RNG.random() < .35): R_ = RNG.uniform(.2, .45) + RNG.random() ** 3 * .6; rock(x, gf(x, z) - R_ * .1, z, R_, 'darkstone' if RNG.random() < .2 else 'rock'); n += 1
gl_ = unary_union([box(-52, 126, -14, 186)] + [Polygon(q) for q in SOIL]).difference(unary_union([LY[k].buffer(.7) for k in ('ped', 'stair', 'side', 'foot', 'road', 'paved', 'lot')] + [solidp.buffer(1.2)])); n = 0
while n < 150:
    x, z = RNG.uniform(-84, -14), RNG.uniform(94, 186)
    if shapely.contains_xy(gl_, x, z): R_ = RNG.uniform(.3, .8); rock(x, gf(x, z) + R_ * .12, z, R_); n += 1
log('rocks', len(ROCKS))
wp = [(-299.4, -737), (-297.6, -715), (-295.2, -690), (-293.2, -662)]
for a, b in zip(wp, wp[1:]):
    k = 6
    for i in range(k): p_, q_ = [np.array(a) + (np.array(b) - np.array(a)) * t for t in (i / k, (i + 1) / k)]; beam((p_[0], gf(*p_) + .45, p_[1]), (q_[0], gf(*q_) + .45, q_[1]), .55, 1.9, code['deck'])
for q in STP:  # 돌계단 단코의 밝은 선
    w = ways[q['wi']]; t_ = w['t']
    if not t_.get('stone') or q['k'] < 3: continue
    L = LineString(w['c']); s_, h_ = np.array(q['s']), np.array(q['h']); e_ = (h_ - h_[0]) / (h_[-1] - h_[0]); k = q['k']; r = w['w'] / 2 - .05; be = t_.get('bench', r)
    for i in range(1, k):
        s0_ = float(np.interp(i / k, e_, s_)); a, b = L.interpolate(s0_ + .01), L.interpolate(s0_ + .06); d = np.array([b.x - a.x, b.y - a.y]); d /= np.hypot(*d); n = np.array([-d[1], d[0]])
        for o0, o1, j in ((-be, be, i + 1),) + (((-r, -be, i + 3), (be, r, i + 3)) if be < r and i % 3 == 0 else ()):
            y = float(h_[0] + (h_[-1] - h_[0]) * min(j, k) / k) + .006; A, B = (np.array([a.x, a.y]) + n * o for o in (o0, o1)); C_, D_ = B + d * .055, A + d * .055
            if solidp.contains(Point(*(A + B) / 2)): continue
            t3 = np.array([[(A[0], y, A[1]), (B[0], y, B[1]), (C_[0], y, C_[1])], [(A[0], y, A[1]), (C_[0], y, C_[1]), (D_[0], y, D_[1])]]); t3 = t3 if np.cross(t3[0, 1] - t3[0, 0], t3[0, 2] - t3[0, 0])[1] > 0 else t3[:, [0, 2, 1]]; DEC.append((t3, code['deck']))
log('stair rails', nst, 'edge rails', nr)
# ---- 찻길 다리: 차도와 양쪽 보도를 한 상판으로 ----
DECK = []
for ids in MERGED:
    w, *sd = [next(w for w in ways if w['id'] == i) for i in ids]; r = w['w'] / 2; sw = sd[0]['w']; p = np.array(w['c']); h = np.array(w['h'])
    for e in (0, -1):  # 양 끝은 이어지는 찻길의 선형과 높이를 따라 3m 겹친다
        v = next(v for v in ways if v is not w and v['type'] not in ('footway', 'path', 'steps') and min(math.dist(v['c'][k], w['c'][e]) for k in (0, -1)) < .1); o = 1 if math.dist(v['c'][0], w['c'][e]) < .1 else -1; vc, vh = np.array(v['c'])[::o], np.array(v['h'])[::o]; vs = np.r_[0, np.cumsum(np.hypot(*np.diff(vc, axis=0).T))]; x = np.array([1., 2., 3.]); q, qh = np.c_[np.interp(x, vs, vc[:, 0]), np.interp(x, vs, vc[:, 1])], np.interp(x, vs, vh) + .015
        p, h = (np.r_[q[::-1], p], np.r_[qh[::-1], h]) if e == 0 else (np.r_[p, q], np.r_[h, qh])
    t = np.gradient(p, axis=0); t /= np.hypot(*t.T)[:, None]; n = np.c_[-t[:, 1], t[:, 0]]; at = lambda i, o, dy: (p[i][0] + n[i][0] * o, h[i] + .02 + dy, p[i][1] + n[i][1] * o); W_ = r + sw; dk = code['deck']; DECK.append(LineString(p).buffer(W_ + .3, cap_style='flat')); strip = lambda i, a, b, ya, yb, c: quad(at(i, a, ya), at(i + 1, a, ya), at(i + 1, b, yb), at(i, b, yb), c)
    for i in range(len(p) - 1):
        strip(i, r, -r, 0, 0, code['road']); strip(i, W_, r, .15, .15, code['side']); strip(i, -r, -W_, .15, .15, code['side']); strip(i, r, r, .15, 0, code['kerb']); strip(i, -r, -r, 0, .15, code['kerb'])
        for s_ in (-1, 1): strip(i, s_ * W_, s_ * W_, .15, -.75, dk); strip(i, s_ * W_, s_ * (r - .8), -.75, -1.45, dk)
        strip(i, r - .8, -(r - .8), -1.45, -1.45, dk)
        for o, wd, c in ((.13, .06, 'yellow'), (-.13, .06, 'yellow'), (r - .32, .055, 'yellow'), (-r + .32, .055, 'yellow')): q = [at(i, o + wd, .006), at(i + 1, o + wd, .006), at(i + 1, o - wd, .006), at(i, o - wd, .006)]; DEC.append((np.array([[q[0], q[1], q[2]], [q[0], q[2], q[3]]]), code[c]))
    for o in (-W_ + .12, W_ - .12): railing([(at(i, o, 0)[0], at(i, o, 0)[2]) for i in range(len(p))], h + .17, 1.1, 'metal', 2.0, 3)
    LL = LineString(p); ss = np.r_[0, np.cumsum(np.hypot(*np.diff(p, axis=0).T))]
    for s_ in np.arange(14, LL.length - 9, 15):  # 교각 두 기둥씩
        q = LL.interpolate(s_); i = min(len(p) - 1, int(np.searchsorted(ss, s_))); yy = float(np.interp(s_, ss, h)) - 1.4
        for o in (-3, 3): x, z = q.x + n[i][0] * o, q.y + n[i][1] * o; tube((x, gf(x, z) - .6, z), (x, yy, z), .55, .55, dk, 14)
exec(open(os.path.dirname(os.path.abspath(__file__)) + '/placed.py').read())
DECKS = unary_union(DECK)
# ---- 차단봉, 공사장 울타리, 풍산마당 지붕, 테라스 화단 ----
for x, z in LD['bollard'] + POSTS:
    if DOORB.contains(Point(x, z)): continue
    y = gf(x, z); tube((x, y - .2, z), (x, y + .82, z), .075, .075, code['dark'], 10); tube((x, y + .6, z), (x, y + .72, z), .08, .08, code['white'], 10); tube((x, y + .82, z), (x, y + .84, z), .075, .02, code['dark'], 10)
free_ = unary_union([LY[k].buffer(.3) for k in ('road', 'stair', 'side', 'ped', 'foot')] + [LD['solid'].buffer(.4)])
FENCE = []  # 울타리 판도 걷기 격자와 도착 시선에 넣는다
for q in getattr(LY['site'], 'geoms', [LY['site']]):
    if q.area < 300: continue
    g = q.buffer(-.35).boundary.difference(free_)
    for l_ in getattr(g, 'geoms', [g]):
        k = max(1, int(l_.length / 2.4)); P_ = [l_.interpolate(i / k, normalized=True) for i in range(k + 1)]
        for a, b in zip(P_, P_[1:]): ya, yb = gf(a.x, a.y), gf(b.x, b.y); quad((a.x, ya - .3, a.y), (b.x, yb - .3, b.y), (b.x, yb + 3, b.y), (a.x, ya + 3, a.y), code['guard']); f_ = [(a.x, ya - .3, a.y), (b.x, yb - .3, b.y), (b.x, yb + 3, b.y), (a.x, ya + 3, a.y)]; RAIL3.append(np.array([[a.x, a.y, ya], [b.x, b.y, yb]])); FENCE += [f_[i] for i in (0, 1, 2, 0, 2, 3)]; beam((a.x, ya + 3.02, a.y), (b.x, yb + 3.02, b.y), .1, .07, code['dark']); beam((a.x, ya - .3, a.y), (a.x, ya + 3.05, a.y), .09, .09, code['dark'], (1, 0, 0))
np.save(W + 'navx.npy', np.array(NAVX + FENCE, float).reshape(-1, 3)); life_(); pickle.dump([np.array(r_.coords).tolist() for r_ in RAILS], open(W + 'rails.pkl', 'wb'))  # 울타리까지 다 세운 뒤에 충돌선을 적는다
CP, FA, FB = np.array([302, 174.]), np.array([293.5, 190.]), np.array([321, 168.5]); NU, NV = 26, 8; surf_ = np.zeros((NU + 1, NV + 1, 3))
for i in range(NU + 1):  # 초승달 모양 막 지붕: 뒤는 땅 가까이, 앞은 무대 위로 높다(치수 추정)
    u = i / NU; th = math.radians(108 + (296 - 108) * u); b_ = CP + 21.5 * np.array([math.cos(th), math.sin(th)]); f_ = FA + (FB - FA) * u + np.array([-.52, -.854]) * 9.5 * math.sin(math.pi * u); yb = gf(*b_) + .9; yf = 137.6 + 2.4 * math.sin(math.pi * u)
    for j in range(NV + 1): v = j / NV; q = b_ * (1 - v) + f_ * v; surf_[i, j] = q[0], yb + (yf - yb) * math.sin(v * math.pi / 2) ** .9, q[1]
for i in range(NU):
    for j in range(NV): quad(surf_[i, j], surf_[i + 1, j], surf_[i + 1, j + 1], surf_[i, j + 1], code['canopy'])
    beam(surf_[i, NV], surf_[i + 1, NV], .22, .22, code['metal'])
for i in range(3, 23):  # 무대 뒷벽: 바닥에서 지붕까지
    a, b = surf_[i, 2] * .5 + surf_[i, 3] * .5, surf_[i + 1, 2] * .5 + surf_[i + 1, 3] * .5; lo_ = 129.4; q = [(a[0], lo_, a[2]), (b[0], lo_, b[2]), tuple(b - [0, .04, 0]), tuple(a - [0, .04, 0])]; quad(*q, code['wood_deck']); quad(*q[::-1], code['wood_deck'])
    if i % 2: beam((a[0], lo_, a[2]), tuple(a), .1, .22, code['dark'], (1, 0, 0))
for a_, r0_, r1_, y0_, y1_ in ((-25, 18.9, 27.9, 130.2, 133.0), (105, 18.9, 27.9, 130.2, 133.0), (-20, 29.7, 38.7, 133.3, 136.2), (100, 29.7, 38.7, 133.3, 136.2)):  # 객석 양 끝을 닫는 옆벽
    d_ = np.array([math.cos(math.radians(a_)), math.sin(math.radians(a_))]); p0_, p1_ = CP + d_ * r0_, CP + d_ * r1_; beam((p0_[0], y0_ - .55, p0_[1]), (p1_[0], y1_ - .55, p1_[1]), .42, 2.0, code['deck']); beam((p0_[0], y0_ + .48, p0_[1]), (p1_[0], y1_ + .48, p1_[1]), .5, .1, code['white'])
for i in (0, 6, 13, 20, 26): a, b = surf_[i, NV], surf_[i, 0]; tube((a[0], gf(a[0], a[2]) - .4, a[2]), a, .16, .12, code['metal'], 10); tube((b[0], gf(b[0], b[2]) - .5, b[2]), b, .14, .14, code['metal'], 8)
BEDS = []
for i, y in enumerate((84.7, 85.1, 85.5)):
    e = -29
    while e < 43:
        e1 = min(e + 7.2, 44.5)
        for lo_, hi_ in ((-3.2, 3.2), (28.6, 36.0)):
            if e < hi_ and e1 > lo_: e, e1 = (e, lo_) if lo_ - e > 3 else (hi_, max(hi_ + .1, e1))
        s0_ = -20.0 + 8.35 * i + 2.3; q = [TERR(s0_, e), TERR(s0_, e1), TERR(s0_ + 4.3, e1), TERR(s0_ + 4.3, e)]
        if e1 - e > 2.5:
            for a, b in zip(q, q[1:] + q[:1]): beam((a[0], y + .2, a[1]), (b[0], y + .2, b[1]), .24, .5, code['deck'])
            quad(*[(a[0], y + .36, a[1]) for a in q[::-1]], code['grass']); BEDS.append((q, y + .36))
        e = e1 + 2.6
# 계단코: 디딤판 앞 끝의 가는 짙은 줄. 위에서 내려다볼 때도 단이 읽힌다
nn_ = 0; st_ = LY['stair'].buffer(-.12); shapely.prepare(st_)
for q in pickle.load(open(W + 'stairs.pkl', 'rb')):
    w = ways[q['wi']]; k_ = q['k']; h_ = np.array(q['h']); s_ = np.array(q['s']); L = LineString(w['c'])
    if k_ < 2 or not (X0 < w['c'][0][0] < X1 and Z0 < w['c'][0][1] < Z1): continue
    up_ = h_[-1] > h_[0]; H_ = h_ if up_ else h_[::-1]; S_ = s_ if up_ else s_[::-1]
    for i in range(1, k_ + 1):
        y = H_[0] + (H_[-1] - H_[0]) * i / k_; j = np.searchsorted(H_, H_[0] + (H_[-1] - H_[0]) * (i - 1) / k_ + 1e-4) if i > 1 else 0; v = float(np.interp(H_[0] + (H_[-1] - H_[0]) * (i - 1) / k_ + 1e-4, H_, S_)); v += (.045 if up_ else -.045); a, b = L.interpolate(max(0, v - .1)), L.interpolate(v + .1); c = L.interpolate(v); t = np.array([b.x - a.x, b.y - a.y]); t /= np.hypot(*t) + 1e-9; n = np.array([-t[1], t[0]]) * (w['w'] / 2 - .06)
        for g in getattr(LineString([(c.x - n[0], c.y - n[1]), (c.x + n[0], c.y + n[1])]).intersection(st_), 'geoms', [LineString([(c.x - n[0], c.y - n[1]), (c.x + n[0], c.y + n[1])]).intersection(st_)]):
            if g.geom_type == 'LineString' and g.length > .5: p, r = g.coords[0], g.coords[-1]; beam((p[0], y + .003, p[1]), (r[0], y + .003, r[1]), .045, .012, code['darkstone']); nn_ += 1
log('stair nosings', nn_)
# ---- 구름다리 ----
BR = []
for w in ways:
    if not w['bridge'] or w['id'] in BUILT or any(w['id'] in g for g in MERGED) or not (X0 < w['c'][0][0] < X1 and Z0 < w['c'][0][1] < Z1): continue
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
TSEED = 94; rng = np.random.default_rng(7); man = json.load(open(OUT + 'buildings/manifest.json')); doors = unary_union([Point(m['origin']['x'] + m['entrance']['x'], m['origin']['z'] + m['entrance']['z']).buffer(7) for m in man] + [Point(m['origin']['x'] + d['x'], m['origin']['z'] + d['z']).buffer(5) for m in man for d in m.get('doors', [])]); occ = unary_union([doors, LY['road'], LY['stair'], LD['solid'].buffer(1.2), LY['water'], LY['park'], LY['lot'], DOORV] + [Point(p).buffer(r) for p, r in NOLAMP]); shapely.prepare(occ); lamps = []
mainr = [w for w in cars if ln(w['t']) >= 2 or w['type'] in ('secondary', 'primary')]
for w in mainr + [w for w in ways if w['type'] in ('pedestrian',) and not w['bridge']]:
    L = LineString(w['c']); s = 12
    while s < L.length - 4:
        sd = 1 if int(s / 28) % 2 else -1; o = w['w'] / 2 + (.38 if not w['walk'] else -.2); a, b = L.interpolate(s), L.interpolate(s + .5); d = np.array([b.x - a.x, b.y - a.y]); d /= np.hypot(*d) + 1e-9; n = np.array([-d[1], d[0]]) * sd; p = np.array([a.x, a.y]) + n * o
        if X0 < p[0] < X1 and Z0 < p[1] < Z1 and not shapely.contains_xy(occ, *p) and all(math.dist(p, q) > 16 for q in lamps):
            lamps.append(tuple(p)); y = float(gf(*p)); walk = w['walk']; H = 4.2 if walk else 7.5; x, z = p
            tube((x, y - .3, z), (x, y + .5, z), .11, .1, code['dark'], 8); tube((x, y + .5, z), (x, y + H, z), .075, .05, code['dark'], 8)
            if walk: tube((x, y + H, z), (x, y + H + .1, z), .24, .26, code['dark'], 10); tube((x, y + H - .32, z), (x, y + H, z), .1, .2, code['lamp'], 10)
            else: e = p - n * 1.5; tube((x, y + H - .05, z), (e[0], y + H + .25, e[1]), .045, .035, code['dark'], 6); f_ = p - n * 2.1; beam((e[0], y + H + .26, e[1]), (f_[0], y + H + .3, f_[1]), .26, .09, code['dark']); beam((e[0], y + H + .205, e[1]), (f_[0], y + H + .245, f_[1]), .2, .03, code['lamp'])
        s += 28
log('lamps', len(lamps))
# ---- 나무 ----
_vr = np.random.default_rng(77).random((256, 256)); vnoise = lambda a, b: map_coordinates(_vr, [np.asarray(a) % 256, np.asarray(b) % 256], order=1, mode='wrap')
vg = np.load(W + 'veg.npz'); nd, ch = vg['nd'], vg['ch']; sm = lambda a, x, z: map_coordinates(a, [(np.atleast_1d(z) - Z0) / 2 - .5, (np.atleast_1d(x) - X0) / 2 - .5], order=1, mode='nearest')
from pyproj import Transformer
s2 = np.load(W + 'raw/s2.npz'); w_ = lambda b: s2['20260131' + b].astype(float); ndw = (w_('nir') - w_('red')) / np.maximum(1, w_('nir') + w_('red')); tt = s2['t']; tf = Transformer.from_crs(4326, 32652, always_xy=True)
# 숲의 나무 종류는 한 그루씩 뽑지 않고 넓은 띠로 묶는다: 난수의 분포는 그대로 두고 순서만 완만한 무늬를 따르게 한다
def clus(x, z, u, s, o): q = vnoise(x / s + o, z / s - o) + .35 * vnoise(x / s * 2.7 - o, z / s * 2.7 + o) + .16 * u; r_ = np.empty(len(q)); r_[np.argsort(q, kind='stable')] = (np.arange(len(q)) + .5) / max(1, len(q)); return r_
def winter(x, z): lo, la = lonlat(x, z); u, v = tf.transform(lo, la); return map_coordinates(ndw, [(v - tt[5]) / tt[4] - .5, (u - tt[2]) / tt[0] - .5], order=1, mode='nearest')
block = unary_union([LY[k] for k in ('road', 'stair', 'side', 'ped', 'foot', 'water', 'turf', 'court', 'sandcourt', 'tartan', 'sand', 'park', 'lot', 'site')] + [LD['solid'], DECKS, Point(302, 174).buffer(41), box(-19, -92.5, -7, -72)]); hardb = unary_union([doors, unary_union([Point(q).buffer(2.4) for q in lamps]), block.buffer(.9), unary_union([LY[k_] for k_ in ('side', 'foot', 'ped')]).buffer(1.55), LY['paved'].buffer(.3), LY['trail'].buffer(.4), LD['solid'].buffer(3.4), unary_union(LD['walls']).buffer(.8)]); shapely.prepare(hardb)
step = 5.2; gx, gz = np.meshgrid(np.arange(X0, X1, step), np.arange(Z0, Z1, step)); x = (gx + rng.uniform(-.5, .5, gx.shape) * step * .95).ravel(); z = (gz + rng.uniform(-.5, .5, gx.shape) * step * .95).ravel()
c_, n_ = sm(ch, x, z), sm(nd, x, z); W1 = LY['wood']; shapely.prepare(W1); inw = shapely.contains_xy(W1, x, z); prob = np.where(inw, .93, np.where(n_ > .6, .75, np.where(n_ > .48, .62, np.where(n_ > .36, .42, np.where(n_ > .28, .2, 0))))); lawn = unary_union([p_.buffer(3) for p_ in [Polygon(q_[0]) for q_ in LAWNS]] + [Polygon(e['p']).buffer(0) for e in osm() if e['type'] == 'way' and len(e.get('p', [])) > 3 and (e['id'] in LAWN or e.get('tags', {}).get('landuse') in ('grass', 'meadow'))]); prob = np.where(inw, prob, prob * .72); prob = np.where(shapely.contains_xy(lawn.buffer(-2.5), x, z), .035, prob); 
for q_, k_ in THIN: prob = np.where(shapely.contains_xy(Polygon(q_), x, z), prob * k_, prob)
clear = unary_union([DOORC, DOORV.buffer(.9)] + [Point(p).buffer(3.6) for p in _dp] + [Polygon(q_) for q_ in CLEAR] + [Polygon(LAWNS[0][0]), ST_APRON]); prob = np.where(shapely.contains_xy(clear, x, z), 0, prob)
ok = (rng.random(len(x)) < prob) & ~shapely.contains_xy(hardb, x, z); RT = np.random.default_rng(TSEED).random((4, len(x)))[:, ok]; x, z, c_, inw = x[ok], z[ok], c_[ok], inw[ok]  # 키와 나무 종류는 자리마다 정해, 월드를 다시 뽑아도 바뀌지 않는다
hgt = np.where(inw, np.clip(c_ * .95 + 3.2, 6, 17), np.clip(c_ * .9 + 6, 6.5, 13)) * (.82 + .36 * RT[0]); wv = winter(x, z); pine = np.where(inw, clus(x, z, RT[1], 62, 5.), RT[1]) < np.clip((wv - .30) / .25, .08, .92); sp_ = np.where(pine, 2, np.where(np.where(inw, clus(x, z, RT[2], 48, 31.), RT[2]) < .55, 0, 3)); u_ = RT[3]; gv = lambda s, o: vnoise(x / s + o, z / s - o); sp_ = np.where(~inw & (u_ < .13), 7, np.where(~inw & (gv(46, 3.) > .74), 1, np.where(~inw & (gv(38, 91.) > .80), 6, sp_))); hgt = np.where(sp_ == 7, hgt * .68, np.where(sp_ == 6, np.clip(hgt * 1.7, 12, 19), hgt)); T = [np.c_[x, z, hgt, sp_]]
# 가로수: 차도 바깥 2~3m, 8m 간격
st = []; walk_ = unary_union([LY[k] for k in ('side', 'foot', 'ped', 'paved', 'lot')]).buffer(.45); shapely.prepare(walk_)
for w in mainr:
    L = LineString(w['c']); gk = w['t'].get('lanes') in ('4', '2')
    for sd in (-1, 1):
        for s in np.arange(4, L.length, 8.0):
            a, b = L.interpolate(s), L.interpolate(min(L.length, s + .5)); d = np.array([b.x - a.x, b.y - a.y]); d /= np.hypot(*d) + 1e-9; p = next((q_ for o_ in (.95, 1.6, 2.4, 3.2, 4.0, 4.8, 5.6) for q_ in [np.array([a.x, a.y]) + np.array([-d[1], d[0]]) * sd * (w['w'] / 2 + o_)] if not shapely.contains_xy(walk_, *q_)), (-1e9, 0))  # 보도를 비켜 화단 쪽에 심는다
            if X0 < p[0] < X1 and Z0 < p[1] < Z1 and not shapely.contains_xy(occ, *p) and sm(nd, *p) > .27: st.append((*p, 8.5 + 2.5 * (math.sin(p[0] * 12.9898 + p[1] * 78.233) * 43758.5 % 1), 1 if '낙성대로' in str(w['t'].get('name')) or (int(p[0] // 160) + int(p[1] // 200)) % 3 else 0))  # 낙성대로 은행나무는 122-3동 사진으로 확인
from scipy.spatial import cKDTree
if st:
    st = np.array(st); keep = []; tr = cKDTree(st[:, :2]); dead = set(); XB = XA.buffer(2)
    for i in range(len(st)):
        if i in dead or XB.contains(Point(st[i, :2])): continue
        keep.append(i); dead.update(tr.query_ball_point(st[i, :2], 5.5))
    st = st[keep]; d, _ = cKDTree(st[:, :2]).query(T[0][:, :2]); T = [T[0][d > 4.5], st]
T = [t_[~shapely.contains_xy(clear, t_[:, 0], t_[:, 1])] for t_ in T]
for q_ in YOUNG: T[1][:, 2] *= np.where(shapely.contains_xy(Polygon(q_).buffer(9), T[1][:, 0], T[1][:, 1]), .62, 1)  # 새로 심은 어린 가로수
T = np.concatenate(T + [np.array([(x_, z_, h_, k_[0] if k_ else 0 if i_ % 3 else 3) for i_, (x_, z_, h_, *k_) in enumerate(TREES + [(*q_, 2) for q_ in PINES]) if not (LY['stair'].buffer(.8).contains(Point(x_, z_)) or LY['ped'].buffer(.5).contains(Point(x_, z_)))])]); T = np.c_[T[:, 0], gf(T[:, 0], T[:, 1]) - .12, T[:, 1], T[:, 2], T[:, 3]]
# 관목: 길가와 건물 앞 화단
gx, gz = np.meshgrid(np.arange(X0, X1, 1.7), np.arange(Z0, Z1, 1.7)); x = (gx + rng.uniform(-.4, .4, gx.shape)).ravel(); z = (gz + rng.uniform(-.4, .4, gx.shape)).ravel(); nearc = unary_union([LY[k] for k in ('road', 'side', 'ped', 'foot', 'stair')]).buffer(2.4); nearb = LD['solid'].buffer(3.2); zone = unary_union([nearc, nearb]).difference(unary_union([block.buffer(.55), LY['paved'], LY['trail'].buffer(1), LD['solid'].buffer(.7), unary_union(LD['walls']).buffer(1.6)])); shapely.prepare(zone); SLP = np.hypot(*np.gradient(G, GS))
from scipy.ndimage import zoom
nn = gaussian_filter(rng.random((300, 180)), 1.0); nn = (nn - nn.mean()) / nn.std(); patch = map_coordinates(nn, [(z - Z0) / 9.4, (x - X0) / 8.6], order=1); _nb = nearb.difference(nearc.buffer(-.9)); shapely.prepare(_nb); ok = shapely.contains_xy(zone, x, z) & (patch > np.where(shapely.contains_xy(_nb, x, z), -.45, .42)) & (sm(nd, x, z) > .24) & (map_coordinates(SLP, [(z - Z0) / GS, (x - X0) / GS], order=1) < .6); x, z = x[ok], z[ok]; SH = np.c_[x, gf(x, z) - .06, z, rng.uniform(.7, 1.35, len(x)), np.full(len(x), 4)]
for a, l in PONDS:
    for q, y in BEDS:
        q = np.array(q); m_ = RNG.integers(5, 9); a_, b_ = RNG.uniform(.08, .92, m_), RNG.uniform(.15, .85, m_); p = q[0] + (q[1] - q[0]) * a_[:, None] + (q[3] - q[0]) * b_[:, None]; SH = np.concatenate([SH, np.c_[p[:, 0], np.full(m_, y - .04), p[:, 1], RNG.uniform(.6, 1.05, m_), np.full(m_, 4)]])
    bank = a.buffer(4.6).difference(a.buffer(.9)).difference(unary_union([block.buffer(.5), solidp.buffer(.8)])); b_ = bank.bounds; x, z = RNG.uniform(b_[0], b_[2], 900), RNG.uniform(b_[1], b_[3], 900); k = shapely.contains_xy(bank, x, z) & (map_coordinates(nn, [(z - Z0) / 5, (x - X0) / 5], order=1, mode='wrap') > -.35); x, z = x[k][:210], z[k][:210]; SH = np.concatenate([SH, np.c_[x, gf(x, z) - .1, z, RNG.uniform(.6, 1.5, len(x)), np.full(len(x), 4)]])
    pq = np.array([(-10.2, -93.5, 6.5), (-3.2, -66.6, 6), (33.5, -72.5, 7), (12.6, -87.6, 6)]); T = np.concatenate([T, np.c_[pq[:, 0], gf(pq[:, 0], pq[:, 1]) - .12, pq[:, 1], pq[:, 2], np.full(len(pq), 2)]])
# 물가 비탈의 덤불(사진 001/n-ed38594d: 물과 건물 사이를 낮은 수풀이 여러 겹 가른다)과 길가에서 숲이 시작되는 줄(자리와 밀도는 추정)
def thicket(zone, step, lo, h0, h1, gap, cut=None):
    global SH
    b_ = zone.bounds; shapely.prepare(zone); a, b = np.meshgrid(np.arange(b_[0], b_[2], step), np.arange(b_[1], b_[3], step)); a = (a + RNG.uniform(-.45, .45, a.shape) * step).ravel(); b = (b + RNG.uniform(-.45, .45, b.shape) * step).ravel(); k = shapely.contains_xy(zone, a, b); a, b = a[k], b[k]; n_ = map_coordinates(nn, [(b - Z0) / 5.5, (a - X0) / 5.5], order=1, mode='wrap'); k = n_ > lo
    if cut: k &= map_coordinates(SLP, [(b - Z0) / GS, (a - X0) / GS], order=1) > cut
    a, b, n_ = a[k], b[k], n_[k]; k = cKDTree(SH[:, [0, 2]]).query(np.c_[a, b])[0] > gap; a, b, n_ = a[k], b[k], n_[k]; SH = np.concatenate([SH, np.c_[a, gf(a, b) - .1, b, (h0 + (h1 - h0) * np.clip((n_ - lo) / 1.4, 0, 1)) * RNG.uniform(.8, 1.2, len(a)), np.full(len(a), 4)]]); return len(a)
_no = unary_union([block.buffer(.7), LY['trail'].buffer(1), LY['paved'].buffer(.6), solidp.buffer(1), unary_union(LD['walls']).buffer(.8), clear])
log('못 둘레 덤불', [thicket(a.buffer(12).difference(a.buffer(2.6)).difference(_no), 1.1, -.75, .6, 1.8, .62) for a, l in PONDS])
_rd = unary_union([LY[k] for k in ('road', 'side')]); log('숲 가장자리 덤불', thicket(LY['wood'].buffer(1.5).difference(LY['wood'].buffer(-3.2)).intersection(_rd.buffer(9)).difference(unary_union([_no, _rd.buffer(1.4)])), 1.7, .15, .7, 1.6, 1.2, .10))
# 벽 밑 좁은 풀밭 띠에는 낮은 덤불을 촘촘히 둔다
R7 = np.random.default_rng(77); zn = LD['solid'].buffer(1.7).difference(unary_union([LD['solid'].buffer(.42), block.buffer(.28), LY['paved'].buffer(.25), unary_union(LD['walls']).buffer(.6), clear])); shapely.prepare(zn); _g = np.array([(a + R7.uniform(-.3, .3), b + R7.uniform(-.3, .3)) for a in np.arange(X0, X1, 1.5) for b in np.arange(Z0, Z1, 1.5)]); _g = _g[shapely.contains_xy(zn, _g[:, 0], _g[:, 1])]; _g = _g[map_coordinates(nn, [(_g[:, 1] - Z0) / 9.4, (_g[:, 0] - X0) / 8.6], order=1) > .1]; _g = _g[cKDTree(SH[:, [0, 2]]).query(_g)[0] > .9]; SH = np.concatenate([SH, np.c_[_g[:, 0], gf(_g[:, 0], _g[:, 1]) - .05, _g[:, 1], R7.uniform(.42, .78, len(_g)), np.full(len(_g), 4)]]); log('wall shrubs', len(_g))
# 건물 앞 작은 나무: 사진마다 벽 앞이 나무로 가려진다. 벽에서 2.8~5.5m, 포장에서 1m 이상 떨어진 풀밭에 6.5m 간격(자리는 추정)
zt = LD['solid'].buffer(5.5).difference(unary_union([LD['solid'].buffer(2.8), block.buffer(1.0), LY['paved'].buffer(.7), LY['trail'].buffer(1.2), LY['site'].buffer(1), LY['turf'], unary_union(LD['walls']).buffer(1.2), clear])); shapely.prepare(zt)
_g = np.array([(a + R7.uniform(-.8, .8), b + R7.uniform(-.8, .8)) for a in np.arange(X0, X1, 2.2) for b in np.arange(Z0, Z1, 2.2)]); _g = _g[shapely.contains_xy(zt, _g[:, 0], _g[:, 1])]; _g = _g[map_coordinates(SLP, [(_g[:, 1] - Z0) / GS, (_g[:, 0] - X0) / GS], order=1) < .6]; _g = _g[cKDTree(T[:, [0, 2]]).query(_g)[0] > 5]; _k = []; _t = cKDTree(_g); _d = set()
for i in R7.permutation(len(_g)):
    if i not in _d: _k.append(i); _d.update(_t.query_ball_point(_g[i], 6.5))
_g = _g[_k]; T = np.concatenate([T, np.c_[_g[:, 0], gf(_g[:, 0], _g[:, 1]) - .12, _g[:, 1], R7.uniform(4.0, 6.4, len(_g)), R7.choice([0, 0, 0, 0, 2, 3], len(_g))]])
# 어느 길에서도 45m 넘게 떨어진 숲속은 나무를 조금 솎는다(보이지 않고 받는 양만 늘린다)
_w = cKDTree(np.concatenate([np.array(shapely.LineString(w['c']).segmentize(8).coords)[:, :2] for w in ways])); _dd = _w.query(T[:, [0, 2]])[0]; _cut = (_dd > 45) & (cKDTree(T[:, [0, 2]]).query(T[:, [0, 2]], k=7)[0][:, 6] < 8.5) ; _i = np.where(_cut)[0]; _cut[:] = False; _cut[R7.choice(_i, min(len(_i) // 2, max(0, len(T) + len(SH) - 117600)), replace=False)] = True; T = T[~_cut]; log('wall trees', len(_g), 'thinned', int(_cut.sum()))
log('trees', len(T), collections.Counter(T[:, 4]), 'shrubs', len(SH)); SH = SH[~shapely.contains_xy(clear, SH[:, 0], SH[:, 1])]; 
HT_ = cKDTree(HEDGE_T[:, [0, 2]]); SH = SH[HT_.query(SH[:, [0, 2]])[0] > 1.0]; T = np.concatenate([T, SH, HEDGE_T])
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
        x = np.r_[rng.uniform(bx[0], bx[1], 52000), rng.uniform(X0 - 190, X1 + 190, 26000)]; z = np.r_[rng.uniform(bx[2], bx[3], 52000), rng.uniform(Z0 - 190, Z1 + 190, 26000)]; near_ = np.maximum.reduce([X0 - x, x - X1, Z0 - z, z - Z1]); kp = (np.arange(len(x)) < 52000) | (rng.random(len(x)) > near_ / 190); x, z = x[kp], z[kp]; out = ~((x > X0) & (x < X1) & (z > Z0) & (z < Z1)); x, z = x[out], z[out]; vv = map_coordinates(nv, [(z - bx[2]) / st_, (x - bx[0]) / st_], order=1); ok = vv > .55; x, z = x[ok], z[ok]; y = map_coordinates(Y, [(z - bx[2]) / st_, (x - bx[0]) / st_], order=1); wv = winter(x, z); pn = clus(x, z, rng.random(len(x)), 90, 5.) < np.clip((wv - .30) / .25, .08, .92); FT = np.c_[x, y - .3, z, rng.uniform(8.5, 13, len(x)), np.where(pn, 2, np.where(clus(x, z, rng.random(len(x)), 70, 31.) < .55, 0, 3))]
FT = FT[R7.random(len(FT)) > .13]; exec(open(os.path.dirname(os.path.abspath(__file__)) + '/outside.py').read()); T = np.concatenate([T, FT]); log('far trees', len(FT))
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
tri3(P[okt], 0, N[okt]); VT = M['tid'].astype(int); dk = np.array([bool(ways[q['wi']]['t'].get('stone')) for q in STP] + [False]); tcode = np.array([code[c__] for _, _, c__ in TIERS]); isdark = lambda t: np.where(t >= 900001, tcode[np.clip(t - 900001, 0, len(tcode) - 1)] == code['darkstone'], (t > 0) & dk[np.minimum(t // 1000, len(STP))]); t_ = VT[TRI[:, 0]]; C3[-1] = np.where(TC == code['stair'], np.where(t_ >= 900001, tcode[np.clip(t_ - 900001, 0, len(tcode) - 1)], np.where(isdark(t_), code['slate'], TC)), TC)[okt]
q1, q2, qc = [], [], []
hs = {'kerb': 0, 'riser': 0, 'retain': 0}; RET = []
q3 = []
for (a1, b1, a2, b2, d, f1, f2), sd in zip(VQ, M['vside']):
    a1, b1, a2, b2, f1, f2 = map(int, (a1, b1, a2, b2, f1, f2)); sd = -sd
    if V[a1, 2] + V[b1, 2] < V[a2, 2] + V[b2, 2]: a1, b1, a2, b2, f1, f2 = a2, b2, a1, b1, f2, f1; sd = -sd
    q3.append(sd)
    # f2 가 낮은 쪽. 낮은 면에서 보이게 감는다. a→b 방향은 ku<kv 정렬이라 면의 위치로 판정
    A, B, C_, D_ = V[a1][[0, 2, 1]], V[b1][[0, 2, 1]], V[b2][[0, 2, 1]], V[a2][[0, 2, 1]]; cf = (FC[f1], FC[f2]); nm = 'riser' if code['stair'] in cf and d < .32 else 'kerb' if d < .3 else 'retain'; hs[nm] += 1; q1.append((A, B, C_, D_)); q2.append(f2); qc.append(code['darkstone' if nm != 'kerb' and (code['stair'] == cf[0] and isdark(VT[a1]) or code['stair'] == cf[1] and isdark(VT[a2])) else nm])
    if d > .3 and code['stair'] in cf and max(VT[a1], VT[a2]) >= 900001 and code['timber'] in (tcode[np.clip(VT[a1] - 900001, 0, len(tcode) - 1)] if VT[a1] >= 900001 else -1, tcode[np.clip(VT[a2] - 900001, 0, len(tcode) - 1)] if VT[a2] >= 900001 else -1): qc[-1] = code['fin']
    if nm == 'retain': RET.append((d, math.dist(A[[0, 2]], B[[0, 2]]), *A, FC[f1], FC[f2]))
first = {}; 
order = np.argsort(TC, kind='stable'); print(hs)
q1 = np.array(q1); n = np.cross(q1[:, 1] - q1[:, 0], [0, 1, 0]); n /= np.maximum(np.linalg.norm(n, axis=1), 1e-9)[:, None]; sg = np.array(q3); n *= sg[:, None]
# 굽은 경계석은 이웃 면과 방향을 섞어 매끈하게 한다(30도 넘게 꺾이면 모서리로 둔다)
ends = np.concatenate([q1[:, 0], q1[:, 1]]); _, ek = np.unique(np.round(ends[:, [0, 2]], 2), axis=0, return_inverse=True); ek = ek.ravel(); nq = np.concatenate([n, n]); eo = np.argsort(ek, kind='stable'); es = np.flatnonzero(np.r_[True, np.diff(ek[eo]) > 0, True]); ne = nq.copy()
for a_, b_ in zip(es[:-1], es[1:]):
    I_ = eo[a_:b_]; k_ = (nq[I_] @ nq[I_].T > .866) @ nq[I_]; ne[I_] = k_ / np.linalg.norm(k_, axis=1)[:, None]
nA, nB = ne[:len(n)], ne[len(n):]; NQ = np.stack([nA, nB, nB, nA], 1); Q = q1.copy(); Q[:, 2:, 1] -= .02
for w1, w2 in (((0, 3, 2), (0, 2, 3)), ((0, 2, 1), (0, 1, 2))):
    t = np.where((sg > 0)[:, None, None], Q[:, w1], Q[:, w2]); tn_ = np.where((sg > 0)[:, None, None], NQ[:, w1], NQ[:, w2])
    nn = np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0]); bad = (nn * n).sum(1) < 0; t[bad] = t[bad][:, [0, 2, 1]]; tn_[bad] = tn_[bad][:, [0, 2, 1]]; tri3(t, 0, tn_); C3[-1] = np.array(qc)
print('retaining quads length', round(sum(r[1] for r in RET)), 'max h', max(r[0] for r in RET), 'worst', [(round(r[0], 1), round(r[2]), round(r[4]), r[5], r[6]) for r in sorted(RET, key=lambda r: -r[0])[:12]])
# ---- 내보내기 ----
P, C, N = np.concatenate(P3), np.concatenate(C3), np.concatenate(N3); R = W + 'out/'; os.makedirs(R, exist_ok=True)
def dump(name, P, C, N, tile):
    A = np.clip(ao(P[..., 0].ravel(), P[..., 2].ravel()), 0, 1).reshape(P.shape[:2]); cx = np.floor((P[..., 0].mean(1) - X0) / tile).astype(int); cz = np.floor((P[..., 2].mean(1) - Z0) / tile).astype(int); k = cz * 1000 + cx; o = np.argsort(k, kind='stable'); P, C, N, A, k = P[o], C[o], N[o], A[o], k[o]
    np.savez(R + name, P=P.reshape(-1, 3).astype('f4'), C=np.repeat(C, 3).astype('u1'), N=N.reshape(-1, 3).astype('f4'), A=A.ravel().astype('f4'), k=np.repeat(k, 3).astype('i4'))
_c = P.reshape(-1, 3, 3).mean(1); _q = shapely.points(_c[:, 0], _c[:, 2]); _pz = Polygon(PLAZA[0]).buffer(1.5); shapely.prepare(_pz); _gs = Polygon([(-300, -800), (-240, -800), (-240, -640), (-292, -640)]); C = np.array(C).copy(); _m = ((C == code['ped']) & shapely.contains(_pz, _q)) | (np.isin(C, [code['side'], code['foot']]) & shapely.contains(_gs, _q)) | (np.isin(C, [code[k] for k in ('side', 'foot', 'ped', 'paved')]) & shapely.contains(box(-308, -756, -284, -731), _q)); C[_m] = code['granite']; log('granite', int(_m.sum())); dump('ground.npz', P, C, N, 140.0); D = np.concatenate([d[0] for d in DEC]); dn = np.cross(D[:, 1] - D[:, 0], D[:, 2] - D[:, 0]); dn /= np.maximum(np.linalg.norm(dn, axis=1), 1e-9)[:, None]; dn = np.round(dn / .05) * .05; dn /= np.maximum(np.linalg.norm(dn, axis=-1, keepdims=True), 1e-9); dn = np.concatenate([np.tile(d[2], (len(d[0]), 1)) if len(d) > 2 else dn[i_:i_ + len(d[0])] for d, i_ in zip(DEC, np.cumsum([0] + [len(d[0]) for d in DEC]))]); dump('paint.npz', D, np.concatenate([np.full(len(d[0]), d[1]) for d in DEC]), np.repeat(dn[:, None], 3, 1), 280.0)
BM = np.array(BEAM, 'f8'); np.savez(R + 'beams.npz', B=BM, A=np.clip(ao((BM[:, 0] + BM[:, 3]) / 2, (BM[:, 2] + BM[:, 5]) / 2), 0, 1)); log('beams', len(BM), np.bincount(BM[:, 8].astype(int)))
_sp = unary_union([LineString([(x_, z_), (x_ + nx_ * 9, z_ + nz_ * 9)]).buffer(3) if n_ in ('103', '85') else Point(x_, z_).buffer(3.4 if n_ in ('10', '23', '28') else 1.1) for n_, x_, z_, nx_, nz_, _ in SPOTS]); shapely.prepare(_sp); T = T[~shapely.contains_xy(_sp, T[:, 0], T[:, 2])]  # 문 앞 시설을 가리는 나무는 뺀다
# 걷는 자리의 가지: 비탈 아래에서 올라온 수관도 보행면 기준으로 잰다. 사람 키(2.2m)보다 낮게 걸리면 수관 밑을 올리고(종류 바이트의 윗자리 다섯 칸, 0.25m 단위), 그래도 안 되면 키를 키우거나 뺀다
_S = []
for w in ways:
    if not w['walk'] or w['bridge'] or w['t'].get('tunnel') == 'yes': continue
    q = shapely.LineString(w['c']); s_ = np.arange(0, q.length, .7); a, b = (shapely.get_coordinates(shapely.line_interpolate_point(q, np.clip(s_ + v, 0, q.length))) for v in (-.1, .1)); d_ = b - a; d_ /= np.hypot(*d_.T)[:, None] + 1e-9; _S += [(a + b) / 2 + np.c_[-d_[:, 1], d_[:, 0]] * w['w'] * o for o in (-.42, 0, .42)]
_S = np.concatenate(_S); _S = np.c_[_S, gf(_S[:, 0], _S[:, 1])]; _st = cKDTree(_S[:, :2]); _ki = T[:, 4].astype(int); _Y0 = {0: .30, 1: .20, 2: .42, 3: .27, 6: .13, 7: .24}; _R = {0: .37, 1: .235, 2: .29, 3: .42, 6: .20, 7: .37}; _f = np.linspace(0, 1, 41)
_pr = {0: _f**.55 * (1 - _f)**.42 * 1.72, 1: (1 - _f)**.62 * np.minimum(1, _f * 7 + .25), 2: 1 - _f * .7, 3: _f**.38 * (1 - _f)**.45 * 1.72, 6: (1 - _f)**.8, 7: _f**.42 * (1 - _f)**.5 * 1.8}; _B = {k: [next((_Y0[k] + (1 - _Y0[k]) * f - .09 for f, p in zip(_f, _pr[k]) if p * _R[k] * 1.45 >= r), 9.) for r in np.arange(0, .62, .01)] for k in _Y0}; _gone = np.zeros(len(T), bool); _nl = 0
for i in np.flatnonzero(_ki == 250):  # 퍼진 소나무의 수관은 통째로 조금 올린다
    x, y, z, h = T[i, :4]; j = _st.query_ball_point((x, z), .34 * h); d_ = float((_S[j, 2] + 2.2 - (y + .36 * h)).max()) if j else 0; T[i, 1] += min(max(d_, 0), .9); _gone[i] = d_ > 1.6
for i in np.flatnonzero(~np.isin(_ki & 7, (4, 5)) & (_ki < 8)):
    k = _ki[i]; x, y, z, h = T[i, :4]; j = _st.query_ball_point((x, z), min(.62, _R[k] * 1.45) * h * 1.1)
    if not j: continue
    r_ = np.hypot(_S[j, 0] - x, _S[j, 1] - z) / h / 1.1; b_ = np.maximum(np.array(_B[k])[np.minimum(61, (r_ * 100).astype(int))] * h, 2.05); need = _S[j, 2] + 2.35 - y; bad = (b_ < need) & (_S[j, 2] + .3 < y + h)
    if not bad.any(): continue
    c = float(need[bad].max()); T[i, 3] = min(max(h, c / .5), h * 1.3); _nl += 1
    if c > .56 * T[i, 3] or c > 7.4: _gone[i] = True
    else: T[i, 4] = k + 8 * math.ceil(c / .25)
_wp = unary_union([LY[k] for k in ('foot', 'side', 'ped', 'stair')]); shapely.prepare(_wp); _rk = unary_union([q.buffer(.35) for q in RACKS]); _bi = np.flatnonzero(_ki == 4); _bp = shapely.points(T[_bi][:, [0, 2]]); _bd = shapely.distance(_wp, _bp); _in = shapely.contains(_wp, _bp); _q = ~_in & (_bd < T[_bi, 3] * .44); T[_bi[_q], 3] = _bd[_q] / .44; _gone[_bi[(_q & (T[_bi, 3] < .42)) | (shapely.distance(_rk, _bp) < T[_bi, 3] * .44)]] = True; _gone |= shapely.contains(_rk, shapely.points(T[:, [0, 2]]))
log('가지 올림', _nl, '뺀 나무·덤불', int(_gone.sum()), '줄인 덤불', int(_q.sum())); T = T[~_gone]
np.savez(R + 'trees.npz', T=T.astype('f4')); np.savez(R + 'far.npz', **{f'{k}{i}': v for i, f_ in enumerate(FAR) for k, v in f_.items()}); pickle.dump(code, open(W + 'code.pkl', 'wb')); pickle.dump(lamps, open(W + 'lamps.pkl', 'wb'))
log('ground tris', len(P), 'paint tris', len(D), 'trees', len(T))
