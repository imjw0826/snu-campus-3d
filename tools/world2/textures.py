"""Poly Haven(CC0) 재질을 층 배열용 띠로 묶고, 하늘을 만든다."""
from common import *
import cv2
T = W + 'tex/'; O = OUT + 'tex/'; os.makedirs(O, exist_ok=True)
NAMES = ['asphalt_04', 'concrete_pavement_02', 'granite_tile_04', 'herringbone_pavement', 'pavement_05', 'leafy_grass', 'forest_leaves_03', 'gravelly_sand', 'japanese_stone_wall', 'concrete_wall_008', 'gravel_stones']
for S, q in ((512, 80), (1024, 78)):
    A, B = [], []
    for n in NAMES:
        d = cv2.imread(T + n + '_diff.jpg').astype(np.float32) / 255; lin = d ** 2.2; m = lin.reshape(-1, 3).mean(0); big = cv2.resize(cv2.GaussianBlur(np.tile(cv2.resize(lin, (128, 128), interpolation=cv2.INTER_AREA), (3, 3, 1)), (0, 0), 21)[128:256, 128:256], (1024, 1024))
        r = lin / (big * .75 + m * .25); r = cv2.resize(r, (S, S), interpolation=cv2.INTER_AREA); A.append(np.clip(r * .32, 0, 1) ** (1 / 2.2) * 255)  # 평균을 1로 맞춘 무늬. 색은 셰이더의 색조가 정한다
        nm = cv2.resize(cv2.imread(T + n + '_nor_gl.jpg'), (S, S), interpolation=cv2.INTER_AREA); ro = cv2.resize(cv2.imread(T + n + '_rough.jpg', 0), (S, S), interpolation=cv2.INTER_AREA); B.append(np.dstack([ro, nm[..., 1], nm[..., 2]]))
    cv2.imwrite(O + f'albedo{S}.webp', np.concatenate(A).astype(np.uint8), [cv2.IMWRITE_WEBP_QUALITY, q]); cv2.imwrite(O + f'normal{S}.webp', np.concatenate(B), [cv2.IMWRITE_WEBP_QUALITY, q])
sky = cv2.imread(T + 'kloofendal_48d_partly_cloudy_puresky.hdr', cv2.IMREAD_UNCHANGED); h = sky.shape[0] // 2; up = sky[:h + 24]
up = up * 1.0; cv2.imwrite(O + 'sky.webp', np.clip(up / (up + .8), 0, 1) ** (1 / 2.2) * 255, [cv2.IMWRITE_WEBP_QUALITY, 88])
lv = cv2.imread(REPO + 'dist/assets/look/leaves.webp'); print(lv.shape); c, m = lv[:1024], lv[1024:]
rgba = np.dstack([c, m[..., 0]]); cv2.imwrite(O + 'leaves.webp', cv2.resize(rgba, (1024, 1024)), [cv2.IMWRITE_WEBP_QUALITY, 86])
for f in sorted(os.listdir(O)): print(f, os.path.getsize(O + f) // 1024, 'KB')
