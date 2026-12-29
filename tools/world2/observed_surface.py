# 사진·항공사진을 눈으로 보고 정한 면(추정). 좌표는 미터(원점 기준).
def KIND(t, e):
    s = t.get('sport', ''); f = t.get('surface', '')
    if s == 'soccer': return 'turf'
    if s in ('tennis',): return 'sand' if f in ('sand', '') else 'court'
    if s == 'baseball': return 'sand'
    return 'court'
PLAZA = []
SAND = []
POND = {}
