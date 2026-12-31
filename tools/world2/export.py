"""raw npz → pack.mjs가 읽는 단순 이진. 건물 자리와 임시 건물도 여기서 만든다."""
from common import *
import pickle, shapely, mapbox_earcut as earcut
from shapely.geometry import Polygon, Point, LineString
from scipy.ndimage import map_coordinates
R = W + 'out/'; G = np.load(W + 'ground.npz')['G']; GS = 1.25; net = pickle.load(open(W + 'net.pkl', 'rb')); LD = pickle.load(open(W + 'layers.pkl', 'rb')); code = pickle.load(open(W + 'code.pkl', 'rb'))
gf = lambda x, z: map_coordinates(G, [(np.atleast_1d(z) - Z0) / GS, (np.atleast_1d(x) - X0) / GS], order=1, mode='nearest')
import struct
LOD = {}
def piers(m, P, C):
    """먼 모형의 유리 띠: 색 자리에 벽 색을, 투명도 자리에 벽기둥이 차지하는 비율을 적는다(앱이 창 간격대로 나눠 그린다)."""
    import nav
    ga = lambda t, c: ((c[:, 0] * 1.28 <= c[:, 2]) & (c.mean(1) < .35) & (abs(np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0])[:, 1]) < .3 * np.linalg.norm(np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0]), axis=1))); area = lambda t: np.linalg.norm(np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0]), axis=1) / 2
    lin = lambda c: c.astype(float) / 255 if c.dtype == np.uint8 else c.astype(float) / 65535 if c.dtype == np.uint16 else c.astype(float); t = P.reshape(-1, 3, 3); c = lin(C).reshape(len(t), 3, -1)[:, 0, :3]; g = ga(t, c); out = np.zeros((len(C), 4), 'u1'); out[:, :3] = np.round(lin(C)[:, :3] * 255); out[:, 3] = 255
    if not g.any(): return out
    T2, C2 = nav.triangles(OUT + 'buildings/' + m['file'], True); g2 = ga(T2, C2); a1, a2 = area(t)[g].sum(), area(T2)[g2].sum() / 2; nm = np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0]); side = ~g & (abs(nm[:, 1]) < .3 * np.linalg.norm(nm, axis=1)); r = np.clip(1 - a2 / max(a1, 1), 0, .6)
    if not side.any() or r < .1: return out
    A = area(t)[side]; cs = c[side]; k = np.unique(np.round(cs, 2), axis=0, return_inverse=True)[1].ravel(); w = cs[k == np.bincount(k, A).argmax()][0]; i = np.repeat(g, 3); out[i, :3] = np.round(w * 255); out[i, 3] = int(round(r * 200)) + 1; PIER.append((m['name'][:12], round(float(r), 2))); return out
PIER = []
def model(m, y):
    """원거리 GLB를 읽어 12바이트 정점(위치 u16×3, 여분, 색)으로 바꾼다."""
    b = open(OUT + 'buildings/lod/' + m['file'], 'rb').read(); n = struct.unpack('<I', b[12:16])[0]; j = json.loads(b[20:20 + n]); B = b[28 + n:]; Ps, Cs = [], []
    def acc(i): a = j['accessors'][i]; v = j['bufferViews'][a['bufferView']]; k = {'SCALAR': 1, 'VEC3': 3, 'VEC4': 4}[a['type']]; d = np.dtype({5121: 'u1', 5122: '<i2', 5123: '<u2', 5125: '<u4', 5126: '<f4'}[a['componentType']]); st = v.get('byteStride', d.itemsize * k); o = v.get('byteOffset', 0) + a.get('byteOffset', 0); return np.lib.stride_tricks.as_strided(np.frombuffer(B, d, offset=o, count=st * (a['count'] - 1) // d.itemsize + k), (a['count'], k), (st, d.itemsize))
    for nd in j['nodes']:
        if 'mesh' not in nd: continue
        assert 'matrix' not in nd and set(nd.get('extensions', ())) <= {'EXT_mesh_gpu_instancing'}; sc = np.array(nd.get('scale', [1, 1, 1])); tr = np.array(nd.get('translation', [0, 0, 0]))
        for p in j['meshes'][nd['mesh']]['primitives']:
            I = acc(p['indices']).ravel(); q = acc(p['attributes']['POSITION'])[I]; c_ = acc(p['attributes']['COLOR_0'])[I]
            if 'extensions' not in nd: Ps.append(q * sc + tr); Cs.append(c_); continue
            at_ = nd['extensions']['EXT_mesh_gpu_instancing']['attributes']  # 되풀이되는 부재는 자리마다 펼친다
            for t_, r_, s_ in zip(*(acc(at_[k]).astype(float) for k in ('TRANSLATION', 'ROTATION', 'SCALE'))): v = q * s_; u_ = r_[:3]; w_ = 2 * np.cross(u_, v); Ps.append((v + r_[3] * w_ + np.cross(u_, w_) + t_) * sc + tr); Cs.append(c_)
    P, C = np.concatenate(Ps), np.concatenate(Cs); LOD[m['id']] = (P, C); C = piers(m, P, C); o = np.floor(P.min(0)); s = .005 if (P - o).max() < 320 else .01; a = np.zeros((len(P), 6), '<u2'); a[:, :3] = np.round((P - o) / s); q = a.view('u1').reshape(-1, 12); q[:, 8:12] = C; at = blob.tell(); blob.write(q.tobytes())
    return dict(id=m['id'], file=m['file'], name=m['name'], x=m['origin']['x'], y=round(y, 2), z=m['origin']['z'], o=o.tolist(), s=s, n=len(P), at=at, min=P.min(0).round(1).tolist(), max=P.max(0).round(1).tolist())
WIDTH = {}; exec(open(os.path.dirname(os.path.abspath(__file__)) + '/observed.py').read()); head = dict(models=[], code=code, region=[X0, X1, Z0, Z1], tiles=[], paint=[], temp=[], buildings=[]); blob = open(R + 'raw.bin', 'wb'); 
WET = [code[k] for k in ('water', 'stream', 'fall') if k in code]  # 그늘 값은 물가에서만 쓴다. 나머지는 앱이 켤 때 굽는다
def put(P, C, N, A, k, lst, scale):
    cut = np.flatnonzero(np.diff(k)) + 1
    for s, e in zip(np.r_[0, cut], np.r_[cut, len(k)]):
        p = P[s:e]; o = p.min(0) - 1; o = np.floor(o); a = np.zeros((e - s, 6), '<u2'); q = np.round((p - o) / scale); assert q.max() < 65536, q.max(); a[:, :3] = q; a[:, 3] = C[s:e]; b = a.view('u1').reshape(e - s, 12); b[:, 8:11] = np.clip(np.round(N[s:e] * 127 / 6) * 6, -126, 126).astype('i1').view('u1'); b[:, 11] = np.round(np.where(np.isin(C[s:e], WET), A[s:e], 1) * 255)
        off = blob.tell(); blob.write(b.tobytes()); lst.append(dict(o=o.tolist(), s=scale, n=int(e - s), at=off, min=p.min(0).round(1).tolist(), max=p.max(0).round(1).tolist()))
for f, l, s in (('ground', 'tiles', .005), ('paint', 'paint', .005)): d = np.load(R + f + '.npz'); put(d['P'], d['C'], d['N'], d['A'], d['k'], head[l], s)
_z = np.load(R + 'beams.npz'); B_, A_ = _z['B'], _z['A']; k_ = np.floor((B_[:, 2] - Z0) / 280).astype(int) * 1000 + np.floor((B_[:, 0] - X0) / 280).astype(int); o_ = np.lexsort((np.arange(len(B_)), B_[:, 8], k_)); B_, A_, k_ = B_[o_], A_[o_], k_[o_]; cut_ = np.flatnonzero(np.diff(k_)) + 1; head['beams'] = []
for s, e in zip(np.r_[0, cut_], np.r_[cut_, len(k_)]):  # 막대: 시작점 u16×3, 뻗은 길이 i16×3 (5mm), 굵기 제곱근, 재질, 위 방향 2비트+그늘 6비트
    q = B_[s:e]; o = np.floor(np.minimum(q[:, :3], q[:, 3:6]).min(0)) - 1; b = np.zeros((e - s, 16), 'u1'); b[:, :6] = np.round((q[:, :3] - o) / .005).astype('<u2').view('u1').reshape(-1, 6); b[:, 6:12] = np.round((q[:, 3:6] - q[:, :3]) / .005).astype('<i2').view('u1').reshape(-1, 6); b[:, 12:14] = np.clip(np.round(np.sqrt(q[:, 6:8] / 4) * 255), 1, 255); b[:, 14] = q[:, 8]; b[:, 15] = q[:, 9] * 64 + np.round(A_[s:e] * 63); at = blob.tell(); blob.write(b.tobytes())
    head['beams'].append(dict(o=o.tolist(), n=int(e - s), at=at, min=np.minimum(q[:, :3], q[:, 3:6]).min(0).round(1).tolist(), max=np.maximum(q[:, :3], q[:, 3:6]).max(0).round(1).tolist()))
# 건물 자리: manifest가 있으면 그 출입구, 없으면 지도 출입구나 길에 가까운 변
ent = {}; c, f, _ = campus()
for x, z, main, i in c['features']['entrance']: ent.setdefault(str(i), []).append((-main, *f((x, z))))
man = OUT + 'buildings/manifest.json'; nid = lambda i: i.replace('way-', '').replace('relation-', 'r'); man = {nid(m['id']): m for m in json.load(open(man))} if os.path.exists(man) else {}
cor = shapely.unary_union([LD['layers'][k] for k in ('road', 'side', 'ped', 'foot', 'paved', 'lot')]); PT, CT_, NT, AT, KT = [], [], [], [], []; nskirt = ndoor = 0
from shapely.ops import nearest_points
for n, b in enumerate(net['buildings']):
    p = b['poly']; 
    if not isinstance(p, Polygon): p = max(p.geoms, key=lambda q: q.area)
    cen = p.centroid
    if b['id'] in man: m = man[b['id']]; e = (m['origin']['x'] + m['entrance']['x'], m['origin']['z'] + m['entrance']['z'])
    elif b['id'] in ent: e = sorted(ent[b['id']])[0][1:]
    else: q = nearest_points(p.exterior, cor)[0]; e = (q.x, q.y)
    ring = np.array(p.exterior.coords)[:-1]; q = p.exterior.interpolate(p.exterior.project(Point(e))); d = np.array([q.x - cen.x, q.y - cen.y]); out = p.buffer(1.6).exterior; o = out.interpolate(out.project(q)); y = float(gf(o.x, o.y)[0])
    if b['id'] in LEVEL: y = LEVEL[b['id']][0]
    y = net['floory'].get(b['id'], y)  # 문 앞 참과 같은 바닥 높이
    per = p.buffer(1.4).exterior; gy = gf(*np.array([per.interpolate(s).coords[0] for s in np.arange(0, per.length, 2)]).T)
    head['buildings'].append(dict(id=b['id'], name=b['name'], number=b['number'], parent=b['parent'], h=round(b['h'], 1), y=round(y, 2), c=[round(cen.x, 2), round(cen.y, 2)], e=[round(e[0], 2), round(e[1], 2)], g=[round(float(gy.min()), 1), round(float(gy.max()), 1)], ring=[[round(float(a), 2), round(float(q), 2)] for a, q in ring], file=man[b['id']]['file'] if b['id'] in man else None))
    if b['id'] not in man: continue
    m = man.pop(b['id']); t = model(m, y); head['models'].append(t); foot = y + t['min'][1]
    # 땅이 창을 자르는 칸: 창 아래쪽을 콘크리트 벽으로 막아 층단을 짓고, 남는 창만 드러낸다(추정)
    LP, LC = LOD[m['id']]; q3 = LP.reshape(-1, 3, 3); c3 = LC.reshape(len(q3), 3, -1)[:, 0, :3] / 255.; fn = np.cross(q3[:, 1] - q3[:, 0], q3[:, 2] - q3[:, 0]); fn /= np.linalg.norm(fn, axis=1)[:, None] + 1e-9; gl = (c3[:, 0] * 1.28 <= c3[:, 2]) & (c3.mean(1) < .34) & (abs(fn[:, 1]) < .3); q3, fn = q3[gl], fn[gl]; wx = q3[:, :, [0, 2]] + [m['origin']['x'], m['origin']['z']]; dr = [Point(e)] + [Point(b['poly'].exterior.interpolate(b['poly'].exterior.project(d_)) if hasattr(b['poly'], 'exterior') else d_) for d_ in [Point(m['origin']['x'] + d_['x'], m['origin']['z'] + d_['z']) for d_ in m.get('doors') or []]] + ([Point(ENTRY[b['number']][0])] if b['number'] in ENTRY else [])
    for ring_ in ([] if not len(q3) else [shapely.geometry.polygon.orient(p, 1)]):
        a = np.array(ring_.exterior.coords)
        for u, v in zip(a, a[1:]):
            l = np.hypot(*(v - u))
            if l < 2: continue
            un = (v - u) / l; nn_ = np.array([un[1], -un[0]]); k = abs(fn[:, 0] * nn_[0] + fn[:, 2] * nn_[1]) > .9; al = (wx - u) @ un; di = (wx - u) @ nn_; k &= (di.mean(1) > -3.2) & (di.mean(1) < 1.3); al, di, yy = al[k], di[k], q3[k][:, :, 1] + y; nb = max(1, round(l / 3.6))
            if not k.any(): continue
            for i in range(nb):
                s0, s1 = l * i / nb, l * (i + 1) / nb; sm_ = (s0 + s1) / 2; near = (al.min(1) < s1 - .3) & (al.max(1) > s0 + .3)
                if not near.any() or any(LineString([u + un * s0, u + un * s1]).distance(d_) < (4.0 if b['number'] == '28' else 2.7) for d_ in dr) or any(i_ == b['id'] and shapely.LineString(l_).distance(shapely.LineString([u + un * s0, u + un * s1])) < w_ / 2 + .9 for _, i_, l_, w_, _ in LD['passages']): continue
                gs = gf(*np.array([u + un * t_ + nn_ * .9 for t_ in np.linspace(s0, s1, 4)]).T); g0, g1 = float(gs.min()), float(gs.max()); iv = []
                for a0_, a1_ in sorted(zip(yy[near].min(1), yy[near].max(1))):
                    if iv and a0_ < iv[-1][1] + .06: iv[-1][1] = max(iv[-1][1], a1_)
                    else: iv.append([a0_, a1_])
                cutw = [w_ for w_ in iv if w_[0] < g1 + .03 and w_[1] > g0 + .03]
                if not cutw: continue
                y1 = cutw[-1][1]; top = g1 + .4 if y1 - g1 > 1.35 else y1 + .12; of = min(1.0, max(0., float(di[near].max())) + .3) if di[near].max() > -.5 else float(di[near].max()) + .3; A, B = u + un * s0 + nn_ * of, u + un * s1 + nn_ * of; A0, B0 = A - nn_ * .5, B - nn_ * .5
                if any(LineString([d_ - np.array([-dn[1], dn[0]]) * 2.1, d_ + np.array([-dn[1], dn[0]]) * 2.1]).buffer(.2).union(LineString([d_, d_ + dn * 3.4]).buffer(1.9, cap_style='flat')).intersects(LineString([A, B])) for d_, dn, _ in net['doors'].get(b['id'], [])): ndoor += 1; continue  # 문짝과 그 앞은 비운다
                lo_ = g0 - .6; nskirt += 1
                for q_, n3 in (((A, B, lo_, top), (nn_[0], 0, nn_[1])), ((A0, A, lo_, top), (-un[0], 0, -un[1])), ((B, B0, lo_, top), (un[0], 0, un[1]))): f, g_, l0, t0 = q_; PT += [(f[0], l0, f[1]), (g_[0], l0, g_[1]), (g_[0], t0, g_[1]), (f[0], l0, f[1]), (g_[0], t0, g_[1]), (f[0], t0, f[1])]; NT += [n3] * 6; CT_ += [code['deck']] * 6; AT += [.9] * 6; KT += [n] * 6
                PT += [(A0[0], top, A0[1]), (A[0], top, A[1]), (B[0], top, B[1]), (A0[0], top, A0[1]), (B[0], top, B[1]), (B0[0], top, B0[1])]; NT += [(0, 1, 0)] * 6; CT_ += [code['deck']] * 6; AT += [1.] * 6; KT += [n] * 6
    if b['number'] == '220' and gy.min() < y - 2.3:  # 220동만 아래층 창을 낸다(추정). 사진이 없는 다른 기단은 빈 벽으로 둔다
        a = np.array(shapely.geometry.polygon.orient(p, 1).exterior.coords)
        for u, v in zip(a, a[1:]):
            l = np.hypot(*(v - u))
            if l < 4: continue
            q_ = ((v - u)[1] / l, 0, -(v - u)[0] / l); un, nm_ = (v - u) / l, np.array([q_[0], q_[2]])
            for s_ in np.arange(2.0, l - 1.9, 3.4):
                c_ = u + un * s_; o_ = c_ + nm_ * 1.3; g_ = float(gf(o_[0], o_[1])[0])
                for y1 in np.arange(y - .55, g_ + 1.75, -3.5):
                    for hw_, t_, b_, off_, cc in ((1.05, y1 + .08, y1 - 1.38, .16, 'deck'), (.95, y1, y1 - 1.3, .19, 'glass')): A, B = c_ - un * hw_ + nm_ * off_, c_ + un * hw_ + nm_ * off_; a_, b2, c2, d2 = (A[0], b_, A[1]), (B[0], b_, B[1]), (B[0], t_, B[1]), (A[0], t_, A[1]); PT += [a_, b2, c2, a_, c2, d2]; NT += [q_] * 6; CT_ += [code[cc]] * 6; AT += [.95] * 6; KT += [n] * 6
    if gy.min() - foot > .5: continue
    # 비탈이 모형 바닥보다 깊으면 콘크리트 기단을 덧댄다(추정)
    lo, hi = float(gy.min()) - 1.5, foot + 1.0; r = shapely.geometry.polygon.orient(p.buffer(.06, join_style='mitre'), 1); a = np.array(r.exterior.coords); head.setdefault('plinth', {})[m['id']] = lo
    for u, v in zip(a, a[1:]):
        l = np.hypot(*(v - u))
        if l <= .02: continue
        q_ = ((v - u)[1] / l, 0, -(v - u)[0] / l); A, B, C_, D = (u[0], lo, u[1]), (v[0], lo, v[1]), (v[0], hi, v[1]), (u[0], hi, u[1]); PT += [A, B, C_, A, C_, D]; NT += [q_] * 6; CT_ += [code['retain']] * 6; AT += [.85] * 6; KT += [n] * 6
def orient(P, N):  # 감는 방향을 법선에 맞춘다
    P = P.reshape(-1, 3, 3); N = N.reshape(-1, 3, 3); bad = (np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0]) * N[:, 0]).sum(1) < 0; P[bad] = P[bad][:, [0, 2, 1]]; return P.reshape(-1, 3), N.reshape(-1, 3)
# 건물 밑 바닥: 땅 메시는 건물 자리가 뚫려 있어 필로티나 다리 밑으로 하늘이 비친다. 둘레 땅 높이를 이은 바닥으로 막는다
MS = np.load(W + 'mesh.npz'); MV, MT = MS['V'], MS['tri']; E = np.sort(np.concatenate([MT[:, [0, 1]], MT[:, [1, 2]], MT[:, [2, 0]]]), 1); E, cn = np.unique(E, axis=0, return_counts=True); E = E[cn == 1]
VT = shapely.STRtree(shapely.points(MV[:, :2])); on = np.unique(E); isb = np.zeros(len(MV), bool); isb[on] = 1; nf = 0; fl = {}
HB = [(b_['poly'], h_['y']) for b_, h_ in zip([b for b in net['buildings']], head['buildings'])]; HT = shapely.STRtree([q for q, _ in HB]); print('window skirts', nskirt, '문 앞이라 뺀 칸', ndoor)
NOFLOOR = next(b_['poly'] for b_ in net['buildings'] if b_['number'] == '149').representative_point()  # 관람석 밑은 모형이 막는다
cell = lambda p: 1000 + int((p.centroid.x + 1000) // 200) * 100 + int((p.centroid.y + 1600) // 200)
_bo = shapely.unary_union([b['poly'] for b in net['buildings']]).boundary; shapely.prepare(_bo); napr = 0
def _in(a):  # 건물 둘레선에서 살짝 안쪽 점
    q = _bo.interpolate(_bo.project(Point(a))); d = math.dist(a, (q.x, q.y)); return None if d > .75 or d < .05 else (q.x + (q.x - a[0]) / d * .3, q.y + (q.y - a[1]) / d * .3)
import nav
_mj = json.load(open(OUT + 'buildings/manifest.json')); _k = lambda s: s.replace('way-', '').replace('relation-', 'r'); DFILE = {_k(m['id']): m['file'] for m in _mj}; DORG = {_k(m['id']): np.array([m['origin']['x'], m['origin']['z']]) for m in _mj}; DTRI = {}; land = []
for n, p in enumerate(sorted(getattr(LD['solid'], 'geoms', [LD['solid']]), key=cell)):
    hv = {}; hm = {}; rings = []
    for r in [p.exterior] + list(p.interiors):
        i = VT.query(r, 'dwithin', .01); i = i[isb[i]]
        if len(i) < 3: continue
        d_ = shapely.line_locate_point(r, shapely.points(MV[i, :2])); o_ = np.argsort(d_); pts = []
        for q in i[o_]:
            k_ = (round(float(MV[q, 0]), 2), round(float(MV[q, 1]), 2)); hv[k_] = min(hv.get(k_, 1e9), float(MV[q, 2])); hm[k_] = max(hm.get(k_, -1e9), float(MV[q, 2]))
            if k_ not in pts[-3:] and k_ != (pts[0] if pts else 0): pts.append(k_)
        rings.append(pts)
    if not rings or len(rings[0]) < 3: print('no floor', round(p.area), p.centroid.coords[0], p.bounds); continue
    if p.contains(NOFLOOR): continue
    fy_ = [y_ for q_, y_ in FLOOR if p.distance(Point(q_)) < .5]
    for k_ in hv:  # 바닥은 건물 바닥보다 높이 올라가지 않는다. 비탈 쪽은 흙막이벽으로 막는다
        hv[k_] = min(hv[k_], (fy_[0] if fy_ else HB[HT.nearest(Point(k_))][1]) - .02)
    for pts in rings:
        for A, B in zip(pts, pts[1:] + pts[:1]):
            if max(hm[A] - hv[A], hm[B] - hv[B]) < .004: continue  # 몇 cm 틈도 하늘이 비친다
            ia, ib = (_in(k_) for k_ in (A, B))
            if ia and ib and max(hm[A] - hv[A], hm[B] - hv[B]) < 1.0:  # 벽 밑의 얕은 도랑은 바깥 땅 높이의 콘크리트 띠로 덮는다
                q4 = [(A[0], hm[A], A[1]), (B[0], hm[B], B[1]), (ib[0], hm[B], ib[1]), (ia[0], hm[A], ia[1])]; cr = (B[0] - A[0]) * (ib[1] - A[1]) - (B[1] - A[1]) * (ib[0] - A[0]); PT += [q4[i] for i in ((0, 2, 1, 0, 3, 2) if cr > 0 else (0, 1, 2, 0, 2, 3))]; NT += [(0, 1, 0)] * 6; CT_ += [code['deck']] * 6; AT += [.8] * 6; KT += [cell(p)] * 6; napr += 1; continue
            l = math.dist(A, B) + 1e-9; n3 = ((B[1] - A[1]) / l, 0, -(B[0] - A[0]) / l); PT += [(A[0], hv[A] - .05, A[1]), (B[0], hv[B] - .05, B[1]), (B[0], hm[B], B[1]), (A[0], hv[A] - .05, A[1]), (B[0], hm[B], B[1]), (A[0], hm[A], A[1])]; NT += [n3] * 6; CT_ += [code['retain']] * 6; AT += [.7] * 6; KT += [cell(p)] * 6
    q = Polygon(rings[0], [r for r in rings[1:] if len(r) > 2]); q = q if q.is_valid else shapely.make_valid(q); hk = np.array(list(hv)); hz = np.array(list(hv.values()))
    for t in shapely.constrained_delaunay_triangles(q).geoms:
        v = [(x, float(hz[np.hypot(*(hk - (x, z)).T).argmin()]) - .01, z) for x, z in t.exterior.coords[:3]]; m_ = np.cross(np.subtract(v[1], v[0]), np.subtract(v[2], v[0])); m_ = m_ * (1 if m_[1] > 0 else -1) / (np.linalg.norm(m_) + 1e-12); hill = m_[1] < .955 and t.area > .15 and np.ptp([q_[1] for q_ in v]) > .5; PT += v; NT += [tuple(m_) if hill else (0, 1, 0)] * 3; CT_ += [code['grass' if hill else 'deck']] * 3; AT += [.6] * 3; KT += [cell(p)] * 3; nf += 1
    fl[n] = q.area / p.area
    for bi, D_ in net['doors'].items():  # 윤곽 안쪽으로 들어간 문: 밑바닥이 문턱보다 낮으면 콘크리트 참을 놓는다
        if bi not in net['floory']: continue
        for d_, dn, ds in D_:
            if not p.contains(Point(d_ + dn * 1.0)): continue
            ys = net['floory'][bi] + ds - .02; y0_ = float(hz[np.hypot(*(hk - (d_ + dn)).T).argmin()]); dt = np.array([-dn[1], dn[0]])
            if not .05 < ys - y0_ < .75: continue
            if bi not in DTRI: q3_ = nav.triangles(OUT + 'buildings/' + DFILE[bi]); DTRI[bi] = q3_.mean(1), q3_
            c3_, q3_ = DTRI[bi]; w3 = q3_[:, :, [0, 2]].mean(1) + DORG[bi] - d_; in_ = (w3 @ dn > .3) & (w3 @ dn < 1.9) & (abs(w3 @ dt) < 1.4); yy = c3_[in_, 1] - ds
            if ((yy > -.75) & (yy < -.04)).any(): continue  # 모형에 계단이 있다
            C4 = [d_ + dt * u + dn * v for u, v in ((-1.6, .04), (1.6, .04), (1.6, 2.0), (-1.6, 2.0))]; q4 = [(c_[0], ys, c_[1]) for c_ in C4]; tr_ = [(q4[0], q4[2], q4[1]), (q4[0], q4[3], q4[2])]; land.append((bi, round(ys - y0_, 2)))
            for t3 in tr_: PT += t3; NT += [(0, 1, 0)] * 3; CT_ += [code['deck']] * 3; AT += [.8] * 3; KT += [cell(p)] * 3
            for a4, b4, m4 in ((1, 2, dt), (2, 3, dn), (3, 0, -dt)):
                A4, B4 = q4[a4], q4[b4]; lo4 = lambda c_: (c_[0], y0_ - .3, c_[2]); PT += [lo4(A4), B4, A4, lo4(A4), lo4(B4), B4]; NT += [(m4[0], 0, m4[1])] * 6; CT_ += [code['deck']] * 6; AT += [.75] * 6; KT += [cell(p)] * 6
    if abs(fl[n] - 1) > .02: print('floor area', round(fl[n], 3), round(p.area), p.centroid.coords[0], len(rings[0]), len(p.exterior.coords))
# 도려낸 통로: 모형 벽을 뚫은 자리에 옆벽과 천장, 문틀을 세운다. 앱은 cuts 상자 안의 모형 면을 그리지 않는다
print('안쪽 문 참', land); head['cuts'] = []; CUTL = []
for wid, bid, l_, w_, t_ in LD['passages']:
    if wid not in CUT: continue
    mid_, cw, ch = CUT[wid]; L_ = shapely.LineString(l_); a_, b_ = (np.array(L_.interpolate(v).coords[0]) for v in (0, L_.length)); d_ = (b_ - a_) / np.hypot(*(b_ - a_)); a_, b_ = a_ - d_ * .55, b_ + d_ * .55; n_ = np.array([-d_[1], d_[0]]) * cw / 2; ya, yb_ = float(gf(*(a_ - d_ * .3))[0]), float(gf(*(b_ + d_ * .3))[0]); hc = max(ya, yb_) + ch
    head['cuts'].append(dict(id=mid_, a=a_.round(3).tolist(), b=b_.round(3).tolist(), w=cw / 2 + .04, y=[round(min(ya, yb_) - .6, 2), round(hc, 2)])); CUTL.append((a_, b_, d_, n_, ya, yb_, hc, wid))
    def q4_(p, n, c): i_ = [0, 1, 2, 0, 2, 3]; PT.extend(tuple(p[i]) for i in i_); NT.extend([n] * 6); CT_.extend([code[c]] * 6); AT.extend([.72] * 6); KT.extend([cell(L_)] * 6)
    for s_ in (-1, 1): p_, q_ = a_ + n_ * s_, b_ + n_ * s_; q4_([(p_[0], ya - .4, p_[1]), (q_[0], yb_ - .4, q_[1]), (q_[0], hc, q_[1]), (p_[0], hc, p_[1])], tuple(np.array([-n_[0], 0, -n_[1]]) * s_ / (cw / 2)), 'greystone')
    q4_([(a_ + n_)[[0]].tolist() + [hc] + (a_ + n_)[[1]].tolist(), (b_ + n_)[[0]].tolist() + [hc] + (b_ + n_)[[1]].tolist(), (b_ - n_)[[0]].tolist() + [hc] + (b_ - n_)[[1]].tolist(), (a_ - n_)[[0]].tolist() + [hc] + (a_ - n_)[[1]].tolist()], (0, -1, 0), 'canopy')
    for p_, o_ in ((a_, -d_), (b_, d_)):  # 문틀
        for lo, hi, y0_, y1_ in ((-1, -.86, 0, 1), (.86, 1, 0, 1), (-1, 1, .93, 1)):
            f_ = p_ + o_ * .06; u0, u1 = f_ + n_ * lo * 1.06, f_ + n_ * hi * 1.06; yb0 = min(ya, yb_) - .3; h0, h1 = yb0 + (hc - yb0) * y0_, hc + .12; q4_([(u0[0], h0, u0[1]), (u1[0], h0, u1[1]), (u1[0], h1, u1[1]), (u0[0], h1, u0[1])], (o_[0], 0, o_[1]), 'metal')
_i, _a, _b, _h = RAILCUT; _i = next(t['id'] for t in head['models'] if t['id'].endswith(_i)); head['cuts'].append(dict(id=_i, a=[round(v, 2) for v in _a], b=[round(v, 2) for v in _b], w=.95, y=[_h + .03, _h + 1.4])); _d = np.subtract(_b, _a) / math.dist(_a, _b); CUTL.append((np.array(_a), np.array(_b), _d, np.array([-_d[1], _d[0]]) * 1.6, _h, _h, _h + 1.4, None))
_a, _b = (40.4, 983.77), (42.35, 983.77); head['cuts'].append(dict(id='way-430289534', a=list(_a), b=list(_b), w=.35, y=[174.47, 176.64])); CUTL.append((np.array(_a), np.array(_b), np.array([1., 0.]), np.array([0, .6]), 174.47, 174.47, 176.64, None))  # 300동 데크 밑: 걷는 길을 가로막는 가로벽
_y = next(t['y'] for t in head['models'] if t['id'] == CBRIDGE['id']); head['cuts'].append(dict(id=CBRIDGE['id'], a=list(CBRIDGE['a']), b=list(CBRIDGE['b']), w=CBRIDGE['cut'], y=[round(_y - .4, 2), round(_y + 1.6, 2)])); print('cuts', head['cuts']); print('aprons', napr); print('floors', len(fl), 'tris', nf, 'area ratio min', min(fl.values()))
[man.pop(i, None) for i in OPEN | UNDER | GONE]; print('not placed yet', list(man)); PT = PT or None
for i, m in list(man.items()): y = float(np.median(gf(m['origin']['x'] + np.arange(-8, 9, 4.), np.full(5, m['origin']['z'])))); t = model(m, y); t['ry'] = 180 if i == 'gate' else 0; head['models'].append(t)  # 정문 기둥은 찻길(서쪽) 쪽이다
if PT: P, N = orient(np.array(PT, 'f4'), np.array(NT, 'f4')); q = P[::3]; K_ = 1000 + np.floor((q[:, 0] + 1000) / 200).astype(int) * 100 + np.floor((q[:, 2] + 1600) / 200).astype(int); o_ = np.argsort(K_, kind='stable'); i_ = (o_[:, None] * 3 + [0, 1, 2]).ravel(); P, N, CT_, AT, KT = P[i_], N[i_], np.array(CT_)[i_], np.array(AT)[i_], np.repeat(K_[o_], 3)
if PT: put(P, np.array(CT_), N, np.array(AT), np.array(KT), head['temp'], .005)
F = np.load(R + 'far.npz'); head['far'] = []
for i in (0, 1):
    p = F[f'p{i}'].astype('<f4'); a = np.zeros((len(p), 5), '<f4'); a[:, :3] = p; b = a.view('u1').reshape(len(p), 20); b[:, 12:15] = np.round(F[f'n{i}'] * 127).astype('i1').view('u1'); b[:, 15] = np.round(F[f'veg{i}'] * 255); t = F[f't{i}'].astype('<u4'); o1 = blob.tell(); blob.write(b[:, :16].tobytes()); o2 = blob.tell(); blob.write(t.tobytes()); head['far'].append(dict(n=len(p), at=o1, t=int(t.size), it=o2))
_tw = np.load(R + 'town.npy'); _tw = _tw[np.lexsort((_tw[:, 0], np.floor(_tw[:, 2] / 700), np.floor(_tw[:, 0] / 700)))]; head['town'] = [blob.tell(), len(_tw)]; blob.write(np.concatenate([_tw[:, :6] * 10, _tw[:, 6:7] * 1000, _tw[:, 7:]], 1).round().astype('<i2').T.tobytes())  # 경계 밖 집: 자리, 폭·깊이·높이, 방향, 색
# 걷기 격자
import nav
PIT71 = shapely.union(Polygon(COURT71).buffer(1), Polygon([_k71(-3.5, 4), _k71(14, 4), _k71(14, 11.2), _k71(-3.5, 11.2)]))  # 내려간 마당과 계단은 지형 격자보다 낮다
from shapely.prepared import prep
MC = MS['tcls']; ns = {code[k_] for k_ in ('wall', 'water')}; TT = MV[MT[~np.isin(MC, list(ns))]][:, :, [0, 2, 1]].astype(float); tb = shapely.STRtree(shapely.box(*TT[:, :, 0].min(1)[None], *TT[:, :, 2].min(1)[None], *TT[:, :, 0].max(1)[None], *TT[:, :, 2].max(1)[None]).ravel()); XT = np.concatenate([P if PT else np.zeros((0, 3)), np.load(W + 'navx.npy')]).reshape(-1, 3, 3).astype(float); XT = np.where((np.cross(XT[:, 1] - XT[:, 0], XT[:, 2] - XT[:, 0])[:, 1] < 0)[:, None, None], XT[:, ::-1], XT); xb = shapely.STRtree(shapely.box(XT[:, :, 0].min(1), XT[:, :, 2].min(1), XT[:, :, 0].max(1), XT[:, :, 2].max(1)))
MT3 = []
for t in head['models']:
    q = nav.triangles(OUT + 'buildings/' + t['file'])
    if t.get('ry') == 180: q = q * [-1, 1, -1]
    q = q + [t['x'], t['y'], t['z']]; e_ = q.max(1) - q.min(1); MT3.append(q[(q[:, :, 1].min(1) < t['y'] + 14) & ~((e_[:, 1] > .001) & (e_[:, 1] < .025) & (np.hypot(e_[:, 0], e_[:, 2]) > 2))])  # 외벽 줄눈처럼 얇은 띠는 걸리지 않는다
np.save(W + 'xt.npy', XT); mb_ = shapely.STRtree([shapely.box(q[:, :, 0].min(), q[:, :, 2].min(), q[:, :, 0].max(), q[:, :, 2].max()) for q in MT3]); shapely.prepare(LD['solid']); NAV = {}; FREE = set(); stat = []; RAW = shapely.unary_union([b_['poly'] for b_ in net['buildings'] if b_['id'] not in OPEN]); shapely.prepare(RAW)
for t, q in sorted(zip(head['models'], MT3), key=lambda v: v[0]['id']):
    CS = nav.CS; bx = [q[:, :, 0].min() - 2.5, q[:, :, 2].min() - 2.5, q[:, :, 0].max() + 2.5, q[:, :, 2].max() + 2.5]; x0, z0 = np.floor(bx[0]), np.floor(bx[1]); W_, D_ = int(np.ceil((bx[2] - x0) / CS)), int(np.ceil((bx[3] - z0) / CS)); win = shapely.box(x0, z0, x0 + W_ * CS, z0 + D_ * CS); cx_, cz_ = np.meshgrid(x0 + (np.arange(W_) + .5) * CS, z0 + (np.arange(D_) + .5) * CS, indexing='ij'); gh = gf(cx_.ravel(), cz_.ravel()); gh = np.where(shapely.contains_xy(PIT71, cx_.ravel(), cz_.ravel()), np.minimum(gh, Y71), gh); tm_ = min(head['models'][i_]['y'] for i_ in mb_.query(win)); yb = np.minimum(gh, np.maximum(tm_, gh - 5)).reshape(cx_.shape) - 2; y0, y1 = float(yb.min()), float(yb.max())
    occ = np.zeros((W_, D_), 'u8'); lev = np.zeros((W_, D_, 8), 'f4'); nl = np.zeros((W_, D_), 'i4'); nav.fill(TT[np.sort(tb.query(win))], x0, z0, yb, y0, y1, W_, D_, occ, lev, nl, 2); ng = nl.copy()
    ins = shapely.contains_xy(LD['solid'], cx_, cz_); out_ = ~ins & ~shapely.contains_xy(RAW, cx_, cz_); seed = np.zeros(lev.shape, bool); seed[out_] = np.arange(8)[None] < ng[out_][:, None]
    X_ = XT[np.sort(xb.query(win))]
    if len(X_): nav.fill(X_, x0, z0, yb, y0, y1, W_, D_, occ, lev, nl, 1)
    for i_ in mb_.query(win): nav.fill(MT3[i_], x0, z0, yb, y0, y1, W_, D_, occ, lev, nl, 1)
    for a_, b_, d_, n_, ya, yb_, hc, _ in CUTL:  # 도려낸 자리는 모형이 막지 않는다
        u_ = (cx_ - a_[0]) * d_[0] + (cz_ - a_[1]) * d_[1]; v_ = abs((cx_ - a_[0]) * -d_[1] + (cz_ - a_[1]) * d_[0]); z_ = (u_ > -.3) & (u_ < math.dist(a_, b_) + .3) & (v_ < math.hypot(*n_) - .3); keep = np.zeros_like(occ) if _ else (np.uint64(1) << np.clip(np.floor((ya + .1 - yb) / nav.VH), 0, 62).astype('u8')) - np.uint64(1); occ[z_] &= keep[z_]
    ok, hit = nav.walkable(occ, lev, nl, seed, yb, W_, D_); base_ = np.where(ng > 0, np.where(np.arange(8)[None, None] < ng[:, :, None], lev, -1e9).max(2), np.nan); n0 = len(NAV)
    ix0, iz0 = int(round((x0 - X0) / CS)), int(round((z0 - Z0) / CS)); has = hit.any(2); rim_ = __import__("scipy.ndimage", fromlist=["x"]).binary_dilation(ins & has, np.ones((3, 3))); same = ~ins & ~rim_ & (ng > 0) & (hit.sum(2) == 1) & (np.abs(np.where(hit, lev, 0).sum(2) - base_) < .03); water_ = ~ins & (ng == 0)
    for i, k_ in np.argwhere(same): key_ = (iz0 + int(k_), ix0 + int(i)); FREE.add(key_); NAV.pop(key_, None)
    for i, k_ in np.argwhere((ins & has) | (~ins & ~same & ~water_)):
        key_ = (iz0 + int(k_), ix0 + int(i))
        if key_ in FREE or NAV.get(key_): continue  # 창이 겹치면 한 창에서라도 닿는 쪽을 쓴다
        h = sorted(lev[i, k_][hit[i, k_]]); u = []
        for v in h:
            if u and v - u[-1] < .3: u[-1] = v
            else: u.append(v)
        NAV[key_] = tuple(int(round(float(v) * 100)) for v in u[:3])
    if os.environ.get('LEAK') and t['name'].split('동')[0] in os.environ['LEAK'].split(','):
        deep = shapely.contains_xy(LD['solid'].buffer(-5), cx_, cz_) & has
        if deep.any(): g_ = tuple(int(v) for v in np.argwhere(deep)[len(np.argwhere(deep)) // 2]); r_ = nav.leak(occ, lev, nl, ok, seed, g_)[::-1]; print('LEAK', t['name'], [(round(float(cx_[a, b]), 1), round(float(cz_[a, b]), 1), round(float(lev[a, b, c]), 2)) for a, b, c in r_[:14]], len(r_))
    stat.append((round(float((ins & has).sum() * CS * CS)), t['name']))
for b_ in campus()[0]['buildings']:  # 공사 중인 동: 모형 없이 이름과 자리만 남긴다
    if b_['id'] not in UNDER: continue
    f_ = campus()[1]; q_ = Polygon([f_(p) for p in b_['footprint']]); c_ = q_.centroid; head['buildings'].append(dict(id=b_['id'], name=b_['name'] + ' (공사 중)', number=b_.get('number'), parent=None, h=0, y=round(float(gf(c_.x, c_.y)[0]), 2), c=[round(c_.x, 2), round(c_.y, 2)], e=[round(c_.x, 2), round(c_.y, 2)], g=[0, 0], ring=[], file=None, w=[-140.0, 345.0, -160.0, 360.0]))
for i_, m_ in {nid(m['id']): m for m in json.load(open(OUT + 'buildings/manifest.json'))}.items():
    n_ = next((b['number'] for b in net['buildings'] if b['id'] == i_), None)
    if m_.get('doors') and n_ and n_ not in ENTRY: ENTRY[n_] = ((m_['origin']['x'] + m_['doors'][0]['x'], m_['origin']['z'] + m_['doors'][0]['z']), None)
for h_ in head['buildings']:
    if h_['number'] in ENTRY: h_['e'] = [round(float(v), 2) for v in ENTRY[h_['number']][0]]
print('nav cells', len(NAV), 'levels', np.bincount([len(v) for v in NAV.values()]), 'inside m²', sorted(stat)[::-1][:40])
START = starts(json.load(open(OUT + 'buildings/manifest.json')), net['buildings'])
# 걷기 시작점: 문이 보이고, 찻길이 아니고, 사이에 건물이나 나무가 없는 자리를 고른다
LY = LD['layers']; road_ = LY['road'].buffer(.5); pave_ = shapely.unary_union([LY[c_] for c_ in ('side', 'ped', 'foot', 'paved', 'park', 'lot')]); solid_ = LD['solid'].buffer(.9); shapely.prepare(road_); shapely.prepare(pave_); shapely.prepare(solid_); from scipy.spatial import cKDTree; T = np.load(R + 'trees.npz')['T']; tall = T[~np.isin(T[:, 4], (4, 5))]; tree_ = cKDTree(tall[:, [0, 2]]); rail_ = shapely.STRtree([shapely.LineString(r_) for r_ in pickle.load(open(W + 'rails.pkl', 'rb'))]); car_ = shapely.STRtree([q for q in map(shapely.Polygon, pickle.load(open(W + 'cars.pkl', 'rb'))) if q.area > 5]); stair_ = LY['stair'].buffer(.4); shapely.prepare(stair_)
# 도착 시선: 사람 눈높이의 모형 단면. 기둥·옆벽·난간에 가리지 않고 문이 마주 보이는 자리를 고른다
from shapely.geometry import LineString
MID = {t['id'].replace('way-', '').replace('relation-', 'r'): i for i, t in enumerate(head['models'])}
def cut_(q, y):  # 높이 y에서 삼각형을 자른 선
    q = q[(q[:, :, 1].min(1) < y) & (q[:, :, 1].max(1) > y)]; r = []
    for a, b in ((0, 1), (1, 2), (2, 0)): d = q[:, b, 1] - q[:, a, 1]; f = np.where(abs(d) > 1e-9, (y - q[:, a, 1]) / np.where(abs(d) > 1e-9, d, 1), -1); ok = (f >= 0) & (f <= 1); r.append((ok, q[:, a][:, [0, 2]] + (q[:, b] - q[:, a])[:, [0, 2]] * f[:, None]))
    out = []
    for k in range(len(q)):
        v = [p[k] for ok, p in r if ok[k]]
        if len(v) > 1 and math.dist(v[0], v[1]) > .02: out.append(LineString([v[0], v[1]]))
    return shapely.STRtree(out)
def arrive(b_, e, want):
    i = MID.get(b_['id']); D = [(p, n, net['floory'][b_['id']] + s) for p, n, s in net['doors'].get(b_['id'], [])] if b_['id'] in net['floory'] else []
    D = [(p, n, y) for p, n, y in D if abs(float(gf(*(p + n * 1.5))[0]) - y) < 1.3]
    if i is None or not D: return None
    p, n, y = min(D, key=lambda d: math.dist(d[0], e)); t = np.array([-n[1], n[0]])
    if want and math.dist(p, e) > 6: return None
    near_ = [j for j in mb_.query(Point(*(p + n * 9)).buffer(12)) if j == i or MT3[j][:, :, 1].min() < y + 1.6]; cuts = [cut_(q_, y + v) for q_ in [MT3[j] for j in near_] + [XT[xb.query(Point(*(p + n * 9)).buffer(11))]] for v in (.7, 1.5)]; best = None; gy = float(gf(*(p + n * 1.5))[0])  # 이웃 건물 벽과 울타리도 시선을 막는다
    def hid(a, c): L = LineString([a, c]); return any(len(k.query(L, predicate='intersects')) for k in cuts)
    for R_ in np.arange(6, 19, 1.):
        for a in np.radians(np.arange(-60, 61, 7.5)):
            d = n * np.cos(a) + t * np.sin(a); q = p + d * R_
            if NAV.get((int((q[1] - Z0) / CS), int((q[0] - X0) / CS)), (0,)) == () or shapely.contains_xy(solid_, *q): continue
            aim = [p + n * .35 + t * u for u in (-.55, 0, .55)]; L = LineString([q, p + n * .5]); sd = np.array([-d[1], d[0]]); c = abs(R_ - 9) * .5 + abs(a) * 5 + 2.5 * sum(hid(q, q + (p - q) * .6 + sd * R_ * u) for u in (-.3, -.15, .15, .3)) + 12 * sum(hid(q, k) for k in aim) + 14 * shapely.contains_xy(road_, *q) + 7 * (not shapely.contains_xy(pave_, *q)) + abs(float(gf(*q)[0]) - gy) * 2.5 + 9 * bool(len(car_.query(L.buffer(.7), predicate='intersects'))) + 7 * bool(len(rail_.query(L.buffer(.35), predicate='intersects'))) + 5 * shapely.contains_xy(stair_, *q) + 20 * (float(np.ptp(gf(q[0] + np.array([0, 1.2, -1.2, 0, 0]), q[1] + np.array([0, 0, 0, 1.2, -1.2])))) > .9)
            for j in tree_.query_ball_point((q + p) / 2, R_ / 2 + 4): g = tall[j, [0, 2]]; s_ = np.clip((g - q) @ (p - q) / R_**2, 0, 1); w_ = np.hypot(*(q + (p - q) * s_ - g)); r_ = tall[j, 3] * .33 + .5; c += 9 * max(0, 1 - w_ / r_) + (8 if np.hypot(*(q - g)) < r_ + .6 else 0)
            if best is None or c < best[0]: best = (c, q, p)
    return best
seen_ = []
for b_, h_ in zip(net['buildings'], head['buildings']):
    if b_['id'] in OPEN or not b_['number']: continue
    if b_['number'] in START: h_['w'] = [float(v) for q in START[b_['number']] for v in q]; continue
    e = np.array(ENTRY[b_['number']][0] if b_['number'] in ENTRY else h_['e'], float); got = arrive(b_, e, b_['number'] in ENTRY)
    if got and got[0] < 24: h_['w'] = [round(float(v), 1) for v in (*got[1], *got[2])]; seen_.append(b_['number']); continue
    e = np.array(ENTRY[b_['number']][0] if b_['number'] in ENTRY else h_['e'], float); q = b_['poly'].exterior if hasattr(b_['poly'], 'exterior') else max(b_['poly'].geoms, key=lambda g: g.area).exterior; f = q.interpolate(q.project(Point(e))); ff = np.array([f.x, f.y]); j = q.project(f); t = np.array(q.interpolate((j + .3) % q.length).coords[0]) - np.array(q.interpolate((j - .3) % q.length).coords[0]); nrm = np.array([t[1], -t[0]]) / (np.hypot(*t) + 1e-9)
    if b_['poly'].buffer(.01).contains(Point(ff + nrm * .5)): nrm = -nrm
    if b_['number'] in ENTRY and ENTRY[b_['number']][1]: d = np.array(ENTRY[b_['number']][1]) - e; nrm = d / np.hypot(*d); ff = np.array(ENTRY[b_['number']][1], float)
    clear_ = lambda p: NAV.get((int((p[1] - Z0) / CS), int((p[0] - X0) / CS)), (0,)) != ()
    gy0 = float(gf(ff[0] + nrm[0], ff[1] + nrm[1])[0]); best = None
    for sol_, As, Rs in ((solid_, np.arange(-70, 71, 10), np.arange(6, 27, 2.)), (LD['solid'], np.arange(-85, 86, 8.5), np.arange(3.5, 27, 1.5))):  # 앞이 좁은 건물은 두 번째에서 더 가까이, 더 비스듬히 찾는다
        if best: break
        for R_ in Rs:
            for a in np.radians(As):
                d = np.array([nrm[0] * np.cos(a) - nrm[1] * np.sin(a), nrm[0] * np.sin(a) + nrm[1] * np.cos(a)]); p = ff + nrm * .6 + d * R_
                if not clear_(p) or shapely.contains_xy(solid_, *p) or shapely.intersects(sol_, shapely.LineString([p, ff + nrm * 1.6])): continue
                near = tree_.query_ball_point((p + ff) / 2, R_ / 2 + 4); c = max(0, 8 - R_, R_ - 12) * .45 + abs(a) * 3.2 + abs(float(gf(*p)[0]) - gy0) * 1.6 + 14 * shapely.contains_xy(road_, *p) + 20 * (float(np.ptp(gf(p[0] + np.array([0, 1.2, -1.2, 0, 0]), p[1] + np.array([0, 0, 0, 1.2, -1.2])))) > .9) + 9 * (not shapely.contains_xy(pave_, *p)) + 2 * shapely.contains_xy(stair_, *p) + 9 * bool(len(car_.query(shapely.LineString([p, ff + nrm * .8]).buffer(.7), predicate='intersects'))) + 7 * bool(len(rail_.query(shapely.LineString([p - d * .0, ff + nrm * .8]).buffer(.35), predicate='intersects')))
                for i in near:
                    g = tall[i, [0, 2]]; s_ = np.clip((g - p) @ (ff - p) / R_**2, 0, 1); w_ = np.hypot(*(p + (ff - p) * s_ - g)); r_ = tall[i, 3] * .33 + .5; c += 9 * max(0, 1 - w_ / r_) + (8 if np.hypot(*(p - g)) < r_ + .6 else 0)
                if best is None or c < best[0]: best = (c, p)
    if best: h_['w'] = [round(float(v), 1) for v in (*best[1], *e)]
    else: print('no start', b_['number'])
print('문을 보고 도착', len(seen_)); ks = sorted(NAV); runs = []; cnt = []; hs_ = []; pv = 0
for k_ in ks:
    if runs and runs[-1][0] == k_[0] and runs[-1][1] + runs[-1][2] == k_[1]: runs[-1][2] += 1
    else: runs.append([*k_, 1])
    cnt.append(len(NAV[k_]))
    for v in NAV[k_]: hs_.append(v - pv); pv = v
ra, ca, ha = np.array(runs, '<u2'), np.array(cnt, 'u1'), np.array(hs_, '<i2'); np.savez(W + 'nav.npz', keys=np.array(ks), cnt=ca, h=np.cumsum(ha)); at_ = []
for a in (ra.T, ca, ha): at_ += [blob.tell(), int(a.size)]; blob.write(np.ascontiguousarray(a).tobytes()); blob.write(b'\0' * (-blob.tell() % 4))
head['nav'] = dict(cs=CS, x=X0, z=Z0, runs=at_[:2], cnt=at_[2:4], h=at_[4:])
head['solid'] = [[np.round(np.array(g.coords), 1).tolist() for g in [q.exterior] + list(q.interiors)] for q in getattr(LD['solid'], 'geoms', [LD['solid']])]
head['solid'] += [[[[round(v, 1) for v in q] for q in k[:4]]] for k in pickle.load(open(W + 'cars.pkl', 'rb'))]; head['cars'] = pickle.load(open(W + 'card.pkl', 'rb')); head.update(json.load(open(R + 'life.json'))); head['ponds'] = [[round(v, 1) for v in (*a.representative_point().coords[0], l, math.sqrt((a.bounds[2] - a.bounds[0]) ** 2 + (a.bounds[3] - a.bounds[1]) ** 2) / 2)] for a, l in LD['water']] + [[-317.7, -673.5, round(float(gf(-317.7, -673.5)[0]), 1), 14.]]
_r = lambda q: [[round(float(a), 1), round(float(b), 1)] for a, b in q[:-1]]; _g = pickle.load(open(W + 'pool.pkl', 'rb')); head['solid'].append([_r(_g)]); head['pools'] = [[round(l, 1), _r(list(a.simplify(.6).exterior.coords))] for a, l in LD['water'] if a.area > 25] + [[head['ponds'][-1][2], _r(_g)]]  # 못: 지도에서 누르면 옆길로 보내고, 정문 거울못은 걸어 들어가지 못한다
_my = {t['id']: t['y'] for t in head['models']}; head['signs'] = [[q['t'], q['x'], round(q['y'] + _my[q['id']], 2), q['z'], q['a'], q['h'], q['c']] for q in json.load(open(W + 'signs.json')) if q['id'] in _my and q['t'] not in ('301', '30-2')] if os.path.exists(W + 'signs.json') else []
head['signs'] += [[t_, x_, y_, z_, a_, h_, c_] for t_, x_, y_, z_, a_, h_, c_ in pickle.load(open(W + 'stones.pkl', 'rb'))]
_nm = {str(b['number']): b['name'] for b in net['buildings'] if b['number']}; head['boards'] = [[t_, _nm.get(t_, ''), x_, y_, z_, a_, w_] for t_, x_, y_, z_, a_, w_ in pickle.load(open(W + 'boards.pkl', 'rb'))]
_st = {}
for q in osm():
    if q['type'] == 'node' and q.get('p') and q.get('tags', {}).get('highway') == 'bus_stop' and q['tags'].get('name') and X0 < q['p'][0][0] < X1 and Z0 < q['p'][0][1] < Z1: _st.setdefault(q['tags']['name'], [round(float(v), 1) for v in q['p'][0]])
head['stops'] = [[k, *v] for k, v in _st.items()]; print('stops', len(_st), list(_st)[:40])
head['passages'] = [dict(way=a, id=b, line=np.round(np.array(l), 2).tolist(), w=round(w, 2), type=t) for a, b, l, w, t in LD['passages']]
_s = lambda t: any(t[1] + .35 < h < t[1] + t[3] + .3 for dx in (-.35 * t[3], 0, .35 * t[3]) for dz in (-.35 * t[3], 0, .35 * t[3]) for h in FL.get((int((t[2] + dz - Z0) / .25), int((t[0] + dx - X0) / .25)), ()))  # 계단이나 마루를 뚫고 나온 관목
KS = np.array(ks); OF = np.r_[0, np.cumsum(ca.astype(int))]; HH = np.cumsum(ha) / 100; FL = {tuple(q): HH[OF[i]:OF[i + 1]] for i, q in enumerate(KS.tolist())}
bad_ = np.array([int(t[4]) & 7 in (4, 5) and _s(t) for t in T]); print('shrubs through stairs', bad_.sum()); T = T[~bad_]; k = np.floor((T[:, 2] + 7280) / 280).astype(int) * 1000 + np.floor((T[:, 0] + 7280) / 280).astype(int); rng = np.random.default_rng(3); o = np.lexsort((rng.random(len(T)), np.isin(T[:, 4], (4, 5)), k)); T, k = T[o], k[o]; head['trees'] = []
cut = np.flatnonzero(np.diff(k)) + 1
for s, e in zip(np.r_[0, cut], np.r_[cut, len(k)]):
    t = T[s:e]; o = np.floor(t[:, :3].min(0)); a = np.zeros((e - s, 4), '<u2'); a[:, :3] = np.round((t[:, :3] - o) / .02); b = a.view('u1').reshape(-1, 8); b[:, 6] = np.clip(np.round(t[:, 3] * 12), 1, 255); b[:, 7] = t[:, 4]; at = blob.tell(); blob.write(b.tobytes()); head['trees'].append(dict(o=o.tolist(), n=int(e - s), sh=int(np.isin(t[:, 4], (4, 5)).sum()), at=at, max=float((t[:, 1] + t[:, 3]).max())))
json.dump(head, open(R + 'head.json', 'w'), ensure_ascii=False); print('tiles', len(head['tiles']), 'temp', len(head['temp']), 'tree tiles', len(head['trees']), 'raw MB', blob.tell() // 1e6)
