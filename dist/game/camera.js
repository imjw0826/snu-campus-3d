import * as THREE from 'three';

// Third-person camera on a spring arm: it follows a little behind the player,
// slides in front of walls and trees, and swings back behind on its own.
const VIEWS = [4.4, 7.5, 0]; // near, far, first person
const ease = (rate, dt) => 1 - Math.exp(-rate * dt), turn = a => Math.atan2(Math.sin(a), Math.cos(a));

export class FollowCamera {
  constructor(walker, settings) {
    this.w = walker; this.camera = walker.camera; this.settings = settings; this.at = new THREE.Vector3(); this.view = 0; this.zoom = 1; this.yaw = 0; this.pitch = .16; this.idle = 9; this.reach = VIEWS[0]; this.fov = 62; this.snap = true;
  }
  behind(heading) { this.yaw = heading + Math.PI; this.pitch = .16; this.snap = true; }
  next() { this.view = (this.view + 1) % VIEWS.length; this.zoom = 1; }
  get first() { return VIEWS[this.view] === 0; }
  update(dt, player, look, touch) {
    const { sensitivity: gain, invert } = this.settings, ride = player.seat, first = this.first && !ride;
    if (look.x || look.y) { this.yaw -= look.x * gain; this.pitch += look.y * gain * (invert ? -1 : 1); this.idle = 0; } else this.idle += dt;
    if (look.wheel) this.zoom = THREE.MathUtils.clamp(this.zoom * 1.1 ** look.wheel, .5, 2);
    this.pitch = THREE.MathUtils.clamp(this.pitch, first ? -1.2 : -.55, 1.2);
    // With a thumb busy walking, the view follows turns by itself. In a vehicle it always does.
    if (this.idle > (ride ? .9 : 1.1) && player.speed > 1 && (ride || touch)) {
      const d = turn((player.speed < 0 ? player.heading : player.heading + Math.PI) - this.yaw); if (ride || Math.abs(d) < 2.4) this.yaw += d * ease(ride ? 2.6 : .9, dt);
      this.pitch += ((ride ? .2 : .16) - this.pitch) * ease(1.2, dt);
    }
    const p = player.position, height = ride ? ride.view.height : 1.52, c = this.camera, a = this.at;
    if (this.snap || a.distanceToSquared(p) > 400) a.copy(p); else { const k = ease(ride ? 30 : 18, dt); a.x += (p.x - a.x) * k; a.z += (p.z - a.z) * k; a.y += (p.y - a.y) * ease(ride ? 14 : 10, dt); }
    const cp = Math.cos(this.pitch), dx = Math.sin(this.yaw) * cp, dy = Math.sin(this.pitch), dz = Math.cos(this.yaw) * cp;
    if (first) { this.reach = 0; c.position.set(p.x + Math.sin(player.heading) * .1, a.y + 1.64, p.z + Math.cos(player.heading) * .1); }
    else {
      const want = (ride ? ride.view.distance : VIEWS[this.view]) * this.zoom, w = this.w, ground = w.world.terrain; let d = .3;
      // Over the right shoulder when close, so the way ahead stays clear.
      const side = ride ? 0 : .34 * Math.min(1, 5 / want), ox = Math.cos(this.yaw) * side, oz = -Math.sin(this.yaw) * side, x0 = a.x + ox, y0 = a.y + height, z0 = a.z + oz;
      for (; d < want; d += .25) { const x = x0 + dx * d, y = y0 + dy * d, z = z0 + dz * d; if (y < ground.height(x, z) + .28 || w.hitsWall(x, z, .25, y) || d > .9 && w.trunk(x, z)) break; }
      d = Math.min(want, d); const room = d < want ? Math.max(.35, d - .25) : d;
      this.reach = this.snap || room < this.reach ? room : this.reach + (room - this.reach) * ease(3.5, dt);
      c.position.set(x0 + dx * this.reach, y0 + dy * this.reach, z0 + dz * this.reach);
    }
    c.rotation.set(-this.pitch, this.yaw, 0, 'YXZ'); this.snap = false;
    const fov = (ride ? ride.view.fov : 60) + (ride ? 0 : THREE.MathUtils.clamp((player.speed - 3) * 1.6, 0, 5)) + (c.aspect < .8 ? 8 : 0);
    if (Math.abs(fov - c.fov) > .05) { c.fov += (fov - c.fov) * ease(5, dt); c.updateProjectionMatrix(); }
  }
}
