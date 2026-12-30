# features.py 안에서 읽는다: 자리를 정해 놓은 것들(보행 상판, 승강기, 주차장 문, 화단, 산울타리, 정류장, 차단기, 주차칸)
def slab(p, y, th, c, under='dark'):
    P_ = shapely.geometry.polygon.orient(Polygon(p), 1); t = np.array([np.array(q.exterior.coords)[:3] for q in shapely.constrained_delaunay_triangles(P_).geoms]); up = np.dstack([t[..., 0], np.full(t.shape[:2], y), t[..., 1]]); n = np.cross(up[:, 1] - up[:, 0], up[:, 2] - up[:, 0]); up[n[:, 1] < 0] = up[n[:, 1] < 0][:, [0, 2, 1]]; tri3(up, c); dn = up[:, [0, 2, 1]].copy(); dn[..., 1] = y - th; tri3(dn, code[under]); a = np.array(P_.exterior.coords)
    for u, v in zip(a, a[1:]): quad((u[0], y - th, u[1]), (u[0], y, u[1]), (v[0], y, v[1]), (v[0], y - th, v[1]), code['deck'])
    return P_
def shed(p, d, w, dp, h, glass=True):
    """정류장·쉼터: 기둥 넷, 얇은 지붕, 유리 뒷벽, 긴 의자. d는 길을 보는 방향."""
    n = np.array(d) / np.hypot(*d); t = np.array([-n[1], n[0]]); y = max(gf(*(np.array(p) + t * s)) for s in (-w / 2, 0, w / 2)); q = lambda s, o, k: (p[0] + t[0] * s + n[0] * o, y + k, p[1] + t[1] * s + n[1] * o)
    for s in (-w / 2 + .12, w / 2 - .12):
        beam(q(s, -dp / 2 + .1, -.4), q(s, -dp / 2 + .1, h), .12, .12, code['dark'], (1, 0, 0)); beam(q(s, dp / 2 - .25, h - .12), q(s, -dp / 2, h - .12), .09, .14, code['dark'])
    beam(q(-w / 2 - .2, .12, h + .05), q(w / 2 + .2, .12, h + .05), dp + .3, .1, code['canopy']); beam(q(-w / 2 - .22, dp / 2 + .28, h + .05), q(w / 2 + .22, dp / 2 + .28, h + .05), .05, .18, code['dark'])
    a, b, c_, e = q(-w / 2 + .2, -dp / 2 + .1, .35), q(w / 2 - .2, -dp / 2 + .1, .35), q(w / 2 - .2, -dp / 2 + .1, h - .3), q(-w / 2 + .2, -dp / 2 + .1, h - .3); quad(a, b, c_, e, code['glass']); quad(b, a, e, c_, code['glass']); beam(a, b, .05, .05, code['dark']); beam(e, c_, .05, .05, code['dark'])
    beam(q(-w / 2 + .5, -dp / 2 + .5, .45), q(w / 2 - .5, -dp / 2 + .5, .45), .42, .06, code['wood_deck']); [beam(q(s, -dp / 2 + .5, 0), q(s, -dp / 2 + .5, .43), .08, .3, code['dark'], (1, 0, 0)) for s in (-w / 2 + .8, w / 2 - .8)]
for S_ in SLABS:
    P_ = slab(S_['p'], S_['y'], S_['th'], code['ped']); y = S_['y']; DECK.append(P_); gaps = unary_union([box(*q) for q in S_['open']]); edge = P_.buffer(-.12).exterior.difference(gaps)
    for g in getattr(edge, 'geoms', [edge]):  # 붉은 갈색 세로살 난간
        if g.geom_type != 'LineString' or g.length < .4: continue
        g = g.simplify(.01); c_ = np.array(g.coords)
        for a, b in zip(c_, c_[1:]):
            L_ = math.dist(a, b); t = (b - a) / L_; m = max(1, int(L_ / .16)); beam((a[0], y + 1.16, a[1]), (b[0], y + 1.16, b[1]), .09, .05, code['dark']); beam((a[0], y + .06, a[1]), (b[0], y + .06, b[1]), .16, .12, code['deck'])
            for i in range(m + 1): q = a + (b - a) * i / m; beam((q[0], y - .42 if i % 1 == 0 else y, q[1]), (q[0], y + 1.14, q[1]), .035, .09, code['fin'], (t[1], 0, -t[0]))
    for x, z in S_['cols']:
        if road.distance(Point(x, z)) < .35: print('기둥이 찻길에 걸림', x, z); continue
        tube((x, gf(x, z) - .8, z), (x, y - S_['th'], z), .36, .36, code['deck'], 16)
    b_ = P_.bounds
    for x in np.arange(b_[0] + 2.2, b_[2], 4.2):  # 밑면 둥근 등
        for z in np.arange(b_[1] + 2, b_[3], 4.6):
            if P_.buffer(-.8).contains(Point(x, z)): tube((x, y - S_['th'] - .03, z), (x, y - S_['th'] + .02, z), .2, .2, code['lamp'], 12); an = np.linspace(0, 6.2832, 13); [tri3([(x, y - S_['th'] - .03, z), (x + .2 * math.cos(u), y - S_['th'] - .03, z + .2 * math.sin(u)), (x + .2 * math.cos(v), y - S_['th'] - .03, z + .2 * math.sin(v))], code['lamp']) for u, v in zip(an, an[1:])]
for (x, z), y in LIFTS:
    g = gf(x, z) - .3; r = 1.05; top = y + 3.3
    for sx in (-1, 1):
        for sz in (-1, 1): beam((x + sx * r, g, z + sz * r), (x + sx * r, top, z + sz * r), .14, .14, code['dark'], (1, 0, 0))
    for k in np.arange(g + .4, top + .1, 2.2): [beam(a, b, .08, .1, code['dark']) for a, b in (((x - r, k, z - r), (x + r, k, z - r)), ((x - r, k, z + r), (x + r, k, z + r)), ((x - r, k, z - r), (x - r, k, z + r)), ((x + r, k, z - r), (x + r, k, z + r)))]
    for a, b in (((x - r, z - r), (x + r, z - r)), ((x + r, z - r), (x + r, z + r)), ((x + r, z + r), (x - r, z + r)), ((x - r, z + r), (x - r, z - r))): quad((a[0], g, a[1]), (a[0], top, a[1]), (b[0], top, b[1]), (b[0], g, b[1]), code['glass'])
    beam((x - r - .15, top + .08, z), (x + r + .15, top + .08, z), 2 * r + .3, .16, code['dark']); beam((x, y - .1, z - r - .1), (x, y - .1, z - r - .6), 1.8, .2, code['deck'])
for a, b, h in GARAGE:
    a, b = np.array(a, float), np.array(b, float); t = (b - a) / math.dist(a, b); n = np.array([-t[1], t[0]]); n = n if road.distance(Point(*((a + b) / 2 + n))) < road.distance(Point(*((a + b) / 2 - n))) else -n; g = min(gf(*(a + n * 1.2)), gf(*(b + n * 1.2))); p3 = lambda q, o, k: (q[0] + n[0] * o, g + k, q[1] + n[1] * o)
    for u, v in ((a, b),): quad(p3(u, .12, -.3), p3(v, .12, -.3), p3(v, .12, h), p3(u, .12, h), code['shutter']); quad(p3(v, .12, -.3), p3(u, .12, -.3), p3(u, .12, h), p3(v, .12, h), code['shutter'])
    beam(p3(a - t * .2, .16, h + .16), p3(b + t * .2, .16, h + .16), .5, .36, code['deck']); [beam(p3(q, .16, -.4), p3(q, .16, h), .5, .36, code['deck'], (t[0], 0, t[1])) for q in (a - t * .1, b + t * .1)]; beam(p3(a - t * .4, .8, h + .42), p3(b + t * .4, .8, h + .42), 1.7, .16, code['fin'])
EXTRA_SH = []
for p, nr_, ns_ in ROCKERY:
    P_ = Polygon(p).difference(unary_union([LY[k].buffer(.35) for k in ('road', 'side', 'ped', 'foot', 'stair')] + [solidp.buffer(.6)])); b_ = P_.bounds; n = m = k = 0
    while (n < nr_ or m < ns_) and k < 9000:
        k += 1; x, z = RNG.uniform(b_[0], b_[2]), RNG.uniform(b_[1], b_[3])
        if not shapely.contains_xy(P_, x, z): continue
        if n < nr_: R_ = RNG.uniform(.3, .85) if n % 3 else RNG.uniform(.8, 1.2); rock(x, gf(x, z) + R_ * .15, z, R_); n += 1
        else: EXTRA_SH.append((x, gf(x, z) - .06, z, RNG.uniform(.6, 1.1), 4)); m += 1
# 산울타리: 정한 줄과, 캠퍼스 길가 풀밭 가장자리의 일부 구간(자리 추정)
def hedge(pts, h, out):
    L_ = LineString(pts); step = 1.32 * h; m = max(1, int(round(L_.length / step)))
    for i in range(m): s = (i + .5) * L_.length / m; a, b = L_.interpolate(max(0, s - .3)), L_.interpolate(min(L_.length, s + .3)); q = L_.interpolate(s); r_ = int(round((math.atan2(-(b.y - a.y), b.x - a.x) % math.pi) / math.pi * 32)) % 32; out.append((q.x, gf(q.x, q.y) - .05, q.y, h, 5 + 8 * r_))
HEDGE_T = []; hard_ = unary_union([LY[k].buffer(.38) for k in ('road', 'side', 'ped', 'foot', 'stair', 'paved', 'park', 'trail', 'water', 'turf', 'court', 'sandcourt', 'tartan', 'sand', 'site')] + [solidp.buffer(.7)] + [Polygon(q[0]).buffer(1.5) for q in LAWNS]); shapely.prepare(hard_)
for p, h in HEDGES:
    g = LineString(p).difference(unary_union([LY[k].buffer(.3) for k in ('road', 'side', 'foot', 'ped', 'stair')] + [solidp.buffer(.5)])); [hedge(q.coords, h, HEDGE_T) for q in getattr(g, 'geoms', [g]) if q.length > 1]
rh = np.random.default_rng(17); nh = 0
for w in ways:
    if not w['walk'] or w['bridge'] or w['type'] not in ('footway', 'pedestrian') or not (X0 < w['c'][0][0] < X1 and Z0 < w['c'][0][1] < Z1): continue
    L_ = LineString(w['c'])
    if L_.length < 14: continue
    for sg in (-1, 1):
        o = L_.offset_curve(sg * (w['w'] / 2 + .85))
        for q in getattr(o, 'geoms', [o]):
            s = rh.uniform(0, 12)
            while s < q.length - 8:
                l = rh.uniform(9, 26)
                if rh.random() < .42:
                    c_ = shapely.ops.substring(q, s, min(q.length, s + l)); pp = [c_.interpolate(v) for v in np.arange(0, c_.length, 1.)]
                    if len(pp) > 6 and not any(shapely.contains_xy(hard_, a.x, a.y) for a in pp) and np.ptp(gf(np.array([a.x for a in pp]), np.array([a.y for a in pp]))) < .14 * c_.length and max(abs(gf(a.x, a.y) - float(np.interp(L_.project(a), np.r_[0, np.cumsum([math.dist(u, v) for u, v in zip(w['c'], w['c'][1:])])], w['h']))) for a in pp[::3]) < .5: hedge(c_.coords, rh.uniform(.62, .85), HEDGE_T); nh += 1
                s += l + rh.uniform(4, 30)
HEDGE_T = np.array(HEDGE_T + EXTRA_SH); log('hedges', nh, 'pieces', len(HEDGE_T))
# 정류장, 차단기: OSM 점 자리
nb_ = ng_ = 0
for e in osm():
    t_ = e.get('tags', {}); 
    if e['type'] != 'node' or not e.get('p') or not (X0 < e['p'][0][0] < X1 and Z0 < e['p'][0][1] < Z1): continue
    p = np.array(e['p'][0]); k = ct.nearest(Point(p)); L_ = carL[k]; s = L_.project(Point(p)); c_ = np.array(L_.interpolate(s).coords[0]); a, b = L_.interpolate(max(0, s - 1)), L_.interpolate(min(L_.length, s + 1)); al = np.array([b.x - a.x, b.y - a.y]); al /= np.hypot(*al) + 1e-9
    if t_.get('highway') == 'bus_stop' and math.dist(p, c_) < 16:
        n = p - c_; n = n - al * (n @ al); n = n / np.hypot(*n) if np.hypot(*n) > .5 else np.array([-al[1], al[0]]); rw = cars[k]['w'] / 2
        q = c_ + n * (rw + .5); y = gf(*q); tube((q[0], y - .2, q[1]), (q[0], y + 2.5, q[1]), .035, .035, code['metal'], 8); beam((q[0] - n[0] * .02, y + 2.15, q[1] - n[1] * .02), (q[0] + n[0] * .04, y + 2.15, q[1] + n[1] * .04), .5, .62, code['green'])
        if t_.get('shelter') == 'yes' or 'name' in t_ and '제2공학관' in t_['name']:
            for o in (rw + 2.6, rw + 3.4, rw + 4.2):
                q = c_ + n * o + al * 3; F_ = Polygon([q + al * u + n * v for u, v in ((-2.3, -.8), (2.3, -.8), (2.3, .9), (-2.3, .9))])
                if not F_.intersects(unary_union([road, solidp, LY['stair']])): shed(q, -n, 4.2, 1.4, 2.45); nb_ += 1; CLEAR.append(list(F_.buffer(1.2).exterior.coords)); break
    elif t_.get('barrier') in ('lift_gate', 'gate') and t_['barrier'] == 'lift_gate' and math.dist(p, c_) < 3:
        n = np.array([-al[1], al[0]]); r = cars[k]['w'] / 2; q = c_ + n * (r + .35); u = c_ - n * (r * .1); y = gf(*q); beam((q[0], y - .2, q[1]), (q[0], y + 1.05, q[1]), .34, .28, code['yellow'], (al[0], 0, al[1])); m = 7
        for i in range(m): a_, b_ = q + (u - q) * i / m, q + (u - q) * (i + 1) / m; beam((a_[0], y + .95 + 1.3 * i / m, a_[1]), (b_[0], y + .95 + 1.3 * (i + 1) / m, b_[1]), .06, .09, code['redpave' if i % 2 else 'white'])
        ng_ += 1
# 주차칸: 주차장 면마다 긴 쪽을 따라 한 줄 또는 두 줄
nk = 0; bl = []
for q in getattr(LY['park'], 'geoms', [LY['park']]):
    if q.area < 260 or ST_APRON.contains(q.representative_point()): continue
    r = np.array(q.minimum_rotated_rectangle.exterior.coords)[:4]; u, v = r[1] - r[0], r[2] - r[1]
    if np.hypot(*u) < np.hypot(*v): r = np.roll(r, -1, 0); u, v = r[1] - r[0], r[2] - r[1]
    A_, B_ = np.hypot(*u), np.hypot(*v); u, v = u / A_, v / B_; rows = [(.4, 1)] + ([(B_ - .4, -1)] if B_ > 15.5 else []) + ([(B_ / 2, 1), (B_ / 2, -1)] if B_ > 32 else []); in_ = q.buffer(-.25)
    for o, sg in rows:
        for s in np.arange(.6, A_ - .4, 2.5):
            g = LineString([r[0] + u * s + v * o, r[0] + u * s + v * (o + sg * 5)]).intersection(in_)
            if not g.is_empty and g.length > 3.6: bl.append(g.buffer(.05, cap_style='flat')); nk += 1
line_(bl); log('bus shelters', nb_, 'lift gates', ng_, 'bay lines', nk)
# 뜬 계단다리
for p0_, p1_, ya_, yb_, w_, _ in STEPBR:
    a, b = np.array(p0_, float), np.array(p1_, float); L_ = math.dist(a, b); t = (b - a) / L_; n = np.array([-t[1], t[0]]); k = max(2, int(round(abs(yb_ - ya_) / .156))); l0 = 1.4; run = (L_ - 2 * l0); m2 = k // 2; mid = 1.5 if k > 20 else 0; tr_ = (run - mid) / k; P3_ = lambda s, o, y: (a[0] + t[0] * s + n[0] * o, y, a[1] + t[1] * s + n[1] * o); r = w_ / 2
    prof_ = [(0, l0, ya_)]; s = l0
    for i in range(1, k + 1):
        e_ = s + tr_ + (mid if i == m2 else 0) + (l0 if i == k else 0); prof_.append((s, e_, ya_ + (yb_ - ya_) * i / k)); s = e_
    for (s0, s1, y), nx_ in zip(prof_, prof_[1:] + [None]):
        q = [P3_(s0, r, y), P3_(s1, r, y), P3_(s1, -r, y), P3_(s0, -r, y)]; tri = np.array([[q[0], q[1], q[2]], [q[0], q[2], q[3]]]); tri = tri if np.cross(tri[0, 1] - tri[0, 0], tri[0, 2] - tri[0, 0])[1] > 0 else tri[:, [0, 2, 1]]; tri3(tri, code['ped'])
        if nx_: u, v = P3_(s1, r, y), P3_(s1, -r, y); quad(u, v, (v[0], nx_[2], v[2]), (u[0], nx_[2], u[2]), code['deck']); quad(v, u, (u[0], nx_[2], u[2]), (v[0], nx_[2], v[2]), code['deck'])
    for o in (-r, r): beam(P3_(0, o, ya_ - .2), P3_(l0, o, ya_ - .2), .2, .5, code['fin']); beam(P3_(l0, o, ya_ - .2), P3_(L_ - l0, o, yb_ - .2), .2, .5, code['fin']); beam(P3_(L_ - l0, o, yb_ - .2), P3_(L_, o, yb_ - .2), .2, .5, code['fin'])
    lo_ = [P3_(l0, r, ya_ - .45), P3_(L_ - l0, r, yb_ - .45), P3_(L_ - l0, -r, yb_ - .45), P3_(l0, -r, ya_ - .45)]; quad(*lo_, code['dark']); quad(*lo_[::-1], code['dark'])
    ss_ = np.r_[0, l0, np.linspace(l0, L_ - l0, 12)[1:-1], L_ - l0, L_]
    for o in (-r + .08, r - .08): pp = [P3_(s, o, 0) for s in ss_]; railing([(q[0], q[2]) for q in pp], np.interp(ss_, [q[0] for q in prof_] + [L_], [q[2] for q in prof_] + [yb_]), 1.1, 'metal', 1.6, 4)
    DECK.append(LineString([a, b]).buffer(r + .3, cap_style='flat'))
    for s in np.arange(5, L_ - 3, 6.5):
        for o in (-r + .35, r - .35):
            q = P3_(s, o, 0); g_ = gf(q[0], q[2]); yy = float(np.interp(s, [l0, L_ - l0], [ya_, yb_])) - .4
            if yy - g_ > 1.2 and road.distance(Point(q[0], q[2])) > .3: tube((q[0], g_ - .5, q[2]), (q[0], yy, q[2]), .14, .14, code['fin'], 10)
# 줄무늬 길
for w in ways:
    if not w['t'].get('stripe'): continue
    L_ = LineString(w['c']); st_s = []
    for s in np.arange(1, L_.length, 2.4): st_s.append(shapely.ops.substring(L_, s, min(L_.length, s + .5)).buffer(w['w'] / 2 - .05, cap_style='flat'))
    on(st_s, 'redpave')
# 세워 둔 차: 주차칸과 길가 칸 일부(위치·대수 임의)
CARS = []; CARD = []; rc = np.random.default_rng(29)
def car(c_, d, kind):
    d = np.array(d, float) / np.hypot(*d); n = np.array([-d[1], d[0]]); l, w_ = (4.5, 1.8) if kind < 3 else (4.7, 1.88); hgt = 1.45 if kind < 3 else 1.68; F_ = Polygon([np.array(c_) + d * u + n * v for u, v in ((-l / 2, -w_ / 2), (l / 2, -w_ / 2), (l / 2, w_ / 2), (-l / 2, w_ / 2))]); ys = [gf(*(np.array(c_) + d * u + n * v)) for u in (-1.35, 1.35) for v in (-.75, .75)]
    if max(ys) - min(ys) > .5: return False
    yb = (ys[0] + ys[1]) / 2; yf = (ys[2] + ys[3]) / 2; col = code[['carwhite', 'cardark', 'carblue', 'carwhite', 'cardark'][rc.integers(5)]]; at = lambda u, v, y: (c_[0] + d[0] * u + n[0] * v, yb + (yf - yb) * (u / 2.7 + .5) + y, c_[1] + d[1] * u + n[1] * v)
    CARD.append([round(float(c_[0]), 2), round((yb + yf) / 2, 3), round(float(c_[1]), 2), round(math.atan2(d[1], d[0]), 3), round(math.atan((yf - yb) / 2.7), 3), int([0, 1, 2, 3, 4, 0, 1, 1][rc.integers(8)]), int(rc.integers(8))])
    CARS.append(F_); return True
BUSP = [e['p'][0] for e in osm() if e['type'] == 'node' and e.get('p') and e.get('tags', {}).get('highway') == 'bus_stop']
free2 = unary_union([solidp.buffer(.5), LY['stair'], LY['side'], LY['ped'], LY['foot'], XA] + [P_.buffer(.3) for P_ in DECK] + [LineString(w['c']).buffer(1.1) for w in ways if w['walk']]); shapely.prepare(free2)
nc = 0
for q in bl:  # 칸 금과 다음 금 사이
    c0 = np.array(q.centroid.coords[0]); r_ = np.array(q.minimum_rotated_rectangle.exterior.coords)[:4]; u, v = r_[1] - r_[0], r_[2] - r_[1]; d = u if np.hypot(*u) > np.hypot(*v) else v; d = d / np.hypot(*d); c_ = c0 + np.array([-d[1], d[0]]) * 1.25
    if rc.random() > .5 or not LY['park'].buffer(-.4).contains(Point(c_).buffer(1.6)) or free2.intersects(Point(c_).buffer(1.9)) or any(math.dist(c_, k.centroid.coords[0]) < 2.3 for k in CARS): continue
    nc += car(c_, d * (1 if rc.random() < .7 else -1), rc.integers(5))
for w in cars:
    if w['id'] not in BAYS: continue
    L_ = LineString(w['c'])
    for sg in (-1, 1):
        for s in np.arange(9, L_.length - 9, 6.0):
            if rc.random() > .42: continue
            a, b = L_.interpolate(s - .5), L_.interpolate(s + .5); d = np.array([b.x - a.x, b.y - a.y]); c_ = np.array([(a.x + b.x) / 2, (a.y + b.y) / 2]) + np.array([-d[1], d[0]]) * sg * (w['w'] / 2 - 1.15); F_ = LineString([c_ - d * 2.6, c_ + d * 2.6]).buffer(1.05)
            o_ = [v for v in cars if v is not w and LineString(v['c']).distance(Point(c_)) < v['w'] / 2 + 4]
            if o_ or free2.intersection(F_).area > .3 or any(math.dist(c_, e) < 9 for e in BUSP): continue
            nc += car(c_, d if sg > 0 else -d, rc.integers(5))
# 테니스 코트: 선, 그물, 둘레 철망(OSM 코트 자리에 규격 23.77 x 10.97m을 나눠 놓는다)
nt = 0; TLINE = []
for e in osm():
    if e['type'] != 'way' or e.get('tags', {}).get('sport') != 'tennis' or len(e.get('p', [])) < 4: continue
    q = Polygon(e['p']).buffer(0); r = np.array(q.minimum_rotated_rectangle.exterior.coords)[:4]; m_ = r.mean(0)
    if not (X0 < m_[0] < X1 and Z0 < m_[1] < Z1) or solidp.intersection(q).area > 8: continue
    u, v = r[1] - r[0], r[2] - r[1]; a, b = np.hypot(*u), np.hypot(*v); u, v = u / a, v / b; best = None
    for U, V_, A, B in ((u, v, a, b), (v, u, b, a)):  # U 쪽으로 코트를 나란히, V 쪽이 코트 길이
        n = int(A // 14.6)
        if B >= 27 and n and (best is None or n > best[0]): best = (n, U, V_, A, B)
    if not best: continue
    n, U, V_, A, B = best; g_ = lambda p: float(gf(*p)); P2 = lambda c, s, t: tuple(c + U * s + V_ * t)
    for i in range(n):
        c = m_ + U * ((i + .5) * A / n - A / 2); hw, sw, hl = 5.485, 4.115, 11.885; TLINE += [LineString([P2(c, s0, t0), P2(c, s1, t1)]).buffer(.04, cap_style='square') for s0, t0, s1, t1 in [(-hw, s * hl, hw, s * hl) for s in (-1, 1)] + [(s, -hl, s, hl) for s in (-hw, hw, -sw, sw)] + [(-sw, s * 6.4, sw, s * 6.4) for s in (-1, 1)] + [(0, -6.4, 0, 6.4)]]
        e0, e1 = P2(c, -6.4, 0), P2(c, 6.4, 0); y0, y1 = g_(e0), g_(e1); at = lambda s, k: (*[(P2(c, s, 0))[0]], (y0 + y1) / 2 + k, P2(c, s, 0)[1])
        for s in (-6.4, 6.4): tube(at(s, -.1), at(s, 1.12), .05, .05, code['guard'])
        beam(at(-6.4, 1.03), at(6.4, 1.03), .03, .07, code['white']); [beam(at(-6.4, k), at(6.4, k), .012, .012, code['dark']) for k in np.arange(.12, 1., .16)]; [beam(at(s, .05), at(s, 1.0), .012, .012, code['dark'], (U[0], 0, U[1])) for s in np.arange(-6.2, 6.3, .4)]; nt += 1
    R_ = [P2(m_, s * A / 2, t * B / 2) for s, t in ((-1, -1), (1, -1), (1, 1), (-1, 1))]; F_ = LineString(R_ + R_[:1]); L_ = F_.length; k_ = np.arange(0, L_, 2.9)
    for s0 in k_:
        s1 = min(L_, s0 + 2.9); p_, q_ = F_.interpolate(s0), F_.interpolate(s1)
        if abs(s0 - A / 2) < 2.2 or solidp.distance(p_) < .3 or LY['road'].contains(p_): continue  # 드나드는 문
        ya, yb = g_((p_.x, p_.y)), g_((q_.x, q_.y)); tube((p_.x, ya - .2, p_.y), (p_.x, ya + 3.05, p_.y), .035, .035, code['green'], 5)
        for k in (.08, 1.05, 2.05, 3.02): beam((p_.x, ya + k, p_.y), (q_.x, yb + k, q_.y), .035, .035, code['green'])
        for t in np.arange(.12, 1, .125): x_, z_ = p_.x + (q_.x - p_.x) * t, p_.y + (q_.y - p_.y) * t; y_ = ya + (yb - ya) * t; beam((x_, y_ + .08, z_), (x_, y_ + 3.02, z_), .008, .008, code['green'], (U[0], 0, U[1]))
line_(TLINE); log('tennis courts', nt)
# 넓은 빈 포장: 길·문·건물에서 떨어진 자리에 화단과 나무, 벤치를 놓는다(자리는 추정)
rp = np.random.default_rng(41); PL = shapely.make_valid(unary_union([LY['paved'], LY['ped']])).buffer(0); keep_ = unary_union([LineString(w['c']).buffer(w['w'] / 2 + 1.3) for w in ways if w['walk'] or w['bridge']] + [Polygon(p).buffer(4.5) for p, _, _ in net['pads']] + [solidp.buffer(3.6), LY['stair'].buffer(2.5), LY['road'].buffer(2.2)] + [k.buffer(1.5) for k in CARS] + [P_.buffer(1.5) for P_ in DECK] + [LineString(q).buffer(3) for q in START.values()] + [LineString([b['w'][:2], b['w'][2:]]).buffer(3) for b in [] ])
free3 = PL.difference(keep_).buffer(-1.7); npl = 0
for g in getattr(free3, 'geoms', [free3]):
    if g.area < 14 or g.geom_type != 'Polygon': continue
    b_ = g.bounds; near_ = min(TOP, key=lambda b: b['poly'].distance(g)); r = np.array(near_['poly'].minimum_rotated_rectangle.exterior.coords)[:2]; u = r[1] - r[0]; u = u / np.hypot(*u); v = np.array([-u[1], u[0]]); c0 = np.array(g.representative_point().coords[0]); R = int(max(b_[2] - b_[0], b_[3] - b_[1]) / 11) + 2; shapely.prepare(g)
    for i in range(-R, R + 1):
        for j in range(-R, R + 1):
            c = c0 + u * i * 11.5 + v * j * 11.5
            if not g.contains(Point(c)): continue
            wide = g.contains(Point(c).buffer(2.4)); hu, hv = (2.6, 1.15) if wide else (.8, .8); P2 = lambda s, t: tuple(c + u * s + v * t); q = [P2(s * hu, t * hv) for s, t in ((-1, -1), (1, -1), (1, 1), (-1, 1))]; ys = [gf(*p) for p in q]
            if max(ys) - min(ys) > .7: continue
            top = max(ys) + .42; at = lambda s, t, y: (P2(s, t)[0], y, P2(s, t)[1])
            for s0, t0, s1, t1 in ((-hu, -hv, hu, -hv), (hu, -hv, hu, hv), (hu, hv, -hu, hv), (-hu, hv, -hu, -hv)): beam(at(s0, t0, top - .3), at(s1, t1, top - .3), .2, .76, code['greystone'])
            quad(at(-hu, -hv, top - .06), at(-hu, hv, top - .06), at(hu, hv, top - .06), at(hu, -hv, top - .06), code['grass'])
            y_ = float(top) - .1; HEDGE_T = np.concatenate([np.array(HEDGE_T, float).reshape(-1, 5), [[*P2(rp.uniform(-.3, .3), 0)[:1], y_, P2(rp.uniform(-.3, .3), 0)[1], rp.uniform(5.2, 7.6), rp.choice([0, 3, 0, 1])]]] + ([[[P2(s, .15)[0], y_, P2(s, .15)[1], rp.uniform(.55, .8), 4] for s in (-1.8, 1.75)]] if wide else []))
            if wide and rp.random() < .6:  # 등받이 없는 벤치
                for k in (-.17, 0, .17): beam(at(-.9, hv + .62 + k, top + .03), at(.9, hv + .62 + k, top + .03), .14, .05, code['timber'])
                for s in (-.65, .65): beam(at(s, hv + .44, top - .22), at(s, hv + .8, top - .22), .08, .44, code['dark'])
            CARS.append(Polygon(q).buffer(.1, join_style='mitre')); npl += 1
log('planters', npl, 'at 906', sum(k.centroid.distance(Point(530, -277)) < 30 for k in CARS), free3.intersection(Point(530, -277).buffer(25)).area, PL.intersection(Point(530, -277).buffer(25)).area, keep_.intersection(Point(530, -277).buffer(25)).area)
# 관악로 중앙분리대: 오가는 두 길 사이를 폭에 맞춰 나눈다
A_, B_ = (next(LineString(w['c']) for w in ways if w['id'] == i) for i in (486084839, 605434644)); wa, wb = (next(w['w'] for w in ways if w['id'] == i) for i in (486084839, 605434644)); M_ = []; nm = 0
for s in np.arange(0, A_.length, 3.):
    p = A_.interpolate(s); q = B_.interpolate(B_.project(p)); d = p.distance(q); M_.append(((p.x + (q.x - p.x) * wa / (wa + wb), p.y + (q.y - p.y) * wa / (wa + wb)) if 9 < d < 24 and X0 + 3 < p.x < X1 - 3 and Z0 + 3 < p.y < Z1 - 3 else None))
for a, b in zip(M_, M_[1:]):
    if not a or not b or math.dist(a, b) > 6: continue
    L_ = LineString([a, b])
    if any(L_.distance(LineString(w['c'])) < w['w'] / 2 for w in cars if w['id'] not in (486084839, 605434644, 256125342)) or L_.distance(XA) < 2 or not road.buffer(-1).contains(L_): continue
    ya, yb = gf(*a), gf(*b); beam((a[0], ya + .04, a[1]), (b[0], yb + .04, b[1]), .62, .34, code['greystone']); beam((a[0], ya + .7, a[1]), (b[0], yb + .7, b[1]), .06, .3, code['guard']); beam((a[0], ya + 1.02, a[1]), (b[0], yb + 1.02, b[1]), .07, .06, code['guard']); tube((a[0], ya, a[1]), (a[0], ya + 1.05, a[1]), .06, .06, code['guard'], 6)
    paint([L_.parallel_offset(o, 'left').buffer(.065, cap_style='flat') for o in (-.62, .62)], code['yellow']); nm += 1
# 맨홀과 빗물받이
disc = lambda p, r: Point(p).buffer(r, 6); MH, MI, DR = [], [], []
for w in cars:
    if w['w'] < 5: continue
    L_ = LineString(w['c'])
    for k, s in enumerate(np.arange(14 + (w['id'] % 17), L_.length - 4, 41.)):
        a, b = L_.interpolate(s - .5), L_.interpolate(s + .5); t = np.array([b.x - a.x, b.y - a.y]); t = t / (np.hypot(*t) + 1e-9); n = np.array([-t[1], t[0]]); p = np.array([(a.x + b.x) / 2, (a.y + b.y) / 2]); c = p + n * w['w'] * (.2 if k % 2 else -.22); MH.append(disc(c, .37).difference(disc(c, .31))); MI.append(disc(c, .31))
        for s_ in (-1, 1): c = p + t * 7 * s_ + n * s_ * (w['w'] / 2 - .24); DR.append(LineString([c - t * .27, c + t * .27]).buffer(.17, cap_style='flat'))
clean_ = road.buffer(-.05).difference(XA); inr = lambda gs: [g for g in gs if clean_.contains(g)]; shapely.prepare(clean_); paint(inr(MH), code['dark']); paint(inr(MI), code['darkstone']); paint(inr(DR), code['dark']); log('manholes', len(MH), 'median', nm)
# 외국인 기숙사 앞: 둥근 마당을 감싸는 곡선 지붕길(사진을 눈으로 보고 정함, 치수 추정)
(cx, cz), r_, _ = ROUND[0]; an = np.radians(np.arange(88, 296, 8)); yt = max(gf(cx + 11 * math.cos(a), cz + 11 * math.sin(a)) for a in an) + 2.95; at = lambda a, r, y: (cx + r * math.cos(a), y, cz + r * math.sin(a))
for a, b in zip(an, an[1:]):
    r0, r1 = 9.9, 12.3; quad(at(a, r0, yt + .4), at(a, r1, yt + .4), at(b, r1, yt + .4), at(b, r0, yt + .4), code['deck']); quad(at(b, r0, yt), at(b, r1, yt), at(a, r1, yt), at(a, r0, yt), code['timber'])
    for r, f in ((r0, 1), (r1, -1)): q = [at(a, r, yt - .06), at(b, r, yt - .06), at(b, r, yt + .5), at(a, r, yt + .5)]; quad(*(q if f > 0 else q[::-1]), code['canopy']); quad(*(q if f < 0 else q[::-1]), code['canopy'])
for a in an[::3]:
    for r in (10.4, 11.9): p = at(a, r, 0); y = gf(p[0], p[2]); tube((p[0], y - .2, p[2]), (p[0], yt, p[2]), .11, .11, code['greystone'], 10); CARS.append(Point(p[0], p[2]).buffer(.2, 2))
# 체육관(71동)과 71-1동을 잇는 흰 지붕 건물: 있다는 것만 확인했고 크기·입면은 추정. 1층은 트여 걸어서 지난다
g0, n = np.array([46.0, -789.2]), np.array([.368, .930]); t = np.array([n[1], -n[0]]); LL = 33.5; hw = 5.2; y0 = max(gf(*(g0 + n * s)) for s in (2, 12, 22, 31)); at = lambda s, o, y: (g0[0] + n[0] * s + t[0] * o, y, g0[1] + n[1] * s + t[1] * o)
def slab(s0, s1, o0, o1, a, b, c):
    q = [at(s0, o0, 0), at(s1, o0, 0), at(s1, o1, 0), at(s0, o1, 0)]; f = lambda p, y: (p[0], y, p[2])
    for i in range(4): quad(f(q[i], a), f(q[(i + 1) % 4], a), f(q[(i + 1) % 4], b), f(q[i], b), c); quad(f(q[i], b), f(q[(i + 1) % 4], b), f(q[(i + 1) % 4], a), f(q[i], a), c)
    quad(*[f(p, b) for p in q], c); quad(*[f(p, b) for p in q[::-1]], c); quad(*[f(p, a) for p in q], c)
slab(0, LL, -hw, hw, y0 + 3.5, y0 + 4.3, code['canopy']); slab(0, LL, -hw + .25, hw - .25, y0 + 4.3, y0 + 7.0, code['glass']); slab(0, LL, -hw, hw, y0 + 7.0, y0 + 7.9, code['canopy'])
for s in np.arange(1.2, LL, 3.2):
    for o in (-hw + .15, hw - .15): beam(at(s, o, y0 + 4.2), at(s, o, y0 + 7.1), .1, .14, code['white'], (n[0], 0, n[1]))
for s in np.arange(3.5, LL - 1, 6.6):
    for o in (-hw + .7, hw - .7): p = at(s, o, 0); g_ = gf(p[0], p[2]); tube((p[0], g_ - .3, p[2]), (p[0], y0 + 3.6, p[2]), .24, .24, code['greystone'], 12); CARS.append(Point(p[0], p[2]).buffer(.32, 3))
# 공대폭포: 못 동쪽 돌벽에서 떨어지는 물과 바위(폭포가 있다는 이름만 확인, 모양은 추정)
FL = [np.array(p) for p in ((110.2, 690.6), (112.7, 695.8), (108.3, 701.3))]; code.setdefault('fall', len(code)); cw = np.array([100., 699.]); LF = LineString(FL); rf = np.random.default_rng(3)
for s0, s1 in ((.6, 3.6), (4.5, 7.9), (8.7, 11.6)):
    ks = []
    for a in np.arange(s0, s1 + .01, .5):
        pa = np.array(LF.interpolate(a).coords[0]); inn = (cw - pa) / np.hypot(*(cw - pa)); hs = [(o, gf(*(pa - inn * o))) for o in np.arange(0, 8.1, .4)]; k = max(range(1, len(hs)), key=lambda i: hs[i][1] - hs[i - 1][1]); ks.append((hs[k - 1][0] - .15, hs[min(k + 1, len(hs) - 1)][1], max(136.6, hs[max(0, k - 2)][1])))
    dw, yt_, lo_ = np.median(np.array(ks), 0); lo_ = 136.6; dw = max(k[0] for k in ks) * .5 + dw * .5; prof = [(-dw - .9, yt_ + .1), (-dw, yt_ + .08), (-dw + .25, yt_ - .45), (-dw + .42, (yt_ + lo_) / 2), (-dw + .55, lo_ + .2), (-dw + 1.0, lo_ + .05)]
    for a in np.arange(s0, s1 - .01, .5):
        pa, pb = (np.array(LF.interpolate(v).coords[0]) for v in (a, min(s1, a + .5))); inn = cw - np.array(LF.interpolate((s0 + s1) / 2).coords[0]); inn = inn / np.hypot(*inn)
        for (o0, h0), (o1, h1) in zip(prof, prof[1:]): f = lambda p, o, h: (p[0] + inn[0] * o, h, p[1] + inn[1] * o); quad(f(pa, o0, h0), f(pa, o1, h1), f(pb, o1, h1), f(pb, o0, h0), code['fall']); quad(f(pb, o0, h0), f(pb, o1, h1), f(pa, o1, h1), f(pa, o0, h0), code['fall'])
for k in range(46):  # 물이 떨어지는 자리부터 못까지 흩어진 바위
    q = np.array(LF.interpolate(rf.uniform(0, LF.length)).coords[0]); inn = (cw - q) / np.hypot(*(cw - q)); q = q - inn * rf.uniform(-.7, 3.4); r_ = rf.uniform(.35, .95); rock(q[0], max(136.4, gf(*q)) + r_ * .12, q[1], r_)
# 자전거 보관소: 대학원 생활관 동마다 하나(900동 사진의 초록 지붕, 자리는 추정)
nb_ = 0
for p, y, num in net['pads']:
    if num not in ('900', '901', '902', '903', '904', '905', '906', '919', '917', '931', '302', '301', '83', '220', '500'): continue
    c_ = Polygon(p).centroid; f_ = shapely.ops.nearest_points(LD['solid'], c_)[0]; n = np.array([c_.x - f_.x, c_.y - f_.y]); l_ = np.hypot(*n)
    if l_ < .4: continue
    n /= l_; t = np.array([-n[1], n[0]])
    for sd, o in [(s * k, o) for k in (9, 11, 13, 16) for s in (1, -1) for o in (2.4, 4, 6)]:
        q = np.array([f_.x, f_.y]) + t * sd + n * o; F_ = LineString([q - t * 3, q + t * 3]).buffer(1.15, cap_style='flat'); ys = [gf(*k) for k in list(F_.exterior.coords)[:4]]
        if solidp.distance(F_) < .3 or LY['road'].distance(F_) < .5 or LY['stair'].intersects(F_) or any(LineString(w['c']).distance(F_) < w['w'] / 2 for w in ways if w['walk'] and abs(w['c'][0][0] - q[0]) < 200) or any(k.distance(F_) < .6 for k in CARS) or max(ys) - min(ys) > .5: continue
        g_ = max(ys); at = lambda u, v, k: (q[0] + t[0] * u + n[0] * v, g_ + k, q[1] + t[1] * u + n[1] * v)
        for u in (-2.9, 0, 2.9): tube(at(u, -.9, -.4), at(u, -.9, 2.25), .045, .045, code['guard'], 6); beam(at(u, -1, 2.2), at(u, 1.15, 2.42), .05, .08, code['guard'])
        for i in range(6): a, b = -1.1 + i * .39, -1.1 + (i + 1) * .39; h = lambda v: 2.24 + .11 * (v + 1.1); quad(at(-3.1, a, h(a)), at(3.1, a, h(a)), at(3.1, b, h(b)), at(-3.1, b, h(b)), code['green']); quad(at(-3.1, b, h(b) - .03), at(3.1, b, h(b) - .03), at(3.1, a, h(a) - .03), at(-3.1, a, h(a) - .03), code['green'])
        beam(at(-2.8, -.35, .35), at(2.8, -.35, .35), .05, .05, code['guard'])
        for u in np.arange(-2.6, 2.7, .52):
            if rp.random() < .3: continue
            cc = code[['dark', 'redpave', 'carblue', 'white'][rp.integers(4)]]; e = rp.uniform(-.05, .05); w0, w1 = at(u + e, -.45, .33), at(u - e, .55, .33)  # 자전거: 바퀴 둘, 몸체, 안장, 손잡이
            for w_ in (w0, w1):
                an = np.linspace(0, 6.2832, 11); ring_ = [tuple(np.array(w_) + np.array([n[0] * .32 * math.cos(v), .32 * math.sin(v), n[1] * .32 * math.cos(v)])) for v in an]; [beam(a, b, .03, .03, code['tyre']) for a, b in zip(ring_, ring_[1:])]
            s_ = at(u, -.1, .82); hd = at(u, .42, .92); bb = at(u, .05, .32); [beam(a, b, .03, .035, cc) for a, b in ((bb, s_), (bb, hd), (s_, hd), (w0, s_), (w0, bb), (hd, w1))]; beam(at(u, -.22, .88), at(u, .02, .88), .11, .05, code['dark']); beam(at(u - .25, .4, .98), at(u + .25, .4, .98), .03, .03, code['dark'], (n[0], 0, n[1]))
        CARS.append(F_); nb_ += 1; break
log('bike racks', nb_)
# 동 번호 안내판: 문 앞마당 옆 귀퉁이(모양과 자리는 추정). 글자는 얇은 막대로 쓴다
SEG = {'0': [(0, 0, 0, 2), (0, 2, 1, 2), (1, 2, 1, 0), (1, 0, 0, 0)], '1': [(.6, 0, .6, 2), (.6, 2, .25, 1.6)], '2': [(0, 2, 1, 2), (1, 2, 1, 1), (1, 1, 0, 1), (0, 1, 0, 0), (0, 0, 1, 0)], '3': [(0, 2, 1, 2), (1, 2, 1, 0), (0, 1, 1, 1), (0, 0, 1, 0)], '4': [(0, 2, 0, 1), (0, 1, 1, 1), (1, 2, 1, 0)], '5': [(1, 2, 0, 2), (0, 2, 0, 1), (0, 1, 1, 1), (1, 1, 1, 0), (1, 0, 0, 0)], '6': [(1, 2, 0, 2), (0, 2, 0, 0), (0, 0, 1, 0), (1, 0, 1, 1), (1, 1, 0, 1)], '7': [(0, 2, 1, 2), (1, 2, .5, 0)], '8': [(0, 0, 0, 2), (0, 2, 1, 2), (1, 2, 1, 0), (1, 0, 0, 0), (0, 1, 1, 1)], '9': [(1, 1, 0, 1), (0, 1, 0, 2), (0, 2, 1, 2), (1, 2, 1, 0), (1, 0, 0, 0)], '-': [(.15, 1, .85, 1)]}
busy_ = unary_union([LY['road'].buffer(.4), LY['stair'].buffer(.5), LD['solid'].buffer(.35)] + [P_.buffer(.4) for P_ in DECK] + [k.buffer(.6) for k in CARS]); shapely.prepare(busy_); ns = 0
for p, y, num in net['pads']:
    if any(q not in SEG for q in num) or len(num) > 5: continue
    c_ = Polygon(p).centroid; f_ = shapely.ops.nearest_points(LD['solid'], c_)[0]; n = np.array([c_.x - f_.x, c_.y - f_.y]); l_ = np.hypot(*n)
    if l_ < .5: continue
    n /= l_; t = np.array([-n[1], n[0]])
    for sd, o in ((3.4, 1.6), (-3.4, 1.6), (3.4, 3.2), (-3.4, 3.2), (4.4, 2.2), (-4.4, 2.2)):
        q = np.array([f_.x, f_.y]) + t * sd + n * o; g_ = float(gf(*q)); F_ = LineString([q - t * .6, q + t * .6]).buffer(.15)
        if busy_.intersects(F_) or any(F_.distance(LineString(p_[2])) < p_[3] / 2 + .8 for p_ in LD['passages']) or abs(g_ - y) > .35: continue
        at = lambda u, k, d=0.: (q[0] + t[0] * u + n[0] * d, g_ + k, q[1] + t[1] * u + n[1] * d); W_ = max(.9, len(num) * .2 + .3); beam(at(-W_ / 2, .78), at(W_ / 2, .78), .07, .84, code['dark']); beam(at(-W_ / 2, 1.23), at(W_ / 2, 1.23), .075, .06, code['metal']); [beam(at(s * (W_ / 2 - .1), -.3), at(s * (W_ / 2 - .1), .4), .06, .06, code['metal'], (n[0], 0, n[1])) for s in (-1, 1)]
        x0_ = (len(num) * .2 - .07) / 2
        for i, ch in enumerate(num):
            for a, b, c2, d in SEG[ch]: beam(at(x0_ - i * .2 - a * .13, .72 + b * .15, .04), at(x0_ - i * .2 - c2 * .13, .72 + d * .15, .04), .012, .032, code['white'], (0, 1, 0) if b == d else (t[0], 0, t[1]))
        ns += 1; break
log('door signs', ns)
for (x, z), r, n in KIOSK:  # 흰 벽과 검은 루버창, 유리 뿔 지붕
    an = [math.tau * i / n for i in range(n + 1)]; y = min(gf(x + r * math.cos(u), z + r * math.sin(u)) for u in an); h = 3.1; at = lambda u, R, k: (x + R * math.cos(u), y + k, z + R * math.sin(u)); ap = (x, y + h + 2.6, z); R = r + .55
    for u, v in zip(an, an[1:]):
        quad(at(v, r, -.8), at(u, r, -.8), at(u, r, h), at(v, r, h), code['white']); quad(at(v, R, h), at(u, R, h), at(u, R, h + .42), at(v, R, h + .42), code['dark']); quad(at(u, r - .1, h), at(u, R, h), at(v, R, h), at(v, r - .1, h), code['dark'])
        tri3([at(v, R, h + .42), at(u, R, h + .42), ap], code['glass']); beam(at(u, R, h + .44), ap, .07, .07, code['white']); mi = lambda q: tuple((np.array(at(q, R, h + .42)) + np.array(ap)) / 2); beam(mi(u), mi(v), .05, .05, code['white'])
        a, b = np.array(at(u, r + .02, 0)), np.array(at(v, r + .02, 0)); P2 = lambda t, k: tuple(a + (b - a) * t + [0, k, 0]); quad(P2(.72, .95), P2(.28, .95), P2(.28, 2.45), P2(.72, 2.45), code['dark'])
        for k in np.arange(1.05, 2.45, .16): beam(P2(.28, k), P2(.72, k), .05, .03, code['fin'])
    CARS.append(Polygon([at(u, r, 0)[::2] for u in an[:-1]]))
pickle.dump([np.array(k.exterior.coords).tolist() for k in CARS], open(W + 'cars.pkl', 'wb')); pickle.dump(CARD, open(W + 'card.pkl', 'wb')); log('parked cars', nc)
