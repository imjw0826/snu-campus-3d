"""raw npz → pack.mjs가 읽는 단순 이진. 건물 자리와 임시 건물도 여기서 만든다."""
from common import *
import pickle, shapely, mapbox_earcut as earcut
from shapely.geometry import Polygon, Point
from scipy.ndimage import map_coordinates
R = W + 'out/'; G = np.load(W + 'ground.npz')['G']; GS = 1.25; net = pickle.load(open(W + 'net.pkl', 'rb')); LD = pickle.load(open(W + 'layers.pkl', 'rb')); code = pickle.load(open(W + 'code.pkl', 'rb'))
gf = lambda x, z: map_coordinates(G, [(np.atleast_1d(z) - Z0) / GS, (np.atleast_1d(x) - X0) / GS], order=1, mode='nearest')
import struct
def model(m, y):
    """원거리 GLB를 읽어 12바이트 정점(위치 u16×3, 여분, 색)으로 바꾼다."""
    b = open(OUT + 'buildings/lod/' + m['file'], 'rb').read(); n = struct.unpack('<I', b[12:16])[0]; j = json.loads(b[20:20 + n]); B = b[28 + n:]; Ps, Cs = [], []
    def acc(i): a = j['accessors'][i]; v = j['bufferViews'][a['bufferView']]; k = {'SCALAR': 1, 'VEC3': 3, 'VEC4': 4}[a['type']]; d = np.dtype({5121: 'u1', 5122: '<i2', 5123: '<u2', 5125: '<u4', 5126: '<f4'}[a['componentType']]); st = v.get('byteStride', d.itemsize * k); o = v.get('byteOffset', 0) + a.get('byteOffset', 0); return np.lib.stride_tricks.as_strided(np.frombuffer(B, d, offset=o, count=st * (a['count'] - 1) // d.itemsize + k), (a['count'], k), (st, d.itemsize))
    for nd in j['nodes']:
        if 'mesh' not in nd: continue
        assert 'extensions' not in nd and 'matrix' not in nd; sc = np.array(nd.get('scale', [1, 1, 1])); tr = np.array(nd.get('translation', [0, 0, 0]))
        for p in j['meshes'][nd['mesh']]['primitives']: I = acc(p['indices']).ravel(); Ps.append((acc(p['attributes']['POSITION']) * sc + tr)[I]); Cs.append(acc(p['attributes']['COLOR_0'])[I])
    P, C = np.concatenate(Ps), np.concatenate(Cs); o = np.floor(P.min(0)); s = .005 if (P - o).max() < 320 else .01; a = np.zeros((len(P), 6), '<u2'); a[:, :3] = np.round((P - o) / s); q = a.view('u1').reshape(-1, 12); q[:, 8:12] = C; at = blob.tell(); blob.write(q.tobytes())
    return dict(id=m['id'], file=m['file'], name=m['name'], x=m['origin']['x'], y=round(y, 2), z=m['origin']['z'], o=o.tolist(), s=s, n=len(P), at=at, min=P.min(0).round(1).tolist(), max=P.max(0).round(1).tolist())
WIDTH = {}; exec(open(os.path.dirname(os.path.abspath(__file__)) + '/observed.py').read()); head = dict(models=[], code=code, region=[X0, X1, Z0, Z1], tiles=[], paint=[], temp=[], buildings=[]); blob = open(R + 'raw.bin', 'wb')
def put(P, C, N, A, k, lst, scale):
    cut = np.flatnonzero(np.diff(k)) + 1
    for s, e in zip(np.r_[0, cut], np.r_[cut, len(k)]):
        p = P[s:e]; o = p.min(0) - 1; o = np.floor(o); a = np.zeros((e - s, 6), '<u2'); q = np.round((p - o) / scale); assert q.max() < 65536, q.max(); a[:, :3] = q; a[:, 3] = C[s:e]; b = a.view('u1').reshape(e - s, 12); b[:, 8:11] = np.clip(np.round(N[s:e] * 127), -127, 127).astype('i1').view('u1'); b[:, 11] = np.round(A[s:e] * 255)
        off = blob.tell(); blob.write(b.tobytes()); lst.append(dict(o=o.tolist(), s=scale, n=int(e - s), at=off, min=p.min(0).round(1).tolist(), max=p.max(0).round(1).tolist()))
for f, l, s in (('ground', 'tiles', .0025), ('paint', 'paint', .005)): d = np.load(R + f + '.npz'); put(d['P'], d['C'], d['N'], d['A'], d['k'], head[l], s)
# 건물 자리: manifest가 있으면 그 출입구, 없으면 지도 출입구나 길에 가까운 변
ent = {}; c, f, _ = campus()
for x, z, main, i in c['features']['entrance']: ent.setdefault(str(i), []).append((-main, *f((x, z))))
man = OUT + 'buildings/manifest.json'; nid = lambda i: i.replace('way-', '').replace('relation-', 'r'); man = {nid(m['id']): m for m in json.load(open(man))} if os.path.exists(man) else {}
cor = shapely.unary_union([LD['layers'][k] for k in ('road', 'side', 'ped', 'foot', 'paved')]); PT, CT_, NT, AT, KT = [], [], [], [], []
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
    per = p.buffer(1.4).exterior; gy = gf(*np.array([per.interpolate(s).coords[0] for s in np.arange(0, per.length, 2)]).T)
    head['buildings'].append(dict(id=b['id'], name=b['name'], number=b['number'], parent=b['parent'], h=round(b['h'], 1), y=round(y, 2), c=[round(cen.x, 2), round(cen.y, 2)], e=[round(e[0], 2), round(e[1], 2)], g=[round(float(gy.min()), 1), round(float(gy.max()), 1)], ring=[[round(float(a), 2), round(float(q), 2)] for a, q in ring], file=man[b['id']]['file'] if b['id'] in man else None))
    if b['id'] not in man: continue
    m = man.pop(b['id']); t = model(m, y); head['models'].append(t); foot = y + t['min'][1]
    if gy.min() < y - 2.3 and b['id'] not in LEVEL and str(b['number']) not in ('30', '55', '57-1', '221', '85', '502', '37') and b['id'] not in {q[1] for q in LD['passages']}:  # 한 층 가까이 드러난 기단에는 창을 낸다(추정). 모형에 아래층이 있는 동은 뺀다
        a = np.array(shapely.geometry.polygon.orient(p, 1).exterior.coords)
        for u, v in zip(a, a[1:]):
            l = np.hypot(*(v - u))
            if l < 4: continue
            q_ = ((v - u)[1] / l, 0, -(v - u)[0] / l); un, nm_ = (v - u) / l, np.array([q_[0], q_[2]])
            for s_ in np.arange(2.0, l - 1.9, 3.4):
                c_ = u + un * s_; o_ = c_ + nm_ * 1.3; g_ = float(gf(o_[0], o_[1])[0])
                for y1 in np.arange(y - .55, g_ + 1.75, -3.5):
                    for hw_, t_, b_, off_, cc in ((1.05, y1 + .08, y1 - 1.38, .16, 'deck'), (.95, y1, y1 - 1.3, .19, 'dark')): A, B = c_ - un * hw_ + nm_ * off_, c_ + un * hw_ + nm_ * off_; a_, b2, c2, d2 = (A[0], b_, A[1]), (B[0], b_, B[1]), (B[0], t_, B[1]), (A[0], t_, A[1]); PT += [a_, b2, c2, a_, c2, d2]; NT += [q_] * 6; CT_ += [code[cc]] * 6; AT += [.95] * 6; KT += [n] * 6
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
cell = lambda p: 1000 + int((p.centroid.x + 1000) // 200) * 100 + int((p.centroid.y + 1600) // 200)
for n, p in enumerate(sorted(getattr(LD['solid'], 'geoms', [LD['solid']]), key=cell)):
    hv = {}; rings = []
    for r in [p.exterior] + list(p.interiors):
        i = VT.query(r, 'dwithin', .01); i = i[isb[i]]
        if len(i) < 3: continue
        d_ = shapely.line_locate_point(r, shapely.points(MV[i, :2])); o_ = np.argsort(d_); pts = []
        for q in i[o_]:
            k_ = (round(float(MV[q, 0]), 2), round(float(MV[q, 1]), 2)); hv[k_] = min(hv.get(k_, 1e9), float(MV[q, 2]))
            if k_ not in pts[-3:] and k_ != (pts[0] if pts else 0): pts.append(k_)
        rings.append(pts)
    if not rings or len(rings[0]) < 3: print('no floor', round(p.area), p.centroid.coords[0], p.bounds); continue
    q = Polygon(rings[0], [r for r in rings[1:] if len(r) > 2]); q = q if q.is_valid else shapely.make_valid(q); hk = np.array(list(hv)); hz = np.array(list(hv.values()))
    for t in shapely.constrained_delaunay_triangles(q).geoms:
        v = [(x, float(hz[np.hypot(*(hk - (x, z)).T).argmin()]) - .01, z) for x, z in t.exterior.coords[:3]]; PT += v; NT += [(0, 1, 0)] * 3; CT_ += [code['deck']] * 3; AT += [.6] * 3; KT += [cell(p)] * 3; nf += 1
    fl[n] = q.area / p.area
    if abs(fl[n] - 1) > .02: print('floor area', round(fl[n], 3), round(p.area), p.centroid.coords[0], len(rings[0]), len(p.exterior.coords))
print('floors', len(fl), 'tris', nf, 'area ratio min', min(fl.values()))
[man.pop(i, None) for i in OPEN]; print('not placed yet', list(man)); PT = PT or None
for i, m in list(man.items()): y = float(np.median(gf(m['origin']['x'] + np.arange(-8, 9, 4.), np.full(5, m['origin']['z'])))); t = model(m, y); t['ry'] = 180 if i == 'gate' else 0; head['models'].append(t)  # 정문 기둥은 찻길(서쪽) 쪽이다
if PT: P, N = orient(np.array(PT, 'f4'), np.array(NT, 'f4'));
if PT: put(P, np.array(CT_), N, np.array(AT), np.array(KT), head['temp'], .005)
F = np.load(R + 'far.npz'); head['far'] = []
for i in (0, 1):
    p = F[f'p{i}'].astype('<f4'); a = np.zeros((len(p), 5), '<f4'); a[:, :3] = p; b = a.view('u1').reshape(len(p), 20); b[:, 12:15] = np.round(F[f'n{i}'] * 127).astype('i1').view('u1'); b[:, 15] = np.round(F[f'veg{i}'] * 255); t = F[f't{i}'].astype('<u4'); o1 = blob.tell(); blob.write(b[:, :16].tobytes()); o2 = blob.tell(); blob.write(t.tobytes()); head['far'].append(dict(n=len(p), at=o1, t=int(t.size), it=o2))
T = np.load(R + 'trees.npz')['T']; k = np.floor((T[:, 2] + 7280) / 280).astype(int) * 1000 + np.floor((T[:, 0] + 7280) / 280).astype(int); rng = np.random.default_rng(3); o = np.lexsort((rng.random(len(T)), T[:, 4] > 3.5, k)); T, k = T[o], k[o]; head['trees'] = []
cut = np.flatnonzero(np.diff(k)) + 1
for s, e in zip(np.r_[0, cut], np.r_[cut, len(k)]):
    t = T[s:e]; o = np.floor(t[:, :3].min(0)); a = np.zeros((e - s, 4), '<u2'); a[:, :3] = np.round((t[:, :3] - o) / .005); b = a.view('u1').reshape(-1, 8); b[:, 6] = np.clip(np.round(t[:, 3] * 12), 1, 255); b[:, 7] = t[:, 4]; at = blob.tell(); blob.write(b.tobytes()); head['trees'].append(dict(o=o.tolist(), n=int(e - s), sh=int((t[:, 4] > 3.5).sum()), at=at, max=float((t[:, 1] + t[:, 3]).max())))
head['solid'] = [[np.round(np.array(g.coords), 2).tolist() for g in [q.exterior] + list(q.interiors)] for q in getattr(LD['solid'], 'geoms', [LD['solid']])]
head['passages'] = [dict(way=a, id=b, line=np.round(np.array(l), 2).tolist(), w=round(w, 2), type=t) for a, b, l, w, t in LD['passages']]
json.dump(head, open(R + 'head.json', 'w'), ensure_ascii=False); print('tiles', len(head['tiles']), 'temp', len(head['temp']), 'tree tiles', len(head['trees']), 'raw MB', blob.tell() // 1e6)
