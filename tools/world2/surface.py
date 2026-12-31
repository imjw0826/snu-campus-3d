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
for f_ in ('observed.py', 'observed_surface.py'): exec(open(os.path.dirname(os.path.abspath(__file__)) + '/' + f_).read().replace('WIDTH.update({', 'WIDTH = dict({'))
TIERS += [(p, w_[4], 'retain') for p, w_ in zip(WELLP, WELL)] + [(p, y, 'timber') for p, y in TIMBER] + [(q['p'], q['y'], q['c']) for q in PODIUM] + [(p, y, 'grass') for p, y in PLANT] + [([(c[0] + r * math.cos(a), c[1] + r * math.sin(a)) for a in np.linspace(0, 2 * math.pi, 40)[:-1]], y, 'grass') for c, r, y in ROUND] + TIER19; POND += POND19; FLAT += [(f'pad{n}', p, y) for p, y, n in net['pads'] + net['aprons']]
FLATP = [(Polygon(p).buffer(0), y) for _, p, y in FLAT]; TIERP = [(Polygon(p).buffer(0), y) for p, y, _ in TIERS]; LAWNP = [(Polygon(p).buffer(0), *q) for p, *q in LAWNS]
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
def Hc(p, which='cor', margin=1.6, soft=False):
    """길 단면 높이: 폭 안에 있는 중심선들의 높이를 부드럽게 섞는다."""
    p = np.atleast_2d(p); ix, tr = sets[which]; P = shapely.points(p); num = np.zeros(len(p)); den = np.zeros(len(p))
    i, j = tr.query(P, predicate='dwithin', distance=float(hw[ix].max() + margin)); s = ix[j]
    ax, az, bx, bz, ha, hb = seg[s].T; vx, vz = bx - ax, bz - az; t = np.clip(((p[i, 0] - ax) * vx + (p[i, 1] - az) * vz) / (vx * vx + vz * vz), 0, 1)
    d = np.hypot(p[i, 0] - ax - t * vx, p[i, 1] - az - t * vz); r = hw[s] + margin; w = np.clip(1 - d / r, 0, None) ** 2 / (.04 + (d / r) ** 2); np.add.at(num, i, w * (ha + (hb - ha) * t)); np.add.at(den, i, w)
    bad = den < 1e-3; h = num / np.maximum(den, 1e-9)
    if soft: h[bad] = np.nan; return (h, den) if soft == 2 else h
    if bad.any():
        q, dd = tr.query_nearest(P[bad], return_distance=True, all_matches=False); s = ix[q[1]]; ax, az, bx, bz, ha, hb = seg[s].T; vx, vz = bx - ax, bz - az; pp = p[bad][q[0]]
        t = np.clip(((pp[:, 0] - ax) * vx + (pp[:, 1] - az) * vz) / (vx * vx + vz * vz), 0, 1); k = np.flatnonzero(bad); h[k[q[0]]] = ha + (hb - ha) * t
    return h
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
def level(raw, closed, tol=.8):
    """메운 자리(closed − raw)에서 가장자리 높이가 서로 다르면 메우지 않는다. 높이가 다른 두 길이 한 면으로 붙는 것을 막는다."""
    keep = []
    for q in polys(closed.difference(raw).buffer(-.02).buffer(.03)):
        p = np.array([q.exterior.interpolate(t).coords[0] for t in np.arange(0, q.exterior.length, .7)])
        if len(p) and np.ptp(Hc(p, 'road' if tol < .9 else 'cor')) < tol: keep.append(q)
    return unary_union([raw] + keep)
cars = [w for w in ground_ways if not w['walk']]
ends_ = collections.Counter(n for w in cars for n in w['nodes']); round_, bollard = [], []
walkn = {n for w in ground_ways if w['walk'] and w['type'] != 'path' for n in w['nodes']}
for w in cars:  # 막다른 찻길의 끝은 반원이 아니라 반듯하게 자르고, 보행 광장으로 이어지면 차단봉을 세운다
    for e, n in ((0, w['nodes'][0]), (-1, w['nodes'][-1])):
        if ends_[n] > 1 or not region.contains(Point(w['c'][e])): continue
        p = np.array(w['c'][e]); d = p - np.array(w['c'][1 if e == 0 else -2]); d /= np.hypot(*d) + 1e-9; m_ = np.array([-d[1], d[0]]); r = w['w'] / 2 + .3; round_.append(Polygon([p + m_ * r, p + m_ * r + d * r * 1.2, p - m_ * r + d * r * 1.2, p - m_ * r]))
        if n in walkn: bollard += [(p + d * .45 + m_ * o).tolist() for o in np.arange(-w['w'] / 2 + .5, w['w'] / 2, 1.6)]
road = unary_union([line(w) for w in cars]).difference(unary_union(round_)); road = unary_union([road] + [Polygon(p).buffer(0) for p in JUNCTION]); road = level(road, road.buffer(3.2, quad_segs=6).buffer(-3.2, quad_segs=6)).difference(solid).difference(unary_union([Polygon(p).buffer(0) for p in ISLES] + [Polygon(p).buffer(0) for p, _, _ in net['aprons']]))  # 문 앞 참은 차도에서 뗀다
road = clean(unary_union([q for q in polys(road) if q.area > 12]))
steps = [w for w in ground_ways if w['type'] == 'steps']
# 계단 규칙: 계단은 제 폭을 온전히 가진다. 옆길과 만나는 자리는 폭 전체가 평평한 참이 되고, 찻길이나 길 끝과 겹치는 자리는 디딤판을 물려 참으로 받는다
from shapely.ops import substring
def across(L, s, r):
    a, b = L.interpolate(max(0, s - .05)), L.interpolate(min(L.length, s + .05)); l = math.dist(a.coords[0], b.coords[0]) or 1; nx_, nz_ = -(b.y - a.y) / l, (b.x - a.x) / l; c_ = L.interpolate(s); return LineString([(c_.x - nx_ * r, c_.y - nz_ * r), (c_.x + nx_ * r, c_.y + nz_ * r)])
def stairs_():
    WK = [w for w in ground_ways if w['type'] in ('footway', 'pedestrian', 'cycleway')]; WKT = STRtree([LineString(w['c']) for w in WK]); shapely.prepare(road); RUNS, band, LANDP, OPEN, give, LE = {}, [], [], [], [], []; flat_ = unary_union([p for p, _ in FLATP + TIERP]); shapely.prepare(flat_)
    for w in steps:
        L = LineString(w['c']); r = w['w'] / 2; n = max(1, int(L.length / .1)); st = (np.arange(n) + .5) * L.length / n; ss = np.r_[0, np.cumsum([math.dist(a, b) for a, b in zip(w['c'], w['c'][1:])])]; hw_ = lambda s: float(np.interp(s, ss, w['h'])); ac = np.array([across(L, s, r) for s in st]); rise = abs(w['h'][-1] - w['h'][0])
        rd = shapely.length(shapely.intersection(ac, road)) > .12; lo, hi = 0., L.length; body = line(w, 'flat'); own_ = w['t'].get('flights') or w['t'].get('bench')
        if rd.any() and not rd.all():  # 찻길이 양 끝을 먹은 만큼
            k = 0
            while k < n and rd[k:k + 4].any(): k += 1
            lo = st[k] - .05 if k and k < n else 0.; k = n
            while k > 0 and rd[max(0, k - 4):k].any(): k -= 1
            hi = st[k - 1] + .05 if 0 < k < n else L.length
            if hi - lo < max(.6, rise * 1.2): lo, hi = 0., L.length
        room = max(0., (hi - lo) - rise / .56); mid = []
        for i in WKT.query(L, predicate='dwithin', distance=.05):
            q = WK[i]; P = LineString(q['c']); x_ = L.intersection(P)
            if x_.is_empty: x_ = Point(min(q['c'], key=lambda c: L.distance(Point(c))))
            if x_.length > 1: continue
            for v in getattr(x_, 'geoms', [x_]):
                s = L.project(v.centroid); sp = P.project(v.centroid); qs = np.r_[0, np.cumsum([math.dist(a, b) for a, b in zip(q['c'], q['c'][1:])])]
                if abs(float(np.interp(sp, qs, q['h'])) - hw_(s)) > .35: continue
                end = s < .3 or s > L.length - .3; half = q['w'] / 2 if end else min(q['w'] / 2, 1.3); near_ = substring(P, max(0, sp - r - 5), min(P.length, sp + r + 5)); strip = near_.buffer(half + .1, cap_style='flat'); hit = shapely.length(shapely.intersection(ac, strip)) > .12; j = min(n - 1, int(s / L.length * n)); a = b = j
                if end and not hit[max(0, j - 3):j + 4].any(): continue
                while a > 0 and hit[max(0, a - 3):a].any(): a -= 1
                while b < n - 1 and hit[b + 1:b + 4].any(): b += 1
                a, b = st[a] - .05, st[b] + .05; cap = half * 1.25 + .2; a, b = max(a, s - cap), min(b, s + cap); mid.append([a, b, s, end, near_.buffer(half + .05, cap_style='flat'), (near_, q['w'])])
        want = sum(b - a for a, b, *_ in mid); f = min(1., room / want) if want > 0 else 1.
        if own_: mid = []
        M_ = []
        q_e = {0: 0., 1: 0.}
        for a, b, s, end, strip, (near_, q_w) in sorted(mid, key=lambda v: v[2]):
            if end:
                e = int(s > .3); P0_, P1_ = (L.interpolate(v) for v in ((.3, 0) if e == 0 else (L.length - .3, L.length))); q_e[e] = max(q_e[e], q_w)
                if flat_.contains(Point(2 * P1_.x - P0_.x, 2 * P1_.y - P0_.y)): OPEN.append(near_.buffer(q_w / 2 + .15, cap_style='flat')); continue  # 마당이나 데크에 닿는 끝은 이미 평평하다
            if not end: f_ = max(f, min(1., .9 / (b - a))); a, b = s - (s - a) * f_, s + (b - s) * f_; give.append(strip.difference(body)); M_.append([a, b, [s]])
            elif s < .3: b = max(lo, b * f); lo = max(lo, b); give.append(strip)
            else: a = L.length - (L.length - a) * f; hi = min(hi, a); give.append(strip)
            OPEN.append(near_.buffer(q_w / 2 + .15, cap_style='flat'))
        m2 = []
        for a, b, s in M_:
            if a < lo + .5: lo = max(lo, b); continue
            if b > hi - .5: hi = min(hi, a); continue
            if m2 and a - m2[-1][1] < .5: m2[-1][1] = max(b, m2[-1][1]); m2[-1][2] += s
            else: m2.append([a, b, s])
        for e in (0, 1):  # 찻길 가에서 시작하는 계단은 연석 앞에 폭 전체의 참을 둔다
            s = hi if e else lo
            if not own_ and road.distance(L.interpolate(s)) < .35 and not (rd.all()): g_ = min(1.1, max(0., (hi - lo) - rise / .56) * .6); lo, hi = (lo, hi - g_) if e else (lo + g_, hi)
        for e, s in ((0, lo), (1, hi)):  # 양 끝: 길이 비스듬히 만나도 계단은 직각으로 끝나고, 그 밖은 폭 전체가 한 높이인 참이다
            P1_, P0_ = (L.interpolate(v) for v in ((0, .1) if e == 0 else (L.length, L.length - .1))); d_ = np.array([P1_.x - P0_.x, P1_.y - P0_.y]); d_ /= np.hypot(*d_) + 1e-9; m_ = np.array([-d_[1], d_[0]]); p_ = np.array([P1_.x, P1_.y]); x__ = min(1.2, max(.7, q_e[e] / 2)) if q_e[e] else .3 if any(LineString(t_['c']).distance(P1_) < .1 for t_ in ground_ways if t_['type'] in ('path', 'track')) else 1.0  # 산길은 비탈째 닿는다
            in_ = substring(L, *((0, s) if e == 0 else (s, L.length))).buffer(r, cap_style='flat', join_style='mitre') if (s if e == 0 else L.length - s) > .02 else Polygon(); LE.append([w['id'], e, in_, Polygon([p_ + m_ * r - d_ * .01, p_ + m_ * r + d_ * x__, p_ - m_ * r + d_ * x__, p_ - m_ * r - d_ * .01]), np.array(across(L, s, r * .9).coords), s, bool(own_)])
        hs_ = [hw_(0) if lo > 0 else w['h'][0]] + [v for a, b, s in m2 for v in [hw_(float(np.mean(s)))] * 2] + [w['h'][-1]]; at_ = [lo] + [v for a, b, _ in m2 for v in (a, b)] + [hi]
        for e, s in ((0, lo), (-1, hi)):  # 찻길에 물린 끝은 찻길 높이에서 시작한다
            if (s > 0 if e == 0 else s < L.length) and road.distance(L.interpolate(s)) < r + .3: v = Hc(np.array(across(L, s, r).coords), 'road', soft=True); hs_[e] = float(np.nanmean(v)) + .1 if np.isfinite(v).any() else hw_(s)
        RUNS[w['id']] = [(at_[2 * i], at_[2 * i + 1], hs_[2 * i], hs_[2 * i + 1]) for i in range(len(at_) // 2)]; band.append(body)
        for a, b, s in m2: LANDP.append((substring(L, a, b).buffer(r + .03, cap_style='flat', join_style='mitre'), hw_(float(np.mean(s)))))
    runs_ = unary_union([substring(LineString(w['c']), min(v[0] for v in RUNS[w['id']]), max(v[1] for v in RUNS[w['id']])).buffer(w['w'] / 2, cap_style='flat') for w in steps]); wet_ = area(lambda t, e: t.get('natural') == 'water'); ends_ = []
    for id_, e, in_, out_, ac_, s, own_ in LE:
        lo_ = []  # 곁을 지나는 높이가 다른 길은 참에 끼우지 않는다
        h_ = float(np.nanmean(Hc(ac_, 'stair')))
        for w in ground_ways:
            if w['type'] == 'steps' or not (q := LineString(w['c'])).dwithin(out_, w['w'] / 2 + .5): continue
            c_ = q.interpolate(q.project(out_.centroid)); ss = np.r_[0, np.cumsum([math.dist(a, b) for a, b in zip(w['c'], w['c'][1:])])]
            if abs(float(np.interp(q.project(c_), ss, w['h'])) - h_) > .45: lo_.append(q.buffer(w['w'] / 2 + .4))
        out_ = out_.difference(unary_union(lo_)) if lo_ else out_
        g_ = unary_union([in_ if own_ else in_.buffer(0), out_.difference(unary_union([flat_, wet_]))]).difference(unary_union([solid, road, runs_])).buffer(-.02, join_style='mitre').buffer(.02, join_style='mitre'); g_ = unary_union([q for q in polys(g_) if q.area > .25 and q.distance(LineString(ac_)) < 1.6 + (in_.area / 2)])
        if not g_.is_empty: ends_.append([id_, e, in_, g_, ac_])
    ENDG = unary_union([in_ for _, _, in_, *_ in LE if not in_.is_empty] or [Polygon()]).difference(runs_); stair = unary_union(band).difference(unary_union([solid, road])).difference(ENDG); print('계단 참', len(LANDP), '끝 참', len(ends_), '끝 물림', sum(v[0][0] > .1 or v[-1][1] < LineString(w['c']).length - .1 for w in steps for v in [RUNS[w['id']]]))
    return stair, RUNS, LANDP, OPEN, ends_, ENDG
stair, RUNS, LANDP, OPEN, ENDS, ENDG = stairs_(); LANDE = unary_union([q[3] for q in ENDS]); shapely.prepare(LANDE)
for w in ground_ways:  # 찻길에 붙어 나란한 보행로는 보도로 본다(한 폭에서 재질이 갈리지 않게)
    if w['type'] == 'footway' and w['t'].get('footway') not in ('sidewalk', 'crossing'):
        L = LineString(w['c'])
        if L.length > 15 and L.intersection(road.buffer(w['w'] / 2 + 2)).length > .65 * L.length: w['t'] = {**w['t'], 'footway': 'sidewalk'}
side = unary_union([line(w) for w in ground_ways if w['t'].get('footway') == 'sidewalk'])
both = unary_union([road, side]); fill = level(both, both.buffer(1.8).buffer(-1.8), .9).difference(road)  # 차도와 보도 사이 좁은 틈은 보도로
side = unary_union([side, fill.intersection(side.buffer(4.2))])
yard = unary_union([Polygon(p) for p in PLAZA] + [p for p, _ in FLATP] + [area(lambda t, e: t.get('area') == 'yes' and t.get('highway') in ('pedestrian', 'footway') and t.get('layer', '0') != '1')]).difference(oval(ST_R + 6 * ST_W + .55)); ped = unary_union([yard] + [line(w) for w in ground_ways if w['type'] in ('pedestrian',)])
side = side.difference(yard)  # 광장 안에는 보도 띠를 그리지 않는다
foot = unary_union([line(w) for w in ground_ways if w['type'] in ('footway', 'cycleway') and w['t'].get('footway') not in ('sidewalk', 'crossing')])
trail = unary_union([line(w) for w in ground_ways if w['type'] in ('path', 'track')])
no = unary_union([solid, road])
stair = clean(stair); STAIR0 = stair; tier = clean(unary_union([p for p, _ in TIERP]).difference(unary_union([no, stair, LANDE]))); stair = unary_union([stair, tier]); no2 = unary_union([no, stair])
side = clean(side.difference(no2)); ped = clean(ped.difference(unary_union([no2, side]))); foot = clean(foot.difference(unary_union([no2, side, ped])))
for _, _, _, q, _ in ENDS:  # 끝 참은 맞닿은 길의 재질을 그대로 잇는다
    n_ = q.buffer(.3); a_ = [n_.intersection(g).area for g in (side, ped, foot)]; k = int(np.argmax(a_)) if max(a_) > .05 else 2; q = q.difference(no2); side, ped, foot = (unary_union([g, q]) if i == k else g.difference(q) for i, g in enumerate((side, ped, foot)))
U_ = unary_union([road, stair, side, ped, foot]); gap = clean(level(U_, U_.buffer(.42, join_style='mitre').buffer(-.42, join_style='mitre'), .5).difference(unary_union([U_, solid])), .01)  # 포장 사이의 실틈
near_side = unary_union([q for q in polys(gap) if q.buffer(.05).intersects(side)]); side = clean(unary_union([side, near_side.buffer(.02)]).difference(unary_union([no2, ped]))); foot = clean(unary_union([foot, gap.difference(near_side).buffer(.02)]).difference(unary_union([no2, side, ped])))
def drop(g, a): return unary_union([q for q in polys(g) if q.area > a or q.intersects(LANDE)])
side, foot, ped = drop(side, 1.5), drop(foot, 1.5), drop(ped, 1.5)
water = area(lambda t, e: t.get('natural') == 'water' and t.get('water') in ('pond', 'lake')); pond = unary_union([Polygon(np.array(p)).buffer(2.2, join_style='round').buffer(-4.4).buffer(2.2) for p, _ in POND]); water = unary_union([q for q in polys(water) if not q.intersects(pond)] + [pond]).difference(bu_out)
stream = area(lambda t, e: t.get('natural') == 'water' and t.get('water') == 'river' or t.get('waterway') == 'riverbank')
stream = unary_union([stream] + [LineString(e['p']).buffer(2.2) for e in E if e.get('tags', {}).get('waterway') == 'stream' and e['tags'].get('tunnel') is None and e['type'] == 'way'])
cor = unary_union([road, stair, side, ped, foot]); stream = clean(stream.difference(unary_union([cor.buffer(.5), bu_out]))); water = clean(water.difference(cor))
trail = clean(unary_union([trail] + [Polygon(p).buffer(0) for p in SOIL]).difference(unary_union([cor, bu_out, water, stream, area(lambda t, e: t.get('amenity') == 'parking' and e['type'] == 'way')])))
park = clean(area(lambda t, e: t.get('amenity') == 'parking' and e['type'] == 'way' and 'building' not in t).difference(unary_union([cor, bu_out])))
pitch = {k: area(lambda t, e, k=k: t.get('leisure') == 'pitch' and e['id'] not in NOPITCH and KIND(t, e) == k) for k in ('turf', 'sand', 'court')}
pitch['turf'] = pitch['turf'].difference(ST_APRON.buffer(4)).union(ST_FIELD); pitch['tartan'] = ST_TRACK; pitch['sand'] = pitch['sand'].difference(ST_APRON).union(ST_SAND); pitch['court'] = pitch['court'].difference(ST_APRON.buffer(1)).union(oval(ST_R).difference(unary_union([ST_FIELD, ST_TRACK, ST_SAND]))); park = clean(unary_union([park, ST_APRON.difference(unary_union([cor, bu_out]))]))
park = clean(unary_union([park.difference(ST_APRON), ST_APRON.difference(unary_union([cor, bu_out, pitch['turf'], pitch['tartan'], pitch['sand'], pitch['court']]))] + [Polygon(p).buffer(0).difference(unary_union([cor, bu_out])) for p in PARKS]).difference(Polygon(NOLOT15).buffer(.8)))
sand = unary_union([area(lambda t, e: t.get('natural') == 'sand')] + [Polygon(p) for p in SAND])
occupied = unary_union([cor, bu_out, water, stream, trail])
layers = collections.OrderedDict(road=road, stair=stair, side=side, ped=ped, foot=foot, water=water, stream=stream, trail=trail)
flat = {}  # 평평하게 다듬을 면
for k, g in [('turf', pitch['turf']), ('court', pitch['court']), ('sandcourt', pitch['sand']), ('tartan', pitch['tartan']), ('sand', sand), ('park', park)]:
    g = clean(g.difference(occupied)); occupied = unary_union([occupied, g]); layers[k] = g; flat[k] = g
site = clean(area(lambda t, e: e['id'] in SITES).union(unary_union([Polygon(p) for p in SITE_P])).difference(occupied)); occupied = unary_union([occupied, site]); layers['site'] = site
lawn = clean(unary_union([p for p, *_ in LAWNP]).difference(occupied)); occupied = unary_union([occupied, lawn]); layers['lawn'] = lawn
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
def xor(r):  # 둘씩 묶어 대칭차를 구한다(순서와 상관없이 같은 면)
    r = sorted(r, key=lambda q: -q.area) or [Polygon()]
    while len(r) > 1: r = [r[i].symmetric_difference(r[i + 1]) if i + 1 < len(r) else r[i] for i in range(0, len(r), 2)]
    return r[0]
def vec(mask, sig=1.1, thr=.5):
    m = gaussian_filter(mask.astype(float), sig); m = np.pad(m, 1); o = []
    r = [Polygon(np.c_[X0 + (q[:, 1] - .5) * GX, Z0 + (q[:, 0] - .5) * GX]).buffer(0) for q in find_contours(m, thr) if len(q) > 6]
    return xor(r).simplify(.5)
camp = Polygon([f(p) for p in campus()[0]['boundary'][0]]).buffer(0) if (f := campus()[1]) else None
built = unary_union([bu, road, side, ped]); town = vec(nd2 < .30)
paved = unary_union([unary_union([bu, cor]).buffer(2.6).buffer(-2.6), vec((nd2 < .36) & (ch2 < 3)).buffer(-2).buffer(2)]).intersection(built.buffer(45))
paved = paved.difference(unary_union([Polygon(p).buffer(0) for p in NOPAVE]))
_wk = unary_union([layers[k] for k in ('ped', 'foot') if k in layers]); paved = unary_union([q for q in polys(paved.difference(occupied)) if q.distance(bu) < 20 or q.distance(_wk) < 12])  # 건물도 보행로도 가까이 없는 맨땅은 포장으로 보지 않는다
wood = unary_union([area(lambda t, e: t.get('natural') == 'wood' or t.get('landuse') == 'forest'), vec(ch2 > 4.5)])
paved = unary_union([paved] + [Polygon(h) for q in polys(paved) for h in q.interiors if Polygon(h).area < 90]); layers['paved'] = clean(paved.difference(occupied), .15); occupied = unary_union([occupied, layers['paved']])
wood = wood.buffer(-2).buffer(2); layers['wood'] = unary_union([q for q in polys(clean(wood.difference(occupied), .25)) if q.area > 500])
log('layers', {k: round(v.area) for k, v in layers.items()})
# ---- 3a. 계단: 디딤판과 참 ----
tread_lines, tread, flats = [], [], []
class Flat:
    """계단 진행 거리. 꺾이는 곳과 참은 디딤판 없이 평평하다. 참은 지정한 단 묶음(flights)이 없으면 열네 단쯤마다 넣는다."""
    def __init__(self, c, w, s0, s1, k, flights=None):
        p = np.array(c); d = np.diff(p, axis=0); l = np.hypot(*d.T); a = np.arctan2(d[:, 1], d[:, 0]); t = np.abs((np.diff(a) + np.pi) % (2 * np.pi) - np.pi); at_ = np.cumsum(l)[:-1][t > .6]; self.s = np.arange(s0, s1 + .02, .02); on = np.ones(len(self.s))
        for q in at_: on[np.abs(self.s - q) < w * .5] = 0
        if on.mean() < .3: on[:] = 1
        if flights: on[:] = 0; on[np.any([(self.s >= a) & (self.s <= b) for a, b in flights], axis=0)] = 1
        else:
            run = np.cumsum(on) * .02; L_ = run[-1]; m = int(math.ceil(k / 14)) - 1; m = min(m, int((L_ - k * .33) / 1.3)); land = min((L_ - k * .33) / m, 1.6 + w * .3) if m > 0 else 0
            if L_ / k > .8 and k > 6: m = max(1, int(round(k / 4)) - 1); land = (L_ - k * .45) / m  # 길고 완만한 계단길: 네 단씩 끊어 오른다
            f = (L_ - m * land) / (m + 1) if m > 0 else 0
            for i in range(max(m, 0)): on[(run > f * (i + 1) + land * i) & (run <= (f + land) * (i + 1))] = 0
        self.e = np.r_[0, np.cumsum(on[1:])]; self.e /= max(self.e[-1], 1e-9)
    def of(self, s): return float(np.interp(s, self.s, self.e))
    def at(self, e): return float(self.s[np.searchsorted(self.e, e)])
for wi, w in enumerate(ways):
    if w['type'] != 'steps' or w['bridge'] or w['t'].get('tunnel') == 'yes': continue
    L = LineString(w['c']); own = LineString(w['c']).buffer(w['w'] / 2, cap_style='flat').intersection(stair)
    if own.is_empty or L.length < .6: continue
    pc = []
    for a_, b_, p_, q_ in RUNS[w['id']]:  # 건물 속으로 들어간 데는 뺀다
        in_ = [v for v in np.arange(a_ + .05, b_, .1) if stair.contains(L.interpolate(v))]
        for v in np.split(np.array(in_), np.flatnonzero(np.diff(in_) > .45) + 1) if in_ else []:
            if len(v) >= 4: u0, u1 = a_ if v[0] - a_ < .2 else v[0] - .05, b_ if b_ - v[-1] < .2 else v[-1] + .05; pc.append((u0, u1, *np.interp([u0, u1], [a_, b_], [p_, q_]).tolist()))
    for s0, s1, h0, h1 in pc:
        if len(pc) > 1 and abs(h1 - h0) < .125 * (s1 - s0) and abs(h1 - h0) < .5: continue  # 거의 평평한 토막은 단 없이 참으로
        k = max(1, int(round(abs(h1 - h0) / .155))); tread_lines += [across(L, s_, w['w'] / 2 + .05) for s_ in (s0, s1) if .05 < s_ < L.length - .05]
        if (s1 - s0) / k > .9: k = max(1, int(abs(h1 - h0) / .11))
        k = w['t'].get('k', k); 
        fl = Flat(w['c'], w['w'], s0, s1, k, w['t'].get('flights')); cuts = [fl.at(i / k) for i in range(1, k)]
        for s in cuts:
            p, q = L.interpolate(max(0, s - .05)), L.interpolate(min(L.length, s + .05)); l = math.dist(p.coords[0], q.coords[0]) or 1; nx_, nz_ = -(q.y - p.y) / l, (q.x - p.x) / l; c_ = L.interpolate(s); r = w['w'] / 2 + .05
            tread_lines.append(LineString([(c_.x - nx_ * r, c_.y - nz_ * r), (c_.x + nx_ * r, c_.y + nz_ * r)]))
        if w['t'].get('bench'): tread_lines += [L.offset_curve(o * w['t']['bench']) for o in (-1, 1)]
        tread.append((L, s0, s1, h0, h1, k, wi)); flats.append(fl)
# ---- 3b. 보도 높이 ----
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
q = mc; fix[q] = Hc(np.c_[Xg[q], Zg[q]], soft=True) + .1; q = ms & ~mc; fix[q] = Hc(np.c_[Xg[q], Zg[q]], 'stair')
for p, o_, d_, y0_, g_ in LAWNP: q = ras(p) & np.isnan(fix); fix[q] = y0_ - g_ * ((Xg[q] - o_[0]) * d_[0] + (Zg[q] - o_[1]) * d_[1])
for (L, s0, s1, h0, h1, k, wi), fl in zip(tread, flats):  # 계단 옆 땅은 참과 단 묶음을 따라간다
    q = ras(L.buffer(ways[wi]['w'] / 2 + .3, cap_style='flat').intersection(stair)) & ~mc
    if q.any(): d_ = shapely.line_locate_point(L, shapely.points(Xg[q], Zg[q])); ok = (d_ > s0) & (d_ < s1); r = np.argwhere(q)[ok]; fix[r[:, 0], r[:, 1]] = h0 + (h1 - h0) * np.interp(d_[ok], fl.s, fl.e)
for id_, e, _, g_, ac_ in ENDS: q = ras(g_) & ~mc; fix[q] = float(np.nanmean(Hc(ac_, 'any'))) + .1
for (p, y), t_ in zip(TIERP, TIERS):
    q = ras(p) & ms & (~mc if t_[2] == 'retain' or t_[0] in NOPULL else True); fix[q] = np.nan if t_[2] == 'retain' or t_[0] in NOPULL else y  # 채광 도랑은 둘레 땅을 끌어내리지 않고, 멀리 있는 계단의 높이도 물려받지 않는다
for p, y in FLATP: q = ras(p) & ~ms; fix[q] = y + .1
q = ras(ST_APRON) & np.isnan(fix); fix[q] = ST_Y
q = ras(trail) & np.isnan(fix); fix[q] = Hc(np.c_[Xg[q], Zg[q]], 'any')
for k, g in flat.items():  # 운동장·주차장: 면마다 완만한 평면
    for a in polys(g):
        if a.area < 60: continue
        m = ras(a) & np.isnan(fix)
        if m.sum() < 9: continue
        x, z, h = Xg[m], Zg[m], G0[m]; A = np.c_[x - x.mean(), z - z.mean(), np.ones(m.sum())]
        for _ in range(4): r = h - A @ (cf := np.linalg.lstsq(A, h, rcond=None)[0]); ok = np.abs(r) < max(.4, 1.5 * np.std(r)); cf = np.linalg.lstsq(A[ok], h[ok], rcond=None)[0] if ok.sum() > 9 else cf
        lim = .012 if k != 'park' else .07; g_ = np.hypot(*cf[:2]); cf[:2] *= min(1, lim / max(g_, 1e-9)); fix[m] = A @ cf
        if k == 'park':  # 주차장은 맞닿은 찻길 높이에서 완만하게 이어진다
            c_ = np.c_[Xg[m], Zg[m]]; d_ = shapely.distance(road, shapely.points(c_)); near_ = d_ < 14
            if near_.any(): t = np.clip(d_[near_] / 14, 0, 1); t = t * t * (3 - 2 * t); v_ = fix[m]; v_[near_] = Hc(c_[near_], 'road', soft=False) * (1 - t) + v_[near_] * t; fix[m] = v_
WLEV = []
for a in polys(water):
    m = ras(a.buffer(3)) & ~ras(a); lvl = float(np.percentile(G0[m], 15)) - .5; mine = [y for p, y in POND if a.intersects(Polygon(p))]; lvl = mine[0] if mine else lvl; WLEV.append((a, lvl))
    fix[ras(a.buffer(.8)) & np.isnan(fix)] = lvl + (.12 if mine else .35)
def relax(G, fix, cutx, cutz, screen, lam):
    """(λ²·(−∇²) + s)(h − G)=0 을 끊긴 간선 cutx/cutz 를 빼고 푼다."""
    n = nz * nx; free = np.isnan(fix); idx = np.arange(n).reshape(nz, nx); wx = (~cutx) * 1.; wz = (~cutz) * 1.
    d0 = np.where(free, 0, np.nan_to_num(fix) - G); a, b, v = idx[:, :-1][wx > 0], idx[:, 1:][wx > 0], lam**2 / GS**2; c_, e_ = idx[:-1][wz > 0], idx[1:][wz > 0]
    I, J = np.r_[a, c_], np.r_[b, e_]; Lp = sp.csr_matrix((np.full(len(I), -v), (I, J)), (n, n)); Lp = Lp + Lp.T; deg = -np.asarray(Lp.sum(1)).ravel(); K = Lp + sp.diags(deg + screen.ravel())
    fr = np.flatnonzero(free.ravel()); kn = np.flatnonzero(~free.ravel()); K = K.tocsr()[fr]; b_ = -K[:, kn] @ d0.ravel()[kn]; Kf = K[:, fr]
    x, inf = sl.cg(Kf, b_, rtol=2e-4, maxiter=400, M=sp.diags(1 / Kf.diagonal())); d = d0.ravel().copy(); d[fr] = x; return G + d.reshape(nz, nx)
none = np.zeros((nz, nx - 1), bool), np.zeros((nz - 1, nx), bool)
screen = np.ones((nz, nx)); screen[ras(layers['paved']) | ras(park)] = .1; isl = unary_union([Polygon(h) for q in polys(unary_union([road, side])) for h in q.interiors if Polygon(h).area < 4000]); screen[ras(isl)] = .002; screen[mb] = .02
G1 = relax(G0, fix, *none, screen, 7.0); log('ground solved', nz, nx)
# 옹벽선: 캠퍼스 안의 좁고 급한 띠의 가운데
gy, gxg = np.gradient(gaussian_filter(G1, .8), GS); slope = np.hypot(gy, gxg); near = distance_transform_edt(~(ras(road) | ras(ped) | mb | ras(unary_union([side, foot])))) * GS < 14
steep = (slope > .72) & near & ~mc & ~ms; lab, k = label(steep, np.ones((3, 3))); edt = distance_transform_edt(steep) * GS
size = np.bincount(lab.ravel()); rng = np.zeros(k + 1); 
from scipy.ndimage import maximum, minimum
ii = np.arange(1, k + 1); rng[1:] = maximum(G1, lab, ii) - minimum(G1, lab, ii); wide = np.zeros(k + 1); wide[1:] = maximum(edt, lab, ii); good = (rng > 1.3) & (size > 8) & (wide < 5.5); good[0] = False
band = good[lab]; bandd = binary_dilation(band, iterations=2); mid = G1 - gaussian_filter(G1, 4.0); mid[~bandd] = np.nan
wl = []; cutout = unary_union([corr.buffer(.9), stair.buffer(.6), water.buffer(1), pond.buffer(16), trail.buffer(.7)]); shapely.prepare(cutout)
for q in find_contours(mid, 0):
    if len(q) < 5: continue
    L = LineString(np.c_[X0 + q[:, 1] * GS, Z0 + q[:, 0] * GS]).simplify(.6)
    L = L.difference(cutout)
    for g in getattr(L, 'geoms', [L]):
        if g.length > 5: wl.append(g)
wl = [g for g in getattr(unary_union(wl).difference(solid.buffer(-.5)), 'geoms', [])  if g.length > 4]; WLJ = [q for q in getattr(unary_union([g.buffer(1.3) for g in wl]), 'geoms', []) if sum(g.length for g in wl if g.intersects(q)) > 16]; wl = [g for g in wl if any(g.intersects(q) for q in WLJ)]; WLN = unary_union(wl); log('retaining lines', len(wl), 'length', round(WLN.length))
# 끊기: 격자 간선이 옹벽선을 넘으면 자른다
P0 = np.c_[Xg.ravel(), Zg.ravel()].reshape(nz, nx, 2); nearw = ras(WLN.buffer(2.2), True); cutx, cutz = none[0].copy(), none[1].copy(); prep = STRtree(wl)
for cut, A, B, m in ((cutx, P0[:, :-1], P0[:, 1:], nearw[:, :-1]), (cutz, P0[:-1], P0[1:], nearw[:-1])):
    r = np.argwhere(m); L = shapely.linestrings(np.stack([A[m], B[m]], 1)); hit = np.unique(prep.query(L, predicate='intersects')[0]); r = r[hit]; cut[r[:, 0], r[:, 1]] = True
# 급한 띠 안에서는 등고선 값을 놓아 주어 위아래 단이 각각 펴지게 한다
G2in = G1.copy(); hole = binary_dilation(band, iterations=1) & nearw | (band)
sc2 = np.ones((nz, nx)); 
lap_fix = np.where(np.isnan(fix), np.nan, fix); keepv = ~hole & ~mb
F2 = np.where(keepv, G1, lap_fix); 
G2 = relax(np.where(np.isnan(F2), 0, 0) + G1, F2, cutx, cutz, np.full((nz, nx), 1e-3), 1.0)
# relax는 G1에서의 편차를 풀므로, 띠 안에서는 절대 높이를 라플라스로 다시 푼다
G2 = relax(np.zeros_like(G1), F2, cutx, cutz, np.full((nz, nx), 1e-5), 1.0); log('terraced')
for ids in MERGED:  # 다리 밑 땅은 상판보다 낮게 깎는다
    w = next(w for w in ways if w['id'] == ids[0]); L = LineString(w['c']); q = ras(L.buffer(10.5, cap_style='flat')) & ~mc; d_ = shapely.line_locate_point(L, shapely.points(Xg[q], Zg[q])); ss = np.r_[0, np.cumsum([math.dist(a, b) for a, b in zip(w['c'], w['c'][1:])])]; G2[q] = np.minimum(G2[q], np.interp(d_, ss, w['h']) - 1.5 - 3.5 * np.clip(np.minimum(d_, L.length - d_) / 9, 0, 1))
for p0_, p1_, ya_, yb_, w_, dp_ in STEPBR:  # 뜬 계단다리 밑을 비운다
    if not dp_: continue
    L = LineString([p0_, p1_]); q = ras(L.buffer(w_ / 2 + 3.4, cap_style='flat')) & ~mc; d_ = shapely.line_locate_point(L, shapely.points(Xg[q], Zg[q])); o_ = shapely.distance(L, shapely.points(Xg[q], Zg[q])); k_ = np.clip(np.minimum(d_ + 1.5, L.length - d_) / 5, 0, 1) * np.clip((w_ / 2 + 3.4 - o_) / 2.4, 0, 1); G2[q] = np.minimum(G2[q], G2[q] * (1 - k_) + (ya_ + (yb_ - ya_) * d_ / L.length - .5 - dp_) * k_)
# 포장 마당으로 읽혔지만 비탈인 곳은 잔디 비탈로 본다
sl_ = gaussian_filter((np.hypot(*np.gradient(gaussian_filter(G2, .8), GS)) > .24).astype(float), 1.8); hill = Polygon()
for q in sorted([Polygon(np.c_[X0 + (q[:, 1] - 1) * GS, Z0 + (q[:, 0] - 1) * GS]).buffer(0) for q in find_contours(np.pad(sl_, 1), .5) if len(q) > 8], key=lambda q: -q.area): hill = hill.symmetric_difference(q)
hill = unary_union([q for q in polys(hill.simplify(.35)) if q.area > 25]); layers['paved'] = clean(layers['paved'].difference(hill), .1); log('paved slopes to grass', round(hill.area))
# ---- 4a. 빈 포장을 나눈다: 찻길가 띠는 보도, 건물 밑과 그늘진 틈은 화단, 찻길 쪽 마당은 아스팔트, 나머지만 광장 포장 ----
P0 = layers['paved']; a0 = P0.area; walk_ = unary_union([side, ped, foot]); hall = unary_union([Polygon(p).buffer(1, 2) for p in PLAZA] + [p.buffer(2, 2) for p, _ in FLATP] + [Polygon(p).buffer(1, 2) for p in PARKS] + [g.buffer(w['w'] / 2 + 4) for w, b, g in passages])
man_ = json.load(open(OUT + 'buildings/manifest.json')); dp = [Point(m['origin']['x'] + m['entrance']['x'], m['origin']['z'] + m['entrance']['z']) for m in man_] + [Point(m['origin']['x'] + q.get('x', 0), m['origin']['z'] + q.get('z', 0)) for m in man_ for q in m.get('doors', []) if 'x' in q] + [Point(q[0]) for q in ENTRY.values()]
core_ = unary_union([walk_, road]); door_ = unary_union([p.buffer(4.2, 2) for p in dp] + [LineString([p, shapely.ops.nearest_points(core_, p)[0]]).buffer(1.7, 2) for p in dp if p.distance(core_) < 40])  # 문 앞과 문에서 길까지는 포장을 남긴다
wide = P0.buffer(-2.1, 2).buffer(2.3, 2); strip = unary_union([q for q in polys(P0.difference(wide)) if q.area > .4 and q.distance(side) < .15 and q.distance(road) < 3])
near_road = P0.intersection(side.buffer(3.4, 2)).intersection(road.buffer(3.4, 2)); strip = clean(unary_union([strip, near_road])).difference(hall)
P1 = clean(P0.difference(strip), .02)
bed = P1.intersection(bu.buffer(2.3, 2)).difference(unary_union([door_, hall, road.buffer(1.4, 2), stair.buffer(1.2, 2)])); far_ = P1.difference(unary_union([walk_.buffer(3.2, 2), road.buffer(4.5, 2), door_, hall]))
dkx = lambda b: map_coordinates(ref(b), [(uy - tt[5]) / tt[4] - .5, (ux - tt[2]) / tt[0] - .5], order=1, mode='nearest'); mix_ = vec((nd2 > .17) | (dkx('red') < 620), .8); back = far_.intersection(mix_)  # 풀이 조금이라도 섞였거나 어두운 곳
rear = unary_union([Polygon(p).difference(LineString(c).buffer(w / 2)) for p, c, w in REAR]).difference(unary_union([walk_, road])); bed = unary_union([bed, back, P1.intersection(rear)]); bed = bed.buffer(-.55, 2).buffer(.55, 2); bed = unary_union([q for q in polys(clean(bed, .12)) if q.area > 7]); P2 = clean(P1.difference(bed), .02)
serv = unary_union([line(w) for w in ground_ways if w['type'] in ('service', 'residential', 'unclassified', 'track')]).intersection(road); xs, zs = np.meshgrid(X0 + (np.arange(gw) + .5) * GX, Z0 + (np.arange(gh) + .5) * GX); pin = shapely.contains_xy(P2, xs, zs); pt = shapely.points(xs[pin], zs[pin]); lot = np.zeros(xs.shape)
lot[pin] = np.where(shapely.distance(pt, serv) < shapely.distance(pt, walk_) * 1.3 + .5, 1., -1.); lot_ = clean(vec(gaussian_filter(lot, 2.2) > 0, .7).intersection(P2).difference(unary_union([hall, walk_.buffer(1.2, 2)])), .1).buffer(-.8, 2).buffer(.8, 2); lot_ = unary_union([q for q in polys(lot_) if q.area > 45 and q.distance(road) < .6])
P3_ = clean(P2.difference(lot_), .02)
U3 = unary_union([P3_, foot, side]); core3 = U3.buffer(-3.4, 2).buffer(3.5, 2); eat = foot.intersection(core3); eat = unary_union([q for q in polys(eat) if q.area > 5]); eat2 = side.difference(road.buffer(4.6, 2)).intersection(core3)  # 넓은 포장을 가로지르는 벽돌 띠는 바탕과 같은 재질로
solo = lambda g: clean(g, .02)
s4 = solo(unary_union([side, strip.intersection(P0)]).buffer(.25, 2).buffer(-.25, 2).difference(unary_union([eat2, stair, ped, solid, road]))); s5 = s4.buffer(-1.2, 2).buffer(1.25, 2).intersection(s4); s5 = unary_union([q for q in polys(s5) if q.area > 25]); bits = unary_union([q for q in polys(s4.difference(s5)) if q.area > .3 and q.distance(P3_) < .2])  # 찻길을 따라 이어진 보도만 남기고 조각은 광장 포장으로
layers['side'] = solo(s4.difference(bits)); layers['foot'] = solo(foot.difference(unary_union([eat, layers['side']]))); layers['lot'] = solo(lot_.intersection(P2).difference(layers['side'])); layers['paved'] = solo(unary_union([P3_, eat, eat2, bits]).difference(unary_union([layers['side'], layers['foot'], layers['lot']])))
H_ = unary_union([layers[k] for k in ('road', 'stair', 'side', 'ped', 'foot', 'lot', 'paved', 'park')]); slit = H_.buffer(.3, 2).buffer(-.3, 2).difference(unary_union([H_, solid])); sn = [q for q in polys(slit) if q.area > .003]; nook = H_.buffer(.85, 3).buffer(-.85, 3).difference(unary_union([H_.buffer(.31, 2).buffer(-.3, 2), solid])); sn += [q for q in polys(nook) if .4 < q.area < 4.5]; ss_ = unary_union([q.buffer(.015, 2) for q in sn if q.distance(layers['side']) < .03]); sp_ = unary_union([q.buffer(.015, 2) for q in sn if q.distance(layers['side']) >= .03])  # 실틈 메우기
rest_ = unary_union([layers[k] for k in ('road', 'stair', 'ped', 'foot', 'lot', 'park')]); layers['side'] = solo(unary_union([layers['side'], ss_]).difference(unary_union([rest_, layers['paved'], solid]))); layers['paved'] = solo(unary_union([layers['paved'], sp_]).difference(unary_union([rest_, layers['side'], solid])))
_mv = {k: [] for k in ('side', 'foot', 'ped')}; _keep = []; nd_ = 0; _tr = {k: shapely.STRtree(polys(layers[k])) for k in ('side', 'foot', 'ped', 'road', 'stair', 'lot', 'park')}; shapely.prepare(hall)
for q in polys(layers['paved']):  # 가까운 면만 본다
    e_ = q.buffer(.1, 2); s_ = {k: float(shapely.area(shapely.intersection(_tr[k].geometries[_tr[k].query(e_)], e_)).sum()) for k in _mv}; k = max(s_, key=s_.get)
    if q.area < 90 and s_[k] > .022 * q.length and not q.intersects(hall): _mv[k].append(q); continue
    o_ = q.buffer(-.3, 2).buffer(.33, 2); th_ = [t for t in polys(q.difference(o_)) if t.area > .02 and not any(len(r.query(t, predicate='dwithin', distance=.05)) for r in _tr.values())]; nd_ += len(th_); _keep.append(q.difference(unary_union(th_)) if th_ else q)
for k in _mv: layers[k] = solo(unary_union([layers[k]] + _mv[k]))
layers['paved'] = solo(unary_union(_keep).difference(unary_union([layers[k] for k in _mv]))); print('조각 포장', {k: len(v) for k, v in _mv.items()}, '바늘', nd_)
HX = unary_union([layers[k] for k in ('road', 'stair', 'side', 'ped', 'foot', 'lot', 'paved', 'park')] + [solid]); hx_ = [Polygon(h) for q in polys(HX) for h in q.interiors if Polygon(h).area < 3] + [q for q in polys(HX.buffer(.12, 2).buffer(-.12, 2).difference(HX)) if q.area > .012]; layers['paved'] = solo(unary_union([layers['paved']] + [q.buffer(.012, 2) for q in hx_]).difference(unary_union([layers[k] for k in ('road', 'stair', 'side', 'ped', 'foot', 'lot', 'park')] + [solid]))); print('남은 구멍', len(hx_))  # 단계를 거치며 남은 손바닥만 한 풀 조각
log('paved split', round(a0), {k: round(v.area) for k, v in dict(strip=strip, bed=bed, lot=layers['lot'], eat=eat, eat2=eat2, paved=layers['paved']).items()})
# 경계의 잔 점을 솎는다: 맞닿은 면을 함께 단순화해 틈이 생기지 않는다
ks_ = ['side', 'foot', 'lot', 'paved']; other_ = unary_union([layers[k] for k in ('road', 'stair', 'ped', 'park')] + [solid]); g_ = [q for k in ks_ for q in polys(layers[k])]; kk = [k for k in ks_ for q in polys(layers[k])]; n0_ = sum(shapely.get_num_coordinates(q) for q in g_)
for k in ks_: layers[k] = unary_union([q.simplify(.05) for q, a in zip(g_, kk) if a == k])
acc_ = other_
for k in ('side', 'foot', 'lot', 'paved'): layers[k] = solo(shapely.make_valid(layers[k]).difference(acc_)); acc_ = unary_union([acc_, layers[k]])
fill_ = unary_union(g_).difference(acc_); layers['paved'] = solo(unary_union([layers['paved']] + [q.buffer(.004, 1) for q in polys(fill_)]).difference(unary_union([other_] + [layers[k] for k in ks_[:3]]))); log('edge points', n0_, sum(shapely.get_num_coordinates(layers[k]) for k in ks_))
for _, _, _, q, _ in ENDS:  # 넓은 포장 안에 놓인 끝 참은 바탕 포장과 같은 재질로 둔다
    n_ = q.buffer(.5).difference(q.buffer(.05)); a_ = {k: n_.intersection(layers[k]).area for k in ('side', 'ped', 'foot', 'paved')}; k = max(a_, key=a_.get)
    if a_[k] > .3 * n_.area:
        q = q.difference(unary_union([layers['road'], layers['stair'], solid]))
        for i in a_: layers[i] = unary_union([layers[i], q]) if i == k else layers[i].difference(q)
layers = {k: unary_union(polys(g)) for k, g in layers.items()}  # 선 조각이 섞이면 그 면의 경계가 통째로 빠지므로 면만 남긴다
np.savez(W + 'ground.npz', G=G2.astype('f4'), G1=G1.astype('f4'), step=GS)
pickle.dump(dict(layers=layers, walls=wl, solid=solid, passages=[(w['id'], b['id'], list(g.coords), w['w'], w['type']) for w, b, g in passages], water=WLEV, camp=camp, bollard=bollard, open=unary_union(OPEN)), open(W + 'layers.pkl', 'wb'))
# ---- 5. 평면 분할 ----
band_poly = WLN.buffer(.3, cap_style='flat', join_style='mitre').difference(unary_union([corr, stair, solid, water]))
edges = [region.boundary, clean(walk_, .02).boundary] + [g.boundary for g in layers.values() if not g.is_empty] + [solid.boundary, band_poly.boundary] + [q[3].boundary for q in ENDS] + [p.boundary.intersection(tier.buffer(.01)) for p, _ in TIERP] + [p.boundary for (p, _), q in zip(FLATP, FLAT) if q[0] in ('foot302', 'foot300')] + ([STAIR0.boundary.intersection(tier.buffer(.01))] if not tier.is_empty else [])  # 단 안에 놓인 계단은 옆선을 남겨야 디딤판이 갈린다
hard = unary_union([bu, cor, layers['paved']]).buffer(10); hp = [q for q in polys(hard)]; ht = STRtree(hp); wood_near = built.buffer(160); wt = STRtree(polys(wood_near))
def quad():
    cells = [(x, z, 32.) for x in np.arange(X0, X1, 32) for z in np.arange(Z0, Z1, 32)]; out = []
    while cells:
        b = shapely.box([c[0] for c in cells], [c[1] for c in cells], [c[0] + c[2] for c in cells], [c[1] + c[2] for c in cells]); s = cells[0][2]
        h = np.zeros(len(cells), bool); bt = STRtree(b); h[bt.query(ht.geometries, predicate='intersects')[1]] = True; m = np.zeros(len(cells), bool); m[bt.query(wt.geometries, predicate='intersects')[1]] = True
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
faces = [q for q in polygonize(arr) if q.area > 1e-8]; log('faces', len(faces))
faces = np.array(faces, dtype=object); rep = shapely.point_on_surface(faces); FX, FZ = shapely.get_x(rep), shapely.get_y(rep)
cls = np.full(len(faces), 'grass', dtype=object); RT = STRtree(rep)
def mark(g, name):
    if g.is_empty: return
    cls[RT.query(np.array(polys(g), dtype=object), predicate='intersects')[1]] = name  # 다각형 쪽을 준비해 두고 점을 찾는다
mark(layers['site'], 'sand')
for k in ['wood', 'paved', 'lot', 'park', 'sand', 'tartan', 'sandcourt', 'court', 'turf', 'trail', 'stream', 'water', 'foot', 'ped', 'side', 'stair', 'road']: mark(layers[k], k)
mark(band_poly, 'wall'); pre_ = cls.copy(); mark(solid, 'building'); q_ = np.flatnonzero(cls == 'building'); q_ = q_[shapely.area(faces[q_]) < 40]; shapely.prepare(solid); q_ = q_[~shapely.contains(solid, shapely.buffer(faces[q_], -.02))]; q_ = q_[shapely.area(shapely.intersection(faces[q_], solid)) < .5 * shapely.area(faces[q_])]; cls[q_] = pre_[q_]; print('back from building', len(q_));  # 대표점만 건물에 걸린 바늘꼴 면은 땅이다
m = (FX < X0) | (FX > X1) | (FZ < Z0) | (FZ > Z1); cls[m] = 'building'
print(collections.Counter(cls))
# ---- 6. 꼭짓점 높이 ----
faces, cls, rep = faces[cls != 'building'], cls[cls != 'building'], rep[cls != 'building']
WALK0 = clean(walk_, .02); shapely.prepare(WALK0); w0 = shapely.covers(WALK0, np.array(rep)); soft_ = np.isin(cls, ['side', 'foot', 'paved', 'lot']); cls0 = np.where(soft_, np.where(w0, 'foot', 'paved'), cls)  # 높이는 재질을 바꾸기 전의 면(길/마당)을 따른다
grp = np.where(cls0 == 'road', 0, np.where(np.isin(cls0, ['side', 'ped', 'foot']), 1, np.where(cls0 == 'stair', 3, np.where(cls0 == 'water', 4, 2)))).astype(int); tid = np.zeros(len(faces), int); tval = {}
si = np.flatnonzero(cls == 'stair'); best = np.full(len(si), 1e9); TV = np.zeros(len(si))
for ti, (L, s0, s1, h0, h1, k, wi) in enumerate(tread):
    b = L.buffer(ways[wi]['w'] / 2 + .3).bounds; 
    for n, i in enumerate(si):
        p = rep[i]
        if not (b[0] <= p.x <= b[2] and b[1] <= p.y <= b[3]): continue
        d = L.distance(p)
        if d < best[n] - 1e-6 and s0 - .12 <= L.project(p) <= s1 + .12 and d <= ways[wi]['w'] / 2 + .3:
            s = min(k - 1, max(0, int(flats[ti].of(L.project(p)) * k))); up_ = h1 > h0; be = ways[wi]['t'].get('bench'); side_ = be and d > be; s = min(k - 1, s // 3 * 3 + 2) if side_ else s; best[n] = d; tid[i] = ti * 1000 + s + 1 + (500 if side_ else 0); TV[n] = h0 + (h1 - h0) * ((s + (1 if up_ else 0)) / k)
for n, i in enumerate(si):
    for j, (p, y) in enumerate(TIERP):
        if p.covers(rep[i]) and tier.covers(rep[i]): tid[i] = 900001 + j; TV[n] = y; best[n] = 0
for n, i in enumerate(si):
    if best[n] > 1e8: grp[i] = 1  # 주인 없는 계단 조각은 보행면으로
    else: tval[tid[i]] = TV[n]
gfield = lambda x, z: map_coordinates(G2, [(z - Z0) / GS, (x - X0) / GS], order=1, mode='nearest')
VR = []; V, key, tri, tcls, tgrp = [], {}, [], [], []; code = {n: i for i, n in enumerate(['road', 'side', 'ped', 'foot', 'stair', 'paved', 'park', 'grass', 'wood', 'trail', 'sand', 'tartan', 'turf', 'court', 'sandcourt', 'wall', 'water', 'stream', 'kerb', 'retain', 'riser', 'lot'])}
edge = {}; cdt = 0
def ears(p):  # 바늘처럼 좁은 틈이 낀 작은 면: 귀를 하나씩 잘라 채운다
    cr_ = lambda a, b, c: (p[b, 0] - p[a, 0]) * (p[c, 1] - p[a, 1]) - (p[b, 1] - p[a, 1]) * (p[c, 0] - p[a, 0]); I = list(range(len(p))); sg = 1 if sum(p[i - 1, 0] * p[i, 1] - p[i, 0] * p[i - 1, 1] for i in I) > 0 else -1; out = []
    while len(I) > 3:
        c = []
        for k in range(len(I)):
            a, b, d = I[k - 1], I[k], I[(k + 1) % len(I)]; r = cr_(a, b, d) * sg
            if r < -1e-9: continue
            if any(cr_(a, b, j) * sg > 1e-9 and cr_(b, d, j) * sg > 1e-9 and cr_(d, a, j) * sg > 1e-9 for j in I if j not in (a, b, d)): continue
            c.append((-r / (np.hypot(*(p[a] - p[d])) + 1e-6), k))
        k = min(c)[1] if c else 0; out.append((I[k - 1], I[k], I[(k + 1) % len(I)])); I.pop(k)
    return out + [tuple(I)]
for fi, q in enumerate(faces):
    r = [np.array(q.exterior.coords)[:-1]] + [np.array(h.coords)[:-1] for h in q.interiors]; p = np.concatenate(r); ix = []
    for x, z in p:
        k = (int(round(x * 100)), int(round(z * 100)), grp[fi], tid[fi])
        if k not in key: key[k] = len(V); VR.append((round(x, 2), round(z, 2))); V.append((x, z, grp[fi], tid[fi]))
        ix.append(key[k])
    t = earcut.triangulate_float64(p, np.cumsum([len(a) for a in r]).astype('u4')).reshape(-1, 3); want = len(p) + 2 * len(q.interiors) - 2
    ar_ = lambda t: float(np.abs((p[t[:, 1], 0] - p[t[:, 0], 0]) * (p[t[:, 2], 1] - p[t[:, 0], 1]) - (p[t[:, 1], 1] - p[t[:, 0], 1]) * (p[t[:, 2], 0] - p[t[:, 0], 0])).sum()) / 2
    if len(t) != want or len(q.interiors) or abs(ar_(t.astype(int)) - q.area) > 1e-4 * max(1, q.area):  # earcut이 일직선 점을 건너뛰거나 잘못 채운 면
        d_ = {(round(a, 3), round(b, 3)): i for i, (a, b) in enumerate(p)}; t = [[d_[(round(a, 3), round(b, 3))] for a, b in list(u.exterior.coords)[:3]] for u in shapely.constrained_delaunay_triangles(q).geoms]; cdt += 1
        if not q.interiors and (not t or abs(ar_(np.array(t)) - q.area) > 1e-3 * max(1, q.area)): t = ears(p); print('ears', p[0].round(1), len(t), round(ar_(np.array(t)) - q.area, 4))
    for a, b, c_ in t:
        A, B, C = p[a], p[b], p[c_]; cr = (B[0] - A[0]) * (C[1] - A[1]) - (B[1] - A[1]) * (C[0] - A[0])
        if abs(cr) < 1e-7: pass
        tri.append((ix[a], ix[c_], ix[b]) if cr > 0 else (ix[a], ix[b], ix[c_])); tcls.append(code[cls[fi]]); tgrp.append(fi)
    o = 0
    for a in r:
        for i in range(len(a)):
            u, v = ix[o + i], ix[o + (i + 1) % len(a)]; ku, kv = VR[u], VR[v]; e = (min(ku, kv), max(ku, kv)); edge.setdefault(e, []).append((fi, u, v, ku < kv))
        o += len(a)
V = np.array(V); g = V[:, 2].astype(int); XY = V[:, :2]; Y = np.zeros(len(V)); log('verts', len(V), 'tris', len(tri), 'cdt faces', cdt)
# 중심선에서 먼 면(광장, 모서리)은 매끈하게 풀린 표고장에서 읽는다
def Hs(p):
    h, d = Hc(p, soft=2); k = np.clip(d / .25, 0, 1); k = k * k * (3 - 2 * k); return np.where(k > 0, np.nan_to_num(h) * k, 0) + (gfield(p[:, 0], p[:, 1]) - .1) * (1 - k)
m = g == 0; Y[m] = Hs(XY[m]); m = g == 1; Y[m] = Hs(XY[m]) + lift(XY[m]); pinned = np.zeros(len(V), bool)
for p, y in FLATP: q_ = m.copy(); q_[m] = shapely.dwithin(p, shapely.points(XY[m]), .02); Y[q_] = y + .015; pinned |= q_
for p, y in LANDP: q_ = m.copy(); q_[m] = shapely.dwithin(p, shapely.points(XY[m]), .02); Y[q_] = y; pinned |= q_  # 계단 중간 참은 폭 전체가 한 높이
m = g == 1; ej_ = [m & shapely.dwithin(q[3], shapely.points(XY), .02) for q in ENDS]; eh_ = []  # 계단 끝 참: 폭 전체가 한 높이. 맞닿은 참끼리는 같은 높이를 쓴다
for (id_, e, _, q, ac_), j_ in zip(ENDS, ej_): m0_ = float(np.median(Hs(ac_) + lift(ac_))); f_ = [Y[i] for i in np.flatnonzero(j_ & pinned) if abs(Y[i] - m0_) < .7]; eh_.append(float(np.median(f_)) if f_ else m0_)
gi_ = list(range(len(ENDS))); et_ = STRtree([q[3] for q in ENDS])
def root(i):
    while gi_[i] != i: i = gi_[i]
    return i
for a, b in zip(*et_.query([q[3] for q in ENDS], predicate='dwithin', distance=.6)):
    if a < b and abs(eh_[a] - eh_[b]) < .5: gi_[root(int(b))] = root(int(a))
for i, j_ in enumerate(ej_): Y[j_ & ~pinned] = float(np.mean([eh_[k] for k in range(len(ENDS)) if root(k) == root(i)]))
for j_ in ej_:
    k_ = np.flatnonzero(j_ & ~pinned)
    for p, y in FLATP:  # 가까운 문 앞 마당과 높이가 크게 다르면 그쪽 모서리만 기울여 잇는다
        if len(k_) and p.distance(Point(XY[k_[0]])) < 9: d_ = shapely.distance(p, shapely.points(XY[k_])) * .22; k2 = (d_ < .22 * 4) & (np.abs(Y[k_] - y) < 1.3); Y[k_[k2]] = np.clip(Y[k_[k2]], y - d_[k2], y + d_[k2])
for j_ in ej_: pinned |= j_
m = g == 3; Y[m] = [tval[int(t)] for t in V[m, 3]]
# 길 면의 기울기 한도: 높이가 다른 길이 맞붙은 자리를 넓게 펴서 절벽이 생기지 않게 한다. 연석 높이는 유지한다
TR = np.array(tri); at = collections.defaultdict(dict)
for i, a in enumerate(g.tolist()): at[VR[i]].setdefault(a, []).append(i)
pair = np.array([(d_[0][0], d_[1][0]) for d_ in at.values() if 0 in d_ and 1 in d_]); kerb = lift(XY[pair[:, 0]]); ff = TR[np.isin(g[TR[:, 0]], (0, 1))]; ed = np.unique(np.sort(np.r_[ff[:, :2], ff[:, 1:], ff[:, [0, 2]]], 1), axis=0); el = np.hypot(*(XY[ed[:, 0]] - XY[ed[:, 1]]).T); LIM = .24
tl = []  # 납작한 삼각형: 가운데 꼭짓점이 긴 변의 높이에서 벗어나지 않게 한다
for r_ in range(3):
    a_, b_, c_ = ff[:, r_], ff[:, (r_ + 1) % 3], ff[:, (r_ + 2) % 3]; d_ = XY[b_] - XY[a_]; l_ = np.hypot(*d_.T); t_ = ((XY[c_] - XY[a_]) * d_).sum(1) / np.maximum(l_**2, 1e-9); al = np.abs((XY[c_] - XY[a_])[:, 0] * d_[:, 1] - (XY[c_] - XY[a_])[:, 1] * d_[:, 0]) / np.maximum(l_, 1e-6); q_ = (t_ > .02) & (t_ < .98) & (al < .3 * l_) & (al < 1.2); tl.append(np.c_[a_, b_, c_, t_, al][q_])
tl = np.concatenate(tl); ta, tb, tc = tl[:, :3].astype(int).T; tt_, tal = tl[:, 3], tl[:, 4]
# 계단 끝 디딤판과 맞닿은 길은 계단 높이를 따라오되 서로 양보한다
ends = []; touch = {xy: d_ for xy, d_ in at.items() if 3 in d_ and (0 in d_ or 1 in d_)}
for ti, (L, s0, s1, h0, h1, k, wi) in enumerate(tread):
    for s_, t_ in ((s0, 1), (s1, k)):
        i_ = L.interpolate(s_ + (.3 if s_ == s0 else -.3)); o_ = L.interpolate(s_)
        if tier.contains(Point(2 * o_.x - i_.x, 2 * o_.y - i_.y)) and max(y for p, y in TIERP if p.distance(o_) < .4) - max(h0, h1) > -.3 and s_ == (s1 if h1 > h0 else s0): ends.append((ti, t_, [])); continue  # 데크 위로 닿는 끝은 옆의 낮은 포장에 끌려가지 않는다
        c_ = L.interpolate(s_); q_ = [d_ for xy, d_ in touch.items() if abs(xy[0] - c_.x) < 9 and abs(xy[1] - c_.y) < 9 and any(int(V[i, 3]) // 1000 == ti for i in d_[3]) and abs(L.project(Point(xy)) - s_) < 1.5]; ends.append((ti, t_, [d_[1][0] if 1 in d_ else d_[0][0] for d_ in q_]))
Y0 = Y.copy(); dz = np.abs(Y[ed[:, 1]] - Y[ed[:, 0]]) > LIM * el; hot = np.zeros((int((Z1 - Z0) / 5) + 2, int((X1 - X0) / 5) + 2), bool); cz_, cx_ = ((XY - [X0, Z0]) / 5).astype(int).T[::-1]; o3 = np.abs(Y[tc] - Y[ta] * (1 - tt_) - Y[tb] * tt_) > LIM * tal; hv = np.r_[ed[dz, 0], tc[o3]]; hot[cz_[hv], cx_[hv]] = True; hot = binary_dilation(hot, iterations=7)[cz_, cx_]
q_ = hot[ed[:, 0]] & hot[ed[:, 1]]; ed, el = ed[q_], el[q_]; q_ = hot[tc]; ta, tb, tc, tt_, tal = ta[q_], tb[q_], tc[q_], tt_[q_], tal[q_]; q_ = hot[pair[:, 0]]; pair, kerb = pair[q_], kerb[q_]; print('slope zone', len(ed))
for it in range(1500):
    dz = Y[ed[:, 1]] - Y[ed[:, 0]]; ov = np.sign(dz) * np.maximum(np.abs(dz) - LIM * el - .002, 0); hit = np.abs(ov) > 0
    if it % 100 == 0: print('slope pass', it, int(hit.sum()), round(float(np.abs(ov).max()), 2))
    ac = np.zeros(len(Y)); ct = np.zeros(len(Y)); a_, b_ = ed[hit].T; np.add.at(ac, a_, ov[hit] / 2); np.add.at(ac, b_, -ov[hit] / 2); np.add.at(ct, a_, 1); np.add.at(ct, b_, 1)
    dz = Y[tc] - Y[ta] * (1 - tt_) - Y[tb] * tt_; o3 = np.sign(dz) * np.maximum(np.abs(dz) - LIM * tal - .002, 0); q_ = np.abs(o3) > 0; np.add.at(ac, tc[q_], -o3[q_] * .5); np.add.at(ct, tc[q_], 1); np.add.at(ac, ta[q_], o3[q_] * .5 * (1 - tt_[q_])); np.add.at(ct, ta[q_], 1); np.add.at(ac, tb[q_], o3[q_] * .5 * tt_[q_]); np.add.at(ct, tb[q_], 1)
    e_ = Y[pair[:, 1]] - Y[pair[:, 0]] - kerb; q_ = np.abs(e_) > .002; np.add.at(ac, pair[q_, 0], e_[q_] / 2); np.add.at(ac, pair[q_, 1], -e_[q_] / 2); np.add.at(ct, pair[q_].ravel(), 1); ac[pinned] = 0; Y += 1.3 * ac / np.maximum(ct, 1)
    if hit.sum() < 5 or max(np.abs(ov).max(), np.abs(o3).max(), np.abs(e_).max()) < .03: break
print('slope moved', int((np.abs(Y - Y0) > .05).sum()), round(float(np.abs(Y - Y0).max()), 2)); hend, ends_ = {}, {}
for ti, t_, ix in ends:
    if ix: hend[ti, t_] = float(np.median(Y[ix]))
for ti, (L, s0, s1, h0, h1, k, wi) in enumerate(tread):
    a_, b_ = hend.get((ti, 1), h0), hend.get((ti, k), h1); rs_ = abs(b_ - a_) / k
    if rs_ > .19 or rs_ < .09: print('챌판', ways[wi]['id'], [round(v) for v in L.interpolate(s0).coords[0]], 'k', k, round(rs_, 3), 'len', round(s1 - s0, 1), 'h', round(a_, 2), round(b_, 2))
    if abs(a_ - h0) > 2.5 or abs(b_ - h1) > 2.5: print('계단 끝 차이 큼', ways[wi]['id'], round(a_ - h0, 2), round(b_ - h1, 2))
    ends_[ti] = (a_, b_)
    for s_ in range(k): tval[ti * 1000 + s_ + 1] = tval[ti * 1000 + s_ + 501] = a_ + (b_ - a_) * (s_ + (1 if b_ > a_ else 0)) / k if k > 1 else (a_ + b_) / 2
m = g == 3; Y[m] = [tval[int(t)] for t in V[m, 3]]
pickle.dump([dict(wi=wi, s0=s0, s1=s1, k=k, s=fl.s[::5], h=ends_[ti][0] + (ends_[ti][1] - ends_[ti][0]) * fl.e[::5]) for ti, ((L, s0, s1, h0, h1, k, wi), fl) in enumerate(zip(tread, flats))], open(W + 'stairs.pkl', 'wb'))
m = g == 4
for a, l in WLEV: q_ = m.copy(); q_[m] = shapely.dwithin(a, shapely.points(XY[m]), .1); Y[q_] = l
m = g == 2; P = XY[m].copy()
if wl:  # 옹벽선 양쪽은 각자의 단에서 값을 읽는다
    i, dd = prep.query_nearest(shapely.points(P), max_distance=2.0, return_distance=True, all_matches=False); L = np.array(wl, dtype=object)[i[1]]; s = shapely.line_locate_point(L, shapely.points(P[i[0]])); q_ = shapely.line_interpolate_point(L, s); n_ = P[i[0]] - np.c_[shapely.get_x(q_), shapely.get_y(q_)]; l = np.hypot(*n_.T); ok = (l > .05) & (s > .01) & (s < shapely.length(L) - .01); P[i[0][ok]] += n_[ok] / l[ok, None] * np.clip(1.9 - l[ok], 0, None)[:, None]
Y[m] = gfield(P[:, 0], P[:, 1])
# 맞닿은 면끼리 붙이기: 땅은 길 가장자리 높이에 맞추고, 차이가 크면 옹벽으로 남긴다
at = collections.defaultdict(dict)
for i, a in enumerate(g.tolist()): at[VR[i]].setdefault(a, []).append(i)
_rv = np.unique(TR[np.array(tcls) == code['road']])
for c_, u_, w_, y_ in PORTAL:  # 터널 안 찻길은 옆 비탈을 따라 기울지 않게 한 높이로 눕히고, 바깥 14m에서 이어 준다
    d_ = XY[_rv] - c_; s_, o_ = d_ @ u_, d_ @ (-u_[1], u_[0]); f_ = np.clip((s_ + 14) / 13, 0, 1); f_ = f_ * f_ * (3 - 2 * f_) * ((s_ < 19) & (abs(o_) < w_ + 2.5)); Y[_rv] = Y[_rv] * (1 - f_) + (y_ + .02) * f_
raw = Y.copy(); snapped = 0; tied_ = []; tcl_ = np.array(tcls); sf_ = TR[np.isin(tcl_, [code[k] for k in ('side', 'foot', 'paved', 'lot')]) & (g[TR[:, 0]] == 2)]; softv = set(np.unique(sf_).tolist())
for q_, d_ in at.items():
    if 2 not in d_: continue
    j = d_[2][0]; ref = None
    if 1 in d_: ref = raw[d_[1][0]]
    elif 0 in d_: ref = raw[d_[0][0]] + float(lift(np.array(q_))[0])
    elif 3 in d_: r_ = [raw[i] for i in d_[3]]; ref = float(np.clip(raw[j], min(r_), max(r_) + .1)) if min(r_) - .45 < raw[j] < max(r_) + .45 else None
    elif 4 in d_: ref = max(raw[j], raw[d_[4][0]] + .1)
    if ref is not None and (abs(raw[j] - ref) < (1.6 if j in softv or 0 in d_ and 1 not in d_ and (WLN.is_empty or WLN.distance(Point(q_)) > 2.5) else .6) or 4 in d_): Y[j] = ref; snapped += 1; (4 in d_ and 1 not in d_ and 0 not in d_) or tied_.append(j)
from scipy.spatial import cKDTree
log('snapped', snapped)
# 포장 마당도 기울기 한도를 지킨다: 길·계단에 붙은 점은 두고 안쪽 점을 편다
def spread(moved, off):  # 옮긴 점의 차이를 둘레 땅에 서서히 이어 준다
    fr_ = np.setdiff1d(np.flatnonzero(g == 2), moved); dd_, ii_ = cKDTree(XY[moved]).query(XY[fr_], k=6, distance_upper_bound=2.6); of_ = np.r_[off, 0]; k_ = np.where(np.isfinite(dd_), 1 / np.maximum(dd_, .01) ** 2, 0); h_ = np.isfinite(dd_[:, 0])
    Y[fr_[h_]] += ((of_[ii_] * k_).sum(1)[h_] / k_.sum(1)[h_]) * (1 - dd_[h_, 0] / 2.6) ** 1.5
tj = np.unique(tied_); spread(tj, Y[tj] - raw[tj])
# 붙은 점은 상대 면(보행면·찻길)의 점과 한 변수로 묶어, 길과 마당을 함께 편다
M = np.arange(len(Y)); of = np.zeros(len(Y)); w_ = np.where(pinned | (g == 3) | (g == 4), 0., np.where(g == 0, .35, np.where(g == 1, .5, 1.)))
for d_ in at.values():
    if 3 in d_: w_[[i for k_ in (0, 1) for i in d_.get(k_, []) if min(abs(Y[i] - Y[v]) for v in d_[3]) < .06]] = 0  # 계단 끝에 맞춘 길은 그대로 둔다
for j in tj.tolist():
    d_ = at[VR[j]]; i_ = d_[1][0] if 1 in d_ else d_[0][0] if 0 in d_ else d_[3][0]; M[j] = i_; of[j] = Y[j] - Y[i_]
al_ = np.r_[sf_, TR[np.isin(g[TR[:, 0]], (0, 1))]]; lim_ = np.r_[np.full(len(sf_), .2), np.full(len(al_) - len(sf_), .24)]
E3 = np.r_[al_[:, :2], al_[:, 1:], al_[:, [2, 0]]]; ed, iu = np.unique(np.sort(E3, 1), axis=0, return_index=True); el = np.hypot(*(XY[ed[:, 0]] - XY[ed[:, 1]]).T) * np.tile(lim_, 3)[iu]; tl = []
for r_ in range(3):
    a_, b_, c_ = al_[:, r_], al_[:, (r_ + 1) % 3], al_[:, (r_ + 2) % 3]; d_ = XY[b_] - XY[a_]; l_ = np.hypot(*d_.T); t_ = ((XY[c_] - XY[a_]) * d_).sum(1) / np.maximum(l_**2, 1e-9); h_ = np.abs((XY[c_] - XY[a_])[:, 0] * d_[:, 1] - (XY[c_] - XY[a_])[:, 1] * d_[:, 0]) / np.maximum(l_, 1e-6); q_ = (t_ > .02) & (t_ < .98) & (h_ < .3 * l_) & (h_ < 1.2); tl.append(np.c_[a_, b_, c_, t_, h_ * lim_][q_])
tl = np.concatenate(tl); ta, tb, tc = tl[:, :3].astype(int).T; tt_, tal = tl[:, 3], tl[:, 4]; Yb = Y.copy(); Z_ = Y[M] + of
dz = np.abs(Z_[ed[:, 1]] - Z_[ed[:, 0]]) > el + .01; o3 = np.abs(Z_[tc] - Z_[ta] * (1 - tt_) - Z_[tb] * tt_) > tal + .01; hot = np.zeros((int((Z1 - Z0) / 5) + 2, int((X1 - X0) / 5) + 2), bool); cz_, cx_ = ((XY - [X0, Z0]) / 5).astype(int).T[::-1]; hv = np.r_[ed[dz, 0], tc[o3]]; hot[cz_[hv], cx_[hv]] = True; hot = binary_dilation(hot, iterations=6)[cz_, cx_]
q_ = hot[ed[:, 0]] & hot[ed[:, 1]]; ed, el = ed[q_], el[q_]; q_ = hot[tc]; ta, tb, tc, tt_, tal = ta[q_], tb[q_], tc[q_], tt_[q_], tal[q_]; pr = np.array([(d_[0][0], d_[1][0]) for d_ in at.values() if 0 in d_ and 1 in d_]); kb = lift(XY[pr[:, 0]]); q_ = hot[pr[:, 0]]; pr, kb = pr[q_], kb[q_]
a_, b_ = ed.T; wa, wb = w_[M[a_]], w_[M[b_]]; ws = np.maximum(wa + wb, 1e-6); W3 = np.maximum(w_[M[tc]] + w_[M[ta]] * (1 - tt_) ** 2 + w_[M[tb]] * tt_ ** 2, 1e-6); wp = np.maximum(w_[pr].sum(1), 1e-6); n_ = len(Y); I_ = np.r_[M[a_], M[b_], M[tc], M[ta], M[tb], pr[:, 0], pr[:, 1]]
for it in range(1400):
    Z_ = Y[M] + of; dz = Z_[b_] - Z_[a_]; ov = np.sign(dz) * np.maximum(np.abs(dz) - el - .002, 0) / ws; dz = Z_[tc] - Z_[ta] * (1 - tt_) - Z_[tb] * tt_; o3 = np.sign(dz) * np.maximum(np.abs(dz) - tal - .002, 0) / W3; e_ = (Y[pr[:, 1]] - Y[pr[:, 0]] - kb) / wp
    v_ = np.r_[ov * wa, -ov * wb, -o3 * w_[M[tc]], o3 * (1 - tt_) * w_[M[ta]], o3 * tt_ * w_[M[tb]], e_ * w_[pr[:, 0]], -e_ * w_[pr[:, 1]]]; h_ = np.r_[ov, ov, o3, o3, o3, np.where(np.abs(e_) > .002, e_, 0), np.where(np.abs(e_) > .002, e_, 0)] != 0
    if it % 350 == 0: print('paved slope', it, int((ov != 0).sum()), int((o3 != 0).sum()), round(float(np.abs(ov * ws).max()), 2))
    if h_.sum() < 9: break
    Y += 1.4 * np.bincount(I_[h_], v_[h_], n_) / np.maximum(np.bincount(I_[h_], minlength=n_), 1)
Y = Y[M] + of; mv = np.flatnonzero((np.abs(Y - Yb) > .02) & (g == 2))
spread(mv, (Y - Yb)[mv]); log('paved flattened', len(mv))
e_ = XY - np.array((187, -382.5)); r_ = e_ @ np.array((.1045, -.9945)); q_ = np.isin(g, (1, 2)) & (np.abs(e_ @ np.array((.9945, .1045))) < .06) & (r_ > 7.5) & (r_ < 10.9); Y[q_] = 107.04 + (r_[q_] - 7.6) / 3.2 * 1.32; print('49동 객석 끝', int(q_.sum()))  # 객석 북쪽 끝: 바깥 포장은 단을 따라 꺾이지 않고 고르게 오른다
P_ = np.c_[XY, Y][TR]; n_ = np.cross(P_[:, 1] - P_[:, 0], P_[:, 2] - P_[:, 0]); s_ = np.hypot(n_[:, 0], n_[:, 1]) / np.maximum(np.abs(n_[:, 2]), 1e-9); q_ = np.isin(np.array(tcls), [code[k] for k in ('side', 'foot', 'paved', 'lot')]) & (g[TR[:, 0]] == 2) & (s_ > .5) & (np.hypot(P_[:, :, 0].mean(1) - 187, P_[:, :, 1].mean(1) + 382.5) > 13); tcls = [code['wall' if b > 1.2 else 'grass'] if a else c for a, b, c in zip(q_, s_, tcls)]  # 끝내 급한 자투리는 포장이 아니라 비탈이나 옹벽이다
for ids in MERGED:  # 상판 밑의 땅은 끝까지 상판보다 낮게
    w, sd = (next(w for w in ways if w['id'] == i) for i in ids[:2]); L = LineString(w['c']); j = np.where((g == 2) & shapely.intersects_xy(L.buffer(w['w'] / 2 + sd['w'], cap_style='flat').buffer(.06), XY[:, 0], XY[:, 1]))[0]; ss = np.r_[0, np.cumsum([math.dist(a, b) for a, b in zip(w['c'], w['c'][1:])])]; Y[j] = np.minimum(Y[j], np.interp(shapely.line_locate_point(L, shapely.points(XY[j])), ss, w['h']) - .6)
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
