"""1:5000 수치지형도 등고선·표고점 → 2.5m 표고면."""
from common import *
import scipy.sparse as sp, scipy.sparse.linalg as sl, time
from scipy.ndimage import zoom, map_coordinates
from shapely import STRtree, points as mkpts, polygons, prepare
from shapely.geometry import Polygon, Point
from shapely.ops import nearest_points
N = json.load(open(W + 'raw/ngii.json')); t0 = time.time()
M = 60; x0, x1, z0, z1 = X0 - M, X1 + M, Z0 - M, Z1 + M
def dens(p, d):
    p = np.array(p, float); o = [p[:1]]
    for a, b in zip(p, p[1:]):
        n = max(1, int(np.ceil(np.hypot(*(b - a)) / d))); o.append(a + (b - a) * np.linspace(0, 1, n + 1)[1:, None])
    return np.concatenate(o)
P = []
for e in N['dem1L']:
    q = dens(e['p'], 2.5); q = q[(q[:, 0] > x0) & (q[:, 0] < x1) & (q[:, 1] > z0) & (q[:, 1] < z1)]
    if len(q): P.append(np.c_[q, np.full(len(q), float(e['r']['HEIGHT'])), np.full(len(q), 1.)])
C = np.concatenate(P)
# 건물에 바짝 붙은 등고선은 건물이 받치는 단차다. 윤곽 안쪽으로 옮겨 건물 옆에 가짜 비탈이 남지 않게 한다.
c, f, k = campus(); print('old scale', k)
B = [Polygon([f(p) for p in b['footprint']]).buffer(0) for b in c['buildings'] if not b.get('parent')]
T = STRtree(B); pt = mkpts(C[:, :2]); i, j = T.query(pt, predicate='dwithin', distance=3.0); moved = 0
for a, b in zip(i, j):
    g = B[b].buffer(-1.0)
    if g.is_empty or B[b].contains(pt[a]): continue
    q = nearest_points(g, pt[a])[0]; C[a, 0], C[a, 1] = q.x, q.y; moved += 1
S = np.array([[*e['p'][0], float(e['r']['HEIGHT']), 25.] for k in ('dem1P', 'dem2P') for e in N[k]])
S = S[(S[:, 0] > x0) & (S[:, 0] < x1) & (S[:, 1] > z0) & (S[:, 1] < z1)]
S = S[np.unique(np.round(S[:, :3], 0), axis=0, return_index=True)[1]]
# 항공사진에 없는 옛 공사 구덩이 값은 쓰지 않는다(정문 앞 지하도로): (x0, x1, z0, z1, 이 높이 아래)
for a0, a1, b0_, b1, top in [(-392, -262, -885, -768, 54)]:
    C, S = [q[~((q[:, 0] > a0) & (q[:, 0] < a1) & (q[:, 1] > b0_) & (q[:, 1] < b1) & (q[:, 2] < top))] for q in (C, S)]
# 낙성대 텃밭: 한 배포본에만 20m 깊이의 옛 구덩이가 남아 있다. 항공사진과 다른 배포본에는 평평한 밭이라 그쪽 등고선을 쓴다
for a0, a1, b0_, b1 in [(412, 735, -1345, -1126)]:
    q2 = np.concatenate([np.c_[q, np.full(len(q), float(e['r']['HEIGHT'])), np.full(len(q), 1.)] for e in N['dem2L'] for q in [dens(e['p'], 2.5)]]); in_ = lambda q: (q[:, 0] > a0) & (q[:, 0] < a1) & (q[:, 1] > b0_) & (q[:, 1] < b1)
    C, S = np.concatenate([C[~in_(C)], q2[in_(q2) & (q2[:, 1] > z0)]]), S[~(in_(S) & (S[:, 2] < 52.5))]
D = np.concatenate([C, S]); print('contour pts', len(C), 'moved', moved, 'spots', len(S))
def solve(step, D, thin, screen, eps):
    nx, nz = int((x1 - x0) / step) + 1, int((z1 - z0) / step) + 1; n = nx * nz
    u, v = (D[:, 0] - x0) / step, (D[:, 1] - z0) / step; a, b = np.clip(u.astype(int), 0, nx - 2), np.clip(v.astype(int), 0, nz - 2); u, v = u - a, v - b
    r = np.arange(len(D)); idx = b * nx + a
    A = sp.csr_matrix((np.r_[(1 - u) * (1 - v), u * (1 - v), (1 - u) * v, u * v], (np.r_[r, r, r, r], np.r_[idx, idx + 1, idx + nx, idx + nx + 1])), (len(D), n))
    d1 = lambda m: sp.diags([-np.ones(m - 1), np.ones(m - 1)], [0, 1], (m - 1, m)); d2 = lambda m: sp.diags([np.ones(m - 2), -2 * np.ones(m - 2), np.ones(m - 2)], [0, 1, 2], (m - 2, m)); I = sp.identity
    K = sum((q.T @ q) for q in (sp.kron(I(nz), d1(nx)), sp.kron(d1(nz), I(nx)))) * eps
    if thin: K = K + sum(w * (q.T @ q) for w, q in ((1, sp.kron(I(nz), d2(nx))), (1, sp.kron(d2(nz), I(nx))), (2, sp.kron(d1(nz), d1(nx)))))
    if screen: K = K + sp.identity(n) * screen
    WD = sp.diags(D[:, 3]); return (K + A.T @ WD @ A).tocsc(), A.T @ (WD @ D[:, 2]), A, (nz, nx)
K, rhs, A, sh = solve(5, D, True, 0, .02); H5 = sl.spsolve(K, rhs, permc_spec='MMD_AT_PLUS_A'); print('thin plate', sh, time.time() - t0, 'rms', np.sqrt(np.mean((A @ H5 - D[:, 2]) ** 2)))
H5 = H5.reshape(sh); nz, nx = (sh[0] - 1) * 2 + 1, (sh[1] - 1) * 2 + 1
up = map_coordinates(H5, np.meshgrid(np.arange(nz) / 2, np.arange(nx) / 2, indexing='ij'), order=3, mode='nearest')
R = D.copy(); R[:, 2] = D[:, 2] - map_coordinates(up, [(D[:, 1] - z0) / 2.5, (D[:, 0] - x0) / 2.5], order=1)
K, rhs, A, sh = solve(2.5, R, False, .15, 1); r, info = sl.cg(K, rhs, rtol=1e-5, maxiter=600, M=sp.diags(1 / K.diagonal()))
H = up + r.reshape(sh); e = D[:, 2] - map_coordinates(H, [(D[:, 1] - z0) / 2.5, (D[:, 0] - x0) / 2.5], order=1)
print('2.5m', sh, 'info', info, 'rms contour', np.sqrt(np.mean(e[:len(C)] ** 2)), 'rms spots', np.sqrt(np.mean(e[len(C):] ** 2)), time.time() - t0)
# 두 배포본의 표고점이 서로 맞는지
S2 = np.array([[*q['p'][0], float(q['r']['HEIGHT'])] for q in N['dem2P']]); m = (S2[:, 0] > X0) & (S2[:, 0] < X1) & (S2[:, 1] > Z0) & (S2[:, 1] < Z1); S2 = S2[m]
np.savez(W + 'dem.npz', H=H.astype('f4'), x0=x0, z0=z0, step=2.5, spots=S)
