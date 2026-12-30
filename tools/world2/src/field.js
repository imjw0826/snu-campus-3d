import * as THREE from 'three';
// 간접광: 켤 때 한 번 GPU로 굽는다. 위에서 찍은 높이로 8단 높이마다 하늘이 보이는 정도를, 햇빛 받은 땅의 밝기로 되튄 빛을 구한다.
const LV = 8, TOP = 90, BASE = 100, N0 = new THREE.DataTexture(new Uint8Array(4), 1, 1), N3 = new THREE.Data3DTexture(new Uint8Array(4), 1, 1, 1); N0.needsUpdate = N3.needsUpdate = true;
export const FIELD = { uGeo: { value: N0 }, uRad: { value: N0 }, uVis: { value: N3 }, uBox: { value: new THREE.Vector4(0, 0, 1, 1) }, uOn: { value: 0 } };
// field(자리, 법선) → rgb 땅에서 튄 빛, a 하늘이 보이는 정도. fCover 지붕 밑인지, fCan 나뭇잎 사이로 드는 하늘빛, fUp 땅에서 높이
export const GLSL = `
precision highp sampler3D; uniform sampler2D uGeo, uRad; uniform sampler3D uVis; uniform vec4 uBox; uniform float uOn; float fCover = 0., fCan = 1., fUp = 0.;
vec4 field( vec3 w, vec3 n ) {
  vec3 p = w + n * 1.7; vec2 uv = ( p.xz - uBox.xy ) * uBox.zw, e = min( uv, 1. - uv ); float inn = uOn * smoothstep( 0., .02, min( e.x, e.y ) ); if ( inn <= 0. ) return vec4( vec3( .20, .19, .16 ) * ( .5 - .45 * n.y ), 1. );
  vec4 g = textureLod( uGeo, uv, 0. ); fUp = p.y - g.r - ${BASE}.; float h = clamp( fUp, 0., ${TOP}. ); vec4 v = textureLod( uVis, vec3( uv, ( sqrt( h / ${TOP}. ) * ${LV - 1}. + .5 ) / ${LV}. ), 0. );
  fCover = smoothstep( .5, .85, g.b ) * smoothstep( .8, 2., g.g + ${BASE}. - w.y ); fCover = max( fCover, smoothstep( .3, .7, -n.y ) ); fCan = mix( 1., v.a, inn ); float vis = mix( mix( v.b, v.r / max( v.g, .04 ), smoothstep( .04, .3, v.g ) ), v.b, fCover ); // 칸이 통째로 건물에 덮이면 v.g가 0: 덮인 자리 값으로 메운다
  vec4 r = textureLod( uRad, uv, 3. ) * .6 + textureLod( uRad, uv, 5. ) * .4; vec3 rad = r.rgb / max( r.a, .03 ); rad = mix( rad, vec3( dot( rad, vec3( .3, .5, .2 ) ) ), .4 );
  vec3 b = rad * ( ( .5 - .5 * n.y ) * .92 + .10 * ( 1. - vis ) ) * mix( 1., .16 + 1.1 * v.b, fCover ) * ( 1. - .45 * h / ${TOP}. );
  return mix( vec4( vec3( .20, .19, .16 ) * ( .5 - .45 * n.y ), 1. ), vec4( b, vis ), inn );
}`;
const quad = (uniforms, fragmentShader) => new THREE.ShaderMaterial({ uniforms, depthTest: false, depthWrite: false, glslVersion: THREE.GLSL3, vertexShader: 'out vec2 v; void main() { v = uv; gl_Position = vec4( position.xy, 0., 1. ); }', fragmentShader: 'precision highp float; in vec2 v; layout( location = 0 ) out vec4 o;\n' + fragmentShader });
export function bake(r, scene, H, set, trees) { // set: { low 지면·바닥, all 지면·건물, hide 숨길 것 }
  const [x0, x1, z0, z1] = H.region, W = x1 - x0, D = z1 - z0, w = W >> 1, h = D >> 1, o = { type: THREE.HalfFloatType, minFilter: THREE.LinearFilter, magFilter: THREE.LinearFilter }, rt = (depth, x = {}) => new THREE.WebGLRenderTarget(w, h, { ...o, depthBuffer: depth, ...x });
  const cam = new THREE.OrthographicCamera(-W / 2, W / 2, D / 2, -D / 2, 10, 1600); cam.position.set((x0 + x1) / 2, 1200, (z0 + z1) / 2); cam.up.set(0, 0, 1); cam.lookAt(cam.position.x, 0, cam.position.z); cam.updateMatrixWorld(); // 그림의 v가 z와 같이 자란다
  cam.up.set(0, 0, 1); const flip = cam.matrixWorld.elements[0] < 0; // 위에서 볼 때 x가 뒤집히므로 읽을 때 되돌린다
  const hv = 'varying float vY; void main() { vec4 q = modelMatrix * vec4( position, 1. ); vY = q.y; gl_Position = projectionMatrix * viewMatrix * q; }', hf = `varying float vY; void main() { gl_FragColor = vec4( vY - ${BASE}., 0., 0., 1. ); }`;
  const top = new THREE.ShaderMaterial({ side: THREE.DoubleSide, vertexShader: hv, fragmentShader: hf }), low = new THREE.ShaderMaterial({ side: THREE.DoubleSide, vertexShader: hv, fragmentShader: hf, depthFunc: THREE.GreaterDepth });
  const leaf = new THREE.ShaderMaterial({ side: THREE.DoubleSide, vertexShader: `attribute vec4 inst; varying float vY; varying vec2 q; void main() { float k = mod( floor( inst.w / 256. ), 8. ), t = mod( inst.w, 256. ) / 12.; q = position.xy * 2.; vec4 p = modelMatrix * vec4( inst.xyz * .02 + vec3( position.x, 0., position.y ) * t * .72 * ( k > 3.5 && k < 5.5 ? 0. : 1. ) + vec3( 0., t * .82, 0. ), 1. ); vY = p.y; gl_Position = projectionMatrix * viewMatrix * p; }`, fragmentShader: `varying float vY; varying vec2 q; void main() { if ( dot( q, q ) > 1. ) discard; gl_FragColor = vec4( vY - ${BASE}., 1., 0., 1. ); }` });
  const A = rt(true), B = rt(true), C = rt(true), R = rt(true), geo = rt(false), rad = rt(false, { generateMipmaps: true, minFilter: THREE.LinearMipmapLinearFilter }), vis = new THREE.WebGL3DRenderTarget(W >> 2, D >> 2, LV, { depthBuffer: false, minFilter: THREE.LinearFilter, magFilter: THREE.LinearFilter });
  const keep = { t: r.getRenderTarget(), c: r.getClearColor(new THREE.Color()), a: r.getClearAlpha(), e: r.autoClear, f: scene.fog.density }, vs = new Map(), ms = new Map(), only = (L, m) => { scene.traverse(q => { if (q.isMesh && !vs.has(q)) vs.set(q, q.visible); }); for (const q of vs.keys()) q.visible = false; for (const q of L) { q.visible = true; if (m) { if (!ms.has(q)) ms.set(q, q.material); q.material = m; } } }, back = () => { for (const [q, m] of ms) q.material = m; ms.clear(); };
  const auto = r.shadowMap.enabled, need = r.shadowMap.needsUpdate; r.autoClear = true; r.shadowMap.needsUpdate = false; const draw = (t, d, L, m) => { only(L, m); r.setClearColor(new THREE.Color(-90, 0, 0), 0); r.state.buffers.depth.setClear(d); r.setRenderTarget(t); r.render(scene, cam); r.state.buffers.depth.setClear(1); back(); };
  draw(A, 0, set.low, low); draw(B, 1, set.all, top); draw(C, 1, trees, leaf);
  for (const [q, v] of vs) q.visible = v; for (const q of set.hide) q.visible = false; r.shadowMap.needsUpdate = need; scene.fog.density = 0; r.setClearColor(0, 0); r.setRenderTarget(R); r.render(scene, cam); scene.fog.density = keep.f; for (const [q, v] of vs) q.visible = v;
  const S = new THREE.Scene(), Q = new THREE.Mesh(new THREE.PlaneGeometry(2, 2)), oc = new THREE.OrthographicCamera(-1, 1, 1, -1, 0, 1); Q.frustumCulled = false; S.add(Q); const go = (m, t, l) => { Q.material = m; r.setRenderTarget(t, l); r.render(S, oc); }, U = flip ? 'vec2( 1. - v.x, v.y )' : 'v';
  go(quad({ a: { value: A.texture }, b: { value: B.texture }, c: { value: C.texture } }, `uniform sampler2D a, b, c; void main() { vec2 u = ${U}; float g = texture( a, u ).r, t = max( texture( b, u ).r, g ), f = texture( c, u ).r; if ( g < -80. ) g = t; o = vec4( g, t, step( 1.6, t - g ), f ); }`), geo);
  go(quad({ a: { value: R.texture }, g: { value: geo.texture } }, `uniform sampler2D a, g; void main() { float k = 1. - texture( g, v ).b; o = vec4( min( texture( a, ${U} ).rgb, vec3( 1.6 ) ) * k, k ); }`), rad);
  const mv = quad({ g: { value: geo.texture }, l: { value: 0 }, box: { value: new THREE.Vector2(W, D) } }, `uniform sampler2D g; uniform float l; uniform vec2 box;
void main() { vec4 c = texture( g, v ); float hh = max( .5, ${TOP}. * l * l ), y = c.r + hh, own = step( .5, c.b ) * step( .8, c.g - y ), open = 0., under = 0., leaf = 0.;
  for ( int k = 0; k < 14; k++ ) { float a = ( float( k ) + .5 ) * .448799, hor = 0., out_ = own > .5 ? -1. : 0.; vec2 d = vec2( cos( a ), sin( a ) ); float s = 2.6;
    for ( int i = 0; i < 9; i++, s *= 1.52 ) { vec4 q = texture( g, v + d * s / box ); float t = ( q.g - y ) / s; if ( out_ < 0. ) { if ( q.g < y + .8 ) out_ = s; } else hor = max( hor, t ); if ( i < 4 ) leaf += step( 1.2, q.a - y ); }
    float sh = hor / sqrt( 1. + hor * hor ); open += 1. - sh; under += out_ < 0. ? 0. : max( 0., 4. / sqrt( 16. + out_ * out_ ) - sh ); }
  open /= 14.; under /= 14.; o = vec4( open * ( 1. - own ), 1. - own, own > .5 ? under : open, 1. - .34 * leaf / 56. ); }`);
  for (let i = 0; i < LV; i++) { mv.uniforms.l.value = i / (LV - 1); go(mv, vis, i); }
  r.setRenderTarget(keep.t); r.setClearColor(keep.c, keep.a); r.autoClear = keep.e; for (const t of [A, B, C, R]) t.dispose();
  FIELD.uGeo.value = geo.texture; FIELD.uRad.value = rad.texture; FIELD.uVis.value = vis.texture; FIELD.uBox.value.set(x0, z0, 1 / W, 1 / D); FIELD.uOn.value = 1; return { geo, rad, vis };
}
