"""공통 좌표와 입력. 원자료는 저장소 밖 작업 폴더(W2_WORK)에 둔다."""
import os, json, math, numpy as np
W = os.environ.get('W2_WORK', os.path.expanduser('~/snu-w2-work')) + '/'
REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))) + '/'
OUT = REPO + 'dist/world2/'
LAT0, LON0 = 37.46, 126.952
KX, KZ = 111320 * math.cos(math.radians(LAT0)), 110950
# 자세히 만드는 범위(미터)와 표고 격자 간격
X0, X1, Z0, Z1 = -640, 900, -1300, 1500
def xz(lon, lat): return (np.asarray(lon) - LON0) * KX, -(np.asarray(lat) - LAT0) * KZ
def lonlat(x, z): return LON0 + np.asarray(x) / KX, LAT0 - np.asarray(z) / KZ
def osm():
    out = json.load(open(W + 'raw/osm.json'))['elements']
    for e in out:
        for g in [e] + e.get('members', []):
            if g.get('geometry'):
                g['p'] = [xz(p['lon'], p['lat']) for p in g['geometry']]
                g['p'] = [(float(a), float(b)) for a, b in g['p']]
            elif 'lon' in g: g['p'] = [tuple(map(float, xz(g['lon'], g['lat'])))]
    return out
def campus():
    """건물 원본(campus.buildings). 옛 원점(126.9545, 37.458)에서 새 원점으로 옮긴다."""
    c = json.load(open(W + 'raw/campus.json'))
    kx, kz = 88365.69, 111132.02  # 같은 OSM 윤곽 221개로 맞춘 옛 축척
    def f(p): x, z = xz(c['origin'][0] + p[0] / kx, c['origin'][1] - p[1] / kz); return float(x), float(z)
    return c, f, (kx, kz)
