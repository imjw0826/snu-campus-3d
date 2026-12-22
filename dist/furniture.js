import * as THREE from 'three';
import {Kit,PAT,kitMaterial,inside,openRing,ringSign,ringDistance,random} from './mesh-kit.js?v=20261222-a';
import {isWalk} from './terrain.js?v=20261222-a';

const rand0=random(20260929);
function blob(k,x,y,z,r,sy,color,seed,w=7,h=5){
  const s=k.p.length/3;k.sphere(x,y,z,r,r*sy,r,color,PAT.grass,w,h);const rnd=random(seed);
  const n=(w+1);for(let j=1;j<h;j++)for(let i=0;i<w;i++){const f=.82+rnd()*.36,v=(s+j*n+i)*3;for(const q of i===0?[v,(s+j*n+w)*3]:[v]){k.p[q]=x+(k.p[q]-x)*f;k.p[q+1]=y+(k.p[q+1]-y)*f;k.p[q+2]=z+(k.p[q+2]-z)*f;}}
}
const shape=fn=>{const k=new Kit();fn(k);return k.geometry();};
const bark='#6d5d4c';
const TREES={
  zelkova:{near:shape(k=>{k.cylinder(0,-.4,0,.24,.15,3,bark,PAT.wood,7,false);for(const [a,h] of [[.3,5],[2.4,5.4],[4.3,4.9]])k.beam([0,2.3,0],[Math.cos(a)*1.7,h,Math.sin(a)*1.7],.14,bark);[[0,6.6,0,2.2],[1.7,5.5,.5,1.7],[-1.5,5.7,.9,1.8],[.2,5.4,-1.8,1.7],[-.8,7.5,-.5,1.5],[1.1,7.1,-.6,1.5],[.3,5.1,1.9,1.4]].forEach((b,i)=>blob(k,b[0],b[1],b[2],b[3],.78,['#6f8f4c','#64833f','#7a9a55'][i%3],i+3));}),
    far:shape(k=>{k.cylinder(0,-.4,0,.24,.16,4,bark,0,4,false);blob(k,0,6.1,0,2.9,.86,'#6b8a49',2,6,4);})},
  ginkgo:{near:shape(k=>{k.cylinder(0,-.4,0,.17,.08,7.6,'#7c6f5e',PAT.wood,7,false);[[0,3.7,0,1.35],[.3,4.9,.2,1.3],[-.3,5.9,-.2,1.12],[.1,6.9,.1,.85],[0,7.8,0,.5]].forEach((b,i)=>blob(k,b[0],b[1],b[2],b[3],.85,['#8fae4b','#9bb856','#86a645'][i%3],i+11));}),
    far:shape(k=>{k.cylinder(0,-.4,0,.17,.12,3.2,'#7c6f5e',0,4,false);k.cylinder(0,2.6,0,1.35,.2,5.6,'#8fad4d',PAT.grass,6,false);})},
  pine:{near:shape(k=>{k.beam([0,-.4,0],[.35,3.2,.1],.3,'#8a5a41',PAT.wood);k.beam([.35,3.2,.1],[-.1,6,.2],.2,'#8f5e44',PAT.wood);[[1.4,4.3,.4,1.25],[-1.2,4.9,-.5,1.3],[.2,5.7,1.1,1.15],[-.1,6.5,0,1.35],[.8,5.6,-1.1,1]].forEach((b,i)=>blob(k,b[0],b[1],b[2],b[3],.42,['#3f6140','#48694a','#385739'][i%3],i+23));}),
    far:shape(k=>{k.cylinder(0,-.4,0,.2,.12,5,'#8a5a41',0,4,false);blob(k,0,5.6,0,1.9,.55,'#42633f',5,6,3);})},
  shrub:{near:shape(k=>{blob(k,0,.42,0,.62,.8,'#58773f',31,7,4);blob(k,.45,.36,.2,.42,.85,'#648549',32,6,4);}),far:shape(k=>blob(k,.1,.4,0,.66,.8,'#5c7b43',33,5,3))},
};
const dark='#363b3a',alu='#b9c0c1';
const PROPS={
  bench:shape(k=>{for(const x of [-.72,.72]){k.box(x,0,0,.09,.42,.44,'#cfcdc6',PAT.concrete);k.beam([x,.42,-.2],[x,.84,-.32],.06,dark);}for(let i=0;i<4;i++)k.box(0,.42,-.17+i*.12,1.8,.045,.1,'#9a6a45',PAT.wood);for(let i=0;i<3;i++)k.box(0,.53+i*.12,-.235-i*.035,1.8,.09,.035,'#9a6a45',PAT.wood);}),
  stonebench:shape(k=>{k.box(0,.36,0,1.7,.11,.48,'#c4bfb3',PAT.stone);for(const x of [-.62,.62])k.box(x,0,0,.16,.36,.4,'#d8d5cc',PAT.concrete);}),
  lamp:shape(k=>{k.cylinder(0,0,0,.16,.11,.6,dark,0,8);k.cylinder(0,.6,0,.065,.05,3,dark,0,8,false);k.beam([-.42,3.5,0],[.42,3.5,0],.05,dark);for(const x of [-.42,.42]){k.cylinder(x,3.5,0,.05,.08,.12,dark,0,6);k.sphere(x,3.78,0,.17,.17,.17,'#f6efd8',0,8,6);k.cylinder(x,3.94,0,.1,.02,.08,dark,0,6);}}),
  street:shape(k=>{k.cylinder(0,0,0,.11,.07,7.4,'#d7d9d7',0,8);k.beam([0,7.3,0],[0,7.9,1.7],.07,'#d7d9d7');k.box(0,7.86,2,.24,.09,.7,'#4a4f50');k.box(0,7.84,2,.18,.03,.6,'#fbf5e2');}),
  bin:shape(k=>{k.box(-.27,0,0,.46,.92,.46,'#4c6a58');k.box(.27,0,0,.46,.92,.46,'#5a6063');k.box(-.27,.92,0,.5,.07,.5,dark);k.box(.27,.92,0,.5,.07,.5,dark);}),
  bollard:shape(k=>{k.cylinder(0,0,0,.05,.05,.75,'#e2622b',0,8);k.cylinder(0,.45,0,.053,.053,.12,'#f1efe6',0,8,false);k.cylinder(0,0,0,.12,.1,.05,dark,0,8);}),
  shelter:shape(k=>{for(const x of [-2,2])for(const z of [-.6,.55])k.box(x,0,z,.09,2.5,.09,dark);k.box(0,2.5,0,4.6,.12,1.7,'#51585a',PAT.seam);k.box(0,.35,-.62,3.9,1.9,.03,'#8fb0b5',PAT.glass);k.box(-2,.35,-.05,.03,1.9,1.1,'#8fb0b5',PAT.glass);k.box(0,.44,-.3,2.8,.07,.38,'#9a6a45',PAT.wood);for(const x of [-1.2,1.2])k.box(x,0,-.3,.07,.44,.32,dark);k.box(2.6,0,.4,.07,2.8,.07,alu);k.box(2.6,2,.4,.55,.8,.06,'#2f6fb2');k.box(1.55,.8,-.59,.9,1.3,.04,'#e8e6de');}),
  bikerack:shape(k=>{for(let i=0;i<6;i++){const x=i*.55-1.4;k.beam([x,0,.3],[x,.75,.3],.045,alu);k.beam([x,.75,.3],[x,.75,-.3],.045,alu);k.beam([x,.75,-.3],[x,0,-.3],.045,alu);if(i%2){k.cylinder(x+.2,.02,0,.01,.01,.01,dark,0,4);for(const z of [-.52,.52])for(let a=0;a<10;a++){const p=t=>[x+.2,.34+Math.sin(t)*.32,z+Math.cos(t)*.32];k.beam(p(a*.628),p(a*.628+.628),.035,dark);}k.beam([x+.2,.34,-.52],[x+.2,.8,-.2],.035,'#c44b3a');k.beam([x+.2,.8,-.2],[x+.2,.8,.4],.035,'#c44b3a');k.beam([x+.2,.34,0],[x+.2,.8,.35],.035,'#c44b3a');k.beam([x+.2,.34,.52],[x+.2,1,.38],.035,'#c44b3a');k.box(x+.2,.93,-.22,.13,.05,.26,dark);}}}),
  car:shape(k=>{const w='#ffffff',g='#34434a';const pts=[[-2.2,.32],[-2.2,.82],[-1.5,.94],[1.55,.94],[2.2,.86],[2.25,.32]];const side=(p,x)=>p.map(([z,y])=>[x,y,z]);for(const s of [-1,1])k.face(side(pts,s*.88),w,0,[s,0,0]);for(let i=0;i<pts.length;i++){const a=pts[i],b=pts[(i+1)%pts.length];k.face([[-.88,a[1],a[0]],[.88,a[1],a[0]],[.88,b[1],b[0]],[-.88,b[1],b[0]]],w,0,[0,(a[1]+b[1])/2-.6,(a[0]+b[0])/2*.4]);}
    const cab=[[-1.35,.94],[-.75,1.44],[.95,1.46],[1.72,.94]],T=.68;for(const s of [-1,1])k.face([[s*.84,cab[0][1],cab[0][0]],[s*T,cab[1][1],cab[1][0]],[s*T,cab[2][1],cab[2][0]],[s*.84,cab[3][1],cab[3][0]]],g,PAT.glass,[s,.2,0]);k.face([[-.84,.94,-1.35],[.84,.94,-1.35],[T,1.44,-.75],[-T,1.44,-.75]],g,PAT.glass,[0,1,-1]);k.face([[-.84,.94,1.72],[.84,.94,1.72],[T,1.46,.95],[-T,1.46,.95]],g,PAT.glass,[0,1,1]);k.box(0,1.42,.1,T*2+.03,.06,1.72,w);
    for(const x of [-.8,.8])for(const z of [-1.4,1.4]){for(let i=0;i<10;i++){const p=(t,r=.32)=>[x+Math.sign(x)*.1,.32+Math.sin(t)*r,z+Math.cos(t)*r];k.face([p(i*.628),p(i*.628+.628),[x+Math.sign(x)*.1,.32,z]],i%2?'#24282a':'#2b3032',0,[Math.sign(x),0,0]);}k.box(x,.02,z,.2,.6,.36,'#24282a');}k.box(0,.55,-2.2,1.5,.16,.06,'#e9ecea');k.box(0,.62,2.24,1.6,.14,.05,'#a93227');}),
};
// Instances grouped in square cells: off-screen cells are culled, distant ones use the light mesh.
class Scatter {
  constructor(cell=140){this.whole=new THREE.Group();this.cell=cell;this.map=new Map();this.group=new THREE.Group();this.cells=[];}
  add(kind,x,y,z,angle=0,scale=1,tint=null,sy=scale){const k=kind+'|'+Math.floor(x/this.cell)+'|'+Math.floor(z/this.cell);(this.map.get(k)||this.map.set(k,[]).get(k)).push([x,y,z,angle,scale,tint,sy]);}
  build(){const m=new THREE.Matrix4(),q=new THREE.Quaternion(),up=new THREE.Vector3(0,1,0),c=new THREE.Color();
    const every=new Map();for(const [key,items] of this.map){const k=key.split('|')[0];every.set(k,[...(every.get(k)||[]),...items]);}
    for(const [key,items] of this.map){const [kind,i,j]=key.split('|'),t=TREES[kind],mk=g=>{const mesh=new THREE.InstancedMesh(g,kitMaterial,items.length);items.forEach(([x,y,z,a,s,tint,sy],n)=>{mesh.setMatrixAt(n,m.compose(new THREE.Vector3(x,y,z),q.setFromAxisAngle(up,a),new THREE.Vector3(s,sy,s)));if(tint)mesh.setColorAt(n,c.set(tint));});mesh.castShadow=true;mesh.receiveShadow=!t;this.group.add(mesh);return mesh;};
      const near=mk(t?t.near:PROPS[kind]),far=t?mk(t.far):null;this.cells.push({x:(+i+.5)*this.cell,z:(+j+.5)*this.cell,near,far,small:!t||kind==='shrub'});}
    // The overview draws each kind once, always with the light mesh.
    for(const [kind,items] of every){if(['bollard','bin'].includes(kind))continue;const mesh=new THREE.InstancedMesh(TREES[kind]?.far||PROPS[kind],kitMaterial,items.length);items.forEach(([x,y,z,a,s,tint,sy],n)=>{mesh.setMatrixAt(n,m.compose(new THREE.Vector3(x,y,z),q.setFromAxisAngle(up,a),new THREE.Vector3(s,sy,s)));if(tint)mesh.setColorAt(n,c.set(tint));});mesh.castShadow=kind!=='shrub';this.whole.add(mesh);}
    this.map.clear();this.update(null);}
  update(p){this.whole.visible=!p;this.group.visible=!!p;if(p)for(const c of this.cells){const d=p?Math.hypot(p.x-c.x,p.z-c.z):1e9,n=d<230;if(c.far){c.near.visible=n;c.far.visible=!n&&(!c.small||d<420||!p);}else c.near.visible=!p||d<520;}}
}
export class Furniture {
  constructor(data,terrain,streets,doors){
    this.data=data;this.t=terrain;this.s=streets;this.scatter=new Scatter();this.solids=[];this.extra=new THREE.Group();
    this.placed=new Map();this.doors=doors;
    this.streetLife();this.busStops();this.gate();this.vegetation();this.signs();this.cars();
    this.clearPaths();this.scatter.build();this.extra.add(this.scatter.group,this.scatter.whole);
  }
  free(x,z,r,gap=1){ // keeps props off roads, stairs, doors and each other
    if(!this.t.inFine(x,z,8)||this.s.carriage.hit(x,z,r)||this.s.stairs.hit(x,z,r+.4)||this.s.building(x,z,r+.6)||this.s.insideBuilding(x,z))return false;
    for(let i=-1;i<=1;i++)for(let j=-1;j<=1;j++)for(const q of this.placed.get((Math.floor(x/8)+i)*4096+Math.floor(z/8)+j)||[])if(Math.hypot(q[0]-x,q[1]-z)<r+q[2]+gap)return false;return true;}
  // Nothing may stand on the line people walk along.
  clearPaths(){
    const cells=new Map(),key=(x,z)=>Math.floor(x/4)*8192+Math.floor(z/4);
    for(const r of this.data.roads){if(r.bridge||!isWalk(r.type))continue;for(let i=1;i<r.points.length;i++){const a=r.points[i-1],b=r.points[i],l=Math.hypot(b[0]-a[0],b[1]-a[1]);for(let s=0;s<=l;s+=.8){const t=s/(l||1),p=[a[0]+(b[0]-a[0])*t,a[1]+(b[1]-a[1])*t],k=key(...p);(cells.get(k)||cells.set(k,[]).get(k)).push(p);}}}
    const on=(x,z,r)=>{for(let i=-1;i<=1;i++)for(let j=-1;j<=1;j++)for(const p of cells.get(key(x+i*4,z+j*4))||[])if(Math.hypot(p[0]-x,p[1]-z)<r)return true;return false;},reach={bench:1.5,stonebench:1.5,bikerack:1.8,car:2.2,shelter:0};
    for(const [k,items] of this.scatter.map){const r=reach[k.split('|')[0]]??.8;if(r)this.scatter.map.set(k,items.filter(q=>!on(q[0],q[2],r)));}
    this.solids=this.solids.filter(q=>q[2]>.99&&q[2]<1.05||!on(q[0],q[1],q[2]+.55));
  }
  put(x,z,r,solid=r){const k=Math.floor(x/8)*4096+Math.floor(z/8);(this.placed.get(k)||this.placed.set(k,[]).get(k)).push([x,z,r]);if(solid)this.solids.push([x,z,solid]);}
  along(r,step,visit){let carry=step*.5;for(let i=1;i<r.points.length;i++){const a=r.points[i-1],b=r.points[i],l=Math.hypot(b[0]-a[0],b[1]-a[1]);while(carry<l){visit(a[0]+(b[0]-a[0])*carry/l,a[1]+(b[1]-a[1])*carry/l,(b[0]-a[0])/l,(b[1]-a[1])/l);carry+=step;}carry-=l;}}
  inCampus(x,z){return this.data.boundary.some(b=>inside(x,z,b));}
  streetLife(){
    for(const d of this.doors.values())if(d)this.put(d.x+d.nx*3,d.z+d.nz*3,2.6,0);
    const S=this.scatter,h=(x,z)=>this.t.height(x,z);let n=0;
    for(const r of this.s.roads){if(r.bridge||r.area||r.type==='steps'||r.footway==='crossing')continue;
      if(!isWalk(r.type)){if(r.half<2.9||r.service==='parking_aisle')continue;let side=1;this.along(r,34,(x,z,ux,uz)=>{side=-side;const o=(r.half+.75)*side,px=x-uz*o,pz=z+ux*o;if(!this.free(px,pz,.25))return;S.add('street',px,h(px,pz),pz,Math.atan2(uz*side,-ux*side));this.put(px,pz,.3,.18);});continue;}
      if(r.type==='path')continue;let side=1;
      this.along(r,r.footway==='sidewalk'?46:26,(x,z,ux,uz)=>{side=-side;const o=(r.half+.45)*side,px=x-uz*o,pz=z+ux*o;if(!this.inCampus(px,pz)||!this.free(px,pz,.25)||this.s.walks.hit(px,pz,-.2))return;S.add('lamp',px,h(px,pz)+.05,pz,Math.atan2(-uz,ux));this.put(px,pz,.4,.2);});
      this.along(r,r.type==='pedestrian'?18:r.footway==='sidewalk'?70:32,(x,z,ux,uz)=>{for(const d of [1,-1]){const o=(r.half+.85)*d,px=x-uz*o,pz=z+ux*o;if(!this.inCampus(px,pz)||!this.free(px,pz,.8,1.2)||this.s.walks.hit(px,pz,-.1))continue;const kind=n%3===2?'stonebench':'bench';S.add(kind,px,h(px,pz)+.06,pz,Math.atan2(uz*d,-ux*d));this.put(px,pz,1,.62);n++;if(n%4===0){const bx=px+ux*1.7,bz=pz+uz*1.7;if(this.free(bx,bz,.3,.1)){S.add('bin',bx,h(bx,bz)+.03,bz,Math.atan2(uz*d,-ux*d));this.put(bx,bz,.5,.4);}}if(r.type!=='pedestrian')break;}});
    }
    this.benches=n;
    for(const l of this.s.roads)if(l.footway==='crossing')for(const p of [l.points[0],l.points.at(-1)])for(const o of [-1.5,1.5]){const q=l.points[0]===p?l.points[1]:l.points.at(-2),m=Math.hypot(q[0]-p[0],q[1]-p[1])||1,x=p[0]-(q[1]-p[1])/m*o,z=p[1]+(q[0]-p[0])/m*o;if(this.inCampus(x,z)&&this.free(x,z,.1,.2)){S.add('bollard',x,h(x,z)+.08,z);this.put(x,z,.12,.1);}}
    for(const [x,z] of this.data.features.bicycle_parking)if(this.free(x,z,1,.2)){S.add('bikerack',x,h(x,z)+.05,z);this.put(x,z,1.6,1.1);}
    let q=0;for(const [b,d] of this.doors)if(d&&b.area>900&&q++%2===0){const x=d.x+d.nx*2.6-d.nz*6.5,z=d.z+d.nz*2.6+d.nx*6.5;if(this.free(x,z,1.2,.2)){S.add('bikerack',x,h(x,z)+.03,z,Math.atan2(d.nx,d.nz));this.put(x,z,1.7,1.1);}}
  }
  busStops(){
    for(const [x,z,name] of this.data.features.bus_stop){let best=null;for(const r of this.s.roads){if(isWalk(r.type))continue;for(let i=1;i<r.points.length;i++){const a=r.points[i-1],b=r.points[i],dx=b[0]-a[0],dz=b[1]-a[1],t=Math.max(0,Math.min(1,((x-a[0])*dx+(z-a[1])*dz)/(dx*dx+dz*dz||1))),px=a[0]+dx*t,pz=a[1]+dz*t,d=Math.hypot(x-px,z-pz);if(!best||d<best.d)best={d,px,pz,ux:dx/Math.hypot(dx,dz),uz:dz/Math.hypot(dx,dz),r};}}
      if(!best||best.d>25||best.r.half<2.6)continue;const s=((x-best.px)*-best.uz+(z-best.pz)*best.ux)>=0?1:-1,o=(best.r.half+2.1)*s,px=best.px-best.uz*o,pz=best.pz+best.ux*o;if(!this.free(px,pz,.9,.4))continue;
      this.scatter.add('shelter',px,this.t.height(px,pz)+.1,pz,Math.atan2(best.uz*s,-best.ux*s));this.put(px,pz,3,0);for(const k of [-1.6,-.8,0,.8,1.6])this.solids.push([px+best.ux*k-best.uz*s*.55,pz+best.uz*k+best.ux*s*.55,.28]);}
  }
  // 정문: the steel ㄱ·ㅅ·ㄷ monogram ("샤") spanning the main road
  gate(){
    // arms point to the right-hand side of someone entering from the city (north)
    const p=this.data.gate.points,b=[(p[0][0]+p[3][0])/2,(p[0][1]+p[3][1])/2],a=[(p[1][0]+p[2][0])/2,(p[1][1]+p[2][1])/2],w=Math.hypot(b[0]-a[0],b[1]-a[1]),ux=(b[0]-a[0])/w,uz=(b[1]-a[1])/w,c=[(a[0]+b[0])/2,(a[1]+b[1])/2],g=this.t.height(...c),k=new Kit(),col='#6f8794';
    const P=(u,y,d=0)=>[c[0]+ux*u-uz*d,g+y,c[1]+uz*u+ux*d],W=w/2;
    // twin-chord lattice members: two tubes with cross bracing
    const truss=(p0,p1,t=1.5)=>{for(const d of [-.75,.75])for(const o of [-t/2,t/2]){const dx=p1[0]-p0[0],dy=p1[1]-p0[1],l=Math.hypot(dx,dy),nx=-dy/l*o,ny=dx/l*o;k.beam(P(p0[0]+nx,p0[1]+ny,d),P(p1[0]+nx,p1[1]+ny,d),.3,col);}
      const dx=p1[0]-p0[0],dy=p1[1]-p0[1],l=Math.hypot(dx,dy),n=Math.max(2,Math.round(l/1.7));for(let i=0;i<n;i++)for(const d of [-.75,.75]){const s=i%2?1:-1,q=(t0,o)=>P(p0[0]+dx*t0-dy/l*o,p0[1]+dy*t0+dx/l*o,d);k.beam(q(i/n,s*t/2),q((i+1)/n,-s*t/2),.13,col);}for(let i=0;i<=n;i++){const q=(o,d)=>P(p0[0]+dx*i/n-dy/l*o,p0[1]+dy*i/n+dx/l*o,d);for(const o of [-t/2,t/2])k.beam(q(o,-.75),q(o,.75),.12,col);}};
    truss([-W-2.6,0],[-.2,17.6]);truss([W+2.6,0],[.2,17.6]);          // ㅅ
    truss([-W*.74,6.6],[W*.62,6.6],1.2);truss([-W*.02,6.6],[-W*.02,0],1.1); // ㄱ stroke and its post
    truss([W*.62,6.6],[W+1.9,6.6],1.1);truss([W*.72,11],[W+3.4,11],1.1);    // ㄷ arms
    const m=k.mesh();this.extra.add(m);for(const u of [-W-2.6,W+2.6,-W*.02])this.solids.push([c[0]+ux*u,c[1]+uz*u,1]);this.gateAt={x:c[0],z:c[1],ux,uz};
  }
  vegetation(){
    const S=this.scatter,h=(x,z)=>this.t.height(x,z),rnd=random(77),pick=a=>a[Math.floor(rnd()*a.length)],tints=['#ffffff','#eef3da','#dfe8cf','#fff6d8','#e6efe0'];
    const plant=(kind,x,z,s,r=.34)=>{S.add(kind,x,h(x,z),z,rnd()*6.28,s,pick(tints),s*(.88+rnd()*.28));this.put(x,z,r+.5,r);};let count=0;
    for(const r of this.s.roads){if(r.bridge||r.area||r.type==='steps'||r.type==='path'||r.footway==='crossing')continue;const car=!isWalk(r.type);if(car&&(r.half<2.9||r.service==='parking_aisle'))continue;const kind=car?(r.half>4?'ginkgo':'zelkova'):null;
      this.along(r,car?9:13,(x,z,ux,uz)=>{for(const d of [-1,1]){if(!car&&rnd()<.35)continue;const o=(r.half+(car?1.25:1.5+rnd()))*d,px=x-uz*o,pz=z+ux*o;if(!this.free(px,pz,.5,car?3:2.6)||this.s.walks.hit(px,pz,car?-.55:.3)||this.s.building(px,pz,3))continue;if(this.s.crossings.hit(px,pz,2))continue;plant(kind||pick(['zelkova','pine','zelkova','ginkgo']),px,pz,.8+rnd()*.35);count++;}});}
    const pitches=this.data.land.filter(l=>l.type==='pitch'||l.type==='water'),woods=this.data.land.filter(l=>l.type==='wood'||l.type==='forest').map(l=>({p:l.points,b:this.t.bounds(l.points,0)})),grass=this.data.land.filter(l=>l.type==='grass').map(l=>({p:l.points,b:this.t.bounds(l.points,0)})),lots=this.data.parking.filter(p=>p.kind==='surface');
    const within=(list,x,z)=>list.some(l=>x>=l.b[0]&&x<=l.b[2]&&z>=l.b[1]&&z<=l.b[3]&&inside(x,z,l.p));
    for(let gx=-780;gx<780;gx+=9)for(let gz=-1380;gz<1380;gz+=9){const x=gx+rnd()*7,z=gz+rnd()*7,campus=this.inCampus(x,z),wood=within(woods,x,z);
      if(!campus){const d=Math.min(...this.data.boundary.map(b=>ringDistance(x,z,b)));if(d>40&&rnd()<(d-40)/150)continue;}if(campus&&!wood&&rnd()<(within(grass,x,z)?.93:.55))continue;
      if(pitches.some(l=>inside(x,z,l.points))||lots.some(l=>inside(x,z,l.points))||this.s.roads.some(r=>r.area&&inside(x,z,r.points)))continue;if(!this.free(x,z,.6,2.4)||this.s.walks.hit(x,z,.8)||this.s.building(x,z,2.6))continue;
      const gate=this.gateAt;if(gate&&Math.hypot(x-gate.x,z-gate.z)<22)continue;plant(wood||!campus?pick(['pine','zelkova','zelkova','pine']):pick(['zelkova','zelkova','pine','ginkgo']),x,z,.85+rnd()*.55);count++;}
    for(const b of this.data.buildings){if(!b.area)continue;const q=b.ring,s=ringSign(q),d=this.doors.get(b);for(let i=0;i<q.length;i++){const a=q[i],c=q[(i+1)%q.length],l=Math.hypot(c[0]-a[0],c[1]-a[1]);if(l<7||rnd()<.25)continue;const nx=s*(c[1]-a[1])/l,nz=-s*(c[0]-a[0])/l;for(let u=1.5;u<l-1;u+=1.25){const x=a[0]+(c[0]-a[0])*u/l+nx*1.9,z=a[1]+(c[1]-a[1])*u/l+nz*1.9;if(d&&Math.hypot(x-d.x,z-d.z)<7)continue;if(this.s.insideBuilding(x,z)||this.s.carriage.hit(x,z,.8)||this.s.walks.hit(x,z,.6)||this.s.stairs.hit(x,z,.8))continue;S.add('shrub',x,h(x,z)-.05,z,rnd()*6.28,.85+rnd()*.4,pick(tints));}}}
    this.trees=count;
  }
  signs(){
    const list=[...this.doors].filter(([b,d])=>d&&(b.number||b.name)),cw=256,ch=72,cols=8,rows=Math.ceil(list.length/cols),cv=document.createElement('canvas');cv.width=cw*cols;cv.height=ch*rows+Math.ceil(list.length/16)*64;const x=cv.getContext('2d');
    const pos=[],uv=[],idx=[],nor=[],k=new Kit(),off=ch*rows;const quad=(c,ux,uz,nx,nz,w,h,u0,v0,u1,v1)=>{const s=pos.length/3;for(const [a,b] of [[-1,-1],[1,-1],[1,1],[-1,1]]){pos.push(c[0]+ux*a*w/2,c[1]+b*h/2,c[2]+uz*a*w/2);nor.push(nx,0,nz);uv.push(a<0?u0:u1,b<0?1-v1:1-v0);}idx.push(s,s+1,s+2,s,s+2,s+3);};
    list.forEach(([b,d],i)=>{const cx=(i%cols)*cw,cy=Math.floor(i/cols)*ch;x.fillStyle='#2a5d9c';x.fillRect(cx,cy,cw,ch);x.fillStyle='#4f9a5b';x.fillRect(cx,cy,b.number?70:0,ch);x.fillStyle='#fff';x.textBaseline='middle';x.font='700 '+(b.number?.length>4?22:30)+'px system-ui, sans-serif';x.textAlign='center';if(b.number)x.fillText(b.number,cx+35,cy+ch/2+1,64);x.textAlign='left';x.font='600 21px system-ui, sans-serif';const name=b.name.replace(/^관악 \S+동/,'').replace(/[\[\]]/g,'')||b.name;x.fillText(name,cx+(b.number?80:12),cy+ch/2+1,cw-(b.number?90:24));
      let spot=null;for(const o of [5.4,-5.4,7.5,-7.5,3.8,-3.8]){const px=d.x+d.nx*3.4-d.nz*o,pz=d.z+d.nz*3.4+d.nx*o;if(this.free(px,pz,.3,.1)&&!this.s.walks.hit(px,pz,0)){spot=[px,pz];break;}}
      if(spot){const g=this.t.height(...spot),ux=d.nz,uz=-d.nx;this.put(spot[0],spot[1],1,.3);for(const o of [-.85,.85])k.box(spot[0]+ux*o,g-.2,spot[1]+uz*o,.07,1.7,.07,dark);k.obox(spot[0],g+.72,spot[1],ux,uz,1.95,.62,.07,'#24496f');for(const f of [1,-1])quad([spot[0]+d.nx*.045*f,g+1.03,spot[1]+d.nz*.045*f],ux*f,uz*f,d.nx*f,d.nz*f,1.9,.55,cx/cv.width,cy/cv.height,(cx+cw)/cv.width,(cy+ch)/cv.height);}
      const w=b.wallSign;if(w&&b.number){const sx=(i%16)*128,sy=off+Math.floor(i/16)*64;x.font='800 46px system-ui, sans-serif';x.textAlign='center';x.fillStyle='#eef0ec';x.strokeStyle='rgba(40,46,50,.75)';x.lineWidth=5;x.strokeText(b.number,sx+64,sy+33,120);x.fillText(b.number,sx+64,sy+33,120);const ux=w.nz,uz=-w.nx;quad([w.x+b.box.center[0]+w.nx*.35,w.y+b.ground,w.z+b.box.center[1]+w.nz*.35],ux,uz,w.nx,w.nz,3.6,1.8,sx/cv.width,sy/cv.height,(sx+128)/cv.width,(sy+64)/cv.height);}
    });
    const t=new THREE.CanvasTexture(cv);t.colorSpace=THREE.SRGBColorSpace;t.anisotropy=8;const g=new THREE.BufferGeometry();g.setAttribute('position',new THREE.Float32BufferAttribute(pos,3));g.setAttribute('normal',new THREE.Float32BufferAttribute(nor,3));g.setAttribute('uv',new THREE.Float32BufferAttribute(uv,2));g.setIndex(idx);
    this.extra.add(new THREE.Mesh(g,new THREE.MeshStandardMaterial({map:t,alphaTest:.35,roughness:.7})),k.mesh());
  }
  cars(){
    const S=this.scatter,rnd=random(31),paint=['#e9ebea','#d5d8d9','#8f979b','#3a3f43','#1f2326','#b8bec1','#41597a','#8d3a34'];let n=0;
    const add=(x,z,a)=>{S.add('car',x,this.t.height(x,z)+.05,z,a,1,paint[Math.floor(rnd()*paint.length)]);const fx=Math.sin(a),fz=Math.cos(a);for(const o of [-1.4,0,1.4])this.solids.push([x+fx*o,z+fz*o,.95]);n++;};
    for(const p of this.data.parking)for(const b of p.bays||[])add(...b);
    for(const r of this.s.roads){if(isWalk(r.type)||r.bridge||r.lanes||r.oneway||r.half<2.9||!['service','residential'].includes(r.type)||r.service)continue;this.along(r,6.2,(x,z,ux,uz)=>{if(rnd()<.62)return;const o=r.half-1.15,px=x-uz*o,pz=z+ux*o;if(!this.inCampus(px,pz)||this.s.carriage.hit(px,pz,1.4,r)||this.s.crossings.hit(px,pz,4)||this.s.insideBuilding(px,pz)||this.s.stairs.hit(px,pz,2)||this.s.walks.hit(px,pz,.6)||[...this.doors.values()].some(d=>d&&Math.hypot(d.x-px,d.z-pz)<6))return;add(px,pz,Math.atan2(ux,uz));});}
    this.carCount=n;
  }
}
