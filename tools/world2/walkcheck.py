"""걷기 격자 점검: 시작점에서 현관까지, 건물 밑 통로의 양 끝, 지정한 계단 위까지 실제로 걸어 닿는지 본다."""
from common import *
import pickle, shapely, collections, sys
from scipy.ndimage import map_coordinates
from shapely.geometry import Polygon
N = dict(np.load(W + 'nav.npz')); CS = .25; off = np.r_[0, np.cumsum(N['cnt'].astype(int))]; ID = {tuple(k): i for i, k in enumerate(N['keys'].tolist())}; HV = N['h'].astype(int); G = np.load(W + 'ground.npz')['G']; LD = pickle.load(open(W + 'layers.pkl', 'rb')); H = json.load(open(W + 'out/head.json')); MS = np.load(W + 'mesh.npz')
stl = pickle.load(open(W + 'code.pkl', 'rb')); solid = LD['solid']; shapely.prepare(solid); noland = LD['layers']['water']; shapely.prepare(noland)
import nav
MT = MS['V'][MS['tri'][~np.isin(MS['tcls'], [stl['wall'], stl['water']])]][:, :, [0, 2, 1]].astype(float); tb = shapely.STRtree(shapely.box(MT[:, :, 0].min(1), MT[:, :, 2].min(1), MT[:, :, 0].max(1), MT[:, :, 2].max(1)))
def grid(x, z, r):
    ix0, iz0 = int((x - r - X0) / CS), int((z - r - Z0) / CS); M = int(2 * r / CS); x0, z0 = X0 + ix0 * CS, Z0 + iz0 * CS; cx, cz = np.meshgrid(x0 + (np.arange(M) + .5) * CS, z0 + (np.arange(M) + .5) * CS, indexing='ij'); occ = np.zeros((M, M), 'u8'); lev = np.zeros((M, M, 8), 'f4'); nl = np.zeros((M, M), 'i4'); yb = np.zeros((M, M)); nav.fill(MT[np.sort(tb.query(shapely.box(x0, z0, x0 + M * CS, z0 + M * CS)))], x0, z0, yb, -50., 400., M, M, occ, lev, nl, 2); ins = shapely.contains_xy(solid, cx, cz); nl[ins] = 0
    top = np.where(nl > 0, np.where(np.arange(8) < nl[:, :, None], lev, -1e9).max(2), 0); lev[:, :, 0] = top; nl = np.minimum(nl, 1); K = N['keys']; q = np.flatnonzero((K[:, 0] >= iz0) & (K[:, 0] < iz0 + M) & (K[:, 1] >= ix0) & (K[:, 1] < ix0 + M))
    for i in q: a, b = K[i, 1] - ix0, K[i, 0] - iz0; h = HV[off[i]:off[i + 1]]; nl[a, b] = len(h); lev[a, b, :len(h)] = h / 100
    return x0, z0, M, lev, nl
def flood(g, x, z, y=None):
    """(x, z)에서 앱과 같은 규칙(오르기 60cm, 내리기 2.2m)으로 닿는 칸과 높이."""
    x0, z0, M, lev, nl = g; i, k = int((x - x0) / CS), int((z - z0) / CS)
    if not nl[i, k]: return {}
    r = 0 if y is None else int(np.abs(lev[i, k, :nl[i, k]] - y).argmin()); st = [(i, k, r)]; seen = {(i, k, r): 0}
    while st:
        i, k, r = st.pop(); h = lev[i, k, r]
        for a, b in ((i + 1, k), (i - 1, k), (i, k + 1), (i, k - 1)):
            if not (0 <= a < M and 0 <= b < M): continue
            c = [q for q in range(nl[a, b]) if h - 2.2 <= lev[a, b, q] <= h + .6]
            if c:
                t = (a, b, max(c, key=lambda q: lev[a, b, q]))
                if t not in seen: seen[t] = 0; st.append(t)
    return {(x0 + (a + .5) * CS, z0 + (b + .5) * CS, float(lev[a, b, r])): 0 for a, b, r in seen}
CAMP_ = LD['camp'].buffer(60); shapely.prepare(CAMP_)
def follow(w):
    """길 가운데를 양쪽으로 따라 걸어 멈추는 자리를 찾는다. 가운데가 막히면 길 폭 안에서 비켜 간다."""
    L = shapely.LineString(w['c']); out = []; g = {}
    if L.length < 3: return out
    for rev in (0, 1):
        ss = np.arange(.6, L.length - .6, .25); ss = ss[::-1] if rev else ss; h = None; miss = 0; o = 0.
        for s in ss:
            a, b = L.interpolate(max(0, s - .3)), L.interpolate(min(L.length, s + .3)); t = np.array([b.x - a.x, b.y - a.y]); t /= np.hypot(*t) + 1e-9; c = L.interpolate(s)
            if not (X0 + 25 < c.x < X1 - 25 and Z0 + 25 < c.y < Z1 - 25): h = None; continue
            k = (int(c.x // 24), int(c.y // 24))
            if k not in g: g[k] = grid(k[0] * 24 + 12, k[1] * 24 + 12, 16)
            x0, z0, M, lev, nl = g[k]; ok = 0
            for e in sorted(np.arange(-w['w'] / 2 - .5, w['w'] / 2 + .51, .25), key=lambda v: abs(v - o)):
                i, j = int((c.x - t[1] * e - x0) / CS), int((c.y + t[0] * e - z0) / CS); q = [v for v in lev[i, j, :nl[i, j]] if h is None or h - 2.2 <= v <= h + .6]
                if q: h = min(q, key=lambda v: abs(v - np.interp(s, w['ss'], w['h']))) if h is None else max(q); o = e; ok = 1; break
            miss = 0 if ok else miss + 1
            if miss == 3 and ((E_ := solid.distance(shapely.Point(w['c'][0 if rev else -1]))) == 0 and shapely.contains_xy(solid, c.x, c.y) or E_ < 1.5 and min(s, L.length - s) < 5): break  # 문 앞에서 끝나는 길
            if miss == 3 and (not CAMP_.contains(c) or math.dist(w['c'][0], w['c'][-1]) < 1): break  # 산속, 문까지 갔다 되돌아오는 선
            if miss == 3: out.append((w['id'], round(c.x, 1), round(c.y, 1))); h = None; miss = 0; break
    return out
if __name__ == '__main__':
    import multiprocessing as mp
    net = pickle.load(open(W + 'net.pkl', 'rb')); WS = [dict(id=w['id'], c=w['c'], h=w['h'], w=w['w'], ss=np.r_[0, np.cumsum([math.dist(a, b) for a, b in zip(w['c'], w['c'][1:])])]) for w in net['ways'] if w['type'] in ('footway', 'pedestrian', 'steps', 'path') and not w['bridge'] and not w['passage'] and w['t'].get('tunnel') != 'yes']
    if 'follow' in sys.argv:
        with mp.get_context('fork').Pool(6) as p: r = [v for q in p.imap_unordered(follow, WS, 8) for v in q]
        print('길을 따라 걷다 멈추는 자리', len(r), '/', len(WS) * 2, sorted(r, key=lambda v: v[0])); sys.exit()
    bad = []; none = []
    for b in H['buildings']:
        if not b['number'] or not b['file']: continue
        if not b.get('w'): none.append(b['number']); continue
        x, z = b['w'][:2]; e = b['w'][2:4] if b['number'] in ('252', '254') else b['e'];  # 연결동은 문이 없어 다리 밑 통로까지 본다
        r = max(30, math.dist((x, z), e) + 15); s = np.array(list(flood(grid(x, z, r), x, z)) or [(1e4, 1e4, 0)]); d = np.hypot(s[:, 0] - e[0], s[:, 1] - e[1]).min()
        if d > 2.5: bad.append((round(float(d), 1), b['number'], round(math.dist((x, z), e))))
    print('시작점 없음', none); print('시작점에서 현관 2.5m 안까지 걸어갈 수 없는 건물', len(bad), sorted(bad)[::-1])
    for wid, bid, l, w, t in LD['passages']:
        a, b = np.array(l[0]), np.array(l[-1]); d = (b - a) / np.hypot(*(b - a)); p, q = a - d * 2, b + d * 2; L = shapely.LineString(l); g_ = grid(*(p + q) / 2, np.hypot(*(q - p)) / 2 + 12); s = np.array(max((list(flood(g_, *v)) for v in (p, q)), key=len) or [(1e4, 1e4, 0)]); ok = [bool((np.hypot(s[:, 0] - c.x, s[:, 1] - c.y) < 1.5).any()) for c in (L.interpolate(v) for v in np.linspace(.1, L.length - .1, 9))]
        print('통로', wid, bid, t, '통과' if all(ok) else '막힘 ' + ''.join('.x'[not o] for o in ok))
