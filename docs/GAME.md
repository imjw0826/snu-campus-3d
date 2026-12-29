# 관악 오픈월드 (작업 이름)

브라우저에서 바로 하는 관악캠퍼스 3인칭 오픈월드 게임. 서울대학교 공식 서비스가 아니며, 장르와 편의 기능 수준만 참고하고 이름·그림·소리·코드·데이터는 모두 우리 것이나 재배포가 허용된 것만 쓴다.

## 1. 이름 후보

| 이름 | 뜻 |
|---|---|
| **관악 한 바퀴** (추천) | 정문에서 공대까지 한 바퀴. 걷기·탈것·미션을 모두 담고, 누가 봐도 뜻을 안다. |
| **샤 로드** | 정문 조형물의 별명 '샤'와 길. 짧고 로고로 만들기 쉽다. |
| **자하, 오늘** | 자하연에서 시작하는 하루. 이야기 중심으로 갈 때 어울린다. |

정해질 때까지 화면에는 "관악 오픈월드"를 쓴다. 이름은 `dist/game/config.js` 한 곳에서 바꾼다.

## 2. 핵심 재미

1. **진짜 캠퍼스를 내 맘대로.** 실제 지형·길·건물 위에서 뛰고, 타고, 지름길을 찾는다. 고도 차 160m가 그대로 놀이가 된다.
2. **아는 사람은 웃고, 모르는 사람은 길을 익힌다.** 301동 등반, 셔틀 놓치기, 자하연 같은 생활 속 소재.
3. **30초 안에 시작, 5분이면 하나 끝.** 설치·가입 없음. 미션 하나는 3~5분.

사람을 해치거나 물건을 부수는 놀이는 넣지 않는다. 실패는 웃기고 가볍게, 곧바로 다시.

## 3. 주인공과 분위기

- **주인공:** 관악에 갓 도착한 새내기. 이름은 정하지 않고 '나'로 부른다. 짙은 솔잎색 바람막이에 살구색 배색, 등에는 산 능선 무늬, 크림색 책가방, 밝은 운동화. 학교 로고·교명 표기는 옷에 쓰지 않는다.
- **분위기:** 맑은 날의 캠퍼스. 재촉하지 않고, 화면은 차분하고, 농담은 짧게.
- **UI:** 기존 걷기 화면의 어두운 유리 표면, 연두 강조색(`--primary`), Pretendard/시스템 한글. 화면의 주인공은 캠퍼스다.
- **말투:** 짧은 존댓말. 버튼은 동사로.

## 4. 단계

| 단계 | 내용 | 담당 |
|---|---|---|
| 1. 기반 | 주인공, 카메라, 키보드·터치, 로딩, HUD, 일시정지, 모듈 로더 | A |
| 2. 놀 거리 | 월드 그래픽 / 탈것 / 지도·미션·동물 | B / C / D |
| 3. 통합 | 세 PR 합치기, 성능 맞추기, 첫 3분 다듬기 | A |
| 4. 살 붙이기 | 도감, 미니게임, 감정표현, 소리, 공유 링크 | 다음 지시 |

지금 하지 않는 것: 멀티플레이, 서버 저장, 건물 내부, 결제.

## 5. 성능·용량 예산

| | 데스크톱 | iPad·휴대폰 |
|---|---|---|
| 목표 프레임 | 60 | 30 이상 (iPad는 45 이상을 목표) |
| 렌더 비율 | 1.5 이하 | 1.25 이하, 느리면 0.8까지 |
| 기능 하나의 `update` | 1.5ms 이하 | 3ms 이하 |
| 기능 하나의 드로콜 | 40 이하 | 20 이하 |

- 시작 전 새로 받는 양은 기반 300KB 이하, 기능마다 1.5MB 이하(gzip/webp). 더 큰 것은 시작한 뒤 받는다.
- `update` 안에서 객체를 새로 만들지 않는다. 먼 것은 멈추고 숨긴다. 같은 모양은 인스턴싱한다.
- 가벼운 기기 여부는 `dist/device.js`의 `lite`로 판단한다. 새 광원은 추가하지 않는다(셰이더 전체가 다시 컴파일된다).

## 6. 구조

빌드 과정이 없다. `dist/`의 ES 모듈을 그대로 배포한다. three.js는 import map의 `three`를 쓴다.

```
dist/
  index.html app.js        첫 화면, 지도 보기, 둘러보기(기존)
  renderer.js walk.js …    월드와 둘러보기 (B)
  game/                    게임 기반 (A)
    config.js              이름, 문구, 켤 기능 목록
    main.js                게임 시작·일시정지·끝, 모듈 로더, ctx 만들기
    player.js character.js 이동·충돌 / 모델·동작
    camera.js input.js     카메라 / 키보드·터치
    hud.js game.css        HUD, 일시정지 메뉴
    world.js events.js     ctx.world / ctx.events
  features/<이름>/index.js  기능 하나 (C: vehicles, D: map, missions, animals)
```

기능의 그림·모형은 `dist/features/<이름>/` 안에 둔다. 기능 등록은 `dist/game/config.js`의 `FEATURES`에 이름 한 줄을 더하는 것으로 끝난다. 기능 하나가 오류를 내면 그 기능만 꺼지고 게임은 계속된다.

**혼자 시험하기:** 주소에 `?features=vehicles,map`을 붙이면 목록에 없는 기능도 켜진다. `?debug`는 프레임과 좌표를 보여 주고 `window.game`을 연다.

**버전 꼬리표:** 기존 파일은 `?v=20261225-d`처럼 꼬리표를 붙여 import한다. 기능에서 `surface.js`, `device.js` 등을 쓸 때도 **똑같은 꼬리표**를 붙인다. 다르면 같은 모듈이 두 벌 생겨 조명과 재질이 어긋난다. 꼬리표는 통합할 때 A가 한 번에 바꾼다.

## 7. 모듈 약속

```js
// dist/features/vehicles/index.js   이름이 vehicles면 createVehicles
export function createVehicles(ctx) {      // async 가능
  return { update(dt) {}, dispose() {} };  // dt는 초, 최대 0.05
}
```

일시정지 중에는 `update`가 불리지 않는다. `dispose`는 장면에 넣은 것, HUD, 이벤트 구독을 모두 지운다.

**좌표:** 미터. x 동쪽, z 남쪽, y 위. `heading`은 라디안이고 앞쪽은 `(sin(heading), 0, cos(heading))`이다. 모형은 +z를 앞으로 만든다.

### ctx

| 이름 | 내용 |
|---|---|
| `scene` | 월드의 `THREE.Scene`. 자기 `Group` 하나만 넣는다. |
| `camera` | 화면에 쓰는 `PerspectiveCamera`. 읽기 전용. 움직이려면 `player.ride`의 `view`를 쓴다. |
| `renderer` | `WebGLRenderer`. 읽기 전용. |
| `lite` | 휴대폰·태블릿이면 `true`. |

**`player`**

| 이름 | 내용 |
|---|---|
| `position` | `Vector3`. 발밑. 읽기 전용이며 옮기려면 `teleport`. |
| `heading`, `speed`, `grounded` | 향한 방향, m/s, 땅에 닿았는지 |
| `mode` | `'foot'` 또는 `'ride'` |
| `object` | 주인공의 `Object3D`. 물건을 붙일 때만 쓴다. |
| `teleport(x, z, heading?)` | 가까운 빈 곳으로 옮긴다. |
| `ride({ object, seat, pose, view })` | 탈것에 탄다. `object`를 매 프레임 따라간다. `seat`은 그 안의 `[x, y, z]`(엉덩이가 아니라 발밑 기준점), `pose`는 `'sit'`(의자)·`'ride'`(자전거)·`'stand'`(킥보드), `visible: false`면 숨김. `view`는 `{ distance, height, fov }`. |
| `leave(x?, z?)` | 내린다. 막힌 곳이면 옆 빈 곳을 찾는다. |
| `play(name)` | 짧은 동작. `'wave'`, `'cheer'`. 움직이면 끊긴다. |
| `push(vx, vz)` | 밀치기(동물 등). m/s. |

타는 동안 `player.position`은 탈것을 따라가므로 지도와 미션은 `position`만 보면 된다.

**`world`**

| 이름 | 내용 |
|---|---|
| `heightAt(x, z, y?)` | 발 디딜 높이. `y`를 주면 그 높이에서 닿는 계단·육교까지 본다. |
| `collides(x, z, radius, y?)` | 벽·나무·물·지도 끝에 막히면 `true` |
| `inside(x, z)` | 걸을 수 있는 구역 안인지 |
| `roads` | `[{ name, type, points: [[x, z]…], half, … }]` |
| `buildings` | `[{ id, number, name, center: [x, z], footprint, … }]` |
| `places` | `[{ id, name, kind, x, z, heading, building? }]` 문 앞·정문·자하연처럼 서 있을 수 있는 곳. `kind`는 `gate`·`building`·`landmark`·`bus` |
| `time` | `'day'`·`'sunset'`·`'night'` |

**`input`**

| 이름 | 내용 |
|---|---|
| `move` | `{ x, y }`. 오른쪽 +x, 앞 +y. 길이 0~1. 키보드·터치 공통. |
| `held(action)` / `pressed(action)` | 누르고 있는지 / 이번 프레임에 눌렀는지. `run` `jump` `use` `map` `camera` `horn` |
| `bind(action, codes)` | 새 동작에 키를 건다. `bind('horn', ['KeyH'])` |
| `touch` | 터치 조작을 보이는 중인지 |

키: WASD·방향키 이동, Shift 달리기, Space 점프/브레이크, **E 타기·말 걸기(`use`)**, M 지도, V 시점, Esc 일시정지. `use`는 직접 읽지 말고 아래 `hud.prompt`를 쓴다. 여러 기능이 한 번에 반응하는 일을 막는다.

**`hud`**

| 이름 | 내용 |
|---|---|
| `toast(text, { seconds })` | 잠깐 뜨는 알림 |
| `prompt({ text, distance, run })` | "E 타기" 같은 행동 하나. 터치에서는 버튼이 된다. 가장 가까운 것만 보인다. 돌려받은 객체의 `set({ text, distance, visible })`, `remove()`를 쓴다. |
| `slot(name)` | 기능이 채우는 빈 자리(`HTMLElement`). `map`(왼쪽 아래, 터치에서는 왼손 스틱을 피해 왼쪽 위), `objective`(왼쪽 위), `status`(가운데 아래) |
| `button({ id, label, icon, action })` | 터치 전용 버튼. `action`을 누른 것과 같다. `remove()`로 지운다. |
| `tab({ id, label, render(el), order })` | 일시정지 메뉴의 탭. 열릴 때 `render`, 닫힐 때 돌려준 함수를 부른다. |
| `openMenu(id)` / `closeMenu()` | 일시정지 메뉴 열기·닫기 |

**`events`**: `on(name, fn)`은 구독을 끊는 함수를 돌려준다. `emit(name, data)`.

| 이벤트 | 데이터 | 보내는 쪽 |
|---|---|---|
| `game:start` `game:pause` `game:resume` `game:exit` | | 기반 |
| `player:ride` `player:leave` | `{ object }` | 기반 |
| `time:change` | `{ time }` | 기반 |
| `vehicle:enter` `vehicle:exit` | `{ kind, id }` | vehicles |
| `route:set` `route:clear` `route:arrive` | `{ x, z, name }` | map |
| `mission:start` `mission:complete` `mission:fail` | `{ id }` | missions |

기능끼리는 서로 import하지 않고 이벤트로만 말한다.

## 8. 저장과 개인정보

진행 상황은 이 기기의 `localStorage`(`gwanak:` 접두어)에만 둔다. 서버로 보내는 것은 없다.

## 9. 출처

새 외부 에셋은 CC0·MIT·CC-BY 등 재배포 가능한 것만. 넣을 때 README와 일시정지 메뉴의 '정보' 탭(`config.js`의 `CREDITS`)에 이름·주소·라이선스를 함께 적는다.
