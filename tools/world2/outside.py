# features.py 안에서 읽는다: 지도 경계 밖으로 이어지는 도로와 보도, 낮은 시가지, 가장자리 나무(도로는 OSM 선, 집 자리·높이·색은 식생 지수와 지형으로 어림한 추정)
FX0, FZ0, FS = -1600, -1760, 20; _gz, _gx = len(np.arange(FZ0, 2201, FS)), len(np.arange(FX0, 1601, FS)); YF = FAR[0]['p'][:, 1].reshape(_gz, _gx).copy(); XF, ZF = np.meshgrid(FX0 + np.arange(_gx) * FS, FZ0 + np.arange(_gz) * FS); _in = (XF >= X0) & (XF <= X1) & (ZF >= Z0) & (ZF <= Z1); YB = np.where(_in, b0(XF, ZF), YF)
def _fs(a, x, z, o=1): x, z = np.broadcast_arrays(np.asarray(x, float), np.asarray(z, float)); return map_coordinates(a, [(z.ravel() - FZ0) / FS, (x.ravel() - FX0) / FS], order=o, mode='nearest').reshape(x.shape)
YS = gaussian_filter(YB, .8); REG = box(X0, Z0, X1, Z1); RIMB = REG.buffer(330, join_style='mitre').difference(REG); RO = np.random.default_rng(1902)
DRIVE = {'primary': 13, 'secondary': 13, 'tertiary': 8, 'residential': 5.6, 'unclassified': 6, 'living_street': 5, 'service': 4.6, 'trunk': 10, 'secondary_link': 6.5, 'primary_link': 6.5, 'trunk_link': 6.5}; _nw = {w['id']: w for w in ways}; LINES = []  # 선, 폭, 큰길인지, 경계에서 맞출 높이
for e in osm():
    t = e.get('tags', {})
    if e['type'] != 'way' or t.get('highway') not in DRIVE or 'p' not in e or t.get('tunnel') == 'yes' or e['id'] in DROP: continue
    L = LineString(e['p']).difference(REG)
    if L.is_empty: continue
    w = _nw.get(e['id']); big = t['highway'] in ('primary', 'secondary', 'tertiary') or '낙성대로' in str(t.get('name')); wd = w['w'] if w else (ln(t) * 3.15 + .6 if ln(t) else DRIVE[t['highway']])
    for g in getattr(L, 'geoms', [L]):
        if g.length > 3: LINES.append((g, wd, big, t.get('oneway') == 'yes', e['id']))
# 경계에서 안쪽 길 높이에 맞춘다
_cx = []
for g, wd, big, one, i in LINES:
    w = _nw.get(i)
    if not w: continue
    for q in (g.coords[0], g.coords[-1]):
        if REG.boundary.distance(Point(q)) < .05: c_ = np.array(w['c']); _cx.append((*q, float(np.array(w['h'])[np.argmin(np.hypot(*(c_ - q).T))]) + .1 - float(_fs(YS, *q))))
_cx = np.array(_cx); print('경계를 넘는 길', len(_cx), _cx[:, 2].round(1).tolist())
def yo(x, z): x, z = np.asarray(x, float), np.asarray(z, float); w = np.exp(-((x[..., None] - _cx[:, 0]) ** 2 + (z[..., None] - _cx[:, 1]) ** 2) / 70. ** 2); w2 = w ** 6 + 1e-30; return _fs(YS, x, z) + (w2 * _cx[:, 2]).sum(-1) / w2.sum(-1) * w.max(-1)
CS_ = []
for g, wd, big, *_ in LINES:
    s = np.linspace(0, g.length, max(2, int(g.length / 2.5))); p = np.array([g.interpolate(v).coords[0] for v in s]); y = yo(p[:, 0], p[:, 1]); n_ = min(9, len(y) // 2 * 2 - 1)
    if n_ >= 3: k_ = n_ // 2; m_ = np.convolve(np.pad(y, k_, mode='reflect', reflect_type='odd'), np.ones(n_) / n_, 'valid'); f_ = np.clip(np.minimum(s, s[-1] - s) / 12, 0, 1); y = y * (1 - f_) + m_ * f_
    CS_.append(np.c_[p, y])
CS_ = np.concatenate(CS_); _ct = cKDTree(CS_[:, :2])
def yr(p):  # 가까운 중심선 표본 셋을 섞는다
    d, i = _ct.query(p, k=3); w = 1 / (d + .05) ** 2; return (w * CS_[i, 2]).sum(1) / w.sum(1)
cap_ = lambda g, w: g.buffer(w, cap_style='round', join_style='round', quad_segs=5)
Ro = unary_union([cap_(g, wd / 2) for g, wd, *_ in LINES]); Ro = Ro.buffer(2.6).buffer(-2.6).intersection(RIMB); _sw = [cap_(LineString(w['c']), w['w'] / 2) for w in ways if w['t'].get('footway') == 'sidewalk' and not w['bridge'] and not REG.contains(LineString(w['c']))]
So = unary_union(_sw + [cap_(g, wd / 2 + 2.7) for g, wd, big, *_ in LINES if big]); So = So.difference(Ro).intersection(RIMB).buffer(-.2).buffer(.2); Co = unary_union([Ro, So]); Vo = Co.buffer(7).difference(Co).intersection(RIMB)
# 먼 땅은 길 밑으로 내려 길을 뚫고 나오지 않게 한다
shapely.prepare(Co); _fd = shapely.distance(Co, shapely.points(XF, ZF)); _lo = (_fd < 29) & ~((XF > X0 + 1) & (XF < X1 - 1) & (ZF > Z0 + 1) & (ZF < Z1 - 1)); YF[_lo] = np.minimum(YF[_lo], yr(np.c_[XF[_lo], ZF[_lo]]) - .8 - .4 * np.clip(1 - _fd[_lo] / 12, 0, 1)); FAR[0]['p'][:, 1] = YF.ravel()
def drape(g, c, f, cell=12.):
    q = [q for q in getattr(g, 'geoms', [g]) if q.geom_type == 'Polygon' and q.area > .02]
    if not q: return
    b = np.array([q_.bounds for q_ in q]); xs, zs = np.arange(math.floor(b[:, 0].min() / cell) * cell, b[:, 2].max(), cell), np.arange(math.floor(b[:, 1].min() / cell) * cell, b[:, 3].max(), cell); X_, Z_ = np.meshgrid(xs, zs); bx_ = shapely.box(X_.ravel(), Z_.ravel(), X_.ravel() + cell, Z_.ravel() + cell); qa = np.array(q, dtype=object); i, j = STRtree(bx_).query(qa, predicate='intersects'); I_ = shapely.intersection(qa[i], bx_[j]); out = []
    for k in I_:
        for h in getattr(k, 'geoms', [k]):
            if h.geom_type == 'Polygon' and h.area > .003: out += [np.array(t.exterior.coords)[:3] for t in shapely.constrained_delaunay_triangles(h).geoms]
    a = np.array(out); y = f(a.reshape(-1, 2)).reshape(-1, 3); cr = (a[:, 1, 0] - a[:, 0, 0]) * (a[:, 2, 1] - a[:, 0, 1]) - (a[:, 1, 1] - a[:, 0, 1]) * (a[:, 2, 0] - a[:, 0, 0]); t = np.stack([a[..., 0], y, a[..., 1]], -1); t[cr > 0] = t[cr > 0][:, ::-1]; DEC.append((t[np.abs(cr) > 1e-5], code[c]))
_dc_ = lambda p: shapely.distance(Co, shapely.points(p)); drape(Ro, 'road', yr); drape(So, 'side', lambda p: yr(p) + .13); drape(Vo, 'grass', lambda p: (lambda k: (yr(p) + .12) * (1 - k) + (_fs(YF, p[:, 0], p[:, 1]) - .35) * k)(np.clip(_dc_(p) / 6.8, 0, 1)))
_kb = Ro.boundary.intersection(So.buffer(.03)); _kq = []
for g in getattr(_kb, 'geoms', [_kb]):
    if g.geom_type != 'LineString' or g.length < .2: continue
    p = np.array(g.segmentize(6).coords); y = yr(p)
    for a, b, u, v in zip(p, p[1:], y, y[1:]): _kq += [[(a[0], u - .05, a[1]), (b[0], v - .05, b[1]), (b[0], v + .13, b[1])], [(a[0], u - .05, a[1]), (b[0], v + .13, b[1]), (a[0], u + .13, a[1])]]
if _kq: DEC.append((np.array(_kq), code['kerb']))
_nx = [Point(q) for g, *_ in LINES for q in (g.coords[0], g.coords[-1]) if REG.boundary.distance(Point(q)) > 1]; _jx = unary_union([p.buffer(9) for p in _nx] or [Polygon()]); ml = {'yellow': [], 'white': []}
for g, wd, big, one, i in LINES:
    if not big: continue
    n_ = max(1 if one else 2, int(round((wd - .6) / 3.15))); inn = g.difference(_jx)
    for o in np.arange(1, n_) * (wd - .7) / n_ - (wd - .7) / 2:
        c_ = g.offset_curve(o).difference(_jx); mid = not one and abs(o) < .4
        for h in getattr(c_, 'geoms', [c_]):
            if h.length < 2: continue
            if mid: ml['yellow'] += [h.offset_curve(v).buffer(.07, cap_style='flat') for v in (-.14, .14)]
            else: ml['white'] += [shapely.ops.substring(h, s, min(h.length, s + 3)).buffer(.07, cap_style='flat') for s in np.arange(0, h.length - 1, 8)]
for k, v in ml.items():
    if v: drape(unary_union(v).intersection(Ro.buffer(-.1)), k, lambda p: yr(p) + .012)
# 낮은 시가지
_nd = gaussian_filter((s2['20260531nir'].astype(float) - s2['20260531red'].astype(float)) / np.maximum(1, s2['20260531nir'].astype(float) + s2['20260531red'].astype(float)), .6)
def ndv(x, z): lo, la = lonlat(x, z); u, v = tf.transform(lo, la); return map_coordinates(_nd, [(v - tt[5]) / tt[4] - .5, (u - tt[2]) / tt[0] - .5], order=1, mode='constant', cval=9)
_sl = np.hypot(*np.gradient(YS, FS)); OCC = np.zeros((1960, 1600), bool); _oi = lambda x, z: (np.clip(((np.asarray(z) + 1760) / 2).astype(int), 0, 1959), np.clip(((np.asarray(x) + 1600) / 2).astype(int), 0, 1599)); _tf2 = Affine(2, 0, -1600, 0, 2, -1760)
OCC |= rasterize([(REG.buffer(9), 1), *[(cap_(g, wd / 2 + (3.4 if big else 1.0)), 1) for g, wd, big, *_ in LINES], *[(b['poly'].buffer(3), 1) for b in TOP]], OCC.shape, transform=_tf2, all_touched=True).astype(bool)
LOTS = []
def lot(x, z, w, d, a, fl, st, free=False):
    if not (-1570 < x < 1570 and -1730 < z < 2170): return False
    c, s = math.cos(a), math.sin(a); u, v = np.meshgrid(np.linspace(-.5, .5, max(3, int(w / 1.7))) * w, np.linspace(-.5, .5, max(3, int(d / 1.7))) * d); px, pz = x + c * u - s * v, z + s * u + c * v; i = _oi(px, pz)
    if OCC[i].any() or (not free and (ndv(px, pz).mean() > .30 or _fs(_sl, x, z) > .30)): return False
    OCC[i] = True; y = _fs(YF, px, pz); y0 = float(y.min()) - .5; LOTS.append((x, y0, z, w, d, fl * 3.0 + .9 + float(y.max()) - y0, a, st)); return True
for e in osm():  # 지도에 있는 집
    t = e.get('tags', {})
    if e['type'] != 'way' or 'building' not in t or 'p' not in e or len(e['p']) < 4: continue
    q = Polygon(e['p']).buffer(0)
    if q.is_empty or REG.buffer(4).intersects(q): continue
    r = np.array(q.minimum_rotated_rectangle.exterior.coords)[:4]; u, v = r[1] - r[0], r[2] - r[1]; c_ = r.mean(0); k_ = math.sqrt(q.area / max(1, np.hypot(*u) * np.hypot(*v)))
    try: fl = float(t.get('building:levels', 0)) or (4 if q.area < 500 else 3)
    except ValueError: fl = 4
    lot(*c_, np.hypot(*u) * k_, np.hypot(*v) * k_, math.atan2(u[1], u[0]), fl, RO.integers(4) if q.area < 500 else 2, True)
for g, wd, big, *_ in sorted(LINES, key=lambda q: -q[1]):  # 길을 따라 늘어선 다세대주택과 큰길가 상가
    s = RO.uniform(4, 9)
    while s < g.length - 3:
        w, d = (RO.uniform(12, 20), RO.uniform(12, 17)) if big else (RO.uniform(9.5, 14.5), RO.uniform(9.5, 13)); a, b = g.interpolate(s), g.interpolate(min(g.length, s + .5)); t = np.array([b.x - a.x, b.y - a.y]); t /= np.hypot(*t) + 1e-9
        for sg in (-1, 1): o = (wd / 2 + (4.4 if big else 2.0) + d / 2) * sg; lot(a.x - t[1] * o, a.y + t[0] * o, w, d, math.atan2(t[1], t[0]), RO.integers(4, 9) if big else RO.integers(3, 6), RO.integers(4))
        s += w + RO.uniform(1.6, 3.4)
for bz in np.arange(-1720, 2160, 150.):  # 나머지 동네는 구역마다 방향이 다른 필지로 채운다
    for bx in np.arange(-1560, 1560, 150.):
        a = RO.uniform(-.5, .5); c, s = math.cos(a), math.sin(a)
        for r_, v in enumerate(np.cumsum(np.tile([13.5, 18.5], 6)) - 100):
            u = -98.
            while u < 98:
                w = RO.uniform(9.5, 15); x, z = bx + 75 + c * (u + w / 2) - s * v, bz + 75 + s * (u + w / 2) + c * v
                if abs(x - bx - 75) < 76 and abs(z - bz - 75) < 76: lot(x, z, w, RO.uniform(9.5, 11.8), a, RO.integers(3, 6), RO.integers(4))
                u += w + RO.uniform(1.4, 3.0)
LOTS = np.array(LOTS); _ld = np.maximum.reduce([X0 - LOTS[:, 0], LOTS[:, 0] - X1, Z0 - LOTS[:, 2], LOTS[:, 2] - Z1]); LOTS = LOTS[np.argsort(_ld)[:4600]]; np.save(W + 'out/town.npy', LOTS); print('동네 집', len(_ld), '→', len(LOTS), '거리', _ld.min().round(), np.sort(_ld)[:4600].max().round())
# 가장자리 숲을 더 촘촘히, 큰길에는 가로수
x, z = RO.uniform(X0 - 300, X1 + 300, 60000), RO.uniform(Z0 - 300, Z1 + 300, 60000); _nr = np.maximum.reduce([X0 - x, x - X1, Z0 - z, z - Z1]); k = (_nr > 1) & (RO.random(len(x)) > (_nr / 300) ** .7) & (ndv(x, z) > .5) & ~OCC[_oi(x, z)]; x, z = x[k], z[k]; k = cKDTree(FT[:, [0, 2]]).query(np.c_[x, z])[0] > 3.2; x, z = x[k][:10500], z[k][:10500]; wv = winter(x, z); pn = clus(x, z, RO.random(len(x)), 90, 5.) < np.clip((wv - .30) / .25, .08, .92)
FT = np.concatenate([FT, np.c_[x, _fs(YF, x, z) - .3, z, RO.uniform(8.5, 13, len(x)), np.where(pn, 2, np.where(clus(x, z, RO.random(len(x)), 70, 31.) < .55, 0, 3))]]); st19 = []
for g, wd, big, *_ in LINES:
    if big: st19 += [(p.x - (q.y - p.y) / .5 * o, p.y + (q.x - p.x) / .5 * o) for s in np.arange(5, min(g.length, 330) - 1, 9) for p, q in [(g.interpolate(s), g.interpolate(s + .5))] for o in (-wd / 2 - .8, wd / 2 + .8)]
st19 = np.array([q for q in st19 if So.contains(Point(q))] or np.zeros((0, 2))); FT = FT[~OCC[_oi(FT[:, 0], FT[:, 2])]]
if len(st19): FT = np.concatenate([FT, np.c_[st19[:, 0], yr(st19) - .05, st19[:, 1], RO.uniform(7.5, 9.5, len(st19)), np.zeros(len(st19))]])
log('경계 밖 가로수', len(st19), '먼 나무', len(FT))
