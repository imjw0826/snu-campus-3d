import * as THREE from 'three';
import { PACE } from './config.js?v=20261229-a';

const GRAVITY = 20, JUMP = 6.6, SEAT = { pose: 'sit', seat: [0, 0, 0], view: { distance: 7, height: 1.9, fov: 64 } };
const wrap = a => Math.atan2(Math.sin(a), Math.cos(a)), AHEAD = new THREE.Vector3(), SPOT = new THREE.Vector3(), LAST = new THREE.Vector3();

// The one being played: on foot with collisions, or carried by a vehicle.
// `position` is the walker's own vector, so light, lawn and people keep following it.
export class Player {
  constructor(walker, character, events) {
    this.w = walker; this.character = character; this.events = events; this.object = character.object; this.position = walker.pos;
    this.heading = walker.heading; this.speed = 0; this.vy = 0; this.grounded = true; this.seat = null; this.vel = new THREE.Vector2(); this.shove = new THREE.Vector2(); this.lean = 0; this.late = 0; this.visible = true;
  }
  get mode() { return this.seat ? 'ride' : 'foot'; }
  teleport(x, z, heading = this.heading) { if (this.seat) this.leave(x, z); [x, z] = this.w.clear(x, z); this.position.set(x, this.w.ground(x, z), z); this.heading = heading; this.vel.set(0, 0); this.shove.set(0, 0); this.vy = 0; this.speed = 0; this.moved?.(heading); }
  play(name) { this.character.play(name); }
  push(vx, vz) { if (!this.seat) this.shove.set(vx, vz); }
  ride({ object, seat = SEAT.seat, pose = SEAT.pose, visible = true, view }) {
    if (this.seat) this.leave(); this.seat = { object, at: new THREE.Vector3(...seat), pose, visible, view: { ...SEAT.view, ...view } }; this.vel.set(0, 0); this.shove.set(0, 0); this.fresh = true; this.events.emit('player:ride', { object });
  }
  leave(x, z) {
    const s = this.seat; if (!s) return; this.seat = null; this.object.rotation.set(0, this.heading, 0);
    // Step out to the left unless told where.
    if (x === undefined) { const p = s.object.getWorldPosition(SPOT); x = p.x + Math.cos(this.heading) * 1.7; z = p.z - Math.sin(this.heading) * 1.7; }
    const y = this.position.y; [x, z] = this.w.clear(x, z); this.position.set(x, Math.max(this.w.ground(x, z), this.w.ground(x, z, y)), z); this.vy = 0; this.speed = 0; this.events.emit('player:leave', { object: s.object });
  }
  // Walks one short step, sliding along whatever stands in the way.
  step(dx, dz) {
    const p = this.position, w = this.w, free = (a, b) => !w.blocked(p.x + a, p.z + b, p.y) && (p.x += a, p.z += b, true); if (free(dx, dz)) return 1;
    for (const a of [.45, .9, 1.3]) { const c = Math.cos(a), s = Math.sin(a), k = c * .95 + .05; if (free((dx * c - dz * s) * k, (dx * s + dz * c) * k) || free((dx * c + dz * s) * k, (dz * c - dx * s) * k)) return k; }
    return 0;
  }
  walk(dt, input, yaw) {
    const p = this.position, w = this.w, { x, y } = input.move, m = Math.min(1, Math.hypot(x, y)), run = input.held('run') || input.rim, pace = m * (run ? PACE.run : PACE.walk), s = Math.sin(yaw), c = Math.cos(yaw);
    const wx = m ? (-s * y + c * x) / m * pace : 0, wz = m ? (-c * y - s * x) / m * pace : 0, grip = this.grounded ? m ? 10 : 14 : 2.5, k = 1 - Math.exp(-grip * dt); this.vel.x += (wx - this.vel.x) * k; this.vel.y += (wz - this.vel.y) * k; this.shove.multiplyScalar(Math.exp(-4 * dt));
    if (m) { const d = wrap(Math.atan2(wx, wz) - this.heading); this.heading = wrap(this.heading + d * (1 - Math.exp(-(run ? 9 : 12) * dt))); this.lean += (THREE.MathUtils.clamp(-d, -1, 1) * (run ? .16 : .05) - this.lean) * (1 - Math.exp(-7 * dt)); } else this.lean *= Math.exp(-9 * dt);
    const dx = (this.vel.x + this.shove.x) * dt, dz = (this.vel.y + this.shove.y) * dt, l = Math.hypot(dx, dz), n = Math.ceil(l / .16); LAST.copy(p); for (let i = 0; i < n; i++) if (!this.step(dx / n, dz / n)) { this.vel.multiplyScalar(.5); break; }
    // Legs follow the distance really covered, so nobody runs on the spot against a wall.
    const real = dt ? Math.hypot(p.x - LAST.x, p.z - LAST.z) / dt : 0; this.speed += (Math.min(real, l / (dt || 1)) - this.speed) * (1 - Math.exp(-16 * dt)); if (this.speed < .02) this.speed = 0;
    if (input.pressed('jump')) this.wish = .12; else this.wish = Math.max(0, (this.wish || 0) - dt); this.late = this.grounded ? 0 : this.late + dt;
    if (this.wish && this.late < .12 && this.vy <= 0) { this.vy = JUMP; this.wish = 0; this.late = 1; this.grounded = false; }
    const g = w.ground(p.x, p.z, p.y); this.vy -= GRAVITY * dt; p.y += this.vy * dt;
    if (this.vy <= 0 && p.y <= g + (this.grounded ? .4 : .02)) { const rise = g - p.y; p.y = rise > .9 ? g : p.y + rise * (1 - Math.exp(-(rise > 0 ? 24 : 18) * dt)); this.vy = 0; this.grounded = true; } else this.grounded = false;
  }
  // Sits where the vehicle has moved to in this frame.
  carry(dt) {
    const s = this.seat, o = s.object; o.updateWorldMatrix(true, false); LAST.copy(this.position); this.position.copy(s.at).applyMatrix4(o.matrixWorld); AHEAD.set(0, 0, 1).transformDirection(o.matrixWorld); this.heading = Math.atan2(AHEAD.x, AHEAD.z);
    const v = dt && !this.fresh ? ((this.position.x - LAST.x) * AHEAD.x + (this.position.z - LAST.z) * AHEAD.z) / dt : 0; this.fresh = false; this.speed += (v - this.speed) * (1 - Math.exp(-10 * dt)); this.grounded = true;
  }
  draw(dt, hidden) {
    const s = this.seat, o = this.object; o.visible = this.visible && !(s ? !s.visible : hidden); o.position.copy(this.position); if (s) s.object.getWorldQuaternion(o.quaternion); else o.rotation.set(0, this.heading, this.lean);
    this.character.update(dt, this.speed, this.grounded, s?.pose); this.w.heading = this.heading; this.w.speed = this.speed; this.w.figureShown = false;
  }
}
