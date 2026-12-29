"""raw npz → pack.mjs가 읽는 단순 이진. 건물 자리와 임시 건물도 여기서 만든다."""
from common import *
import pickle, shapely, mapbox_earcut as earcut
from shapely.geometry import Polygon, Point
from scipy.ndimage import map_coordinates
R = W + 'out/'; G = np.load(W + 'ground.npz')['G']; GS = 1.25; net = pickle.load(open(W + 'net.pkl', 'rb')); LD = pickle.load(open(W + 'layers.pkl', 'rb')); code = pickle.load(open(W + 'code.pkl', 'rb'))
gf = lambda x, z: map_coordinates(G, [(np.atleast_1d(z) - Z0) / GS, (np.atleast_1d(x) - X0) / GS], order=1, mode='nearest')
head = dict(code=code, region=[X0, X1, Z0, Z1], tiles=[], paint=[], temp=[], buildings=[]); blob = open(R + 'raw.bin', 'wb')
def put(P, C, N, A, k, lst, scale):
    cut = np.flatnonzero(np.diff(k)) + 1
    for s, e in zip(np.r_[0, cut], np.r_[cut, len(k)]):
        p = P[s:e]; o = p.min(0) - 1; o = np.floor(o); a = np.zeros((e - s, 6), '<u2'); q = np.round((p - o) / scale); assert q.max() < 65536, q.max(); a[:, :3] = q; a[:, 3] = C[s:e]; b = a.view('u1').reshape(e - s, 12); b[:, 8:11] = np.clip(np.round(N[s:e] * 127), -127, 127).astype('i1').view('u1'); b[:, 11] = np.round(A[s:e] * 255)
        off = blob.tell(); blob.write(b.tobytes()); lst.append(dict(o=o.tolist(), s=scale, n=int(e - s), at=off, min=p.min(0).round(1).tolist(), max=p.max(0).round(1).tolist()))
for f, l, s in (('ground', 'tiles', .0025), ('paint', 'paint', .005)): d = np.load(R + f + '.npz'); put(d['P'], d['C'], d['N'], d['A'], d['k'], head[l], s)
# 건물 자리: manifest가 있으면 그 출입구, 없으면 지도 출입구나 길에 가까운 변
ent = {}; c, f, _ = campus()
for x, z, main, i in c['features']['entrance']: ent.setdefault(str(i), []).append((-main, *f((x, z))))
man = OUT + 'buildings/manifest.json'; man = {m['id']: m for m in json.load(open(man))} if os.path.exists(man) else {}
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
    per = p.buffer(1.4).exterior; gy = gf(*np.array([per.interpolate(s).coords[0] for s in np.arange(0, per.length, 2)]).T)
    head['buildings'].append(dict(id=b['id'], name=b['name'], number=b['number'], parent=b['parent'], h=round(b['h'], 1), y=round(y, 2), c=[round(cen.x, 2), round(cen.y, 2)], e=[round(e[0], 2), round(e[1], 2)], g=[round(float(gy.min()), 1), round(float(gy.max()), 1)], ring=[[round(float(a), 2), round(float(q), 2)] for a, q in ring], model=b['id'] in man))
    if b['parent'] or not (X0 - 900 < cen.x < X1 + 700): continue
    lo, hi = min(y, gy.min()) - 1.5, max(y, float(np.median(gy))) + b['h']; r = shapely.geometry.polygon.orient(p.simplify(.05), 1); tris = []; nn = []
    for rg in [r.exterior] + list(r.interiors):
        a = np.array(rg.coords)
        for u, v in zip(a, a[1:]):
            t = v - u; l = np.hypot(*t)
            if l < .02: continue
            m = (t[1] / l, 0, -t[0] / l); A, B, C_, D = (u[0], lo, u[1]), (v[0], lo, v[1]), (v[0], hi, v[1]), (u[0], hi, u[1]); tris += [A, B, C_, A, C_, D]; nn += [m] * 6
    kw = len(tris); v = np.concatenate([np.array(g.coords)[:-1] for g in [r.exterior] + list(r.interiors)]); t = earcut.triangulate_float64(v, np.cumsum([len(g.coords) - 1 for g in [r.exterior] + list(r.interiors)]).astype('u4')); tris += [(v[i][0], hi, v[i][1]) for i in t]; nn += [(0, 1, 0)] * len(t); col = 100 + (hash(b['id']) % 5 if not (b['number'] or '').startswith('9') else 5)
    PT += tris; NT += nn; CT_ += [col] * kw + [110] * len(t); AT += [1.] * len(tris); KT += [n] * len(tris); head.setdefault('tempOf', []).append(b['id'])
def orient(P, N):  # 감는 방향을 법선에 맞춘다
    P = P.reshape(-1, 3, 3); N = N.reshape(-1, 3, 3); bad = (np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0]) * N[:, 0]).sum(1) < 0; P[bad] = P[bad][:, [0, 2, 1]]; return P.reshape(-1, 3), N.reshape(-1, 3)
P, N = orient(np.array(PT, 'f4'), np.array(NT, 'f4')); put(P, np.array(CT_), N, np.array(AT), np.array(KT), head['temp'], .005)
F = np.load(R + 'far.npz'); head['far'] = []
for i in (0, 1):
    p = F[f'p{i}'].astype('<f4'); a = np.zeros((len(p), 5), '<f4'); a[:, :3] = p; b = a.view('u1').reshape(len(p), 20); b[:, 12:15] = np.round(F[f'n{i}'] * 127).astype('i1').view('u1'); b[:, 15] = np.round(F[f'veg{i}'] * 255); t = F[f't{i}'].astype('<u4'); o1 = blob.tell(); blob.write(b[:, :16].tobytes()); o2 = blob.tell(); blob.write(t.tobytes()); head['far'].append(dict(n=len(p), at=o1, t=int(t.size), it=o2))
T = np.load(R + 'trees.npz')['T']; k = np.floor((T[:, 2] + 7200) / 140).astype(int) * 1000 + np.floor((T[:, 0] + 7200) / 140).astype(int); rng = np.random.default_rng(3); o = np.lexsort((rng.random(len(T)), T[:, 4] > 3.5, k)); T, k = T[o], k[o]; head['trees'] = []
cut = np.flatnonzero(np.diff(k)) + 1
for s, e in zip(np.r_[0, cut], np.r_[cut, len(k)]):
    t = T[s:e]; o = np.floor(t[:, :3].min(0)); a = np.zeros((e - s, 4), '<u2'); a[:, :3] = np.round((t[:, :3] - o) / .0025); b = a.view('u1').reshape(-1, 8); b[:, 6] = np.clip(np.round(t[:, 3] * 12), 1, 255); b[:, 7] = t[:, 4]; at = blob.tell(); blob.write(b.tobytes()); head['trees'].append(dict(o=o.tolist(), n=int(e - s), sh=int((t[:, 4] > 3.5).sum()), at=at, max=float((t[:, 1] + t[:, 3]).max())))
head['solid'] = [[np.round(np.array(g.coords), 2).tolist() for g in [q.exterior] + list(q.interiors)] for q in getattr(LD['solid'], 'geoms', [LD['solid']])]
head['passages'] = [dict(way=a, id=b, line=np.round(np.array(l), 2).tolist(), w=round(w, 2), type=t) for a, b, l, w, t in LD['passages']]
json.dump(head, open(R + 'head.json', 'w'), ensure_ascii=False); print('tiles', len(head['tiles']), 'temp', len(head['temp']), 'tree tiles', len(head['trees']), 'raw MB', blob.tell() // 1e6)
