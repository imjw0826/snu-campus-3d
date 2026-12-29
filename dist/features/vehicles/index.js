import * as THREE from 'three';
import { streets } from './roads.js?v=20261229-a';
import { models } from './models.js?v=20261229-a';
import { motor } from './sound.js?v=20261229-a';

// Width radius, half length, maximum speed, acceleration, steering, camera distance and height.
const types = {
  bike: ['자전거', 0.33, 0.91, 8, 3, 1.95, 5, 1.45],
  scooter: ['전동킥보드', 0.28, 0.58, 6.9, 3.4, 2.2, 4.6, 1.55],
  car: ['승용차', 0.94, 2.38, 17, 5, 1.27, 7.7, 1.65],
  bus: ['셔틀버스', 1.24, 4.25, 12, 3, 0.78, 13, 3.2],
};
const { sin, cos, hypot, abs } = Math;
const clamp = THREE.MathUtils.clamp;
function approach(a, b, step) {
  return a + clamp(b - a, -step, step);
}
function distance(v, x, z) {
  const dx = x - v.x,
    dz = z - v.z;
  const t = clamp(dx * sin(v.yaw) + dz * cos(v.yaw), v.radius - v.half, v.half - v.radius);
  return hypot(dx - t * sin(v.yaw), dz - t * cos(v.yaw)) - v.radius;
}

export function createVehicles({ scene, world, player, input, hud, events, lite }) {
  const group = new THREE.Group(),
    library = models(),
    audio = motor(events);
  const map = streets(world.roads),
    p = player.position,
    loop = map.loop(p);
  const fleet = [],
    surface = {};
  group.add(library.cars);
  let current, nearby;
  const meter = document.createElement('button');
  meter.type = 'button';
  meter.style.cssText =
    'pointer-events:auto;cursor:pointer;background:rgba(22,32,29,.85);color:white;border:1px solid #fff3;border-radius:99px;padding:11px 16px;font:500 14px system-ui;font-variant-numeric:tabular-nums';
  meter.hidden = true;
  meter.title = '주행음 켜기 또는 끄기';
  const speed = document.createTextNode(''),
    volume = document.createTextNode(' · 소리 켬');
  meter.append(speed, volume);
  meter.onclick = () => {
    volume.data = audio.toggle() ? ' · 소리 끔' : ' · 소리 켬';
  };
  hud.slot('status').append(meter);
  scene.add(group);

  function place(v) {
    const l = v.half * 0.66,
      dx = sin(v.yaw) * l,
      dz = cos(v.yaw) * l;
    const a = world.heightAt(v.x - dx, v.z - dz),
      b = world.heightAt(v.x + dx, v.z + dz);
    v.pitch = Math.atan2(b - a, 2 * l);
    v.object.position.set(v.x, (a + b) * 0.5 + 0.06, v.z);
    v.object.rotation.set(-v.pitch, v.yaw, v.radius < 0.5 ? -v.steer * v.v * 0.022 : 0, 'YXZ');
  }
  function add(kind, pose, color = '#cadfe6') {
    const [name, radius, half, top, accel, turn, dist, height] = types[kind];
    const object = library.make(kind, color);
    const v = {
      kind,
      name,
      radius,
      half,
      top,
      accel,
      turn,
      dist,
      height,
      object,
      id: kind + '-' + fleet.length,
      ...pose,
      v: 0,
      steer: 0,
      travel: 0,
      wait: 0,
    };
    fleet.push(v);
    group.add(object);
    place(v);
    return v;
  }
  function blocked(v, x, z, yaw) {
    const span = v.half - v.radius,
      count = Math.ceil(span / v.radius);
    for (let i = -count; i <= count; i++) {
      const t = (span * i) / count,
        px = x + sin(yaw) * t,
        pz = z + cos(yaw) * t;
      if (world.collides(px, pz, v.radius)) return true;
      for (const other of fleet) if (other !== v && distance(other, px, pz) < v.radius) return true;
    }
    return false;
  }

  // A parked vehicle must be able to pull out: straight ahead, nothing in the way and no steep step.
  function wayOut(v, x, z, yaw) {
    const step = 0.2;
    let h = world.heightAt(x, z);
    for (let t = step; t < v.half + 6; t += step) {
      const nx = x + sin(yaw) * t,
        nz = z + cos(yaw) * t,
        y = world.heightAt(nx, nz);
      if (abs(y - h) > 0.18 || blocked(v, nx, nz, yaw)) return false;
      h = y;
    }
    return true;
  }

  // Place a small rental bay alongside the closest street, testing both verges.
  const road = map.nearest(p.x, p.z, true);
  function park(kind, along) {
    const yaw = road?.e.yaw ?? player.heading;
    const radius = types[kind][1],
      half = types[kind][2];
    // At pedestrian entrances the nearest carriageway can be out of sight.
    if (kind === 'bike' && (!road || road.d > road.e.half + 3)) {
      for (let i = 0; i < 8; i++) {
        const angle = player.heading + (i * Math.PI) / 4;
        const x = p.x + 1.8 * sin(angle),
          z = p.z + 1.8 * cos(angle);
        if (blocked({ radius, half }, x, z, yaw) || abs(world.heightAt(x, z) - p.y) > 0.6) continue;
        add(kind, { x, z, yaw });
        return;
      }
    }
    const side = road && (p.x - road.x) * cos(yaw) - (p.z - road.z) * sin(yaw) < 0 ? -1 : 1;
    for (const shift of [0, 3, -3, 7, -7, 12, -12, 18, -18, 25, -25, 33, -33, 42, -42])
      for (const sign of [side, -side]) {
        const lateral = sign * ((road?.e.half || 2) + radius + 0.28);
        const x = (road?.x ?? p.x) + cos(yaw) * lateral + sin(yaw) * (along + shift);
        const z = (road?.z ?? p.z) - sin(yaw) * lateral + cos(yaw) * (along + shift);
        const angle = yaw - sign * (kind === 'bus' ? 0.38 : kind === 'car' ? 0.49 : 0.79);
        const body = { radius, half };
        if (fleet.some((o) => distance(o, x, z) < half + 1.6)) continue;
        if (hypot(x - p.x, z - p.z) < radius + 0.5 || blocked(body, x, z, angle) || !wayOut(body, x, z, angle))
          continue;
        add(kind, { x, z, yaw: angle });
        return;
      }
  }
  park('bike', 0);
  park('scooter', 2.7);
  park('car', 8);
  park('bus', -9);
  if (loop && loop.length > 90) {
    const count = Math.min(lite ? 6 : 10, Math.floor(loop.length / 32));
    for (let i = 0; i < count; i++) {
      const bus = i % 5 === 0,
        s = loop.spawn + (i < 3 ? -32 - i * 38 : (loop.length * i) / count);
      const v = add(bus ? 'bus' : 'car', loop.pose(s), ['#fffffa', '#7c91ac', '#b85e51'][i % 3]);
      v.auto = true;
      v.s = s;
      v.stop = s + 32;
      v.cruise = bus ? 8 : 9 + (i % 3);
    }
  }

  function traffic(v, dt) {
    const dx = sin(v.yaw),
      dz = cos(v.yaw);
    let gap = 35;
    function ahead(x, z, r) {
      const f = (x - v.x) * dx + (z - v.z) * dz;
      if (f > 0 && f < 35 && abs((x - v.x) * dz - (z - v.z) * dx) < v.radius + r)
        gap = Math.min(gap, f - v.half - r);
    }
    if (!current) ahead(p.x, p.z, 0.6);
    for (const o of fleet)
      if (o !== v) {
        const span = o.half - o.radius;
        ahead(o.x - sin(o.yaw) * span, o.z - cos(o.yaw) * span, o.radius);
        ahead(o.x, o.z, o.radius);
        ahead(o.x + sin(o.yaw) * span, o.z + cos(o.yaw) * span, o.radius);
      }
    const bus = v.kind === 'bus';
    if (bus && v.stop - v.s < 0.25) {
      v.v = 0;
      v.wait = 6;
      v.stop += loop.length / 12;
    }
    v.wait = Math.max(0, v.wait - dt);
    const target = Math.max(0, Math.min(v.cruise, (gap - 1.4) * 1.1, bus ? v.stop - v.s : Infinity));
    v.v = approach(v.v, v.wait ? 0 : target, dt * (v.v > target ? 10 : 2.6));
    v.s += v.v * dt;
    loop.pose(v.s, v);
    v.object.visible = hypot(p.x - v.x, p.z - v.z) < (lite ? 125 : 210);
    if (v.object.visible) place(v);
  }

  function drive(v, dt) {
    const { x, y } = input.move,
      brake = input.held('jump');
    const road = map.nearest(v.x, v.z, false, surface),
      paved = road && road.d <= road.e.half;
    const limit = paved ? v.top : v.top * (v.radius > 0.5 ? 0.26 : 0.57);
    const target = brake ? 0 : y * (y < 0 ? Math.min(limit, 3.6) : limit);
    const slowing = brake || target * v.v < 0;
    const accel = slowing ? 10 : !y ? 2.5 : abs(target) < abs(v.v) ? 6 : v.accel;
    const slope = slowing || !y ? 0 : clamp(6 * sin(v.pitch), -2, 2);
    v.v = approach(v.v, target, Math.max(0.5, accel - slope * Math.sign(target - v.v)) * dt);
    v.steer = approach(v.steer, x, dt * 5);
    const yaw = v.yaw - (v.turn * v.steer * clamp(v.v / 3, -1, 1) * dt) / (1 + abs(v.v) * 0.033);
    const nx = v.x + sin(yaw) * v.v * dt,
      nz = v.z + cos(yaw) * v.v * dt;
    if (
      abs(world.heightAt(nx, nz) - world.heightAt(v.x, v.z)) > 0.22 + abs(v.v) * dt * 0.44 ||
      (blocked(v, nx, nz, yaw) && !blocked(v, v.x, v.z, v.yaw))
    ) {
      v.v = 0;
      return;
    }
    v.x = nx;
    v.z = nz;
    v.yaw = yaw;
    v.travel += v.v * dt;
    place(v);
  }

  function clear() {
    if (!current) return;
    const { kind, id } = current;
    current.v = 0;
    current.steer = 0;
    place(current);
    current = null;
    meter.hidden = true;
    audio.update(null);
    events.emit('vehicle:exit', { kind, id });
  }
  const off = events.on('player:leave', clear);
  function interact() {
    if (current) {
      const v = current;
      if (abs(v.v) > 1) {
        hud.toast('속도를 줄인 뒤 내려 주세요.', { seconds: 1.5 });
        return;
      }
      for (const t of [0, v.half * 0.65, -v.half * 0.65])
        for (const s of [1, -1]) {
          const x = v.x + cos(v.yaw) * s * (v.radius + 0.88) + sin(v.yaw) * t;
          const z = v.z - sin(v.yaw) * s * (v.radius + 0.88) + cos(v.yaw) * t;
          if (world.collides(x, z, 0.4) || fleet.some((o) => distance(o, x, z) < 0.42)) continue;
          player.leave(x, z);
          clear();
          return;
        }
      hud.toast('내릴 공간이 있는 곳으로 이동하세요.', { seconds: 2 });
    } else if (nearby && player.mode === 'foot') {
      const v = nearby;
      if (distance(v, p.x, p.z) > 2.6 || abs(v.v) > 1) return;
      const bike = v.kind === 'bike',
        scooter = v.kind === 'scooter';
      player.ride({
        object: v.object,
        seat: [0, bike ? 0.29 : scooter ? 0.18 : 0, bike ? -0.16 : 0],
        pose: bike ? 'ride' : scooter ? 'stand' : 'sit',
        visible: bike || scooter,
        view: { distance: v.dist, height: v.height, fov: 63 },
      });
      current = v;
      v.auto = false;
      v.v = 0;
      meter.hidden = false;
      events.emit('vehicle:enter', { kind: v.kind, id: v.id });
    }
  }
  const prompt = hud.prompt({ text: '타기', distance: Infinity, run: interact });
  const hint = { visible: false, text: '', distance: Infinity };
  function update(dt) {
    nearby = null;
    hint.distance = Infinity;
    for (const v of fleet) {
      if (v.auto) traffic(v, dt);
      if (current || player.mode !== 'foot' || abs(v.v) > 1 || (v.auto && v.kind === 'car')) continue;
      const d = distance(v, p.x, p.z);
      if (d < 2.6 && d < hint.distance && abs(v.object.position.y - p.y) < 2.8) {
        nearby = v;
        hint.distance = d;
      }
    }
    if (current) {
      drive(current, dt);
      const value = (current.v < 0 ? 'R ' : '') + Math.round(abs(current.v) * 3.6) + ' km/h';
      if (speed.data !== value) speed.data = value;
      hint.distance = -1;
      audio.update(current);
    }
    hint.visible = !!(current || nearby);
    hint.text = current ? '내리기' : nearby ? nearby.name + ' 타기' : '';
    prompt.set(hint);
    library.update();
  }
  function dispose() {
    if (current) {
      player.leave();
      clear();
    }
    off();
    prompt.remove();
    meter.remove();
    audio.dispose();
    group.removeFromParent();
    library.dispose();
  }
  return { update, dispose };
}
