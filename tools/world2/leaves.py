"""잎 그림을 처음부터 그린다. 잔가지를 따라 잎을 한 장씩 어긋나게 붙인 가지 한 폭. 2열 3행: 느티, 은행 / 솔, 벚(잔잎) / 풀, 넓은 풀.
밝기만 담는다(색은 앱의 색조): 잎맥, 앞뒤 그늘, 볕 받은 끝."""
from common import *
import cv2
from PIL import Image
S, K = 512, 3; N = S * K
def leaf(C, p, an, L, w, g, tip=1.0, fold=.0):
    """잎 한 장: 밑은 둥글고 끝은 뾰족. 가운데 맥을 경계로 한쪽이 조금 어둡다."""
    t = np.linspace(0, 1, 9); hw = w * np.sin(np.pi * t ** .78) ** .85 * (1 - .25 * t * tip); d = np.array([math.cos(an), math.sin(an)]); n = np.array([-d[1], d[0]]); bend = fold * t[:, None] ** 2 * L * n
    m = p + d * (t * L)[:, None] + bend; a, b = m + n * hw[:, None], m - n * hw[:, None]
    for q, k in ((a, 1.0), (b, .80)): cv2.fillPoly(C, [np.r_[m, q[::-1]].astype('i4')], (g * k, 1), cv2.LINE_AA)
    cv2.polylines(C, [m.astype('i4')], False, (g * 1.18, 1), 1, cv2.LINE_AA)
def fan(C, p, an, L, g):
    a = an + np.linspace(-.95, .95, 11); r = L * (1 - .07 * np.cos(np.linspace(0, 25, 11))); r[5] *= .84; q = p + L * .35 * np.array([math.cos(an), math.sin(an)]); cv2.line(C, tuple(p.astype(int)), tuple(q.astype(int)), (g * .8, 1), 3, cv2.LINE_AA)
    P = q + np.c_[np.cos(a) * r, np.sin(a) * r]; cv2.fillPoly(C, [np.r_[[q], P].astype('i4')], (g, 1), cv2.LINE_AA)
    for e in P[1::2]: cv2.line(C, tuple(q.astype(int)), tuple(e.astype(int)), (g * .86, 1), 1, cv2.LINE_AA)
def spray(kind, seed, twigs, L, w, step):
    """아래 가운데에서 위로 퍼지는 가지 한 폭. 가지마다 곁가지, 곁가지마다 잎이 어긋난다."""
    r = np.random.default_rng(seed); Q = N * 7 // 4; X = Q // 2; C = np.zeros((Q, Q, 2), 'f4'); T = []
    def twig(p, an, l, lev, z):
        n = max(3, int(l / (step * N))); q = p.copy(); a = an; pts = [p.copy()]; bend = r.uniform(-.05, .05)
        for i in range(n): a += bend + r.normal(0, .06); q = q + l / n * np.array([math.cos(a), math.sin(a)]); pts.append(q.copy())
        T.append((pts, an, lev, z))
        if lev < 2:
            for i in range(1, n):
                if r.random() < (.62 if lev == 0 else .22): twig(pts[i], an + (1 if i % 2 else -1) * r.uniform(.40, .85), l * (r.uniform(.42, .72) if lev == 0 else .42) * (1 - .45 * i / n), lev + 1, z + r.uniform(-.2, .3))
    for t in range(twigs): twig(np.array([X, Q * .97]), -math.pi / 2 + (t - (twigs - 1) / 2) * 1.18 / max(1, twigs - 1) + r.uniform(-.08, .08), N * r.uniform(.68, .84) * (1 - .24 * abs(t - (twigs - 1) / 2)), 0, t * .1)
    for pts, an, lev, z in sorted(T, key=lambda q: q[3] + r.uniform(0, .5)):
        cv2.polylines(C, [np.array(pts).astype('i4')], False, (.30, 1), {0: 6, 1: 4, 2: 2}[lev], cv2.LINE_AA); base = r.uniform(.42, .92)
        for i, p in enumerate(pts[(2 if lev == 0 else 1):]):
            for s in ((-1, 1) if kind != 'zel' else ((1,) if i % 2 else (-1,)) + ((-1,) if i % 2 else (1,))):
                if r.random() < .07: continue
                a = an + s * r.uniform(.65, 1.15); g = np.clip(base + r.normal(0, .11), .2, 1.1); l = L * N * r.uniform(.72, 1.15) * (1 - .25 * (lev == 2))
                if kind == 'gink': fan(C, p, a, l, g)
                elif kind == 'pine':
                    for _ in range(9): b = an + r.uniform(-1.25, 1.25); e = p + l * r.uniform(.75, 1.1) * np.array([math.cos(b), math.sin(b)]); cv2.line(C, tuple(p.astype(int)), tuple(e.astype(int)), (g * r.uniform(.7, 1.1), 1), 3, cv2.LINE_AA)
                else: leaf(C, p, a, l, w * N * r.uniform(.8, 1.1) * (r.uniform(.45, 1)), g, fold=r.uniform(-.18, .18))
        if kind not in ('pine', 'gink'): leaf(C, pts[-1], an, L * N, w * N * .8, min(1.1, base * 1.1))
    ys, xs = np.where(C[..., 1] > .1); e = int(max(abs(xs - X).max(), (Q * .97 - ys.min()) / 1.94)) + 6; b = min(Q, int(Q * .97 + e * .06)); C = C[b - 2 * e:b, X - e:X + e]; print(kind, round(2 * e / N, 2))  # 가지 끝이 칸 밖에서 잘리지 않게 맞춘다
    C = cv2.resize(np.clip(C, 0, 1.2), (S, S), interpolation=cv2.INTER_AREA); C[:3] = C[-3:] = 0; C[:, :3] = C[:, -3:] = 0; return C
def blades(n, h, w, seed, lean=.35):
    r = np.random.default_rng(seed); C = np.zeros((N, N, 2), 'f4')
    for i in range(n):
        x0 = r.normal(.5, .17) * N; H = r.uniform(*h) * N; d = r.normal(0, lean) + (x0 / N - .5) * .9; u = np.linspace(0, 1, 14); x = x0 + d * H * u ** 1.9; y = N - H * (u - .16 * abs(d) * u ** 3); hw = r.uniform(*w) * K * (1 - u ** 2.2) + .8; P = np.r_[np.c_[x - hw, y], np.c_[x + hw, y][::-1]].astype('i4'); g = .30 + .32 * i / n + r.uniform(-.06, .10)
        cv2.fillPoly(C, [P], (g, 1), cv2.LINE_AA)
    C = cv2.resize(C, (S, S), interpolation=cv2.INTER_AREA); C[..., 0] *= np.linspace(1.12, .62, S)[:, None]; C[:3] = 0; C[:, :3] = C[:, -3:] = 0; return C
cells = [[spray('zel', 1, 3, .062, .0135, .034), spray('gink', 2, 3, .048, 0, .052)], [spray('pine', 3, 3, .10, 0, .045), spray('oval', 4, 3, .074, .0175, .042)], [blades(110, (.35, .97), (2.2, 4.2), 5), blades(46, (.3, .9), (4, 9), 6, .6)]]
A = np.vstack([np.hstack(r) for r in cells]); g, al = A[..., 0], A[..., 1]
f = cv2.GaussianBlur(g * al, (0, 0), 9) / (cv2.GaussianBlur(al, (0, 0), 9) + 1e-4); g = np.where(al > .02, g / np.maximum(al, .3) * np.maximum(al, .3), f)  # 투명한 곳에도 잎 밝기를 번지게 해 가장자리 테를 없앤다
mean = [g[y * S:y * S + S, x * S:x * S + S][al[y * S:y * S + S, x * S:x * S + S] > .5].mean() for y in range(3) for x in range(2)]; print('밝기', np.round(mean, 2), '덮인 넓이', [round(float((al[y * S:y * S + S, x * S:x * S + S] > .5).mean()), 2) for y in range(3) for x in range(2)])
for y in range(3):
    for x in range(2): c = np.s_[y * S:y * S + S, x * S:x * S + S]; g[c] = g[c] / mean[y * 2 + x] * .5
out = (np.clip(np.dstack([g, g, g, al]), 0, 1) * 255).astype('u1'); Image.fromarray(out).save(OUT + 'tex/leaves.webp', quality=52, alpha_quality=55, method=6); print(os.path.getsize(OUT + 'tex/leaves.webp') // 1024, 'KB')
b = out[..., :3] * (out[..., 3:] / 255.) + np.array([190, 120, 190]) * (1 - out[..., 3:] / 255.); cv2.imwrite('/tmp/lv.jpg', b.astype('u1'))
