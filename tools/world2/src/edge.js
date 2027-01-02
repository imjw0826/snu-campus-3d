import * as THREE from 'three';
// 바닥 경계 지도: 걷는 자리 둘레를 위에서 찍어 차도(R)·풀밭(G)·보도(B)가 어디인지 담는다. 경계석, 측구, 낙엽 띠를 여기서 그린다.
export const EDGE = { uEdge: { value: null }, uEdgeAt: { value: new THREE.Vector4(0, 0, 1, 0) } };
export class Edge {
  constructor(renderer, meshes, code, touch) {
    this.r = renderer; this.R = touch ? 56 : 80; const S = touch ? 1024 : 2048; this.rt = new THREE.WebGLRenderTarget(S, S, { samples: 4, generateMipmaps: true, minFilter: THREE.LinearMipmapLinearFilter, magFilter: THREE.LinearFilter, depthTexture: new THREE.DepthTexture(S, S, THREE.UnsignedShortType) }); this.at = new THREE.Vector2(1e9, 0); this.c = { value: new THREE.Vector3() };
    const g = l => l.map(k => code[k]).filter(v => v !== undefined).map(v => `k == ${v}`).join(' || ');
    const m = new THREE.ShaderMaterial({ side: THREE.DoubleSide, uniforms: { c: this.c }, vertexShader: 'attribute vec2 aux; uniform vec3 c; flat varying float a; void main() { vec4 q = modelMatrix * vec4( position, 1. ); a = aux.x; gl_Position = vec4( ( q.xz - c.xy ) * c.z, 1. - ( q.y + 50. ) / 300., 1. ); }',
      fragmentShader: `flat varying float a; void main() { int k = int( a + .5 ); gl_FragColor = vec4( ${g(['road', 'park', 'lot'])} ? 1. : 0., ${g(['grass', 'wood'])} ? 1. : 0., ${g(['side', 'ped', 'foot', 'paved', 'granite', 'stair'])} ? 1. : 0., 1. ); }` });
    this.scene = new THREE.Scene(); this.scene.matrixWorldAutoUpdate = false; this.cam = new THREE.Camera(); this.L = meshes.map(({ o, t }) => { const q = new THREE.Mesh(o.geometry, m); q.matrixAutoUpdate = false; q.matrix.copy(o.matrixWorld); q.matrixWorld.copy(o.matrixWorld); q.frustumCulled = false; this.scene.add(q); return { q, t }; });
  }
  update(x, z, on) {
    const E = EDGE.uEdgeAt.value; if (!on) { E.w = 0; return false; } E.w = 1; if (Math.hypot(x - this.at.x, z - this.at.y) < this.R * .22) return false; this.at.set(x, z); const R = this.R; this.c.value.set(x, z, 1 / R); E.set(x, z, .5 / R, 1);
    for (const { q, t } of this.L) q.visible = t.min[0] < x + R && t.max[0] > x - R && t.min[2] < z + R && t.max[2] > z - R;
    const r = this.r, old = r.getRenderTarget(), c = r.getClearColor(new THREE.Color()), a = r.getClearAlpha(), need = r.shadowMap.needsUpdate; r.shadowMap.needsUpdate = false; r.setClearColor(0, 0); r.setRenderTarget(this.rt); r.clear(); r.render(this.scene, this.cam); r.setRenderTarget(old); r.setClearColor(c, a); r.shadowMap.needsUpdate = need; EDGE.uEdge.value = this.rt.texture; return true;
  }
}
