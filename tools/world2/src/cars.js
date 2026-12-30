import * as THREE from 'three';
import { FIELD, GLSL } from './field.js';
import { busText } from './signs.js';
// 세워 둔 차: 옆모습 다섯 가지를 매끈하게 이어 만들고, 창·문 틈·등화·번호판·휠은 셰이더에서 그린다
// [길이, 폭, 높이, 창 아랫선, 지붕선 (앞→뒤, 길이 비율 -.5~.5, 높이), 기둥 자리(x), 바퀴 자리(x), 바퀴 반지름]
const KIND = [
  { l: 4.62, w: 1.82, belt: .93, top: [[.5, .60], [.47, .70], [.40, .80], [.24, .93], [.215, .97], [.06, 1.38], [-.02, 1.44], [-.14, 1.42], [-.30, 1.10], [-.34, 1.03], [-.46, .98], [-.495, .84], [-.5, .70]], pil: [.62, -.32, -1.22], wh: [1.38, -1.36], r: .325 },
  { l: 4.60, w: 1.88, belt: 1.05, top: [[.5, .68], [.475, .84], [.41, .96], [.27, 1.05], [.25, 1.08], [.11, 1.56], [.02, 1.66], [-.25, 1.65], [-.40, 1.56], [-.465, 1.12], [-.49, .95], [-.5, .74]], pil: [.72, -.28, -1.24], wh: [1.36, -1.36], r: .36 },
  { l: 3.62, w: 1.62, belt: .95, top: [[.5, .62], [.475, .76], [.41, .88], [.31, .97], [.29, 1.0], [.13, 1.42], [.04, 1.50], [-.25, 1.48], [-.40, 1.38], [-.47, 1.0], [-.49, .86], [-.5, .66]], pil: [.66, -.22, -1.05], wh: [1.17, -1.17], r: .29 },
  { l: 5.05, w: 1.94, belt: 1.12, top: [[.5, .70], [.485, .92], [.43, 1.08], [.36, 1.18], [.345, 1.22], [.22, 1.82], [.16, 1.92], [-.40, 1.92], [-.475, 1.84], [-.49, 1.15], [-.5, .72]], pil: [1.0, -.18, -1.42], wh: [1.56, -1.52], r: .345 },
  { l: 4.25, w: 1.79, belt: .95, top: [[.5, .60], [.475, .72], [.41, .84], [.27, .95], [.25, .98], [.08, 1.39], [0, 1.45], [-.24, 1.42], [-.40, 1.22], [-.47, .98], [-.49, .86], [-.5, .68]], pil: [.62, -.30, -1.16], wh: [1.27, -1.27], r: .32 },
  { bus: 1, l: 10.9, w: 2.48, belt: 1.32, top: [[.5, 1.10], [.4985, 1.9], [.492, 2.7], [.478, 3.02], [.455, 3.12], [0, 3.14], [-.47, 3.12], [-.490, 3.0], [-.498, 2.6], [-.5, 1.1]], pil: [3.1, .2, -2.9], wh: [2.75, -2.75], r: .48 },
];
const PAINT = [[.78, .78, .76], [.045, .048, .055], [.42, .44, .46], [.72, .72, .71], [.16, .17, .185], [.050, .062, .085], [.80, .80, .78], [.30, .30, .29], [.045, .24, .10], [.70, .71, .70], [.050, .13, .36]]; // 8 초록 버스, 9 흰 셔틀, 10 파란 버스
function body(K) {
  const P = [], M = [], I = [], NS = 34, NP = 15, at = x => { const a = K.top; for (let i = 0; i < a.length - 1; i++) if (x <= a[i][0] && x >= a[i + 1][0]) { let t = (a[i][0] - x) / (a[i][0] - a[i + 1][0]); return a[i][1] + (a[i + 1][1] - a[i][1]) * t; } return a[a.length - 1][1]; }, top = x => (at(Math.min(.5, x + .012)) + 2 * at(x) + at(Math.max(-.5, x - .012))) / 4;
  for (let i = 0; i <= NS; i++) { const u = Math.sin((i / NS - .5) * Math.PI) * .5 * .35 + (i / NS - .5) * .65, x = -u, e = Math.abs(x) * 2, hw = K.w / 2 * (1 - .16 * Math.pow(e, 7) - .05 * Math.pow(e, 2)), y1 = top(x), lo = .19 + .13 * Math.pow(e, 14) + .05 * Math.pow(e, 4), belt = Math.min(K.belt, y1 - .035), cab = Math.max(0, y1 - belt - .035), rw = hw - Math.min(.27, cab * .52);
    const S = [[0, lo], [hw * .82, lo], [hw * .955, lo + .05], [hw * .99, lo + .16], [hw, lo + (belt - lo) * .55], [hw * .992, belt - .10], [hw * .965, belt - .015], [hw * .935, belt + .012]]; if (cab > .12) S.push([hw * .935 + (rw - hw * .935) * .5, belt + cab * .47], [rw + .02, belt + cab * .86], [rw - .04, y1 - .035], [rw - .13, y1 - .006], [rw * .6, y1 + .006], [rw * .3, y1 + .01], [0, y1 + .012]); else S.push([hw * .90, y1 - .018], [hw * .82, y1 - .004], [hw * .7, y1 + .002], [hw * .5, y1 + .006], [hw * .34, y1 + .009], [hw * .16, y1 + .011], [0, y1 + .012]);
    for (const s of [1, -1]) for (const [z, y] of S) { P.push(x * K.l, y, z * s); M.push(0, 0, 0); } }
  const R = NP * 2; for (let i = 0; i < NS; i++) for (const o of [0, NP]) for (let j = 0; j < NP - 1; j++) { const a = i * R + o + j, b = a + R; if (o) I.push(a, a + 1, b, b, a + 1, b + 1); else I.push(a, b, a + 1, b, b + 1, a + 1); }
  for (const e of [0, NS]) for (let j = 0; j < NP - 1; j++) { const a = e * R + j, b = a + NP; if (e) I.push(a, b, a + 1, b, b + 1, a + 1); else I.push(a, a + 1, b, b, a + 1, b + 1); }
  const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(P, 3)); g.setIndex(I); g.computeVertexNormals(); const N = Array.from(g.attributes.normal.array);
  for (const x of K.wh) for (const s of [1, -1]) { const z1 = s * (K.w / 2 + .004), z0 = s * (K.w / 2 - .2), n = 24, b = P.length / 3; // 바퀴: 접지면 둘레와 바깥 판
    for (let i = 0; i <= n; i++) { const a = i / n * 6.28319, c = Math.cos(a), t = Math.sin(a); for (const [z, r, nz] of [[z0, 1, 0], [z1 - s * .03, 1, 0], [z1, .93, s], [z1 - s * .012, 0, s]]) { P.push(x + c * r * K.r, K.r + t * r * K.r, z); N.push(nz ? 0 : c, nz ? 0 : t, nz); M.push(1, c * r, t * r); } }
    for (let i = 0; i < n; i++) for (let k = 0; k < 3; k++) { const a = b + i * 4 + k, c = a + 4; if (s > 0) I.push(a, a + 1, c, c, a + 1, c + 1); else I.push(a, c, a + 1, c, c + 1, a + 1); } }
  const lump = (cx, cy, cz, a, b, c, f) => { const o = P.length / 3; for (let i = 0; i <= 4; i++) for (let j = 0; j <= 6; j++) { const t = i / 4 * Math.PI, u = j / 6 * 6.28319, q = v => Math.sign(v) * Math.pow(Math.abs(v), .55), n = [Math.sin(t) * Math.cos(u), Math.cos(t), Math.sin(t) * Math.sin(u)]; P.push(cx + a * q(n[0]), cy + b * q(n[1]), cz + c * q(n[2])); N.push(...n); M.push(f, 0, 0); if (i < 4 && j < 6) { const k = o + i * 7 + j; I.push(k, k + 1, k + 7, k + 7, k + 1, k + 8); } } };
  if (!K.bus) for (const s of [1, -1]) { lump(K.pil[0] - .02, K.belt + .10, s * (K.w / 2 + .075), .055, .072, .105, .3); lump(K.pil[0] - .01, K.belt + .035, s * (K.w / 2 - .02), .035, .02, .07, .4); if (K.belt > 1 && K.belt < 1.1) lump(-.55, K.top[7][1] + .025, s * (K.w / 2 - .34), 1.0, .018, .02, .4); } // 옆거울과 지붕 막대
  else for (const s of [1, -1]) lump(K.l / 2 + .12, 2.25, s * (K.w / 2 + .04), .07, .20, .11, .4);
  const o = new THREE.BufferGeometry(); o.setAttribute('position', new THREE.Float32BufferAttribute(P, 3)); o.setAttribute('normal', new THREE.Float32BufferAttribute(N, 3)); o.setAttribute('part', new THREE.Float32BufferAttribute(M, 3)); o.setIndex(I); return o;
}
export function cars(scene, list, far) {
  const M4 = new THREE.Matrix4(), q = new THREE.Quaternion(), E = new THREE.Euler(0, 0, 0, 'YZX'), one = new THREE.Vector3(1, 1, 1), out = [];
  KIND.forEach((K, k) => {
    const L = list.filter(c => c[5] === k); if (!L.length) return; const m = new THREE.MeshStandardMaterial({ roughness: .3, metalness: 0, side: THREE.DoubleSide }), f = v => v.toFixed(3);
    m.onBeforeCompile = s => { Object.assign(s.uniforms, FIELD, { tBus: { value: K.bus ? busText() : null } });
      s.vertexShader = s.vertexShader.replace('#include <common>', '#include <common>\nattribute vec3 part; varying vec3 vP, vM, vNo;').replace('#include <begin_vertex>', '#include <begin_vertex>\nvP = position; vM = part; vNo = normal;');
      s.fragmentShader = s.fragmentShader.replace('#include <common>', '#include <common>\n' + GLSL + 'uniform sampler2D tBus; varying vec3 vP, vM, vNo; float gR, gMe; ' + `float da_( vec3 p ) { return min( length( p.xy - vec2( ${f(K.wh[0])}, ${f(K.r)} ) ), length( p.xy - vec2( ${f(K.wh[1])}, ${f(K.r)} ) ) ); }\n`).replace('#include <color_fragment>', `#include <color_fragment>
vec3 paint = diffuseColor.rgb, n0 = normalize( vNo ); gR = .24; gMe = .15; float az = abs( vP.z ), y = vP.y, x = vP.x, hl = ${f(K.l / 2)}, hw = ${f(K.w / 2)}, bl = ${f(K.belt)}, aa = fwidth( x ) + fwidth( y ) + .002; vec3 col = paint;
if ( vM.x > .5 ) { float r = length( vM.yz ), a = atan( vM.z, vM.y ), sp = abs( fract( a / 6.28319 * 5. ) - .5 ) * 2.; bool face = abs( n0.z ) > .5; col = vec3( .018 ); gR = .92; gMe = 0.; if ( face && r < .70 ) { float spoke = smoothstep( .42, .56, sp + .24 * ( .7 - r ) ); col = mix( vec3( .02 ), vec3( .42, .43, .44 ), max( max( spoke * step( .1, r ), step( .62, r ) ), step( r, .16 ) ) ); gR = .34; gMe = .8; } }
else if ( vM.x > .2 ) { col = vM.x > .35 ? vec3( .025 ) : paint; if ( vM.x < .35 && n0.x < -.75 ) { col = vec3( .30, .34, .37 ); gR = .06; gMe = .7; } else if ( vM.x > .35 ) gR = .6; }
else {
  bool bus = ${K.bus ? 'true' : 'false'}; float glass = 0., side = step( .52, abs( n0.z ) ); float top = ${f(Math.max(...K.top.map(t => t[1])))};
  if ( y > bl + .025 && y < top - .085 ) { float pil = min( min( abs( x - ( ${f(K.pil[0])} - ( y - bl ) * .55 ) ), abs( x - ${f(K.pil[1])} ) ), abs( x - ( ${f(K.pil[2])} + ( y - bl ) * .35 ) ) ); glass = side > .5 ? smoothstep( .028, .028 + aa, pil ) : step( abs( n0.y ), .93 ) * smoothstep( .05, .05 + aa, hw * .93 - ( y - bl ) * .42 - az ); }
  if ( bus ) { // 버스: 옆창 여섯 칸, 큰 앞창, 앞뒤 행선판, 앞문과 뒷문(오른쪽)
    float px_ = abs( fract( x / 1.46 + .2 ) - .5 ) * 1.46; glass = side > .5 ? step( 1.42, y ) * step( y, 2.52 ) * smoothstep( .03, .03 + aa, .73 - px_ ) * step( abs( x ), hl - .35 ) : step( x > 0. ? 1.05 : 1.55, y ) * step( y, 2.45 ) * step( az, hw - .12 );
    bool door = vP.z > 0. && ( abs( x - 4.45 ) < .55 || abs( x + .55 ) < .62 ) && side > .5; if ( door ) { float dx_ = min( abs( x - 4.45 ), abs( x + .55 ) ); glass = step( .55, y ) * step( y, 2.55 ) * smoothstep( .02, .02 + aa, dx_ ) * smoothstep( .02, .02 + aa, abs( dx_ - .57 ) ); }
    if ( side < .5 && y > 2.5 && y < 2.86 && az < .92 && abs( n0.y ) < .8 ) { glass = 0.; float row = paint.g > paint.b * 1.4 ? 0. : paint.b > paint.r * 1.5 ? 2. : 1.; vec2 u_ = vec2( .5 - vP.z * sign( x ) / 1.5, ( y - 2.53 ) / .30 ); paint = vec3( .012 ) + vec3( 1.15, .60, .10 ) * step( abs( u_.x - .5 ), .5 ) * step( abs( u_.y - .5 ), .5 ) * texture2D( tBus, vec2( u_.x, 1. - ( row * 80. + ( 1. - u_.y ) * 80. ) / 256. ) ).r; }
    else if ( side > .5 && abs( x - 3.0 * ( vP.z > 0. ? 1. : 1. ) ) < .62 && abs( y - 2.68 ) < .13 ) { glass = 0.; float row = paint.g > paint.b * 1.4 ? 0. : paint.b > paint.r * 1.5 ? 2. : 1.; vec2 u_ = vec2( .5 + ( x - 3.0 ) * sign( vP.z ) / 1.24, ( y - 2.55 ) / .26 ); paint = vec3( .012 ) + vec3( 1.15, .60, .10 ) * texture2D( tBus, vec2( u_.x, 1. - ( row * 80. + ( 1. - u_.y ) * 80. ) / 256. ) ).r; }
    else if ( y > .30 && y < .95 && glass < .5 ) paint = mix( paint, vec3( .74 ), step( .84, y ) ); col = paint; }
  if ( glass > .5 ) { col = bus ? vec3( .012, .015, .017 ) : vec3( .13, .15, .16 ) * ( .7 + .5 * smoothstep( bl, top, y ) ); gR = .06; gMe = bus ? 0. : .62; }
  else {
    float seam = 0.; if ( !bus && side > .5 && y > .30 && y < bl + .02 ) { float d = min( min( abs( x - ${f(K.pil[0] + .12)} ), abs( x - ${f(K.pil[1])} ) ), abs( x - ${f(K.pil[2] + .06)} ) ); seam = 1. - smoothstep( .002, .002 + aa, d ) * .9; float hd = min( abs( x - ${f(K.pil[1] + .15)} ), abs( x - ${f(K.pil[2] + .24)} ) ); if ( hd < .085 && abs( y - bl + .13 ) < .016 ) col = paint * .55 + .05; }
    if ( abs( n0.y ) > .7 && x > 0. ) seam = max( seam, 1. - smoothstep( .005, .005 + aa, abs( az - hw * .80 ) ) ); col *= 1. - .55 * seam;
    float da = min( length( vec2( x - ${f(K.wh[0])}, y - ${f(K.r)} ) ), length( vec2( x - ${f(K.wh[1])}, y - ${f(K.r)} ) ) ); if ( da < ${f(K.r + .03)} && az > hw * .6 ) { col = vec3( .012 ); gR = 1.; gMe = 0.; }
    if ( ! bus ) { // 창 둘레 고무, 뒷문 틈, 범퍼 이음, 아래 검은 띠, 뒷범퍼 반사판, 앰블럼
      if ( side > .5 && y > bl - .012 && y < bl + .034 && x > ${f(K.pil[2] - .1)} && x < ${f(K.pil[0] + .3)} ) { col = vec3( .02 ); gR = .4; }
      float back = step( .45, - n0.x ) * step( x, -hl + .5 ), front = step( .45, n0.x ) * step( hl - .5, x ), e_ = aa * .8 + .003;
      if ( back > .5 ) { float d_ = min( abs( y - .56 ) + step( hw * .74, az ), abs( az - hw * .74 - ( y - .56 ) * .02 ) + step( bl, y ) + step( y, .56 ) ); col *= 1. - .7 * ( 1. - smoothstep( .003, .003 + e_, d_ ) ); if ( y < .42 ) { col = vec3( .028 ); gR = .7; } if ( abs( y - .47 ) < .022 && az > hw * .55 && az < hw * .85 ) { col = vec3( .28, .015, .012 ); gR = .2; } if ( length( vec2( vP.z * .75, y - bl + .09 ) ) < .038 ) { col = vec3( .55 ); gMe = .8; gR = .25; } }
      if ( front > .5 ) { if ( y < .34 ) { col = vec3( .028 ); gR = .7; } if ( abs( y - .40 ) < .05 && az > hw * .62 && az < hw * .84 ) { col = vec3( .03 ); gR = .5; if ( length( vec2( az - hw * .73, y - .40 ) ) < .034 ) { col = vec3( .6 ); gR = .1; } } }
      ${K.belt > 1 && K.belt < 1.1 ? `if ( y < .42 || da_( vP ) < ${f(K.r + .075)} && az > hw * .6 ) { col = vec3( .035 ); gR = .75; gMe = 0.; }` : ''} }
    if ( y < .30 ) { col = mix( col, vec3( .03 ), .85 ); gR = .8; }
    if ( x > hl - .34 && y > ( bus ? .52 : .60 ) && y < ( bus ? .74 : .715 ) && az > hw * .60 ) { col = vec3( .62, .65, .67 ); gR = .08; }
    if ( x > hl - .16 && y > .36 && y < .60 && az < hw * .56 ) { col = vec3( .022 ) + .03 * step( .5, fract( y * 22. ) ); gR = .4; }
    if ( x < -hl + .30 && y > bl - .24 && y < bl - .06 && az > hw * .52 ) { col = vec3( .34, .012, .010 ); gR = .1; if ( abs( y - bl + .15 ) < .018 ) col = vec3( .55, .5, .48 ); if ( abs( fract( az * 26. ) - .5 ) < .06 ) col *= .6; }
    if ( abs( x ) > hl - .30 && az < .26 && abs( y - ( x > 0. ? .43 : ${f(K.belt - .32)} ) ) < .055 ) { col = vec3( .74 ) - .5 * step( .55, fract( vP.z * 11. ) ) * step( abs( y - ( x > 0. ? .43 : ${f(K.belt - .32)} ) ), .032 ); gR = .5; gMe = 0.; }
  }
}
diffuseColor.rgb = col;`).replace('#include <roughnessmap_fragment>', 'float roughnessFactor = gR;').replace('#include <metalnessmap_fragment>', 'float metalnessFactor = gMe;').replace('#include <aomap_fragment>', 'vec4 fl = field( vFogW, ( vec4( normal, 0. ) * viewMatrix ).xyz ); float fo = mix( .12, 1., fl.a ) * fCan; reflectedLight.indirectDiffuse *= fo; reflectedLight.indirectDiffuse += diffuseColor.rgb * fl.rgb * .8; reflectedLight.indirectSpecular *= fo; reflectedLight.indirectDiffuse *= mix( .35, 1., smoothstep( .1, .8, vP.y ) ); reflectedLight.indirectSpecular *= smoothstep( -.25, .25, reflect( -normalize( vViewPosition ), normal ).y * .5 + .3 );'); };
    m.customProgramCacheKey = () => 'car' + k; const o = new THREE.InstancedMesh(body(K), m, L.length); L.forEach((c, i) => { q.setFromEuler(E.set(0, -c[3], c[4])); o.setMatrixAt(i, M4.compose(new THREE.Vector3(c[0], c[1], c[2]), q, one)); o.setColorAt(i, new THREE.Color(...PAINT[c[6]])); c.at = [o, i]; }); o.castShadow = o.receiveShadow = true; o.frustumCulled = false; scene.add(o); out.push(o);
  }); return out;
}
