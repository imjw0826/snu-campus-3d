import * as THREE from 'three';
import { GTAOPass } from './assets/jsm/postprocessing/GTAOPass.js';
import { UnrealBloomPass } from './assets/jsm/postprocessing/UnrealBloomPass.js';
import { FullScreenQuad } from './assets/jsm/postprocessing/Pass.js';

// The scene is drawn into a high-range buffer first, then:
// 1. ambient occlusion darkens creases, corners and the ground under things
//    (worked out from the depth buffer alone, so the scene is drawn only once),
// 2. a faint bloom lets the sun and bright sky glow past edges,
// 3. the tone curve, a light colour grade and a soft vignette finish the frame.
const FINAL = {
  uniforms: { tDiffuse: { value: null }, toneMappingExposure: { value: 1 }, grade: { value: 0 }, vignette: { value: 0 }, warm: { value: 0 } },
  vertexShader: 'varying vec2 vUv;void main(){vUv=uv;gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);}',
  fragmentShader: `uniform sampler2D tDiffuse;uniform float grade,vignette,warm;varying vec2 vUv;
  #include <tonemapping_pars_fragment>
  void main(){
    vec3 c=CustomToneMapping(texture2D(tDiffuse,vUv).rgb);
    // Grade: a little more contrast and colour, warm light and cooler shade.
    float l=dot(c,vec3(.2126,.7152,.0722));
    c=mix(vec3(l),c,1.+.1*grade);
    c=mix(c,c*c*(3.-2.*c),.16*grade);
    c*=mix(vec3(1.),mix(vec3(.985,.995,1.02),mix(vec3(1.01,1.,.985),vec3(1.05,1.,.93),warm),smoothstep(.1,.7,l)),grade);
    vec4 o=sRGBTransferOETF(vec4(clamp(c,0.,1.),1.));
    vec2 v=vUv-.5;o.rgb*=1.-vignette*smoothstep(.25,.95,dot(v,v)*2.2);
    // Dither so the open sky shows no bands.
    o.rgb+=(fract(sin(dot(gl_FragCoord.xy,vec2(12.9898,78.233)))*43758.5453)-.5)/255.;
    gl_FragColor=o;
  }`,
};

export class Post {
  constructor(renderer, scene) {
    this.renderer = renderer; this.scene = scene; this.size = new THREE.Vector2(); this.aoScale = 1;
    const depthTexture = new THREE.DepthTexture(1, 1); depthTexture.type = THREE.UnsignedIntType;
    this.frame = new THREE.WebGLRenderTarget(1, 1, { type: THREE.HalfFloatType, samples: 4, depthTexture });
    this.mid = new THREE.WebGLRenderTarget(1, 1, { type: THREE.HalfFloatType, depthBuffer: false });
    this.passes = new Map();
    this.bloom = new UnrealBloomPass(new THREE.Vector2(256, 256), .16, .55, 1.35);
    this.final = new FullScreenQuad(new THREE.ShaderMaterial({ ...FINAL, uniforms: THREE.UniformsUtils.clone(FINAL.uniforms), depthTest: false, depthWrite: false, toneMapped: false }));
  }
  // One occlusion pass per camera: the walking view and the map project differently.
  occlusion(camera) {
    let pass = this.passes.get(camera);
    if (!pass) {
      pass = new GTAOPass(this.scene, camera, 2, 2);
      pass.setGBuffer(this.frame.depthTexture);
      // Depth far off is too coarse for occlusion; it fades out with distance instead of speckling.
      const m = pass.gtaoMaterial; m.uniforms.aoFade = { value: new THREE.Vector2(1e5, 1e6) };
      m.fragmentShader = m.fragmentShader.replace('void main() {', 'uniform vec2 aoFade;\nvoid main() {').replace('ao = pow(ao, scale);', 'ao = mix(pow(ao, scale), 1., smoothstep(aoFade.x, aoFade.y, -viewPos.z));'); m.needsUpdate = true;
      pass.updatePdMaterial({ lumaPhi: 10, depthPhi: 2, normalPhi: 3, radius: 8, rings: 2, samples: 16 });
      pass.updateGtaoMaterial({ samples: 12, scale: 1.4, thickness: 2 });
      this.passes.set(camera, pass); this.sized = null;
    }
    return pass;
  }
  fit() {
    const s = this.renderer.getDrawingBufferSize(this.size), key = `${s.x}x${s.y}x${this.aoScale}`;
    if (this.sized === key) return;
    this.sized = key; this.frame.setSize(s.x, s.y); this.mid.setSize(s.x, s.y); this.bloom.setSize(s.x, s.y);
    for (const pass of this.passes.values()) pass.setSize(Math.max(2, Math.round(s.x * this.aoScale)), Math.max(2, Math.round(s.y * this.aoScale)));
  }
  render(camera, { ao = true, aoRadius = 1.2, aoIntensity = .9, aoFade = [1e5, 1e6], bloom = false, grade = 0, vignette = 0, warm = 0 } = {}) {
    const r = this.renderer;
    if (ao) this.occlusion(camera);
    this.fit();
    r.setRenderTarget(this.frame); r.render(this.scene, camera);
    let source = this.frame;
    if (ao) {
      const pass = this.occlusion(camera);
      pass.gtaoMaterial.uniforms.radius.value = aoRadius; pass.gtaoMaterial.uniforms.aoFade.value.set(...aoFade); pass.blendIntensity = aoIntensity;
      pass.render(r, this.mid, this.frame); source = this.mid;
    }
    if (bloom) this.bloom.render(r, null, source);
    const u = this.final.material.uniforms;
    u.tDiffuse.value = source.texture; u.toneMappingExposure.value = r.toneMappingExposure; u.grade.value = grade; u.vignette.value = vignette; u.warm.value = warm;
    r.setRenderTarget(null); this.final.render(r);
  }
}
