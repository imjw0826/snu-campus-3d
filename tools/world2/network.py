"""OSM 길 → 이어진 도로망과 노드 높이. 표고면·표고점·경사 태그·계단 단수로 최적화한다."""
from common import *
import scipy.sparse as sp, scipy.sparse.linalg as sl, pickle, collections
from scipy.ndimage import map_coordinates
from scipy.spatial import cKDTree
from shapely.geometry import LineString, Polygon, Point, box
from shapely.ops import unary_union
from shapely import STRtree, prepare
import shapely
E = osm(); dem = np.load(W + 'dem.npz'); H = dem['H']; ST = float(dem['step']); dx, dz = float(dem['x0']), float(dem['z0'])
def base(p): p = np.atleast_2d(p); return map_coordinates(H, [(p[:, 1] - dz) / ST, (p[:, 0] - dx) / ST], order=1, mode='nearest')
c, f, _ = campus()
BLD = [dict(id=b['id'], number=b.get('number'), name=b['name'], parent=b.get('parent'), h=b['height'], poly=Polygon([f(p) for p in b['footprint']], [[f(p) for p in h] for h in b.get('holes', [])]).buffer(0)) for b in c['buildings']]

WALK = {'footway', 'path', 'steps', 'pedestrian', 'cycleway', 'track'}
def lanes(t):
    try: return int(t.get('lanes', 0))
    except ValueError: return 0
WIDTH = {}  # 사진·항공사진을 눈으로 보고 고친 폭: way id → m
exec(open(os.path.dirname(os.path.abspath(__file__)) + '/observed.py').read())
BLD = [b for b in BLD if b['id'] not in OPEN | SAME | UNDER | GONE] + [dict(id=b['id'], number=b['number'], name=b['name'], parent=None, h=b['h'], poly=unary_union([Polygon(q) for q in b['parts']]).buffer(.01)) for b in NEW]
for b in BLD:
    if b['id'] in GROW: b['poly'] = unary_union([b['poly'], Polygon(GROW[b['id']])]).buffer(.05).buffer(-.05)
for b in BLD:
    if b['id'] in CUTBACK: b['poly'] = b['poly'].difference(unary_union([Polygon(q) for q in CUTBACK[b['id']]]))
for b in BLD:
    if b['id'] in NAMED: b['number'], b['name'] = NAMED[b['id']]
TOP = [b for b in BLD if not b['parent']]
def width(e):
    t = e['tags']; h = t['highway']; n = lanes(t)
    if e['id'] in RETYPE: return RETYPE[e['id']][1]
    if e['id'] in WIDTH: return WIDTH[e['id']]
    if t.get('width'):
        try: return max(1.6, float(t['width'].split()[0]))
        except ValueError: pass
    if h == 'steps': return 3.0
    if h == 'path': return 1.7
    if h == 'footway': return 2.6 if t.get('footway') in ('sidewalk', 'crossing') else 2.6
    if h == 'pedestrian': return 6.0
    if h in ('cycleway', 'track'): return 3.0
    if n: return n * 3.15 + .6
    return {'service': {'parking_aisle': 5.5, 'driveway': 4.5}.get(t.get('service'), 6.0), 'residential': 6.0, 'living_street': 5.0, 'unclassified': 6.0, 'tertiary': 7.0, 'secondary': 13, 'primary': 13, 'trunk': 10, 'construction': 6}.get(h, 6.5 if h.endswith('_link') else 6.0)
WIDTH_SET = set(WIDTH)
region = box(X0 - 40, Z0 - 40, X1 + 40, Z1 + 40)
ways = []
for e in E:
    t = e.get('tags', {})
    if e['type'] != 'way' or 'highway' not in t or 'p' not in e or t.get('indoor') == 'yes' or e['id'] in DROP: continue
    if e['id'] in RETYPE: t = e['tags'] = {**t, 'highway': RETYPE[e['id']][0], **RETYPE[e['id']][2]}
    if t.get('area') == 'yes' and e['nodes'][0] == e['nodes'][-1]: continue
    h = t['highway']
    if h in ('construction', 'proposed', 'elevator', 'platform'): continue
    if t.get('tunnel') == 'yes' and h not in WALK and (h.startswith('trunk') or t.get('layer', '0') in ('-1', '-2', '-3')) and e['id'] not in KEEP: continue  # 지하 고속도로
    if e['id'] in TRIM: e['p'] = list(e['p'][:-1]) + [TRIM[e['id']]]
    for i_, q_ in EXTEND.get(e['id'], {}).items(): e['p'], e['nodes'] = ([*q_, *e['p']], [*[None] * len(q_), *e['nodes']]) if i_ == 0 else ([*e['p'], *q_], [*e['nodes'], *[None] * len(q_)])  # 길을 더 늘인다
    if e['id'] in SHIFT:  # 양 끝 마디는 두고 가운데만 옆으로 옮긴다
        q_, (dx_, dz_) = [tuple(q) for q in e['p']], SHIFT[e['id']]; a_, b_ = q_[0], q_[-1]; k_ = min(.25, 5 / LineString(q_).length); mid = [LineString(q_).interpolate(k_, normalized=True), *map(Point, q_[1:-1]), LineString(q_).interpolate(1 - k_, normalized=True)]
        e['p'] = [a_] + [(m.x + dx_, m.y + dz_) for m in mid] + [b_]; e['nodes'] = [e['nodes'][0], None, *e['nodes'][1:-1], None, e['nodes'][-1]]
    for i_, q_ in sorted(DETOUR.get(e['id'], {}).items(), reverse=True): e['p'] = [*e['p'][:i_], *q_, *e['p'][i_ + 1:]]; e['nodes'] = [*e['nodes'][:i_], *[None] * len(q_), *e['nodes'][i_ + 1:]]
    if not LineString(e['p']).intersects(region): continue
    ways.append(dict(id=e['id'], type=h, t=t, nodes=list(e['nodes']), p=[tuple(q) for q in e['p']], w=width(e), walk=h in WALK, bridge=t.get('bridge') not in (None, 'no') and e['id'] not in GROUNDED, passage=t.get('tunnel') == 'building_passage' or t.get('covered') == 'yes' or e['id'] in PASSAGE))
for i, (pts, w, typ, extra) in enumerate(ADD): ways.append(dict(id=-1000 - i, type=typ, t=dict(highway=typ, **extra), nodes=[None] * len(pts), p=[tuple(map(float, q)) for q in pts], w=w, walk=typ in WALK, bridge=bool(extra.get('bridge')), passage=bool(extra.get('passage'))))
# --- 보도가 차도에 먹히는 곳: 나란한 보도 가운데까지 거리로 차도 폭을 줄인다
_sd = [LineString(w['p']) for w in ways if w['walk'] and w['type'] == 'footway' and w['t'].get('footway') != 'crossing' and LineString(w['p']).length > 25]; _st = STRtree(_sd); narrowed = 0
for w in ways:
    if w['walk'] or w['bridge'] or w['w'] < 6 or w['id'] in WIDTH_SET: continue
    L = LineString(w['p']); d = []
    for s in np.arange(6, L.length - 5, 6):
        a, b, p = L.interpolate(s - 1), L.interpolate(s + 1), L.interpolate(s); t = np.array([b.x - a.x, b.y - a.y]); t /= np.hypot(*t) + 1e-9
        for j in _st.query(p.buffer(w['w'] / 2 + 1.6)):
            q = _sd[j]; u = q.interpolate(q.project(p)); v = np.array([u.x - p.x, u.y - p.y]); r = np.hypot(*v); u2 = q.interpolate(q.project(p) + 1); v2 = np.array([u2.x - u.x, u2.y - u.y])
            if 2.5 < r < w['w'] / 2 + 1.5 and abs(v @ t) < .3 * r and abs(v2 @ t) > .9 * (np.hypot(*v2) + 1e-9): d.append(r)
    if len(d) >= 4 and len(d) * 6 > .3 * L.length:
        n = max(2 * (np.percentile(d, 30) - 1.35), max(5.6, lanes(w['t']) * 2.75))
        if n < w['w'] - .3: w['w'] = float(n); narrowed += 1
print('narrowed roads', narrowed)
# --- 노드 정리: 추가한 길의 끝은 가장 가까운 기존 노드에 붙인다
nid = {}; 
for w in ways:
    for n, p in zip(w['nodes'], w['p']):
        if n is not None: nid[n] = p
fresh = -1
if any(None in w['nodes'] for w in ways):
    ks = list(nid); tr = cKDTree([nid[k] for k in ks])
    for w in ways:
        for i, n in enumerate(w['nodes']):
            if n is None:
                d, j = tr.query(w['p'][i])
                if d < 2.5: w['nodes'][i] = ks[j]; w['p'][i] = nid[ks[j]]
                else:
                    m = next((k for k in range(-2, fresh - 1, -1) if k in nid and math.dist(nid[k], w['p'][i]) < .6), None)
                    if m is None: fresh -= 1; m = fresh; nid[m] = w['p'][i]
                    w['nodes'][i] = m; w['p'][i] = nid[m]
# --- 끊긴 끝 잇기: 막다른 보행로 끝이 다른 길에서 가까우면(건물 사이를 지나지 않고) 연결선을 넣는다
deg = collections.Counter(n for w in ways for n in w['nodes']); 
btree = STRtree([b['poly'] for b in TOP])
lines = [LineString(w['p']) for w in ways]; ltree = STRtree(lines); joined = 0
for wi, w in list(enumerate(ways)):
    for end in (0, -1):
        n = w['nodes'][end]; p = w['p'][end]
        if deg[n] != 1 or not (X0 < p[0] < X1 and Z0 < p[1] < Z1) or w['bridge']: continue
        P = Point(p); best = None
        for j in ltree.query(P.buffer(9)):
            if j == wi or ways[j]['bridge']: continue
            L = lines[j]; d = L.distance(P)
            if d < 9 and (best is None or d < best[0]):
                q = L.interpolate(L.project(P)); s = LineString([p, (q.x, q.y)])
                if any(TOP[b]['poly'].intersection(s).length > .3 for b in btree.query(s)): continue
                best = (d, j, (q.x, q.y))
        if best and best[0] > .05:
            d, j, q = best; v = ways[j]
            k = min(range(len(v['p'])), key=lambda i: math.dist(v['p'][i], q))
            if math.dist(v['p'][k], q) < 1.2: m, q = v['nodes'][k], v['p'][k]
            else:
                s = lines[j].project(Point(q)); acc = 0
                for k in range(1, len(v['p'])):
                    acc += math.dist(v['p'][k - 1], v['p'][k])
                    if acc >= s: break
                fresh -= 1; m = fresh; nid[m] = q; v['nodes'].insert(k, m); v['p'].insert(k, q)
            if w['type'] != 'steps' and math.dist(p, q) < 9:
                (w['nodes'].append(m), w['p'].append(q)) if end == -1 else (w['nodes'].insert(0, m), w['p'].insert(0, q)); deg[m] += 1; deg[n] += 1; lines[wi] = LineString(w['p'])
            else: ways.append(dict(id=-5000 - joined, type='footway', t={'highway': 'footway'}, nodes=[n, m], p=[p, q], w=min(w['w'], 2.6), walk=True, bridge=False, passage=False)); deg[n] += 1; deg[m] += 1; lines.append(LineString([p, q]))
            joined += 1
# --- 현관 앞 길: 문 앞에 포장이 없으면 건물을 지나지 않는 가장 가까운 길까지 잇는다(추정)
_dm = np.load(W + 'dem.npz'); dem_ = lambda x, z: map_coordinates(_dm['H'], [[(z - float(_dm['z0'])) / 2.5], [(x - float(_dm['x0'])) / 2.5]], order=1, mode='nearest')[0]; linked, nolink = 0, []; near_ = lambda q: any(LineString(w['p']).distance(q) < w['w'] / 2 + .9 for w in ways if not w['bridge'] and w['type'] != 'path' and LineString(w['p']).distance(q) < 9)
import json as _js
MAN = _js.load(open(OUT + 'buildings/manifest.json'))
for m_ in MAN:  # 사진으로 확인한 문이 있으면 그 문으로 길을 잇는다
    d_ = m_.get('doors') or []; n_ = next((b['number'] for b in TOP if b['id'] == m_['id'].replace('way-', '').replace('relation-', 'r')), None)
    if d_ and n_ and n_ not in ENTRY: ENTRY[n_] = ((m_['origin']['x'] + d_[0]['x'], m_['origin']['z'] + d_[0]['z']), None)
for m_ in MAN:
    b = next((b for b in TOP if b['id'] == m_['id'].replace('way-', '').replace('relation-', 'r')), None)
    if b is None or not b['number']: continue
    e = Point(m_['origin']['x'] + m_['entrance']['x'], m_['origin']['z'] + m_['entrance']['z']); ap = None
    if b['number'] in ENTRY: e, ap = Point(ENTRY[b['number']][0]), ENTRY[b['number']][1]
    pg = b['poly'].buffer(.6); o = pg.exterior if hasattr(pg, 'exterior') else max(pg.geoms, key=lambda g: g.distance(e) * -1).exterior; f_ = o.interpolate(o.project(e)); d = np.array([f_.x - e.x, f_.y - e.y]); d /= np.hypot(*d) + 1e-9; a0 = (e.x + d[0] * 1.2, e.y + d[1] * 1.2); ap = tuple(ap or (e.x + d[0] * 3.4, e.y + d[1] * 3.4))
    if not (X0 < ap[0] < X1 and Z0 < ap[1] < Z1) or near_(Point(ap)): continue
    c_ = []
    for j, w in enumerate(ways):
        if w['bridge'] or w['type'] in ('steps', 'path') or not w['nodes']: continue
        L = LineString(w['p']); t_ = L.distance(Point(ap))
        if t_ < 45: q = L.interpolate(L.project(Point(ap))); c_.append((t_ + (6 if not w['walk'] else 0), j, (q.x, q.y)))
    for t_, j, q in sorted(c_):
        s = LineString([ap, q])
        if any(TOP[k]['poly'].buffer(.5).intersects(s) for k in btree.query(s.buffer(1))): continue
        if abs(float(dem_(*ap)) - float(dem_(*q))) > .8 + .2 * s.length: continue  # 비탈을 가로지르는 연결은 하지 않는다
        v = ways[j]; k = min(range(len(v['p'])), key=lambda i: math.dist(v['p'][i], q))
        if math.dist(v['p'][k], q) < 1.2: m, q = v['nodes'][k], v['p'][k]
        else:
            s, acc = LineString(v['p']).project(Point(q)), 0
            for k in range(1, len(v['p'])):
                acc += math.dist(v['p'][k - 1], v['p'][k])
                if acc >= s: break
            fresh -= 1; m = fresh; nid[m] = q; v['nodes'].insert(k, m); v['p'].insert(k, q)
        ns = []
        for r in (a0, ap): fresh -= 1; nid[fresh] = r; ns.append(fresh)
        ways.append(dict(id=-70000 - linked, type='footway', t={'highway': 'footway'}, nodes=ns + [m], p=[a0, ap, q], w=2.6, walk=True, bridge=False, passage=False)); linked += 1; break
    else: nolink.append(b['number'])
print('entrance links', linked, 'none', nolink)
# --- 외딴 조각: 지도에 이어지는 길이 빠진 곳은 건물을 피해 가장 가까운 길까지 잇는다(추정)
import networkx as nx
for cars_ in (False, True):
    for _ in range(12):
        g = nx.Graph(); W_ = [w for w in ways if not cars_ or not w['walk']]
        for w in W_: nx.add_path(g, w['nodes'])
        cc = sorted(nx.connected_components(g), key=len, reverse=True); new = 0
        for c_ in cc[1:]:
            mine = [w for w in W_ if w['nodes'][0] in c_]; rest = [w for w in W_ if w['nodes'][0] in cc[0] and not w['bridge']]
            if any(w['id'] in BUILT for w in mine) or not all(X0 < p[0] < X1 and Z0 < p[1] < Z1 for w in mine for p in w['p']): continue
            best = None
            for w in mine:
                for n, p in ((w['nodes'][0], w['p'][0]), (w['nodes'][-1], w['p'][-1])):
                    for v in rest:
                        for k, q in enumerate(v['p']):
                            d = math.dist(p, q)
                            if d < (35 if cars_ else 45) and (best is None or d < best[0]) and not any(TOP[b]['poly'].buffer(.8).intersection(LineString([p, q])).length > (.9 if d > 3 else 9) for b in btree.query(LineString([p, q]))): best = (d, n, p, v['nodes'][k], q)
            if best: ways.append(dict(id=-6000 - len(ways), type='service' if cars_ else 'footway', t={'highway': 'service' if cars_ else 'footway'}, nodes=[best[1], best[3]], p=[best[2], best[4]], w=4.5 if cars_ else 2.6, walk=not cars_, bridge=False, passage=False)); new += 1; print('linked', cars_, [round(v) for v in best[2] + best[4]], round(best[0], 1)); break
        if not new: break
for w in ways:  # 폭을 모르는 계단은 이어지는 보행로와 같은 폭으로 둔다
    if w['type'] != 'steps' or w['t'].get('width') or w['id'] < 0 or w['id'] in WIDTH or w['id'] in RETYPE: continue
    nb = [v['w'] for v in ways if v['walk'] and v['type'] != 'steps' and not v['bridge'] and {w['nodes'][0], w['nodes'][-1]} & set(v['nodes'])]; w['w'] = min(3.0, max(nb)) if nb else 2.6
    w['w'] = max(w['w'], 1.8)
print('ways', len(ways), 'joined ends', joined)
# --- 곡선화: 차도의 꺾인 점을 노드를 지나는 centripetal Catmull-Rom으로 잇는다
def curve(P, on, step=3.0):
    P = np.array(P, float); out = [tuple(P[0])]; idx = [0]
    for i in range(len(P) - 1):
        a, b = P[i], P[i + 1]; L = np.hypot(*(b - a)); n = max(1, int(math.ceil(L / step)))
        ta = P[i - 1] if i and on else 2 * a - b; tb = P[i + 2] if i + 2 < len(P) and on else 2 * b - a
        def ang(u, v): u, v = u / (np.hypot(*u) + 1e-9), v / (np.hypot(*v) + 1e-9); return u @ v
        ma = (b - ta) / (np.hypot(*(b - ta)) + 1e-9) * L if on and ang(a - ta, b - a) > .5 else b - a; mb = (tb - a) / (np.hypot(*(tb - a)) + 1e-9) * L if on and ang(b - a, tb - b) > .5 else b - a
        for k in range(1, n + 1):
            s = k / n; q = (2 * s**3 - 3 * s**2 + 1) * a + (s**3 - 2 * s**2 + s) * ma + (3 * s**2 - 2 * s**3) * b + (s**3 - s**2) * mb if on else a + (b - a) * s
            out.append((float(q[0]), float(q[1])))
        idx.append(len(out) - 1)
    return out, idx
S = {}; pts = []; 
def sid(key, p):
    if key not in S: S[key] = len(pts); pts.append(p)
    return S[key]
for w in ways:
    q, idx = curve(w['p'], not w['bridge'] and w['type'] not in ('steps',)); at = dict(zip(idx, w['nodes']))
    w['s'] = [sid(('n', at[i]) if i in at else ('w', w['id'], i), p) for i, p in enumerate(q)]; w['c'] = q
pts = np.array(pts); n = len(pts); hb = base(pts); print('samples', n)
# --- 차도 면(평면)과 보행로가 겹치는 표본은 차도 높이에 묶는다
seg, sw = [], []
for wi, w in enumerate(ways):
    if w['bridge']: continue
    for a, b in zip(w['s'], w['s'][1:]): seg.append((a, b)); sw.append(wi)
seg = np.array(seg); sw = np.array(sw); SL = shapely.linestrings(np.stack([pts[seg[:, 0]], pts[seg[:, 1]]], 1)); stree = STRtree(SL)
rowsA, rhs, wt = [], [], []
def eq(terms, r, wgt): rowsA.append(terms); rhs.append(r); wt.append(wgt)
grad = np.hypot(*np.gradient(H, ST)); gr = map_coordinates(grad, [(pts[:, 1] - dz) / ST, (pts[:, 0] - dx) / ST], order=1, mode='nearest')
free = np.zeros(n, bool); kind = np.full(n, 9)
for w in ways:
    r = 9 if w['bridge'] else 0 if not w['walk'] else 1 if w['type'] == 'pedestrian' else 2 if w['type'] in ('footway', 'cycleway') else 3
    for a in w['s']: kind[a] = min(kind[a], r)
    if w['bridge'] or w['t'].get('tunnel') == 'yes':
        for a in w['s'][1:-1]: free[a] = True
inb = np.zeros(n, bool); i, j = btree.query(shapely.points(pts), predicate='within'); inb[i] = True
for a in range(n):
    if free[a]: continue
    eq([(a, 1)], hb[a], (.02 if inb[a] else .12 / (1 + 6 * gr[a])) * (1.5 if kind[a] == 0 else 1))
for w in ways:
    s = w['s']; stiff = {0: 6, 1: 4, 2: 2.5, 3: 1.2}[0 if not w['walk'] else 1 if w['type'] == 'pedestrian' else 2 if w['type'] in ('footway', 'cycleway') else 3]
    if w['type'] == 'steps' or w['bridge']: stiff = 8
    for a, b, d in zip(s, s[1:], s[2:]):
        l1, l2 = np.hypot(*(pts[b] - pts[a])), np.hypot(*(pts[d] - pts[b]))
        if l1 > .05 and l2 > .05: m = (l1 + l2) / 2; eq([(a, 3 / l1), (b, -3 / l1 - 3 / l2), (d, 3 / l2)], 0, stiff * 3 / m if m > 1 else stiff)
    for a, b in zip(s, s[1:]): 
        l = max(.3, np.hypot(*(pts[b] - pts[a]))); eq([(a, 1 / l), (b, -1 / l)], 0, .15 if w['type'] != 'steps' else .02)
    inc = w['t'].get('incline', '')
    try: g = float(inc.strip('%')) / (100 if '%' in inc else 1)
    except ValueError: g = None
    if g and abs(g) <= .3:  # 진행 방향 부호가 표고면과 어긋난 태그는 버린다
        L = LineString(w['c']).length; rise = hb[s[-1]] - hb[s[0]]
        if L > 8 and rise * g > 0 and abs(abs(rise / L) - abs(g)) < .06:
            for a, b in zip(s, s[1:]):
                l = np.hypot(*(pts[b] - pts[a]))
                if l > .3: eq([(b, 1 / l), (a, -1 / l)], g, 1.2)
    if w['type'] == 'steps' and w['t'].get('step_count', '').isdigit():
        k = int(w['t']['step_count']) * .155; sg = np.sign(hb[s[-1]] - hb[s[0]]) or 1; eq([(s[-1], 1), (s[0], -1)], sg * k, .8)
# 표고점(도로 위 측량값)
sp_ = dem['spots']; i, d = stree.query_nearest(shapely.points(sp_[:, :2]), return_distance=True, all_matches=False); used = 0
for a, dist in zip(i.T, d):
    q = sp_[a[0]]; sgm = seg[a[1]]
    if dist > 5 or ways[sw[a[1]]]['type'] == 'steps': continue
    t = np.clip(SL[a[1]].project(Point(q[:2])) / max(SL[a[1]].length, .01), 0, 1)
    if abs(q[2] - ((1 - t) * hb[sgm[0]] + t * hb[sgm[1]])) > 3: continue
    eq([(sgm[0], 1 - t), (sgm[1], t)], q[2], 6); used += 1
room = []  # 건물 밑 통로의 바닥은 건물 바닥과 천장 아래 2.5m 사이에 둔다
for b in TOP:
    if b['id'] not in LEVEL: continue
    lo, c_ = LEVEL[b['id']]; pg = b['poly'].buffer(2.5)
    for w in ways:
        if w['bridge'] or (w['id'] == 481915891 and b['id'] != '482207537'): continue
        L_ = LineString(w['c']).intersection(b['poly'])
        if L_.is_empty or L_.length < 1.4: continue
        room += [(a, lo, lo + c_ - 2.5) for a in w['s'] if pg.contains(Point(pts[a])) and abs(hb[a] - lo) < 5.6]
walkable = {a for w in ways if w['type'] != 'steps' and not w['bridge'] for a in w['s']}
WK = np.array(list(walkable)); WP = np.asarray(pts)[WK]; inside = lambda g: WK[shapely.contains_xy(g, WP[:, 0], WP[:, 1])].tolist()  # 다각형 안의 길 노드
for name, pg, y in FLAT:
    pg = Polygon(pg).buffer(.4); q = inside(pg); print('flat', name, len(q)); room = [r_ for r_ in room if r_[0] not in q] + [(a, y, y) for a in q]
    for a in q: eq([(a, 1)], y, 8)
for p_, y in PIN: a = int(np.argmin(np.hypot(*(pts - p_).T))); eq([(a, 1)], y, 8); room.append((a, y, y))
for q_ in ():  pass
# --- 문 앞 마당: 문턱 높이로 평평한 5m×4.5m. 단을 둔 문, 이미 정한 마당·계단 옆은 뺀다
_flat = unary_union([Polygon(p).buffer(0) for _, p, _ in FLAT] + [Polygon(p).buffer(0) for p, _ in TIMBER]).buffer(5); _stp = unary_union([LineString(w['c']).buffer(w['w'] / 2 + 1.2) for w in ways if w['type'] == 'steps' or w['bridge']]); _car = unary_union([LineString(w['c']).buffer(w['w'] / 2 + .6) for w in ways if not w['walk'] and not w['bridge']]); pads = []; _bu = unary_union([b['poly'] for b in TOP])
for m_ in _js.load(open(OUT + 'buildings/manifest.json')):
    b = next((b for b in TOP if b['id'] == m_['id'].replace('way-', '').replace('relation-', 'r')), None)
    if b is None or not b['number'] or b['id'] in DATUM or b['id'] in LEVEL: continue
    dy_ = m_['doors'][0].get('y', 0) if m_.get('doors') else 0; run_ = dy_ / .16 * .32 + 1.2 if dy_ > .4 else 0  # 문 앞 계단이 나온 길이
    if dy_ > 2.5: continue
    e = Point(ENTRY[b['number']][0]) if b['number'] in ENTRY else Point(m_['origin']['x'] + m_['entrance']['x'], m_['origin']['z'] + m_['entrance']['z']); x_ = b['poly'].exterior if hasattr(b['poly'], 'exterior') else max(b['poly'].geoms, key=lambda g: g.area).exterior; s = x_.project(e); f_ = x_.interpolate(s)
    if e.distance(f_) > 4 or not (X0 + 10 < f_.x < X1 - 10 and Z0 + 10 < f_.y < Z1 - 10): continue
    a, c_ = x_.interpolate((s + .5) % x_.length), x_.interpolate((s - .5) % x_.length); t = np.array([a.x - c_.x, a.y - c_.y]); t /= np.hypot(*t) + 1e-9; n_ = np.array([t[1], -t[0]]); f0 = np.array([f_.x, f_.y])
    if _bu.contains(Point(*(f0 + n_ * .4))): n_ = -n_
    P_ = Polygon([f0 + t * u + n_ * v for u, v in ((-2.6, -.2), (2.6, -.2), (2.6, 4.6 + run_), (-2.6, 4.6 + run_))]).difference(_bu)
    if P_.intersects(_flat) or P_.intersects(_stp) or P_.intersection(_car).area > 1.5 or P_.area < 12 or P_.geom_type != 'Polygon': continue
    c2 = f0 + n_ * (3 + run_); o_ = inside(P_.buffer(1)); y = BASE[b['number']] - .02 if b['number'] in BASE else float(np.median(hb[o_])) if o_ else float(base(c2)[0]); pads.append((list(P_.exterior.coords), round(y, 2), b['number'])); q = inside(P_.buffer(.2)); room = [r_ for r_ in room if r_[0] not in q] + [(a, y, y) for a in q]
    for a in q: eq([(a, 1)], y, 8)
# --- 문 앞 참: 모형에서 찾은 문마다 문턱 높이의 평평한 바닥을 둔다. 한 층 위의 문, 모형 계단이 있는 문, 이미 정한 마당은 뺀다
import doorway
DOORS = doorway.doors(OUT + 'buildings/', {b['id']: b['poly'] for b in TOP}); FLOORY = {}; aprons = []; _py = {n_: y_ + .02 for _, y_, n_ in pads}; _fl = unary_union([Polygon(p).buffer(0) for _, p, _ in FLAT] + [Polygon(p) for p, _, _ in pads] + [Polygon(p).buffer(0) for p, _ in TIMBER]).buffer(.05)
for b in TOP:
    y0 = DATUM.get(b['id'], LEVEL[b['id']][0] if b['id'] in LEVEL else BASE.get(b['number'], _py.get(b['number'])))
    if y0 is None: continue
    FLOORY[b['id']] = y0; done = Polygon()
    for p, n_, s in DOORS.get(b['id'], []):
        t = np.array([-n_[1], n_[0]]); c2 = p + n_ * 2; y = y0 + s - .02; o_ = inside(Point(*c2).buffer(3)); g_ = float(np.median(hb[o_])) if o_ else float(base(c2)[0])
        if abs(y - g_) > 1.0 or b['number'] in NOAPRON or not (X0 + 10 < p[0] < X1 - 10 and Z0 + 10 < p[1] < Z1 - 10): continue
        P_ = Polygon([p + t * u + n_ * v for u, v in ((-1.7, .05), (1.7, .05), (1.7, 2.1), (-1.7, 2.1))]).difference(unary_union([_bu, _fl, _stp, done]))
        for g in getattr(P_, 'geoms', [P_]):
            if g.geom_type != 'Polygon' or g.area < .8: continue
            aprons.append((list(g.exterior.coords), round(y, 2), b['number'])); q = inside(g.buffer(.3)); room = [r_ for r_ in room if r_[0] not in q] + [(a, y, y) for a in q]
            for a in q: eq([(a, 1)], y, 8)
        done = done.union(P_.buffer(.02))
for i, (p, y, n_) in enumerate(pads):  # 높이가 다른 이웃 문 앞 참 둘레는 마당을 물려 완만하게 잇는다
    q = Polygon(p)
    for a, ya, na in aprons:
        if na != n_ and abs(ya - y) > .12 and Polygon(a).distance(q) < min(4, abs(ya - y) / .1): q = q.difference(Polygon(a).buffer(min(4, abs(ya - y) / .1)))
    q = max(getattr(q, 'geoms', [q]), key=lambda g: g.area); pads[i] = (list(q.exterior.coords) if q.area > 1 else list(Polygon(p).centroid.buffer(.1).exterior.coords), y, n_)
print('door aprons', len(aprons), 'on road', [n_ for p, _, n_ in aprons if Polygon(p).intersection(_car).area > .5]); print('door pads', len(pads)); room = list(set(room)); print('passage nodes', len(room)); owner = {}
for wi, w in enumerate(ways):
    for a in w['s']: owner.setdefault(a, wi)
tied = 0; pi, si = stree.query(shapely.points(pts), predicate='dwithin', distance=14.0)
dist = shapely.distance(shapely.points(pts[pi]), SL[si]); best = {}
for a, s, d in zip(pi, si, dist):
    w = ways[sw[s]]; r = 0 if not w['walk'] else 1 if w['type'] == 'pedestrian' else 2 if w['type'] in ('footway', 'cycleway') else 3
    if a in seg[s] or free[a] or r > 2 or r > kind[a] or (r == kind[a] and (owner[a] == sw[s] or ways[owner[a]]['type'] == 'steps')) or w['type'] == 'steps' or abs(hb[a] - hb[seg[s][0]]) > 4: continue
    if d < (w['w'] / 2 + (1.4 if kind[a] == 3 else .3) if r < kind[a] else (w['w'] + ways[owner[a]]['w']) * .42) and (a not in best or d < best[a][1]): best[a] = (s, d)
side = set(a for w in ways if w['t'].get('footway') == 'sidewalk' for a in w['s'])
for a, s, d in sorted(zip(pi, si, dist), key=lambda q: q[2]):  # 차도 옆 보도는 차도와 나란히 간다
    w = ways[sw[s]]
    if a not in best and not w['walk'] and kind[a] in (1, 2) and d < w['w'] / 2 + (4.5 if a in side else 2.6) and not free[a] and abs(hb[a] - hb[seg[s][0]]) < 5: best[a] = (s, d + 100)
for a, (s, d) in best.items():
    u, v = seg[s]; t = np.clip(SL[s].project(Point(pts[a])) / max(SL[s].length, .01), 0, 1); eq([(a, 1), (u, t - 1), (v, -t)], 0, 5 if d < 100 else 2.5); tied += 1
r = [k for k, q in enumerate(rowsA) for _ in q]; cidx = [a for q in rowsA for a, _ in q]; v = [b for q in rowsA for _, b in q]
A = sp.csr_matrix((v, (r, cidx)), (len(rowsA), n)); wt = np.array(wt); rhs = np.array(rhs, float); extra = []
for it in range(6):
    WD = sp.diags(wt**2 if False else wt); K = (A.T @ WD @ A + sp.identity(n) * 1e-7).tocsc(); h = sl.spsolve(K, A.T @ (WD @ rhs))
    # 경사 한도: 차도 17%, 보행로 22%를 넘으면 그 구간을 한도로 당긴다
    A2, R2, W2 = [], [], []; over = 0
    for w in ways:
        lim = (.165 if lanes(w['t']) or w['type'] != 'service' else .21) if not w['walk'] else .16 if w['type'] == 'pedestrian' else .2 if w['type'] in ('footway', 'cycleway') else .75 if w['type'] == 'steps' else .55
        for a, b in zip(w['s'], w['s'][1:]):
            l = np.hypot(*(pts[b] - pts[a])); g = (h[b] - h[a]) / l if l > .3 else 0
            if abs(g) > lim: A2.append([(b, 1 / l), (a, -1 / l)]); R2.append(np.sign(g) * lim * .97); W2.append(25 * (it + 1)); over += 1
    for a, lo, hi in room:
        if not lo - .02 < h[a] < hi + .02: A2.append([(a, 1)]); R2.append(min(max(h[a], lo + .02), hi - .02) if hi > lo else lo); W2.append(400 * (it + 1)); over += 1
    print('iter', it, 'over limit', over)
    if not A2 or it == 5: break
    k0 = A.shape[0]; r = [k for k, q in enumerate(A2) for _ in q]; A = sp.vstack([A, sp.csr_matrix(([b for q in A2 for _, b in q], (r, [a for q in A2 for a, _ in q])), (len(A2), n))]).tocsr(); rhs = np.r_[rhs, R2]; wt = np.r_[wt, W2]
print('spots used', used, 'tied', tied, 'road-dem |d| median/95%', np.median(np.abs(h - hb)[kind == 0]), np.percentile(np.abs(h - hb)[kind == 0], 95))
for w in ways:
    w['h'] = [float(h[a]) for a in w['s']]
    if w['type'] == 'steps' and w['id'] > 0 and w['id'] not in RETYPE and w['w'] < 5 and abs(w['h'][-1] - w['h'][0]) < .085 * LineString(w['c']).length and max(w['h']) - min(w['h']) < .11 * LineString(w['c']).length: w['type'] = 'footway'; w['t'] = {**w['t'], 'highway': 'footway'}; print('완만한 계단은 길로', w['id'])  # 평지에 단이 판처럼 놓이지 않게 한다
    if w['type'] == 'steps' and max(w['h']) - min(w['h']) < .45: w['type'] = 'footway'  # 표고 자료에 높이차가 남지 않은 짧은 계단은 평평한 길로 둔다
pickle.dump(dict(pads=pads, aprons=aprons, doors=DOORS, floory=FLOORY, ways=ways, pts=pts, h=h, buildings=BLD), open(W + 'net.pkl', 'wb'))
