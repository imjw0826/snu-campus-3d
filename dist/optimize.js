import * as THREE from 'three';

// Each building model is drawn from hundreds of small meshes. Drawing them one
// by one costs one GPU call each (about 65,000 for the campus), which is what
// made the map stutter. This folds a building's meshes into a few batches:
// pieces that reuse one geometry become a single InstancedMesh, the rest are
// merged into one geometry, and plain materials that differ only in colour
// share one material with the colour stored per instance or per vertex.

const shared = new Map();
const plainOnBeforeCompile = THREE.Material.prototype.onBeforeCompile;

function classOf(material) {
  const custom = material.onBeforeCompile !== plainOnBeforeCompile || material.map || material.isShaderMaterial ||
    !(material.isMeshStandardMaterial || material.isMeshLambertMaterial || material.isMeshPhongMaterial || material.isMeshBasicMaterial);
  if (custom) return { key: 'own:' + material.uuid, own: true, material };
  const m = material;
  const key = [m.type, (m.roughness ?? 0).toFixed(2), (m.metalness ?? 0).toFixed(2), m.transparent ? 1 : 0, m.opacity.toFixed(2), m.side,
    m.emissive ? m.emissive.getHexString() : '', (m.emissiveIntensity ?? 1).toFixed(2), m.flatShading ? 1 : 0, m.depthWrite ? 1 : 0,
    m.polygonOffset ? m.polygonOffsetFactor + ',' + m.polygonOffsetUnits : '', m.alphaTest].join('|');
  return { key, own: false, material };
}

function sharedMaterial(cls, vertexColors) {
  if (cls.own) return cls.material;
  const key = cls.key + (vertexColors ? '|v' : '|i');
  let m = shared.get(key);
  if (!m) {
    m = cls.material.clone();
    m.color.set('#ffffff');
    m.vertexColors = vertexColors;
    shared.set(key, m);
  }
  return m;
}

const tmpColor = new THREE.Color(), tmpMatrix = new THREE.Matrix4(), normalMatrix = new THREE.Matrix3();
const v = new THREE.Vector3();

export function mergeBuilding(root, id) {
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
        entry.items.push({ matrix: local.clone().multiply(tmpMatrix), color });
      }
    } else entry.items.push({ matrix: local, color: base.clone() });
  }

  const group = new THREE.Group();
  group.name = root.name; group.userData = root.userData;
  group.position.copy(root.position); group.quaternion.copy(root.quaternion); group.scale.copy(root.scale);
  const picks = [];
  const add = (mesh, shadow) => {
    mesh.castShadow = shadow; mesh.receiveShadow = true; mesh.userData.id = id;
    group.add(mesh); picks.push(mesh);
  };

  // Geometries placed four or more times become one InstancedMesh per class.
  const leftovers = new Map();
  for (const entry of byGeometry.values()) {
    if (entry.items.length >= 4) {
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
