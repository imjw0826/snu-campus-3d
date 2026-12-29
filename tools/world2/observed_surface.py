# 사진·항공사진을 눈으로 보고 정한 면(추정). 좌표는 미터(원점 기준).
def KIND(t, e):
    s = t.get('sport', ''); f = t.get('surface', '')
    if s == 'soccer': return 'turf'
    if s in ('tennis',): return 'sand' if f in ('sand', '') else 'court'
    if s == 'baseball': return 'sand'
    return 'court'
PLAZA = [[(-343, -747), (-335, -757), (-312, -758), (-303, -750), (-299, -735), (-292, -640), (-302, -637), (-315, -655), (-333, -700), (-338, -734)]]  # 정문 광장
SAND = []
POND = {}
