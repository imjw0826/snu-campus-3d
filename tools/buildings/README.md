# 관악캠퍼스 건물

저장소 루트에서 실행합니다. 재생성은 Python 3.11 이상이 필요합니다.

```sh
python3 -m venv .venv
.venv/bin/python -m pip install 'numpy>=2,<3' 'shapely>=2.1,<3' 'mapbox-earcut>=2,<3'
.venv/bin/python tools/buildings/build.py
npm install --prefix tools/buildings --no-save --no-package-lock three@0.180.0
python3 -m http.server 8741 --bind 127.0.0.1
```

[건물 비교](http://127.0.0.1:8741/tools/buildings/)에서 동 번호나 이름으로 검색합니다. 사진은 기존 보관 파일을 읽습니다. 주변 보기는 출입구 고도 차만 적용하고 지면은 평면으로 표시합니다.

`dist/world2/buildings/manifest.json`의 `origin`은 37.46°N 126.952°E 기준 동·남 방향 미터 좌표이고 `entrance`는 모델 내부 상대 좌표입니다. 지형에서 `origin + entrance`의 고도를 읽어 모델의 y 위치에 적용합니다. 원거리에서는 같은 이름의 `lod/` 파일을 사용합니다. Three.js GLTFLoader에서 KHR_mesh_quantization과 EXT_mesh_gpu_instancing을 사용합니다.

윤곽과 출입구는 기존 `campus` 자료에 기반합니다. 정확한 실측 자료가 없는 층수, 재료, 연결 높이, 출입구 선택과 보이지 않는 면은 추정입니다. 지도 자료 © [OpenStreetMap contributors](https://www.openstreetmap.org/copyright) (ODbL), [Overture Maps](https://overturemaps.org/).

`doors`에는 보관 사진에서 위치를 식별한 문턱만 GLB 원점 기준 미터 단위로 기록합니다. 사진과 지도 또는 모델을 대조한 추정 좌표이며 빈 배열은 미확인입니다. 고도 기준은 계속 `entrance`를 사용합니다. 재질 변경 시 통합 화면은 `tools/world2`에서 다시 번들합니다.

303동은 OSM 주차장 부지 [way 424912282](https://www.openstreetmap.org/way/424912282)와 Copernicus Sentinel-2의 2019년·2026년 비교를 바탕으로 전달받은 추정 윤곽입니다. 날개 경계는 5~10m 오차가 예상됩니다. 기준 고도는 190.5m이며 동쪽 아래층과 데크층 문 위치는 각각 월드 (x, z) = (-14, 1060), (-14, 1068), 상대 y = -6m, 0m로 추정했습니다. 데크와 다리는 지형에서 제공합니다.
