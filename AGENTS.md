# 프로젝트 제작 기준

- 사용자 디자인 참고 이미지 `research/reference/design-reference.png`를 따른다. 밝은 중성 회색, 둥근 패널, 얕은 그림자, 녹색 강조색을 사용한다.
- 보관된 실제 사진을 직접 대조해 건물의 덩어리, 후퇴부, 돌출부, 빈 공간, 지붕, 층별 변화와 색상을 구현한다. 창 패턴만 바꾼 상자를 정밀 모델로 취급하지 않는다.
- 현재는 추가 사진 검색 없이 보관된 사진으로 작업한다. 사진이 부족해도 진행하되 보이지 않는 면과 치수는 추정으로 구분한다.
- 건물별 고유 특징을 살린다. 길과 가로수는 건물보다 단순하게 표현한다. 2D/3D, 검색, 사진 비교 기능을 유지한다.
- 사진은 `research/buildings/<동번호>/photos/`에 저장한다. 웹에서 표시할 사진은 독립 배포를 위해 `dist/assets/photos/`에 둔다.
- 2026-09-29 최신 사용자 지침: 프로젝트에는 참고 사진과 웹에서 3D 모델을 표현하는 데 필요한 부분만 둔다. JSON·MJS 파일, 검사 코드, 조사·감사·후보 원장, 분석 보고서, 정리 기록, 지도 재생성 도구를 만들지 않는다. 이전의 체크리스트·출처 JSON 작성 지침은 폐지한다.
- 실행에 필요한 지도·지형·프로파일·사진 연결 데이터는 `dist/data/map-data.js`에 둔다. 기존 화면의 지형 고도는 `campus.bareEarth`(Copernicus 기반 10m 격자)에 있고, 건물은 `dist/terrain.js`가 이 지형 위에 세운다. `campus.terrain`(예전 SRTM 격자)은 `tools/buildings`가 고도 비교에 쓰므로 바꾸지 않는다. 도로·땅 쓰임·식생 격자(`campus.vegetation`)·주변 건물(`context`)도 같은 파일에 있고, 사진 모형이 없는 건물의 외관·나무·도로 시설은 `dist/scenery.js`가 만든다. 거리 사진과 대조해 방위까지 맞춘 건물은 `dist/photo-models.js`(외곽선의 각 변이 실제 방위를 가진다), 정문은 `dist/gate.js`에 있다. 걷기 화면의 사진 재질은 `dist/surface.js`, 하늘·시간대는 `dist/look.js`, 사람·차·길바닥 흔적은 `dist/people.js`·`dist/traffic.js`·`dist/wear.js`가 맡는다. OSM 출입구·안내판·매장·시설물은 `dist/details.js`, 자동차 모양은 `dist/cars.js`에 있다. 사용자용 실행 안내와 이 제작 지침은 짧게 유지한다.
