import * as THREE from 'three';
import { patterned } from './mesh-kit.js?v=20261225-d';

// Each building model is drawn from hundreds of small meshes. Drawing them one
// by one costs one GPU call each (about 65,000 for the campus), which is what
// made the map stutter. This folds a building's meshes into a few batches:
// pieces that reuse one geometry become a single InstancedMesh, the rest are
// merged into one geometry, and plain materials that differ only in colour
// share one material with the colour stored per instance or per vertex.

// Masonry and timber tones read from the stored photo of each building.
const BRICK = {}, WOOD = { 39: '#9c917c', 64: '#7c6a55', 111: '#866850', 86: '#8c7658', 152: '#8f7350' };
for (const [color, list] of Object.entries({
  '#6b564e': '1 2 3 5 6 7 9 10 11 13 21 22 23 24 25 26 27', '#6e5048': '50 51 52 54', '#58423c': '55', '#8d6547': '53', '#87483d': '58', '#a3675c': '18 19', '#7d5243': '17',
  '#80604a': '40', '#80594a': '42', '#8f664f': '20', '#9a7767': '14', '#a27d5d': '101', '#97604f': '135 918', '#735850': '137', '#bf8a69': '142', '#8f4f40': '143', '#93584a': '203', '#b98a70': '222 75',
  '#a5634d': '502 125-2', '#bd8152': '69', '#a9685a': '74', '#74574d': '920 921 922 923 924 925 926', '#8a5f50': '931 932 933 934 935', '#8a5248': '104-1', '#7f453c': '수의대부속/동물병원', '#ae6a49': '33 30', '#8f5142': '25-1 68'
})) for (const n of list.split(' ')) BRICK[n.replace('/', ' ')] = color;
const hsl = {}, target = new THREE.Color();
// 'brick', 'wood' or null for a building material, by finish and hue.
function grain(m) {
  if (m.userData?.brick) return 'brick';
  if (!m.isMeshStandardMaterial || m.roughness < .58 || m.metalness > .22 || m.transparent || m.map) return null;
  const { r, g, b } = m.color, lum = r * .3 + g * .59 + b * .11; if (g <= 0 || lum > .62 || lum < .02) return null;
  if (r > g * 1.33 && b > g * .4 && (r - b) / r > .33 && b < g * 1.15) return 'brick';
  return r > g * 1.2 && g > b * 1.6 ? 'wood' : null;
}
function photoTone(color, kind, name) {
  if (!kind) return color; const goal = (kind === 'brick' ? BRICK : WOOD)[name]; color.getHSL(hsl);
  if (goal) return color.lerp(target.set(goal), kind === 'brick' ? .78 : .85); return hsl.l < .62 ? color.setHSL(hsl.h, hsl.s * .64, hsl.l) : color;
}

const shared = new Map();
const plainOnBeforeCompile = THREE.Material.prototype.onBeforeCompile;

// Building finishes fall into a few kinds the surface shader treats alike, so the
// small differences in gloss between buildings need no material of their own.
function finish(m) {
  if (!m.isMeshStandardMaterial || m.transparent) return m;
  const r = m.roughness, k = m.metalness;
  if (r < .42 && k > .1) return { roughness: .2, metalness: .3 };
  return k > .25 ? { roughness: .5, metalness: .4 } : { roughness: r < .62 ? .55 : .9, metalness: 0 };
}

function classOf(material) {
  const custom = material.onBeforeCompile !== plainOnBeforeCompile || material.map || material.isShaderMaterial ||
    !(material.isMeshStandardMaterial || material.isMeshLambertMaterial || material.isMeshPhongMaterial || material.isMeshBasicMaterial);
  if (custom) return { key: 'own:' + material.uuid, own: true, material };
  const m = material;
  const kind = grain(m);
  const like = finish(m);
  const key = [kind, m.type, (like.roughness ?? 0).toFixed(2), (like.metalness ?? 0).toFixed(2), m.transparent ? 1 : 0, m.opacity.toFixed(2), m.side,
    m.emissive ? m.emissive.getHexString() : '', (m.emissiveIntensity ?? 1).toFixed(2), m.flatShading ? 1 : 0, m.depthWrite ? 1 : 0,
    m.polygonOffset ? m.polygonOffsetFactor + ',' + m.polygonOffsetUnits : '', m.alphaTest].join('|');
  return { key, own: false, material, kind };
}

function sharedMaterial(cls, vertexColors) {
  if (cls.own) return cls.material;
  const key = cls.key + (vertexColors ? '|v' : '|i');
  let m = shared.get(key);
  if (!m) {
    m = cls.material.clone();
    m.color.set('#ffffff');
    if (m.isMeshStandardMaterial) { const like = finish(cls.material); m.roughness = like.roughness; m.metalness = like.metalness; }
    m.vertexColors = vertexColors;
    if (m.isMeshStandardMaterial && !m.transparent) patterned(m, cls.kind || 'auto');
    shared.set(key, m);
  }
  return m;
}

const tmpColor = new THREE.Color(), tmpMatrix = new THREE.Matrix4(), normalMatrix = new THREE.Matrix3();
const v = new THREE.Vector3();

export function mergeBuilding(root, id, name) {
  root.updateMatrixWorld(true);
  const toRoot = root.matrixWorld.clone().invert();
  const meshes = [], others = [];
  root.traverse(o => {
    if (o === root) return;
    if (o.isMesh && !Array.isArray(o.material) && !o.isSkinnedMesh && o.geometry?.attributes?.position) meshes.push(o);
    else if (o.isMesh || o.isLine || o.isLineSegments || o.isPoints || o.isSprite) others.push(o);
  });

  // Every placed piece: geometry, material class, matrix relative to root, colour.
  const byGeometry = new Map(), classes = new Map();
  for (const mesh of meshes) {
    if (!mesh.visible) continue;
    if (!classes.has(mesh.material)) classes.set(mesh.material, classOf(mesh.material));
    const cls = classes.get(mesh.material);
    const local = new THREE.Matrix4().multiplyMatrices(toRoot, mesh.matrixWorld);
    const key = mesh.geometry.uuid + '#' + cls.key;
    const vc = !!(mesh.material.vertexColors && mesh.geometry.attributes.color);
    if (!byGeometry.has(key)) byGeometry.set(key, { geometry: mesh.geometry, cls, items: [], shadow: false, vc });
    const entry = byGeometry.get(key);
    entry.shadow ||= mesh.castShadow;
    const base = mesh.material.color || tmpColor.set('#ffffff');
    if (mesh.isInstancedMesh) {
      for (let i = 0; i < mesh.count; i++) {
        mesh.getMatrixAt(i, tmpMatrix);
        const color = base.clone();
        if (mesh.instanceColor) { mesh.getColorAt(i, tmpColor); color.multiply(tmpColor); }
        photoTone(color, cls.kind, name);
        entry.items.push({ matrix: local.clone().multiply(tmpMatrix), color });
      }
    } else entry.items.push({ matrix: local, color: photoTone(base.clone(), cls.kind, name) });
  }

  const group = new THREE.Group();
  group.name = root.name; group.userData = root.userData;
  group.position.copy(root.position); group.quaternion.copy(root.quaternion); group.scale.copy(root.scale);
  const picks = [];
  const add = (mesh, shadow) => {
    mesh.castShadow = shadow; mesh.receiveShadow = true; mesh.userData.id = id;
    group.add(mesh); picks.push(mesh);
  };

  // Geometries placed many times become one InstancedMesh per class; short runs are
  // merged with the rest, which saves far more draw calls than it costs in memory.
  const leftovers = new Map();
  for (const entry of byGeometry.values()) {
    if (entry.items.length >= 4 && entry.items.length * entry.geometry.attributes.position.count > 900) {
      const material = sharedMaterial(entry.cls, entry.vc);
      const im = new THREE.InstancedMesh(entry.geometry, material, entry.items.length);
      entry.items.forEach((it, i) => { im.setMatrixAt(i, it.matrix); if (!entry.cls.own) im.setColorAt(i, it.color); });
      im.instanceMatrix.needsUpdate = true;
      im.computeBoundingSphere(); im.computeBoundingBox?.();
      add(im, entry.shadow);
    } else {
      if (!leftovers.has(entry.cls.key)) leftovers.set(entry.cls.key, { cls: entry.cls, parts: [], shadow: false });
      const bucket = leftovers.get(entry.cls.key);
      bucket.shadow ||= entry.shadow;
      for (const it of entry.items) bucket.parts.push({ geometry: entry.geometry, vc: entry.vc, ...it });
    }
  }

  // The rest is merged into one indexed geometry per class.
  for (const bucket of leftovers.values()) {
    let vertices = 0, indices = 0;
    for (const p of bucket.parts) {
      const g = p.geometry, n = g.attributes.position.count;
      vertices += n; indices += g.index ? g.index.count : n;
    }
    const position = new Float32Array(vertices * 3), normal = new Float32Array(vertices * 3);
    const color = !bucket.cls.own || bucket.parts.some(p => p.vc) ? new Float32Array(vertices * 3) : null;
    const white = new THREE.Color(1, 1, 1);
    const index = new (vertices > 65535 ? Uint32Array : Uint16Array)(indices);
    let vo = 0, io = 0;
    for (const p of bucket.parts) {
      const g = p.geometry, pos = g.attributes.position, nor = g.attributes.normal, n = pos.count;
      normalMatrix.getNormalMatrix(p.matrix);
      const flip = p.matrix.determinant() < 0;
      const vcol = p.vc ? g.attributes.color : null, tint = bucket.cls.own ? white : p.color;
      for (let i = 0; i < n; i++) {
        const offset = (vo + i) * 3;
        v.fromBufferAttribute(pos, i).applyMatrix4(p.matrix).toArray(position, offset);
        if (nor) v.fromBufferAttribute(nor, i).applyMatrix3(normalMatrix).normalize().toArray(normal, offset);
        if (color) {
          color[offset] = vcol ? tint.r * vcol.getX(i) : tint.r;
          color[offset+1] = vcol ? tint.g * vcol.getY(i) : tint.g;
          color[offset+2] = vcol ? tint.b * vcol.getZ(i) : tint.b;
        }
      }
      const src = g.index;
      const count = src ? src.count : n;
      for (let t = 0; t < count; t += 3) {
        const a = src ? src.getX(t) : t, b = src ? src.getX(t + 1) : t + 1, c = src ? src.getX(t + 2) : t + 2;
        index[io++] = vo + a; index[io++] = vo + (flip ? c : b); index[io++] = vo + (flip ? b : c);
      }
      vo += n;
    }
    const geometry = new THREE.BufferGeometry();
    geometry.setAttribute('position', new THREE.BufferAttribute(position, 3));
    geometry.setAttribute('normal', new THREE.BufferAttribute(normal, 3));
    if (color) geometry.setAttribute('color', new THREE.BufferAttribute(color, 3));
    geometry.setIndex(new THREE.BufferAttribute(index, 1));
    if (bucket.parts.some(p => !p.geometry.attributes.normal)) geometry.computeVertexNormals();
    geometry.computeBoundingSphere(); geometry.computeBoundingBox();
    add(new THREE.Mesh(geometry, sharedMaterial(bucket.cls, true)), bucket.shadow);
  }

  // Preserve material groups (including the museum's glass and sloping soffit)
  // and other primitives the single-material merger cannot represent.
  for (const o of others) {
    o.updateMatrixWorld(true);
    const local = new THREE.Matrix4().multiplyMatrices(toRoot, o.matrixWorld);
    o.removeFromParent();
    local.decompose(o.position, o.quaternion, o.scale);
    if (o.isMesh) { o.userData.id = id; picks.push(o); }
    group.add(o);
  }
  return { group, picks };
}
