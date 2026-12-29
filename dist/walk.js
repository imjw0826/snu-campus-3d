import * as THREE from 'three';
import {inside} from './mesh-kit.js?v=20261229-a';
import {solidJob,solve} from './native.js?v=20261229-a';

const RADIUS=.36,WALK=2.3,RUN=6.4,GRAVITY=20,NOTHING={buildings:[],blocks:[]};
// On-foot mode: third-person figure, collisions, stairs, decks and touch controls.
export class Walker {
  constructor(view,world,ui={}){
    this.view=view;this.world=world;this.ui=ui;this.active=false;this.keys=new Set();this.pos=new THREE.Vector3();this.vy=0;this.yaw=0;this.pitch=.2;this.dist=5.2;this.first=false;this.move=[0,0];
    this.camera=new THREE.PerspectiveCamera(62,1,.2,5200);
    this.grid=new Map();for(const s of world.solids){const k=this.key(s[0],s[1]);(this.grid.get(k)||this.grid.set(k,[]).get(k)).push(s);}
    // Buildings and town blocks by 32 m square, so a look for walls asks only the near ones.
    this.near=new Map();const file=(kind,o,x,z,r)=>{for(let i=Math.floor((x-r)/32);i<=Math.floor((x+r)/32);i++)for(let j=Math.floor((z-r)/32);j<=Math.floor((z+r)/32);j++){const k=i*4096+j;(this.near.get(k)||this.near.set(k,{buildings:[],blocks:[]}).get(k))[kind].push(o);}};
    for(const b of world.buildings)file('buildings',b,b.center[0],b.center[1],b.reach+8);for(const b of world.blocks)file('blocks',b,b.x,b.z,22);
    const el=view.renderer.domElement;this.el=el;let drag=null;
    addEventListener('keydown',e=>{if(!this.active||this.cinema||this.driver||/^(INPUT|TEXTAREA|SELECT)$/.test(e.target.tagName))return;const k=e.code;if(['KeyW','KeyA','KeyS','KeyD','ArrowUp','ArrowDown','ArrowLeft','ArrowRight','ShiftLeft','ShiftRight','Space'].includes(k)){this.keys.add(k);e.preventDefault();}if(k==='KeyV'){this.first=!this.first;}if(k==='KeyM')ui.toggleMap?.();});
    addEventListener('keyup',e=>this.keys.delete(e.code));addEventListener('blur',()=>this.keys.clear());
    el.addEventListener('pointerdown',e=>{if(!this.active||this.cinema||this.driver)return;drag={id:e.pointerId,x:e.clientX,y:e.clientY};el.setPointerCapture(e.pointerId);if(e.pointerType==='mouse')el.requestPointerLock?.()?.catch?.(()=>{});});
    el.addEventListener('pointermove',e=>{if(!this.active||this.driver)return;const locked=document.pointerLockElement===el;if(locked)this.look(e.movementX,e.movementY,.0024);else if(drag&&drag.id===e.pointerId){this.look(e.clientX-drag.x,e.clientY-drag.y,.0052);drag.x=e.clientX;drag.y=e.clientY;}});
    for(const t of ['pointerup','pointercancel'])el.addEventListener(t,()=>{drag=null;});
    el.addEventListener('wheel',e=>{if(!this.active||this.driver)return;e.preventDefault();this.dist=THREE.MathUtils.clamp(this.dist*(1+Math.sign(e.deltaY)*.1),2,14);},{passive:false});
  }
  around(x,z){return this.near.get(Math.floor(x/32)*4096+Math.floor(z/32))||NOTHING;}
  key(x,z){return Math.floor(x/6)*8192+Math.floor(z/6);}
  look(dx,dy,s){this.yaw-=dx*s;this.pitch=THREE.MathUtils.clamp(this.pitch+dy*s,-.75,1.25);}
  ground(x,z,y=1e9){
    let g=this.world.terrain.height(x,z);const s=this.world.streets;
    if(s.stairs.hit(x,z,0))g+=.12;else if(s.walks.hit(x,z,0)&&!s.carriage.hit(x,z,-.1))g+=.13;else g+=.05;
    const p=this.step(x,z);if(p!==null&&p>g&&p<y+.75)g=p;
    for(const d of s.decks){const dx=d.b[0]-d.a[0],dz=d.b[1]-d.a[1],q=dx*dx+dz*dz,t=((x-d.a[0])*dx+(z-d.a[1])*dz)/q;if(t<-.02||t>1.02)continue;if(Math.abs((x-d.a[0])*dz-(z-d.a[1])*dx)/Math.sqrt(q)>d.half)continue;const h=d.y0+(d.y1-d.y0)*t;if(h>g&&h<y+.9)g=h;}
    return g;
  }
  mask(b){return b.mask||=solve(this.world.solver,solidJob(b)).mask;}
  step(x,z){let best=null;for(const b of this.around(x,z).buildings){if(!b.floor||Math.abs(x-b.center[0])>b.reach+6||Math.abs(z-b.center[1])>b.reach+6)continue;const {S,n,x0,z0}=b.mask,i=Math.floor((x-x0)/S),j=Math.floor((z-z0)/S);if(i<0||j<0||i>=n||j>=n)continue;const y=b.floor[j*n+i];if(y===y&&!(best>=y))best=y;}return best;}
  hitsWall(x,z,r=RADIUS,y=null){
    const here=this.around(x,z);for(const b of here.blocks){const dx=x-b.x,dz=z-b.z;if(Math.abs(dx)<20&&Math.abs(dz)<20&&Math.abs(dx*b.ux+dz*b.uz)<b.w+r&&Math.abs(dz*b.ux-dx*b.uz)<b.d+r)return b;}
    for(const b of here.buildings){const c=b.center,R=b.reach+6;if(Math.abs(x-c[0])>R||Math.abs(z-c[1])>R)continue;
      if(y!==null&&y>b.base+(b.detailHeight||b.height)+.2)continue;
      const {S,n,x0,z0,bits}=this.mask(b),i0=Math.max(0,Math.floor((x-r-x0)/S)),i1=Math.min(n-1,Math.floor((x+r-x0)/S)),j0=Math.max(0,Math.floor((z-r-z0)/S)),j1=Math.min(n-1,Math.floor((z+r-z0)/S));
      for(let j=j0;j<=j1;j++)for(let i=i0;i<=i1;i++)if(bits[j*n+i]&&Math.hypot(Math.max(0,Math.abs(x0+(i+.5)*S-x)-S/2),Math.max(0,Math.abs(z0+(j+.5)*S-z)-S/2))<r-.1)return b;}
    return null;
  }
  trunk(x,z){for(let i=-1;i<=1;i++)for(let j=-1;j<=1;j++)for(const s of this.grid.get(this.key(x+i*6,z+j*6))||[])if(s[2]<.7&&Math.hypot(s[0]-x,s[1]-z)<s[2]+.5)return true;return false;}
  // Trunks, posts, benches and water, but not walls.
  stuck(x,z,r){for(let i=-1;i<=1;i++)for(let j=-1;j<=1;j++)for(const s of this.grid.get(this.key(x+i*6,z+j*6))||[])if(Math.hypot(s[0]-x,s[1]-z)<s[2]+r)return true;return this.world.water.some(w=>inside(x,z,w.points));}
  blocked(x,z,y){const d=this.world.streets.decks.some(k=>y>this.world.terrain.height(x,z)+2.5&&Math.hypot(k.a[0]-x,k.a[1]-z)<200);if(!d&&this.hitsWall(x,z,RADIUS,y))return true;const p=this.step(x,z);if(p!==null&&p>y+.75)return true;
    for(let i=-1;i<=1;i++)for(let j=-1;j<=1;j++)for(const s of this.grid.get(this.key(x+i*6,z+j*6))||[])if(Math.hypot(s[0]-x,s[1]-z)<s[2]+RADIUS-.08&&y<this.world.terrain.height(x,z)+1.6)return true;
    return !this.world.terrain.inFine(x,z,12)||this.world.water.some(w=>inside(x,z,w.points));}
  clear(x,z){const ok=(a,b)=>!this.world.buildings.some(q=>Math.abs(q.center[0]-a)<q.reach&&Math.abs(q.center[1]-b)<q.reach&&inside(a,b,q.ring))&&!this.blocked(a,b,this.world.terrain.height(a,b));if(ok(x,z))return [x,z];for(let r=1;r<60;r+=1)for(let a=0;a<6.28;a+=.4){const p=[x+Math.cos(a)*r,z+Math.sin(a)*r];if(ok(...p))return p;}return [x,z];}
  enter(x,z,yaw){[x,z]=this.clear(x,z);this.pos.set(x,this.ground(x,z),z);if(yaw!==undefined)this.yaw=yaw;this.heading=this.yaw+Math.PI;this.vy=0;this.pitch=.16;this.active=true;this.figureShown=true;this.last=performance.now();this.snap=true;}
  leave(){this.active=false;this.keys.clear();this.move=[0,0];if(document.pointerLockElement)document.exitPointerLock();}
  jump(){if(this.grounded)this.vy=6.4;}
  update(now){
    const dt=Math.min(.05,(now-this.last)/1000);this.last=now;if(this.driver){this.driver(dt);return;}const K=this.keys,has=(...k)=>k.some(v=>K.has(v));
    let f=(has('KeyW','ArrowUp')?1:0)-(has('KeyS','ArrowDown')?1:0)-this.move[1],s=(has('KeyD','ArrowRight')?1:0)-(has('KeyA','ArrowLeft')?1:0)+this.move[0];const m=Math.hypot(f,s);let speed=0;
    if(m>.08){f/=Math.max(1,m);s/=Math.max(1,m);const run=has('ShiftLeft','ShiftRight')||m>.95&&this.touchRun;speed=(run?RUN:WALK)*Math.min(1,m);
      const sx=Math.sin(this.yaw),cz=Math.cos(this.yaw),dx=(-sx*f+cz*s)*speed*dt,dz=(-cz*f-sx*s)*speed*dt,n=Math.ceil(Math.hypot(dx,dz)/.2)||1;
      for(let i=0;i<n;i++){const x=this.pos.x+dx/n,z=this.pos.z+dz/n,y=this.pos.y;if(!this.blocked(x,z,y)){this.pos.x=x;this.pos.z=z;}else if(!this.blocked(x,this.pos.z,y))this.pos.x=x;else if(!this.blocked(this.pos.x,z,y))this.pos.z=z;}
      const target=Math.atan2(dx,dz);let d=target-this.heading;d=Math.atan2(Math.sin(d),Math.cos(d));this.heading+=d*Math.min(1,dt*12);}
    if(K.has('Space'))this.jump();
    const g=this.ground(this.pos.x,this.pos.z,this.pos.y);this.vy-=GRAVITY*dt;this.pos.y+=this.vy*dt;this.grounded=false;if(this.pos.y<=g+(this.vy<=0?.35:0)){if(this.vy<=0){this.pos.y+= (g-this.pos.y)*Math.min(1,dt*18+(this.pos.y<g-.6?1:0));this.vy=0;this.grounded=true;}}
    this.speed=speed;
    const c=this.camera,ey=this.pos.y+1.6,cp=Math.cos(this.pitch),dir=[Math.sin(this.yaw)*cp,Math.sin(this.pitch),Math.cos(this.yaw)*cp];
    if(this.first){this.figureShown=false;c.position.set(this.pos.x,ey,this.pos.z);}
    else{this.figureShown=true;let d=.5;const max=this.dist;for(;d<max;d+=.25){const x=this.pos.x+dir[0]*d,z=this.pos.z+dir[2]*d,y=ey+.15+dir[1]*d;if(y<this.world.terrain.height(x,z)+.3||this.hitsWall(x,z,.25,y)||d>.9&&this.trunk(x,z))break;}
      this.reach=this.snap?d:this.reach+(Math.max(.6,d-.25)-this.reach)*Math.min(1,d<this.reach?1:dt*4);c.position.set(this.pos.x+dir[0]*this.reach,ey+.15+dir[1]*this.reach,this.pos.z+dir[2]*this.reach);if(this.reach<.9)this.figureShown=false;}
    this.snap=false;c.rotation.set(-this.pitch,this.yaw,0,'YXZ');
    // Start screen: the camera drifts at eye level instead of following anyone.
    if(this.cinema){const t=now/1000*.07,s=Math.sin(this.yaw),k=Math.cos(this.yaw),tall=c.aspect<1,o=tall?Math.sin(t)*2+1:Math.sin(t)*4-3;this.figureShown=false;const x=this.pos.x+k*o,z=this.pos.z-s*o;c.position.set(x,this.world.terrain.height(x,z)+1.75,z);c.rotation.set(tall?-.06:.1,this.yaw+(tall?0:.13)+Math.sin(t)*.05,0,'YXZ');}
    if(c.fov!==(speed>4?66:62)){c.fov+=((speed>4?66:62)-c.fov)*Math.min(1,dt*6);c.updateProjectionMatrix();}
  }
}
