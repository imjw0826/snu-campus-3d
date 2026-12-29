# 사진과 항공사진을 눈으로 보고 정한 보정값(추정). way id 기준.
WIDTH.update({})
DROP = set()        # 쓰지 않는 길
KEEP = set()        # layer가 음수지만 땅 위인 길
GROUNDED = set()    # bridge 태그가 있지만 지형 위에 두는 길
PASSAGE = set()     # 건물 밑 통과로(태그 누락)
ADD = []            # (점들, 폭, 종류, 태그)
LINED = set()       # lanes 태그가 없어도 중앙선을 긋는 길
