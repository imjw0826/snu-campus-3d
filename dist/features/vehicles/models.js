import * as THREE from 'three';
import { Kit, PAT, kitMaterial } from '../../mesh-kit.js?v=20261229-a';
import { CARS } from '../../cars.js?v=20261229-a';

const black = '#212a31',
  alloy = '#bbcccf',
  green = '#138769',
  coral = '#ea603b',
  glass = '#314651';
function ring(k, y, z, r, w, color) {
  k.tube(
    Array.from({ length: 33 }, (_, i) => {
      const a = (i * Math.PI) / 16;
      return [0, y + r * Math.sin(a), z + r * Math.cos(a), w];
    }),
    color,
  );
}
function cycle(bike) {
  const k = new Kit(),
    paint = bike ? green : coral,
    r = bike ? 0.34 : 0.125,
    span = bike ? 0.55 : 0.44;
  for (const z of [-span, span]) {
    ring(k, r, z, r - 0.027, 0.028, black);
    ring(k, r, z, r - 0.06, 0.012, alloy);
    for (let i = 0; i < 10; i++) {
      const a = (i * Math.PI) / 5;
      k.beam([0, r, z], [0, r + (r - 0.06) * Math.sin(a), z + (r - 0.06) * Math.cos(a)], 0.006, alloy);
    }
    k.sphere(0, r, z, 0.058, 0.05, 0.05, black);
  }
  if (bike) {
    for (const s of [-1, 1]) {
      const hub = [s * 0.045, r, -span];
      k.beam(hub, [0, 0.81, -0.18], 0.025, paint);
      k.beam(hub, [0, 0.32, -0.04], 0.025, paint);
      k.beam([s * 0.045, r, span], [0, 0.77, 0.39], 0.035, paint);
      k.box(s * 0.11, 0.29, -0.04 + s * 0.13, 0.1, 0.025, 0.08, black);
      k.beam([s * 0.07, 0.32, -0.04], [s * 0.08, 0.32, -0.04 + s * 0.13], 0.022, black);
    }
    k.beam([0, 0.32, -0.04], [0, 0.94, -0.21], 0.046, black);
    k.beam([0, 0.32, -0.04], [0, 0.77, 0.39], 0.065, paint);
    k.beam([0, 0.78, -0.18], [0, 0.83, 0.38], 0.047, paint);
    k.sphere(0, 0.925, -0.19, 0.106, 0.045, 0.17, black);
    k.sphere(0, 0.32, -0.04, 0.052, 0.105, 0.105, black);
    k.beam([0, 0.76, 0.39], [0, 1.08, 0.34], 0.043, black);
    k.box(0, 0.76, -0.49, 0.24, 0.025, 0.38, alloy);
    k.beam([0, 0.76, -0.62], [0, 0.4, -0.55], 0.025, alloy);
  } else {
    k.box(0, 0.09, -0.04, 0.19, 0.08, 0.81, paint);
    k.box(0, 0.17, -0.04, 0.18, 0.012, 0.74, black);
    k.beam([0, r, span], [0, 1.08, 0.34], 0.067, black);
    k.beam([0, 0.15, 0.24], [0, 0.35, 0.42], 0.08, paint);
    k.beam([0, 0.4, 0.414], [0, 0.98, 0.35], 0.075, paint);
  }
  k.beam([-0.31, 1.08, 0.34], [0.31, 1.08, 0.34], 0.04, black);
  k.box(0, 1.035, 0.37, 0.088, 0.066, 0.04, '#fff5ce', PAT.lamp);
  k.box(0, bike ? 0.73 : 0.18, bike ? -0.68 : -0.49, 0.085, 0.041, 0.05, '#d42e25');
  return k.geometry();
}

export function rider(bike) {
  const k = new Kit(),
    jacket = '#285c4d',
    jeans = '#354354';
  const hip = bike ? 0.99 : 1.045,
    back = bike ? -0.19 : -0.085,
    neck = bike ? 0.035 : 0;
  k.tube(
    [
      [0, hip, back, 0.145],
      [0, hip + 0.15, back + 0.035, 0.165],
      [0, hip + 0.44, neck, 0.184],
      [0, hip + 0.5, neck, 0.09],
    ],
    jacket,
    14,
  );
  k.sphere(0, hip + 0.63, neck + 0.022, 0.124, 0.151, 0.135, '#c38a68');
  k.sphere(0, hip + 0.67, neck, 0.139, 0.14, 0.148, black);
  k.sphere(0, hip + 0.736, neck, 0.151, 0.111, 0.174, '#f6f4e9');
  k.sphere(0, hip + 0.28, back - 0.107, 0.161, 0.21, 0.117, '#eee4ce');
  for (const s of [-1, 1]) {
    const x = s * 0.1;
    k.tube(
      [
        [x * 1.4, hip + 0.4, neck, 0.069],
        [x * 2, hip + 0.17, 0.145, 0.061],
        [x * 2.5, 1.1, 0.34, 0.046],
      ],
      jacket,
    );
    k.sphere(x * 2.5, 1.08, 0.34, 0.05, 0.05, 0.055, black);
    const foot = bike ? -0.04 + s * 0.13 : s * 0.127;
    k.tube(
      [
        [x, hip, back, 0.094],
        [x, bike ? 0.67 : 0.6, bike ? 0.19 : foot + 0.045, 0.076],
        [bike ? x : x * 0.42, bike ? 0.39 : 0.25, foot, 0.052],
      ],
      jeans,
    );
    k.sphere(bike ? x : x * 0.42, bike ? 0.36 : 0.23, foot + 0.025, 0.062, 0.05, 0.127, '#f4f0e6');
  }
  return k.geometry();
}

function shuttle() {
  const k = new Kit(),
    ivory = '#faf9ee';
  k.box(0, 0.3, 0, 2.34, 2.49, 8.4, ivory);
  k.box(0, 0.47, 0, 2.38, 0.59, 8.43, green);
  k.box(0, 1.27, 0, 2.37, 1.27, 8.44, glass, PAT.carglass);
  k.box(0, 2.79, 0, 2.07, 0.1, 8, ivory);
  k.box(0, 2.89, -0.7, 1.45, 0.2, 2.5, alloy);
  for (let i = 0; i < 10; i++) k.box(0, 3.09, -1.6 + i * 0.2, 1.19, 0.018, 0.078, black);
  for (const s of [-1, 1]) {
    for (let i = 0; i < 8; i++) k.box(s * 1.19, 1.27, -4 + i * 1.14, 0.018, 1.28, 0.077, black);
    for (const z of [-2.56, 2.56]) {
      for (const [r, d, c] of [
        [0.49, 1.21, black],
        [0.31, 1.226, alloy],
        [0.145, 1.24, black],
      ]) {
        k.face(
          Array.from({ length: 24 }, (_, i) => [
            s * d,
            0.49 + r * Math.sin((i * Math.PI) / 12),
            z + r * Math.cos((i * Math.PI) / 12),
          ]),
          c,
          0,
          [s, 0, 0],
        );
      }
    }
    k.box(s * 0.88, 0.69, 4.22, 0.38, 0.14, 0.047, ivory, PAT.lamp);
    k.box(s * 0.98, 0.55, -4.23, 0.18, 0.54, 0.048, '#db4035');
    k.box(s * 1.31, 1.94, 4, 0.125, 0.38, 0.17, black);
    k.box(s * 1.2, 2.32, 4, 0.32, 0.06, 0.08, black);
    k.box(0, 0.32, s * 4.2, 2.32, 0.17, 0.16, black);
    k.box(0, 0.57, s * 4.241, 0.53, 0.14, 0.025, '#ffcf64');
    k.box(0, 2.15, s * 4.233, 1.42, 0.34, 0.033, black);
    for (let j = -2; j <= 2; j++) k.box(0.19 * j, 2.26, s * 4.256, 0.113, 0.11, 0.02, '#ffc560', PAT.lamp);
  }
  for (const z of [3.52, -0.61]) {
    k.box(-1.198, 0.36, z, 0.025, 2.16, 1.07, black);
    for (const s of [-1, 1]) k.box(-1.22, 0.59, z + s * 0.25, 0.02, 1.83, 0.415, glass, PAT.carglass);
  }
  for (let j = 0; j < 6; j++) k.box(0, 1.15 + j * 0.105, -4.239, 1.51, 0.056, 0.021, black);
  return k.geometry();
}

export function models() {
  const shapes = { bike: cycle(true), scooter: cycle(false), bus: shuttle() };
  const cars = new THREE.InstancedMesh(CARS.sedan, kitMaterial, 11);
  cars.count = 0;
  cars.castShadow = cars.receiveShadow = true;
  cars.frustumCulled = false;
  cars.instanceMatrix.setUsage(THREE.DynamicDrawUsage);
  const flip = new THREE.Matrix4().makeRotationY(Math.PI),
    transform = new THREE.Matrix4();
  const anchors = [];
  function make(kind, color) {
    const group = new THREE.Group();
    function add(geometry, material = kitMaterial) {
      const mesh = new THREE.Mesh(geometry, material);
      mesh.castShadow = mesh.receiveShadow = true;
      group.add(mesh);
      return mesh;
    }
    if (kind === 'car') {
      anchors.push({ group, paint: new THREE.Color(color) });
    } else add(shapes[kind]);
    return group;
  }
  function update() {
    cars.count = 0;
    for (const { group, paint } of anchors) {
      if (!group.visible) continue;
      group.updateMatrix();
      cars.setColorAt(cars.count, paint);
      cars.setMatrixAt(cars.count++, transform.multiplyMatrices(group.matrix, flip));
    }
    cars.instanceMatrix.needsUpdate = true;
    if (cars.instanceColor) cars.instanceColor.needsUpdate = true;
  }
  return {
    make,
    cars,
    update,
    dispose() {
      Object.values(shapes).forEach((g) => g.dispose());
      cars.dispose();
    },
  };
}
