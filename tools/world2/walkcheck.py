"""걷기 격자 점검: 시작점에서 현관까지, 건물 밑 통로의 양 끝, 지정한 계단 위까지 실제로 걸어 닿는지 본다."""
from common import *
import pickle, shapely, collections
from scipy.ndimage import map_coordinates
from shapely.geometry import Polygon
N = np.load(W + 'nav.npz'); CS = .25; off = np.r_[0, np.cumsum(N['cnt'].astype(int))]; ID = {tuple(k): i for i, k in enumerate(N['keys'].tolist())}; HV = N['h'].astype(int); G = np.load(W + 'ground.npz')['G']; LD = pickle.load(open(W + 'layers.pkl', 'rb')); H = json.load(open(W + 'out/head.json')); MS = np.load(W + 'mesh.npz')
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
if __name__ == '__main__':
    bad = []; none = []
    for b in H['buildings']:
        if not b['number'] or not b['file']: continue
        if not b.get('w'): none.append(b['number']); continue
        x, z = b['w'][:2]; e = b['e']; r = max(30, math.dist((x, z), e) + 15); s = np.array(list(flood(grid(x, z, r), x, z)) or [(1e4, 1e4, 0)]); d = np.hypot(s[:, 0] - e[0], s[:, 1] - e[1]).min()
        if d > 2.5: bad.append((round(float(d), 1), b['number'], round(math.dist((x, z), e))))
    print('시작점 없음', none); print('시작점에서 현관 2.5m 안까지 걸어갈 수 없는 건물', len(bad), sorted(bad)[::-1])
    for wid, bid, l, w, t in LD['passages']:
        a, b = np.array(l[0]), np.array(l[-1]); d = (b - a) / np.hypot(*(b - a)); p, q = a - d * 2, b + d * 2; L = shapely.LineString(l); g_ = grid(*(p + q) / 2, np.hypot(*(q - p)) / 2 + 12); s = np.array(max((list(flood(g_, *v)) for v in (p, q)), key=len) or [(1e4, 1e4, 0)]); ok = [bool((np.hypot(s[:, 0] - c.x, s[:, 1] - c.y) < 1.5).any()) for c in (L.interpolate(v) for v in np.linspace(.1, L.length - .1, 9))]
        print('통로', wid, bid, t, '통과' if all(ok) else '막힘 ' + ''.join('.x'[not o] for o in ok))
