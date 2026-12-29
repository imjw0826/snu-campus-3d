"""길·건물·땅 쓰임을 하나의 평면 분할로 만들고 높이를 매긴 지면 메시."""
from common import *
import pickle, time, shapely, collections, mapbox_earcut as earcut
import scipy.sparse as sp, scipy.sparse.linalg as sl
from shapely.geometry import Polygon, LineString, Point, box, MultiPolygon
from shapely.ops import unary_union, polygonize
from shapely import STRtree
from scipy.ndimage import map_coordinates, gaussian_filter, label, binary_dilation, distance_transform_edt
import contourpy
def find_contours(m, v): return [q[:, ::-1] for q in contourpy.contour_generator(z=np.ma.masked_invalid(m)).lines(v)]
from rasterio.features import rasterize
from rasterio.transform import from_origin, Affine
from rasterio.warp import reproject, Resampling
T0 = time.time(); log = lambda *a: print(f'[{time.time() - T0:5.1f}s]', *a, flush=True)
net = pickle.load(open(W + 'net.pkl', 'rb')); ways, BLD = net['ways'], net['buildings']; TOP = [b for b in BLD if not b['parent']]
dem = np.load(W + 'dem.npz'); H0 = dem['H']; ST0 = 2.5; hx0, hz0 = float(dem['x0']), float(dem['z0'])
base = lambda x, z: map_coordinates(H0, [(np.asarray(z) - hz0) / ST0, (np.asarray(x) - hx0) / ST0], order=1, mode='nearest')
exec(open(os.path.dirname(os.path.abspath(__file__)) + '/observed_surface.py').read())
region = box(X0, Z0, X1, Z1)
polys = lambda g: [q for q in getattr(g, 'geoms', [g]) if q.geom_type == 'Polygon' and q.area > .02] if not g.is_empty else []
clean = lambda g, e=.05: unary_union([q for q in polys(g.buffer(0).simplify(e))])
E = osm()
def area(pred):
    o = []
    for e in E:
        t = e.get('tags', {})
        if not pred(t, e): continue
        if e['type'] == 'way' and len(e['p']) > 3 and math.dist(e['p'][0], e['p'][-1]) < .1: o.append(Polygon(e['p']).buffer(0))
        elif e['type'] == 'relation':
            ln = [LineString(m['p']) for m in e['members'] if m.get('p') and len(m['p']) > 1]; q = list(polygonize(unary_union(ln)))
            inner = unary_union([p for p in polygonize(unary_union([LineString(m['p']) for m in e['members'] if m.get('p') and m.get('role') == 'inner' and len(m['p']) > 1]))]) if any(m.get('role') == 'inner' for m in e['members']) else Polygon()
            o.append(unary_union(q).difference(inner))
    return unary_union([g.intersection(region.buffer(60)) for g in o]) if o else Polygon()
# ---- 1. 면 ----
ground_ways = [w for w in ways if not w['bridge'] and w['t'].get('tunnel') != 'yes']
line = lambda w, cap='round': LineString(w['c']).buffer(w['w'] / 2, cap_style=cap, join_style='round', quad_segs=5)
bu = unary_union([b['poly'] for b in TOP]); bu_out = bu.buffer(.35, join_style='mitre')
passages = []
for w in ground_ways:
    L = LineString(w['c'])
    for b in TOP:
        if not L.intersects(b['poly']): continue
        for g in getattr(L.intersection(b['poly'].buffer(-.3)), 'geoms', [L.intersection(b['poly'].buffer(-.3))]):
            if g.is_empty or g.length < 1.5: continue
            a, z = sorted((L.project(Point(g.coords[0])), L.project(Point(g.coords[-1]))))
            if w['passage'] or w['type'] == 'steps' or (a > 1 and z < L.length - 1): passages.append((w, b, g))
keep_in = unary_union([g.buffer(w['w'] / 2 + .2, cap_style='square') .intersection(b['poly'].buffer(.6)) for w, b, g in passages]) if passages else Polygon()
solid = bu_out.difference(keep_in); log('passages', len(passages))
cars = [w for w in ground_ways if not w['walk']]
road = unary_union([line(w) for w in cars]); road = road.buffer(3.2, quad_segs=6).buffer(-3.2, quad_segs=6).difference(solid)
road = clean(unary_union([q for q in polys(road) if q.area > 12]))
steps = [w for w in ground_ways if w['type'] == 'steps']
stair = unary_union([line(w, 'flat') for w in steps]).difference(unary_union([solid, road]))
side = unary_union([line(w) for w in ground_ways if w['t'].get('footway') == 'sidewalk'])
both = unary_union([road, side]); fill = both.buffer(1.8).buffer(-1.8).difference(road)  # 차도와 보도 사이 좁은 틈은 보도로
side = unary_union([side, fill.intersection(side.buffer(4.2))])
ped = unary_union([line(w) for w in ground_ways if w['type'] in ('pedestrian',)] + [area(lambda t, e: t.get('area') == 'yes' and t.get('highway') in ('pedestrian', 'footway') and t.get('layer', '0') != '1')] + [Polygon(p) for p in PLAZA])
foot = unary_union([line(w) for w in ground_ways if w['type'] in ('footway', 'cycleway') and w['t'].get('footway') not in ('sidewalk', 'crossing')])
trail = unary_union([line(w) for w in ground_ways if w['type'] in ('path', 'track')])
no = unary_union([solid, road])
stair = clean(stair); no2 = unary_union([no, stair])
side = clean(side.difference(no2)); ped = clean(ped.difference(unary_union([no2, side]))); foot = clean(foot.difference(unary_union([no2, side, ped])))
def drop(g, a): return unary_union([q for q in polys(g) if q.area > a])
side, foot, ped = drop(side, 1.5), drop(foot, 1.5), drop(ped, 1.5)
water = area(lambda t, e: t.get('natural') == 'water' and t.get('water') in ('pond', 'lake')).difference(bu_out)
stream = area(lambda t, e: t.get('natural') == 'water' and t.get('water') == 'river' or t.get('waterway') == 'riverbank')
stream = unary_union([stream] + [LineString(e['p']).buffer(2.2) for e in E if e.get('tags', {}).get('waterway') == 'stream' and e['tags'].get('tunnel') is None and e['type'] == 'way'])
cor = unary_union([road, stair, side, ped, foot]); stream = clean(stream.difference(unary_union([cor.buffer(.5), bu_out]))); water = clean(water.difference(cor))
trail = clean(trail.difference(unary_union([cor, bu_out, water, stream])))
park = clean(area(lambda t, e: t.get('amenity') == 'parking' and e['type'] == 'way' and 'building' not in t).difference(unary_union([cor, bu_out])))
pitch = {k: area(lambda t, e, k=k: t.get('leisure') == 'pitch' and KIND(t, e) == k) for k in ('turf', 'sand', 'court')}
pitch['tartan'] = area(lambda t, e: t.get('leisure') == 'track')
sand = unary_union([area(lambda t, e: t.get('natural') == 'sand')] + [Polygon(p) for p in SAND])
occupied = unary_union([cor, bu_out, water, stream, trail])
layers = collections.OrderedDict(road=road, stair=stair, side=side, ped=ped, foot=foot, water=water, stream=stream, trail=trail)
flat = {}  # 평평하게 다듬을 면
for k, g in [('turf', pitch['turf']), ('court', pitch['court']), ('sandcourt', pitch['sand']), ('tartan', pitch['tartan']), ('sand', sand), ('park', park)]:
    g = clean(g.difference(occupied)); occupied = unary_union([occupied, g]); layers[k] = g; flat[k] = g
# ---- 2. 식생 ----
s2 = np.load(W + 'raw/s2.npz'); d = '20260531'; ref = lambda b: (s2[d + b].astype(float)); nd = (ref('nir') - ref('red')) / np.maximum(1, ref('nir') + ref('red'))
GX = 2.0; gw, gh = int((X1 - X0) / GX), int((Z1 - Z0) / GX)
from pyproj import Transformer
gx, gz = np.meshgrid(X0 + (np.arange(gw) + .5) * GX, Z0 + (np.arange(gh) + .5) * GX); lo, la = lonlat(gx, gz)
ux, uy = Transformer.from_crs(4326, 32652, always_xy=True).transform(lo, la); tt = s2['t']
nd2 = map_coordinates(nd, [(uy - tt[5]) / tt[4] - .5, (ux - tt[2]) / tt[0] - .5], order=3, mode='nearest')
chm = np.load(W + 'raw/chm.npy'); ct = eval(open(W + 'raw/chm.txt').read()); mx, my = Transformer.from_crs(4326, 3857, always_xy=True).transform(lo, la)
ch2 = map_coordinates(gaussian_filter(chm, 1.2), [(my - ct[5]) / ct[4] - .5, (mx - ct[2]) / ct[0] - .5], order=1, mode='nearest')
np.savez(W + 'veg.npz', nd=nd2.astype('f4'), ch=ch2.astype('f4'), step=GX)
def vec(mask, sig=1.1, thr=.5):
    m = gaussian_filter(mask.astype(float), sig); m = np.pad(m, 1); o = []
    r = [Polygon(np.c_[X0 + (q[:, 1] - .5) * GX, Z0 + (q[:, 0] - .5) * GX]).buffer(0) for q in find_contours(m, thr) if len(q) > 6]
    g = Polygon()
    for q in sorted(r, key=lambda q: -q.area): g = g.symmetric_difference(q)
    return g.simplify(.5)
camp = Polygon([f(p) for p in campus()[0]['boundary'][0]]).buffer(0) if (f := campus()[1]) else None
built = unary_union([bu, road, side, ped]); town = vec(nd2 < .30)
paved = unary_union([unary_union([bu, cor]).buffer(2.6).buffer(-2.6), vec((nd2 < .36) & (ch2 < 3)).buffer(-2).buffer(2)]).intersection(built.buffer(45))
wood = unary_union([area(lambda t, e: t.get('natural') == 'wood' or t.get('landuse') == 'forest'), vec(ch2 > 4.5)])
layers['paved'] = clean(paved.difference(occupied), .15); occupied = unary_union([occupied, layers['paved']])
layers['wood'] = clean(wood.difference(occupied), .25)
log('layers', {k: round(v.area) for k, v in layers.items()})
# ---- 3. 길 표면 높이 함수 ----
seg, info = [], []
for wi, w in enumerate(ways):
    if w['bridge'] or w['t'].get('tunnel') == 'yes': continue
    for a, b, ha, hb in zip(w['c'], w['c'][1:], w['h'], w['h'][1:]):
        if math.dist(a, b) > .02: seg.append((*a, *b, ha, hb)); info.append((w['w'] / 2, w['type'] == 'steps', w['type'] in ('path', 'track'), wi))
seg = np.array(seg); hw = np.array([i[0] for i in info]); isst = np.array([i[1] for i in info]); istr = np.array([i[2] for i in info]); segw = np.array([i[3] for i in info])
SL = shapely.linestrings(seg[:, :4].reshape(-1, 2, 2))
sets = {}
for name, m in dict(cor=~isst & ~istr, any=np.ones(len(seg), bool), stair=isst, road=~np.array([ways[i]['walk'] for i in segw])).items(): ix = np.flatnonzero(m); sets[name] = (ix, STRtree(SL[ix]))
def Hc(p, which='cor', margin=1.2, with_dist=False):
    """길 단면 높이: 폭 안에 있는 중심선들의 높이를 부드럽게 섞는다."""
    p = np.atleast_2d(p); ix, tr = sets[which]; P = shapely.points(p); num = np.zeros(len(p)); den = np.zeros(len(p))
    i, j = tr.query(P, predicate='dwithin', distance=float(hw[ix].max() + margin)); s = ix[j]
    ax, az, bx, bz, ha, hb = seg[s].T; vx, vz = bx - ax, bz - az; t = np.clip(((p[i, 0] - ax) * vx + (p[i, 1] - az) * vz) / (vx * vx + vz * vz), 0, 1)
    d = np.hypot(p[i, 0] - ax - t * vx, p[i, 1] - az - t * vz); r = hw[s] + margin; w = np.clip(1 - d / r, 0, None) ** 2 / (.04 + (d / r) ** 2); np.add.at(num, i, w * (ha + (hb - ha) * t)); np.add.at(den, i, w)
    bad = den < 1e-9; h = num / np.maximum(den, 1e-9)
    if bad.any():
        q, dd = tr.query_nearest(P[bad], return_distance=True, all_matches=False); s = ix[q[1]]; ax, az, bx, bz, ha, hb = seg[s].T; vx, vz = bx - ax, bz - az; pp = p[bad][q[0]]
        t = np.clip(((pp[:, 0] - ax) * vx + (pp[:, 1] - az) * vz) / (vx * vx + vz * vz), 0, 1); k = np.flatnonzero(bad); h[k[q[0]]] = ha + (hb - ha) * t
    return h
cross = [LineString(w['c']) for w in ground_ways if w['t'].get('footway') == 'crossing']
drive = [w for w in cars if w['t'].get('service') in ('driveway', 'parking_aisle')]
CT = STRtree(cross); KERB = .13
def lift(p):
    """보도 높이. 횡단보도 앞은 턱을 낮춘다."""
    p = np.atleast_2d(p); i, dd = CT.query_nearest(shapely.points(p), return_distance=True, all_matches=False); d = np.full(len(p), 99.); d[i[0]] = dd
    s = np.clip((d - 1.6) / 1.6, 0, 1); return KERB * s * s * (3 - 2 * s) + .015
# ---- 4. 땅 높이장: 길 높이에 맞물리고 급한 띠는 옹벽선으로 끊는다 ----
GS = 1.25; nx, nz = int((X1 - X0) / GS) + 1, int((Z1 - Z0) / GS) + 1; tf = Affine(GS, 0, X0 - GS / 2, 0, GS, Z0 - GS / 2)
ras = lambda g, touched=False: rasterize([(q, 1) for q in polys(g)] or [(Point(-9e5, 0).buffer(.1), 1)], (nz, nx), transform=tf, all_touched=touched).astype(bool)
Xg, Zg = np.meshgrid(X0 + np.arange(nx) * GS, Z0 + np.arange(nz) * GS)
corr = unary_union([road, side, ped, foot]); mc, ms, mb, mw = ras(corr), ras(stair), ras(solid), ras(water)
G0 = base(Xg, Zg); fix = np.full((nz, nx), np.nan)
q = mc; fix[q] = Hc(np.c_[Xg[q], Zg[q]]) + .1; q = ms & ~mc; fix[q] = Hc(np.c_[Xg[q], Zg[q]], 'stair')
q = ras(trail) & np.isnan(fix); fix[q] = Hc(np.c_[Xg[q], Zg[q]], 'any')
for k, g in flat.items():  # 운동장·주차장: 면마다 완만한 평면
    for a in polys(g):
        if a.area < 60: continue
        m = ras(a) & np.isnan(fix)
        if m.sum() < 9: continue
        x, z, h = Xg[m], Zg[m], G0[m]; A = np.c_[x - x.mean(), z - z.mean(), np.ones(m.sum())]
        for _ in range(4): r = h - A @ (cf := np.linalg.lstsq(A, h, rcond=None)[0]); ok = np.abs(r) < max(.4, 1.5 * np.std(r)); cf = np.linalg.lstsq(A[ok], h[ok], rcond=None)[0] if ok.sum() > 9 else cf
        lim = .012 if k != 'park' else .07; g_ = np.hypot(*cf[:2]); cf[:2] *= min(1, lim / max(g_, 1e-9)); fix[m] = A @ cf
WLEV = []
for a in polys(water):
    m = ras(a.buffer(3)) & ~ras(a); lvl = float(np.percentile(G0[m], 15)) - .5; lvl = POND.get(min(POND, key=lambda k: math.dist(k, a.centroid.coords[0])), lvl) if POND and min(math.dist(k, a.centroid.coords[0]) for k in POND) < 60 else lvl; WLEV.append((a, lvl))
    fix[ras(a.buffer(.8)) & np.isnan(fix)] = lvl + .35
def relax(G, fix, cutx, cutz, screen, lam):
    """(λ²·(−∇²) + s)(h − G)=0 을 끊긴 간선 cutx/cutz 를 빼고 푼다."""
    n = nz * nx; free = np.isnan(fix); idx = np.arange(n).reshape(nz, nx); wx = (~cutx) * 1.; wz = (~cutz) * 1.
    d0 = np.where(free, 0, np.nan_to_num(fix) - G); a, b, v = idx[:, :-1][wx > 0], idx[:, 1:][wx > 0], lam**2 / GS**2; c_, e_ = idx[:-1][wz > 0], idx[1:][wz > 0]
    I, J = np.r_[a, c_], np.r_[b, e_]; Lp = sp.csr_matrix((np.full(len(I), -v), (I, J)), (n, n)); Lp = Lp + Lp.T; deg = -np.asarray(Lp.sum(1)).ravel(); K = Lp + sp.diags(deg + screen.ravel())
    fr = np.flatnonzero(free.ravel()); kn = np.flatnonzero(~free.ravel()); K = K.tocsr()[fr]; b_ = -K[:, kn] @ d0.ravel()[kn]; Kf = K[:, fr]
    x, inf = sl.cg(Kf, b_, rtol=2e-4, maxiter=400, M=sp.diags(1 / Kf.diagonal())); d = d0.ravel().copy(); d[fr] = x; return G + d.reshape(nz, nx)
none = np.zeros((nz, nx - 1), bool), np.zeros((nz - 1, nx), bool)
screen = np.ones((nz, nx)); screen[mb] = .02
G1 = relax(G0, fix, *none, screen, 7.0); log('ground solved', nz, nx)
# 옹벽선: 캠퍼스 안의 좁고 급한 띠의 가운데
gy, gxg = np.gradient(gaussian_filter(G1, .8), GS); slope = np.hypot(gy, gxg); near = distance_transform_edt(~(ras(road) | ras(ped) | mb | ras(unary_union([side, foot])))) * GS < 14
steep = (slope > .72) & near & ~ras(road) & ~ms; lab, k = label(steep, np.ones((3, 3))); edt = distance_transform_edt(steep) * GS
size = np.bincount(lab.ravel()); rng = np.zeros(k + 1); 
from scipy.ndimage import maximum, minimum
ii = np.arange(1, k + 1); rng[1:] = maximum(G1, lab, ii) - minimum(G1, lab, ii); wide = np.zeros(k + 1); wide[1:] = maximum(edt, lab, ii); good = (rng > 1.3) & (size > 8) & (wide < 5.5); good[0] = False
band = good[lab]; bandd = binary_dilation(band, iterations=2); mid = G1 - gaussian_filter(G1, 4.0); mid[~bandd] = np.nan
wl = []; cutout = unary_union([corr.buffer(.9), stair.buffer(.6), water.buffer(1)]); shapely.prepare(cutout)
for q in find_contours(mid, 0):
    if len(q) < 5: continue
    L = LineString(np.c_[X0 + q[:, 1] * GS, Z0 + q[:, 0] * GS]).simplify(.6)
    L = L.difference(cutout)
    for g in getattr(L, 'geoms', [L]):
        if g.length > 5: wl.append(g)
wl = [g for g in getattr(unary_union(wl).difference(solid.buffer(-.5)), 'geoms', [])  if g.length > 4]; WLN = unary_union(wl); log('retaining lines', len(wl), 'length', round(WLN.length))
# 끊기: 격자 간선이 옹벽선을 넘으면 자른다
P0 = np.c_[Xg.ravel(), Zg.ravel()].reshape(nz, nx, 2); nearw = ras(WLN.buffer(2.2), True); cutx, cutz = none[0].copy(), none[1].copy(); prep = STRtree(wl)
for cut, A, B, m in ((cutx, P0[:, :-1], P0[:, 1:], nearw[:, :-1]), (cutz, P0[:-1], P0[1:], nearw[:-1])):
    r = np.argwhere(m); L = shapely.linestrings(np.stack([A[m], B[m]], 1)); hit = np.unique(prep.query(L, predicate='intersects')[0]); r = r[hit]; cut[r[:, 0], r[:, 1]] = True
# 급한 띠 안에서는 등고선 값을 놓아 주어 위아래 단이 각각 펴지게 한다
G2in = G1.copy(); hole = binary_dilation(band, iterations=1) & nearw | (band)
sc2 = np.ones((nz, nx)); 
lap_fix = np.where(np.isnan(fix), np.nan, fix); keepv = ~hole & ~mb
F2 = np.where(keepv, G1, lap_fix); F2[ras(road) | mc | ms] = fix[ras(road) | mc | ms] if False else F2[ras(road) | mc | ms]
G2 = relax(np.where(np.isnan(F2), 0, 0) + G1, F2, cutx, cutz, np.full((nz, nx), 1e-3), 1.0)
# relax는 G1에서의 편차를 풀므로, 띠 안에서는 절대 높이를 라플라스로 다시 푼다
G2 = relax(np.zeros_like(G1), F2, cutx, cutz, np.full((nz, nx), 1e-5), 1.0); log('terraced')
np.savez(W + 'ground.npz', G=G2.astype('f4'), G1=G1.astype('f4'), step=GS)
pickle.dump(dict(layers=layers, walls=wl, solid=solid, passages=[(w['id'], b['id'], list(g.coords), w['w'], w['type']) for w, b, g in passages], water=WLEV, camp=camp), open(W + 'layers.pkl', 'wb'))
# ---- 5. 평면 분할 ----
band_poly = WLN.buffer(.22, cap_style='flat', join_style='mitre').difference(unary_union([corr, stair, solid, water]))
tread_lines, tread = [], []
for wi, w in enumerate(ways):
    if w['type'] != 'steps' or w['bridge'] or w['t'].get('tunnel') == 'yes': continue
    L = LineString(w['c']); own = LineString(w['c']).buffer(w['w'] / 2, cap_style='flat').intersection(stair)
    if own.is_empty or L.length < .6: continue
    ss = np.r_[0, np.cumsum([math.dist(a, b) for a, b in zip(w['c'], w['c'][1:])])]; inside = [s for s in np.arange(.05, L.length, .1) if stair.contains(L.interpolate(s))]
    if not inside: continue
    s0, s1 = inside[0] - .05, inside[-1] + .05; h0, h1 = np.interp([s0, s1], ss, w['h']); k = max(1, int(round(abs(h1 - h0) / .155)))
    if (s1 - s0) / k > .9: k = max(1, int(abs(h1 - h0) / .11)); 
    cuts = [s0 + (s1 - s0) * i / k for i in range(1, k)]
    for s in cuts:
        p, q = L.interpolate(max(0, s - .05)), L.interpolate(min(L.length, s + .05)); l = math.dist(p.coords[0], q.coords[0]) or 1; nx_, nz_ = -(q.y - p.y) / l, (q.x - p.x) / l; c_ = L.interpolate(s); r = w['w'] / 2 + .05
        tread_lines.append(LineString([(c_.x - nx_ * r, c_.y - nz_ * r), (c_.x + nx_ * r, c_.y + nz_ * r)]))
    tread.append((L, s0, s1, h0, h1, k, wi))
edges = [region.boundary] + [g.boundary for g in layers.values() if not g.is_empty] + [solid.boundary, band_poly.boundary]
hard = unary_union([bu, cor, layers['paved']]).buffer(10); hp = [q for q in polys(hard)]; ht = STRtree(hp); wood_near = built.buffer(160); wt = STRtree(polys(wood_near))
def quad():
    cells = [(x, z, 32.) for x in np.arange(X0, X1, 32) for z in np.arange(Z0, Z1, 32)]; out = []
    while cells:
        b = shapely.box([c[0] for c in cells], [c[1] for c in cells], [c[0] + c[2] for c in cells], [c[1] + c[2] for c in cells]); s = cells[0][2]
        h = np.zeros(len(cells), bool); h[np.unique(ht.query(b, predicate='intersects')[0])] = True; m = np.zeros(len(cells), bool); m[np.unique(wt.query(b, predicate='intersects')[0])] = True
        nxt = []
        for c, hh, mm in zip(cells, h, m):
            if s > 16 or (s > 8 and mm) or (s > 4 and hh): nxt += [(c[0] + i * s / 2, c[1] + j * s / 2, s / 2) for i in (0, 1) for j in (0, 1)]
            else: out.append(c)
        cells = nxt
    return out
Q = quad(); GL = set()
for x, z, s in Q:
    for a in (0, 1):
        for i in range(int(s // 4)): GL.add((x + 4 * i, z + a * s, 0)); GL.add((x + a * s, z + 4 * i, 1))
GL = [LineString([(x, z), (x + 4, z)] if k == 0 else [(x, z), (x, z + 4)]) for x, z, k in GL if X0 <= x <= X1 and Z0 <= z <= Z1]
TL = unary_union(tread_lines).intersection(stair) if tread_lines else Polygon()
# 큰 칸(8·16m)의 변은 4m 조각으로 잘려 있어도 polygonize가 이어 준다
arr = shapely.unary_union(np.array(edges + [TL] + GL, dtype=object), grid_size=.01); log('noded')
faces = [q for q in polygonize(arr) if q.area > 2e-4]; log('faces', len(faces))
faces = np.array(faces, dtype=object); rep = shapely.point_on_surface(faces); FX, FZ = shapely.get_x(rep), shapely.get_y(rep)
cls = np.full(len(faces), 'grass', dtype=object)
def mark(g, name):
    if g.is_empty: return
    t = STRtree(polys(g)); i, j = t.query(rep, predicate='intersects'); cls[i] = name
for k in ['wood', 'paved', 'park', 'sand', 'tartan', 'sandcourt', 'court', 'turf', 'trail', 'stream', 'water', 'foot', 'ped', 'side', 'stair', 'road']: mark(layers[k], k)
mark(band_poly, 'wall'); mark(solid, 'building'); m = (FX < X0) | (FX > X1) | (FZ < Z0) | (FZ > Z1); cls[m] = 'building'
print(collections.Counter(cls))
# ---- 6. 꼭짓점 높이 ----
faces, cls, rep = faces[cls != 'building'], cls[cls != 'building'], rep[cls != 'building']
grp = np.where(cls == 'road', 0, np.where(np.isin(cls, ['side', 'ped', 'foot']), 1, np.where(cls == 'stair', 3, np.where(cls == 'water', 4, 2)))).astype(int); tid = np.zeros(len(faces), int); tval = {}
si = np.flatnonzero(cls == 'stair'); best = np.full(len(si), 1e9); TV = np.zeros(len(si))
for ti, (L, s0, s1, h0, h1, k, wi) in enumerate(tread):
    b = L.buffer(ways[wi]['w'] / 2 + .3).bounds; 
    for n, i in enumerate(si):
        p = rep[i]
        if not (b[0] <= p.x <= b[2] and b[1] <= p.y <= b[3]): continue
        d = L.distance(p)
        if d < best[n] - 1e-6 and d <= ways[wi]['w'] / 2 + .3:
            s = min(k - 1, max(0, int((L.project(p) - s0) / (s1 - s0) * k))); best[n] = d; tid[i] = ti * 1000 + s + 1; up_ = h1 > h0; TV[n] = h0 + (h1 - h0) * ((s + (1 if up_ else 0)) / k)
for n, i in enumerate(si):
    if best[n] > 1e8: grp[i] = 1  # 주인 없는 계단 조각은 보행면으로
    else: tval[tid[i]] = TV[n]
gfield = lambda x, z: map_coordinates(G2, [(z - Z0) / GS, (x - X0) / GS], order=1, mode='nearest')
V, key, tri, tcls, tgrp = [], {}, [], [], []; code = {n: i for i, n in enumerate(['road', 'side', 'ped', 'foot', 'stair', 'paved', 'park', 'grass', 'wood', 'trail', 'sand', 'tartan', 'turf', 'court', 'sandcourt', 'wall', 'water', 'stream', 'kerb', 'retain', 'riser'])}
edge = {}
for fi, q in enumerate(faces):
    r = [np.array(q.exterior.coords)[:-1]] + [np.array(h.coords)[:-1] for h in q.interiors]; p = np.concatenate(r); ix = []
    for x, z in p:
        k = (int(round(x * 100)), int(round(z * 100)), grp[fi], tid[fi])
        if k not in key: key[k] = len(V); V.append((x, z, grp[fi], tid[fi]))
        ix.append(key[k])
    t = earcut.triangulate_float64(p, np.cumsum([len(a) for a in r]).astype('u4')).reshape(-1, 3)
    for a, b, c_ in t:
        A, B, C = p[a], p[b], p[c_]; cr = (B[0] - A[0]) * (C[1] - A[1]) - (B[1] - A[1]) * (C[0] - A[0])
        if abs(cr) < 1e-7: pass
        tri.append((ix[a], ix[c_], ix[b]) if cr > 0 else (ix[a], ix[b], ix[c_])); tcls.append(code[cls[fi]]); tgrp.append(fi)
    o = 0
    for a in r:
        for i in range(len(a)):
            u, v = ix[o + i], ix[o + (i + 1) % len(a)]; ku, kv = (V[u][0], V[u][1]), (V[v][0], V[v][1]); ku = (round(ku[0], 2), round(ku[1], 2)); kv = (round(kv[0], 2), round(kv[1], 2)); e = (min(ku, kv), max(ku, kv)); edge.setdefault(e, []).append((fi, u, v, ku < kv))
        o += len(a)
V = np.array(V); g = V[:, 2].astype(int); XY = V[:, :2]; Y = np.zeros(len(V)); log('verts', len(V), 'tris', len(tri))
m = g == 0; Y[m] = Hc(XY[m]); m = g == 1; Y[m] = Hc(XY[m]) + lift(XY[m]); m = g == 3; Y[m] = [tval[int(t)] for t in V[m, 3]]
m = g == 4
for a, l in WLEV: q_ = m.copy(); q_[m] = shapely.dwithin(a, shapely.points(XY[m]), .1); Y[q_] = l
m = g == 2; P = XY[m].copy()
if wl:  # 옹벽선 양쪽은 각자의 단에서 값을 읽는다
    i, dd = prep.query_nearest(shapely.points(P), max_distance=2.0, return_distance=True, all_matches=False); L = np.array(wl, dtype=object)[i[1]]; s = shapely.line_locate_point(L, shapely.points(P[i[0]])); q_ = shapely.line_interpolate_point(L, s); n_ = P[i[0]] - np.c_[shapely.get_x(q_), shapely.get_y(q_)]; l = np.hypot(*n_.T); ok = (l > .05) & (s > .01) & (s < shapely.length(L) - .01); P[i[0][ok]] += n_[ok] / l[ok, None] * np.clip(1.9 - l[ok], 0, None)[:, None]
Y[m] = gfield(P[:, 0], P[:, 1])
# 맞닿은 면끼리 붙이기: 땅은 길 가장자리 높이에 맞추고, 차이가 크면 옹벽으로 남긴다
at = collections.defaultdict(dict)
for i, (x, z, a, t) in enumerate(V): at[(round(x, 2), round(z, 2))].setdefault(int(a), []).append(i)
raw = Y.copy(); snapped = 0
for q_, d_ in at.items():
    if 2 not in d_: continue
    j = d_[2][0]; ref = None
    if 1 in d_: ref = raw[d_[1][0]]
    elif 0 in d_: ref = raw[d_[0][0]] + float(lift(np.array(q_))[0])
    elif 3 in d_: r_ = [raw[i] for i in d_[3]]; ref = float(np.clip(raw[j], min(r_), max(r_) + .1)) if min(r_) - .45 < raw[j] < max(r_) + .45 else None
    elif 4 in d_: ref = max(raw[j], raw[d_[4][0]] + .3)
    if ref is not None and (abs(raw[j] - ref) < .6 or 4 in d_): Y[j] = ref; snapped += 1
log('snapped', snapped)
# ---- 7. 수직면(연석·챌판·옹벽) ----
VQ = []
for e, L in edge.items():
    if len(L) != 2: continue
    (f1, u1, v1, d1), (f2, u2, v2, d2) = L
    if u1 == u2 and v1 == v2 or u1 == v2 and v1 == u2: continue
    a1, b1 = (u1, v1) if d1 else (v1, u1); a2, b2 = (u2, v2) if d2 else (v2, u2); da, db = Y[a1] - Y[a2], Y[b1] - Y[b2]
    if abs(da) < .004 and abs(db) < .004: continue
    VQ.append((a1, b1, a2, b2, max(abs(da), abs(db)), f1, f2))
log('vertical quads', len(VQ)); vq = np.array(VQ); a_, b_ = XY[vq[:, 0].astype(int)], XY[vq[:, 1].astype(int)]; d_ = b_ - a_; d_ /= np.hypot(*d_.T)[:, None] + 1e-12; md = (a_ + b_) / 2
# n = d × y 방향(= (-dz, dx))으로 살짝 옮긴 점이 첫째 면 안이면 +1
vside = np.where(shapely.intersects(faces[vq[:, 5].astype(int)], shapely.points(md + np.c_[-d_[:, 1], d_[:, 0]] * 2e-3)), 1, -1)
np.savez(W + 'mesh.npz', V=np.c_[XY, Y], g=g, tid=V[:, 3], tri=np.array(tri), tcls=np.array(tcls), VQ=np.array(VQ), fcls=np.array([code[c_] for c_ in cls]), vside=vside, frep=np.c_[shapely.get_x(rep), shapely.get_y(rep)]); pickle.dump(code, open(W + 'code.pkl', 'wb')); log('done')
