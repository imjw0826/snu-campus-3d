STAIRB = unary_union([LY['stair'], *[LineString(w_['c']).buffer(w_['w'] / 2) for w_ in ways if w_['type'] == 'steps' or w_['walk'] and not w_['bridge']]]).buffer(.15)
# features.py 안에서 읽는다: 자리를 정해 놓은 것들(보행 상판, 승강기, 주차장 문, 화단, 산울타리, 정류장, 차단기, 주차칸)
def slab(p, y, th, c, under='dark'):
    P_ = shapely.geometry.polygon.orient(Polygon(p), 1); t = np.array([np.array(q.exterior.coords)[:3] for q in shapely.constrained_delaunay_triangles(P_).geoms]); up = np.dstack([t[..., 0], np.full(t.shape[:2], y), t[..., 1]]); n = np.cross(up[:, 1] - up[:, 0], up[:, 2] - up[:, 0]); up[n[:, 1] < 0] = up[n[:, 1] < 0][:, [0, 2, 1]]; tri3(up, c); dn = up[:, [0, 2, 1]].copy(); dn[..., 1] = y - th; tri3(dn, code[under]); a = np.array(P_.exterior.coords)
    for u, v in zip(a, a[1:]): quad((u[0], y - th, u[1]), (u[0], y, u[1]), (v[0], y, v[1]), (v[0], y - th, v[1]), code['deck'])
    return P_
plate = slab
def shed(p, d, w, dp, h, glass=True):
    """정류장·쉼터: 기둥 넷, 얇은 지붕, 유리 뒷벽, 긴 의자. d는 길을 보는 방향."""
    n = np.array(d) / np.hypot(*d); t = np.array([-n[1], n[0]]); y = max(gf(*(np.array(p) + t * s)) for s in (-w / 2, 0, w / 2)); q = lambda s, o, k: (p[0] + t[0] * s + n[0] * o, y + k, p[1] + t[1] * s + n[1] * o)
    for s in (-w / 2 + .12, w / 2 - .12):
        beam(q(s, -dp / 2 + .1, -.4), q(s, -dp / 2 + .1, h), .12, .12, code['dark'], (1, 0, 0)); beam(q(s, dp / 2 - .25, h - .12), q(s, -dp / 2, h - .12), .09, .14, code['dark'])
    beam(q(-w / 2 - .2, .12, h + .05), q(w / 2 + .2, .12, h + .05), dp + .3, .1, code['canopy']); beam(q(-w / 2 - .22, dp / 2 + .28, h + .05), q(w / 2 + .22, dp / 2 + .28, h + .05), .05, .18, code['dark'])
    a, b, c_, e = q(-w / 2 + .2, -dp / 2 + .1, .35), q(w / 2 - .2, -dp / 2 + .1, .35), q(w / 2 - .2, -dp / 2 + .1, h - .3), q(-w / 2 + .2, -dp / 2 + .1, h - .3); beam(q(-w / 2 + .2, -dp / 2 + .1, h / 2 + .025), q(w / 2 - .2, -dp / 2 + .1, h / 2 + .025), .03, h - .65, code['clear']); beam(a, b, .05, .05, code['dark']); beam(e, c_, .05, .05, code['dark'])
    RAIL3.extend(np.array([[*q(a_, b_, 0)][::2] + [y], [*q(c1, d1, 0)][::2] + [y]]) for a_, b_, c1, d1 in ((-w / 2 + .1, -dp / 2 + .1, w / 2 - .1, -dp / 2 + .1), (-w / 2 + .5, -dp / 2 + .72, w / 2 - .5, -dp / 2 + .72), (-w / 2 + .5, -dp / 2 + .1, -w / 2 + .5, -dp / 2 + .72), (w / 2 - .5, -dp / 2 + .1, w / 2 - .5, -dp / 2 + .72)))  # 유리와 의자는 몸이 지나가지 못한다
    beam(q(-w / 2 + .5, -dp / 2 + .5, .45), q(w / 2 - .5, -dp / 2 + .5, .45), .42, .06, code['wood_deck']); [beam(q(s, -dp / 2 + .5, 0), q(s, -dp / 2 + .5, .43), .08, .3, code['dark'], (1, 0, 0)) for s in (-w / 2 + .8, w / 2 - .8)]
for S_ in SLABS:
    P_ = slab(S_['p'], S_['y'], S_['th'], code[S_.get('c', 'ped')]); y = S_['y']; DECK.append(P_); gaps = unary_union([box(*q) for q in S_['open']]); edge = P_.buffer(-.12).exterior.difference(gaps)
    for g in getattr(edge, 'geoms', [edge]):  # 붉은 갈색 세로살 난간
        if g.geom_type != 'LineString' or g.length < .4: continue
        g = g.simplify(.01); c_ = np.array(g.coords)
        if S_.get('wall'):  # 다리와 같은 콘크리트 난간벽
            for a, b in zip(c_, c_[1:]): beam((a[0], y + .42, a[1]), (b[0], y + .42, b[1]), .2, 1.3, code['deck']); beam((a[0], y + 1.1, a[1]), (b[0], y + 1.1, b[1]), .3, .09, code['deck'])
            continue
        for a, b in zip(c_, c_[1:]):
            L_ = math.dist(a, b); t = (b - a) / L_; m = max(1, int(L_ / .16)); beam((a[0], y + 1.16, a[1]), (b[0], y + 1.16, b[1]), .09, .05, code['dark']); beam((a[0], y + .06, a[1]), (b[0], y + .06, b[1]), .16, .12, code['deck'])
            for i in range(m + 1): q = a + (b - a) * i / m; beam((q[0], y - .42 if i % 1 == 0 else y, q[1]), (q[0], y + 1.14, q[1]), .035, .09, code['fin'], (t[1], 0, -t[0]))
    for x, z in S_['cols']:
        if road.distance(Point(x, z)) < .35: print('기둥이 찻길에 걸림', x, z); continue
        r_ = S_.get('colr', .36); tube((x, gf(x, z) - .8, z), (x, y - S_['th'], z), r_, r_, code['deck'], 16)
    b_ = P_.bounds
    for x in np.arange(b_[0] + 2.2, b_[2], 4.2) if S_.get('lamp', 1) else ():  # 밑면 둥근 등
        for z in np.arange(b_[1] + 2, b_[3], 4.6):
            if P_.buffer(-.8).contains(Point(x, z)): tube((x, y - S_['th'] - .03, z), (x, y - S_['th'] + .02, z), .2, .2, code['lamp'], 12); an = np.linspace(0, 6.2832, 13); [tri3([(x, y - S_['th'] - .03, z), (x + .2 * math.cos(u), y - S_['th'] - .03, z + .2 * math.sin(u)), (x + .2 * math.cos(v), y - S_['th'] - .03, z + .2 * math.sin(v))], code['lamp']) for u, v in zip(an, an[1:])]
for (x, z), y in LIFTS:
    g = gf(x, z) - .3; r = 1.05; top = y + 3.3
    for sx in (-1, 1):
        for sz in (-1, 1): beam((x + sx * r, g, z + sz * r), (x + sx * r, top, z + sz * r), .14, .14, code['dark'], (1, 0, 0))
    for k in np.arange(g + .4, top + .1, 2.2): [beam(a, b, .08, .1, code['dark']) for a, b in (((x - r, k, z - r), (x + r, k, z - r)), ((x - r, k, z + r), (x + r, k, z + r)), ((x - r, k, z - r), (x - r, k, z + r)), ((x + r, k, z - r), (x + r, k, z + r)))]
    for a, b in (((x - r, z - r), (x + r, z - r)), ((x + r, z - r), (x + r, z + r)), ((x + r, z + r), (x - r, z + r)), ((x - r, z + r), (x - r, z - r))): [beam((a[0], (k0 + min(k0 + 2.2, top)) / 2, a[1]), (b[0], (k0 + min(k0 + 2.2, top)) / 2, b[1]), .03, min(2.2, top - k0), code['clear']) for k0 in np.arange(g, top - .1, 2.2)]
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
HEDGE_T = []; hard_ = unary_union([LY[k].buffer(.38) for k in ('road', 'side', 'ped', 'foot', 'stair', 'paved', 'lot', 'park', 'trail', 'water', 'turf', 'court', 'sandcourt', 'tartan', 'sand', 'site')] + [solidp.buffer(.7)] + [Polygon(q[0]).buffer(1.5) for q in LAWNS]); shapely.prepare(hard_)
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
nb_ = ng_ = 0; STOPP = {}
for e in osm():
    t_ = e.get('tags', {}); 
    if e['type'] != 'node' or not e.get('p') or not (X0 < e['p'][0][0] < X1 and Z0 < e['p'][0][1] < Z1): continue
    p = np.array(e['p'][0]); k = ct.nearest(Point(p)); L_ = carL[k]; s = L_.project(Point(p)); c_ = np.array(L_.interpolate(s).coords[0]); a, b = L_.interpolate(max(0, s - 1)), L_.interpolate(min(L_.length, s + 1)); al = np.array([b.x - a.x, b.y - a.y]); al /= np.hypot(*al) + 1e-9
    if t_.get('highway') == 'bus_stop' and math.dist(p, c_) < 60:
        n = p - c_; n = n - al * (n @ al); n = n / np.hypot(*n) if np.hypot(*n) > .5 else np.array([-al[1], al[0]]); rw = cars[k]['w'] / 2
        q = c_ + n * (rw + .5); y = gf(*q); tube((q[0], y - .2, q[1]), (q[0], y + 2.5, q[1]), .035, .035, code['metal'], 8); beam((q[0] - n[0] * .02, y + 2.15, q[1] - n[1] * .02), (q[0] + n[0] * .04, y + 2.15, q[1] + n[1] * .04), .5, .62, code['green']); RAIL3.extend(np.array([[*(q - v_), y], [*(q + v_), y]]) for v_ in (al * .15, n * .15))
        if t_.get('name'): STOPP.setdefault(t_['name'], [round(float(v), 1) for v in q] + [round(float(v), 2) for v in al])  # 표지 자리와 길 방향: 검색 도착점이 여기서 정해진다
        if t_.get('shelter') == 'yes' or 'name' in t_ and '제2공학관' in t_['name']:
            for o in (rw + 2.6, rw + 3.4, rw + 4.2):
                q = c_ + n * o + al * 3; F_ = Polygon([q + al * u + n * v for u, v in ((-2.3, -.8), (2.3, -.8), (2.3, .9), (-2.3, .9))])
                if not F_.intersects(unary_union([road, solidp, LY['stair']])): shed(q, -n, 4.2, 1.4, 2.45); nb_ += 1; CLEAR.append(list(F_.buffer(1.2).exterior.coords)); break
    elif t_.get('barrier') in ('lift_gate', 'gate') and t_['barrier'] == 'lift_gate' and math.dist(p, c_) < 3:
        n = np.array([-al[1], al[0]]); r = cars[k]['w'] / 2; q = c_ + n * (r + .35); u = c_ - n * (r * .1); y = gf(*q); beam((q[0], y - .2, q[1]), (q[0], y + 1.05, q[1]), .34, .28, code['yellow'], (al[0], 0, al[1])); m = 7
        for i in range(m): a_, b_ = q + (u - q) * i / m, q + (u - q) * (i + 1) / m; beam((a_[0], y + .95 + 1.3 * i / m, a_[1]), (b_[0], y + .95 + 1.3 * (i + 1) / m, b_[1]), .06, .09, code['redpave' if i % 2 else 'white'])
        ng_ += 1
# 주차칸: 주차장 면마다 긴 쪽을 따라 한 줄 또는 두 줄
nk = 0; bl = []; _l13 = Polygon(LOT13).buffer(.6); _pk = LY['park'].difference(unary_union([_l13, Polygon(LOT15).buffer(.6)]))
for x0_, x1_, z0_, z1_ in ROWS13:  # 밝은 블록을 깐 두 줄짜리 칸: 가운데 선과 칸 선
    paint([t for t in shapely.constrained_delaunay_triangles(shapely.box(x0_, z0_, x1_, z1_).intersection(LY['park'])).geoms], code['deck'], gtree, GT_, GP_, .003); bl.append(LineString([(x0_, (z0_ + z1_) / 2), (x1_, (z0_ + z1_) / 2)]).buffer(.05))
    bl += [LineString([(x, z), (x, z + s_ * 5.2)]).buffer(.05, cap_style='flat') for x in np.arange(x0_, x1_ + .1, 2.6) for z, s_ in ((z0_, 1), (z1_, -1))]
bl += [LineString([(-120.3, z), (-115.2, z)]).buffer(.05, cap_style='flat') for z in np.arange(1088, 1127, 2.6)]
for q in getattr(_pk, 'geoms', [_pk]):
    if q.area < 260 or ST_APRON.contains(q.representative_point()): continue
    r = np.array(q.minimum_rotated_rectangle.exterior.coords)[:4]; u, v = r[1] - r[0], r[2] - r[1]
    if np.hypot(*u) < np.hypot(*v): r = np.roll(r, -1, 0); u, v = r[1] - r[0], r[2] - r[1]
    A_, B_ = np.hypot(*u), np.hypot(*v); u, v = u / A_, v / B_; rows = [(.4, 1)] + ([(B_ - .4, -1)] if B_ > 15.5 else []) + ([(B_ / 2, 1), (B_ / 2, -1)] if B_ > 32 else []); in_ = q.buffer(-.25)
    for o, sg in rows:
        for s in np.arange(.6, A_ - .4, 2.5):
            g = LineString([r[0] + u * s + v * o, r[0] + u * s + v * (o + sg * 5)]).intersection(in_)
            if not g.is_empty and g.length > 3.6: bl.append(g.buffer(.05, cap_style='flat')); nk += 1
bl += [LineString([(x, z), (x + 5, z)]).buffer(.05, cap_style='flat') for x in (-62.6, -57.6) for z in np.arange(1206, 1257, 2.6)] + [LineString([(-57.6, 1206), (-57.6, 1255.4)]).buffer(.05)]; _w311 = [LineString([(-75, z), (-70.2, z)]).buffer(.05, cap_style='flat') for z in np.arange(1224, 1255, 2.6)]; on(_w311, 'white')
line_(bl); log('bus shelters', nb_, 'lift gates', ng_, 'bay lines', nk)
# 뜬 계단다리
NAVS = []
for p0_, p1_, ya_, yb_, w_, _ in STEPBR:
    a, b = np.array(p0_, float), np.array(p1_, float); L_ = math.dist(a, b); t = (b - a) / L_; n = np.array([-t[1], t[0]]); k = max(2, int(round(abs(yb_ - ya_) / .156))); l0 = 1.4; run = (L_ - 2 * l0); m2 = k // 2; mid = 1.5 if k > 20 else 0; tr_ = (run - mid) / k; P3_ = lambda s, o, y: (a[0] + t[0] * s + n[0] * o, y, a[1] + t[1] * s + n[1] * o); r = w_ / 2
    prof_ = [(0, l0, ya_)]; s = l0
    for i in range(1, k + 1):
        e_ = s + tr_ + (mid if i == m2 else 0) + (l0 if i == k else 0); prof_.append((s, e_, ya_ + (yb_ - ya_) * i / k)); s = e_
    for (s0, s1, y), nx_ in zip(prof_, prof_[1:] + [None]):
        q = [P3_(s0, r, y), P3_(s1, r, y), P3_(s1, -r, y), P3_(s0, -r, y)]; tri = np.array([[q[0], q[1], q[2]], [q[0], q[2], q[3]]]); tri = tri if np.cross(tri[0, 1] - tri[0, 0], tri[0, 2] - tri[0, 0])[1] > 0 else tri[:, [0, 2, 1]]; tri3(tri, code['ped']); yb_ == Y12 and NAVS.extend(tuple(v_) for v_ in tri.reshape(-1, 3))
        if nx_: u, v = P3_(s1, r, y), P3_(s1, -r, y); quad(u, v, (v[0], nx_[2], v[2]), (u[0], nx_[2], u[2]), code['deck']); quad(v, u, (u[0], nx_[2], u[2]), (v[0], nx_[2], v[2]), code['deck'])
    for o in (-r, r): beam(P3_(l0, o, ya_ - .2), P3_(L_ - l0, o, yb_ - .2), .2, .5, code['deck' if yb_ == Y12 else 'fin']); beam(P3_(L_ - l0, o, yb_ - .2), P3_(L_, o, yb_ - .2), .2, .5, code['deck' if yb_ == Y12 else 'fin'])
    lo_ = [P3_(l0, r, ya_ - .45), P3_(L_ - l0, r, yb_ - .45), P3_(L_ - l0, -r, yb_ - .45), P3_(l0, -r, ya_ - .45)]; quad(*lo_, code['dark']); quad(*lo_[::-1], code['dark'])
    ss_ = np.r_[l0 - .25, l0, np.linspace(l0, L_ - l0, 12)[1:-1], L_ - l0, L_]
    for o in (-r + .08, r - .08): ss = ss_[:-1] if yb_ == Y12 and o < 0 else ss_; pp = [P3_(s, o, 0) for s in ss]; railing([(q[0], q[2]) for q in pp], np.interp(ss, [q[0] for q in prof_] + [L_], [q[2] for q in prof_] + [yb_]), 1.1, 'metal', 1.6, 4)
    DECK.append(LineString([a, b]).buffer(r + .3, cap_style='flat'))
    for s in np.arange(5, L_ - 3, 6.5):
        for o in (-r + .35, r - .35):
            q = P3_(s, o, 0); g_ = gf(q[0], q[2]); yy = float(np.interp(s, [l0, L_ - l0], [ya_, yb_])) - .4
            if yy - g_ > 1.2 and road.distance(Point(q[0], q[2])) > .3: tube((q[0], g_ - .5, q[2]), (q[0], yy, q[2]), .14, .14, code['deck' if yb_ == Y12 else 'fin'], 10)
# 콘크리트 다리: 상자보, 난간벽, 찻길 양옆 네모 기둥 짝
a, b = np.array(CBRIDGE['a']), np.array(CBRIDGE['b']); L_ = math.dist(a, b); t = (b - a) / L_; n = np.array([-t[1], t[0]]); r_ = next(w for w in ways if w['id'] == CBRIDGE['road']); X_ = LineString([a, b]).intersection(LineString(r_['c'])); sx = LineString([a, b]).project(X_); yb = CBRIDGE.get('y') or float(gf(X_.x, X_.y)) + CBRIDGE['clear']; hw = CBRIDGE['w'] / 2; at = lambda s, o, y: (a[0] + t[0] * s + n[0] * o, y, a[1] + t[1] * s + n[1] * o)
beam(at(0, 0, yb + .25), at(L_, 0, yb + .25), CBRIDGE['w'], .5, code['deck']); [beam(at(0, o, yb + CBRIDGE['h'] / 2 - .15), at(L_, o, yb + CBRIDGE['h'] / 2 - .15), .2, CBRIDGE['h'] + .3, code['deck']) for o in (-hw + .1, hw - .1)]; [beam(at(0, o, yb + CBRIDGE['h'] + .04), at(L_, o, yb + CBRIDGE['h'] + .04), .3, .09, code['deck']) for o in (-hw + .1, hw - .1)]
for s in (sx - r_['w'] / 2 - 1.0, sx + r_['w'] / 2 + 1.0, sx - r_['w'] / 2 - 11, sx + r_['w'] / 2 + 10):
    if not 1.5 < s < L_ - 1.5 or solidp.distance(Point(at(s, 0, 0)[::2])) < .8: continue
    for o in (-hw + .28, hw - .28): q = at(s, o, 0); beam((q[0], float(gf(q[0], q[2])) - .5, q[2]), (q[0], yb, q[2]), .55, .7, code['deck'], (n[0], 0, n[1]))
    beam(at(s, -hw, yb - .22), at(s, hw, yb - .22), .55, .45, code['deck']); DECK.append(LineString([at(s, -hw, 0)[::2], at(s, hw, 0)[::2]]).buffer(.4))
quad(at(0, -hw + .2, yb + .512), at(L_, -hw + .2, yb + .512), at(L_, hw - .2, yb + .512), at(0, hw - .2, yb + .512), code['deck'])
_f = lambda s0, s1, o0, o1, k, c: quad(at(s0, o0, yb + k), at(s1, o0, yb + k), at(s1, o1, yb + k), at(s0, o1, yb + k), code[c])  # 흰 타일과 줄눈, 양옆 붉은 줄(사진 035/web-google-02)
[_f(0, L_, s_ * (hw - .72) - .14, s_ * (hw - .72) + .14, .522, 'redpave') for s_ in (-1, 1)]; [_f(s_, s_ + .03, -hw + .2, hw - .2, .526, 'dark') for s_ in np.arange(.3, L_, .36)]; [_f(0, L_, o_, o_ + .025, .526, 'dark') for o_ in np.arange(-hw + .5, hw - .3, .33)]
quad(at(0, hw - .2, yb + .512), at(L_, hw - .2, yb + .512), at(L_, -hw + .2, yb + .512), at(0, -hw + .2, yb + .512), code['side'])  # 다리 바닥 타일(사진)
log('concrete bridge', yb)
# 줄무늬 길
for w in ways:
    if not w['t'].get('stripe') or w['t']['stripe'] == 3: continue
    L_ = LineString(w['c']); st_s = []
    for s in np.arange(1, L_.length, 2.4): st_s.append(shapely.ops.substring(L_, s, min(L_.length, s + .5)).buffer(w['w'] / 2 - .05, cap_style='flat'))
    on(st_s, 'redpave' if w['t']['stripe'] == 1 else 'greystone')
# 데크 밑을 막는 벽, 세로살 띠, 높은 마당의 난간, 줄바닥
def hold(p, y): RAILS.append(LineString(p)); RAIL3.append(np.c_[np.asarray(p, float), np.broadcast_to(y, len(p))])
for p_, y0_, y1_ in CUT62:
    for a, b in zip(p_, p_[1:]): beam((a[0], (y0_ + y1_) / 2 - .1, a[1]), (b[0], (y0_ + y1_) / 2 - .1, b[1]), .3, y1_ - y0_ - .2, code['deck'])
for p_, yt in UNDERW:
    for a, b in zip(p_, p_[1:]):
        m = max(1, int(math.dist(a, b) / 1.5)); q = [np.array(a) + (np.array(b) - a) * i / m for i in range(m + 1)]; hold(q, [gf(*v) for v in q])
        for u, v in zip(q, q[1:]): g_ = min(gf(*u), gf(*v)) - .4; g_ < yt and beam((u[0], (g_ + yt) / 2, u[1]), (v[0], (g_ + yt) / 2, v[1]), .24, yt - g_, code['deck'])
for (x, z), n_, y in STEELDOOR: t = np.array([-n_[1], n_[0]]); beam((x - t[0] * .5, y + 1.05, z - t[1] * .5), (x + t[0] * .5, y + 1.05, z + t[1] * .5), .12, 2.1, code['shutter'])
for p_, y0, y1, yg in LOUV:
    hold([np.array(v, float) for v in p_], y1 - 1.15);
    for a, b in zip(p_, p_[1:]):
        a, b = np.array(a, float), np.array(b, float); l_ = math.dist(a, b); t = (b - a) / l_; n = np.array([-t[1], t[0]])
        beam((a[0], (y0 + y1) / 2, a[1]), (b[0], (y0 + y1) / 2, b[1]), .1, y1 - y0, code['fin']); k = int(l_ / .32)
        for i in range(k):
            for s_ in (-1, 1): q = a + t * (i + .5) * l_ / k + n * .05 * s_; u, v = q - t * .1, q + t * .1; o = n * .09 * s_; P4 = lambda w_, y: (w_[0], y, w_[1]); quad(P4(u + o, y0), P4(v + o, y0), P4(v + o, y1), P4(u + o, y1), code['corten']); quad(P4(v + o, y0), P4(u + o, y0), P4(u + o, y1), P4(v + o, y1), code['corten'])
        if yg:
            quad((a[0], yg, a[1]), (b[0], yg, b[1]), (b[0], y0, b[1]), (a[0], y0, a[1]), code['glass']); quad((b[0], yg, b[1]), (a[0], yg, a[1]), (a[0], y0, a[1]), (b[0], y0, b[1]), code['glass'])
            for i in range(1, int(l_ / 1.6) + 1): q = a + t * min(l_ - .05, i * 1.6); beam((q[0], yg, q[1]), (q[0], y0, q[1]), .09, .14, code['dark'], (t[0], 0, t[1]))
for p_, y_ in STOPS: hold(p_, y_)
hold([np.array(v) for v in WALL300], 174.45)
for Q_ in PODIUM:
    e_ = Polygon(Q_['p']).buffer(-.14, join_style='mitre').exterior.difference(unary_union([box(*q) for q in Q_['open']]))
    for g in getattr(shapely.line_merge(e_) if e_.geom_type != 'LineString' else e_, 'geoms', [e_]):
        if g.length > .5: railing(np.array(g.simplify(.01).coords), np.full(len(g.simplify(.01).coords), Q_['y']), 1.1, 'metal', 1.8, 5, 0)
def flatdec(g, y, c): t = [np.array(q.exterior.coords)[:3] for h in getattr(g, 'geoms', [g]) if h.geom_type == 'Polygon' and h.area > .01 for q in shapely.constrained_delaunay_triangles(h).geoms]; t = [q if (q[1][0] - q[0][0]) * (q[2][1] - q[0][1]) - (q[1][1] - q[0][1]) * (q[2][0] - q[0][0]) < 0 else q[::-1] for q in t]; t and DEC.append((np.stack([np.c_[q[:, 0], np.full(3, y), q[:, 1]] for q in t]), code[c]))
_cp = Polygon(COURT).difference(unary_union([LineString(w['c']).buffer(w['w'] / 2) for w in ways if w['type'] == 'steps'])); _sq = unary_union([box(x - .75, z - .75, x + .75, z + .75) for x, z in TREE34])
flatdec(unary_union([box(-90, z, -60, z + .4) for z in np.arange(445.4, 484, 6)] + [box(x, 439, x + .4, 486) for x in np.arange(-86.2, -61, 5.2)]).intersection(_cp).difference(_sq), YC + .012, 'greystone'); flatdec(_sq, YC + .014, 'darkstone')
for x, z in [(x_ + 2.6, z_) for x_, z_ in TREE34[:9]] + [(-75.6, 466.5), (-80.8, 466.5)]:  # 긴 의자
    beam((x, YC + .44, z - 1), (x, YC + .44, z + 1), .46, .07, code['wood_deck']); [beam((x, YC, z + s_), (x, YC + .41, z + s_), .4, .1, code['dark'], (0, 0, 1)) for s_ in (-.75, .75)]; CARS_ = globals().setdefault('BENCH15', []); CARS_.append(box(x - .3, z - 1.05, x + .3, z + 1.05))
_top = unary_union([Polygon(p) for p, y in TIMBER if y == 178.6] + [Polygon(_g300), Polygon(TOP300)]); _band = [(1.7, 'lot'), (.4, 'sand'), (1.2, 'redpave'), (.4, 'sand'), (.9, 'lot'), (.55, 'redpave'), (.3, 'sand'), (.8, 'lot')]; _pl = LineString(PATH300); _z = 990.; _b = collections.defaultdict(list); i_ = 0
while _z < 1022: w_, c_ = _band[i_ % 8]; _b[c_].append(box(30, _z, 60, _z + w_)); _z += w_; i_ += 1
for c_, g in _b.items(): flatdec(unary_union(g).intersection(_top), 178.615, c_)
_s = _pl.project(Point(39.4, 1017.6)) - 3; _b = collections.defaultdict(list); _hold = _pl.buffer(2.75, cap_style='flat').difference(unary_union([_top, solidp, LY['road']])); _rest = _hold
while _s < _pl.length:
    w_, c_ = _band[i_ % 8]; g = shapely.ops.substring(_pl, _s, min(_pl.length, _s + w_)).buffer(3.2, cap_style='flat').intersection(_rest); _rest = _rest.difference(g); _b[c_].append(g); _s += w_; i_ += 1
for c_, g in _b.items(): on(g, c_, .012)
_e = _pl.offset_curve(2.9); _e = shapely.ops.substring(_e, _e.project(Point(35.4, 1015)), _e.length - 1.2); _e = _e if _e.distance(Point(28, 1030)) < 6 else _pl.offset_curve(-2.9); q = [np.array(_e.interpolate(s_).coords[0]) for s_ in np.linspace(_e.project(Point(35.4, 1015)), _e.length - 1.2, 16)]; h_ = [gf(*v) for v in q]; hold(q, h_)
for u, v, a, b in zip(q, q[1:], h_, h_[1:]):  # 줄바닥 서쪽 가의 세로살 난간
    beam((u[0], a + .4, u[1]), (v[0], b + .4, v[1]), .1, 1.5, code['fin']); k = max(1, int(math.dist(u, v) / .32))
    for j in range(k): c_ = u + (v - u) * (j + .5) / k; y = a + (b - a) * (j + .5) / k; beam((c_[0], y - .35, c_[1]), (c_[0], y + 1.17, c_[1]), .2, .26, code['corten'], (v[0] - u[0], 0, v[1] - u[1]))
# 세워 둔 차: 주차칸과 길가 칸 일부(위치·대수 임의)
# 달리는 차와 버스의 길: 도로망에서 잇고 오른쪽 차로로 민다
import heapq
GN = collections.defaultdict(list); NP_ = {}
for w in cars + [w for w in ways if w['id'] == 457001535]:  # 순환도로 다리도 잇는다
    if len(w['nodes']) < 2: continue
    L_ = LineString(w['c']); cs_ = np.r_[0, np.cumsum(np.hypot(*np.diff(np.array(w['c']), axis=0).T))]; sp_ = [L_.project(Point(q)) for q in w['p']]; ow = w['t'].get('oneway') == 'yes'
    if math.dist(w['p'][0], w['p'][-1]) < .1: continue
    for i in range(len(w['nodes']) - 1):
        a, b = w['nodes'][i], w['nodes'][i + 1]; NP_[a], NP_[b] = w['p'][i], w['p'][i + 1]; s_ = np.linspace(sp_[i], sp_[i + 1], max(2, int(abs(sp_[i + 1] - sp_[i]) / 3) + 1)); g_ = [(*L_.interpolate(v).coords[0], float(np.interp(v, cs_, w['h']))) for v in s_]; l_ = abs(sp_[i + 1] - sp_[i]) * (1 if w['w'] >= 6.8 else 1.8 if w['w'] >= 5.5 else 5); off = 0. if ow else w['w'] / 4
        GN[a].append((b, l_, g_, off)); ow or GN[b].append((a, l_, g_[::-1], off))
WN_ = {n for w in cars if w['w'] >= 5.5 for n in w['nodes']}; near_ = lambda q: q if isinstance(q, int) else min((n for n in NP_ if n in WN_), key=lambda n: math.dist(NP_[n], q))
def drive(via):
    out = []; ns_ = [near_(q) for q in via]
    for a, b in zip(ns_, ns_[1:]):
        D_ = {a: 0}; B_ = {}; h_ = [(0, a)]
        while h_:
            d, u = heapq.heappop(h_)
            if u == b: break
            if d > D_[u]: continue
            for v, l, g, o in GN[u]:
                if d + l < D_.get(v, 1e9): D_[v] = d + l; B_[v] = (u, g, o); heapq.heappush(h_, (d + l, v))
        if b not in D_: print('no route', a, b, via); return None
        seg = []; u = b
        while u != a: u, g, o = B_[u]; seg.append([(*q, o) for q in g])
        for g in seg[::-1]: out += g if not out else g[1:]
    p = np.array(out); p = p[np.r_[True, np.hypot(*np.diff(p[:, :2], axis=0).T) > .4]]; loop = math.dist(p[0, :2], p[-1, :2]) < 2; k = 5; m_ = 'wrap' if loop else 'edge'; sm_ = lambda v: np.convolve(np.pad(v, k // 2, mode=m_), np.ones(k) / k, 'valid')
    q = np.c_[sm_(p[:, 0]), sm_(p[:, 1])]; d = np.roll(q, -2, 0) - np.roll(q, 2, 0) if loop else np.gradient(q, axis=0); d /= np.hypot(*d.T)[:, None] + 1e-9; o = sm_(sm_(p[:, 3])); q = q + np.c_[-d[:, 1], d[:, 0]] * o[:, None]; q = np.c_[sm_(q[:, 0]), sm_(p[:, 2]), sm_(q[:, 1])]; return np.r_[q, q[:1]] if loop else q
RING = [(-285, -620), (-232, -180), (-289, 50), (-229, 380), (-155, 680), (-146, 800), (-195, 1030), (-55, 1430), (1, 1250), (4, 1060), (120, 740), (460, 60), (388, -140), (228, -200), (284, -480), (185, -690), (-55, -660), (-285, -620)]
ROUTES = [r_ for r_ in (drive(RING), drive(RING[::-1][:7] + [(120, 740), (-155, 680), (-229, 380), (-289, 50), (-232, -180), (-285, -620)]), drive([(388, -140), (523, -515), (603, -1403)]), drive([(603, -1403), (523, -515), (388, -140)]), drive([1834821185, 14241354276, 1883279816]), drive([14318585094, 14235997814])) if r_ is not None]; ROUTES = [r_[(r_[:, 0] > X0 + 8) & (r_[:, 0] < X1 - 8) & (r_[:, 2] > Z0 + 8) & (r_[:, 2] < Z1 - 8)] for r_ in ROUTES]
for r_ in ROUTES: print('route', len(r_), round(np.hypot(*np.diff(r_[:, [0, 2]], axis=0).T).sum()), 'max gap', np.hypot(*np.diff(r_[:, [0, 2]], axis=0).T).max().round(1), 'vs ground', np.percentile(r_[:, 1] - gf(r_[:, 0], r_[:, 2]), [0, 5, 95, 100]).round(2))
LANES = unary_union([LineString(r_[:, [0, 2]]).buffer(1.32) for r_ in ROUTES]); shapely.prepare(LANES)
CARS = [*BENCH15]; CARD = []; rc = np.random.default_rng(29)
CARS += [Point(p_).buffer(r_ + .8) for p_, r_, _ in KIOSK]  # 앞마당 정자 자리에는 차를 세우지 않는다
for q_, ((x0, z0), (x1, z1), n_, w_, yb_) in zip(WELLP, WELL):  # 채광 도랑: 낮은 턱과 난간
    a, b, c, d = (np.array(v) for v in ((x0, z0), (x0 + n_[0] * w_, z0 + n_[1] * w_), (x1 + n_[0] * w_, z1 + n_[1] * w_), (x1, z1))); o_ = np.array(n_) * .18; L_ = LineString([a, b, c, d]); m_ = [L_.interpolate(v) for v in np.linspace(0, L_.length, int(L_.length / 1.5) + 2)]; m_ = sorted({*np.linspace(0, L_.length, int(L_.length / 1.5) + 2).tolist(), math.dist(a, b), math.dist(a, b) + math.dist(b, c)}); pp = np.array([L_.interpolate(v).coords[0] for v in m_]); hh = [max(gf(*(v + o_)), gf(*(v + o_ * 3))) for v in pp]
    for u, v, h0, h1 in zip(pp, pp[1:], hh, hh[1:]): beam((u[0], h0 + .02, u[1]), (v[0], h1 + .02, v[1]), .2, .3, code['retain'])
    railing(pp, [h + .15 for h in hh], 1.0, 'dark', 1.5, 3, 0); CARS.append(Polygon(q_).buffer(.12, join_style='mitre'))
def car(c_, d, kind):
    d = np.array(d, float) / np.hypot(*d); n = np.array([-d[1], d[0]]); l, w_ = (4.5, 1.8) if kind < 3 else (4.7, 1.88); hgt = 1.45 if kind < 3 else 1.68; F_ = Polygon([np.array(c_) + d * u + n * v for u, v in ((-l / 2, -w_ / 2), (l / 2, -w_ / 2), (l / 2, w_ / 2), (-l / 2, w_ / 2))]); ys = [gf(*(np.array(c_) + d * u + n * v)) for u in (-1.35, 1.35) for v in (-.75, .75)]
    if max(ys) - min(ys) > .5 or any(Point(p_).buffer(r_ + .5).intersects(F_) for p_, r_, _ in KIOSK): return False
    yb = (ys[0] + ys[1]) / 2; yf = (ys[2] + ys[3]) / 2; col = code[['carwhite', 'cardark', 'carblue', 'carwhite', 'cardark'][rc.integers(5)]]; at = lambda u, v, y: (c_[0] + d[0] * u + n[0] * v, yb + (yf - yb) * (u / 2.7 + .5) + y, c_[1] + d[1] * u + n[1] * v)
    CARD.append([round(float(c_[0]), 2), round((yb + yf) / 2, 3), round(float(c_[1]), 2), round(math.atan2(d[1], d[0]), 3), round(math.atan((yf - yb) / 2.7), 3), int([0, 1, 2, 3, 4, 0, 1, 1][rc.integers(8)]), int(rc.integers(8))])
    CARS.append(F_); return True
# 아스팔트 마당: 가장자리를 따라 직각으로 세운 차(자리는 추정)
def lotcars():
    n_ = 0; ped_ = unary_union([Polygon(q).buffer(2.5) for q, _, _ in net['pads']] + [LineString(w['c']).buffer(w['w'] / 2 + .6) for w in ways if w['walk']] + [solidp.buffer(.7), LY['stair'].buffer(1), DOORV.buffer(.3)] + DECK); shapely.prepare(ped_)
    for g in getattr(LY['lot'], 'geoms', [LY['lot']]):
        if g.area < 160: continue
        ring = g.simplify(.6).exterior; c = np.array(ring.coords)
        for a, b in zip(c, c[1:]):
            l = math.dist(a, b)
            if l < 7: continue
            t = (b - a) / l; m = (a + b) / 2; n = np.array([-t[1], t[0]]); n = n if g.contains(Point(m + n * .5)) else -n
            for s in np.arange(1.6, l - 1.4, 2.55):
                q = a + t * s + n * 2.75; F_ = LineString([q - n * 2.35, q + n * 2.35]).buffer(1.0, cap_style='flat')
                if rc.random() > .62 or not g.contains(F_) or road.distance(F_) < 1.2 or ped_.intersects(F_) or any(k.distance(F_) < .25 for k in CARS): continue
                n_ += car(q, n if rc.random() < .6 else -n, rc.integers(5))
    return n_
BUSP = [e['p'][0] for e in osm() if e['type'] == 'node' and e.get('p') and e.get('tags', {}).get('highway') == 'bus_stop']
free2 = unary_union([solidp.buffer(.5), DOORV.buffer(.5), LY['stair'], LY['side'], LY['ped'], LY['foot'], XA] + [P_.buffer(.3) for P_ in DECK] + [LineString(w['c']).buffer(1.1) for w in ways if w['walk']]); shapely.prepare(free2)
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
            if rc.random() > (.78 if w['id'] in PACKED else .42): continue
            a, b = L_.interpolate(s - .5), L_.interpolate(s + .5); d = np.array([b.x - a.x, b.y - a.y]); c_ = np.array([(a.x + b.x) / 2, (a.y + b.y) / 2]) + np.array([-d[1], d[0]]) * sg * (w['w'] / 2 - 1.15); F_ = LineString([c_ - d * 2.6, c_ + d * 2.6]).buffer(1.05)
            o_ = [v for v in cars if v is not w and LineString(v['c']).distance(Point(c_)) < v['w'] / 2 + 4]
            if o_ or NOBAY.intersects(F_) or LANES.intersects(F_) or free2.intersection(F_).area > .3 or any(math.dist(c_, e) < 9 for e in BUSP): continue
            nc += car(c_, d if sg > 0 else -d, rc.integers(5))
nc += sum(car((-72.6, z), (1 if i_ % 3 else -1, 0), rc.integers(5)) for i_, z in enumerate(np.arange(1225.3, 1253, 2.6)) if rc.random() < .6)
log('street cars', nc); nl_ = lotcars(); nc += nl_; log('lot cars', nl_)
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
        beam(at(-6.4, 1.03), at(6.4, 1.03), .03, .07, code['white']); [beam(at(-6.4, k), at(6.4, k), .012, .012, code['dark']) for k in np.arange(.12, 1., .16)]; [beam(at(s, .05), at(s, 1.0), .012, .012, code['dark'], (1, 0, 0)) for s in np.arange(-6.2, 6.3, .4)]; nt += 1
    R_ = [P2(m_, s * A / 2, t * B / 2) for s, t in ((-1, -1), (1, -1), (1, 1), (-1, 1))]; F_ = LineString(R_ + R_[:1]); L_ = F_.length; k_ = np.arange(0, L_, 2.9)
    for s0 in k_:
        s1 = min(L_, s0 + 2.9); p_, q_ = F_.interpolate(s0), F_.interpolate(s1)
        if abs(s0 - A / 2) < 2.2 or STAIRB.intersects(LineString([p_, q_])) or solidp.distance(p_) < .3 or LY['road'].contains(p_): continue  # 드나드는 문
        ya, yb = g_((p_.x, p_.y)), g_((q_.x, q_.y)); RAIL3.append(np.array([[p_.x, p_.y, ya], [q_.x, q_.y, yb]])); tube((p_.x, ya - .2, p_.y), (p_.x, ya + 3.05, p_.y), .035, .035, code['green'], 5)
        for k in (.08, 1.05, 2.05, 3.02): beam((p_.x, ya + k, p_.y), (q_.x, yb + k, q_.y), .035, .035, code['green'])
        for t in np.arange(.12, 1, .125): x_, z_ = p_.x + (q_.x - p_.x) * t, p_.y + (q_.y - p_.y) * t; y_ = ya + (yb - ya) * t; beam((x_, y_ + .08, z_), (x_, y_ + 3.02, z_), .008, .008, code['green'], (1, 0, 0))
line_(TLINE); log('tennis courts', nt)
# 넓은 빈 포장: 길·문·건물에서 떨어진 자리에 화단과 나무, 벤치를 놓는다(자리는 추정)
rp = np.random.default_rng(41); PL = shapely.make_valid(unary_union([LY['paved'], LY['ped']])).buffer(0); keep_ = unary_union([Polygon(PLAZA[0]).buffer(9)] + [LineString(w['c']).buffer(w['w'] / 2 + 1.3) for w in ways if w['walk'] or w['bridge']] + [Polygon(p).buffer(4.5) for p, _, _ in net['pads']] + [solidp.buffer(3.6), LY['stair'].buffer(2.5), LY['road'].buffer(2.2)] + [k.buffer(1.5) for k in CARS] + [P_.buffer(1.5) for P_ in DECK] + [LineString(q).buffer(3) for q in START.values()] + [LineString([b['w'][:2], b['w'][2:]]).buffer(3) for b in [] ])
free3 = PL.difference(keep_).buffer(-1.7); npl = 0
for g in getattr(free3, 'geoms', [free3]):
    if g.area < 14 or g.geom_type != 'Polygon': continue
    b_ = g.bounds; near_ = min(TOP, key=lambda b: b['poly'].distance(g)); r = np.array(near_['poly'].minimum_rotated_rectangle.exterior.coords)[:2]; u = r[1] - r[0]; u = u / np.hypot(*u); v = np.array([-u[1], u[0]]); c0 = np.array(g.representative_point().coords[0]); R = int(max(b_[2] - b_[0], b_[3] - b_[1]) / 11) + 2; shapely.prepare(g)
    for i in range(-R, R + 1):
        for j in range(-R, R + 1):
            c = c0 + u * i * 11.5 + v * j * 11.5
            if not g.contains(Point(c)) or any(Polygon(q_).buffer(1).contains(Point(c)) for q_ in CLEAR): continue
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
# 외국인 기숙사 앞: 마당을 감싸는 단층 건물. 유리 가게 앞면, 짙은 처마띠, 걷는 옥상과 난간, 917동 쪽 계단
yb_, yt = DORM['y'], DORM['top']; DECK.append(slab(DORM['deck'], yt, .5, code['ped'])); fr = np.array(DORM['front']); cc_ = np.array([490.5, -603]); back = lambda p, d: tuple(np.array(p) + (np.array(p) - cc_) / np.hypot(*(np.array(p) - cc_)) * d)
Q3 = lambda p, y: (p[0], y, p[1]); face = [back(p, .9) for p in fr] + [(496.5, -613.9), (496.5, -623.9)]; edge_ = [back(p, -.05) for p in fr] + [(497.2, -613.3)]
for a, b in zip(edge_, edge_[1:]):
    quad(Q3(a, yt - .75), Q3(b, yt - .75), Q3(b, yt + .28), Q3(a, yt + .28), code['darkstone']); quad(Q3(b, yt - .75), Q3(a, yt - .75), Q3(a, yt + .28), Q3(b, yt + .28), code['darkstone'])
    a2, b2 = back(a, .28), back(b, .28); quad(Q3(a, yt + .28), Q3(b, yt + .28), Q3(b2, yt + .28), Q3(a2, yt + .28), code['darkstone']); quad(Q3(a2, yt + .28), Q3(b2, yt + .28), Q3(b, yt + .28), Q3(a, yt + .28), code['darkstone']); quad(Q3(b2, yt), Q3(a2, yt), Q3(a2, yt + .28), Q3(b2, yt + .28), code['darkstone'])
# 917동 아래 마당 문 앞: 유리벽을 세 칸 열고 양옆 유리벽으로 문까지 통로를 낸다(폭은 추정)
PASS = [(face[20], (482.7, -622.2)), ((488.3, -622.2), face[23])]
for a, b in [*zip(face[:20], face[1:21]), *zip(face[23:], face[24:]), *PASS]:
    quad(Q3(a, yb_), Q3(b, yb_), Q3(b, yt - .5), Q3(a, yt - .5), code['glass']); quad(Q3(b, yb_), Q3(a, yb_), Q3(a, yt - .5), Q3(b, yt - .5), code['glass']); d = np.subtract(b, a); l = np.hypot(*d); d = d / l
    for s in np.linspace(0, 1, max(2, int(l / 1.25) + 1)): q = np.add(a, np.subtract(b, a) * s); beam(Q3(q, yb_), Q3(q, yt - .5), .06, .1, code['white'], (d[0], 0, d[1]))
    for h in (.06, 2.2): beam(Q3(a, yb_ + h), Q3(b, yb_ + h), .1, .1, code['white'])
for q_ in (face[:21], face[23:], *PASS): CARS.append(LineString(q_).buffer(.12, cap_style='flat'))
beam(Q3(face[20], yt - .62), Q3(face[23], yt - .62), .14, .24, code['white'])
for z_ in (-614.6, -617.4, -620.2): beam((484.9, yt - .52, z_), (486.1, yt - .52, z_), .2, .03, code['lamp'])
for p in [q for i, q in enumerate(fr) if i % 4 == 2 and i != 22]: q = back(p, .45); tube(Q3(q, yb_ - .2), Q3(q, yt - .5), .17, .17, code['greystone'], 12); CARS.append(Point(q).buffer(.2, 2))
for p in fr[::2]: q = back(p, .6); beam((q[0] - .1, yt - .52, q[1]), (q[0] + .1, yt - .52, q[1]), .2, .03, code['lamp'])
railing([back(p, .14) for p in edge_], [yt + .28] * len(edge_), .85, 'dark', gap=1.1, bars=4); railing([(497.1, -613.3), (497.1, -621.6)], [yt] * 2, 1.1, 'dark', gap=1.1, bars=4)
slab([(497.2, -623.9), (499.3, -623.9), (499.3, -621.8), (497.2, -621.8)], yt, .4, code['ped']); nr = int(round((yt - yb_) / .165))
for i in range(1, nr): z_ = -621.8 + (i - 1) * .3; y_ = yt - i * (yt - yb_) / nr; beam((498.25, (y_ + yb_ - .1) / 2, z_), (498.25, (y_ + yb_ - .1) / 2, z_ + .3), 2.1, y_ - yb_ + .1, code['greystone'])
[railing([(x_, -621.8), (x_, -621.8 + nr * .3)], [yt, yb_], 1.0, 'dark', gap=1.1, bars=3) for x_ in (497.3, 499.2)]; railing([(499.25, -621.8), (499.25, -623.8)], [yt] * 2, 1.1, 'dark', gap=1.1, bars=4)
for a, b in zip(fr[3:-4], fr[4:-3]):  # 난간 안쪽 낮은 화단
    if solidp.distance(LineString([a, b])) > 3.4: m_ = [Q3(back(q, .75), yt + .2) for q in (a, b)]; beam(*m_, .7, .4, code['deck']); HEDGE_T = np.concatenate([HEDGE_T, [(*(np.array(m_[0]) * (1 - u) + np.array(m_[1]) * u + [0, .15, 0]), .62, 5 + 8 * k) for k, u in ((3, .25), (11, .75))]])
# 유리 로비: 비탈에 드러난 민벽 앞에 바닥부터 천장까지 유리, 금빛 문틀, 파란 안내판
for q_ in LOBBY:
    f_ = next(b for b in net['buildings'] if b['id'] == q_['id']); m_ = next(m for m in json.load(open(OUT + 'buildings/manifest.json')) if q_['id'] in m['id']); e_ = Point(m_['origin']['x'] + m_['entrance']['x'], m_['origin']['z'] + m_['entrance']['z']); o_ = f_['poly'].buffer(1.6).exterior; o_ = o_.interpolate(o_.project(f_['poly'].exterior.interpolate(f_['poly'].exterior.project(e_)))); top = gf(o_.x, o_.y) - .12
    for o, t, n, s0, s1 in q_['runs']:
        at = lambda s, d, y: (o[0] + t[0] * s + n[0] * d, y, o[1] + t[1] * s + n[1] * d); d0 = -q_['back']; ss = np.linspace(s0 + 1, s1, int((s1 - s0) / 1.3) + 1) if s0 < 0 else np.linspace(s0, s1, 8); ss[0] = -d0 * .0 + max(0, -s0 - 1); g_ = [gf(*at(s, .2, 0)[::2]) for s in ss]
        for a, b, ga, gb in zip(ss, ss[1:], g_, g_[1:]):
            if top - max(ga, gb) < 1.2: continue
            c4 = [at(a, d0, ga - .3), at(b, d0, gb - .3), at(b, d0, top), at(a, d0, top)]; quad(*c4, code['glass']); quad(*c4[::-1], code['glass']); beam(at(a, d0 + .04, ga - .3), at(a, d0 + .04, top), .07, .14, code['white'], (n[0], 0, n[1])); beam(at(a, d0 + .05, ga + .12), at(b, d0 + .05, gb + .12), .12, .26, code['greystone'])
            for h in (2.5,): beam(at(a, d0 + .04, max(ga, gb) + h), at(b, d0 + .04, max(ga, gb) + h), .1, .07, code['white'])
        beam(at(ss[0], d0 + .08, top), at(ss[-1], d0 + .08, top), .2, .3, code['canopy'])
    o, t, n = q_['door']; at = lambda s, d, y: (o[0] + t[0] * s + n[0] * d, y, o[1] + t[1] * s + n[1] * d); g = gf(*at(0, .6, 0)[::2]); d0 = -q_['back'] + .12
    for s in (-1.05, 0, 1.05): beam(at(s, d0, g), at(s, d0, g + 2.45), .12, .12, code['yellow'], (n[0], 0, n[1]))
    for y in (.06, 2.45): beam(at(-1.1, d0, g + y), at(1.1, d0, g + y), .12, .12, code['yellow'])
    c4 = [at(-1, d0 - .02, g), at(1, d0 - .02, g), at(1, d0 - .02, g + 2.4), at(-1, d0 - .02, g + 2.4)]; quad(*c4, code['glass']); quad(*c4[::-1], code['glass']); [beam(at(s, d0 + .1, g + .8), at(s, d0 + .1, g + 1.5), .04, .04, code['metal'], (n[0], 0, n[1])) for s in (-.15, .15)]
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
def _gates():
    """(문 위치, 벽 점, 바깥 방향, 높이, 동 번호): 앞마당이 있으면 그 자리, 없으면 건물 모델의 문이나 입구"""
    out, seen = [], set()
    for p, y, num in net['pads']:
        c_ = Polygon(p).centroid; f_ = shapely.ops.nearest_points(LD['solid'], c_)[0]; n = np.array([c_.x - f_.x, c_.y - f_.y]); l_ = np.hypot(*n)
        if l_ > .4: out.append((np.array([f_.x, f_.y]), n / l_, float(y), num)); seen.add(num)
    for m_ in json.load(open(OUT + 'buildings/manifest.json')):
        b = next((b for b in TOP if b['id'] == m_['id'].replace('way-', '').replace('relation-', 'r')), None); e_ = (m_.get('doors') or [m_.get('entrance')])[0]
        if not b or not b['number'] or b['number'] in seen or not e_: continue
        g = max(getattr(b['poly'], 'geoms', [b['poly']]), key=lambda k: k.area).exterior; d_ = g.project(Point(m_['origin']['x'] + e_['x'], m_['origin']['z'] + e_['z'])); a, c, f = (np.array(g.interpolate((d_ + k) % g.length).coords[0]) for k in (-.6, .6, 0)); n = np.array([c[1] - a[1], a[0] - c[0]]); n = n / (np.hypot(*n) + 1e-9)
        if b['poly'].contains(Point(f + n * .5)): n = -n
        out.append((f, n, float(gf(*(f + n * 1.8))), b['number'])); seen.add(b['number'])
    return out
GATES = _gates(); nb_ = 0; RACKS = []
for f0, n, y, num in GATES:
    if num not in ('900', '901', '902', '903', '904', '905', '906', '919', '917', '931', '302', '83', '220', '500', '7', '71-2', '921'): continue
    f_ = Point(f0); t = np.array([-n[1], n[0]])
    for sd, o in [(s * k, o) for s_ in [((-1, 1) if num in ('900', '902') else (1, -1))] for o in (1.6, 2.4, 4, 6) for k in (6, 7.5, 9, 11, 13, 16) for s in s_]:  # 문 옆 벽에 붙여 길에서 문을 가리지 않게
         # 900동은 사진대로 현관 오른쪽
        q = np.array(BIKE902) if num == '902' else np.array([f_.x, f_.y]) + t * sd + n * o; F_ = LineString([q - t * 3, q + t * 3]).buffer(1.15, cap_style='flat'); ys = [gf(*k) for k in list(F_.exterior.coords)[:4]]
        if num != '902' and (solidp.distance(F_) < .3 or DOORV.intersects(F_) or LY['road'].distance(F_) < .5 or LY['stair'].intersects(F_) or any(LineString(w['c']).distance(F_) < w['w'] / 2 for w in ways if w['walk'] and abs(w['c'][0][0] - q[0]) < 200) or any(k.distance(F_) < .6 for k in CARS) or max(ys) - min(ys) > .5): continue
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
        pd_ = [q + t * a + n * b for a, b in ((-3.3, -1.25), (3.3, -1.25), (3.3, 1.35), (-3.3, 1.35))]; plate([(float(a[0]), float(a[1])) for a in pd_], g_ + .02, max(.12, g_ - min(ys) + .3), code['greystone']); RACKS.append(Polygon(pd_))  # 바퀴가 놓이는 수평 받침
        pw_ = shapely.ops.nearest_points(Polygon(pd_), unary_union([LY[k_] for k_ in ('foot', 'side', 'ped', 'paved')]))
        gap_ = pw_[0].distance(pw_[1]); v_ = max((np.array(pw_[1].coords[0]) - q) @ n, -((np.array(pw_[1].coords[0]) - q) @ n)); sg_ = 1 if (np.array(pw_[1].coords[0]) - q) @ n > 0 else -1
        if .05 < gap_ < 2:  # 보행로 가장자리까지 받침을 넓힌다
            a_ = [q + t * u + n * w_ for u, w_ in ((-3.3, sg_ * 1.2), (3.3, sg_ * 1.2), (3.3, sg_ * (v_ + 1.6)), (-3.3, sg_ * (v_ + 1.6)))]; e_ = Polygon(a_).difference(unary_union([LY[k_] for k_ in ('foot', 'side', 'ped', 'paved', 'road', 'stair')] + [solidp.buffer(.1)])); e_ = [g for g in getattr(e_, 'geoms', [e_]) if g.geom_type == 'Polygon' and g.distance(Polygon(pd_)) < .1 and g.area > .1]
            for g in e_:
                for c3 in shapely.constrained_delaunay_triangles(g.simplify(.03)).geoms: plate([(float(a), float(b)) for a, b in list(c3.exterior.coords)[:3]], g_ + .02, max(.12, g_ - min(ys) + .3), code['greystone'])
                RACKS.append(g)
        CARS.append(F_); nb_ += 1; break
log('bike racks', nb_); _t = lambda u, v: (475.85 + .43 * v - .9 * u, -160.27 + .9 * v + .43 * u); on([Polygon([_t(-.6, 1.0), _t(.6, 1.0), _t(.6, 1.6), _t(-.6, 1.6)]), Polygon([_t(-.15, 1.6), _t(.15, 1.6), _t(.15, 4.6), _t(-.15, 4.6)])], 'yellow', .012)  # 902동 점자 진입
# 동 번호 안내판: 문 앞마당 옆 귀퉁이(모양과 자리는 추정). 글자는 얇은 막대로 쓴다
BOARD = []; BOARDS = {'36', '40', '41', '45', '50', '54', '59', '85', '139-1', '143', '30-2', '920', '75', '135', '66', '950', '11', '21', '300', '301', '302'}  # 사진에 파란 안내판이 보이는 동. 다른 동은 벽 숫자만 둔다(300·301·302는 추정)
busy_ = unary_union([DOORV, LY['road'].buffer(.4), LY['stair'].buffer(.5), LD['solid'].buffer(.35)] + [P_.buffer(.4) for P_ in DECK] + [k.buffer(.6) for k in CARS]); shapely.prepare(busy_); ns = 0
for p, y, num in net['pads']:
    if num not in BOARDS: continue
    c_ = Polygon(p).centroid; f_ = shapely.ops.nearest_points(LD['solid'], c_)[0]; n = np.array([c_.x - f_.x, c_.y - f_.y]); l_ = np.hypot(*n)
    if l_ < .5: continue
    n /= l_; t = np.array([-n[1], n[0]])
    for sd, o in ((3.4, 1.6), (-3.4, 1.6), (3.4, 3.2), (-3.4, 3.2), (4.4, 2.2), (-4.4, 2.2)):
        q = np.array([f_.x, f_.y]) + t * sd + n * o; g_ = float(gf(*q)); F_ = LineString([q - t * .6, q + t * .6]).buffer(.15)
        if busy_.intersects(F_) or any(F_.distance(LineString(p_[2])) < p_[3] / 2 + .8 for p_ in LD['passages']) or abs(g_ - y) > .35: continue
        at = lambda u, k, d=0.: (q[0] + t[0] * u + n[0] * d, g_ + k, q[1] + t[1] * u + n[1] * d); W_ = 1.25; beam(at(-W_ / 2, .78), at(W_ / 2, .78), .07, .84, code['signblue']); beam(at(-W_ / 2, 1.23), at(W_ / 2, 1.23), .075, .06, code['metal']); [beam(at(s * (W_ / 2 - .1), -.3), at(s * (W_ / 2 - .1), .4), .06, .06, code['metal'], (n[0], 0, n[1])) for s in (-1, 1)]
        BOARD.append((num, round(float(q[0]), 2), round(float(g_ + .78), 2), round(float(q[1]), 2), round(math.atan2(n[0], n[1]), 4), W_))
        ns += 1; break
log('door signs', ns); pickle.dump(BOARD, open(W + 'boards.pkl', 'wb'))
# 사진에 보이는 문 앞 시설: 무엇이 있는지는 사진대로, 자리는 문을 기준으로 한 추정
busy2 = lambda F_: busy_.intersects(F_) or walkw.intersects(F_) or any(k.distance(F_) < .4 for k in CARS)
walkw = unary_union([LineString(w['c']).buffer(min(w['w'] / 2, 1.2)) for w in ways if w['walk'] or w['bridge']] + [LineString(p_[2]).buffer(p_[3] / 2 + .3) for p_ in LD['passages']]); shapely.prepare(walkw)
def spot(num, L_, D_, tries, off=0):
    """num동 문 앞에서 길이 L_, 깊이 D_ 인 물건이 놓일 자리. tries = (문에서 옆으로, 벽에서 앞으로) 후보"""
    for f_, n, y, k_ in GATES:
        if k_ != num: continue
        t = np.array([-n[1], n[0]]); f_ = Point(f_)
        for sd, o in tries:
            q = np.array([f_.x, f_.y]) + t * sd + n * o; F_ = LineString([q - t * L_ / 2, q + t * L_ / 2]).buffer(D_ / 2, cap_style='flat')
            if busy2(F_) or not (X0 < q[0] < X1 and Z0 < q[1] < Z1): continue
            ys = [float(gf(*v)) for v in list(F_.exterior.coords)[:4]]
            if max(ys) - min(ys) > .3 or abs(ys[0] - y) > 1.6: continue
            CARS.append(F_); g_ = min(ys); SPOTS.append((num, *q, *n, g_)); return q, t, n, g_, (lambda u, v, k: (q[0] + t[0] * u + n[0] * v, g_ + k, q[1] + t[1] * u + n[1] * v))
near = [(s * k, o) for k in (4.2, 5.5, 7, 9, 12, 15) for o in (1.1, 2.6, 4.2, 6.5) for s in (1, -1)]; far_ = [(s * k, o) for o in (6, 8, 11, 14, 18, 22, 27, 33) for k in (5, 8, 11, 15, 20, 26) for s in (1, -1)]; put = collections.Counter(); STONES = []; SPOTS = []
bx = lambda at, u0, u1, v0, v1, k0, k1, c: beam(at((u0 + u1) / 2, v0, (k0 + k1) / 2), at((u0 + u1) / 2, v1, (k0 + k1) / 2), u1 - u0, k1 - k0, code[c])
def ringof(c, u, r, w, h, col, n=18):  # 세워 놓은 고리
    q = [(c[0] + u[0] * r * math.cos(v), c[1] + r * math.sin(v), c[2] + u[1] * r * math.cos(v)) for v in np.linspace(0, math.tau, n + 1)]; [beam(a, b, w, h, code[col]) for a, b in zip(q, q[1:])]; return q
for num in ('922',):  # 주황 볼록거울
    r = spot(num, 1, 1, far_)
    if r:
        q, t, n, g_, at = r; tube(at(0, 0, -.2), at(0, 0, 1.95), .045, .045, code['orange'], 8); c = at(0, .08, 2.45); e = ringof(c, t, .5, .1, .05, 'orange', 22); b = ringof(at(0, .03, 2.45), t, .47, .02, .02, 'orange', 6) and 0; m = np.array(at(0, .15, 2.45)); [tri3([tuple(m), e[i + 1], e[i]], code['glass']) or tri3([at(0, .02, 2.45), e[i], e[i + 1]], code['orange']) for i in range(22)]; put['mirror'] += 1
for num in ('13', '45', '47', '311'):  # 노란 제설함
    r = spot(num, 1.1, .8, near)
    if r: at = r[4]; bx(at, -.5, .5, -.32, .32, -.05, .62, 'yellow'); bx(at, -.54, .54, -.36, .36, .62, .72, 'yellow'); bx(at, -.3, .3, .325, .335, .22, .46, 'white'); put['grit'] += 1
for num in ('12', '12'):  # 붉은 긴 의자
    r = spot(num, 1.9, .7, [(s * k, o) for o in (9, 11, 13, 16) for k in (6, 9, 12, 15) for s in (-1, 1)])
    if r: at = r[4]; [beam(at(-.85, v, .44), at(.85, v, .44), .12, .045, code['timber']) for v in (-.16, 0, .16)]; [beam(at(-.85, -.27, k), at(.85, -.27, k), .035, .11, code['timber']) for k in (.62, .77)]; [bx(at, u - .03, u + .03, -.26, .2, -.05, .41, 'dark') for u in (-.65, .65)]; put['bench'] += 1
for num in ('9', '10'):  # 지붕 달린 게시판(8동 현관 사진에는 없다)
    wb_ = [(s * k, o) for k in (6, 7.5, 9, 11, 13, 15, 18) for o in (.8, 1.2, 1.7) for s in ((1,) if num == '10' else (1, -1))]; r = spot(num, 4.9, .7, wb_) or spot(num, 2.5, .7, wb_)  # 문 앞을 비우고 벽을 따라 세운다
    if r:
        at = r[4]; RB = np.random.default_rng(int(num)); two = LineString(CARS[-1].exterior.coords).length > 9; Z_ = (-1.2, 1.2) if two else (0,); W_ = 2.4 if two else 1.2
        [bx(at, u - .04, u + .04, -.04, .04, -.2, 2.15, 'metal') for u in ((-W_, 0, W_) if two else (-W_, W_))]; bx(at, -W_ - .1, W_ + .1, -.2, .2, 2.13, 2.19, 'metal')
        for z_ in Z_:
            bx(at, z_ - 1.12, z_ + 1.12, -.03, .03, .8, 2.0, 'canopy')
            for u in np.arange(-1.02, .9, .34):
                for k in (.86, 1.42):
                    if RB.random() < .85: w_, h_ = RB.uniform(.2, .31), RB.uniform(.32, .5); bx(at, z_ + u, z_ + u + w_, .031, .036, k, k + h_, ('white', 'signblue', 'lamp', 'yellow', 'orange', 'white', 'green')[RB.integers(7)])
        put['notice'] += 1
for num in ('111', '21', '61', '7'):  # 문 앞 차막이: 7동은 노란색, 나머지는 회색 돌기둥이나 주황 고깔
    for i in range(5):
        r = spot(num, .3, .3, [(s * (1.7 * i + 1.0), o) for o in (6.5, 8, 5, 10) for s in (1, -1)])
        if not r: continue
        at = r[4]
        if num == '7': tube(at(0, 0, -.2), at(0, 0, .8), .055, .055, code['yellow'], 8); tube(at(0, 0, .5), at(0, 0, .62), .058, .058, code['dark'], 8)
        elif num in ('21', '61'): bx(at, -.17, .17, -.17, .17, -.02, .04, 'orange'); tube(at(0, 0, .03), at(0, 0, .68), .135, .03, code['orange'], 10); tube(at(0, 0, .3), at(0, 0, .44), .1, .078, code['white'], 10)
        else: tube(at(0, 0, -.2), at(0, 0, .72), .12, .11, code['greystone'], 10)
        put['bollard'] += 1
for num, tx, a_, k_, th_ in (('103', '閣章奎', 1.55, .58, .62), ('85', '수의과대학', 1.2, .72, .29)):  # 이름 새긴 자연석
    r = spot(num, 3.2, 1.3, far_) if num != '85' else None
    if num == '85':  # 계단 앞을 가리지 않게 왼쪽 풀밭 가장자리에 세운다(자리는 추정)
        q = np.array([150.6, -780.6]); n = np.array([.78, .626]); t = np.array([-n[1], n[0]]); g_ = float(gf(*q)); CARS.append(LineString([q - t * 1.3, q + t * 1.3]).buffer(.55, cap_style='flat')); r = q, t, n, g_, (lambda u, v, k, q=q, t=t, n=n, g_=g_: (q[0] + t[0] * u + n[0] * v, g_ + k, q[1] + t[1] * u + n[1] * v))
    if r:
        q, t, n, g_, at = r; U_ = np.linspace(0, math.tau, 23)[:-1]; RS = np.random.default_rng(int(num)); lift = .62 if num == '85' else .12
        prof = np.array([(a_ * math.copysign(abs(math.cos(v)) ** .75, math.cos(v)) * RS.uniform(.93, 1.05), lift + k_ + k_ * math.copysign(abs(math.sin(v)) ** .8, math.sin(v)) * (RS.uniform(.94, 1.06) - .16 * math.cos(v))) for v in U_]); mk = prof[:, 1].mean()
        rim = lambda s_, v: [at(a * s_, v + RS.uniform(-.03, .03), mk + (k - mk) * s_) for a, k in prof]; L4 = [rim(.8, .33), rim(.95, .24), rim(1, .02), rim(.94, -.26), rim(.7, -.36)]; m_ = len(prof)
        for i in range(m_):
            j = (i + 1) % m_; tri3([at(0, .34, mk), L4[0][i], L4[0][j]], code['rock']); tri3([at(0, -.38, mk), L4[4][j], L4[4][i]], code['rock']); [quad(A_[j], A_[i], B_[i], B_[j], code['rock']) for A_, B_ in zip(L4, L4[1:])]
        if num == '85': bx(at, -.62, .62, -.42, .4, -.3, .68, 'rock')
        c = at(0, .37, mk); STONES.append((tx, round(float(c[0]), 2), round(float(c[1]), 2), round(float(c[2]), 2), round(math.atan2(n[0], n[1]), 4), th_, 2)); put['stone'] += 1; print('stone', num, q)
for num in ('10', '23', '28'):  # 등나무 그늘막
    r = spot(num, 6, 3, [(-9, 14), (-9, 16), (9, 14), (-7, 17), (9, 11), (-9, 11)] + far_)
    if r:
        at = r[4]; [bx(at, u - .17, u + .17, v - .17, v + .17, -.3, 2.4, 'timber') for u in (-2.7, 0, 2.7) for v in (-1.2, 1.2)]; [beam(at(-3.1, v, 2.48), at(3.1, v, 2.48), .1, .16, code['wood_deck']) for v in (-1.2, 1.2)]; [beam(at(u, -1.6, 2.6), at(u, 1.6, 2.6), .07, .1, code['wood_deck']) for u in np.arange(-2.9, 3, .58)]
        [(beam(at(-2.3, v, .43), at(2.3, v, .43), .36, .06, code['wood_deck']), [bx(at, u - .05, u + .05, v - .15, v + .15, -.05, .4, 'greystone') for u in (-1.8, 1.8)]) for v in (-.85, .85)]; put['pergola'] += 1
        RV = np.random.default_rng(5)
        for _ in range(70): u, v, s_ = RV.uniform(-3, 3), RV.uniform(-1.5, 1.5), RV.uniform(.25, .5); a = RV.uniform(0, 3.1); k = 2.7 + RV.uniform(-.05, .15); d = (math.cos(a) * s_, math.sin(a) * s_); quad(at(u - d[0], v - d[1], k), at(u + d[1], v - d[0], k + .1), at(u + d[0], v + d[1], k), at(u - d[1], v + d[0], k + .06), code['green'])
for i, (k_, sd, o) in enumerate((('s', 4.6, 6.2), ('s', 6.2, 7.0), ('s', -4.8, 6.6), ('s', -6.4, 5.8), ('c', 5.4, 3.2), ('c', 6.6, 3.5), ('c', -5.6, 3.3), ('c', -6.7, 3.0))):  # 4동 앞마당의 둥근 돌과 의자(사진)
    r = spot('4', .8, .8, [(sd * k, o + e) for k in (1, 1.2, 1.5) for e in (0, 1.2, 2.6)])
    if not r: continue
    at = r[4]; put['yard4'] += 1
    if k_ == 's': tube(at(0, 0, -.1), at(0, 0, .40), .36, .39, code['greystone'], 14); tube(at(0, 0, .40), at(0, 0, .45), .39, .33, code['greystone'], 14); an = np.linspace(0, math.tau, 15); [tri3([at(0, 0, .45), at(.33 * math.cos(v), .33 * math.sin(v), .45), at(.33 * math.cos(u), .33 * math.sin(u), .45)], code['greystone']) for u, v in zip(an, an[1:])]
    else: bx(at, -.24, .24, -.22, .24, .42, .46, 'timber'); bx(at, -.24, .24, -.25, -.21, .52, .86, 'timber'); [bx(at, u - .015, u + .015, v - .015, v + .015, -.05, .42 if v > 0 else .84, 'dark') for u in (-.21, .21) for v in (-.21, .21)]
log('door furniture', dict(put)); pickle.dump(STONES, open(W + 'stones.pkl', 'wb')); pickle.dump((GATES, SPOTS), open(W + 'gates.pkl', 'wb'))
for (x, z), r, n in KIOSK:  # 흰 벽과 검은 루버창, 유리 뿔 지붕
    an = [math.tau * i / n for i in range(n + 1)]; y = min(gf(x + r * math.cos(u), z + r * math.sin(u)) for u in an); h = 3.1; at = lambda u, R, k: (x + R * math.cos(u), y + k, z + R * math.sin(u)); ap = (x, y + h + 2.6, z); R = r + .55
    for u, v in zip(an, an[1:]):
        quad(at(v, r, -.8), at(u, r, -.8), at(u, r, h), at(v, r, h), code['white']); quad(at(v, R, h), at(u, R, h), at(u, R, h + .42), at(v, R, h + .42), code['dark']); quad(at(u, r - .1, h), at(u, R, h), at(v, R, h), at(v, r - .1, h), code['dark'])
        tri3([at(v, R, h + .42), at(u, R, h + .42), ap], code['glass']); beam(at(u, R, h + .44), ap, .07, .07, code['white']); mi = lambda q: tuple((np.array(at(q, R, h + .42)) + np.array(ap)) / 2); beam(mi(u), mi(v), .05, .05, code['white'])
        a, b = np.array(at(u, r + .02, 0)), np.array(at(v, r + .02, 0)); P2 = lambda t, k: tuple(a + (b - a) * t + [0, k, 0]); quad(P2(.72, .95), P2(.28, .95), P2(.28, 2.45), P2(.72, 2.45), code['dark'])
        for k in np.arange(1.05, 2.45, .16): beam(P2(.28, k), P2(.72, k), .05, .03, code['fin'])
    CARS.append(Polygon([at(u, r, 0)[::2] for u in an[:-1]]))
# 회차로 섬의 둥근 연못과 유리 피라미드, 앉는 벽
(px_, pz_), py_ = PYR; pc_ = lambda r, a, k: (px_ + r * math.cos(a), py_ + k, pz_ + r * math.sin(a)); an = np.linspace(0, math.tau, 49)
for u, v in zip(an, an[1:]):
    quad(pc_(4.95, v, -.3), pc_(4.95, u, -.3), pc_(4.95, u, .55), pc_(4.95, v, .55), code['granite']); quad(pc_(4.5, u, .55), pc_(4.5, v, .55), pc_(4.95, v, .55), pc_(4.95, u, .55), code['granite']); quad(pc_(4.5, u, -.3), pc_(4.5, v, -.3), pc_(4.5, v, .55), pc_(4.5, u, .55), code['granite'])
    tri3([pc_(0, 0, .36), pc_(4.5, v, .36), pc_(4.5, u, .36)], code['signblue'])
    if abs(math.sin((u + v) / 2)) > .3: quad(pc_(9.3, v, -.3), pc_(9.3, u, -.3), pc_(9.3, u, .5), pc_(9.3, v, .5), code['granite']); quad(pc_(8.8, u, .5), pc_(8.8, v, .5), pc_(9.3, v, .5), pc_(9.3, u, .5), code['granite']); quad(pc_(8.8, u, -.3), pc_(8.8, v, -.3), pc_(8.8, v, .5), pc_(8.8, u, .5), code['granite']); CARS.append(Polygon([pc_(8.8, u, 0)[::2], pc_(8.8, v, 0)[::2], pc_(9.3, v, 0)[::2], pc_(9.3, u, 0)[::2]])); [quad(pc_(8.8, e, -.3), pc_(9.3, e, -.3), pc_(9.3, e, .5), pc_(8.8, e, .5), code['granite']) or quad(pc_(9.3, e, -.3), pc_(8.8, e, -.3), pc_(8.8, e, .5), pc_(9.3, e, .5), code['granite']) for e in (u, v)]
cq_ = [np.array(pc_(3.9, a, .5)) for a in np.arange(4) * math.pi / 2 + math.pi / 4 + .35]; top_ = np.array((px_, py_ + 4.6, pz_))
for a, b in zip(cq_, cq_[1:] + cq_[:1]):
    tri3([b, a, top_], code['glass']); beam(a, top_, .12, .12, code['dark']); beam(a, b, .14, .3, code['dark']); quad(b - [0, .7, 0], a - [0, .7, 0], a, b, code['dark'])
    for k in (.2, .4, .6, .8): beam(a + (top_ - a) * k, b + (top_ - b) * k, .06, .06, code['dark'])
    for k in (1 / 6, 2 / 6, 3 / 6, 4 / 6, 5 / 6): m_ = a + (b - a) * k; f_ = 1 - 2 * abs(k - .5); e_ = (a if k < .5 else b); beam(m_, e_ + (top_ - e_) * f_ if k != .5 else top_, .05, .05, code['dark'])
CARS.append(Point(px_, pz_).buffer(4.9, 8))
# 84동 종 마당: 다듬은 돌벽, 붉은 나무 벽, 화단 앞벽, 난간, 긴 의자(사진, 치수 추정)
def face(s0, s1, d, y0, y1, c, cap=.3):
    p, q = L84(s0, d), L84(s1, d); r, t = L84(s0, d + cap), L84(s1, d + cap); quad((p[0], y0, p[1]), (q[0], y0, q[1]), (q[0], y1, q[1]), (p[0], y1, p[1]), code[c]); quad((q[0], y0, q[1]), (p[0], y0, p[1]), (p[0], y1, p[1]), (q[0], y1, q[1]), code[c]); quad((p[0], y1, p[1]), (q[0], y1, q[1]), (t[0], y1, t[1]), (r[0], y1, r[1]), code['granite'])
face(1.95, 12.6, -.06, 85.2, 88.72, 'greystone'); face(1.95, 13, -1.26, 85.2, 86.75, 'greystone', .25); face(1.95, 13, -2.46, 85.2, 86.1, 'greystone', .25)
for k in range(6): p, q = L84(2.7, -.12), L84(12.0, -.12); beam((p[0], 87.12 + .2 * k, p[1]), (q[0], 87.12 + .2 * k, q[1]), .08, .17, code['timber'])
railing([L84(2.0, .2), L84(12.4, .2)], [88.72, 88.72], 1.0, 'metal', 1.5, 3)
for k in range(3): p, q = np.array(L84(11.2 - 3.4 * k, -4.2)), np.array(L84(9.4 - 3.4 * k, -4.2)); beam((p[0], 85.76, p[1]), (q[0], 85.76, q[1]), .5, .1, code['granite']); [beam((v[0], 85.3, v[1]), (v[0], 85.72, v[1]), .42, .1, code['dark']) for v in (p + (q - p) * .08, p + (q - p) * .92)]; CARS.append(LineString([p, q]).buffer(.28))
# 주차 차단기 한 쌍과 정산기(86동 앞 사진)
for (x_, z_), (dx_, dz_) in TOLL:
    n_ = np.array([-dz_, dx_]); c_ = np.array([x_, z_])
    for sg in (-1, 1):
        q = c_ + n_ * sg * 3.3; y = gf(*q); beam((q[0], y - .2, q[1]), (q[0], y + 1.05, q[1]), .34, .28, code['dark'], (dx_, 0, dz_)); CARS.append(Point(q).buffer(.25)); u = c_ + n_ * sg * .35
        for i in range(6): a, b = q + (u - q) * i / 6, q + (u - q) * (i + 1) / 6; k0, k1 = (y + .95 + 1.9 * v for v in (i / 6, (i + 1) / 6)); beam((a[0], k0, a[1]), (b[0], k1, b[1]), .06, .1, code['redpave' if i % 2 else 'white'])
    q = c_ + n_ * 3.9 - np.array([dx_, dz_]) * 1.6; y = gf(*q); beam((q[0], y - .2, q[1]), (q[0], y + 1.35, q[1]), .5, .4, code['signblue'], (dx_, 0, dz_)); beam((q[0], y + 1.35, q[1]), (q[0], y + 1.6, q[1]), .52, .42, code['white'], (dx_, 0, dz_))
for (x_, z_), y_ in BACKDOOR:
    f_ = shapely.ops.nearest_points(LD['solid'], Point(x_, z_).buffer(.0) if 0 else Point(x_, z_))[0]; b_ = LD['solid'].boundary; s_ = b_.project(f_) if hasattr(b_, 'project') else 0; k_ = min((np.hypot(*(np.array(l.interpolate(l.project(f_)).coords[0]) - (f_.x, f_.y))), i) for i, l in enumerate(b_.geoms))[1]; l_ = b_.geoms[k_]; s_ = l_.project(f_); a, b = (np.array(l_.interpolate((s_ + v) % l_.length).coords[0]) for v in (-.5, .5)); t = (b - a) / np.hypot(*(b - a)); n_ = np.array([-t[1], t[0]]); f_ = np.array(l_.interpolate(s_).coords[0]); n_ = -n_ if LD['solid'].contains(Point(f_ + n_ * .4)) else n_
    y_ = gf(*(f_ + n_ * 1.2))
    at = lambda u, k, d: (f_[0] + t[0] * u + n_[0] * d, y_ + k, f_[1] + t[1] * u + n_[1] * d)
    for a, b, c, h_ in ((-1.0, 1.0, 'dark', 2.35),): beam(at(0, 1.1, .05), at(0, 1.1, .14), 2.1, 2.4, code[c])
    beam(at(0, 1.05, .12), at(0, 1.05, .2), 1.9, 2.1, code['shutter']); beam(at(0, .1, .2), at(0, 2.1, .2), .03, .03, code['dark']); beam(at(-1.6, 2.6, .6), at(1.6, 2.6, .6), 1.2, .14, code['greystone']); print('뒷문', f_.round(1))
# 담: 122-3동 앞 보도 안쪽의 거친 흰 담과 난간(사진 2장), 900동 현관 왼쪽 채광 마당 난간과 벽돌 화단, 920동 앞 스쿠터. 치수는 추정
def wall(L_, h0, h1, th, c, rail=None):
    n_ = max(1, int(L_.length / 2.5)); p = np.array([L_.interpolate(v, normalized=True).coords[0] for v in np.linspace(0, 1, n_ + 1)]); y = np.array([gf(*q) for q in p]); H_ = np.linspace(h0, h1, n_ + 1)
    for i in range(n_):
        d = (p[i + 1] - p[i]) / np.hypot(*(p[i + 1] - p[i])); o = np.array([-d[1], d[0]]) * th / 2; T_ = max(y[i] + H_[i], y[i + 1] + H_[i + 1]) if rail else None; t0, t1 = y[i] + H_[i], y[i + 1] + H_[i + 1]; a, b = p[i], p[i + 1]; lo0, lo1 = y[i] - .5, y[i + 1] - .5
        for s_ in (1, -1): u, v = (a + o * s_, b + o * s_) if s_ < 0 else (b + o * s_, a + o * s_); hu, hv, lu, lv = (t0, t1, lo0, lo1) if s_ < 0 else (t1, t0, lo1, lo0); quad((u[0], lu, u[1]), (v[0], lv, v[1]), (v[0], hv, v[1]), (u[0], hu, u[1]), code[c])
        quad((a[0] - o[0], t0, a[1] - o[1]), (b[0] - o[0], t1, b[1] - o[1]), (b[0] + o[0], t1, b[1] + o[1]), (a[0] + o[0], t0, a[1] + o[1]), code[c])
    for q, k in ((p[0], y[0] + H_[0]), (p[-1], y[-1] + H_[-1])): beam((q[0], k - 1.2, q[1]), (q[0], k, q[1]), th + .06, th + .06, code[c], (1, 0, 0))
    if rail: railing(p, y + H_, rail, 'dark', gap=1.2, bars=3)
    CARS.append(L_.buffer(th / 2 + .05, cap_style='flat'))
rd_ = next(LineString(w['c']) for w in cars if w['id'] == 1585733401); nw_ = 0
for z0_, z1_, h0, h1, rl in ((-838, -816, 1.5, 2.0, None), (-813, -793, 2.0, 1.4, .95)):
    pts = [(x_, z_) for z_ in np.arange(z0_, z1_ + .1, 2.) for x_ in [next((v for v in np.arange(rd_.interpolate(rd_.project(Point(505, z_))).x - 6.4, 470, -.4) if not any(LY[k].buffer(.35).contains(Point(v, z_)) for k in ('road', 'side', 'ped', 'foot')) and solidp.distance(Point(v, z_)) > 1.2), None)] if x_ is not None]
    if len(pts) > 3: L_ = LineString(np.c_[gaussian_filter(np.array(pts)[:, 0], 2, mode='nearest'), np.array(pts)[:, 1]]); L_ = L_.difference(unary_union([LY[k] for k in ('road', 'side', 'ped', 'foot', 'stair')])); [wall(g_, h0, h1, .3, 'greystone', rl) or print('wall', np.array(g_.coords)[[0, -1]].round(1).tolist()) for g_ in getattr(L_, 'geoms', [L_]) if g_.length > 4]
def scooter(p, a, c):
    d = np.array([math.cos(a), math.sin(a)]); s_ = np.array([-d[1], d[0]]); g_ = gf(*p); at = lambda u, v, k: (p[0] + d[0] * u + s_[0] * v, g_ + k, p[1] + d[1] * u + s_[1] * v)
    for u in (-.58, .62): an = np.linspace(0, math.tau, 11); ring_ = [at(u + .21 * math.cos(v), 0, .24 + .21 * math.sin(v)) for v in an]; [beam(q, r, .10, .07, code['tyre']) for q, r in zip(ring_, ring_[1:])]
    beam(at(-.72, 0, .58), at(-.02, 0, .55), .28, .24, code[c]); beam(at(-.75, 0, .75), at(-.05, 0, .74), .25, .10, code['dark']); beam(at(-.05, 0, .30), at(.40, 0, .30), .28, .08, code[c]); beam(at(.38, 0, .30), at(.50, 0, .95), .30, .07, code[c]); beam(at(.62, 0, .25), at(.47, 0, 1.02), .05, .05, code['dark']); beam(at(.45, -.30, 1.02), at(.45, .30, 1.02), .04, .04, code['dark']); beam(at(-.78, 0, 1.0), at(-.48, 0, 1.0), .34, .30, code['dark'])
    CARS.append(LineString([at(-.7, 0, 0)[::2], at(.7, 0, 0)[::2]]).buffer(.28))
for p, y, num in net['pads']:
    if num not in ('920', '900'): continue
    c_ = Polygon(p).centroid; f_ = shapely.ops.nearest_points(LD['solid'], c_)[0]; n = np.array([c_.x - f_.x, c_.y - f_.y]); n /= np.hypot(*n) + 1e-9; t = np.array([-n[1], n[0]]); f_ = np.array([f_.x, f_.y])
    if num == '920': continue  # 현관 오른쪽은 난간 딸린 평탄로가 내려온다
    else:
        q = [f_ + t * 2.6 + n * .5, f_ + t * 2.6 + n * 3.4, f_ + t * 9.5 + n * 3.4]
        if solidp.distance(LineString(q[1:])) > .5 and not LY['road'].intersects(LineString(q)): railing(q, [gf(*v) for v in q], 1.05, 'dark', gap=1.3, bars=2); CARS.append(LineString(q).buffer(.08)); wall(LineString([f_ + t * 3.2 + n * 4.1, f_ + t * 9.5 + n * 4.1]), .5, .5, .35, 'redpave')
# 85동 큰 계단 오른쪽: 계단 옆벽을 따라 올라가는 화단과 낮은 돌벽, 주목과 회양목(사진 085/web-google-02). 치수는 추정
BED = []; RB = np.random.default_rng(77); _o = [(164.9, -798.6), (164.1, -795.4), (163.7, -792.6), (163.0, -790.2), (161.0, -788.6)]; _i = [(160.6, -798.6), (161.7, -795.4), (162.3, -792.6), (162.3, -790.9), (160.9, -789.4)]
wall(LineString(_o), .55, .55, .26, 'stair'); wall(LineString([_o[0], _i[0]]), .55, 1.0, .26, 'stair'); _P = lambda a, h: (a[0], gf(*a) + h, a[1])
for k in range(4): quad(_P(_o[k], .44), _P(_o[k + 1], .44), _P(_i[k + 1], .60 + .3 * (k < 2)), _P(_i[k], .85), code['grass'])
CARS.append(Polygon(_o + _i[::-1]).buffer(.13)); DOORK = [((163.9, -797.4), 3.4, 2), ((163.0, -794.0), 2.9, 2), ((162.6, -791.6), 2.2, 2)]
for (x_, z_), h_, k_ in DOORK: BED.append((x_, gf(x_, z_) + .45, z_, h_, k_))
for a_ in np.linspace(.04, .96, 13): _q = np.array(LineString(_o).interpolate(a_, normalized=True).coords[0]); _c = np.array(LineString(_i).interpolate(a_, normalized=True).coords[0]); _q = _q + (_c - _q) / max(.3, math.dist(_q, _c)) * .5; BED.append((_q[0], gf(*_q) + .3, _q[1], .62, 4))
BED += [(x_, gf(x_, z_) - .05, z_, h_, 4) for x_, z_, h_ in ((145.0, -797.0, 1.0), (145.6, -794.6, .9), (146.6, -792.4, 1.0), (147.4, -790.4, .8), (148.2, -788.4, .8), (149.0, -786.9, .7), (153.0, -319.2, 1.0), (154.2, -318.7, .9), (155.6, -319.1, 1.0), (157.2, -319.8, .9), (158.9, -320.5, 1.0), (160.3, -320.9, .9), (161.3, -320.7, .8))]  # 85동 계단 왼쪽 비탈과 53동 위 길의 드러난 돌 옆면
for a, b, y_ in DECKBED:
    a, b = np.array(a), np.array(b); l_ = math.dist(a, b); beam((a[0], y_ + .2, a[1]), (b[0], y_ + .2, b[1]), 1.05, .44, code['granite']); CARS.append(LineString([a, b]).buffer(.55, cap_style='flat'))
    for s_ in np.arange(.4, l_ - .2, .62):
        for o_ in (-.24, .24): q = a + (b - a) * (s_ + o_ * .5) / l_; BED.append((q[0], y_ + .36, q[1] + o_, .72, 4))
WALLHEDGE = []
for a, b in WALLBED:  # 벽 앞 콘크리트 화단: 땅을 따라 한 칸씩 높이를 바꾸고 산울타리를 얹는다
    a, b = np.array(a), np.array(b); l_ = math.dist(a, b); m_ = max(1, round(l_ / 2.8)); CARS.append(LineString([a, b]).buffer(.45, cap_style='flat'))
    for i in range(m_):
        p, q = a + (b - a) * i / m_, a + (b - a) * (i + 1) / m_; y_ = max(float(gf(*p)), float(gf(*q))) + .42; beam((p[0], y_ - .4, p[1]), (q[0], y_ - .4, q[1]), .86, .8, code['deck']); H_ = []; hedge([tuple(p + (q - p) * .06), tuple(q - (q - p) * .06)], .62, H_); WALLHEDGE += [(x_, y_ - .06, z_, h_, k_) for x_, _, z_, h_, k_ in H_]
for p_, y_ in PLANT:  # 화단: 돌아가며 심은 낮은 관목
    q_ = Polygon(p_).difference(road.buffer(.5)).buffer(-.55); b_ = q_.bounds if not q_.is_empty else (0, 0, 0, 0); isl = p_ is ISLE[0][0]
    for x_ in np.arange(b_[0], b_[2] + .1, .85):
        for z_ in np.arange(b_[1], b_[3] + .1, .85):
            c_ = Point(x_ + RB.uniform(-.15, .15), z_ + RB.uniform(-.15, .15))
            if q_.contains(c_) and (not isl or q_.buffer(-.9).contains(c_) is False): BED.append((c_.x, y_ - .05, c_.y, RB.uniform(.6, .85), 4))
for a, b in EDGES:  # 찻길 가의 낮은 턱과 난간
    a, b = np.array(a), np.array(b); pp = np.array([a + (b - a) * v for v in np.linspace(0, 1, int(math.dist(a, b) / 1.5) + 2)]); n_ = np.array([-(b - a)[1], (b - a)[0]]) / math.dist(a, b); hh = [max(gf(*(v + n_ * o)) for o in (-1.2, -.6, .6, 1.2)) for v in pp]
    for u, v, h0, h1 in zip(pp, pp[1:], hh, hh[1:]): beam((u[0], h0 - .1, u[1]), (v[0], h1 - .1, v[1]), .24, .7, code['retain'])
    railing(pp, [h + .24 for h in hh], .9, 'metal', 1.5, 3, 0)
for p_, y_ in RAILAT: railing(p_, list(y_) if isinstance(y_, tuple) else [y_ or gf(q_[0] - 1.0, q_[1] - .2) for q_ in p_], 1.05, 'metal', 1.6, 4, 0)
for (x_, z_), n_, t_ in BLUESIGN:  # 파란 표지판
    n_ = np.array(n_, float); d_ = np.array([-n_[1], n_[0]]); y_ = gf(x_, z_); at = lambda u, k, o=0.: (x_ + d_[0] * u + n_[0] * o, y_ + k, z_ + d_[1] * u + n_[1] * o)
    beam(at(-1.1, 1.75), at(1.1, 1.75), .1, 1.0, code['signblue']); [beam(at(u, -.3), at(u, 2.25), .08, .08, code['metal'], (1, 0, 0)) for u in (-1.14, 1.14)]; c_ = at(0, 1.72, .07); STONES.append((t_, round(float(c_[0]), 2), round(float(c_[1]), 2), round(float(c_[2]), 2), round(math.atan2(n_[0], n_[1]), 4), .55, 1))
pickle.dump(STONES, open(W + 'stones.pkl', 'wb'))
# 사람이 걷는 길과 차가 다니는 길
WALKS = []
for w in ways:
    if w['type'] not in ('footway', 'pedestrian') or w['bridge'] or w['t'].get('tunnel') == 'yes': continue
    L_ = LineString(np.c_[np.array(w['c']), np.array(w['h'])])
    if w['t'].get('footway') != 'crossing' and LineString(w['c']).intersection(LY['road'].buffer(-.4)).length > .12 * L_.length + 3: continue  # 보도가 따로 없는 찻길에는 사람을 걸리지 않는다
    if L_.length < 14 or not (X0 < w['c'][0][0] < X1 and -1000 < w['c'][0][1] < Z1): continue
    q = np.array(L_.simplify(.25).coords); WALKS.append([round(w['w'], 1), *(round(float(v), 1) for r in q for v in (r[0], r[2], r[1]))])
simp = lambda r_: np.array([r_[i] for i in sorted({0, len(r_) - 1, *rdp_(r_, 0, len(r_) - 1, .07)})])
def rdp_(r, a, b, e):
    if b - a < 2: return []
    d = r[b] - r[a]; l = np.linalg.norm(d); v = r[a + 1:b] - r[a]; k = np.linalg.norm(v - np.outer(np.clip(v @ d / (l * l + 1e-9), 0, 1), d), axis=1) if l > 1e-6 else np.linalg.norm(v, axis=1); i = int(k.argmax())
    return [] if k[i] < e else rdp_(r, a, a + 1 + i, e) + [a + 1 + i] + rdp_(r, a + 1 + i, b, e)
def life_():
    os.makedirs(W + 'out', exist_ok=True); json.dump(dict(rails=[v for r_ in RAIL3 for q_ in [(lambda g: g if len(g) > 1 else [])(list(LineString(r_).simplify(.12).coords))] for v in ([np.diff(np.round(np.array(q_) * 10).astype(int), axis=0, prepend=0).ravel().tolist()] if q_ else [])], walks=WALKS, routes=[np.round(simp(r_), 2).ravel().tolist() for r_ in ROUTES]), open(W + 'out/life.json', 'w')); print('walks', len(WALKS), 'routes', [len(simp(r_)) for r_ in ROUTES], os.path.getsize(W + 'out/life.json') >> 10, 'KB'); pickle.dump(STOPP, open(W + 'stops.pkl', 'wb'))
_cp = lambda k: shapely.affinity.translate(shapely.affinity.rotate(box(-2.2, -.85, 2.2, .85), k[3], origin=(0, 0), use_radians=True), k[0], k[2])  # 서로 겹쳐 선 차는 하나만 남긴다
for i in range(len(CARD) - 1, -1, -1):
    q_ = _cp(CARD[i])
    if any(abs(k[0] - CARD[i][0]) < 5 and abs(k[2] - CARD[i][2]) < 5 and _cp(k).intersection(q_).area > .05 for k in CARD[:i]): p_ = Point(CARD[i][0], CARD[i][2]); CARD.pop(i); j = min(range(len(CARS)), key=lambda j: CARS[j].centroid.distance(p_)); CARS[j].centroid.distance(p_) < .3 and CARS.pop(j); print('겹친 차', p_)
for s_, k_, c_ in ((3.4, 0, 3), (8.6, 1, 6)):  # 16-1동 데크 밑에 세운 차(사진 16-1/web-google-01. 자리와 대수는 추정)
    q_ = np.array((-115.1, -302.6)) + np.array((.664, .748)) * s_ + np.array((.748, -.664)) * 2.0; CARD.append([round(float(q_[0]), 2), 76.64, round(float(q_[1]), 2), round(math.atan2(.748, .664), 3), 0, k_, c_])
for z_, k_, c_ in ((998.4, 0, 5),): CARD.append([40.6, 174.46, z_, 0, 0, k_, c_])  # 300동 데크 밑 주차 자리(대수는 추정)
pickle.dump([np.array(k.exterior.coords).tolist() for k in CARS], open(W + 'cars.pkl', 'wb')); pickle.dump(CARD, open(W + 'card.pkl', 'wb')); log('parked cars', nc)

# 113동: 남쪽 길가 화단 옹벽과 우거진 떨기나무(거리 사진 248°), 북쪽 마당에서 테라스(해발 85.89m, B 모형)로 오르는 바깥 계단. 계단은 모형에 테라스가 있을 때만 놓는다
PLANT = [*BED]
def planter(pts, h0, h1, th, c, back, bush_):  # 옹벽 뒤를 흙으로 채우고 떨기나무를 심는다
    L_ = LineString(pts); wall(L_, h0, h1, th, c); n_ = max(1, int(L_.length / 1.5))
    for i in range(n_):
        s0, s1 = i / n_, (i + 1) / n_; a, b = (np.array(L_.interpolate(v, normalized=True).coords[0]) for v in (s0, s1)); ya, yb_ = (gf(*q) + h0 + (h1 - h0) * v - .12 for q, v in ((a, s0), (b, s1))); o = np.array(back); quad((a[0], ya, a[1]), (b[0], yb_, b[1]), (b[0] + o[0], yb_ + .05, b[1] + o[1]), (a[0] + o[0], ya + .05, a[1] + o[1]), code['grass']); m_ = (a + b) / 2 + o * .5; PLANT.append((m_[0], (ya + yb_) / 2 - .1, m_[1], bush_ * (.85 + .3 * (i % 3) / 2), 4))
planter([(-34.6, -543.5), (-28, -542.85), (-20, -542.05), (-11, -541.2)], .95, .45, .28, 'greystone', (-.2, -2.3), 1.9)
HEDGE_T = np.vstack([HEDGE_T, PLANT])
import nav as nav_
_m = next(b for b in json.load(open(OUT + 'buildings/manifest.json')) if b['id'] == 'way-167663930'); _t = np.asarray(nav_.triangles(OUT + 'buildings/' + _m['file'])).reshape(-1, 3, 3) + [_m['origin']['x'], 0, _m['origin']['z']]; W0, UE = np.array([-18.63, -560.42]), np.array([.9895, .1449]); UN = np.array([.1449, -.9895])
_q = W0 + UE * 2 - UN * 1.0; _c = _t.mean(1); _n = np.abs(np.cross(_t[:, 1] - _t[:, 0], _t[:, 2] - _t[:, 0])); _f = [k for k in np.where((_n[:, 1] > .9 * np.linalg.norm(_n, axis=1)) & (_c[:, 1] > 2.5) & (_c[:, 1] < 7.5))[0] if Polygon(_t[k][:, [0, 2]]).buffer(.05).contains(Point(_q))]
NAVX = [(x_, S_['y'], z_) for S_ in SLABS if S_.get('nav') for t_ in shapely.constrained_delaunay_triangles(Polygon(S_['p'])).geoms for x_, z_ in np.array(t_.exterior.coords)[:3]] + NAVS
def tread(p, y, th): plate(p, y, th, code['stair']); q = [(a[0], y, a[1]) for a in p]; NAVX.extend([q[0], q[1], q[2], q[0], q[2], q[3]])  # 걷기 격자에도 넣는다
if _f:
    at = lambda s, d: tuple(W0 + UE * s + UN * d); y0 = 85.89; tread([at(-.1, 0), at(4.1, 0), at(4.1, 1.85), at(-.1, 1.85)], y0, .28); g_ = gf(*at(15.4, .9)); n_ = int(round((y0 - g_) / .165)); rs = (y0 - g_) / n_; s_ = 4.1; ys = [y0]; ss = [4.1]
    for k in range(1, n_):
        w_ = 1.35 if k == n_ // 2 else .3; tread([at(s_, .05), at(s_ + w_ + .02, .05), at(s_ + w_ + .02, 1.8), at(s_, 1.8)], y0 - rs * k, .42); s_ += w_; ys.append(y0 - rs * k); ss.append(s_)
    for d in (.05, 1.8): railing([at(s, d) for s in ss], ys, 1.0, 'metal', 1.5, 2, 0)
    railing([at(-.1, .1), at(-.1, 1.8), at(4.1, 1.8)], [y0] * 3, 1.0, 'metal', 1.4, 2, 0)
    for s in (0, 4.0): beam((*np.insert(np.array(at(s, 1.65)), 1, g_ - .3),), (*np.insert(np.array(at(s, 1.65)), 1, y0 - .28),), .3, .3, code['deck'], (1, 0, 0))
    print('113 stair', n_, 'steps', round(rs, 3), 'foot', np.round(at(s_, .9), 1), round(g_, 2))
# 문 앞 참과 단: 아래 단일수록 넓은 판을 겹쳐 땅에 묻는다. 땅이 높은 쪽은 단이 저절로 가려진다
def navtop(g, y): NAVX.extend((x_, y, z_) for q in getattr(g, 'geoms', [g]) if q.geom_type == 'Polygon' and q.area > .01 for t_ in shapely.constrained_delaunay_triangles(q).geoms for x_, z_ in np.array(t_.exterior.coords)[:3])
for Q_ in PORCH:
    at = lambda s, d: _sd(Q_['o'], Q_['n'], s, d); (s0, s1), (d0, d1) = Q_['s'], Q_['d']; y0 = Q_['y']; st = Q_.get('st'); a_, b_ = st or (s0, s1); lo = min(gf(*at(s, d1 + .7)) for s in np.linspace(a_, b_, 7)); n_ = max(1, math.ceil((y0 - lo - .04) / .16)); rs = (y0 - lo) / n_ if n_ < 5 else .16; done = Polygon([at(s0, d0), at(s1, d0), at(s1, d1), at(s0, d1)])
    plate([at(s0, d0), at(s1, d0), at(s1, d1), at(s0, d1)], y0, y0 - lo + .5, code['stair']); navtop(done, y0)
    for k in range(1, n_):
        w_ = Q_['run'] * k; o_ = 0 if st else w_; p_ = [at(a_ - o_, d1 - .05 if st else d0), at(b_ + o_, d1 - .05 if st else d0), at(b_ + o_, d1 + w_), at(a_ - o_, d1 + w_)]; plate(p_, y0 - rs * k, .6, code['stair']); g_ = Polygon(p_).difference(done)
        navtop(unary_union([t_ for t_ in shapely.constrained_delaunay_triangles(g_).geoms if gf(t_.centroid.x, t_.centroid.y) < y0 - rs * k + .02]) if g_.geom_type == 'Polygon' else g_, y0 - rs * k); done = done.union(Polygon(p_))
    for r_ in Q_.get('rail', []): railing([at(*q) for q in r_], [y0] * len(r_), 1.05, 'metal', 1.5, 4, 0)
    print('porch', np.round(at(0, d1), 1), n_, 'risers', round(rs, 3))
x0, x1, z0, z1, ya, yb = STEP59; n_ = 7
for k in range(1, n_ + 1): u = x0 + (x1 - x0) * (k - 1) / n_; tread([(u, z0), (u + (x1 - x0) / n_ + (.03 if k < n_ else .5), z0), (u + (x1 - x0) / n_ + (.03 if k < n_ else .5), z1), (u, z1)], ya + (yb - ya) * k / n_ + (.004 if k == n_ else 0), .35)
# 38동 서쪽: 바깥 보도의 높이를 유리까지 그대로 잇는 비탈 포장. 북쪽 1층 바닥으로는 단을 내려가고 남쪽 끝은 난간으로 막는다
L38, D38 = DECK38; s_ = np.linspace(0, L38, 26); h_ = np.array([gf(*_s38(s, -.9)) for s in s_]); h_ = np.maximum.accumulate(np.convolve(np.r_[h_[0], h_, h_[-1]], [.25, .5, .25], 'valid')) + .02; q3 = lambda s, o, y: (_s38(s, o)[0], y, _s38(s, o)[1])
for a, b, ya, yb in zip(s_, s_[1:], h_, h_[1:]):
    q = [q3(a, -.35, ya), q3(b, -.35, yb), q3(b, D38, yb), q3(a, D38, ya)]; quad(*q, code['side']); quad(*q[::-1], code['side']); NAVX.extend([q[0], q[1], q[2], q[0], q[2], q[3]])
    quad(q3(a, -.35, ya - .5), q3(b, -.35, yb - .5), q3(b, -.35, yb), q3(a, -.35, ya), code['greystone'])
_y = 114.46; _k = max(2, math.ceil((h_[1] - _y) / .16)); _h = lambda v: float(np.interp(v, s_, h_))  # 38동 1층 바닥 높이까지 내려가는 단. 너비와 수는 추정
for k in range(1, _k): tread([_s38(1.0, D38 - .05 + .32 * (k - 1)), _s38(4.0, D38 - .05 + .32 * (k - 1)), _s38(4.0, D38 + .32 * k), _s38(1.0, D38 + .32 * k)], _h(2.5) - (_h(2.5) - _y) * k / _k, .5)
for a_, b_ in ((.1, .9), (4.1, 5.6)): railing([_s38(a_, D38 - .1), _s38(b_, D38 - .1)], [_h(a_), _h(b_)], 1.05, 'metal', 1.5, 4, 0)
beam(q3(0, D38 - .08, h_[0] - .81), q3(5.8, D38 - .08, h_[0] + (h_[3] - h_[0]) * 5.8 / s_[3] - .81), .16, 1.6, code['greystone']); beam(q3(-.02, -.35, h_[0] - .81), q3(-.02, D38, h_[0] - .81), .16, 1.6, code['greystone'])  # 땅속까지 내려 끝이 떠 보이지 않게 한다
beam(q3(L38, -.35, h_[-1] - 2.6), q3(L38, D38, h_[-1] - 2.6), .24, 5.2, code['deck']); railing([_s38(L38 - .15, .2), _s38(L38 - .15, D38 - .1)], [h_[-1]] * 2, 1.05, 'metal', 1.5, 4, 0); print('38 deck', np.round(h_[[0, 2, 12, 25]], 2), _k)
# 관정관 큰 계단 앞 양옆 넓은 단: 마당까지 두 단을 앞과 바깥 옆으로 둘러 내린다(사진 62-1/web-naver-02. 단 너비는 추정)
for a_, b_, l_ in (((-18.42, 149.96), (-16.88, 147.5), 3.82), ((-12.58, 140.64), (-14.12, 143.1), 3.82)):  # 바깥 모서리, 안쪽 모서리, 옆면 길이
    u_ = np.array((-.848, -.531)); a_, b_ = np.array(a_), np.array(b_); v_ = (a_ - b_) / np.hypot(*(a_ - b_))
    for k in (1, 2):
        w_, i_ = .34 * k, .34 * (k - 1) - .02; y_ = 100.64 - .158 * k
        tread([tuple(b_ + u_ * i_), tuple(b_ + u_ * w_), tuple(a_ + u_ * w_ + v_ * w_), tuple(a_ + u_ * i_ + v_ * w_)], y_, .45); tread([tuple(a_ + u_ * i_ + v_ * i_), tuple(a_ + u_ * i_ + v_ * w_), tuple(a_ - u_ * l_ + v_ * w_), tuple(a_ - u_ * l_ + v_ * i_)], y_, .45)
# 58동 현관 바닥: 붉은 띠가 밝은 판을 두르는 무늬가 문까지 이어진다(사진 058/web-google-02·03)
_in = [rect58(t + .1, t + 1.70, d + .075, d + 1.065) for t in np.arange(20.7, 32.8, 1.8) for d in np.arange(-9.12, 8.6, 1.14)]; _bx = rect58(20.7, 33.1, -9.1, 8.4)
flatdec(_bx.difference(unary_union(_in)), 79.835, 'redpave'); flatdec(unary_union(_in).intersection(_bx), 79.835, 'granite')
np.save(W + 'navx.npy', np.array(NAVX, float).reshape(-1, 3))
# 86동 앞 찻길 글씨 '치과병원'(거리 사진 266°)
from PIL import Image as Im_, ImageDraw as Id_, ImageFont as If_
import cv2 as cv_
(x_, z_), (dx_, dz_) = TOLL[0]; _f = If_.truetype('/System/Library/Fonts/AppleSDGothicNeo.ttc', 180, index=6); d_ = np.array([dx_, dz_]) / np.hypot(dx_, dz_); r_ = np.array([-d_[1], d_[0]]); c_ = np.array([x_, z_]) - d_ * 8.5 + r_ * 1.25; P86 = []
for i, ch in enumerate('치과병원'):
    im = Im_.new('L', (220, 240)); Id_.Draw(im).text((20, 10), ch, 255, font=_f); cs, hi = cv_.findContours((np.array(im) > 127).astype('u1'), cv_.RETR_CCOMP, cv_.CHAIN_APPROX_SIMPLE)
    for k, c in enumerate(cs):
        if hi[0][k][3] >= 0 or len(c) < 3: continue
        hs = []; j = hi[0][k][2]
        while j >= 0: hs.append(cs[j][:, 0]) if len(cs[j]) > 3 else 0; j = hi[0][j][0]
        P_ = Polygon(c[:, 0], hs).buffer(0).simplify(2.2); f86 = lambda p: c_ + r_ * ((p[0] / 200 + i) * .76 - 1.56) + d_ * (1.3 - p[1] / 200 * 2.9)
        for g_ in getattr(P_, 'geoms', [P_]):
            if g_.area > 20: P86 += [Polygon([f86(p) for p in t.exterior.coords]) for t in shapely.constrained_delaunay_triangles(g_).geoms]
paint(P86, code['white']); print('86 글씨', len(P86))
HEDGE_T = np.concatenate([HEDGE_T, [(x_, float(gf(x_, z_)) - .1, z_, h_, k_) for x_, z_, h_, k_ in BEDTREES] + WALLHEDGE])
# 줄기가 굽고 옆으로 퍼진 소나무: 작은 수관 여럿을 가지 끝에 얹는다(정문 화단은 사진 gate/a5, 자하연 물가는 001/n-ed38594d. 모양은 추정)
def widepine(x_, z_, h, r, lean=(0, 0), n=7, seed=0):
    R_ = np.random.default_rng(seed); y_ = float(gf(x_, z_)); L_ = np.array(lean, float); P_ = [np.array([x_, y_ - .2, z_]), np.array([x_ + .28 * r * .3 + L_[0] * .25, y_ + h * .24, z_ - .1 * r + L_[1] * .25]), np.array([x_ - .10 * r + L_[0] * .6, y_ + h * .42, z_ + .10 * r + L_[1] * .6])]; add = []
    for i in range(2): tube(P_[i], P_[i + 1], .19 - .04 * i, .15 - .04 * i, code['darkstone'], 8)
    for i in range(n):
        a = i * 2.4 + R_.uniform(-.3, .3); q = r * (0 if i == 0 else .55 + .35 * (i % 2)); e = P_[2] + [math.cos(a) * q + L_[0] * .4, h * (.22 if i == 0 else .10 - .05 * (i % 2)), math.sin(a) * q + L_[1] * .4]; m = (P_[2] + e) / 2 + [0, .12, 0]; tube(P_[2], m, .085, .06, code['darkstone'], 6); tube(m, e, .06, .035, code['darkstone'], 6); add.append((e[0], e[1] - h * .30, e[2], h * R_.uniform(.60, .74), 250))
    return add
for c_, ra_, rb_ in BED38:
    q_ = shapely.affinity.rotate(shapely.affinity.scale(Point(*c_).buffer(1, 10), ra_, rb_), 8).difference(solidp.buffer(.3)); wall(LineString(q_.exterior.coords), -.2, .22, .16, 'greystone'); on([q_.buffer(-.08)], 'wood', .05); r38 = np.random.default_rng(38); HEDGE_T = np.concatenate([HEDGE_T, [(x_, float(gf(x_, z_)) - .02, z_, r38.uniform(.65, 1.0), 4) for x_, z_ in ((c_[0] + ra_ * .62 * math.cos(a_) * k_, c_[1] + rb_ * .55 * math.sin(a_) * k_) for a_, k_ in [(i_ * .9, .55 + .45 * (i_ % 2)) for i_ in range(7)]) if q_.buffer(-.2).contains(Point(x_, z_))]])
on([shapely.affinity.rotate(box(x_ - .55, z_ - .55, x_ + .55, z_ + .55), 14) for x_, z_ in ROW38], 'wood', .012)
HEDGE_T = np.concatenate([HEDGE_T, widepine(-326., -746.5, 6.2, 3.0, seed=3), widepine(-8.6, -79.6, 5.6, 1.8, (3.0, 1.2), 5, 5), widepine(21.5, -56.8, 5.8, 1.8, (-.8, -2.8), 5, 8), widepine(4.6, -96.2, 6.0, 1.9, (.6, 2.8), 5, 13), widepine(36.4, -68.5, 5.6, 1.8, (-2.8, .4), 5, 21)])
# ==== 19차 검토(외곽 2차): 모양과 치수는 모두 추정 ====
R19 = np.random.default_rng(19); SOFT_ = np.flatnonzero(np.isin(TC, [code[k] for k in ('grass', 'wood', 'trail', 'paved', 'side', 'foot')])); SP_ = V[TRI[SOFT_]]; ST19 = shapely.polygons(SP_[:, :, :2]); stree19 = STRtree(ST19)
def lay(gs, c, up=.02): paint([t for g in gs for q in getattr(g, 'geoms', [g]) if q.geom_type == 'Polygon' and q.area > .02 for t in (shapely.constrained_delaunay_triangles(q).geoms if len(q.exterior.coords) > 5 or q.interiors else [q])], code[c], stree19, ST19, SP_, up)
def bed19(c, w, d, a=0., y=None, h=.42, n=6, k=4):  # 낮은 돌턱을 두르고 관목을 심은 화단. a는 라디안
    q = shapely.affinity.rotate(box(c[0] - w, c[1] - d, c[0] + w, c[1] + d), math.degrees(a), origin=tuple(c)); wall(LineString(q.exterior.coords), -.2, h, .16, 'greystone'); p = np.array(q.exterior.coords)[:4]; y_ = [gf(*v) + h - .1 for v in p]; quad(*[(p[i][0], y_[i], p[i][1]) for i in ((0, 1, 2, 3) if (p[1] - p[0]) @ ((p[2] - p[1])[::-1] * (1, -1)) < 0 else (3, 2, 1, 0))], code['wood']); e = p[1] - p[0]; f_ = p[3] - p[0]; global HEDGE_T
    CARS.append(q.buffer(.1)); HEDGE_T = np.vstack([HEDGE_T, [(v[0], float(gf(*v)) + h - .15, v[1], R19.uniform(.55, .95), k) for _ in range(n) for v in [p[0] + e * R19.uniform(.12, .88) + f_ * R19.uniform(.15, .85)]]])
def bench19(p, d):  # 등받이 없는 나무 의자
    d = np.array(d, float) / np.hypot(*d); a, b = np.array(p) - d * .9, np.array(p) + d * .9; y = max(gf(*a), gf(*b)); beam((a[0], y + .44, a[1]), (b[0], y + .44, b[1]), .46, .07, code['wood_deck']); [beam((q[0], y - .1, q[1]), (q[0], y + .41, q[1]), .09, .4, code['dark'], (1, 0, 0)) for q in (a + d * .25, b - d * .25)]; CARS.append(LineString([a, b]).buffer(.26, cap_style='flat'))
# 관악IC 터널 갱구: 콘크리트 앞벽과 날개벽, 어두운 안벽과 천장등, 위를 덮은 풀 비탈, 문틀 표지대. 이름표는 확인되지 않아 비워 둔다
for P_ in PORTAL:
    y0 = P_[3] + .1; W_ = P_[2]; at = lambda s, o, k: (*[_pt19(P_, s, o)[0]], y0 + k, _pt19(P_, s, o)[1]); D_ = np.array(P_[1]); up_ = (D_[0], 0, D_[1])
    beam(at(.1, -W_ - 5.2, 6.75), at(.1, W_ + 5.2, 6.75), .9, 2.3, code['deck']); beam(at(-.15, -W_ - 5.4, 7.95), at(-.15, W_ + 5.4, 7.95), 1.3, .28, code['canopy'])
    for sg in (-1, 1):
        beam(at(.1, sg * (W_ + 2.7), -1), at(.1, sg * (W_ + 2.7), 5.7), .9, 5.2, code['deck'], np.array([-D_[1], 0, D_[0]]))
        quad(at(-.36, sg * W_, 5.65), at(-.36, sg * (W_ - 1.7), 5.65), at(-.36, sg * W_, 3.9), at(-.36, sg * W_, 3.9), code['deck'])
        a, b = at(.2, sg * (W_ - .12), -.2), at(12.2, sg * (W_ - .12), -.2); q = [a, b, (b[0], y0 + 5.7, b[2]), (a[0], y0 + 5.7, a[2])]; quad(*(q if sg < 0 else q[::-1]), code['greystone']); quad(*(q[::-1] if sg < 0 else q), code['greystone'])
        for k in (3.2,): beam(at(.4, sg * (W_ - .2), k), at(12, sg * (W_ - .2), k), .05, .12, code['lamp'])
        # 날개벽: 길을 따라 낮아지며 비탈을 받친다
        p_ = [_pt19(P_, -s, sg * (W_ + .55 + s * .10)) for s in (0, 3.5, 7, 10.5)]; h_ = [6.2, 4.6, 3.0, 1.5]
        for (u, v), (hu, hv) in zip(zip(p_, p_[1:]), zip(h_, h_[1:])):
            for z_ in (0, 1): o_ = np.array([-D_[1], D_[0]]) * sg * .45 * z_; q = [(u[0] + o_[0], y0 - .6, u[1] + o_[1]), (v[0] + o_[0], y0 - .6, v[1] + o_[1]), (v[0] + o_[0], y0 + hv, v[1] + o_[1]), (u[0] + o_[0], y0 + hu, u[1] + o_[1])]; quad(*q, code['deck']); quad(*q[::-1], code['deck'])
            o_ = np.array([-D_[1], D_[0]]) * sg * .45; q = [(u[0], y0 + hu, u[1]), (v[0], y0 + hv, v[1]), (v[0] + o_[0], y0 + hv, v[1] + o_[1]), (u[0] + o_[0], y0 + hu, u[1] + o_[1])]; quad(*q, code['canopy']); quad(*q[::-1], code['canopy'])
        CARS.append(LineString(p_).buffer(.5))
    for o0, o1, k, c in [(-W_, W_, -.05, 'darkstone'), (-W_ + .5, -W_ + .65, -.03, 'white'), (W_ - .65, W_ - .5, -.03, 'white')]: q = [at(-.4, o0, k), at(12.1, o0, k), at(12.1, o1, k), at(-.4, o1, k)]; n_ = np.cross(np.subtract(q[1], q[0]), np.subtract(q[2], q[0])); quad(*(q if n_[1] > 0 else q[::-1]), code[c])
    q = [at(12.1, -W_, -.3), at(12.1, W_, -.3), at(12.1, W_, 5.8), at(12.1, -W_, 5.8)]; quad(*q, code['tyre']); quad(*q[::-1], code['tyre'])
    q = [at(0, -W_, 5.62), at(12.2, -W_, 5.62), at(12.2, W_, 5.62), at(0, W_, 5.62)]; quad(*q, code['dark']); quad(*q[::-1], code['dark']); [beam(at(s, o, 5.5), at(s + 1.6, o, 5.5), .3, .08, code['lamp']) for o in (-W_ * .45, W_ * .45) for s in (1, 4.5, 8)]
    q = [at(.5, -W_ - .3, 7.1), at(12.6, -W_ - .3, 7.1), at(12.6, W_ + .3, 7.1), at(.5, W_ + .3, 7.1)]; n_ = np.cross(np.subtract(q[1], q[0]), np.subtract(q[2], q[0])); quad(*(q if n_[1] > 0 else q[::-1]), code['grass'])
    CARS.append(LineString([_pt19(P_, .9, -W_), _pt19(P_, .9, W_)]).buffer(.5)); a_, b_ = _pt19(P_, -.1, -W_ - 5), _pt19(P_, -.1, W_ + 5); railing([a_, b_], [y0 + 8.1] * 2, 1.1, 'metal', 2.0, 3, 0)
    e0, e1 = at(-26, -W_ - 1.2, 0), at(-26, W_ + 1.2, 0)
    for e in (e0, e1): tube((e[0], gf(e[0], e[2]) - .4, e[2]), (e[0], y0 + 6.6, e[2]), .2, .16, code['metal'], 10); CARS.append(Point(e[0], e[2]).buffer(.35))
    beam((e0[0], y0 + 6.4, e0[2]), (e1[0], y0 + 6.4, e1[2]), .22, .3, code['metal']); beam((e0[0], y0 + 7.1, e0[2]), (e1[0], y0 + 7.1, e1[2]), .16, .16, code['metal'])
    for o in np.linspace(-W_ * .55, W_ * .55, 2 if W_ < 8 else 3): c_ = at(-26.2, o, 6.75); d_ = np.array([-D_[1], D_[0]]) * 1.9; beam((c_[0] - d_[0], c_[1], c_[2] - d_[1]), (c_[0] + d_[0], c_[1], c_[2] + d_[1]), .12, 1.7, code['signblue'])
# 71동 앞 내려간 마당: 테두리 난간, 동쪽 유리벽과 기둥, 바닥 화분, 광장 화단과 의자, 71동 쪽 기둥 열
_rim = [(38.12, -.12), (38.12, 15.32)]; _r71 = lambda P_: railing([_k71(*q) for q in P_], [gf(*_k71(q[0] + (.5 if q[0] > 38 else -.5 if q[0] < 0 else 0), q[1] + (-.5 if q[1] < 0 else .5 if q[1] > 15.2 else 0))) for q in P_], 1.1, 'dark', 1.5, 5, 0)
_L = lambda P_: [tuple(np.array(P_[i]) + (np.array(P_[i + 1]) - P_[i]) * t) for i in range(len(P_) - 1) for t in np.arange(0, 1, .125)] + [P_[-1]]
_r71(_L([(-.12, 4.5), (-.12, -.12), (38.12, -.12)])); _r71(_L([(-.12, 10.7), (-.12, 15.32), (38.12, 15.32), (38.12, -.12)]))
for s in np.arange(1.2, 37, 4.4):
    a, b = _k71(s, 15.05), _k71(s + 4.0, 15.05); beam((a[0], Y71 + 1.75, a[1]), (b[0], Y71 + 1.75, b[1]), .1, 3.1, code['glass']); [beam((q[0], Y71, q[1]), (q[0], Y71 + 3.5, q[1]), .12, .16, code['metal'], (1, 0, 0)) for q in (_k71(s, 14.95), _k71(s + 2, 14.95), _k71(s + 4, 14.95))]
a, b = _k71(.6, 14.6), _k71(37.4, 14.6); beam((a[0], Y71 + 3.6, a[1]), (b[0], Y71 + 3.6, b[1]), 1.1, .28, code['deck'])
for s, o in ((17.5, 3), (17.5, 11.4), (25, 3), (25, 11.4), (32.5, 7.4)):
    c_ = _k71(s, o); y_ = Y71; q = [_k71(s + u * 1.3, o + v * 1.3) for u, v in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
    for i in range(4): beam((q[i][0], y_ + .2, q[i][1]), (q[(i + 1) % 4][0], y_ + .2, q[(i + 1) % 4][1]), .2, .5, code['wood_deck'])
    e_ = [(v[0], y_ + .36, v[1]) for v in q]; quad(*e_, code['wood']); quad(*e_[::-1], code['wood']); HEDGE_T = np.vstack([HEDGE_T, [(c_[0], y_ + .3, c_[1], 3.4, 3), *[(c_[0] + a_, y_ + .3, c_[1] + b_, .6, 4) for a_, b_ in ((.7, .6), (-.7, .5), (.5, -.8), (-.6, -.7))]]]); CARS.append(Polygon(q).buffer(.12))
for c_, w_, d_ in BED71: bed19(c_, d_, w_, -math.atan2(.36, .933), n=7 if w_ > 3 else 3)
for s in np.arange(3, 37, 8.0): bench19(_k71(s, 20.4), (.36, .933)); bench19(_k71(s + 2, -4.8), (.36, .933))
for s in np.arange(-6, 38, 5.5):  # 건물 정면과 나란한 가벼운 기둥 열과 얇은 지붕
    c_ = _k71(s, 27.0); g_ = gf(*c_); solidp.distance(Point(c_)) > 1 and (beam((c_[0], g_ - .3, c_[1]), (c_[0], 82.7, c_[1]), .26, .26, code['deck'], (1, 0, 0)), CARS.append(Point(c_).buffer(.25)))
a, b = _k71(-7, 27.0), _k71(33.5, 27.0); beam((a[0], 82.8, a[1]), (b[0], 82.8, b[1]), 2.2, .22, code['canopy'])
# 기숙사 가운데 길: 누런 잔 블록과 노란 줄, 양쪽 나무와 의자
M_ = LineString(MALL[1:-1]); mz = M_.buffer(4.75, cap_style='flat'); on([mz.difference(M_.buffer(.9, cap_style='flat'))], 'mall', .008); on([M_.buffer(.9, cap_style='flat')], 'foot', .008); on([M_.offset_curve(o).buffer(.07, cap_style='flat') for o in (-3.3, 3.3)], 'yellow', .014)
for i, s in enumerate(np.arange(5, M_.length - 4, 7.2)):
    a, b = np.array(M_.interpolate(s).coords[0]), np.array(M_.interpolate(s + .5).coords[0]); d_ = (b - a) / np.hypot(*(b - a)); n_ = np.array([-d_[1], d_[0]])
    for sg in (-1, 1):
        q = a + n_ * sg * 4.1; w_ = [w for w in ways if w['walk'] and w['w'] < 9 and LineString(w['c']).distance(Point(q)) < w['w'] / 2 + .9]
        if w_ or DOORV.contains(Point(q)): continue
        if (i + (sg > 0)) % 3 == 2: bench19(q, d_)
        else: on([Point(q).buffer(.75, 4)], 'wood', .016); HEDGE_T = np.vstack([HEDGE_T, [(q[0], float(gf(*q)) - .1, q[1], R19.uniform(5.6, 6.8), [0, 3, 1][i % 3])]])
# 낙성대 텃밭: 구획마다 다른 작물과 맨흙, 사이 흙길, 비닐온실
_keep19 = unary_union([LY[k].buffer(.8) for k in ('road', 'side', 'ped', 'foot', 'trail', 'park', 'stair', 'lot')] + [solidp.buffer(2)]); nf_ = 0; ROWS_ = {'crop': [], 'field': [], 'trail': []}
for p_, nu, nv in FARM:
    c_ = np.array(p_, float); F_ = Polygon(p_).difference(_keep19); at = lambda u, v: tuple((c_[0] * (1 - u) + c_[1] * u) * (1 - v) + (c_[3] * (1 - u) + c_[2] * u) * v); lu, lv = math.dist(c_[0], c_[1]), math.dist(c_[1], c_[2]); ROWS_['trail'].append(F_)
    for i in range(nu):
        for j in range(nv):
            u0, u1, v0, v1 = i / nu + .5 / lu, (i + 1) / nu - .5 / lu, j / nv + .5 / lv, (j + 1) / nv - .5 / lv; q = Polygon([at(u0, v0), at(u1, v0), at(u1, v1), at(u0, v1)]).intersection(F_); k = R19.random()
            if q.area < 4: continue
            ROWS_['field'].append(q); nf_ += 1
            if k > .68: continue
            m = max(3, int(lv / nv / 1.15))
            for r_ in range(m):
                v = v0 + (v1 - v0) * (r_ + .5) / m; h_ = .3 / lv; g = Polygon([at(u0 + .01, v - h_), at(u1 - .01, v - h_), at(u1 - .01, v + h_), at(u0 + .01, v + h_)]).intersection(F_)
                if k < .5: ROWS_['crop'].append(g)
                if .30 < k < .5 and r_ % 2 == 0 and not g.is_empty: HEDGE_T = np.vstack([HEDGE_T, [(x_, float(gf(x_, z_)) - .05, z_, R19.uniform(.4, .75), 4) for t in np.arange(.12, .95, .2) for x_, z_ in [at(u0 + (u1 - u0) * t, v)]]])
for k, u in (('trail', .02), ('field', .03), ('crop', .042)): lay(ROWS_[k], k, u)
for c_, l_, w_, a_ in GLASSH:
    d_ = np.array([math.cos(math.radians(a_)), math.sin(math.radians(a_))]); n_ = np.array([-d_[1], d_[0]]); r_ = w_ / 2; g_ = min(gf(*(np.array(c_) + d_ * s * l_ / 2 + n_ * o * r_)) for s in (-1, 1) for o in (-1, 1)); at = lambda s, t: (c_[0] + d_[0] * s + n_[0] * r_ * math.cos(t), g_ + .15 + (r_ * .92 if w_ < 6 else 3.9) * math.sin(t) ** .8, c_[1] + d_[1] * s + n_[1] * r_ * math.cos(t)); T_ = np.linspace(0, math.pi, 9)
    for i in range(8):
        q = [at(-l_ / 2, T_[i]), at(l_ / 2, T_[i]), at(l_ / 2, T_[i + 1]), at(-l_ / 2, T_[i + 1])]; m_ = np.cross(np.subtract(q[1], q[0]), np.subtract(q[2], q[0])); q = q if m_ @ [n_[0] * math.cos(T_[i] + .2), math.sin(T_[i] + .2), n_[1] * math.cos(T_[i] + .2)] > 0 else q[::-1]; quad(*q, code['greystone' if w_ < 6 else 'canopy'])
        for e in (-1, 1): f_ = [at(e * l_ / 2, T_[i]), at(e * l_ / 2, T_[i + 1]), (c_[0] + d_[0] * e * l_ / 2, g_ + .1, c_[1] + d_[1] * e * l_ / 2)]; tri3(f_ + f_[::-1], code['canopy'])
    for s in np.arange(-l_ / 2, l_ / 2 + .1, l_ / round(l_ / 3)): [beam(at(s, u), at(s, v), .07, .07, code['metal']) for u, v in zip(T_, T_[1:])]
    CARS.append(LineString([np.array(c_) - d_ * l_ / 2, np.array(c_) + d_ * l_ / 2]).buffer(r_ + .1, cap_style='flat'))
log('텃밭 구획', nf_)
# 과학전시관 앞마당: 못을 두른 돌테와 물줄기 대신 낮은 분수대, 전시물 셋(지구본, 고리, 삼각뿔)
_sc, _sr = SCI; _sy = max(gf(_sc[0] + (_sr + .8) * math.cos(a), _sc[1] + (_sr + .8) * math.sin(a)) for a in np.linspace(0, 6.28, 16)); _ring19 = [(_sc[0] + (_sr + .1) * math.cos(a), _sc[1] + (_sr + .1) * math.sin(a)) for a in np.linspace(0, 2 * math.pi, 49)]
for u, v in zip(_ring19, _ring19[1:]): beam((u[0], _sy + .05, u[1]), (v[0], _sy + .05, v[1]), .5, 1.1, code['greystone'])
CARS.append(Point(_sc).buffer(_sr + .4)); tube((_sc[0], 59.4, _sc[1]), (_sc[0], 60.5, _sc[1]), 1.5, 1.2, code['greystone'], 16); on([Point(_sc).buffer(_sr + r_ + .2, 24).difference(Point(_sc).buffer(_sr + r_ - .2, 24)) for r_ in (1.6, 3.2)], 'darkstone')
def ball(c, r, k, n=9):
    a = np.linspace(-math.pi / 2, math.pi / 2, n); b = np.linspace(0, 2 * math.pi, 2 * n - 1); f = lambda i, j: (math.cos(a[i]) * math.cos(b[j]), math.sin(a[i]), math.cos(a[i]) * math.sin(b[j]))
    for i in range(n - 1):
        for j in range(2 * n - 2): N_ = [f(i, j), f(i + 1, j), f(i + 1, j + 1), f(i, j), f(i + 1, j + 1), f(i, j + 1)]; tri3([np.array(c) + np.array(v) * r for v in N_], code[k], N_)
for (x_, z_), kind in (((588, -1012), 0), ((553.5, -1036), 1), ((598, -1010), 2)):
    y_ = gf(x_, z_); tube((x_, y_ - .3, z_), (x_, y_ + .5, z_), 1.5, 1.5, code['greystone'], 14); CARS.append(Point(x_, z_).buffer(1.7))
    if kind == 0: ball((x_, y_ + 2.0, z_), 1.5, 'signblue'); ring_ = [(x_ + 1.9 * math.cos(a), y_ + 2.0 + 1.9 * math.sin(a), z_ + .6 * math.cos(a)) for a in np.linspace(0, 6.2832, 25)]; [beam(u, v, .1, .1, code['metal']) for u, v in zip(ring_, ring_[1:])]
    elif kind == 1: ring_ = [(x_ + 1.6 * math.cos(a), y_ + 2.2 + 1.7 * math.sin(a), z_) for a in np.linspace(0, 6.2832, 25)]; [beam(u, v, .3, .3, code['orange']) for u, v in zip(ring_, ring_[1:])]
    else: b_ = [(x_ - 1, y_ + .5, z_ - 1), (x_ + 1, y_ + .5, z_ - 1), (x_ + 1, y_ + .5, z_ + 1), (x_ - 1, y_ + .5, z_ + 1)]; [tri3([b_[i], (x_, y_ + 4.2, z_), b_[(i + 1) % 4], b_[i], b_[(i + 1) % 4], (x_, y_ + 4.2, z_)], code['canopy']) for i in range(4)]
# 농구장: 하프라인과 자유투 구역, 골대, 초록 울타리. 운동장 조명탑
hl = []; hoopz = unary_union([Polygon(q) for q in HOOP]); tennis_ = LineString(hoopz.buffer(2.0, join_style='mitre').exterior.coords)
for q in HOOP:
    q = np.array(q); u, v = q[1] - q[0], q[2] - q[1]
    if np.hypot(*u) < np.hypot(*v): u, v = v, u
    A_, B_ = np.hypot(*u), np.hypot(*v); u, v = u / A_, v / B_; c_ = q.mean(0); at = lambda s, o: tuple(c_ + u * s + v * o); L_, W_ = min(14, A_ / 2 - 1.6), min(7.5, B_ / 2 - 1.2); g_ = lambda s, o: gf(*at(s, o))
    hl += [[(-L_, -W_), (L_, -W_), (L_, W_), (-L_, W_), (-L_, -W_)], [(0, -W_), (0, W_)], [(1.8 * math.cos(a), 1.8 * math.sin(a)) for a in np.linspace(0, 6.2832, 25)]]; pts_ = hl[-3:]
    for e in (-1, 1):
        pts_ += [[(e * L_, -2.45), (e * (L_ - 5.8), -2.45), (e * (L_ - 5.8), 2.45), (e * L_, 2.45)], [(e * (L_ - 5.8 - 1.8 * math.sin(a)), 1.8 * math.cos(a)) for a in np.linspace(0, math.pi, 13)], [(e * (L_ - 1.6 - 6.6 * math.sin(a)), 6.6 * math.cos(a)) for a in np.linspace(0, math.pi, 19)]]
        y_ = g_(e * L_, 0); p3 = lambda s, o, k: (at(e * s, o)[0], y_ + k, at(e * s, o)[1]); tube(p3(L_ + .9, 0, -.3), p3(L_ + .9, 0, 2.9), .1, .1, code['dark'], 8); beam(p3(L_ + .9, 0, 2.85), p3(L_ - 1.15, 0, 3.3), .12, .14, code['dark']); beam(p3(L_ - 1.2, -.9, 3.45), p3(L_ - 1.2, .9, 3.45), .05, 1.05, code['white']); beam(p3(L_ - 1.26, -.3, 3.2), p3(L_ - 1.26, .3, 3.2), .03, .04, code['orange']); rg = [p3(L_ - 1.55 - .23 * math.cos(a), .23 * math.sin(a), 3.05) for a in np.linspace(0, 6.2832, 11)]; [beam(a, b, .03, .03, code['orange']) for a, b in zip(rg, rg[1:])]; CARS.append(Point(at(e * (L_ + .9), 0)).buffer(.18))
    line_([LineString([at(*v_) for v_ in l_]).buffer(.05, cap_style='square', join_style='mitre') for l_ in pts_])
k_ = np.arange(0, tennis_.length, 2.9)
for i, s0 in enumerate(k_):
    s1 = min(tennis_.length, s0 + 2.9); p_, q_ = tennis_.interpolate(s0), tennis_.interpolate(s1)
    if i in (3, 14) or STAIRB.intersects(LineString([p_, q_])): continue  # 드나드는 문
    ya, yb = gf(p_.x, p_.y), gf(q_.x, q_.y); RAIL3.append(np.array([[p_.x, p_.y, ya], [q_.x, q_.y, yb]])); tube((p_.x, ya - .2, p_.y), (p_.x, ya + 3.05, p_.y), .035, .035, code['green'], 5)
    for k in (.08, 1.05, 2.05, 3.02): beam((p_.x, ya + k, p_.y), (q_.x, yb + k, q_.y), .035, .035, code['green'])
    for t in np.arange(.12, 1, .125): x_, z_ = p_.x + (q_.x - p_.x) * t, p_.y + (q_.y - p_.y) * t; y_ = ya + (yb - ya) * t; beam((x_, y_ + .08, z_), (x_, y_ + 3.02, z_), .008, .008, code['green'], (1, 0, 0))
for x_, z_ in MAST:
    y_ = gf(x_, z_); d_ = np.array(ST_C) - (x_, z_); d_ /= np.hypot(*d_); n_ = np.array([-d_[1], d_[0]]); tube((x_, y_ - .4, z_), (x_, y_ + .7, z_), .42, .42, code['deck'], 10); tube((x_, y_ + .7, z_), (x_, y_ + 21, z_), .27, .13, code['metal'], 10); CARS.append(Point(x_, z_).buffer(.5))
    for k in (19.4, 20.8):
        beam((x_ - n_[0] * 2, y_ + k, z_ - n_[1] * 2), (x_ + n_[0] * 2, y_ + k, z_ + n_[1] * 2), .12, .12, code['metal'])
        for o in np.linspace(-1.75, 1.75, 5): a = np.array([x_, z_]) + n_ * o; beam((a[0] + d_[0] * .12, y_ + k + .1, a[1] + d_[1] * .12), (a[0] + d_[0] * .4, y_ + k - .08, a[1] + d_[1] * .4), .5, .42, code['lamp'])
# 950동 앞 계단식 화단, 919동 안마당 화단과 의자
HEDGE_T = np.vstack([HEDGE_T, [(c_[0] + R19.uniform(-1.6, 1.6), y_ - .06, c_[1], R19.uniform(.7, 1.15), 4) for c_, y_ in BED950], [(663.5 - 6 * k + 1, 99.1 - .95 * k, z_, 5.4, 2) for k in range(3) for z_ in (-544, -535.5)]])
for c_, w_, d_ in BED919: bed19(c_, w_, d_, .08, n=5)
for c_ in ((566.6, -360.5), (559, -361), (555, -350), (565.5, -350)): bench19(c_, (.99, .1))
# 어린이집 놀이마당: 고무 바닥 무늬, 미끄럼틀과 그네, 그늘막, 낮은 색 울타리
_pl = Polygon(PLAY); on([_pl.buffer(-.4)], 'tartan', .008); on([Point(562, -665).buffer(3.4, 12), Point(571, -673.5).buffer(2.4, 10)], 'green', .014); on([Point(568, -665.5).buffer(2.2, 10)], 'guideblue', .016)
_g = gf(563, -667); at = lambda x, k, z: (x, _g + k, z)
for x_, z_ in ((560.5, -668.4), (562.3, -668.4), (560.5, -666.6), (562.3, -666.6)): beam(at(x_, -.2, z_), at(x_, 3.0, z_), .12, .12, code['signblue'], (1, 0, 0))
beam(at(561.4, 1.35, -668.4), at(561.4, 1.35, -666.6), 1.8, .1, code['wood_deck']); beam(at(561.4, 3.05, -668.7), at(561.4, 3.05, -666.3), 2.3, .12, code['orange']); beam(at(562.3, 1.4, -667.5), at(565.4, .25, -667.5), .6, .06, code['yellow']); [beam(at(562.3, 1.52, -667.5 + o), at(565.4, .37, -667.5 + o), .06, .26, code['yellow']) for o in (-.3, .3)]; [beam(at(559.4 + k * .28, .25 + k * .27, -667.9), at(559.4 + k * .28, .25 + k * .27, -667.1), .28, .06, code['wood_deck']) for k in range(4)]; CARS.append(box(559.3, -668.7, 565.5, -666.3))
for z_ in (-676.6, -673.0): [beam(at(568.6 + o, -.1, z_ + s), at(568.6, 2.3, z_), .08, .08, code['green']) for o in (0,) for s in (-.0,)]; [beam(at(568.0, -.1, z_), at(568.6, 2.3, z_), .08, .08, code['green']), beam(at(569.2, -.1, z_), at(568.6, 2.3, z_), .08, .08, code['green'])]
beam(at(568.6, 2.3, -676.6), at(568.6, 2.3, -673), .08, .08, code['green']); [(beam(at(568.6, 2.25, z_ + o), at(568.6, .5, z_ + o), .02, .02, code['dark'], (1, 0, 0)), beam(at(568.6, .5, z_ - .22), at(568.6, .5, z_ + .22), .2, .04, code['tyre'])) for z_ in (-675.6, -674) for o in (-.2, .2)]; CARS.append(box(567.9, -676.7, 569.3, -672.9))
for x_, z_ in ((563.6, -662.6), (570.6, -664.4), (565.2, -659.6)): beam(at(x_, -.2, z_), at(x_, 3.1, z_), .1, .1, code['metal'], (1, 0, 0)); CARS.append(Point(x_, z_).buffer(.15))
q = [at(563.2, 3.1, -663), at(571.2, 3.1, -664.8), at(565.2, 3.1, -659.0)]; tri3(q + q[::-1], code['green'])
_f = LineString(PLAY + PLAY[:1]).difference(unary_union([solidp.buffer(.3), Point(562, -679.7).buffer(1.3)]))
for g in getattr(_f, 'geoms', [_f]):
    if g.length < 1: continue
    k_ = max(1, round(g.length / .3)); P19 = [g.interpolate(i / k_, normalized=True) for i in range(k_ + 1)]; RAIL3.append(np.array([[p.x, p.y, gf(p.x, p.y)] for p in P19])); [beam((p.x, gf(p.x, p.y) - .05, p.y), (p.x, gf(p.x, p.y) + 1.05, p.y), .09, .04, code[['orange', 'yellow', 'signblue', 'green'][i % 4]], (1, 0, 0)) for i, p in enumerate(P19)]; [beam((p.x, gf(p.x, p.y) + k, p.y), (q.x, gf(q.x, q.y) + k, q.y), .05, .06, code['white']) for p, q in zip(P19, P19[1:]) for k in (.3, .85)]
# 버들골 나무 띠와 소나무 무리
_nb = unary_union([LY[k].buffer(1.6) for k in ('road', 'side', 'ped', 'foot', 'stair', 'trail', 'water', 'paved', 'park', 'lot')] + [solidp.buffer(4), DOORV, Point(302, 174).buffer(41)]); shapely.prepare(_nb); add_ = []
for p_, st19, kinds, h0, h1 in BELT:
    P_ = Polygon(p_); shapely.prepare(P_); b_ = P_.bounds
    for x_ in np.arange(b_[0], b_[2], st19):
        for z_ in np.arange(b_[1], b_[3], st19):
            c_ = Point(x_ + R19.uniform(-.38, .38) * st19, z_ + R19.uniform(-.38, .38) * st19)
            if P_.contains(c_) and not _nb.contains(c_) and R19.random() < .9: add_.append((c_.x, float(gf(c_.x, c_.y)) - .12, c_.y, R19.uniform(h0, h1), kinds[R19.integers(len(kinds))]))
HEDGE_T = np.vstack([HEDGE_T, add_]); log('버들골 나무', len(add_))
# 새 못 둘레: 갈대처럼 낮고 성긴 덤불과 돌
for (p_, y_) in POND19[:BANK19]:
    a_ = next(q for q, l in LD['water'] if q.intersects(Polygon(p_))); r_ = a_.exterior
    for s in np.arange(0, r_.length, 1.5):
        q = r_.interpolate(s + R19.uniform(-.5, .5)); k = R19.random(); m_ = a_.centroid; o_ = np.array([q.x - m_.x, q.y - m_.y]); o_ /= np.hypot(*o_)
        if k < .62: c_ = np.array([q.x, q.y]) + o_ * R19.uniform(.5, 2.6); HEDGE_T = np.vstack([HEDGE_T, [(c_[0], float(gf(*c_)) - .1, c_[1], R19.uniform(.7, 1.5), 4)]])
        elif k > .86: rock(q.x, y_ + .05, q.y, R19.uniform(.25, .5), 'rock')

# 교수아파트 길가 옹벽 두 단: 자갈 박은 콘크리트 벽과 갓돌
for z0, z1 in WALL122:
    for x_, y1 in ((500.75, 69.15), (498.95, 70.05)):
        P19 = [(x_, z) for z in np.linspace(z0, z1, max(2, round((z1 - z0) / 2.5) + 1))]
        for a, b in zip(P19, P19[1:]):
            lo = min(gf(x_ + .5, a[1]), gf(x_ + .5, b[1])) - .4
            if y1 - lo < .6: continue
            beam((x_, (lo + y1 + .12) / 2, a[1]), (x_, (lo + y1 + .12) / 2, b[1]), .22, y1 + .12 - lo, code['retain']); beam((x_, y1 + .17, a[1]), (x_, y1 + .17, b[1]), .36, .12, code['greystone'])
_a, _b, _c, _d = (np.array(v) for v in PAVE39); _s39 = lambda t0, t1: Polygon([_a + (_d - _a) * t0, _b + (_c - _b) * t0, _b + (_c - _b) * t1, _a + (_d - _a) * t1])
for g_, c_, u_ in (([_s39(0, 1)], 'granite', .008), ([_s39(t_, t_ + .025) for t_ in (.41, .49, .94)], 'redpave', .013), ([_s39(.43, .49), _s39(.965, 1)], 'greystone', .013)): on(g_, c_, u_); paint(g_, code[c_], up=u_)
