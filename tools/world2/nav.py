"""걷기 격자: 건물 모형과 지면에서 디딜 수 있는 높이와 막히는 칸을 뽑는다(25cm 칸).

건물 자리 밖은 '지면', 안은 '막힘'이 기본값이고, 다른 칸만 적는다. 필로티 밑, 계단, 참, 기둥이 여기에 들어간다."""
from common import *
import struct, numba as nb
CS, VH, UP, HEAD, LOW = .25, .2, .45, 1.75, .7   # 칸, 높이 눈금, 한 걸음에 오르는 높이, 머리 높이, 넘어갈 수 있는 턱
def triangles(path, colour=False):
    """GLB(인스턴스 포함)의 삼각형을 건물 좌표로 편다."""
    b = open(path, 'rb').read(); n = struct.unpack('<I', b[12:16])[0]; j = json.loads(b[20:20 + n]); B = b[28 + n:]; out = []; cols = []
    def acc(i): a = j['accessors'][i]; v = j['bufferViews'][a['bufferView']]; k = {'SCALAR': 1, 'VEC3': 3, 'VEC4': 4}[a['type']]; d = np.dtype({5121: 'u1', 5122: '<i2', 5123: '<u2', 5125: '<u4', 5126: '<f4'}[a['componentType']]); st = v.get('byteStride', d.itemsize * k); o = v.get('byteOffset', 0) + a.get('byteOffset', 0); return np.lib.stride_tricks.as_strided(np.frombuffer(B, d, offset=o, count=st * (a['count'] - 1) // d.itemsize + k), (a['count'], k), (st, d.itemsize)).astype(float if k > 1 else int)
    for nd in j['nodes']:
        if 'mesh' not in nd: continue
        T = np.concatenate([acc(p['attributes']['POSITION'])[acc(p['indices']).ravel()] for p in j['meshes'][nd['mesh']]['primitives']]) * np.array(nd.get('scale', [1, 1, 1])) + np.array(nd.get('translation', [0, 0, 0])); inst = nd.get('extensions', {}).get('EXT_mesh_gpu_instancing')
        if inst:
            t, q, s = (acc(inst['attributes'][k]) for k in ('TRANSLATION', 'ROTATION', 'SCALE')); v = T[None] * s[:, None]; u = q[:, None, :3]; w = q[:, None, 3:]; c = 2 * np.cross(np.broadcast_to(u, v.shape), v); T = (v + w * c + np.cross(np.broadcast_to(u, v.shape), c) + t[:, None]).reshape(-1, 3)
        if colour:
            def cc(p): i = p['attributes']['COLOR_0']; q = acc(i)[acc(p['indices']).ravel()][::3, :3]; return q / {5121: 255., 5123: 65535.}.get(j['accessors'][i]['componentType'], 1.)
            q = np.concatenate([cc(p) for p in j['meshes'][nd['mesh']]['primitives']]); cols.append(np.tile(q, (len(T.reshape(-1, 3, 3)) // len(q), 1)))
        out.append(T.reshape(-1, 3, 3))
    return (np.concatenate(out), np.concatenate(cols)) if colour else np.concatenate(out)
@nb.njit(cache=True)
def fill(T, x0, z0, yb, y0, y1, W, D, occ, lev, nlev, floor):
    """삼각형을 칸에 새긴다. floor=1이면 위를 보는 면의 높이를 디딜 면 후보로 더한다."""
    for t in range(len(T)):
        a, b, c = T[t, 0], T[t, 1], T[t, 2]
        lo = min(a[1], b[1], c[1]); hi = max(a[1], b[1], c[1])
        if hi < y0 or lo > y1 + 62 * VH or max(a[0], b[0], c[0]) < x0 or min(a[0], b[0], c[0]) > x0 + W * CS or max(a[2], b[2], c[2]) < z0 or min(a[2], b[2], c[2]) > z0 + D * CS: continue
        d = (b[2] - c[2]) * (a[0] - c[0]) + (c[0] - b[0]) * (a[2] - c[2])
        ux, uy, uz = b[0] - a[0], b[1] - a[1], b[2] - a[2]; vx, vy, vz = c[0] - a[0], c[1] - a[1], c[2] - a[2]
        nx, ny, nz = uy * vz - uz * vy, uz * vx - ux * vz, ux * vy - uy * vx; l = math.sqrt(nx * nx + ny * ny + nz * nz)
        if l < 1e-9: continue
        if floor and ny / l > .7 and abs(d) > 1e-9:
            for i in range(max(0, int(math.floor((min(a[0], b[0], c[0]) - x0) / CS - .5))), min(W, int(math.ceil((max(a[0], b[0], c[0]) - x0) / CS + .5)))):
                for k in range(max(0, int(math.floor((min(a[2], b[2], c[2]) - z0) / CS - .5))), min(D, int(math.ceil((max(a[2], b[2], c[2]) - z0) / CS + .5)))):
                    x, z = x0 + (i + .5) * CS, z0 + (k + .5) * CS; u = ((b[2] - c[2]) * (x - c[0]) + (c[0] - b[0]) * (z - c[2])) / d; v = ((c[2] - a[2]) * (x - c[0]) + (a[0] - c[0]) * (z - c[2])) / d
                    if u < -1e-4 or v < -1e-4 or u + v > 1.0001: continue
                    h = u * a[1] + v * b[1] + (1 - u - v) * c[1]
                    dup = False
                    for q in range(nlev[i, k]):
                        if abs(lev[i, k, q] - h) < .06: lev[i, k, q] = max(lev[i, k, q], h); dup = True; break
                    if not dup and nlev[i, k] < lev.shape[2]: lev[i, k, nlev[i, k]] = h; nlev[i, k] += 1
        if floor == 2: continue
        n = int(max(math.sqrt(ux * ux + uy * uy + uz * uz), math.sqrt(vx * vx + vy * vy + vz * vz), math.sqrt((ux - vx) ** 2 + (uy - vy) ** 2 + (uz - vz) ** 2)) / .15) + 1
        for i in range(n + 1):
            for k in range(n + 1 - i):
                p, q = i / n, k / n; y = a[1] + uy * p + vy * q
                ix, iz = int(math.floor((a[0] + ux * p + vx * q - x0) / CS)), int(math.floor((a[2] + uz * p + vz * q - z0) / CS))
                if not (0 <= ix < W and 0 <= iz < D): continue
                iy = int(math.floor((y - yb[ix, iz]) / VH))
                if 0 <= iy < 63: occ[ix, iz] |= np.uint64(1) << np.uint64(iy)
@nb.njit(cache=True)
def walkable(occ, lev, nlev, seed, yb, W, D):
    """머리 위가 빈 디딜 면을 고르고, 바깥 지면(seed)에서 걸어 닿는 것만 남긴다."""
    K = lev.shape[2]; ok = np.zeros((W, D, K), nb.boolean); st = np.empty((W * D * 4, 3), np.int32); n = 0; hit = np.zeros((W, D, K), nb.boolean)
    for i in range(W):
        for k in range(D):
            for q in range(nlev[i, k]):
                h = lev[i, k, q]; free = yb[i, k] < h < yb[i, k] + 10
                for di in (-1, 0, 1):
                    for dk in (-1, 0, 1):
                        if not free or not (0 <= i + di < W and 0 <= k + dk < D): continue
                        y = yb[i + di, k + dk]; a = max(0, int(math.floor((h + LOW - y) / VH))); b = min(62, int(math.floor((h + HEAD - y) / VH)))
                        if b >= a and occ[i + di, k + dk] & (((np.uint64(1) << np.uint64(b - a + 1)) - np.uint64(1)) << np.uint64(a)): free = False
                ok[i, k, q] = free
                if free and seed[i, k, q] and n < len(st): hit[i, k, q] = True; st[n, 0] = i; st[n, 1] = k; st[n, 2] = q; n += 1
    while n:
        n -= 1; i, k, q = st[n, 0], st[n, 1], st[n, 2]; h = lev[i, k, q]
        for di, dk in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            a, b = i + di, k + dk
            if not (0 <= a < W and 0 <= b < D): continue
            for r in range(nlev[a, b]):
                if ok[a, b, r] and not hit[a, b, r] and abs(lev[a, b, r] - h) <= UP and n < len(st): hit[a, b, r] = True; st[n, 0] = a; st[n, 1] = b; st[n, 2] = r; n += 1
    return ok, hit
def leak(occ, lev, nlev, ok, seed, goal):
    """goal 칸까지의 첫 길(점검용)."""
    import collections
    W, D, K = ok.shape; q = collections.deque(map(tuple, np.argwhere(seed & ok))); par = {s: None for s in q}
    while q:
        s = q.popleft()
        if s[:2] == goal: r = [s]; \
            [r.append(par[r[-1]]) for _ in iter(lambda: par[r[-1]], None)]; return r
        for di, dk in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            a, b = s[0] + di, s[1] + dk
            if 0 <= a < W and 0 <= b < D:
                for r_ in range(nlev[a, b]):
                    t = (a, b, r_)
                    if ok[t] and t not in par and abs(lev[t] - lev[s]) <= UP: par[t] = s; q.append(t)
