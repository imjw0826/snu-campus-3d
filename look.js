import * as THREE from 'three';
import { Sky } from './assets/jsm/objects/Sky.js';
import { lite } from './device.js?v=20261225-b';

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

// Physical daylight sky (Preetham model). Its radiance is scaled so that the
// tone curve keeps the blue of a clear Seoul afternoon instead of washing out.
export function daySky() {
  const sky = new Sky();
  sky.material.uniforms.skyGain = { value: 1 };
  sky.material.fragmentShader = sky.material.fragmentShader
    .replace('void main() {', 'uniform float skyGain;\nvoid main() {')
    .replace('gl_FragColor = vec4( retColor, 1.0 );', 'gl_FragColor = vec4( retColor * skyGain, 1.0 );');
  const u = sky.material.uniforms;
  u.turbidity.value = 4.2; u.rayleigh.value = 1.35; u.mieCoefficient.value = .0038; u.mieDirectionalG.value = .82; u.skyGain.value = .4;
  sky.scale.setScalar(1000); sky.frustumCulled = false; sky.renderOrder = -10;
  return sky;
}
// Points the sky's sun along the direction the sunlight comes from.
export function aimSky(sky, direction) { sky.material.uniforms.sunPosition.value.copy(direction).normalize(); }

// Image-based light from the same sky, so shade is blue-ish and glass mirrors
// the real sky colour. A dimmed ground half stands in for the land below.
export function skyLight(renderer, sky) {
  const scene = new THREE.Scene(), copy = new Sky();
  copy.material = sky.material; copy.scale.setScalar(10); scene.add(copy);
  const ground = new THREE.Mesh(new THREE.CircleGeometry(8, 24).rotateX(-Math.PI / 2), new THREE.MeshBasicMaterial({ color: '#5f6656' }));
  ground.position.y = -.4; scene.add(ground);
  const pmrem = new THREE.PMREMGenerator(renderer), texture = pmrem.fromScene(scene, .01).texture;
  pmrem.dispose(); ground.geometry.dispose(); ground.material.dispose();
  return texture;
}
