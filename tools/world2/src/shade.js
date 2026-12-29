import * as THREE from 'three';
// 해 방향은 하늘 사진(kloofendal 48d)의 해 높이 48°에 맞춘다. 방위는 남서쪽 오후.
const el = 48 * Math.PI / 180, az = 218 * Math.PI / 180;
export const SUN = new THREE.Vector3(Math.sin(az) * Math.cos(el), Math.sin(el), -Math.cos(az) * Math.cos(el)).normalize();
export const SKY_TURN = az;
const v3 = v => `vec3(${v.x.toFixed(5)},${v.y.toFixed(5)},${v.z.toFixed(5)})`;
// 그림자: 0번 해는 가까운 지도(카메라를 따라감), 1번은 캠퍼스 전체를 한 번만 그린 지도. 빛은 0번만 낸다.
let c = THREE.ShaderChunk.lights_fragment_begin;
const a = c.indexOf('#if ( NUM_DIR_LIGHTS > 0 ) && defined( RE_Direct )'), b = c.indexOf('#pragma unroll_loop_end', a), e = c.indexOf('#endif', b) + 6;
if (a < 0) throw Error('three 셰이더 조각이 바뀌었습니다');
THREE.ShaderChunk.lights_fragment_begin = c.slice(0, a) + `
#if ( NUM_DIR_LIGHTS > 0 ) && defined( RE_Direct )
  getDirectionalLightInfo( directionalLights[ 0 ], directLight );
  #if defined( USE_SHADOWMAP ) && NUM_DIR_LIGHT_SHADOWS > 1
  if ( receiveShadow ) {
    vec3 nc = vDirectionalShadowCoord[ 0 ].xyz / vDirectionalShadowCoord[ 0 ].w; vec2 q = abs( nc.xy - .5 ) * 2.; float k = smoothstep( .86, .98, max( q.x, q.y ) );
    DirectionalLightShadow s0 = directionalLightShadows[ 0 ], s1 = directionalLightShadows[ 1 ]; float sn = 1., sf = 1.;
    if ( k < 1. ) sn = getShadow( directionalShadowMap[ 0 ], s0.shadowMapSize, 1., s0.shadowBias, s0.shadowRadius, vDirectionalShadowCoord[ 0 ] );
    if ( k > 0. ) sf = getShadow( directionalShadowMap[ 1 ], s1.shadowMapSize, 1., s1.shadowBias, s1.shadowRadius, vDirectionalShadowCoord[ 1 ] );
    directLight.color *= mix( sn, sf, k );
  }
  #endif
  RE_Direct( directLight, geometryPosition, geometryNormal, geometryViewDir, geometryClearcoatNormal, material, reflectedLight );
#endif` + c.slice(e);
// 대기 원근: 멀수록 하늘빛, 해 쪽은 따뜻하게. 골짜기에 옅게 깔린다.
THREE.ShaderChunk.fog_pars_vertex = '#ifdef USE_FOG\nvarying vec3 vFogW;\n#endif';
THREE.ShaderChunk.fog_vertex = '#ifdef USE_FOG\nvFogW = ( inverse( viewMatrix ) * vec4( mvPosition.xyz, 1. ) ).xyz;\n#endif';
THREE.ShaderChunk.fog_pars_fragment = `#ifdef USE_FOG
uniform vec3 fogColor; uniform float fogDensity; varying vec3 vFogW;
vec3 haze( vec3 col, vec3 w ) { vec3 d = w - cameraPosition; float l = length( d ); d /= l; float h = max( 0., min( cameraPosition.y, w.y ) - 60. ); float f = 1. - exp( -l * fogDensity * exp( -h * .0035 ) - pow( l * .00006, 2. ) ); float s = pow( max( dot( d, ${v3(SUN)} ), 0. ), 5. ); return mix( col, mix( fogColor, vec3( 1.0, .93, .82 ) * 1.25, s * .55 ), f ); }
#endif`;
THREE.ShaderChunk.fog_fragment = '#ifdef USE_FOG\ngl_FragColor.rgb = haze( gl_FragColor.rgb, vFogW );\n#endif';
// 안개는 톤매핑 앞에서 섞어야 하늘과 이어진다
for (const k of ['meshphysical', 'meshlambert', 'meshbasic']) if (THREE.ShaderChunk[k + '_frag']) THREE.ShaderChunk[k + '_frag'] = THREE.ShaderChunk[k + '_frag'].replace('#include <fog_fragment>', '').replace('#include <tonemapping_fragment>', '#include <fog_fragment>\n\t#include <tonemapping_fragment>');
THREE.ShaderLib.physical.fragmentShader = THREE.ShaderLib.standard.fragmentShader = THREE.ShaderChunk.meshphysical_frag;

// 재질표: 이름 → [질감 층, 크기(m), 색조(선형), 거칠기 배율, 금속성, 요철, 두 번 섞기]
const L = { asphalt: 0, side: 1, slab: 2, brick: 3, block: 4, grass: 5, forest: 6, sand: 7, stone: 8, concrete: 9, gravel: 10 };
const T = {
  road: [L.asphalt, 3.4, [.092, .093, .096], 1, 0, .8, 1], park: [L.asphalt, 3.4, [.105, .106, .108], 1, 0, .8, 1],
  side: [L.side, 1.5, [.30, .285, .262], 1, 0, .9, 0], ped: [L.slab, 2.1, [.49, .48, .455], .9, 0, .7, 0], foot: [L.brick, 1.7, [.285, .235, .20], 1, 0, 1, 0],
  stair: [L.concrete, 2.6, [.40, .39, .36], 1, 0, .8, 0], riser: [L.concrete, 2.6, [.30, .29, .27], 1, 0, .8, 0], kerb: [L.concrete, 1.4, [.42, .41, .39], 1, 0, .6, 0],
  paved: [L.block, 1.6, [.27, .262, .245], 1, 0, .9, 0], grass: [L.grass, 3.2, [.082, .122, .034], 1, 0, 1, 1], wood: [L.forest, 3.6, [.088, .086, .040], 1, 0, 1, 1],
  trail: [L.sand, 3, [.29, .23, .155], 1, 0, 1, 1], sand: [L.sand, 3.2, [.46, .37, .26], 1, 0, .8, 1], sandcourt: [L.sand, 3.2, [.40, .29, .19], 1, 0, .5, 1],
  tartan: [L.asphalt, 1.2, [.32, .092, .058], 1, 0, .6, 0], turf: [L.grass, 1.6, [.048, .135, .036], 1, 0, .6, 0], court: [L.asphalt, 1.2, [.055, .16, .105], 1, 0, .4, 0],
  wall: [L.stone, 2.2, [.30, .285, .26], 1, 0, 1.2, 0], retain: [L.stone, 2.2, [.30, .285, .26], 1, 0, 1.2, 0], water: [L.asphalt, 9, [.030, .058, .036], .1, 0, 0, 1], stream: [L.gravel, 3, [.20, .195, .18], .8, 0, 1, 1],
  white: [L.asphalt, 2.3, [.62, .62, .60], 1, 0, .4, 0], yellow: [L.asphalt, 2.3, [.62, .36, .045], 1, 0, .4, 0], metal: [L.concrete, 1, [.50, .51, .52], .5, .75, 0, 0], dark: [L.concrete, 1, [.07, .078, .078], .6, .3, 0, 0],
  deck: [L.concrete, 2.6, [.42, .41, .385], 1, 0, .6, 0], wood_deck: [L.concrete, 1.3, [.24, .15, .085], .9, 0, .5, 0], lamp: [L.concrete, 1, [.85, .84, .8], .4, 0, 0, 0], far: [L.forest, 26, [.045, .074, .024], 1, 0, 1, 1], fartown: [L.block, 30, [.30, .30, .29], 1, 0, .3, 1],
  green: [L.asphalt, 2, [.08, .25, .12], 1, 0, .4, 0], redpave: [L.block, 1.6, [.34, .12, .075], 1, 0, .9, 0], guard: [L.concrete, 1, [.5, .5, .5], .6, .5, 0, 0], darkstone: [L.concrete, 2.2, [.072, .076, .082], .8, 0, .6, 0], greystone: [L.concrete, 2.2, [.46, .46, .455], .85, 0, .6, 0], canopy: [L.concrete, 6, [.74, .75, .75], .7, 0, .1, 0], rock: [L.concrete, 1.5, [.27, .255, .225], 1, 0, 1.2, 1],
};
export function groundMaterial(code, tex, opt = {}) {
  const N = Math.max(...Object.values(code)) + 1, A = [], B = [];
  for (let i = 0; i < N; i++) { A.push(new THREE.Vector4(.3, .3, .3, 2)); B.push(new THREE.Vector4(9, 1, 0, 1)); }
  const twice = new Float32Array(N);
  for (const [k, i] of Object.entries(code)) { const t = T[k]; if (!t) continue; A[i].set(...t[2], 1 / t[1]); B[i].set(t[0], t[3], t[4], t[5]); twice[i] = t[6]; }
  const m = new THREE.MeshStandardMaterial({ roughness: 1, metalness: 0, side: opt.far ? THREE.FrontSide : THREE.DoubleSide, ...(opt.paint ? { polygonOffset: true, polygonOffsetFactor: -2, polygonOffsetUnits: -4 } : {}) });
  m.onBeforeCompile = s => {
    Object.assign(s.uniforms, { tA: { value: tex.albedo }, tB: { value: tex.normal }, uA: { value: A }, uB: { value: B }, uTwice: { value: twice }, uTime: tex.time, uProbe: tex.probe, uProbeAt: tex.probeAt });
    s.vertexShader = s.vertexShader.replace('#include <common>', `#include <common>\nattribute vec2 aux; flat varying float vC; varying float vAO; varying vec3 vW; varying vec3 vNw;`)
      .replace('#include <worldpos_vertex>', `#include <worldpos_vertex>\nvC = aux.x; vAO = aux.y / 255.; vW = ( modelMatrix * vec4( transformed, 1. ) ).xyz; vNw = objectNormal;`);
    s.fragmentShader = s.fragmentShader.replace('#include <common>', `#include <common>
precision highp sampler2DArray; uniform sampler2DArray tA, tB; uniform vec4 uA[${N}], uB[${N}]; uniform float uTwice[${N}]; uniform float uTime; uniform samplerCube uProbe; uniform vec4 uProbeAt; flat varying float vC; varying float vAO; varying vec3 vW; varying vec3 vNw;
float h21( vec2 p ) { p = fract( p * vec2( 123.34, 456.21 ) ); p += dot( p, p + 45.32 ); return fract( p.x * p.y ); }
float vn( vec2 p ) { vec2 i = floor( p ), f = fract( p ); f = f * f * ( 3. - 2. * f ); return mix( mix( h21( i ), h21( i + vec2( 1, 0 ) ), f.x ), mix( h21( i + vec2( 0, 1 ) ), h21( i + 1. ), f.x ), f.y ); }
vec3 wN; float gRough; vec3 gNtex; bool isWater;`)
      .replace('#include <map_fragment>', `
int ci = int( vC + .5 ); vec4 ta = uA[ ci ], tb = uB[ ci ]; wN = normalize( vNw ) * ( gl_FrontFacing ? 1. : -1. ); bool up = abs( wN.y ) > .55; float dist = length( vW - cameraPosition ); isWater = ci == ${code.water ?? 99};
vec2 uv = up ? vW.xz : vec2( dot( vW.xz, normalize( vec2( -wN.z, wN.x ) + 1e-5 ) ), vW.y ); vec2 u1 = uv * ta.w; vec3 al = texture( tA, vec3( u1, tb.x ) ).rgb; vec4 nr = texture( tB, vec3( u1, tb.x ) );
float n1 = vn( vW.xz * .045 ), n2 = vn( vW.xz * .31 + 7. ), n3 = vn( vW.xz * .011 + 3. );
if ( uTwice[ ci ] > .5 ) { mat2 R = mat2( .8, .6, -.6, .8 ); vec2 u2 = R * uv * ta.w * .37 + 3.7; float k = smoothstep( .3, .7, n2 ); al = mix( al, texture( tA, vec3( u2, tb.x ) ).rgb, k * .75 ); nr = mix( nr, texture( tB, vec3( u2, tb.x ) ), k * .75 ); }
if ( uTwice[ ci ] > .5 && abs( wN.y ) < .9 && dist < 160. ) { vec2 us = vec2( dot( vW.xz, normalize( vec2( -wN.z, wN.x ) + 1e-5 ) ), vW.y ) * ta.w; al = mix( texture( tA, vec3( us, tb.x ) ).rgb, al, smoothstep( .62, .88, abs( wN.y ) ) ); }
al = al / .32; float far_ = smoothstep( 60., 420., dist ); al = mix( al, vec3( dot( al, vec3( .333 ) ) ), .55 ); al = mix( al, vec3( 1. ), far_ * .6 ); vec3 col = ta.rgb * al;
#ifdef FARLAND
  col = mix( vec3( .150, .152, .128 ) * ( .7 + .6 * h21( floor( vW.xz / 22. ) ) ), ta.rgb * ( .72 + .6 * n2 ) * ( .75 + .5 * n1 ), smoothstep( .25, .6, vAO ) );
#endif
if ( ci == ${code.grass} ) { col = mix( col, ta.rgb * vec3( 1.75, 1.32, 1.35 ) * al, smoothstep( .45, .85, n1 * .6 + n2 * .4 ) * .55 ); col *= .82 + .36 * n3; }
else if ( ci == ${code.wood} ) { col = mix( col, vec3( .078, .108, .036 ) * al, .35 + .5 * smoothstep( .35, .65, n2 * .5 + n1 * .5 ) ); }
else if ( ci == ${code.road} || ci == ${code.park} ) { col *= .84 + .2 * n1 + .16 * n2; }
else if ( ci == ${code.retain} || ci == ${code.wall} ) { col *= .72 + .45 * n2; float streak = vn( vec2( uv.x * 1.7, uv.y * .12 ) ); col *= .8 + .3 * streak; }
else col *= .88 + .24 * n2 * ( .5 + n1 );
diffuseColor.rgb = col; gRough = clamp( nr.r * tb.y, .05, 1. ); if ( ci == ${code.wood} || ci == ${code.far} || ci == ${code.grass} ) gRough = 1.; gNtex = vec3( nr.g, nr.b, 0. );`)
      .replace('#include <roughnessmap_fragment>', 'float roughnessFactor = gRough;').replace('#include <metalnessmap_fragment>', 'float metalnessFactor = tb.z;')
      .replace('#include <normal_fragment_maps>', `
{ vec2 b = ( gNtex.yx * 2. - 1. ) * tb.w * ( 1. - smoothstep( 40., 260., dist ) ); vec3 T1 = up ? vec3( 1., 0., 0. ) : normalize( vec3( -wN.z, 0., wN.x ) + 1e-5 ), B1 = up ? vec3( 0., 0., -1. ) : vec3( 0., 1., 0. );
if ( isWater ) { vec2 q = vW.xz * 1.3; b = .022 * ( 1. - smoothstep( 25., 160., dist ) * .7 ) * vec2( vn( q + uTime * .35 ) - vn( q + vec2( .4, 0. ) + uTime * .35 ), vn( q * 1.1 - uTime * .3 ) - vn( q * 1.1 + vec2( 0., .4 ) - uTime * .3 ) ) * 3.; wN = vec3( 0., 1., 0. ); }
vec3 w = normalize( wN + T1 * b.x + B1 * b.y ); normal = normalize( ( viewMatrix * vec4( w, 0. ) ).xyz ); }`)
      .replace('#include <aomap_fragment>', `
#ifndef FARLAND
float ao = mix( vAO, 1., .08 ); if ( ci == ${code.greystone} ) { ao = max( ao, .8 ); reflectedLight.indirectDiffuse *= 1.45; } reflectedLight.indirectDiffuse *= ao; reflectedLight.indirectSpecular *= isWater ? .22 : ao * ao; reflectedLight.directDiffuse *= mix( .82, 1., ao );
#endif`)
      .replace('#include <opaque_fragment>', `
#ifndef FARLAND
if ( isWater && uProbeAt.w > 0. && distance( vW.xz, uProbeAt.xz ) < uProbeAt.w ) { // 못: 못 가운데서 한 번 찍은 둘레 모습을 거리에 맞춰 비춘다
  vec3 V = normalize( vW - cameraPosition ), wn = normalize( ( vec4( normal, 0. ) * viewMatrix ).xyz ), R = reflect( V, wn ); R.y = abs( R.y ); vec3 p = vW - uProbeAt.xyz; float r = uProbeAt.w * 1.15, b = dot( p, R ), t = -b + sqrt( max( b * b - dot( p, p ) + r * r, 0. ) );
  float F = .05 + .95 * pow( 1. - max( dot( -V, wn ), 0. ), 4. ); vec3 q = p + R * t; outgoingLight = mix( vec3( .040, .082, .050 ) * ( .8 + .4 * n1 ), textureLod( uProbe, q, 1. ).rgb, clamp( F * 1.25, 0., .92 ) );
}
#endif
#include <opaque_fragment>`);
    if (opt.far) s.fragmentShader = '#define FARLAND\n' + s.fragmentShader;
  };
  m.customProgramCacheKey = () => 'ground' + (opt.far ? 'F' : '') + (opt.paint ? 'P' : '');
  return m;
}
// 건물: B의 정점색을 읽어 유리·벽돌·콘크리트를 가르고 질감과 반사를 입힌다.
export function buildingMaterial(tex) {
  const m = new THREE.MeshStandardMaterial({ vertexColors: true, flatShading: true, side: THREE.DoubleSide, roughness: .8 });
  m.onBeforeCompile = s => {
    Object.assign(s.uniforms, { tA: { value: tex.albedo }, tB: { value: tex.normal } });
    s.vertexShader = s.vertexShader.replace('#include <common>', '#include <common>\nvarying vec3 vW, vL; varying float vY;').replace('#include <worldpos_vertex>', `#include <worldpos_vertex>
vec4 wp = vec4( transformed, 1. );
#ifdef USE_INSTANCING
wp = instanceMatrix * wp;
#endif
vec4 wp0 = wp; wp = modelMatrix * wp; vW = wp.xyz; vL = mat3( modelMatrix ) * ( wp0 ).xyz; vY = wp.y - modelMatrix[ 3 ].y;`);
    s.fragmentShader = s.fragmentShader.replace('#include <common>', `#include <common>
precision highp sampler2DArray; uniform sampler2DArray tA, tB; varying vec3 vW, vL; varying float vY; float bRough; vec3 bN; float isGlass;
float h21( vec2 p ) { p = fract( p * vec2( 123.34, 456.21 ) ); p += dot( p, p + 45.32 ); return fract( p.x * p.y ); }
float vn( vec2 p ) { vec2 i = floor( p ), f = fract( p ); f = f * f * ( 3. - 2. * f ); return mix( mix( h21( i ), h21( i + vec2( 1, 0 ) ), f.x ), mix( h21( i + vec2( 0, 1 ) ), h21( i + 1. ), f.x ), f.y ); }`)
      .replace('#include <color_fragment>', `
vec3 fx = dFdx( vL ), fy = dFdy( vL ); bN = normalize( cross( fx, fy ) ); vec3 c = vColor.rgb; float lum = dot( c, vec3( .33 ) ); isGlass = step( c.r * 1.28, c.b ) * step( lum, .34 ); float brick = step( c.b * 1.75, c.r ) * step( lum, .45 );
bool up = abs( bN.y ) > .7; vec2 uv = up ? vL.xz : vec2( dot( vL.xz, normalize( vec2( -bN.z, bN.x ) + 1e-5 ) ), vL.y ); float px = length( vec2( length( fx ), length( fy ) ) ) + 1e-5; float dist = length( vW - cameraPosition );
if ( isGlass > .5 ) { vec2 cell = floor( uv / vec2( 1.5, 1.8 ) ); float r = h21( cell ); c = mix( c, c * .35 + .004, .55 ); c += vec3( .10, .098, .085 ) * step( .72, r ) * ( .35 + .65 * h21( cell + 9. ) ) * ( 1. - smoothstep( 90., 260., dist ) ); bRough = .07; }
else {
  vec3 t = texture( tA, vec3( uv / 2.7, 9. ) ).rgb / .32; float g = dot( t, vec3( .333 ) ); c *= mix( 1., g, .55 * ( 1. - smoothstep( 40., 300., dist ) ) ); bRough = .82;
  if ( brick > .5 && ! up ) { vec2 q = uv / vec2( .225, .073 ); q.x += .5 * mod( floor( q.y ), 2. ); vec2 f = fract( q ), id = floor( q ); float k = 1. - smoothstep( .012, .05, px ); float mort = max( step( f.x, .045 ), step( f.y, .14 ) ); c = mix( c, mix( c * ( .78 + .44 * h21( id ) ), vec3( .36, .33, .29 ), mort * .75 ), k ); }
  c *= .9 + .2 * vn( uv * vec2( .5, .16 ) );
  if ( ! up ) c *= .84 + .16 * smoothstep( 0., .5, vn( vec2( uv.x * 1.3, uv.y * .07 ) ) );
  if ( bN.y > .7 ) c *= .8 + .3 * vn( vW.xz * .4 );
}
diffuseColor.rgb = c;`)
      .replace('#include <roughnessmap_fragment>', 'float roughnessFactor = bRough;')
      .replace('#include <aomap_fragment>', `
float ao = mix( .55, 1., smoothstep( -1.5, 5.5, vY ) ) * ( bN.y < -.5 ? .45 : 1. ); reflectedLight.indirectDiffuse *= ao; reflectedLight.indirectSpecular *= mix( .35, 1., smoothstep( 0., 9., vY ) );`);
  };
  m.customProgramCacheKey = () => 'bld'; return m;
}
export function skyMesh(tex) {
  const m = new THREE.Mesh(new THREE.SphereGeometry(1, 48, 32), new THREE.ShaderMaterial({ side: THREE.BackSide, depthWrite: false, depthTest: false, uniforms: { t: { value: tex }, env: { value: 0 } },
    vertexShader: 'varying vec3 d; void main() { d = position; vec4 p = projectionMatrix * mat4( mat3( viewMatrix ) ) * vec4( position, 1. ); gl_Position = p.xyww; }',
    fragmentShader: `uniform sampler2D t; uniform float env; varying vec3 d; void main() { vec3 n = normalize( d ); float a = atan( n.x, -n.z ) - ${SKY_TURN.toFixed(4)}; vec2 uv = vec2( fract( a / 6.2831853 + ${(214.1 / 360).toFixed(5)} ), 1. - ( ( .5 - asin( clamp( n.y, -.04, 1. ) ) / 3.14159265 ) * 1024. ) / 536. ); vec3 c = textureGrad( t, uv, vec2( 0. ), vec2( 0. ) ).rgb; c = c * .8 / max( 1.004 - c, .012 );
      float s = max( dot( n, ${v3(SUN)} ), 0. ); c = min( c, vec3( 14. ) ); c = mix( c, vec3( .62, .73, .90 ), exp( -max( n.y, 0. ) * 13. ) ); if ( n.y < 0. ) c = mix( vec3( .62, .73, .90 ), vec3( .115, .125, .085 ), env * smoothstep( 0., -.12, n.y ) ); c *= env > .5 ? 1. : 1.; c += ( 1. - env ) * vec3( 1., .94, .82 ) * ( 30. * smoothstep( .99985, .99995, s ) + .5 * pow( s, 350. ) );
      gl_FragColor = vec4( c, 1. );
      #include <tonemapping_fragment>
      #include <colorspace_fragment>
    }` })); m.frustumCulled = false; m.renderOrder = -10; return m;
}
