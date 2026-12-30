"""잎 그림: 큰 잎다발을 잘게 나눠 잔가지에 다시 붙인다. 2열 3행: 느티, 은행 / 솔, 잔잎 / 풀, 넓은 풀."""
from common import *
import cv2
from PIL import Image
R = np.random.default_rng(5); S = 512
lv = cv2.imread(REPO + 'dist/assets/look/leaves.webp'); a = cv2.resize(lv[:1024], (1024, 1024), interpolation=cv2.INTER_AREA).astype('f4') / 255; m = lv[1024:, :, :1].astype('f4') / 255; a = np.dstack([a.mean(2), m])
src = {n: a[y:y + S, x:x + S].copy() for n, (x, y) in dict(broad=(0, 0), ginkgo=(S, 0), pine=(0, S), small=(S, S)).items()}; src['small'][:20, :20] = 0; src['broad'][-14:, -14:] = 0; src['ginkgo'][-14:, :14] = 0; src['pine'][:14, -14:] = 0
def spray(s, n, scale, twigs, seed, keep=1.0):
    """잔가지 몇 갈래를 따라 작은 잎다발을 붙인다. 뒤(먼저 그린 것)는 어둡게."""
    r = np.random.default_rng(seed); K = 2; C = np.zeros((S * K, S * K, 2), 'f4'); pts = []
    for t in range(twigs):
        an = t / twigs * 6.283 + r.uniform(-.5, .5); l = r.uniform(.62, .86) * S * K / 2; bend = r.uniform(-.7, .7); p0 = np.array([S * K / 2] * 2, float); prev = p0
        for u in np.linspace(.12, 1, 9):
            q = p0 + l * u * np.array([math.cos(an + bend * u), math.sin(an + bend * u)]); cv2.line(C, tuple(prev.astype(int)), tuple(q.astype(int)), (.22, 1), max(2, int(9 * (1 - u) + 2))); pts.append((q, u, an + bend * u)); prev = q
            if u > .3 and r.random() < .75:  # 곁가지
                b = an + bend * u + r.choice([-1, 1]) * r.uniform(.6, 1.1); e = q + l * r.uniform(.16, .34) * np.array([math.cos(b), math.sin(b)]); cv2.line(C, tuple(q.astype(int)), tuple(e.astype(int)), (.22, 1), 2); pts += [(e, u, b), ((q + e) / 2, u, b)]
    for i in range(n):
        q, u, an = pts[r.integers(len(pts))]; k = scale * r.uniform(.75, 1.2); c = q + r.normal(0, .02 * S * K, 2); g = .62 + .5 * i / n + r.uniform(-.08, .08)
        M = cv2.getRotationMatrix2D((S / 2, S / 2), r.uniform(0, 360), k * K); M[:, 2] += c - S / 2; w = cv2.warpAffine(s, M, (S * K, S * K), flags=cv2.INTER_AREA); al = w[..., 1:]; C = C * (1 - al) + np.dstack([w[..., 0] * g, w[..., 1]]) * al
    C = cv2.resize(C, (S, S), interpolation=cv2.INTER_AREA); C[:3] = C[-3:] = 0; C[:, :3] = C[:, -3:] = 0; return C
def blades(n, h, w, seed, lean=.35):
    r = np.random.default_rng(seed); K = 3; C = np.zeros((S * K, S * K, 2), 'f4')
    for i in range(n):
        x0 = r.normal(.5, .17) * S * K; H = r.uniform(*h) * S * K; d = r.normal(0, lean) + (x0 / (S * K) - .5) * .9; u = np.linspace(0, 1, 14); x = x0 + d * H * u ** 1.9; y = S * K - H * (u - .16 * abs(d) * u ** 3); hw = r.uniform(*w) * K * (1 - u ** 2.2) + .8; P = np.r_[np.c_[x - hw, y], np.c_[x + hw, y][::-1]].astype('i4'); g = .30 + .32 * i / n + r.uniform(-.06, .10)
        cv2.fillPoly(C, [P], (g, 1), cv2.LINE_AA)
    C = cv2.resize(C, (S, S), interpolation=cv2.INTER_AREA); C[..., 0] *= np.linspace(1.12, .62, S)[:, None]; C[:3] = 0; C[:, :3] = C[:, -3:] = 0; return C
cells = [[spray(src['small'], 40, .165, 7, 1), spray(src['ginkgo'], 44, .15, 7, 2)], [spray(src['pine'], 26, .27, 7, 3), spray(src['small'], 52, .15, 8, 4)], [blades(110, (.35, .97), (2.2, 4.2), 5), blades(46, (.3, .9), (4, 9), 6, .6)]]
A = np.vstack([np.hstack(r) for r in cells]); g, al = A[..., 0], A[..., 1]
f = cv2.GaussianBlur(g * al, (0, 0), 9) / (cv2.GaussianBlur(al, (0, 0), 9) + 1e-4); g = np.where(al > .02, g, f)  # 투명한 곳에도 잎 밝기를 번지게 해 가장자리 테를 없앤다
mean = [g[y * S:y * S + S, x * S:x * S + S][al[y * S:y * S + S, x * S:x * S + S] > .5].mean() for y in range(3) for x in range(2)]; print('밝기', np.round(mean, 2), '덮인 넓이', [round(float((al[y * S:y * S + S, x * S:x * S + S] > .5).mean()), 2) for y in range(3) for x in range(2)])
for y in range(3):
    for x in range(2): c = np.s_[y * S:y * S + S, x * S:x * S + S]; g[c] = g[c] / mean[y * 2 + x] * .5
out = (np.clip(np.dstack([g, g, g, al]), 0, 1) * 255).astype('u1'); Image.fromarray(out).save(OUT + 'tex/leaves.webp', quality=62, alpha_quality=60, method=6); print(os.path.getsize(OUT + 'tex/leaves.webp') // 1024, 'KB')
b = out[..., :3] * (out[..., 3:] / 255.) + np.array([190, 120, 190]) * (1 - out[..., 3:] / 255.); cv2.imwrite('/tmp/lv.jpg', b.astype('u1'))
