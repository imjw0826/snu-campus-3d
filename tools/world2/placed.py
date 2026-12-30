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
CARS = []; rc = np.random.default_rng(29)
def car(c_, d, kind):
    d = np.array(d, float) / np.hypot(*d); n = np.array([-d[1], d[0]]); l, w_ = (4.5, 1.8) if kind < 3 else (4.7, 1.88); hgt = 1.45 if kind < 3 else 1.68; F_ = Polygon([np.array(c_) + d * u + n * v for u, v in ((-l / 2, -w_ / 2), (l / 2, -w_ / 2), (l / 2, w_ / 2), (-l / 2, w_ / 2))]); ys = [gf(*(np.array(c_) + d * u + n * v)) for u in (-1.35, 1.35) for v in (-.75, .75)]
    if max(ys) - min(ys) > .5: return False
    yb = (ys[0] + ys[1]) / 2; yf = (ys[2] + ys[3]) / 2; col = code[['carwhite', 'cardark', 'carblue', 'carwhite', 'cardark'][rc.integers(5)]]; at = lambda u, v, y: (c_[0] + d[0] * u + n[0] * v, yb + (yf - yb) * (u / 2.7 + .5) + y, c_[1] + d[1] * u + n[1] * v)
    def loft(sec, cc, cap=True):  # 옆모습 단면 (u, 아래 y, 위 y, 반폭 아래, 반폭 위)
        for (u0, a0, b0, wa0, wb0), (u1, a1, b1, wa1, wb1) in zip(sec, sec[1:]):
            for s in (-1, 1): q = [at(u0, s * wa0, a0), at(u1, s * wa1, a1), at(u1, s * wb1, b1), at(u0, s * wb0, b0)]; quad(*(q if s > 0 else q[::-1]), cc)
            quad(at(u0, wb0, b0), at(u1, wb1, b1), at(u1, -wb1, b1), at(u0, -wb0, b0), cc)
        for i, s in ((0, -1), (-1, 1)): u, a, b, wa, wb = sec[i]; q = [at(u, -wa, a), at(u, wa, a), at(u, wb, b), at(u, -wb, b)]; quad(*(q if s < 0 else q[::-1]), cc)
    h = w_ / 2; loft([(-l / 2, .45, .82, h - .16, h - .2), (-l / 2 + .15, .28, .95, h - .04, h - .1), (-l / 2 + .9, .24, 1.0, h, h - .08), (l / 2 - 1.2, .24, .93, h, h - .08), (l / 2 - .2, .28, .74, h - .06, h - .14), (l / 2, .42, .62, h - .2, h - .24)], col)
    back = -l / 2 + (.55 if kind < 3 else .2); loft([(back, .96, 1.0, h - .1, h - .12), (back + .62, .96, hgt - .05, h - .1, h - .3), (.35, .94, hgt - .03, h - .1, h - .3), (l / 2 - 1.15, .92, .96, h - .1, h - .14)], code['glass']); beam(at(back + .6, 0, hgt - .02), at(.4, 0, hgt), 2 * (h - .27), .07, col)
    for u in (-1.35, 1.35):
        for v in (-1, 1): p = np.array(at(u, v * (h - .2), .33)); q = np.array(at(u, v * (h + .01), .33)); tube(p, q, .33, .33, code['tyre'], 12); an = np.linspace(0, 6.2832, 13); [tri3([q, q + [d[0] * .33 * math.cos(x_), .33 * math.sin(x_), d[1] * .33 * math.cos(x_)], q + [d[0] * .33 * math.cos(y_), .33 * math.sin(y_), d[1] * .33 * math.cos(y_)]][:: v if v > 0 else -1], code['tyre']) for x_, y_ in zip(an, an[1:])]
    for s in (-1, 1): beam(at(l / 2 - .06, s * (h - .42), .62), at(l / 2 + .005, s * (h - .42), .62), .3, .1, code['lamp']); beam(at(-l / 2 - .005, s * (h - .36), .76), at(-l / 2 + .06, s * (h - .36), .76), .26, .12, code['redpave'])
    CARS.append(F_); return True
BUSP = [e['p'][0] for e in osm() if e['type'] == 'node' and e.get('p') and e.get('tags', {}).get('highway') == 'bus_stop']
free2 = unary_union([solidp.buffer(.5), LY['stair'], LY['side'], LY['ped'], LY['foot'], XA] + [P_.buffer(.3) for P_ in DECK]); shapely.prepare(free2)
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
pickle.dump([np.array(k.exterior.coords).tolist() for k in CARS], open(W + 'cars.pkl', 'wb')); log('parked cars', nc)
