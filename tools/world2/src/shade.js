import { finishFacades } from "../../buildings/finish.js";
import * as THREE from 'three';
import { FIELD, GLSL } from './field.js';
import { EDGE } from './edge.js';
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
  #if defined( USE_SHADOWMAP ) && NUM_DIR_LIGHT_SHADOWS > 2
  if ( receiveShadow ) {
    vec3 nc = vDirectionalShadowCoord[ 0 ].xyz / vDirectionalShadowCoord[ 0 ].w, nm = vDirectionalShadowCoord[ 1 ].xyz / vDirectionalShadowCoord[ 1 ].w; vec2 q = abs( nc.xy - .5 ) * 2., q1 = abs( nm.xy - .5 ) * 2.; float k = smoothstep( .86, .98, max( q.x, q.y ) ), k1 = smoothstep( .88, .98, max( q1.x, q1.y ) ), sm = 1.;
    DirectionalLightShadow s0 = directionalLightShadows[ 0 ], s1 = directionalLightShadows[ 1 ], s2 = directionalLightShadows[ 2 ]; float sn = 1., sf = 1.;
    if ( k < 1. ) sn = getShadow( directionalShadowMap[ 0 ], s0.shadowMapSize, 1., s0.shadowBias, s0.shadowRadius, vDirectionalShadowCoord[ 0 ] );
    if ( k > 0. && k1 < 1. ) sm = getShadow( directionalShadowMap[ 1 ], s1.shadowMapSize, 1., s1.shadowBias, s1.shadowRadius, vDirectionalShadowCoord[ 1 ] );
    if ( k > 0. && k1 > 0. ) sf = getShadow( directionalShadowMap[ 2 ], s2.shadowMapSize, 1., s2.shadowBias, s2.shadowRadius, vDirectionalShadowCoord[ 2 ] );
    directLight.color *= mix( sn, mix( sm, sf, k1 ), k );
  }
  #endif
  RE_Direct( directLight, geometryPosition, geometryNormal, geometryViewDir, geometryClearcoatNormal, material, reflectedLight );
#endif` + c.slice(e);
// 대기 원근: 멀수록 하늘빛, 해 쪽은 따뜻하게. 골짜기에 옅게 깔린다.
THREE.ShaderChunk.fog_pars_vertex = '#ifdef USE_FOG\nvarying vec3 vFogW;\n#endif';
THREE.ShaderChunk.fog_vertex = '#ifdef USE_FOG\nvFogW = ( inverse( viewMatrix ) * vec4( mvPosition.xyz, 1. ) ).xyz;\n#endif';
THREE.ShaderChunk.fog_pars_fragment = `#ifdef USE_FOG
uniform vec3 fogColor; uniform float fogDensity; varying vec3 vFogW;
vec3 haze( vec3 col, vec3 w ) { vec3 d = w - cameraPosition; float l = length( d ); d /= l; float h = max( 0., min( cameraPosition.y, w.y ) - 60. ); float f = 1. - exp( -max( 0., l - 260. ) * fogDensity * 1.15 * exp( -h * .0035 ) - pow( l * .00005, 2. ) ); float s = pow( max( dot( d, ${v3(SUN)} ), 0. ), 5. ); return mix( col, mix( fogColor, vec3( 1.04, .98, .89 ) * 1.1, s * .5 ), f ); }
#endif`;
THREE.ShaderChunk.fog_fragment = '#ifdef USE_FOG\ngl_FragColor.rgb = haze( gl_FragColor.rgb, vFogW );\n#endif';
// 안개는 톤매핑 앞에서 섞어야 하늘과 이어진다
for (const k of ['meshphysical', 'meshlambert', 'meshbasic']) if (THREE.ShaderChunk[k + '_frag']) THREE.ShaderChunk[k + '_frag'] = THREE.ShaderChunk[k + '_frag'].replace('#include <fog_fragment>', '').replace('#include <tonemapping_fragment>', '#include <fog_fragment>\n\t#include <tonemapping_fragment>');
THREE.ShaderLib.physical.fragmentShader = THREE.ShaderLib.standard.fragmentShader = THREE.ShaderChunk.meshphysical_frag;

// 재질표: 이름 → [질감 층, 크기(m), 색조(선형), 거칠기 배율, 금속성, 요철, 두 번 섞기]
const L = { asphalt: 0, side: 1, slab: 2, brick: 3, block: 4, grass: 5, forest: 6, sand: 7, stone: 8, concrete: 9, gravel: 10, worn: 11, zigzag: 12, rockface: 13 };
const T = {
  road: [L.asphalt, 3.0, [.118, .115, .110], 1, 0, 1, 1], park: [L.asphalt, 3.0, [.134, .130, .124], 1, 0, 1, 1], lot: [L.asphalt, 3.0, [.146, .141, .134], 1, 0, 1, 1],
  side: [L.zigzag, 1.9, [.285, .235, .212], 1, 0, .9, 0], ped: [L.slab, 1.8, [.272, .264, .247], .9, 0, .55, 0], foot: [L.brick, 1.7, [.285, .235, .20], 1, 0, 1, 0],
  stair: [L.concrete, 2.6, [.30, .292, .272], 1, 0, .8, 0], riser: [L.concrete, 2.6, [.165, .160, .150], 1, 0, .8, 0], kerb: [L.concrete, 1.4, [.42, .41, .39], 1, 0, .6, 0],
  paved: [L.slab, 1.8, [.272, .264, .247], .9, 0, .55, 0], grass: [L.grass, 3.2, [.082, .122, .034], 1, 0, 1, 1], wood: [L.forest, 3.6, [.088, .086, .040], 1, 0, 1, 1],
  trail: [L.sand, 3, [.29, .23, .155], 1, 0, 1, 1], sand: [L.sand, 3.2, [.46, .37, .26], 1, 0, .8, 1], sandcourt: [L.sand, 3.2, [.40, .29, .19], 1, 0, .5, 1],
  tartan: [L.asphalt, 1.2, [.32, .092, .058], 1, 0, .6, 0], turf: [L.grass, 1.6, [.048, .135, .036], 1, 0, .6, 0], court: [L.asphalt, 1.2, [.052, .112, .078], 1, 0, .4, 0],
  wall: [L.stone, 2.2, [.30, .285, .26], 1, 0, 1.2, 0], retain: [L.stone, 2.2, [.30, .285, .26], 1, 0, 1.2, 0], water: [L.asphalt, 9, [.030, .058, .036], .1, 0, 0, 1], stream: [L.gravel, 3, [.20, .195, .18], .8, 0, 1, 1],
  white: [L.asphalt, 2.3, [.62, .62, .60], 1, 0, .4, 0], yellow: [L.asphalt, 2.3, [.62, .36, .045], 1, 0, .4, 0], metal: [L.concrete, 1, [.50, .51, .52], .5, .75, 0, 0], dark: [L.concrete, 1, [.07, .078, .078], .6, .3, 0, 0],
  deck: [L.concrete, 2.6, [.27, .262, .245], 1, 0, .6, 0], wood_deck: [L.concrete, 1.3, [.24, .15, .085], .9, 0, .5, 0], lamp: [L.concrete, 1, [.85, .84, .8], .4, 0, 0, 0], far: [L.forest, 26, [.045, .074, .024], 1, 0, 1, 1], fartown: [L.block, 30, [.30, .30, .29], 1, 0, .3, 1],
  mall: [L.block, 1.6, [.36, .27, .15], 1, 0, .9, 0], field: [L.sand, 3, [.20, .155, .095], 1, 0, 1.2, 1], crop: [L.grass, 1.2, [.07, .13, .035], 1, 0, 1, 1],
  granite: [L.concrete, 2.4, [.43, .425, .41], .8, 0, .3, 0],
  guidepink: [L.asphalt, 2.3, [.40, .165, .175], 1, 0, .4, 0], guideblue: [L.asphalt, 2.3, [.075, .215, .34], 1, 0, .4, 0], bluestone: [L.concrete, 2.2, [.15, .185, .225], .85, 0, .5, 0], bluestone2: [L.concrete, 2.2, [.215, .25, .285], .85, 0, .5, 0],
  slate: [L.concrete, 2.4, [.150, .152, .155], .85, 0, .5, 0], orange: [L.concrete, 1, [.80, .16, .025], .5, 0, 0, 0], signblue: [L.concrete, 1, [.014, .085, .30], .5, 0, 0, 0],
  green: [L.asphalt, 2, [.08, .25, .12], 1, 0, .4, 0], redpave: [L.block, 1.6, [.34, .12, .075], 1, 0, .9, 0], guard: [L.concrete, 1, [.5, .5, .5], .6, .5, 0, 0], darkstone: [L.concrete, 2.2, [.072, .076, .082], .8, 0, .6, 0], greystone: [L.concrete, 2.2, [.36, .36, .355], .85, 0, .6, 0], canopy: [L.concrete, 6, [.74, .75, .75], .7, 0, .1, 0], timber: [L.block, 1.1, [.21, .085, .048], .9, 0, .5, 0], carwhite: [L.concrete, 9, [.55, .55, .54], .32, .1, 0, 0], cardark: [L.concrete, 9, [.035, .037, .042], .28, .2, 0, 0], carblue: [L.concrete, 9, [.16, .19, .23], .28, .3, 0, 0], tyre: [L.asphalt, 1, [.022, .022, .024], 1, 0, 0, 0], fin: [L.concrete, 1, [.115, .050, .034], .7, .2, 0, 0], corten: [L.concrete, 1.6, [.165, .060, .036], .85, 0, .3, 0], glass: [L.concrete, 3, [.030, .042, .046], .1, .25, 0, 0], shutter: [L.concrete, 1.2, [.25, .26, .265], .5, .5, .3, 0], fall: [L.concrete, 3, [.72, .77, .80], .35, 0, 0, 0], rock: [L.rockface, 1.9, [.27, .255, .23], 1, 0, 1.4, 1],
};
export function groundMaterial(code, tex, opt = {}) {
  const N = Math.max(...Object.values(code)) + 1, A = [], B = [];
  for (let i = 0; i < N; i++) { A.push(new THREE.Vector4(.3, .3, .3, 2)); B.push(new THREE.Vector4(9, 1, 0, 1)); }
  const twice = new Float32Array(N);
  for (const [k, i] of Object.entries(code)) { const t = T[k]; if (!t) continue; A[i].set(...t[2], 1 / t[1]); B[i].set(t[0], t[3], t[4], t[5]); twice[i] = t[6]; }
  const m = new THREE.MeshStandardMaterial({ roughness: 1, metalness: 0, side: opt.far ? THREE.FrontSide : THREE.DoubleSide, ...(opt.paint ? { polygonOffset: true, polygonOffsetFactor: -2, polygonOffsetUnits: -4 } : {}) });
  m.onBeforeCompile = s => {
    Object.assign(s.uniforms, FIELD, EDGE, { tA: { value: tex.albedo }, tB: { value: tex.normal }, uA: { value: A }, uB: { value: B }, uTwice: { value: twice }, uTime: tex.time, uProbe: tex.probe, uProbeAt: tex.probeAt });
    s.vertexShader = s.vertexShader.replace('#include <common>', `#include <common>\nattribute vec2 aux; flat varying float vC; varying float vAO; varying vec3 vW; varying vec3 vNw;`)
      .replace('#include <worldpos_vertex>', `#include <worldpos_vertex>\nvC = aux.x; vAO = aux.y / 255.; vW = ( modelMatrix * vec4( transformed, 1. ) ).xyz; vNw = objectNormal;`);
    s.fragmentShader = s.fragmentShader.replace('#include <common>', `#include <common>
${GLSL}
precision highp sampler2DArray; uniform sampler2DArray tA, tB; uniform vec4 uA[${N}], uB[${N}]; uniform float uTwice[${N}]; uniform float uTime; uniform samplerCube uProbe; uniform vec4 uProbeAt; flat varying float vC; varying float vAO; varying vec3 vW; varying vec3 vNw;
float h21( vec2 p ) { p = fract( p * vec2( 123.34, 456.21 ) ); p += dot( p, p + 45.32 ); return fract( p.x * p.y ); }
float vn( vec2 p ) { vec2 i = floor( p ), f = fract( p ); f = f * f * ( 3. - 2. * f ); return mix( mix( h21( i ), h21( i + vec2( 1, 0 ) ), f.x ), mix( h21( i + vec2( 0, 1 ) ), h21( i + 1. ), f.x ), f.y ); }
uniform sampler2D uEdge; uniform vec4 uEdgeAt;
vec4 ring( vec2 e, float r ) { r *= uEdgeAt.z; vec2 s = vec2( r, r * .707 ); vec4 m = max( max( textureLod( uEdge, e + vec2( s.x, 0. ), .8 ), textureLod( uEdge, e - vec2( s.x, 0. ), .8 ) ), max( textureLod( uEdge, e + vec2( 0., s.x ), .8 ), textureLod( uEdge, e - vec2( 0., s.x ), .8 ) ) ); return max( m, max( max( textureLod( uEdge, e + s.yy, .8 ), textureLod( uEdge, e - s.yy, .8 ) ), max( textureLod( uEdge, e + vec2( s.y, -s.y ), .8 ), textureLod( uEdge, e + vec2( -s.y, s.y ), .8 ) ) ) ); }
float hs( vec2 p ) { vec3 q = fract( vec3( p.xyx ) * .1031 ); q += dot( q, q.yzx + 33.33 ); return fract( ( q.x + q.y ) * q.z ); }
vec3 leaves_( vec3 col, vec2 p, float amt ) { if ( amt < .003 ) return col; for ( int i = 0; i < 2; i++ ) { vec2 q = p * ( i == 0 ? 11. : 7.3 ) + float( i ) * 4.7, id = floor( q ), f = fract( q ) - .5; float a = hs( id ), b = hs( id + 31.7 ), c = hs( id + 77.1 ), t = b * 6.283; f = mat2( cos( t ), -sin( t ), sin( t ), cos( t ) ) * ( f - ( vec2( b, c ) - .5 ) * .5 ); float s = length( f * vec2( 1., 2.1 + b ) ) - .20 - .12 * c, w = fwidth( q.x ) + fwidth( q.y ); col = mix( col, mix( vec3( .23, .135, .055 ), vec3( .30, .25, .085 ), c ) * ( .55 + .7 * hs( id + 9.3 ) ), step( a, amt ) * ( 1. - smoothstep( 0., .06 + w, s ) ) * ( 1. - smoothstep( .5, 1.6, w ) ) ); } return col; }
vec3 wN, bw; vec4 nrX = vec4( .5 ), nrZ = vec4( .5 ); float gRough; vec3 gNtex; bool isWater; vec3 gFar = vec3( 0. );`)
      .replace('#include <map_fragment>', `
int ci = int( vC + .5 ); vec4 ta = uA[ ci ], tb = uB[ ci ]; wN = normalize( vNw ) * ( gl_FrontFacing ? 1. : -1. ); bool up = abs( wN.y ) > .55; float dist = length( vW - cameraPosition ); isWater = ci == ${code.water ?? 99};
bool mus = up && ( ci == ${code.paved} || ci == ${code.ped} ) && distance( vW.xz, vec2( -183., -672. ) ) < 34.; vec2 ml = vec2( 0. ); if ( mus ) { tb.x = 9.; ta.w = 1. / 2.6; vec2 m_ = vW.xz - vec2( -184., -663. ); ml = vec2( dot( m_, vec2( .454, .891 ) ) / 1.25, dot( m_, vec2( -.891, .454 ) ) / 1.55 ) + .5; } vec3 px = dFdx( vW ), py = dFdy( vW ); bool soft = uTwice[ ci ] > .5; float wa = up ? 0. : floor( atan( wN.z, wN.x + 1e-5 ) / .3927 + .5 ) * .3927; vec2 uv = up ? vW.xz : vec2( dot( vW.xz, vec2( -sin( wa ), cos( wa ) ) ), vW.y ), sx = vec2( vW.z, -vW.y ), sz = vec2( vW.x, -vW.y );
vec3 al; vec4 nr; bw = vec3( 0., 1., 0. );
if ( soft && abs( wN.y ) < .93 && dist < 420. ) { bw = abs( wN ); bw *= bw; bw *= bw; bw /= bw.x + bw.y + bw.z; al = vec3( 0. ); nr = vec4( 0. );
  if ( bw.y > .02 ) { al += textureGrad( tA, vec3( vW.xz * ta.w, tb.x ), px.xz * ta.w, py.xz * ta.w ).rgb * bw.y; nr += textureGrad( tB, vec3( vW.xz * ta.w, tb.x ), px.xz * ta.w, py.xz * ta.w ) * bw.y; } else nr.gb += .5 * bw.y;
  if ( bw.x > .02 ) { vec2 a = vec2( px.z, -px.y ) * ta.w, b = vec2( py.z, -py.y ) * ta.w; al += textureGrad( tA, vec3( sx * ta.w, tb.x ), a, b ).rgb * bw.x; nrX = textureGrad( tB, vec3( sx * ta.w, tb.x ), a, b ); }
  if ( bw.z > .02 ) { vec2 a = vec2( px.x, -px.y ) * ta.w, b = vec2( py.x, -py.y ) * ta.w; al += textureGrad( tA, vec3( sz * ta.w, tb.x ), a, b ).rgb * bw.z; nrZ = textureGrad( tB, vec3( sz * ta.w, tb.x ), a, b ); }
  al /= max( bw.y * step( .02, bw.y ) + bw.x * step( .02, bw.x ) + bw.z * step( .02, bw.z ), .1 ); nr.r += nrX.r * bw.x + nrZ.r * bw.z; }
else { vec2 u1 = uv * ta.w, a = up ? px.xz : dFdx( uv ), b = up ? py.xz : dFdy( uv ); al = textureGrad( tA, vec3( u1, tb.x ), a * ta.w, b * ta.w ).rgb; nr = textureGrad( tB, vec3( u1, tb.x ), a * ta.w, b * ta.w ); }
float n1 = vn( vW.xz * .045 ), n2 = vn( vW.xz * .31 + 7. ), n3 = vn( vW.xz * .011 + 3. );
if ( soft && bw.y > .3 ) { mat2 R = mat2( .8, .6, -.6, .8 ); float q_ = ta.w * .37, k = smoothstep( .3, .7, n2 ) * .75 * bw.y; vec2 u2 = R * vW.xz * q_ + 3.7, a = R * px.xz * q_, b = R * py.xz * q_; al = mix( al, textureGrad( tA, vec3( u2, tb.x ), a, b ).rgb, k ); nr = mix( nr, textureGrad( tB, vec3( u2, tb.x ), a, b ), k ); }
al = al / .32; float far_ = smoothstep( 60., 420., dist ); al = mix( al, vec3( dot( al, vec3( .333 ) ) ), .55 ); al = mix( al, vec3( 1. ), far_ * .6 ); vec3 col = ta.rgb * al;
#ifdef FARLAND
  { vec2 g = ( vW.xz + 4.2 * vec2( vn( vW.xz * .11 ), vn( vW.xz * .11 + 23. ) ) + 1.3 * vec2( vn( vW.xz * .43 + 5. ), vn( vW.xz * .43 + 51. ) ) ) / 7.5; vec2 id = floor( g ), f = fract( g ); float d1 = 9.; vec2 best = vec2( 0. ), bid = id; if ( dist < 2600. ) for ( int j = -1; j <= 1; j++ ) for ( int i = -1; i <= 1; i++ ) { vec2 o = vec2( i, j ), c = id + o, q = o + .2 + .6 * vec2( h21( c ), h21( c + 17.3 ) ) - f; float d = dot( q, q ) * ( .62 + 1.1 * h21( c + 41.9 ) ); if ( d < d1 ) { d1 = d; best = q; bid = c; } }
    float near_ = 1. - smoothstep( 500., 2600., dist ), dome = ( 1. - smoothstep( .0, .75, d1 ) ) * .75 + .25 * vn( vW.xz * .62 + 3. ) + ( vn( vW.xz * 1.9 ) - .5 ) * .30 * ( 1. - smoothstep( 120., 500., dist ) ), hue = h21( bid + 5. ); vec3 leaf = mix( vec3( .030, .050, .019 ), vec3( .064, .080, .027 ), hue * .6 + n2 * .4 ); leaf = mix( leaf, vec3( .024, .040, .022 ), smoothstep( .5, .7, n1 ) * .6 ); vec3 wood_ = mix( leaf * .92, leaf * ( .60 + .60 * dome ), near_ );
    float ms = vn( vW.xz * .0062 + 2.7 ) * .6 + vn( vW.xz * .021 + 9. ) * .4; leaf *= .50 + 1.0 * ms; wood_ = mix( leaf * .92, leaf * ( .60 + .60 * dome ), near_ ); // 능선과 골짜기를 따라 뭉치는 숲의 밝고 어두운 덩어리
    if ( vW.y > 300. ) { float rk = smoothstep( .52, .66, vn( vW.xz * .017 + 31. ) * .55 + vn( vW.xz * .061 ) * .45 ) * smoothstep( 300., 460., vW.y ) * smoothstep( .015, .07, 1. - wN.y ); wood_ = mix( wood_, vec3( .27, .255, .225 ) * ( .7 + .5 * n2 ), rk * .8 ); }
    float fo = smoothstep( .16, .5, vAO + ( n2 - .5 ) * .25 + ( ms - .5 ) * .3 ); fo = max( fo, smoothstep( .10, .22, 1. - wN.y ) ); vec3 town = wood_; float awx = length( vec2( length( dFdx( vW.xz ) ), length( dFdy( vW.xz ) ) ) );
    if ( fo < .995 ) {
    vec2 lot = mat2( .91, .41, -.41, .91 ) * ( vW.xz + 13. * vec2( vn( vW.xz * .034 ), vn( vW.xz * .034 + 9. ) ) ) / vec2( 21., 16. ), li = floor( lot ), lf = abs( fract( lot + .0 ) - .5 ); float hb = h21( li ), ed_ = max( lf.x, lf.y ), aw_ = awx * .15, roof = ( 1. - smoothstep( .28, .34 + aw_, ed_ ) ) * step( .3, hb ) * ( 1. - smoothstep( .25, 1., aw_ ) );
    town = mix( vec3( .118, .124, .098 ), vec3( .152, .150, .130 ), n2 ) * ( .85 + .3 * ms ); town = mix( town, mix( vec3( .165, .160, .146 ), vec3( .225, .218, .20 ), h21( li + 3. ) ), roof * .75 ); town = mix( town, vec3( .055, .075, .034 ), smoothstep( .46, .66, vn( vW.xz * .026 + 5. ) ) * .85 ); } // 집과 마당, 나무가 섞인 동네
    float close_ = 1. - smoothstep( 110., 420., dist ); if ( close_ > 0. ) wood_ = mix( wood_, mix( vec3( .092, .128, .034 ), vec3( .100, .098, .040 ), smoothstep( .45, .8, n2 ) ) * ( .74 + .3 * n1 ) * ( .8 + .4 * vn( vW.xz * 1.35 + 2. ) ) * ( .86 + .28 * vn( vW.xz * 5.7 ) ), close_ * .9 ); /* 가까이서는 숲지붕 대신 안쪽과 같은 풀과 낙엽 바닥 */ col = mix( town, wood_, max( fo, close_ * .55 ) ); gFar = vec3( -best.x, 0., -best.y ) * .55 * near_ * fo * ( 1. - close_ ); }
#endif
if ( ci == ${code.grass} ) { col = mix( col, ta.rgb * vec3( 1.62, 1.22, 1.40 ) * al, smoothstep( .38, .8, n1 * .6 + n2 * .4 ) * .7 ); float n4 = vn( vW.xz * 1.35 + 2. ); col *= ( .74 + .34 * n3 ) * ( .84 + .32 * n4 ); float mown = ( 1. - smoothstep( 50., 62., length( vW.xz - vec2( -138., -66. ) ) ) ), slope_ = ${opt.paint ? '0.' : 'smoothstep( .02, .16, 1. - wN.y )'};
  col = mix( col, vec3( .125, .108, .062 ) * al, clamp( smoothstep( .62 - .16 * slope_, .9 - .10 * slope_, n4 * .55 + n2 * .45 ) * .5 , 0., .7 ) * ( 1. - .85 * mown ) ); // 비탈은 마른 풀과 흙이 더 드러난다
  float dry = 1. - smoothstep( .72, 1.05, length( ( vW.xz - vec2( 350., 130. ) ) / vec2( 88., 112. ) ) + ( n2 - .5 ) * .25 ); if ( dry > 0. ) col = mix( col, mix( vec3( .150, .128, .060 ), vec3( .108, .118, .044 ), smoothstep( .35, .7, n1 * .55 + n4 * .45 ) ) * mix( vec3( 1. ), al, .8 ) * ( .84 + .3 * n2 ), dry * .62 ); // 버들골은 볕에 바랜 들풀이 섞인다
  if ( mown > 0. ) { float fine = vn( vW.xz * 4.3 ) * .5 + vn( vW.xz * 9.1 ) * .5, band = smoothstep( -.12, .12, sin( dot( vW.xz, vec2( .687, .727 ) ) * 1.75 ) ); col = mix( col, ta.rgb * vec3( 1.18, 1.14, 1.08 ) * mix( vec3( 1. ), al, .7 ) * ( .84 + .20 * fine + .07 * band ), mown * .8 ); } } // 깎은 잔디: 결이 잘고 고르다
else if ( ci == ${code.wood} ) { col = mix( col, vec3( .078, .108, .036 ) * al, .35 + .5 * smoothstep( .35, .65, n2 * .5 + n1 * .5 ) ); if ( dist > 220. ) { float cp = vn( vW.xz * .0062 + 2.7 ) * .6 + vn( vW.xz * .021 + 9. ) * .4; col = mix( col, mix( vec3( .030, .050, .019 ), vec3( .058, .074, .026 ), n2 ) * ( .55 + 1.0 * cp ), smoothstep( 220., 800., dist ) * .85 ); } } // 멀리서는 나무가 솎여도 숲의 덩어리가 땅 색에 남는다
else if ( ci == ${code.road} || ci == ${code.park} || ci == ${code.lot} ) { // 낡은 포장: 바퀴 자국과 실금, 네모난 덧씌움, 물 얼룩
  float fd = 1. - smoothstep( 60., 260., dist ), nd = 1. - smoothstep( 14., 46., dist ), n5 = vn( vW.xz * 1.7 + 4. ); col *= .93 + .14 * vn( vW.xz * 5. ) * fd;
  vec2 q = mat2( .94, .34, -.34, .94 ) * vW.xz, id = floor( q / vec2( 23., 17. ) ), f = fract( q / vec2( 23., 17. ) ); float rr = h21( id ); vec2 e = min( f, 1. - f ) * vec2( 23., 17. ) - vec2( 7.5 + 2. * h21( id + 3. ), 6.2 + 1.4 * h21( id + 5. ) ); float inn = min( e.x, e.y ), patch_ = step( .80, rr ) * smoothstep( -.02, .02, inn ); col *= 1. - .12 * patch_ * fd; col = mix( col, vec3( .075 ), .38 * step( .80, rr ) * ( 1. - smoothstep( .012, .03 + dist * .0006, abs( inn ) ) ) * fd );
  float on = nd > 0. ? smoothstep( .64, .78, vn( vW.xz * .16 + 21. ) * .75 + n5 * .25 ) : 0.; if ( on > 0. ) { vec2 w = vW.xz + 1.3 * vec2( vn( vW.xz * .8 ), vn( vW.xz * .8 + 40. ) ) + .16 * vec2( n5, vn( vW.xz * 6. ) ), g = w / 3.1, gi = floor( g ), gf = fract( g ), mr = vec2( 0. ); float d1 = 9., d2 = 9.; // 갈라진 금: 거친 벌집의 모서리를 군데군데만 드러낸다
    for ( int j = -1; j <= 1; j++ ) for ( int i = -1; i <= 1; i++ ) { vec2 o = vec2( i, j ), r = o + .15 + .7 * vec2( h21( gi + o ), h21( gi + o + 19.7 ) ) - gf; float d = dot( r, r ); if ( d < d1 ) { d2 = d1; d1 = d; mr = r; } else if ( d < d2 ) d2 = d; }
    float ed = ( sqrt( d2 ) - sqrt( d1 ) ) * 3.1 * .62, seal = step( .6, vn( vW.xz * .07 + 60. ) ); float cw = mix( .004 + .008 * n5, .022, seal ), aa = dist * .0011 + .003; col = mix( col, mix( col * .35, vec3( .040, .041, .043 ), seal ), nd * .55 * on * ( 1. - smoothstep( cw, cw + aa, ed ) ) * min( 1., cw / aa * 1.2 ) ); }
  if ( ci != ${code.park} && uEdgeAt.w > 0. ) { vec2 mc = vW.xz / vec2( 21., 26. ), mi = floor( mc ), o = ( mi + .25 + .5 * vec2( h21( mi + 3.3 ), h21( mi + 8.1 ) ) ) * vec2( 21., 26. ), r = vW.xz - o; float l = length( r ); if ( l < .5 && textureLod( uEdge, ( o - uEdgeAt.xy ) * uEdgeAt.z + .5, 4. ).r > .985 ) { float aa = dist * .0012 + .004; vec2 h = abs( fract( r / .075 ) - .5 ); float pat = smoothstep( .1, .2, min( h.x, h.y ) ) * ( 1. - smoothstep( 6., 18., dist ) ); vec3 lid = vec3( .115, .108, .10 ) * ( .7 + .5 * pat ); lid = mix( lid, vec3( .035 ), 1. - smoothstep( .008, .008 + aa, abs( l - .33 ) ) ); col = mix( mix( lid, vec3( .27, .262, .245 ), smoothstep( .345, .345 + aa, l ) ), col, smoothstep( .46, .46 + aa, l ) ); } }
  col *= .80 + .26 * n1 + .16 * n2; }
else if ( ci == ${code.retain} || ci == ${code.wall} ) { col *= .72 + .45 * n2; float streak = vn( vec2( uv.x * 1.7, uv.y * .12 ) ); col *= .8 + .3 * streak; }
else if ( up && ( ci == ${code.paved} || ci == ${code.ped} || ci == ${code.deck} ) ) { float fd = 1. - smoothstep( 70., 380., dist ); vec2 q = vW.xz / 3.6, qi = floor( q ), qf = abs( fract( q ) - .5 ) * 3.6, w_ = vec2( length( vec2( px.x, py.x ) ), length( vec2( px.z, py.z ) ) ); vec2 ln = 1. - smoothstep( vec2( 0. ), w_ + .018, 1.8 - qf ); float jl = max( ln.x * min( 1., .03 / ( w_.x + .012 ) ), ln.y * min( 1., .03 / ( w_.y + .012 ) ) );
  if ( mus ) { qi = floor( ml ); vec2 mf = ( .5 - abs( fract( ml ) - .5 ) ) * vec2( 1.25, 1.55 ); float mw = max( w_.x, w_.y ); jl = 1.1 * ( 1. - smoothstep( .014, .03 + mw, min( mf.x, mf.y ) ) ) * min( 1., .05 / ( mw + .02 ) ); col = ta.rgb * al * vec3( .86, .85, .83 ) * ( .80 + .34 * h21( qi + 5. ) ); } // 미술관 앞은 잔디 칸과 같은 자로 돌판을 나눈다
  float damp = smoothstep( .48, .78, vn( vW.xz * .13 + 11. ) * .6 + n2 * .4 ), spot = vn( vW.xz * 2.1 ); col *= ( .90 + .15 * h21( qi ) ) * ( 1. - .24 * damp ) * ( .82 + .22 * n1 ) * ( 1. - .10 * smoothstep( .6, .9, spot ) * fd ) * ( 1. - .5 * jl ); }
else if ( up && ci == ${code.granite ?? 97} ) { // 정문 광장: 크고 밝은 화강석 판을 어긋나게 깔았다
  vec2 q = vec2( dot( vW.xz, vec2( .995, .1 ) ), dot( vW.xz, vec2( -.1, .995 ) ) ) / vec2( 1.8, .9 ); q.x += .5 * mod( floor( q.y ), 2. ); vec2 qi = floor( q ), qf = ( .5 - abs( fract( q ) - .5 ) ) * vec2( 1.8, .9 ); float w_ = max( length( vec2( px.x, py.x ) ), length( vec2( px.z, py.z ) ) ), jl = ( 1. - smoothstep( .004, .012 + w_, min( qf.x, qf.y ) ) ) * min( 1., .014 / ( w_ + .006 ) );
  col *= ( .95 + .09 * h21( qi ) ) * ( .95 + .08 * n1 ) * ( 1. - .06 * smoothstep( .5, .85, n2 ) ) * ( 1. - .42 * jl ); }
else if ( up && ( ci == ${code.side} || ci == ${code.foot} ) ) { // 구간마다 다른 블록: 붉은 갈색, 밝은 회색, 바랜 황토
  float rg = vn( vW.xz * .0058 + 50. ), lum = dot( al, vec3( .333 ) ), g1 = smoothstep( .44, .52, rg ), g2 = smoothstep( .66, .74, rg ), old_ = vn( vW.xz * .021 + 70. );
  float bw_ = length( vec2( length( px.xz ), length( py.xz ) ) ); if ( g1 > 0. ) {  vec2 bq = vW.xz * mat2( .8, .6, -.6, .8 ) / vec2( .6, .3 ); bq.x += .5 * mod( floor( bq.y ), 2. ); float bt = h21( floor( bq ) ), bj = 1. - smoothstep( .008, .02 + bw_, min( ( .5 - abs( fract( bq.x ) - .5 ) ) * .6, ( .5 - abs( fract( bq.y ) - .5 ) ) * .3 ) ); bj *= min( 1., .014 / ( bw_ + .006 ) );
  vec3 slab_ = mix( vec3( .300, .290, .268 ), vec3( .305, .268, .215 ), g2 ) * ( .90 + .16 * bt ) * mix( 1., lum, .35 ) * ( 1. - .45 * bj ); col = mix( col, slab_, g1 ); } col *= ( .84 + .20 * n2 * ( .5 + n1 ) ) * ( 1. - .16 * smoothstep( .45, .8, old_ ) * n2 ); }
else col *= .88 + .24 * n2 * ( .5 + n1 );
if ( ci == ${code.fall ?? 98} ) { float v_ = vW.y - 136.4, a = vn( vec2( ( vW.x + vW.z ) * 5.5, vW.y * .55 + uTime * 2.6 ) ) * .6 + vn( vec2( ( vW.x - vW.z ) * 15., vW.y * 1.5 + uTime * 4.4 ) ) * .4; if ( a < .34 - .10 * smoothstep( 2., 0., v_ ) ) discard; col = vec3( .62, .68, .72 ) * ( .55 + .9 * a ); }
#ifndef FARLAND
if ( uEdgeAt.w > 0. && wN.y > .7 && dist < 62. ) { vec2 e = ( vW.xz - uEdgeAt.xy ) * uEdgeAt.z + .5, eb = min( e, 1. - e ); float ek = smoothstep( .0, .08, min( eb.x, eb.y ) ) * ( 1. - smoothstep( 40., 62., dist ) );
  bool rd = ci == ${code.road} || ci == ${code.park} || ci == ${code.lot}, vg = ${opt.paint ? 'false' : `ci == ${code.grass} || ci == ${code.wood}`}, wk = ci == ${code.side} || ci == ${code.ped} || ci == ${code.foot} || ci == ${code.paved} || ci == ${code.granite ?? 97};
  if ( ek > 0. && ( rd || vg || wk ) ) { vec4 far4 = textureLod( uEdge, e, 5. ), c3 = textureLod( uEdge, e, 3.6 ); float n6 = vn( vW.xz * 3.1 + 5. ), n7 = vn( vW.xz * 9. );
    if ( rd && max( far4.g, far4.b ) > .01 && max( c3.g, c3.b ) > .02 ) { vec4 r = ring( e, .30 ); float gut = smoothstep( .3, .6, max( r.g, r.b ) ); vec3 cc = vec3( .285, .275, .255 ) * ( .72 + .34 * n6 + .18 * n7 ); vec2 lp = vW.xz - floor( vW.xz / 8. ) * 8.; col = mix( col, cc, gut * ek * .92 ); float dirt = smoothstep( .08, .6, max( c3.g, c3.b ) ); col *= 1. - .30 * dirt * ( .4 + .8 * n6 ) * ek; }
    if ( ( wk || vg ) && c3.r > .02 ) { vec4 r = ring( e, .17 ), r2 = ring( e, .205 ); float k = smoothstep( .3, .6, r.r ), k2 = smoothstep( .3, .6, r2.r ); vec2 gd = vec2( textureLod( uEdge, e + vec2( uEdgeAt.z * .5, 0. ), 2.5 ).r - textureLod( uEdge, e - vec2( uEdgeAt.z * .5, 0. ), 2.5 ).r, textureLod( uEdge, e + vec2( 0., uEdgeAt.z * .5 ), 2.5 ).r - textureLod( uEdge, e - vec2( 0., uEdgeAt.z * .5 ), 2.5 ).r ); gd = normalize( gd + 1e-5 ); vec2 lp = vW.xz - ( floor( vW.xz / 9. ) + .5 ) * 9.; float s = dot( lp, vec2( -gd.y, gd.x ) ), jt = 1. - smoothstep( .006, .012 + dist * .0012, abs( fract( s ) - .5 ) ); vec3 cc = vec3( .43, .42, .395 ) * ( .80 + .22 * n6 + .16 * n7 + .10 * h21( vec2( floor( s + .5 ), 3. ) ) ) * ( 1. - .5 * jt ); if ( ci == ${code.side} || ci == ${code.foot} ) { vec4 r3 = ring( e, .46 ); float k3 = smoothstep( .35, .6, r3.r ), bj2 = 1. - smoothstep( .006, .014 + dist * .0012, abs( fract( s * 3.3 ) - .5 ) / 3.3 ); col = mix( col, vec3( .205, .198, .186 ) * ( .82 + .3 * n6 ) * ( 1. - .35 * bj2 ), k3 * ek * .85 ); } col = mix( col, col * .45, k2 * ( 1. - k ) * ek ); col = mix( col, cc, k * ek ); }
    else if ( vg && c3.b > .02 ) { float un = smoothstep( .80, .97, c3.b ); col = mix( col, vec3( .150, .130, .098 ) * al * ( .72 + .36 * n6 + .22 * n7 ), un * ek ); float k = smoothstep( .3, .6, ring( e, .10 ).b ) * ( 1. - un ); /* 데크 밑은 풀 없는 흙 */ col = mix( col, vec3( .30, .29, .265 ) * ( .7 + .4 * n7 ), k * ek ); }
    if ( ! vg ) { float near_ = smoothstep( .02, .42, c3.g ), cl = 1. - smoothstep( 22., 45., dist ); col = mix( col, vec3( .105, .088, .058 ) * al, ek * .62 * smoothstep( .35, .95, near_ + n6 * .5 - .25 ) * ( wk ? 1. : .8 ) ); col = leaves_( col, vW.xz, ek * cl * ( .30 * near_ * near_ * smoothstep( .25, .8, n6 ) + .012 * smoothstep( .45, .8, n2 ) ) ); }
    else { float br = smoothstep( .02, .4, max( c3.r, c3.b ) ); col = mix( col, vec3( .135, .108, .066 ) * al, ek * .55 * br * smoothstep( .35, .7, n6 ) ); col = leaves_( col, vW.xz, ek * ( 1. - smoothstep( 16., 34., dist ) ) * ( ci == ${code.wood} ? .10 : .035 ) * ( .4 + 1.2 * n6 ) ); } } }
if ( ci == ${code.white} || ci == ${code.yellow} ) { float w_ = vn( vW.xz * 11. ) * .6 + vn( vW.xz * 23. ) * .4; col = mix( col * .92, vec3( .19, .182, .17 ), ( .22 + .55 * n2 ) * smoothstep( .50, .74, w_ + n2 * .15 ) * ( 1. - smoothstep( 30., 90., dist ) * .5 ) ); }
#endif
diffuseColor.rgb = col; gRough = clamp( nr.r * tb.y, .05, 1. ); if ( ci == ${code.wood} || ci == ${code.far} || ci == ${code.grass} ) gRough = 1.; gNtex = vec3( nr.g, nr.b, 0. );`)
      .replace('#include <roughnessmap_fragment>', 'float roughnessFactor = gRough;').replace('#include <metalnessmap_fragment>', 'float metalnessFactor = tb.z;')
      .replace('#include <normal_fragment_maps>', `
{ vec2 b = ( gNtex.yx * 2. - 1. ) * tb.w * ( 1. - smoothstep( 40., 260., dist ) ); vec3 T1 = up ? vec3( 1., 0., 0. ) : normalize( vec3( -wN.z, 0., wN.x ) + 1e-5 ), B1 = up ? vec3( 0., 0., -1. ) : vec3( 0., 1., 0. );
if ( isWater ) { vec2 q = vW.xz; float fd = 1. - smoothstep( 20., 170., dist ); b = vec2( 0. ); float am = .020, fq = .9; for ( int i = 0; i < 4; i++ ) { vec2 z = q * fq + uTime * vec2( .16, .11 ) * ( i % 2 == 0 ? 1. : -1. ) * sqrt( fq ); float c0 = vn( z ); b += am * ( i > 1 ? fd : 1. ) * vec2( vn( z + vec2( .35, 0. ) ) - c0, vn( z + vec2( 0., .35 ) ) - c0 ); q = mat2( .8, .6, -.6, .8 ) * q; fq *= 2.3; am *= .62; } b *= .35 + .9 * n1; wN = vec3( 0., 1., 0. ); }
vec3 w = wN + T1 * b.x + B1 * b.y; if ( bw.y < .999 ) { float kn = tb.w * ( 1. - smoothstep( 40., 260., dist ) ); vec2 ny = ( gNtex.yx - vec2( .5 ) * bw.y ) * 2., nx = ( nrX.bg * 2. - 1. ) * bw.x, nz = ( nrZ.bg * 2. - 1. ) * bw.z; w = wN + kn * vec3( ny.x + nz.x, nx.y + nz.y, -ny.y + nx.x ); }
#ifdef FARLAND
w = normalize( w + gFar );
#endif
w = normalize( w ); normal = normalize( ( viewMatrix * vec4( w, 0. ) ).xyz ); }`)
      .replace('#include <aomap_fragment>', `
#ifndef FARLAND
vec4 fl = field( vW, wN ); float ao = mix( .16, 1., fl.a ) * fCan; reflectedLight.indirectDiffuse *= ao * vec3( 1.05, 1., .93 ) * ( ci == ${code.granite ?? 97} ? .74 : 1. ); reflectedLight.indirectDiffuse += diffuseColor.rgb * ( fl.rgb + vec3( .30, .27, .22 ) * .62 * fCover * smoothstep( 9., 3., fUp ) * ( .30 + .70 * smoothstep( .02, .45, fl.a ) ) ); reflectedLight.indirectSpecular *= isWater ? .22 : ao * ao; if ( ! isWater ) { float rg_ = smoothstep( .6, .85, material.roughness ); reflectedLight.directSpecular *= mix( 1., .22, rg_ ); reflectedLight.indirectSpecular *= mix( 1., .5, rg_ ); } /* 거친 바닥은 해를 마주 봐도 하얗게 번지지 않는다 */
#endif`)
      .replace('#include <opaque_fragment>', `
#ifndef FARLAND
if ( isWater ) { bool own = uProbeAt.w > 0. && distance( vW.xz, uProbeAt.xz ) < uProbeAt.w; // 못: 못 가운데서 한 번 찍은 둘레 모습을 거리에 맞춰 비춘다
  vec3 V = normalize( vW - cameraPosition ), wn = normalize( ( vec4( normal, 0. ) * viewMatrix ).xyz ), R = reflect( V, wn ); R.y = abs( R.y ); vec3 p = vW - uProbeAt.xyz; float r = uProbeAt.w * 1.15, b = dot( p, R ), t = -b + sqrt( max( b * b - dot( p, p ) + r * r, 0. ) );
  float F = .04 + .96 * pow( 1. - max( dot( -V, wn ), 0. ), 4.2 ), rim = 1. - smoothstep( 0., .75, vAO ); vec3 q = p + R * t; vec3 mir; if ( own ) mir = textureLod( uProbe, q, 1.2 ).rgb * .6 + textureLod( uProbe, q + vec3( 0., r * .05, 0. ), 2.6 ).rgb * .4; else { float hz = .20 + .16 * vn( vec2( atan( R.x, R.z ) * 5., 2. ) ); mir = mix( vec3( .035, .055, .024 ), mix( vec3( .62, .73, .90 ), vec3( .26, .42, .78 ), smoothstep( .1, .8, R.y ) ), smoothstep( hz - .06, hz + .05, R.y ) ); } mir = min( mir, vec3( 2.2 ) ) * .82;
  vec3 deep = mix( vec3( .026, .044, .027 ), vec3( .046, .058, .030 ), n2 * .6 + rim * .4 ); if ( vW.z < -640. && vW.x < -290. ) { deep = vec3( .040, .044, .050 ) * ( .9 + .2 * step( .5, fract( vW.x * .4 ) ) ); F = min( max( F, .10 ), .52 ); mir *= .62; } outgoingLight = mix( deep * ( .5 + .5 * vAO ), mir, clamp( F, 0., .9 ) ); outgoingLight += vec3( 1., .93, .8 ) * 5. * pow( max( dot( R, ${v3(SUN)} ), 0. ), 900. ) * step( .4, max( directLight.color.r, 0. ) ); { float sp = distance( vW.xz, vec2( 108.6, 696. ) ); if ( sp < 9. ) { float fo = smoothstep( .35, .9, vn( vW.xz * 5. - uTime * 1.6 ) * .6 + vn( vW.xz * 13. + uTime * 2.4 ) * .4 + .55 - sp * .13 ); outgoingLight = mix( outgoingLight, vec3( .75, .80, .82 ), fo * .85 ); } }
}
if ( ci == ${code.glass} && abs( wN.y ) < .3 ) { // 유리 안쪽: 얕은 방 하나를 어림해 천장등과 뒷벽을 비친다
  vec3 V = normalize( vW - cameraPosition ), T = normalize( vec3( -wN.z, 0., wN.x ) ); float fy = max( fUp, 0. ), into = max( -dot( V, wN ), .03 ), dBack = 6.5 / into, dCeil = V.y > 0. ? ( 3. - min( fy, 2.95 ) ) / V.y : 1e3, dFloor = V.y < 0. ? fy / -V.y : 1e3, d = min( dBack, min( dCeil, dFloor ) ); vec3 P = vW + V * d; vec2 r = vec2( dot( P, T ), dot( P - vW, -wN ) );
  float fd = 1. - smoothstep( 60., 200., dist ), day = exp( -r.y * .32 ); vec3 c = d == dCeil ? vec3( .15, .145, .13 ) : d == dFloor ? vec3( .12, .105, .085 ) * ( .5 + 1.1 * day ) : vec3( .17, .155, .13 ) * ( .7 + .3 * step( .5, fract( r.x / 3.7 ) ) );
  if ( d == dCeil ) c += vec3( 1.5, 1.4, 1.2 ) * fd * step( abs( fract( r.x / 2.6 ) - .5 ), .22 ) * step( abs( fract( r.y / 2.2 ) - .5 ), .06 ); c = mix( vec3( .10, .098, .09 ), c, .25 + .75 * fd );
  outgoingLight = c * .55 * ( 1. - .6 * pow( 1. - into, 3. ) ) + outgoingLight; }
#endif
#include <opaque_fragment>`);
    if (opt.far) s.fragmentShader = '#define FARLAND\n' + s.fragmentShader;
  };
  m.customProgramCacheKey = () => 'ground' + (opt.far ? 'F' : '') + (opt.paint ? 'P' : '');
  return m;
}
// 건물: B의 정점색을 읽어 유리·벽돌·콘크리트를 가르고 질감과 반사를 입힌다.
// 유리는 창 안쪽에 방(바닥·벽·천장등·블라인드)이 있는 것처럼 시선을 따라가 그리고, 비스듬할수록 하늘과 나무를 비춘다.
export const CUTS = { n: { value: 0 }, a: { value: Array.from({ length: 4 }, () => new THREE.Vector4()) }, b: { value: Array.from({ length: 4 }, () => new THREE.Vector4()) } };
const ROOM = `
uniform float uKind; flat varying vec4 bayW;
vec2 along( vec3 N ) { float a = floor( atan( N.x, -N.z ) * 28.6479 + .5 ) / 28.6479; return vec2( cos( a ), sin( a ) ); }
vec3 room( vec3 P, vec3 V, vec3 N, out float shut ) { // 창 안쪽의 방. 따로 난 창은 그 창을 가운데 둔 방 하나, 이어진 유리벽은 7.2m마다 기둥이 선 넓은 방. uKind: 0 사무실, 1 침실, 2 도서관
  vec2 T2 = along( N ); vec3 T = vec3( T2.x, 0., T2.y ); bool solo = bayW.w > 0.; vec2 cell = vec2( solo ? max( bayW.w * 2. + .9, 3. ) : 7.2, 3.6 ), uv = solo ? vec2( dot( P - bayW.xyz, T ), P.y - bayW.y ) / cell + .5 : vec2( dot( P, T ), P.y ) / cell, id = floor( uv ), f = fract( uv ); if ( solo ) id += floor( bayW.xy * vec2( .73, .28 ) + bayW.z * vec2( .61, 0. ) ); vec3 d = vec3( dot( V, T ), V.y, max( -dot( V, N ), .02 ) );
  bool bed = uKind == 1., lib = uKind == 2.; float r1 = grain( id * 1.7 + 3.1 ), r2 = grain( id * 2.3 + 11.7 ), r3 = grain( id * 3.1 + 5.3 ), hall = bed ? 0. : 1. - step( 3.5, solo ? bayW.y : P.y ), deep = bed ? 3.8 : hall > 0. ? 12. : lib ? 9. : 5.4;
  vec2 t = ( step( vec2( 0. ), d.xy ) - f ) * cell / ( d.xy + sign( d.xy ) * 1e-4 + 1e-6 ); float tz = deep / d.z, k = min( min( t.x, t.y ), tz ); vec3 h = vec3( f * cell, 0. ) + d * k; float in_ = clamp( h.z / deep, 0., 1. ), lit = step( hall > 0. ? .55 : lib ? .6 : bed ? .93 : .84, r3 );
  vec3 wall = mix( vec3( .33, .31, .27 ), vec3( .24, .26, .28 ), r1 ), c;
  if ( tz <= min( t.x, t.y ) ) { c = wall * .7;
    if ( lib ) { vec2 b = vec2( h.x * 22., h.y * 2.7 ); float bk = grain( floor( b ) + id ); c = mix( vec3( .10, .07, .05 ), mix( vec3( .20, .09, .06 ), mix( vec3( .08, .12, .17 ), vec3( .30, .27, .20 ), step( .6, bk ) ), step( .3, bk ) ), step( .12, fract( b.y ) ) * step( h.y, 2.3 ) ); }
    else if ( hall > 0. ) c = mix( c * .8, vec3( .05, .045, .04 ), .55 * step( abs( fract( h.x * .28 + r1 ) - .5 ), .2 ) * step( h.y, 2.3 ) );
    else c = mix( c, vec3( .11, .075, .05 ), step( abs( h.x - cell.x * ( .25 + .5 * r2 ) ), .45 ) * step( h.y, 2.1 ) * step( .35, r3 ) ); }
  else if ( t.y < t.x ) { if ( d.y > 0. ) { vec2 q = vec2( h.x, h.z ) / vec2( 2.4, 1.8 ), g = abs( fract( q ) - .5 ); c = vec3( .27 ) + ( bed ? 0. : step( g.x, .25 ) * step( g.y, .06 ) ) * mix( .10, 1.7, lit ); } else c = mix( vec3( .15, .12, .09 ), vec3( .24, .23, .21 ), max( hall, step( .6, r1 ) ) ); }
  else c = wall;
  { float w = ( bed ? 1.1 : 1.7 + r2 * 1.6 ) / d.z; if ( w < k ) { vec3 q = vec3( f * cell, 0. ) + d * w; float top = bed ? .55 : lib && hall < 1. ? 1.9 : .75 + .4 * step( .55, fract( q.x * .55 + r1 ) ) * step( .35, fract( q.x * 1.3 ) ); c = mix( c, bed ? mix( vec3( .30, .28, .25 ), vec3( .12, .15, .20 ), step( .5, r3 ) ) : lib ? mix( vec3( .09, .06, .04 ), vec3( .19, .13, .09 ), grain( floor( q.xy * vec2( 20., 3. ) ) ) ) : mix( c, vec3( .10, .085, .07 ) + .06 * r3, hall > 0. ? .42 : 1. ), step( q.y, top ) * step( .3 + r1 * .5, q.x ) * step( q.x, cell.x - .3 - r3 * .6 ) ); } } // 침대, 서가, 책상
  c *= mix( .62, .07, sqrt( in_ ) ) + lit * vec3( .26, .245, .21 ) + .02; float x = f.x * cell.x, side = min( x, cell.x - x );
  if ( ! solo ) c = mix( c, wall * ( .42 + .2 * smoothstep( 0., .2, side ) ), 1. - smoothstep( .17, .17 + max( fwidth( P.y ), .004 ) * 1.5, side ) ); // 칸막이 앞 기둥
  if ( bed ) { float hw = solo ? bayW.w : 1.4, u = abs( x - cell.x * .5 ) / hw, open = r2 < .22 ? .02 : r2 < .7 ? .35 + r1 * .3 : .72; shut = step( open, u ); c = mix( c, mix( vec3( .34, .30, .23 ), r3 > .66 ? vec3( .17, .24, .19 ) : vec3( .30, .30, .31 ), step( .4, r3 ) ) * ( .72 + .2 * sin( x * 38. + 2. * sin( x * 9. ) ) ), shut * .94 ); } // 커튼
  else { float drop = lib || r2 < .38 ? 0. : ( r2 - .30 ) * 1.25; shut = ( 1. - hall ) * step( 1. - drop, f.y ); c = mix( c, mix( vec3( .34, .33, .30 ), vec3( .22, .25, .27 ), step( .7, r1 ) ) * ( .84 + .16 * step( .3, fract( P.y * 14. ) ) ), shut * .92 ); } // 블라인드
  return c;
}`;
export function buildingMaterial(far, kind = 0) {
  const m = new THREE.MeshStandardMaterial({ vertexColors: true, flatShading: true, side: THREE.DoubleSide });
  m.onBeforeCompile = s => { finishFacades(s); Object.assign(s.uniforms, FIELD, { uCn: CUTS.n, uCa: CUTS.a, uCb: CUTS.b, uKind: { value: kind } }); s.vertexShader = s.vertexShader.replace('varying vec3 facadePosition;', 'varying vec3 facadePosition; flat varying vec4 bayW;\n#ifdef USE_INSTANCING\nattribute vec4 bay;\n#endif').replace('facadePosition = ', `bayW = vec4( 0. );\n#ifdef USE_INSTANCING\nbayW = vec4( mat3( modelMatrix ) * ( instanceMatrix * vec4( bay.xyz, 1. ) ).xyz, bay.w );\n#endif\nfacadePosition = `); if (!s.vertexShader.includes('bayW = vec4( 0. )')) throw Error('외벽 꼭짓점 셰이더가 바뀌었습니다'); const put = (a, b) => { if (!s.fragmentShader.includes(a)) throw Error('외벽 셰이더 조각이 바뀌었습니다: ' + a); s.fragmentShader = s.fragmentShader.replace(a, b); };
    put('float seams(', GLSL + 'uniform int uCn; uniform vec4 uCa[ 4 ], uCb[ 4 ]; vec3 inside; float shut, gFres, tint = 0.; ' + ROOM + '\nfloat seams(');
    put('normalize(vec2(-N.z,N.x)+.00001)', 'along(N)'); // 면의 방향을 2도 단위로 맞춰 가까이서 줄눈이 톱니처럼 떨리지 않게
    put('(grain(floor(tile)+7.3)-.5)', '(fract(id*17.3)-.5)'); put('mix(vec3(1.),vec3(.90,.885,.86),smoothstep(.42,.86,run)*(1.-.55*smoothstep(.2,.06,mean)))', '1.-vec3(.10,.115,.14)*clamp((run-.42)*2.27,0.,1.)*clamp(mean*4.,.45,1.)');
    put('float run=stain(vec2(uv.x*2.7,uv.y*.22))*.6+stain(uv*vec2(.5,.31)+19.)*.4;', 'vec2 rw=sin(vec2(uv.x*2.9+1.9*sin(uv.x*.53+uv.y*.21),uv.x*.83+uv.y*.37)); float run=.52+.25*rw.x+.2*rw.y;'); // 비 자국은 노이즈 여덟 번 대신 물결 두 번으로 그린다
    put('vec3 p=facadePosition,', `for ( int i = 0; i < uCn; i++ ) { vec2 cd = uCb[ i ].xy - uCa[ i ].xy; float cl = length( cd ); cd /= cl; vec2 cq = vFogW.xz - uCa[ i ].xy; float cu = dot( cq, cd ); if ( cu > -.8 && cu < cl + .8 && abs( cq.x * cd.y - cq.y * cd.x ) < uCa[ i ].z && vFogW.y > uCb[ i ].z && vFogW.y < uCb[ i ].w ) discard; } // 도려낸 통로
    vec3 p=facadePosition,`);
    put('    diffuseColor.rgb=c;', `    inside = vec3( 0. ); if ( glazing > .5 ) { vec3 Vw = normalize( vFogW - cameraPosition ), Nw = dot( N, Vw ) > 0. ? -N : N; { vec3 v0 = vColor.rgb; float hi_ = max( v0.g, v0.b ), sa_ = 1. - min( v0.r, min( v0.g, v0.b ) ) / max( hi_, .01 ); tint = roof ? 0. : smoothstep( .43, .60, sa_ ) * smoothstep( .17, .24, hi_ ); float cl_ = dot( c, vec3( .3, .55, .15 ) ); c = mix( vec3( cl_ ) * vec3( .97, 1., 1.02 ), c, .52 + .30 * tint ); c = max( c, 0. ); } // 색유리(38·940·137-1동 등)는 모형의 색을 살린다
      vec3 hue = c / max( max( c.r, c.g ), max( c.b, .02 ) ); float fr = pow( 1. - clamp( -dot( Vw, Nw ), 0., 1. ), 5. ); gFres = .125 + .70 * fr; if ( ! roof && range > 150. ) inside = c * 1.5 + .012; else if ( ! roof ) { inside = room( p, Vw, Nw, shut ) * mix( mix( vec3( .78, .82, .81 ), vec3( .95 ), step( p.y, 3.6 ) ), hue, .5 ) * mix( .80, 1.05, step( p.y, 3.6 ) ) * ( 1. - fr ); inside = mix( inside, c * 1.5 + .012, .16 + .84 * smoothstep( 50., 150., range ) ); } if ( tint > 0. ) inside = mix( inside, c * 1.35, .55 * tint ); gFres += .07 * tint * ( 1. - fr ); c = vec3( gFres ) * mix( vec3( .93, 1., 1.04 ), hue * 1.2, .4 + .25 * tint ); gloss = .07; }
    else { float cl_ = dot( c, vec3( .25, .62, .13 ) ); if ( roof && N.y > 0. ) c = max( mix( vec3( cl_ ), c, 1.55 ), 0. ) * mix( .50, .78, smoothstep( .28, .62, cl_ ) ); else c = max( mix( vec3( cl_ ), c, 1.16 ), 0. ) * mix( .94, .86, smoothstep( .4, .75, cl_ ) ); } // 햇빛과 톤 매핑을 거치면 옅어지는 만큼 미리 눌러 둔다
    diffuseColor.rgb=c;`);
    if (far) put('vec3 c=vColor.rgb;', `vec3 c = vColor.rgb; bool band = vColor.a < .998; if ( band ) { float pr = ( vColor.a * 255. - 1. ) / 200.; vec2 Tn = normalize( vec2( -N.z, N.x ) + .00001 ); float fu = dot( p.xz, Tn ) / 3.6, aw = clamp( fwidth( fu ), .001, 1. ), e = abs( fract( fu ) - .5 ) * 2., k = smoothstep( 1. - pr - aw, 1. - pr + aw, e ); k = mix( k, pr, smoothstep( .35, .9, aw ) ); c = k > .5 ? c : vec3( .045, .075, .105 ); band = k <= .5; }`);
    put('float crown=2.+7.*stain(vec2(along*.13,3.))+2.4*stain(vec2(along*.8,uv.y*.5));', 'float crown=6.7+2.4*sin(along*.31+1.5*wv_)+1.1*wv_;'); // 비친 나무 윤곽은 노이즈 대신 물결로
    put('float pale=.5+.5*dot(normalize(N.xz+.0001),vec2(-.616,.788));', 'float pale=.5+.5*side_;'); put('float along=uv.x+N.x*31.+N.z*17.;', 'float along=uv.x+side_*31., wv_=sin(along*1.27+uv.y*.9);'); put('mix(vec3(.50,.56,.62),vec3(1.12),pale)', 'mix(vec3(.34,.44,.62),vec3(1.06,1.1,1.14),smoothstep(.1,.95,pale))'); // 해와 45도 어긋난 쪽을 기준으로 삼아 네 면의 하늘빛이 모두 다르다
    put('float metalnessFactor=.24*glazing;', 'float metalnessFactor=glazing;');
    put('reflectedLight.indirectDiffuse*=occlusion;', `vec3 gIn = vec3( 0. ), wn = ( vec4( normal, 0. ) * viewMatrix ).xyz; float side_ = dot( wn.xz, vec2( -.927, .375 ) ); if ( glazing > .5 ) { vec3 Vg = normalize( vFogW - cameraPosition ); float ry = Vg.y - 2. * dot( Vg, wn ) * wn.y, hill = .13 + .035 * sin( Vg.x * 23. + 2. * sin( Vg.z * 11. ) ); reflectedLight.indirectSpecular *= mix( vec3( .16, .20, .14 ), vec3( 1. ), smoothstep( hill - .03, hill + .05, ry ) ); gIn = inside * .55 * mix( 1., .42 + .72 * smoothstep( -.7, .9, side_ ), .35 + .65 * tint ); }
      { vec4 fl = field( vFogW, wn ); occlusion = mix( .16, 1., fl.a ) * mix( 1., fCan, .7 ); reflectedLight.indirectDiffuse *= occlusion; float low = fCover * smoothstep( 9., 3., fUp ); { float cov = low * ( 1. - fl.a ); reflectedLight.indirectSpecular = mix( reflectedLight.indirectSpecular, gFres * vec3( .16, .145, .12 ), glazing > .5 ? min( 1., cov * 1.5 ) : 0. ); reflectedLight.indirectDiffuse += gIn * mix( 1., .58, smoothstep( .1, .6, cov ) );
        if ( glazing > .5 && range < 150. ) { vec3 Vg = normalize( vFogW - cameraPosition ), Rg = Vg - 2. * dot( Vg, wn ) * wn; if ( Rg.y < -.01 ) { vec2 gu = ( vFogW.xz + Rg.xz * min( max( fUp, .1 ) / -Rg.y, 45. ) - uBox.xy ) * uBox.zw; vec4 gr = textureLod( uRad, gu, 1.6 ); reflectedLight.indirectSpecular += gFres * 2.2 * uOn * gr.rgb * smoothstep( -.01, -.12, Rg.y ); } } } // 땅 쪽을 비추는 유리에는 앞바닥의 밝기와 색이 어린다
 // 지붕 밑 유리는 하늘 대신 맞은편 벽을 비춘다

      reflectedLight.indirectDiffuse += ( glazing > .5 ? vec3( 0. ) : diffuseColor.rgb ) * ( fl.rgb * mix( 1., .55 + .45 * smoothstep( .05, .5, fl.a ), fCover ) + vec3( .30, .27, .22 ) * .62 * low * ( .30 + .70 * smoothstep( .02, .45, fl.a ) ) );
      if ( wn.y < -.9 && low > .1 && fUp > .4 ) { vec2 lq = abs( fract( vFogW.xz / vec2( 4.2, 3.4 ) ) - .5 ) * vec2( 4.2, 3.4 ), lw = fwidth( vFogW.xz ) + .01; float lamp = ( 1. - smoothstep( .60 - lw.x, .60 + lw.x, lq.x ) ) * ( 1. - smoothstep( .09 - lw.y, .09 + lw.y, lq.y ) ) * smoothstep( .45, .15, fl.a ); reflectedLight.indirectDiffuse += lamp * vec3( .62, .58, .50 ) * smoothstep( .30, .06, fl.a ); } }`); };
  m.customProgramCacheKey = () => far ? 'facadesF' : 'facades'; return m;
}
export function skyMesh(tex) {
  const m = new THREE.Mesh(new THREE.SphereGeometry(1, 48, 32), new THREE.ShaderMaterial({ side: THREE.BackSide, depthWrite: false, depthTest: false, uniforms: { t: { value: tex }, env: { value: 0 } },
    vertexShader: 'varying vec3 d; void main() { d = position; vec4 p = projectionMatrix * mat4( mat3( viewMatrix ) ) * vec4( position, 1. ); gl_Position = p.xyww; }',
    fragmentShader: `uniform sampler2D t; uniform float env; varying vec3 d; void main() { vec3 n = normalize( d ); float a = atan( n.x, -n.z ) - ${SKY_TURN.toFixed(4)}; vec2 uv = vec2( fract( a / 6.2831853 + ${(214.1 / 360).toFixed(5)} ), 1. - ( ( .5 - asin( clamp( n.y, -.04, 1. ) ) / 3.14159265 ) * 1024. ) / 536. ); vec3 c = textureGrad( t, uv, vec2( 0. ), vec2( 0. ) ).rgb; c = c * .8 / max( 1.004 - c, .012 );
      float s = max( dot( n, ${v3(SUN)} ), 0. ); c = min( c, vec3( 14. ) ); { float g = dot( c, vec3( .25, .6, .15 ) ); float bl = clamp( ( c.b - c.r ) / max( c.b, .01 ) * 1.9 - .15, 0., 1. ) * ( 1. - env ); c = mix( vec3( g ), c, env > .5 ? .42 : .78 + .45 * bl ) * 1.42 * mix( vec3( 1. ), vec3( .46, .64, .84 ), bl ) + vec3( .085, .095, .105 ) * ( 1. - .7 * bl ); } { vec3 hz = mix( vec3( .78, .84, .91 ), vec3( 1.02, .97, .88 ), .6 * pow( max( dot( normalize( vec3( n.x, .001, n.z ) ), normalize( vec3( ${SUN.x.toFixed(4)}, 0., ${SUN.z.toFixed(4)} ) ) ), 0. ), 3. ) ); c = mix( c, hz, .92 * exp( -max( n.y, 0. ) * mix( 9.5, 6.5, env ) ) ); } if ( n.y < 0. ) c = mix( vec3( .78, .84, .91 ), vec3( .15, .145, .115 ), env * smoothstep( 0., -.12, n.y ) ); c *= env > .5 ? 1. : 1.; c += ( 1. - env ) * vec3( 1., .94, .82 ) * ( 30. * smoothstep( .99985, .99995, s ) + .5 * pow( s, 350. ) );
      gl_FragColor = vec4( c, 1. );
      #include <tonemapping_fragment>
      #include <colorspace_fragment>
    }` })); m.frustumCulled = false; m.renderOrder = -10; return m;
}
