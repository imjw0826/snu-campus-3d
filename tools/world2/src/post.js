import * as THREE from 'three';
// 화면 마무리: 넓은 밝기 범위로 그린 뒤 틈새 그늘(AO) → 밝은 곳 번짐 → 톤매핑·색보정
const VS = 'varying vec2 v; void main() { v = uv; gl_Position = vec4( position.xy, 0., 1. ); }';
// 그리는 넓이(sc.xy)만 줄여도 되게, 그림을 읽는 자리는 모두 이 비율로 옮기고 가장자리(sc.zw)를 넘지 않게 한다
const SC = { value: new THREE.Vector4(1, 1, 1, 1) }, TX = 'uniform vec4 sc; vec4 T( sampler2D t, vec2 u ) { return textureLod( t, min( u * sc.xy, sc.zw ), 0. ); }\n';
const pass = (uniforms, fragmentShader, defines = {}) => new THREE.ShaderMaterial({ uniforms: { ...uniforms, sc: SC }, defines, vertexShader: VS, fragmentShader: TX + fragmentShader.replace(/texture2D\(/g, 'T('), depthTest: false, depthWrite: false });
export class Post {
  constructor(r, tier) {
    this.r = r; this.s = 1; this.ao = true; this.bloom = !!tier.bloom; this.cam = new THREE.OrthographicCamera(-1, 1, 1, -1, 0, 1); this.quad = new THREE.Mesh(new THREE.PlaneGeometry(2, 2)); this.quad.frustumCulled = false; this.scene = new THREE.Scene(); this.scene.add(this.quad);
    const hdr = tier.small && r.extensions.has('EXT_color_buffer_float'); // 태블릿은 한 점에 4바이트(R11G11B10)로 담아 여러 겹 그림판을 반으로 줄인다
    const H = THREE.HalfFloatType, o = { depthBuffer: false, minFilter: THREE.LinearFilter, magFilter: THREE.LinearFilter };
    this.main = new THREE.WebGLRenderTarget(4, 4, { ...(hdr ? { type: THREE.UnsignedInt101111Type, format: THREE.RGBFormat } : { type: H }), samples: tier.samples || 4, depthTexture: new THREE.DepthTexture(4, 4, THREE.UnsignedIntType) });
    this.a = new THREE.WebGLRenderTarget(4, 4, { ...o, type: H, format: THREE.RGFormat }); this.b = this.a.clone(); this.c = new THREE.WebGLRenderTarget(4, 4, { ...o, type: H }); this.d = this.c.clone();
    const P = { value: new THREE.Matrix4() }, I = { value: new THREE.Matrix4() }, px = this.px = { value: new THREE.Vector2() }; this.P = P; this.I = I; this.qx = { value: new THREE.Vector2() };
    const near = 'uniform vec2 nf; float lin( float d ) { return nf.x * nf.y / ( nf.y - d * ( nf.y - nf.x ) ); }'; this.nf = { value: new THREE.Vector2(.25, 9000) };
    this.mAO = pass({ d: { value: this.main.depthTexture }, P, I, px, nf: this.nf }, `uniform highp sampler2D d; uniform mat4 P, I; uniform vec2 px; varying vec2 v; ${near}
vec3 at( vec2 u ) { float z = texture2D( d, u ).r; float l = lin( z ); vec2 n = u * 2. - 1.; return vec3( n.x * I[ 0 ][ 0 ], n.y * I[ 1 ][ 1 ], -1. ) * l; }
void main() { float z0 = texture2D( d, v ).r; vec3 p = at( v ); if ( z0 > .999999 || -p.z > 420. ) { gl_FragColor = vec4( 1., -p.z, 0., 1. ); return; }
  vec3 l = at( v - vec2( px.x, 0. ) ), r = at( v + vec2( px.x, 0. ) ), t = at( v + vec2( 0., px.y ) ), b = at( v - vec2( 0., px.y ) ); vec3 dx = abs( l.z - p.z ) < abs( r.z - p.z ) ? p - l : r - p, dy = abs( b.z - p.z ) < abs( t.z - p.z ) ? p - b : t - p; vec3 n = normalize( cross( dx, dy ) );
  float D = -p.z, R = clamp( D * .055, .55, 7. ), s = R * P[ 1 ][ 1 ] * .5 / D; s = min( s, .16 ); float an = fract( 52.9829189 * fract( dot( floor( gl_FragCoord.xy ), vec2( .06711056, .00583715 ) ) ) ) * 6.2831853, o = 0.; vec2 as = vec2( px.y / px.x, 1. ); as.x = P[ 0 ][ 0 ] / P[ 1 ][ 1 ];
  for ( int i = 0; i < N; i++ ) { float f = ( float( i ) + .5 ) / float( N ), a = an + float( i ) * 2.39996; vec3 q = at( v + vec2( cos( a ), sin( a ) ) * as * s * sqrt( f ) ) - p; float k = dot( q, q ); o += max( 0., dot( q, n ) / sqrt( k + 1e-4 ) - .06 - D * .0006 ) * ( 1. - smoothstep( R * R * .5, R * R * 2., k ) ); }
  float ao = clamp( 1. - 1.75 * o / float( N ), 0., 1. ); gl_FragColor = vec4( mix( ao, 1., smoothstep( 180., 420., D ) ), D, 0., 1. ); }`, { N: tier.ao });
    this.mBlur = pass({ t: { value: null }, px, dir: { value: new THREE.Vector2() } }, `uniform sampler2D t; uniform vec2 px, dir; varying vec2 v; void main() { vec2 c = texture2D( t, v ).rg; float s = c.r, w = 1.; for ( int i = -3; i <= 3; i++ ) { if ( i == 0 ) continue; vec2 q = texture2D( t, v + dir * px * float( i ) ).rg; float k = exp( -float( i * i ) * .12 ) * max( 0., 1. - abs( q.g - c.g ) / ( .02 * c.g + .05 ) ); s += q.r * k; w += k; } gl_FragColor = vec4( s / w, c.g, 0., 1. ); }`);
    this.mDown = pass({ t: { value: this.main.texture }, px: this.qx }, 'uniform sampler2D t; uniform vec2 px; varying vec2 v; void main() { vec3 s = vec3( 0. ); for ( int i = 0; i < 4; i++ ) { vec3 c = min( texture2D( t, v + px * ( vec2( i & 1, i >> 1 ) - .5 ) ).rgb, vec3( 12. ) ); s += max( c - 1.5, 0. ); } gl_FragColor = vec4( s * .25, 1. ); }');
    this.mGlow = pass({ t: { value: null }, px: this.qx, dir: { value: new THREE.Vector2() } }, 'uniform sampler2D t; uniform vec2 px, dir; varying vec2 v; void main() { vec3 s = vec3( 0. ); float w = 0.; for ( int i = -8; i <= 8; i++ ) { float k = exp( -float( i * i ) * .035 ); s += texture2D( t, v + dir * px * float( i ) * 1.6 ).rgb * k; w += k; } gl_FragColor = vec4( s / w, 1. ); }');
    this.mOut = pass({ t: { value: this.main.texture }, a: { value: null }, g: { value: null }, d: { value: this.main.depthTexture }, k: { value: new THREE.Vector2(1, 0) }, px, nf: this.nf }, `uniform sampler2D t, a, g; uniform highp sampler2D d; uniform vec2 k, px; varying vec2 v; ${near}
void main() { vec3 c = texture2D( t, v ).rgb;
  if ( k.x > 0. ) { float D = lin( texture2D( d, v ).r ), s = 0., w = 1e-4; for ( int i = 0; i < 4; i++ ) { vec2 q = texture2D( a, v + px * ( vec2( i & 1, i >> 1 ) - .5 ) ).rg; float m = 1e-3 + max( 0., 1. - abs( q.g - D ) / ( .04 * D + .05 ) ); s += q.r * m; w += m; } float o = s / w; float l = dot( c, vec3( .3, .6, .1 ) ); o = mix( o, 1., .45 * smoothstep( .25, 1.1, l ) ); c *= mix( vec3( o ), vec3( 1. ), vec3( .06, .03, 0. ) ); }
  c += texture2D( g, v ).rgb * k.y; gl_FragColor = vec4( c, 1. );
  #include <tonemapping_fragment>
  c = gl_FragColor.rgb; float y = dot( c, vec3( .2126, .7152, .0722 ) ); float gr = clamp( ( c.g - max( c.r, c.b ) ) / max( c.g, .02 ), 0., 1. ); c = max( mix( vec3( y ), c, 1.26 - .26 * smoothstep( .05, .55, gr ) ), 0. ); c.r += .045 * gr * c.g; c.b += .035 * gr * c.g; gl_FragColor.rgb = c;
  #include <colorspace_fragment>
  c = gl_FragColor.rgb; c = mix( c, c * c * ( 3. - 2. * c ), .80 ); c += ( fract( 52.9829189 * fract( dot( gl_FragCoord.xy, vec2( .06711056, .00583715 ) ) ) ) - .5 ) / 255.; gl_FragColor = vec4( c, 1. ); }`);
  }
  // 마무리 셰이더는 내려받는 동안 미리 맡긴다
  ahead() { for (const [m, to] of [[this.mAO, this.a], [this.mBlur, this.a], ...(this.bloom ? [[this.mDown, this.c], [this.mGlow, this.c]] : []), [this.mOut, null]]) { this.quad.material = m; this.r.setRenderTarget(to); this.r.compile(this.scene, this.cam); } this.r.setRenderTarget(null); }
  size() { const s = this.r.getDrawingBufferSize(new THREE.Vector2()), w = Math.max(2, s.x), h = Math.max(2, s.y), hw = w >> 1, hh = h >> 1; this.main.setSize(w, h); this.a.setSize(hw, hh); this.b.setSize(hw, hh); this.c.setSize(w >> 2, h >> 2); this.d.setSize(w >> 2, h >> 2); this.scale(this.s); }
  // 조작 중 해상도: 그림판을 다시 만들지 않으므로 매 장 바꿔도 멈칫하지 않는다
  scale(k) { const W = this.main.width, H = this.main.height, w = Math.max(2, Math.round(W * k / 4) * 4), h = Math.max(2, Math.round(H * k / 4) * 4), full = k >= .995; this.s = full ? 1 : k; const u = full ? W : w, v = full ? H : h; this.main.viewport.set(0, 0, u, v); for (const t of [this.a, this.b]) t.viewport.set(0, 0, u >> 1, v >> 1); for (const t of [this.c, this.d]) t.viewport.set(0, 0, u >> 2, v >> 2); SC.value.set(u / W, v / H, full ? 1 : (u - 1.5) / W, full ? 1 : (v - 1.5) / H); this.px.value.set(2 / u, 2 / v); this.qx.value.set(4 / u, 4 / v); }
  draw(m, to) { this.quad.material = m; this.r.setRenderTarget(to); this.r.render(this.scene, this.cam); }
  render(scene, camera) {
    const r = this.r; r.setRenderTarget(this.main); r.render(scene, camera); const auto = r.shadowMap.needsUpdate; this.P.value.copy(camera.projectionMatrix); this.I.value.copy(camera.projectionMatrixInverse); this.nf.value.set(camera.near, camera.far); const u = this.mOut.uniforms;
    if (this.ao) { this.draw(this.mAO, this.a); this.mBlur.uniforms.t.value = this.a.texture; this.mBlur.uniforms.dir.value.set(1, 0); this.draw(this.mBlur, this.b); this.mBlur.uniforms.t.value = this.b.texture; this.mBlur.uniforms.dir.value.set(0, 1); this.draw(this.mBlur, this.a); u.a.value = this.a.texture; }
    if (this.bloom) { this.draw(this.mDown, this.c); const g = this.mGlow.uniforms; g.t.value = this.c.texture; g.dir.value.set(1, 0); this.draw(this.mGlow, this.d); g.t.value = this.d.texture; g.dir.value.set(0, 1); this.draw(this.mGlow, this.c); u.g.value = this.c.texture; }
    u.k.value.set(this.ao ? 1 : 0, this.bloom ? .16 : 0); this.draw(this.mOut, null); r.shadowMap.needsUpdate = auto;
  }
}
