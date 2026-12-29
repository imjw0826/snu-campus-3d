import * as THREE from 'three';
import { Kit, kitMaterial } from '../../mesh-kit.js?v=20261225-d';
import { lite } from '../../device.js?v=20261225-d';
import { createVehicles } from './index.js';
import { rider } from './models.js';
import { controls } from './controls.js';

// A closed practice road, independent of campus loading, with a constant uphill grade.
const scene = new THREE.Scene(),
  camera = new THREE.PerspectiveCamera(60, 1, 0.08, 280);
const renderer = new THREE.WebGLRenderer({ antialias: !lite });
document.body.append(renderer.domElement);
renderer.setPixelRatio(Math.min(devicePixelRatio, lite ? 1.15 : 1.5));
function resize() {
  renderer.setSize(innerWidth, innerHeight);
  camera.aspect = innerWidth / innerHeight;
  camera.updateProjectionMatrix();
}
window.addEventListener('resize', resize);
resize();
scene.background = new THREE.Color('#c5deeb');
scene.fog = new THREE.FogExp2('#dae9ee', 0.009);
const sun = new THREE.DirectionalLight('#fff1d4', 2.3);
sun.position.set(38, 60, -25);
sun.castShadow = true;
sun.shadow.mapSize.setScalar(lite ? 1024 : 2048);
Object.assign(sun.shadow.camera, { left: -32, right: 32, top: 32, bottom: -32, near: 1, far: 160 });
sun.shadow.normalBias = 0.032;
renderer.shadowMap.enabled = true;
scene.add(sun, sun.target, new THREE.HemisphereLight('#ecf7ff', '#c6b99d', 1.75));
const points = [
  [0, -90],
  [0, 0],
  [0, 90],
];
for (const s of [1, -1]) {
  if (s < 0) points.push([60, -90]);
  for (let i = 1; i <= 36; i++)
    points.push([30 - s * 30 * Math.cos((i * Math.PI) / 36), s * (90 + 30 * Math.sin((i * Math.PI) / 36))]);
}
const heightAt = (x, z) => z * 0.045;
const obstacles = [];
const world = {
  roads: [{ type: 'service', oneway: true, half: 5, points }],
  heightAt,
  collides(x, z, r) {
    return (
      Math.abs(x - 30) > 46 - r ||
      Math.abs(z) > 135 - r ||
      obstacles.some(([a, b]) => Math.hypot(x - a, z - b) < r + 0.32)
    );
  },
};
const ground = new Kit();
ground.box(30, -0.2, 0, 550, 0.2, 550, '#91ad74');
for (let i = 1; i < points.length; i++) {
  const [x, z] = points[i - 1],
    [u, v] = points[i],
    dx = u - x,
    dz = v - z,
    l = Math.hypot(dx, dz);
  function strip(a, b, left, right, h, color) {
    const pt = (t, d) => [x + (dx * t + dz * d) / l, h, z + (dz * t - dx * d) / l];
    ground.face([pt(a, left), pt(b, left), pt(b, right), pt(a, right)], color, 0, [0, 1, 0]);
  }
  strip(-0.34, l + 0.34, -5, 5, 0.026, '#636a70');
  for (const side of [-1, 1]) {
    strip(-0.65, l + 0.65, side * 6.5 - 1.55, side * 6.5 + 1.55, 0.014, '#c9c8ba');
    strip(-0.34, l + 0.34, side * 4.6 - 0.07, side * 4.6 + 0.07, 0.037, '#f7f3e4');
  }
  for (let j = 0; j < l; j += 8) strip(j, Math.min(j + 2.3, l), -0.074, 0.074, 0.036, '#faf8ea');
}
const surface = ground.mesh(false, true);
surface.rotation.x = -Math.atan(0.045);
surface.scale.z = Math.hypot(1, 0.045);
scene.add(surface);
const trees = new Kit();
for (const x of [-9, 9, 51, 69])
  for (let z = -110; z <= 110; z += 10) {
    if (x === 9 && Math.abs(z) <= 30) continue;
    const y = heightAt(x, z);
    obstacles.push([x, z]);
    trees.cylinder(x, y, z, 0.23, 0.13, 4, '#72594a');
    trees.sphere(x, y + 5, z, 2.8, 3.1, 2.8, '#527855');
    trees.sphere(x + 0.9, y + 6, z + 0.7, 2.3, 2.64, 2.1, '#7b9a56');
  }
for (const x of [-17, 77])
  for (let z = -130; z <= 130; z += 4) {
    const y = heightAt(x, z);
    trees.box(x, y - 0.16, z, 1, 1.55, 4.05, '#4a6944');
  }
scene.add(trees.mesh());
const avatar = new THREE.Group(),
  poses = ['stand', 'ride'].map((pose, i) => {
    const mesh = new THREE.Mesh(rider(!!i), kitMaterial);
    mesh.position.y = i ? -0.29 : -0.18;
    mesh.castShadow = true;
    avatar.add(mesh);
    return mesh;
  });
scene.add(avatar);
let mount,
  prompt,
  timer,
  heading = 0;
const events = new THREE.EventDispatcher();
const bus = {
  on(name, fn) {
    events.addEventListener(name, fn);
    return () => events.removeEventListener(name, fn);
  },
  emit(type, data) {
    events.dispatchEvent({ type, ...data });
  },
};
const player = {
  position: avatar.position,
  heading: 0,
  mode: 'foot',
  ride(r) {
    mount = r;
    this.mode = 'ride';
    avatar.visible = r.visible;
  },
  leave(x = this.position.x, z = this.position.z) {
    mount = null;
    this.mode = 'foot';
    avatar.visible = true;
    this.position.set(x, heightAt(x, z), z);
    bus.emit('player:leave');
  },
};
const notice = document.querySelector('#notice');
const hud = {
  slot: () => document.querySelector('#status'),
  toast(text, { seconds }) {
    clearTimeout(timer);
    notice.textContent = text;
    notice.hidden = false;
    timer = setTimeout(() => (notice.hidden = true), seconds * 1000);
  },
  prompt(opts) {
    prompt = opts;
    return {
      set(data) {
        Object.assign(opts, data);
      },
      remove() {
        prompt = null;
      },
    };
  },
};
const ui = controls(
  () => {
    if (prompt?.visible) prompt.run();
  },
  () => true,
);
const input = { move: { x: 0, y: 0 }, held: (key) => key === 'jump' && ui.down('brake') };
const buttons = document.querySelectorAll('nav button');
let feature;
function spawn(i) {
  feature?.dispose();
  player.leave(7, [0, 2.7, 8, -9][i]);
  player.heading = heading = 0;
  // Keep the parking bay anchored at the origin on every reset.
  const z = player.position.z;
  player.position.z = 0;
  feature = createVehicles({ world, scene, camera, player, lite, hud, events: bus, input });
  player.leave(7, z);
  buttons.forEach((button, j) => button.setAttribute('aria-pressed', i === j));
}
buttons.forEach((button, i) => (button.onclick = () => spawn(i)));
spawn(0);
let last = performance.now();
function frame(now) {
  const dt = THREE.MathUtils.clamp((now - last) / 1000, 0, 0.05);
  last = now;
  const p = player.position;
  input.move.x = +ui.down('right') - ui.down('left');
  input.move.y = +ui.down('up') - ui.down('down');
  if (!mount) {
    player.heading -= input.move.x * dt * 2.1;
    const x = p.x + Math.sin(player.heading) * dt * input.move.y * 4,
      z = p.z + Math.cos(player.heading) * dt * input.move.y * 4;
    if (!world.collides(x, z, 0.35)) p.set(x, heightAt(x, z), z);
  }
  feature.update(dt);
  if (mount) {
    p.fromArray(mount.seat).applyQuaternion(mount.object.quaternion).add(mount.object.position);
    player.heading = mount.object.rotation.y;
  }
  poses[0].visible = mount?.pose !== 'ride';
  poses[1].visible = !poses[0].visible;
  avatar.rotation.y = player.heading;
  const delta = player.heading - heading;
  heading += Math.atan2(Math.sin(delta), Math.cos(delta)) * (1 - Math.exp(-7 * dt));
  const { height, distance, fov } = mount?.view || { height: 1.25, distance: 5, fov: 57 };
  const d = distance * Math.max(1, 0.78 / camera.aspect);
  camera.position.set(p.x - Math.sin(heading) * d, p.y + height + d * 0.34, p.z - Math.cos(heading) * d);
  camera.lookAt(p.x, p.y + height, p.z);
  camera.fov = fov;
  camera.updateProjectionMatrix();
  sun.position.copy(p).add(offset);
  sun.target.position.copy(p);
  ui.update(mount, prompt?.visible ? prompt.text : '');
  renderer.render(scene, camera);
}
const offset = new THREE.Vector3(38, 60, -25);
renderer.setAnimationLoop(frame);
