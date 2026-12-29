import * as THREE from 'three';
import { lite } from './device.js?v=20261225-d';
import { SHARED, pictureTexture } from './surface.js?v=20261225-d';

// Graphics quality. Phones start on the light setting; a computer can switch
// the heavier lighting and screen effects off from the toolbar.
const KEY = 'snu3d-quality';
const stored = (() => { try { return localStorage.getItem(KEY); } catch { return null; } })();
export const quality = { high: stored ? stored === 'high' : !lite };
export function setQuality(high) {
  quality.high = high;
  try { localStorage.setItem(KEY, high ? 'high' : 'low'); } catch { /* private mode */ }
}

// Distance haze: light from far away reaches the eye mixed with the sky's own
// glow, so the scene thins out exponentially rather than up to a hard line.
// fogNear is where the haze starts, fogFar where about 95% of it has built up.
THREE.ShaderChunk.fog_fragment = THREE.ShaderChunk.fog_fragment.replace(
  'float fogFactor = smoothstep( fogNear, fogFar, vFogDepth );',
  'float fogFactor = 1.0 - exp( -3.0 * max( vFogDepth - fogNear, 0.0 ) / max( fogFar - fogNear, 1.0 ) );');

// Time of day. `at` is where the sun (or moon) sits across the sky picture;
// the picture is turned so that it stands where the light comes from.
export const MOODS = {
  day: { at: .59, sun: [-150, 285, 170], light: '#fff1dc', power: 2.72, env: 1.08, hemi: .65, sky: '#dfe9f2', land: '#8d8672', exposure: .93, gain: 1.16, tint: '#ffffff', night: 0, haze: '#b9c9d8', near: 85, far: 2700, warm: .35 },
  sunset: { at: .612, sun: [-262, 92, 118], light: '#ffac68', power: 3.8, env: .96, hemi: .55, sky: '#b7bbeb', land: '#8a7461', exposure: 1.0, gain: 1.05, tint: '#ffeede', night: .28, haze: '#d6b59c', near: 90, far: 2500, warm: 1 },
  night: { at: .605, sun: [-150, 200, 150], light: '#9db8ea', power: .72, env: 1.45, hemi: .64, sky: '#8798ba', land: '#2b2a2c', exposure: 1.2, gain: .19, tint: '#7f9cdc', night: 1, haze: '#141d30', near: 60, far: 1700, warm: 0 },
};
// A dome around the walker showing a photographed sky (Poly Haven, CC0).
export function skyDome() {
  const m = new THREE.ShaderMaterial({ side: THREE.BackSide, depthWrite: false, fog: false, toneMapped: true,
    uniforms: { map: SHARED.kSkyMap, at: SHARED.kSkyAt, tint: SHARED.kSkyTint, haze: { value: new THREE.Color() }, sun: { value: new THREE.Vector3() }, glow: { value: new THREE.Color() } },
    vertexShader: 'varying vec3 vDir;void main(){vDir=position;gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);gl_Position.z=gl_Position.w*.999999;}',
    fragmentShader: `uniform sampler2D map;uniform vec3 at,tint,haze,sun,glow;varying vec3 vDir;
    float h(vec3 p){p=fract(p*.3183099+.1);p*=17.;return fract(p.x*p.y*p.z*(p.x+p.y+p.z));}
    void main(){vec3 d=normalize(vDir);float u=atan(d.z,d.x)*.15915494+at.x,v=acos(clamp(d.y,-.03,1.))/(3.14159265*.53);
      // Explicit level: the turn's seam would otherwise pick a blurred mip.
      vec3 c=textureLod(map,vec2(u,min(v,.985)),0.).rgb;
      float s=max(dot(d,sun),0.);
      if(at.z>.9){float l=dot(c,vec3(.3,.59,.11));c=mix(c,vec3(l)*vec3(.8,.95,1.2),.6);c*=c*1.6;vec3 g=floor(d*260.);float k=h(g);c+=step(.9975,k)*(1.-smoothstep(0.,.5,length(fract(d*260.)-.5)))*4.*smoothstep(.05,.35,d.y);c+=vec3(9.)*smoothstep(.99985,.9999,s);}
      c*=tint*at.y;c+=glow*(pow(s,900.)*6.+pow(s,60.)*.35+pow(s,8.)*.1);
      c=mix(haze,c,smoothstep(-.02,.13,d.y)*.55+.45*smoothstep(-.01,.03,d.y));
      gl_FragColor=vec4(c,1.);
      #include <tonemapping_fragment>
      #include <colorspace_fragment>
    }` });
  const sky = new THREE.Mesh(new THREE.SphereGeometry(900, 48, 24), m); sky.frustumCulled = false; sky.renderOrder = -10; return sky;
}
const pictures = new Map();
export const skyPicture = name => { if (!pictures.has(name)) pictures.set(name, pictureTexture(`./assets/look/sky-${name}.webp`).catch(e => { pictures.delete(name); throw e; })); return pictures.get(name); };
// Points the dome and the mirrored sky in glass at a time of day.
export function applySky(sky, name) {
  const m = MOODS[name], u = sky.material.uniforms, sun = new THREE.Vector3(...m.sun).normalize();
  SHARED.kSkyAt.value.set(m.at - Math.atan2(sun.z, sun.x) / (2 * Math.PI), m.gain, m.night); SHARED.kSkyTint.value.set(m.tint);
  SHARED.kSunDir.value.copy(sun);
  SHARED.kSunColor.value.set(m.light).multiplyScalar(m.power);
  u.haze.value.set(m.haze); u.sun.value.copy(sun); u.glow.value.set(m.light).multiplyScalar(name === 'night' ? .05 : 1);
}
// Image-based light from the same sky. A dimmed ground half stands in for the
// land below, so undersides pick up warm bounce light rather than sky blue.
const lights = new Map();
export function skyLight(renderer, sky, name) {
  if (lights.has(name)) return lights.get(name);
  const scene = new THREE.Scene(), copy = new THREE.Mesh(new THREE.SphereGeometry(10, 32, 16), sky.material); scene.add(copy);
  const ground = new THREE.Mesh(new THREE.CircleGeometry(8, 24).rotateX(-Math.PI / 2), new THREE.MeshBasicMaterial({ color: new THREE.Color((MOODS[name] || MOODS.day).land).multiplyScalar(name === 'night' ? .3 : .9) }));
  ground.position.y = -.4; scene.add(ground);
  const pmrem = new THREE.PMREMGenerator(renderer), texture = pmrem.fromScene(scene, .02).texture;
  pmrem.dispose(); copy.geometry.dispose(); ground.geometry.dispose(); ground.material.dispose(); lights.set(name, texture);
  return texture;
}
