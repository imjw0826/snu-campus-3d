import * as THREE from 'three';
import {Kit,PAT,inside,ringDistance} from './mesh-kit.js?v=20261222-c';

const RADIUS=.36,WALK=2.6,RUN=8.5,GRAVITY=20;
// On-foot mode: third-person figure, collisions, stairs, decks and touch controls.
export class Walker {
  constructor(view,world,ui={}){
    this.view=view;this.world=world;this.ui=ui;this.active=false;this.keys=new Set();this.pos=new THREE.Vector3();this.vy=0;this.yaw=0;this.pitch=.2;this.dist=5.2;this.first=false;this.phase=0;this.move=[0,0];
    this.camera=new THREE.PerspectiveCamera(62,1,.2,5200);this.figure=this.makeFigure();this.figure.visible=false;view.scene.add(this.figure);
    this.grid=new Map();for(const s of world.solids){const k=this.key(s[0],s[1]);(this.grid.get(k)||this.grid.set(k,[]).get(k)).push(s);}
    const el=view.renderer.domElement;this.el=el;let drag=null;
    addEventListener('keydown',e=>{if(!this.active||/^(INPUT|TEXTAREA|SELECT)$/.test(e.target.tagName))return;const k=e.code;if(['KeyW','KeyA','KeyS','KeyD','ArrowUp','ArrowDown','ArrowLeft','ArrowRight','ShiftLeft','ShiftRight','Space'].includes(k)){this.keys.add(k);e.preventDefault();}if(k==='KeyV'){this.first=!this.first;}if(k==='KeyM')ui.toggleMap?.();});
    addEventListener('keyup',e=>this.keys.delete(e.code));addEventListener('blur',()=>this.keys.clear());
    el.addEventListener('pointerdown',e=>{if(!this.active)return;drag={id:e.pointerId,x:e.clientX,y:e.clientY};el.setPointerCapture(e.pointerId);if(e.pointerType==='mouse')el.requestPointerLock?.()?.catch?.(()=>{});});
    el.addEventListener('pointermove',e=>{if(!this.active)return;const locked=document.pointerLockElement===el;if(locked)this.look(e.movementX,e.movementY,.0024);else if(drag&&drag.id===e.pointerId){this.look(e.clientX-drag.x,e.clientY-drag.y,.0052);drag.x=e.clientX;drag.y=e.clientY;}});
    for(const t of ['pointerup','pointercancel'])el.addEventListener(t,()=>{drag=null;});
    el.addEventListener('wheel',e=>{if(!this.active)return;e.preventDefault();this.dist=THREE.MathUtils.clamp(this.dist*(1+Math.sign(e.deltaY)*.1),2,14);},{passive:false});
  }
  key(x,z){return Math.floor(x/6)*8192+Math.floor(z/6);}
  look(dx,dy,s){this.yaw-=dx*s;this.pitch=THREE.MathUtils.clamp(this.pitch+dy*s,-.75,1.25);}
  makeFigure(){
    const g=new THREE.Group(),part=(fn,x,y,z)=>{const k=new Kit();fn(k);const m=k.mesh();m.position.set(x,y,z);g.add(m);return m;},skin='#d9a98a',navy='#26406b',jean='#3c4757';
    part(k=>{k.box(0,0,0,.4,.56,.24,navy);k.box(0,-.08,0,.36,.12,.22,jean);k.box(0,.5,0,.26,.08,.2,'#e8e6df');k.box(0,.06,-.2,.32,.44,.17,'#8d6b45',PAT.wood);k.box(0,.3,.123,.14,.12,.01,'#e8e6df');},0,.92,0);
    part(k=>{k.cylinder(0,-.08,0,.06,.06,.12,skin,0,8);k.sphere(0,.14,.01,.115,.145,.125,skin,0,12,9);k.sphere(0,.2,-.025,.128,.125,.135,'#2b2320',0,12,8);},0,1.54,0);
    const arm=k=>{k.box(0,-.3,0,.11,.33,.13,navy);k.box(0,-.56,0,.09,.27,.1,navy);k.sphere(0,-.6,0,.055,.07,.055,skin,0,8,6);},leg=k=>{k.box(0,-.44,0,.155,.46,.17,jean);k.box(0,-.82,0,.13,.4,.14,jean);k.box(0,-.9,.05,.14,.1,.29,'#e9e7e1');};
    this.limbs=[part(arm,-.26,1.45,0),part(arm,.26,1.45,0),part(leg,-.1,.9,0),part(leg,.1,.9,0)];return g;
  }
  ground(x,z,y=1e9){
    let g=this.world.terrain.height(x,z);const s=this.world.streets;
    if(s.stairs.hit(x,z,0))g+=.12;else if(s.walks.hit(x,z,0)&&!s.carriage.hit(x,z,-.1))g+=.13;else g+=.05;
    const p=this.step(x,z);if(p!==null&&p>g&&p<y+.75)g=p;
    for(const d of s.decks){const dx=d.b[0]-d.a[0],dz=d.b[1]-d.a[1],q=dx*dx+dz*dz,t=((x-d.a[0])*dx+(z-d.a[1])*dz)/q;if(t<-.02||t>1.02)continue;if(Math.abs((x-d.a[0])*dz-(z-d.a[1])*dx)/Math.sqrt(q)>d.half)continue;const h=d.y0+(d.y1-d.y0)*t;if(h>g&&h<y+.9)g=h;}
    return g;
  }
  // Walls come from the building models themselves: whatever a model has between
  // knee and head height blocks the way, so passages and pilotis stay open.
  mask(b){
    if(b.mask)return b.mask;
    const S=.35,T=this.world.terrain,R=b.reach+6,n=Math.ceil(R*2/S),x0=b.center[0]-R,z0=b.center[1]-R,bits=new Uint8Array(n*n);b.mask={S,n,x0,z0,bits};
    let lo=1e9,hi=-1e9;for(let x=x0;x<=x0+R*2;x+=3)for(let z=z0;z<=z0+R*2;z+=3)if(ringDistance(x,z,b.ring)<7||inside(x,z,b.ring)){const y=T.height(x,z);lo=Math.min(lo,y);hi=Math.max(hi,y);}
    const levels=[];for(let y=lo;y<=hi+.5;y+=.7)levels.push(y);
    const heights=new Float32Array(n*n).fill(NaN),mark=(x,z,g)=>{const i=Math.floor((x-x0)/S),j=Math.floor((z-z0)/S);if(i<0||j<0||i>=n||j>=n)return;const k=j*n+i;if(bits[k])return;if(heights[k]!==heights[k])heights[k]=T.height(x0+(i+.5)*S,z0+(j+.5)*S);if(Math.abs(heights[k]-g)<=.4)bits[k]=1;};
    const cut=(p,y,up)=>{const o=[];for(let i=0;i<p.length;i++){const a=p[i],c=p[(i+1)%p.length],da=(a.y-y)*up,dc=(c.y-y)*up;if(da>=0)o.push(a);if((da>=0)!==(dc>=0))o.push(a.clone().lerp(c,da/(da-dc)));}return o;};
    const M=new THREE.Matrix4(),I=new THREE.Matrix4(),V=[new THREE.Vector3(),new THREE.Vector3(),new THREE.Vector3()];
    for(const mesh of b.meshes||[]){mesh.updateWorldMatrix(true,false);const g=mesh.geometry,p=g.attributes.position,ix=g.index,count=ix?ix.count:p.count;if(!g.boundingBox)g.computeBoundingBox();const bb=new THREE.Box3();
      for(let k=0;k<(mesh.isInstancedMesh?mesh.count:1);k++){M.copy(mesh.matrixWorld);if(mesh.isInstancedMesh){mesh.getMatrixAt(k,I);M.multiply(I);}bb.copy(g.boundingBox).applyMatrix4(M);if(bb.min.y>hi+1.8||bb.max.y<lo+.45)continue;
        for(let t=0;t<count;t+=3){for(let q=0;q<3;q++)V[q].fromBufferAttribute(p,ix?ix.getX(t+q):t+q).applyMatrix4(M);const top=Math.max(V[0].y,V[1].y,V[2].y),low=Math.min(V[0].y,V[1].y,V[2].y);
          for(const g0 of levels){if(top<g0+.45||low>g0+1.7)continue;const c=cut(cut(V,g0+.45,1),g0+1.7,-1);for(let q=0;q<c.length;q++){const a=c[q],d=c[(q+1)%c.length],l=Math.hypot(d.x-a.x,d.z-a.z),m=Math.max(1,Math.ceil(l/(S*.8)));for(let e=0;e<=m;e++)mark(a.x+(d.x-a.x)*e/m,a.z+(d.z-a.z)*e/m,g0);}}}}}
    return b.mask;
  }
  // Steps, ramps and landings modelled in front of the doors: every tread that
  // can be reached from the ground in steps of at most 42 cm becomes floor.
  porch(b){
    const {S,n,x0,z0,bits}=this.mask(b),T=this.world.terrain,H=.2,K=32,tread=.42;
    for(const door of b.entries||[]){const R=11,m=Math.ceil(R*2/S),i0=Math.floor((door[0]-R-x0)/S),j0=Math.floor((door[1]-R-z0)/S),gx=i=>x0+(i0+i+.5)*S,gz=j=>z0+(j0+j+.5)*S;
      const soil=new Float32Array(m*m);let base=1e9;for(let j=0;j<m;j++)for(let i=0;i<m;i++){const h=T.height(gx(i),gz(j));soil[j*m+i]=h;if(Math.hypot(i-m/2,j-m/2)<18)base=Math.min(base,h);}base-=.2;
      const solid=new Uint32Array(m*m),floor=new Float32Array(m*m*K).fill(NaN),V=[0,1,2].map(()=>new THREE.Vector3()),M=new THREE.Matrix4(),I=new THREE.Matrix4(),bb=new THREE.Box3(),xa=gx(0),za=gz(0),xb=gx(m),zb=gz(m);let treads=0;
      for(const mesh of b.meshes||[]){const g=mesh.geometry,p=g.attributes.position,ix=g.index,count=ix?ix.count:p.count;
        for(let k=0;k<(mesh.isInstancedMesh?mesh.count:1);k++){M.copy(mesh.matrixWorld);if(mesh.isInstancedMesh){mesh.getMatrixAt(k,I);M.multiply(I);}bb.copy(g.boundingBox).applyMatrix4(M);if(bb.min.x>xb||bb.max.x<xa||bb.min.z>zb||bb.max.z<za||bb.min.y>base+H*K||bb.max.y<base)continue;
          for(let t=0;t<count;t+=3){for(let q=0;q<3;q++)V[q].fromBufferAttribute(p,ix?ix.getX(t+q):t+q).applyMatrix4(M);const [a,c,d]=V,lo=Math.min(a.y,c.y,d.y),hi=Math.max(a.y,c.y,d.y);if(lo>base+H*K||hi<base||Math.max(a.x,c.x,d.x)<xa||Math.min(a.x,c.x,d.x)>xb||Math.max(a.z,c.z,d.z)<za||Math.min(a.z,c.z,d.z)>zb)continue;
            const ux=c.x-a.x,uy=c.y-a.y,uz=c.z-a.z,vx=d.x-a.x,vy=d.y-a.y,vz=d.z-a.z,ny=uz*vx-ux*vz,l=Math.hypot(uy*vz-uz*vy,ny,ux*vy-uy*vx);if(l<1e-6)continue;const flat=Math.abs(ny)/l>.8;
            const e=Math.max(1,Math.min(200,Math.ceil(Math.max(Math.hypot(ux,uy,uz),Math.hypot(vx,vy,vz),Math.hypot(ux-vx,uy-vy,uz-vz))/.17)));
            for(let q=0;q<=e;q++)for(let w=0;w<=e-q;w++){const i=Math.floor((a.x+(ux*q+vx*w)/e-xa)/S+.5),j=Math.floor((a.z+(uz*q+vz*w)/e-za)/S+.5),y=a.y+(uy*q+vy*w)/e,s=Math.floor((y-base)/H);if(i<0||j<0||i>=m||j>=m||s<0||s>=K)continue;const o=j*m+i;solid[o]|=1<<s;if(flat&&!(floor[o*K+s]>=y)){floor[o*K+s]=y;treads++;}}}}}
      if(!treads)continue;
      const free=(o,y)=>{for(let s=Math.ceil((y+.42-base)/H);s<=Math.floor((y+1.7-base)/H);s++)if(s>=0&&s<K&&solid[o]>>>s&1)return false;return true;};
      const stand=new Float32Array(m*m).fill(NaN),queue=[];for(let o=0;o<m*m;o++)if(free(o,soil[o])){stand[o]=soil[o];queue.push(o);}
      for(let h=0;h<queue.length&&h<4e5;h++){const o=queue[h],i=o%m,j=(o-i)/m;for(const [a,c] of [[1,0],[-1,0],[0,1],[0,-1]]){const x=i+a,z=j+c;if(x<0||z<0||x>=m||z>=m)continue;const q=z*m+x;let best=NaN;
        for(let s=0;s<K;s++){const y=floor[q*K+s];if(y>soil[q]+.04&&Math.abs(y-stand[o])<=tread&&!(best>=y)&&free(q,y))best=y;}if(best>(stand[q]===stand[q]?stand[q]+.01:-1e9)){stand[q]=best;queue.push(q);}}}
      const F=b.floor||=new Float32Array(n*n).fill(NaN);for(let j=0;j<m;j++)for(let i=0;i<m;i++){const y=stand[j*m+i],I2=i0+i,J=j0+j;if(!(y>soil[j*m+i]+.04)||I2<0||J<0||I2>=n||J>=n)continue;const k=J*n+I2;if(!(F[k]>=y))F[k]=y;bits[k]=0;}
    }
  }
  step(x,z){let best=null;for(const b of this.world.buildings){if(!b.floor||Math.abs(x-b.center[0])>b.reach+6||Math.abs(z-b.center[1])>b.reach+6)continue;const {S,n,x0,z0}=b.mask,i=Math.floor((x-x0)/S),j=Math.floor((z-z0)/S);if(i<0||j<0||i>=n||j>=n)continue;const y=b.floor[j*n+i];if(y===y&&!(best>=y))best=y;}return best;}
  hitsWall(x,z,r=RADIUS,y=null){
    for(const b of this.world.blocks){const dx=x-b.x,dz=z-b.z;if(Math.abs(dx)<20&&Math.abs(dz)<20&&Math.abs(dx*b.ux+dz*b.uz)<b.w+r&&Math.abs(dz*b.ux-dx*b.uz)<b.d+r)return b;}
    for(const b of this.world.buildings){const c=b.center,R=b.reach+6;if(Math.abs(x-c[0])>R||Math.abs(z-c[1])>R)continue;
      if(y!==null&&y>b.base+(b.detailHeight||b.height)+.2)continue;
      const {S,n,x0,z0,bits}=this.mask(b),i0=Math.max(0,Math.floor((x-r-x0)/S)),i1=Math.min(n-1,Math.floor((x+r-x0)/S)),j0=Math.max(0,Math.floor((z-r-z0)/S)),j1=Math.min(n-1,Math.floor((z+r-z0)/S));
      for(let j=j0;j<=j1;j++)for(let i=i0;i<=i1;i++)if(bits[j*n+i]&&Math.hypot(Math.max(0,Math.abs(x0+(i+.5)*S-x)-S/2),Math.max(0,Math.abs(z0+(j+.5)*S-z)-S/2))<r-.1)return b;}
    return null;
  }
  trunk(x,z){for(let i=-1;i<=1;i++)for(let j=-1;j<=1;j++)for(const s of this.grid.get(this.key(x+i*6,z+j*6))||[])if(s[2]<.7&&Math.hypot(s[0]-x,s[1]-z)<s[2]+.5)return true;return false;}
  blocked(x,z,y){const d=this.world.streets.decks.some(k=>y>this.world.terrain.height(x,z)+2.5&&Math.hypot(k.a[0]-x,k.a[1]-z)<200);if(!d&&this.hitsWall(x,z,RADIUS,y))return true;const p=this.step(x,z);if(p!==null&&p>y+.75)return true;
    for(let i=-1;i<=1;i++)for(let j=-1;j<=1;j++)for(const s of this.grid.get(this.key(x+i*6,z+j*6))||[])if(Math.hypot(s[0]-x,s[1]-z)<s[2]+RADIUS-.08&&y<this.world.terrain.height(x,z)+1.6)return true;
    return !this.world.terrain.inFine(x,z,12)||this.world.water.some(w=>inside(x,z,w.points));}
  clear(x,z){const ok=(a,b)=>!this.world.buildings.some(q=>Math.abs(q.center[0]-a)<q.reach&&Math.abs(q.center[1]-b)<q.reach&&inside(a,b,q.ring))&&!this.blocked(a,b,this.world.terrain.height(a,b));if(ok(x,z))return [x,z];for(let r=1;r<60;r+=1)for(let a=0;a<6.28;a+=.4){const p=[x+Math.cos(a)*r,z+Math.sin(a)*r];if(ok(...p))return p;}return [x,z];}
  enter(x,z,yaw){[x,z]=this.clear(x,z);this.pos.set(x,this.ground(x,z),z);if(yaw!==undefined)this.yaw=yaw;this.heading=this.yaw+Math.PI;this.vy=0;this.pitch=.16;this.active=true;this.figure.visible=true;this.last=performance.now();this.snap=true;}
  leave(){this.active=false;this.figure.visible=false;this.keys.clear();this.move=[0,0];if(document.pointerLockElement)document.exitPointerLock();}
  jump(){if(this.grounded)this.vy=6.4;}
  update(now){
    const dt=Math.min(.05,(now-this.last)/1000);this.last=now;const K=this.keys,has=(...k)=>k.some(v=>K.has(v));
    let f=(has('KeyW','ArrowUp')?1:0)-(has('KeyS','ArrowDown')?1:0)-this.move[1],s=(has('KeyD','ArrowRight')?1:0)-(has('KeyA','ArrowLeft')?1:0)+this.move[0];const m=Math.hypot(f,s);let speed=0;
    if(m>.08){f/=Math.max(1,m);s/=Math.max(1,m);const run=has('ShiftLeft','ShiftRight')||m>.95&&this.touchRun;speed=(run?RUN:WALK)*Math.min(1,m);
      const sx=Math.sin(this.yaw),cz=Math.cos(this.yaw),dx=(-sx*f+cz*s)*speed*dt,dz=(-cz*f-sx*s)*speed*dt,n=Math.ceil(Math.hypot(dx,dz)/.2)||1;
      for(let i=0;i<n;i++){const x=this.pos.x+dx/n,z=this.pos.z+dz/n,y=this.pos.y;if(!this.blocked(x,z,y)){this.pos.x=x;this.pos.z=z;}else if(!this.blocked(x,this.pos.z,y))this.pos.x=x;else if(!this.blocked(this.pos.x,z,y))this.pos.z=z;}
      const target=Math.atan2(dx,dz);let d=target-this.heading;d=Math.atan2(Math.sin(d),Math.cos(d));this.heading+=d*Math.min(1,dt*12);}
    if(K.has('Space'))this.jump();
    const g=this.ground(this.pos.x,this.pos.z,this.pos.y);this.vy-=GRAVITY*dt;this.pos.y+=this.vy*dt;this.grounded=false;if(this.pos.y<=g+(this.vy<=0?.35:0)){if(this.vy<=0){this.pos.y+= (g-this.pos.y)*Math.min(1,dt*18+(this.pos.y<g-.6?1:0));this.vy=0;this.grounded=true;}}
    this.speed=speed;this.phase+=speed*dt*(speed>4?1.55:2.5);const a=Math.sin(this.phase)*(speed?speed>4?.95:.55:0),[la,ra,ll,rl]=this.limbs;la.rotation.x=-a*.8;ra.rotation.x=a*.8;ll.rotation.x=a;rl.rotation.x=-a;
    this.figure.position.copy(this.pos);this.figure.position.y+=speed?Math.abs(Math.cos(this.phase))*.045:0;this.figure.rotation.set(speed>4?.1:0,this.heading,0,'YXZ');
    const c=this.camera,ey=this.pos.y+1.6,cp=Math.cos(this.pitch),dir=[Math.sin(this.yaw)*cp,Math.sin(this.pitch),Math.cos(this.yaw)*cp];
    if(this.first){this.figure.visible=false;c.position.set(this.pos.x,ey,this.pos.z);}
    else{this.figure.visible=true;let d=.5;const max=this.dist;for(;d<max;d+=.25){const x=this.pos.x+dir[0]*d,z=this.pos.z+dir[2]*d,y=ey+.15+dir[1]*d;if(y<this.world.terrain.height(x,z)+.3||this.hitsWall(x,z,.25,y)||d>.9&&this.trunk(x,z))break;}
      this.reach=this.snap?d:this.reach+(Math.max(.6,d-.25)-this.reach)*Math.min(1,d<this.reach?1:dt*4);c.position.set(this.pos.x+dir[0]*this.reach,ey+.15+dir[1]*this.reach,this.pos.z+dir[2]*this.reach);if(this.reach<.9)this.figure.visible=false;}
    this.snap=false;c.rotation.set(-this.pitch,this.yaw,0,'YXZ');
    if(c.fov!==(speed>4?66:62)){c.fov+=((speed>4?66:62)-c.fov)*Math.min(1,dt*6);c.updateProjectionMatrix();}
  }
}
