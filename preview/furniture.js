import * as THREE from 'three';
import {regions} from './native.js?v=20261229-a';
import {Kit,PAT,kitMaterial,inside,openRing,ringSign,ringDistance,random} from './mesh-kit.js?v=20261229-a';
import {PLANTS,TUFT,leafMaterial} from './foliage.js?v=20261229-a';
import {buildGate} from './gate.js?v=20261229-a';
import {isWalk} from './ground.js?v=20261229-a';
import {CARS,CAR_KINDS} from './cars.js?v=20261229-a';
import { lite, release, releaseImage } from './device.js?v=20261229-a';

const TREES=PLANTS;
const shape=fn=>{const k=new Kit();fn(k);return k.geometry();};
const dark='#363b3a',alu='#b9c0c1';
// Smooth skin over a row of cross-sections, for bodywork.
function loft(k,rows,color,pat=0,ends=false){
  const c=new THREE.Color(color).toArray(),s=k.p.length/3,m=rows[0].length,sub=(a,b)=>[a[0]-b[0],a[1]-b[1],a[2]-b[2]];
  rows.forEach((r,i)=>r.forEach((p,j)=>{const u=sub(rows[Math.min(i+1,rows.length-1)][j],rows[Math.max(i-1,0)][j]),v=sub(r[Math.min(j+1,m-1)],r[Math.max(j-1,0)]);let n=[v[1]*u[2]-v[2]*u[1],v[2]*u[0]-v[0]*u[2],v[0]*u[1]-v[1]*u[0]];const l=Math.hypot(...n)||1;if(n[0]*p[0]+n[1]*(p[1]-.5)<0)n=n.map(e=>-e);k.vertex(...p,n[0]/l,n[1]/l,n[2]/l,c,pat);}));
  for(let i=1;i<rows.length;i++)for(let j=1;j<m;j++){const a=s+(i-1)*m+j-1,b=a+1,d=a+m,e=d+1;k.i.push(a,d,b,b,d,e);}
  if(!ends)for(const [r,z] of [[rows[0],-1],[rows.at(-1),1]])k.face(r,color,pat,[0,0,z]);
}
export const PROPS={
  bench:shape(k=>{for(const x of [-.72,.72]){k.box(x,0,0,.09,.42,.44,'#cfcdc6',PAT.concrete);k.beam([x,.42,-.2],[x,.84,-.32],.06,dark);
    k.beam([x,.42,.14],[x,.67,.14],.045,dark);
    k.beam([x,.67,.18],[x,.67,-.26],.058,dark);
    k.box(x,.69,-.04,.075,.028,.46,'#ab8055',PAT.wood);}for(let i=0;i<4;i++)k.box(0,.42,-.17+i*.12,1.8,.045,.1,'#9a6a45',PAT.wood);for(let i=0;i<3;i++)k.box(0,.53+i*.12,-.235-i*.035,1.8,.09,.035,'#9a6a45',PAT.wood);}),
  stonebench:shape(k=>{k.box(0,.36,0,1.7,.11,.48,'#c4bfb3',PAT.stone);for(const x of [-.62,.62])k.box(x,0,0,.16,.36,.4,'#d8d5cc',PAT.concrete);}),
  lamp:shape(k=>{k.cylinder(0,0,0,.16,.11,.6,dark,0,8);k.cylinder(0,.6,0,.065,.05,3,dark,0,8,false);k.beam([-.42,3.5,0],[.42,3.5,0],.05,dark);for(const x of [-.42,.42]){k.cylinder(x,3.5,0,.05,.08,.12,dark,0,6);k.cylinder(x,3.62,0,.1,.16,.28,'#f6efd8',PAT.lamp,8);
    k.cylinder(x,3.9,0,.235,.055,.1,dark,0,8);
    k.cylinder(x,3.58,0,.14,.12,.06,dark,0,8);}}),
  street:shape(k=>{k.cylinder(0,0,0,.11,.07,7.4,'#d7d9d7',0,8);k.beam([0,7.3,0],[0,7.9,1.7],.07,'#d7d9d7');k.box(0,7.86,2,.24,.09,.7,'#4a4f50');k.box(0,7.84,2,.18,.03,.6,'#fbf5e2',PAT.lamp);}),
  bin:shape(k=>{k.box(-.27,0,0,.46,.92,.46,'#4c6a58');k.box(.27,0,0,.46,.92,.46,'#5a6063');k.box(-.27,.92,0,.5,.07,.5,dark);k.box(.27,.92,0,.5,.07,.5,dark);}),
  bollard:shape(k=>{k.cylinder(0,0,0,.05,.05,.75,'#e2622b',0,8);k.cylinder(0,.45,0,.053,.053,.12,'#f1efe6',0,8,false);k.cylinder(0,0,0,.12,.1,.05,dark,0,8);}),
  shelter:shape(k=>{for(const x of [-2,2])for(const z of [-.6,.55])k.box(x,0,z,.09,2.5,.09,dark);k.box(0,2.5,0,4.6,.12,1.7,'#51585a',PAT.seam);k.box(0,.35,-.62,3.9,1.9,.03,'#8fb0b5',PAT.carglass);k.box(-2,.35,-.05,.03,1.9,1.1,'#8fb0b5',PAT.carglass);k.box(0,.44,-.3,2.8,.07,.38,'#9a6a45',PAT.wood);for(const x of [-1.2,1.2])k.box(x,0,-.3,.07,.44,.32,dark);k.box(2.6,0,.4,.07,2.8,.07,alu);k.box(2.6,2,.4,.55,.8,.06,'#2f6fb2');k.box(1.55,.8,-.59,.9,1.3,.04,'#e8e6de');}),
  bikerack:shape(k=>{for(let i=0;i<6;i++){const x=i*.55-1.4;k.beam([x,0,.3],[x,.75,.3],.045,alu);k.beam([x,.75,.3],[x,.75,-.3],.045,alu);k.beam([x,.75,-.3],[x,0,-.3],.045,alu);if(i%2){k.cylinder(x+.2,.02,0,.01,.01,.01,dark,0,4);for(const z of [-.52,.52])for(let a=0;a<10;a++){const p=t=>[x+.2,.34+Math.sin(t)*.32,z+Math.cos(t)*.32];k.beam(p(a*.628),p(a*.628+.628),.035,dark);}k.beam([x+.2,.34,-.52],[x+.2,.8,-.2],.035,'#c44b3a');k.beam([x+.2,.8,-.2],[x+.2,.8,.4],.035,'#c44b3a');k.beam([x+.2,.34,0],[x+.2,.8,.35],.035,'#c44b3a');k.beam([x+.2,.34,.52],[x+.2,1,.38],.035,'#c44b3a');k.box(x+.2,.93,-.22,.13,.05,.26,dark);}}}),
  // Green city bus of the lines that climb through the campus.
  bus:shape(k=>{const g='#3f9a55',w='#f1f3ee',t='#1b1e20',glass='#26343a',Z=5.3,W=1.22;
    const ring=(z,e)=>[[-W*.96,.32],[-W,.5],[-W,1.35],[-W,2.55],[-W*.9,2.88],[-W*.6,2.98],[0,3.02],[W*.6,2.98],[W*.9,2.88],[W,2.55],[W,1.35],[W,.5],[W*.96,.32]].map(([x,y])=>[x*e,y<1?y:1+(y-1)*(e<1?.985:1),z]);
    loft(k,[ring(-Z,.95),ring(-Z+.18,1),ring(Z-.22,1),ring(Z,.94)],g);
    for(const s of [-1,1]){k.box(s*(W+.004),1.38,-.1,.02,1.02,9.6,glass,PAT.carglass);for(let i=0;i<8;i++)k.box(s*(W+.014),1.36,-4.7+i*1.3,.02,1.06,.07,t);k.box(s*(W+.008),.62,0,.02,.16,10.2,w);
      for(const z of [3.05,-2.9]){k.box(s*(W-.02),.28,z,.08,.78,1.12,t);const disc=(r,o,c)=>k.face(Array.from({length:18},(_,i)=>[s*o,.48+Math.sin(i*.349)*r,z+Math.cos(i*.349)*r]),c,0,[s,0,0]);disc(.47,W+.03,'#202325');disc(.29,W+.036,'#a9afb0');disc(.1,W+.042,'#4d5354');}
      k.box(s*.86,.72,Z-.02,.34,.2,.08,'#f4f5ef',PAT.lamp);k.box(s*.9,.8,-Z+.02,.22,.5,.08,'#a32b25');k.box(s*(W+.14),1.9,Z-.1,.12,.42,.16,t);}
    k.box(W+.012,.42,4.25,.03,2,1,'#2b3a40',PAT.carglass);k.box(W+.012,.42,.2,.03,2,1.2,'#2b3a40',PAT.carglass);
    k.box(0,1.12,Z-.03,2.12,1.32,.05,glass,PAT.carglass);k.box(0,2.5,Z-.02,1.7,.3,.06,'#0d0f10');k.box(-.12,2.56,Z+.015,1,.18,.01,'#e9b23c',PAT.lamp);k.box(0,.4,Z-.02,2.2,.26,.1,'#2e3335');k.box(0,1.5,-Z+.02,1.9,.95,.05,glass,PAT.carglass);k.box(0,.46,Z+.04,.52,.12,.02,'#f2d44a');k.box(0,3,-1.4,1.5,.16,2.2,w);k.box(0,3,2.2,1.4,.14,1.6,w);
  }),
};
// Light stand-in for cars far away.
const FARCAR=shape(k=>{const w='#ffffff',g='#46555c',tyre='#24272a';
    const body=[[-2.3,.6,.56,.36],[-2.22,.78,.65,.27],[-1.9,.88,.75,.22],[-1.2,.91,.86,.2],[-.8,.91,.92,.2],[1.3,.91,.97,.2],[1.95,.87,.98,.23],[2.2,.79,.94,.3],[2.28,.66,.8,.42]];
    loft(k,body.map(([z,a,h,b])=>[[-a*.88,b],[-a,b+.14],[-a,h*.74],[-a*.95,h-.06],[-a*.78,h],[0,h+.025],[a*.78,h],[a*.95,h-.06],[a,h*.74],[a,b+.14],[a*.88,b]].map(([x,y])=>[x,y,z])),w,PAT.carpaint);
    const cabin=[[-1.12,.78,.74,.9],[-.35,.8,.62,1.38],[.35,.8,.63,1.46],[1.05,.79,.61,1.4],[1.82,.74,.66,.97]];
    loft(k,cabin.map(([z,a,t,h])=>[[-a,.9,z],[-t,h,z],[t,h,z],[a,.9,z]]),g,PAT.carglass,true);
    loft(k,[[-.42,.62,1.36],[-.3,.63,1.41],[.35,.64,1.48],[1.05,.62,1.42],[1.16,.61,1.37]].map(([z,t,h])=>[[-t-.03,h-.06,z],[-t*.9,h,z],[0,h+.02,z],[t*.9,h,z],[t+.03,h-.06,z]]),w,PAT.carpaint);
    for(const s of [-1,1]){k.beam([s*.79,.9,-1.08],[s*.64,1.4,-.35],.06,w,PAT.carpaint);k.beam([s*.81,.9,.32],[s*.64,1.44,.34],.07,'#1f2326');k.beam([s*.77,.92,1.74],[s*.63,1.4,1.08],.1,w,PAT.carpaint);k.box(s*.98,.92,-.72,.2,.13,.1,w,PAT.carpaint);k.box(s*.905,.62,.02,.03,.03,1.9,'#c9cccd');k.box(s*.6,.56,-2.2,.36,.12,.14,'#eef2f2',PAT.lamp);k.box(s*.6,.72,2.2,.4,.12,.12,'#a32b25');
      for(const z of [-1.42,1.4]){const disc=(r,o,c)=>k.face(Array.from({length:16},(_,i)=>[s*o,.33+Math.sin(i*.3927)*r,z+Math.cos(i*.3927)*r]),c,0,[s,0,0]);disc(.39,.916,'#181a1c');disc(.33,.926,tyre);disc(.22,.932,'#b4babc');disc(.07,.938,'#5d6365');for(let i=0;i<16;i++){const p=(t,x)=>[s*x,.33+Math.sin(t)*.33,z+Math.cos(t)*.33];k.face([p(i*.3927,.7),p(i*.3927+.3927,.7),p(i*.3927+.3927,.926),p(i*.3927,.926)],tyre,0,[0,Math.sin(i*.3927+.2),Math.cos(i*.3927+.2)]);}}}
    k.box(0,.36,-2.29,1,.14,.05,'#2b2f32');k.box(0,.48,-2.31,.5,.11,.02,'#f2f3f0');k.box(0,.56,2.27,.5,.11,.04,'#f2f3f0');});
// Parked cars keep their lamps off after dark; only moving traffic is lit.
const parked=g=>{const c=g.clone(),p=c.attributes.pat;for(let i=0;i<p.count;i++)if(Math.round(p.getX(i))===PAT.lamp)p.setX(i,0);return c;};
const LOD=Object.fromEntries(Object.entries(CARS).map(([k,g])=>[k,{near:lite?parked(FARCAR):parked(g),far:parked(FARCAR)}]));
// How far the detailed plants, the low planting and the furniture are drawn.
const [NEAR,SMALL,THINGS]=lite?[90,200,200]:[230,340,520];
// Instances grouped in square cells: off-screen cells are culled, distant ones use the light mesh.
class Scatter {
  constructor(cell=lite?110:140){this.whole=new THREE.Group();this.cell=cell;this.map=new Map();this.group=new THREE.Group();this.cells=[];}
  add(kind,x,y,z,angle=0,scale=1,tint=null,sy=scale,lean=null){const k=kind+'|'+Math.floor(x/this.cell)+'|'+Math.floor(z/this.cell);(this.map.get(k)||this.map.set(k,[]).get(k)).push([x,y,z,angle,scale,tint,sy,lean]);}
  build(){const m=new THREE.Matrix4(),q=new THREE.Quaternion(),up=new THREE.Vector3(0,1,0),c=new THREE.Color();
    const every=new Map();for(const [key,items] of this.map){const k=key.split('|')[0];if(TREES[k]||k==='bollard'||k==='bin')continue;
      if(!every.has(k))every.set(k,[]);every.get(k).push(...items);}
    for(const [key,items] of this.map){const [kind,i,j]=key.split('|'),t=TREES[kind]||LOD[kind],mk=g=>{const mesh=new THREE.InstancedMesh(g,g.userData.leaf?leafMaterial():kitMaterial,items.length);items.forEach(([x,y,z,a,s,tint,sy,lean],n)=>{q.setFromAxisAngle(up,a);if(lean)q.premultiply(new THREE.Quaternion().setFromUnitVectors(up,lean));mesh.setMatrixAt(n,m.compose(new THREE.Vector3(x,y,z),q,new THREE.Vector3(s,sy,s)));if(tint)mesh.setColorAt(n,c.set(tint));});mesh.castShadow=true;mesh.receiveShadow=!TREES[kind];this.group.add(mesh);return mesh;};
      const near=mk(t?t.near:PROPS[kind]),far=t?mk(t.far):null;this.cells.push({x:(+i+.5)*this.cell,z:(+j+.5)*this.cell,near,far,reach:LOD[kind]?130:NEAR,edge:LOD[kind]?THINGS:SMALL,small:!t||LOD[kind]||kind==='shrub'||kind==='hedge'});}
    // The overview draws each kind once, always with the light mesh.
    for(const [kind,items] of every){const mesh=new THREE.InstancedMesh(LOD[kind]?.far||PROPS[kind],kitMaterial,items.length);items.forEach(([x,y,z,a,s,tint,sy,lean],n)=>{q.setFromAxisAngle(up,a);if(lean)q.premultiply(new THREE.Quaternion().setFromUnitVectors(up,lean));mesh.setMatrixAt(n,m.compose(new THREE.Vector3(x,y,z),q,new THREE.Vector3(s,sy,s)));if(tint)mesh.setColorAt(n,c.set(tint));});mesh.castShadow=kind!=='shrub';this.whole.add(mesh);}
    this.map.clear();this.update(null);}
  update(p){this.whole.visible=!p;this.group.visible=!!p;if(p)for(const c of this.cells){const d=p?Math.hypot(p.x-c.x,p.z-c.z):1e9,n=d<c.reach;if(c.far){c.near.visible=n;c.far.visible=!n&&(c.small?d<c.edge:d<(lite?560:980));}else c.near.visible=d<THINGS;}}
}
export class Furniture {
  constructor(data,terrain,streets,doors,entrances,plan){this.entrances=entrances;
    this.plan=plan;this.paved=regions([...data.parking.filter(p=>p.kind==='surface').map(p=>p.points),...data.land.filter(l=>['parking','pitch','track'].includes(l.type)).map(l=>l.points)]);this.campus=regions(data.boundary);
    this.data=data;this.t=terrain;this.s=streets;this.scatter=new Scatter();this.solids=[];this.extra=new THREE.Group();
    this.placed=new Map();this.doors=doors;
    this.gate();this.streetLife();this.busStops();this.vegetation();this.signs();this.cars();
    this.clearPaths();
    // Where light falls after dark: under the path lamps and the street lamp heads.
    // Every entrance is lit after dark.
    this.lampAt=[...this.gateLamps,...[...doors.values()].filter(Boolean).map(d=>[d.x+d.nx*2.2,terrain.height(d.x+d.nx*2,d.z+d.nz*2)+3.1,d.z+d.nz*2.2,17])];for(const [k,items] of this.scatter.map){const kind=k.split('|')[0];if(kind==='lamp')for(const [x,y,z] of items)this.lampAt.push([x,y+3.6,z,13]);if(kind==='street')for(const [x,y,z,a] of items)this.lampAt.push([x+Math.sin(a)*2,y+7.6,z+Math.cos(a)*2,21]);}
    this.scatter.build();this.extra.add(this.scatter.group,this.scatter.whole);
  }
  free(x,z,r,gap=1){ // keeps props off roads, stairs, doors and each other
    if(!this.t.inFine(x,z,8)||inside(x,z,this.plaza)||this.s.carriage.hit(x,z,r)||this.s.stairs.hit(x,z,r+.4)||this.s.building(x,z,r+.6)||this.s.insideBuilding(x,z))return false;
    for(let i=-1;i<=1;i++)for(let j=-1;j<=1;j++)for(const q of this.placed.get((Math.floor(x/8)+i)*4096+Math.floor(z/8)+j)||[])if(Math.hypot(q[0]-x,q[1]-z)<r+q[2]+gap)return false;return true;}
  // Nothing may stand on the line people walk along.
  clearPaths(){
    const cells=new Map(),key=(x,z)=>Math.floor(x/4)*8192+Math.floor(z/4);
    for(const r of this.data.roads){if(r.bridge||!isWalk(r.type))continue;for(let i=1;i<r.points.length;i++){const a=r.points[i-1],b=r.points[i],l=Math.hypot(b[0]-a[0],b[1]-a[1]);for(let s=0;s<=l;s+=.8){const t=s/(l||1),p=[a[0]+(b[0]-a[0])*t,a[1]+(b[1]-a[1])*t],k=key(...p);(cells.get(k)||cells.set(k,[]).get(k)).push(p);}}}
    const on=(x,z,r)=>{for(let i=-1;i<=1;i++)for(let j=-1;j<=1;j++)for(const p of cells.get(key(x+i*4,z+j*4))||[])if(Math.hypot(p[0]-x,p[1]-z)<r)return true;return false;},reach={hedge:1.75,bench:1.5,stonebench:1.5,bikerack:1.8,sedan:2.2,suv:2.2,hatch:2.2,shelter:0};
    for(const [k,items] of this.scatter.map){const r=reach[k.split('|')[0]]??.8;if(r)this.scatter.map.set(k,items.filter(q=>!on(q[0],q[2],r)));}
    this.solids=this.solids.filter(q=>q[2]>.99&&q[2]<1.05||!on(q[0],q[1],q[2]+.55));
  }
  put(x,z,r,solid=r){const k=Math.floor(x/8)*4096+Math.floor(z/8);(this.placed.get(k)||this.placed.set(k,[]).get(k)).push([x,z,r]);if(solid)this.solids.push([x,z,solid]);}
  along(r,step,visit){let carry=step*.5;for(let i=1;i<r.points.length;i++){const a=r.points[i-1],b=r.points[i],l=Math.hypot(b[0]-a[0],b[1]-a[1]);while(carry<l){visit(a[0]+(b[0]-a[0])*carry/l,a[1]+(b[1]-a[1])*carry/l,(b[0]-a[0])/l,(b[1]-a[1])/l);carry+=step;}carry-=l;}}
  inCampus(x,z){return this.campus.at(x,z)>=0;}
  streetLife(){
    for(const [k,r] of [['info',1.7],['bicycle_rental',4],['toll_booth',2],['lift_gate',1.2],['bollard',1.5]])for(const [x,z] of this.data.features[k]||[])this.put(x,z,r,0);
    for(const d of [...this.doors.values(),...this.entrances])if(d)this.put(d.x+d.nx*3,d.z+d.nz*3,2.6,0);
    const S=this.scatter,h=(x,z)=>this.t.height(x,z);let n=0;
    // Mapped furniture comes first; the estimated pieces below keep clear of it.
    for(const [kind,list] of [['street',this.data.features.street_lamp],['bench',this.data.features.bench],['bin',this.data.features.waste]])for(const [x,z] of list||[])if(this.free(x,z,.25,0)){const l=this.s.carriage.at(x,z)[0],a=l?Math.atan2(l.b[0]-l.a[0],l.b[1]-l.a[1])+Math.PI/2:0;S.add(kind,x,h(x,z)+.04,z,a);this.put(x,z,.5,.25);}
    for(const r of this.s.roads){if(r.bridge||r.area||r.type==='steps'||r.footway==='crossing')continue;
      if(!isWalk(r.type)){if(r.half<2.9||r.service==='parking_aisle')continue;let side=1;this.along(r,34,(x,z,ux,uz)=>{side=-side;const o=(r.half+.75)*side,px=x-uz*o,pz=z+ux*o;if(!this.free(px,pz,.25))return;S.add('street',px,h(px,pz),pz,Math.atan2(uz*side,-ux*side));this.put(px,pz,.3,.18);});continue;}
      if(r.type==='path')continue;let side=1;
      this.along(r,r.footway==='sidewalk'?46:26,(x,z,ux,uz)=>{side=-side;const o=(r.half+.45)*side,px=x-uz*o,pz=z+ux*o;if(!this.inCampus(px,pz)||!this.free(px,pz,.25)||this.s.walks.hit(px,pz,-.2))return;S.add('lamp',px,h(px,pz)+.05,pz,Math.atan2(-uz,ux));this.put(px,pz,.4,.2);});
      this.along(r,r.type==='pedestrian'?18:r.footway==='sidewalk'?70:32,(x,z,ux,uz)=>{for(const d of [1,-1]){const o=(r.half+.85)*d,px=x-uz*o,pz=z+ux*o;if(!this.inCampus(px,pz)||!this.free(px,pz,.8,1.2)||this.s.walks.hit(px,pz,-.1))continue;const kind=n%3===2?'stonebench':'bench';S.add(kind,px,h(px,pz)+.06,pz,Math.atan2(uz*d,-ux*d));this.put(px,pz,1,.62);n++;if(n%4===0){const bx=px+ux*1.7,bz=pz+uz*1.7;if(this.free(bx,bz,.3,.1)){S.add('bin',bx,h(bx,bz)+.03,bz,Math.atan2(uz*d,-ux*d));this.put(bx,bz,.5,.4);}}if(r.type!=='pedestrian')break;}});
    }
    this.benches=n;
    for(const l of this.s.roads)if(l.footway==='crossing')for(const p of [l.points[0],l.points.at(-1)])for(const o of [-1.5,1.5]){const q=l.points[0]===p?l.points[1]:l.points.at(-2),m=Math.hypot(q[0]-p[0],q[1]-p[1])||1,x=p[0]-(q[1]-p[1])/m*o,z=p[1]+(q[0]-p[0])/m*o;if(this.inCampus(x,z)&&this.free(x,z,.1,.2)){S.add('bollard',x,h(x,z)+.08,z);this.put(x,z,.12,.1);}}
    for(const [x,z] of this.data.features.bicycle_parking)if(this.free(x,z,1,.2)&&!this.s.roads.some(r=>!r.area&&r.points.some((p,i)=>i&&segment(x,z,r.points[i-1],p)<1.6))){S.add('bikerack',x,h(x,z)+.05,z);this.put(x,z,1.6,1.1);}
    let q=0;for(const [b,d] of this.doors)if(d&&b.area>900&&q++%2===0){const x=d.x+d.nx*2.6-d.nz*6.5,z=d.z+d.nz*2.6+d.nx*6.5;if(this.free(x,z,1.2,.2)){S.add('bikerack',x,h(x,z)+.03,z,Math.atan2(d.nx,d.nz));this.put(x,z,1.7,1.1);}}
  }
  busStops(){
    for(const [x,z,name] of this.data.features.bus_stop){let best=null;for(const r of this.s.roads){if(isWalk(r.type))continue;for(let i=1;i<r.points.length;i++){const a=r.points[i-1],b=r.points[i],dx=b[0]-a[0],dz=b[1]-a[1],t=Math.max(0,Math.min(1,((x-a[0])*dx+(z-a[1])*dz)/(dx*dx+dz*dz||1))),px=a[0]+dx*t,pz=a[1]+dz*t,d=Math.hypot(x-px,z-pz);if(!best||d<best.d)best={d,px,pz,ux:dx/Math.hypot(dx,dz),uz:dz/Math.hypot(dx,dz),r};}}
      if(!best||best.d>25||best.r.half<2.6)continue;const s=((x-best.px)*-best.uz+(z-best.pz)*best.ux)>=0?1:-1,o=(best.r.half+2.1)*s,px=best.px-best.uz*o,pz=best.pz+best.ux*o;if(!this.free(px,pz,.9,.4))continue;
      this.scatter.add('shelter',px,this.t.height(px,pz)+.1,pz,Math.atan2(best.uz*s,-best.ux*s));this.put(px,pz,3,0);for(const k of [-1.6,-.8,0,.8,1.6])this.solids.push([px+best.ux*k-best.uz*s*.55,pz+best.uz*k+best.ux*s*.55,.28]);}
  }
  gate(){
    const g=buildGate(this.data,this.t,(kind,x,z,s)=>this.scatter.add(kind,x,this.t.height(x,z),z,1.2,s));
    this.extra.add(g.group);this.solids.push(...g.solids);this.gateAt=g.at;this.gateLamps=g.lamps;this.plaza=g.plaza;
  }
  vegetation(){
    const S=this.scatter,h=(x,z)=>this.t.height(x,z),rnd=random(77),pick=a=>a[Math.floor(rnd()*a.length)],tints=['#ffffff','#eef3da','#dfe8cf','#fff6d8','#e6efe0'],P=this.planted={broad:[],conifer:[],shrub:[]};let count=0;
    const plant=(kind,x,z,s,lone,seed=count*31,r=.34)=>{S.add(kind,x,h(x,z),z,rnd()*6.28,s,pick(tints),s*(.88+rnd()*.28));this.put(x,z,r+.5,r);P[kind==='pine'?'conifer':'broad'].push([x,z,s*.95,seed,lone]);count++;};
    const pitches=this.data.land.filter(l=>['pitch','water','parking','track'].includes(l.type)).map(l=>({p:l.points,b:this.t.bounds(l.points,0)})),areas=this.s.roads.filter(r=>r.area).map(r=>({p:r.points,b:this.t.bounds(r.points,0)}));
    const within=(list,x,z)=>list.some(l=>x>=l.b[0]&&x<=l.b[2]&&z>=l.b[1]&&z<=l.b[3]&&inside(x,z,l.p)),gate=this.gateAt;
    const clear=(x,z,gap)=>this.free(x,z,.5,gap)&&!this.s.walks.hit(x,z,.6)&&!this.s.building(x,z,2.6)&&!this.s.crossings.hit(x,z,2)&&!within(pitches,x,z)&&!within(areas,x,z)&&!(gate&&Math.hypot(x-gate.x,z-gate.z)<22);
    // roadside places and the vegetation raster come from the shared planting plan
    for(const [x,z,s,seed,lone] of this.plan.broad)if(lone&&clear(x,z,2.4))plant(pick(['zelkova','ginkgo']),x,z,s,true,seed);
    for(const r of this.s.roads){if(r.bridge||r.area||r.type==='steps'||r.type==='path'||r.footway==='crossing')continue;const car=!isWalk(r.type);if(car&&(r.half<2.9||r.service==='parking_aisle'))continue;const kind=car?(r.half>4?'ginkgo':'zelkova'):null;
      this.along(r,car?11:15,(x,z,ux,uz)=>{for(const d of [-1,1]){if(!car&&rnd()<.35)continue;const o=(r.half+(car?1.25:1.5+rnd()))*d,px=x-uz*o,pz=z+ux*o;if(!this.inCampus(px,pz)||!this.free(px,pz,.5,car?4:3.2)||this.s.walks.hit(px,pz,car?-.55:.3)||this.s.building(px,pz,3)||this.s.crossings.hit(px,pz,2)||within(pitches,px,pz))continue;plant(kind||pick(['zelkova','pine','zelkova','ginkgo']),px,pz,.8+rnd()*.35,true);}});}
    for(const [x,z,s,seed,lone] of this.plan.broad)if(!lone&&clear(x,z,2.2))plant(pick(['zelkova','zelkova','ginkgo']),x,z,s,false,seed);
    for(const [x,z,s,seed] of this.plan.conifer)if(clear(x,z,2.2))plant('pine',x,z,s,false,seed);
    for(const [x,z,s,seed] of this.plan.shrub)if(clear(x,z,.4)){S.add('shrub',x,h(x,z),z,rnd()*6.28,s,pick(tints));P.shrub.push([x,z,s,seed]);}
    for(const b of this.data.buildings){if(!b.area)continue;const q=b.ring,s=ringSign(q),d=this.doors.get(b);for(let i=0;i<q.length;i++){const a=q[i],c=q[(i+1)%q.length],l=Math.hypot(c[0]-a[0],c[1]-a[1]);if(l<7||rnd()<.25)continue;const nx=s*(c[1]-a[1])/l,nz=-s*(c[0]-a[0])/l;for(let u=1.5;u<l-1;u+=1.25){const x=a[0]+(c[0]-a[0])*u/l+nx*1.9,z=a[1]+(c[1]-a[1])*u/l+nz*1.9;if(d&&Math.hypot(x-d.x,z-d.z)<7||this.entrances.some(e=>e.b===b&&Math.hypot(x-e.x,z-e.z)<3.2))continue;if(this.s.insideBuilding(x,z)||this.s.carriage.hit(x,z,.8)||this.s.walks.hit(x,z,.6)||this.s.stairs.hit(x,z,.8))continue;S.add('shrub',x,h(x,z)-.05,z,rnd()*6.28,.85+rnd()*.4,pick(tints));}}}
    // The wooded slope between the gate plaza and the museum.
    for(let i=0;i<260;i++){const x=-516+rnd()*62,z=-968+rnd()*98;if(clear(x,z,1.7))plant(pick(['zelkova','pine','zelkova']),x,z,1.05+rnd()*.5,false);}
    this.fill(plant,clear,rnd,pick,tints);this.trees=count;
  }
  // Unbuilt campus ground is planted: clipped hedges along the ways, shrubs and
  // trees on the banks between them. Positions are estimated.
  fill(plant,clear,rnd,pick,tints){
    const S=this.scatter,h=(x,z)=>this.t.height(x,z),s=this.s,doors=[...this.doors.values()].filter(Boolean),pitches=this.data.land.filter(l=>['pitch','water','parking','track','grass'].includes(l.type)).map(l=>({p:l.points,b:this.t.bounds(l.points,1)})),kept=(x,z)=>pitches.some(l=>x>l.b[0]&&x<l.b[2]&&z>l.b[1]&&z<l.b[3]&&inside(x,z,l.p));
    for(const r of s.roads){if(r.bridge||r.area||r.type==='steps'||r.type==='path'||r.footway==='crossing')continue;let d=0,on=[false,false];
      this.along(r,1.25,(x,z,ux,uz)=>{if(d++%16===0)on=[rnd()<.5,rnd()<.5];for(const e of [0,1]){if(!on[e]||d%16>13)continue;const o=(r.half+.85)*(e?1:-1),px=x-uz*o,pz=z+ux*o;
        if(!this.inCampus(px,pz)||!this.t.green(px,pz)||s.walks.hit(px,pz,.45)||s.carriage.hit(px,pz,.5)||s.stairs.hit(px,pz,1.2)||s.crossings.hit(px,pz,2.4)||s.building(px,pz,1.2)||kept(px,pz)||!this.free(px,pz,.35)||doors.some(q=>Math.hypot(q.x-px,q.z-pz)<5))continue;
        S.add('hedge',px,h(px,pz)-.04,pz,Math.atan2(-uz,ux),1,pick(tints),.9+rnd()*.15);this.put(px,pz,.3,.42);}});}
    const [x0,z0,x1,z1]=this.data.boundary.map(b=>this.t.bounds(b,0)).reduce((a,b)=>[Math.min(a[0],b[0]),Math.min(a[1],b[1]),Math.max(a[2],b[2]),Math.max(a[3],b[3])]);
    for(let gx=x0;gx<x1;gx+=2.6)for(let gz=z0;gz<z1;gz+=2.6){const x=gx+rnd()*2.4,z=gz+rnd()*2.4;if(!this.t.inFine(x,z,12)||!this.t.green(x,z)||!this.inCampus(x,z)||kept(x,z))continue;
      const slope=Math.hypot(h(x+3,z)-h(x-3,z),h(x,z+3)-h(x,z-3))/6,q=rnd();if(q<.035+slope*.22&&clear(x,z,3)){plant(pick(['zelkova','pine','pine','zelkova','ginkgo']),x,z,.6+rnd()*.5,false);continue;}
      if(q<.1+Math.min(.45,slope*1.5)&&!s.walks.hit(x,z,.7)&&!s.carriage.hit(x,z,.8)&&!s.stairs.hit(x,z,.9)&&!s.building(x,z,1)&&this.free(x,z,.3))S.add('shrub',x,h(x,z)-.04,z,rnd()*6.28,.7+rnd()*.9,pick(tints));}
    const m=this.tufts=new THREE.InstancedMesh(TUFT,kitMaterial,5200);m.frustumCulled=false;m.receiveShadow=true;m.visible=false;this.extra.add(m);
  }
  // Grass blades are only kept in a small disc that follows the walker.
  lawn(p){
    const m=this.tufts;m.visible=!!p;if(!p)return;const M=new THREE.Matrix4(),q=new THREE.Quaternion(),up=new THREE.Vector3(0,1,0),v=new THREE.Vector3(),c=new THREE.Vector3(),s=this.s,G=.42;let n=0;
    for(let i=-38;i<=38;i++)for(let j=-38;j<=38;j++){const r=i*i+j*j;if(r>1444||n>=m.instanceMatrix.count)continue;const a=Math.round(p.x/G)+i,b=Math.round(p.z/G)+j,k=Math.imul(a*73856093^b*19349663,1540483477)>>>0,x=a*G+(k%97)/97*G,z=b*G+(k%89)/89*G;if(!this.t.green(x,z)||this.paved.at(x,z)>=0||s.insideBuilding(x,z)||s.walks.hit(x,z,.15)||s.carriage.hit(x,z,.25)||s.stairs.hit(x,z,.2))continue;const patch=Math.sin(x*1.8+z*.6)*Math.cos(z*1.35);
      const e=(.86+(k%31)/48+patch*.36)*Math.min(1,(1444-r)/500);m.setMatrixAt(n++,M.compose(v.set(x,this.t.height(x,z)-.01,z),q.setFromAxisAngle(up,k%628/100),c.set(e,e,e)));}
    m.count=n;m.instanceMatrix.needsUpdate=true;
  }
  signs(){
    const list=[...this.doors].filter(([b,d])=>d&&(b.number||b.name)),cw=256,ch=72,cols=8,rows=Math.ceil(list.length/cols),cv=document.createElement('canvas'),W=cw*cols,H=ch*rows,q=lite?.5:1;cv.width=W*q;cv.height=H*q;const x=cv.getContext('2d');x.scale(q,q);
    const pos=[],uv=[],idx=[],nor=[],k=new Kit();const quad=(c,ux,uz,nx,nz,w,h,u0,v0,u1,v1)=>{const s=pos.length/3;for(const [a,b] of [[-1,-1],[1,-1],[1,1],[-1,1]]){pos.push(c[0]+ux*a*w/2,c[1]+b*h/2,c[2]+uz*a*w/2);nor.push(nx,0,nz);uv.push(a<0?u0:u1,b<0?1-v1:1-v0);}idx.push(s,s+1,s+2,s,s+2,s+3);};
    const english={'62':'Central Library','62-1':'Kwanjeong Library','63':'Student Center','301':'Engineering I','302':'Engineering II'};
    list.forEach(([b,d],i)=>{const cx=(i%cols)*cw,cy=Math.floor(i/cols)*ch;x.fillStyle='#234764';x.fillRect(cx,cy,cw,ch);x.fillStyle='#357456';x.fillRect(cx,cy,b.number?70:0,ch);x.fillStyle='#fff';x.textBaseline='middle';x.font='700 '+(b.number?.length>4?22:30)+'px system-ui, sans-serif';x.textAlign='center';if(b.number)x.fillText(b.number,cx+35,cy+ch/2+1,64);x.textAlign='left';x.font='600 21px system-ui, sans-serif';const name=b.name.replace(/^관악 \S+동/,'').replace(/[\[\]]/g,'')||b.name;const en=english[b.number];
      x.fillText(name,cx+(b.number?80:12),cy+(en?25:37),cw-(b.number?90:24));
      if(en){x.font='500 15px system-ui, sans-serif';x.fillStyle='#d9e8ec';x.fillText(en,cx+80,cy+51,158);}
      let spot=null;for(const o of [5.4,-5.4,7.5,-7.5,3.8,-3.8]){const px=d.x+d.nx*3.4-d.nz*o,pz=d.z+d.nz*3.4+d.nx*o;if(this.free(px,pz,.3,.1)&&!this.s.walks.hit(px,pz,0)){spot=[px,pz];break;}}
      if(spot){const g=this.t.height(...spot),ux=d.nz,uz=-d.nx;this.put(spot[0],spot[1],1,.3);for(const o of [-.85,.85])k.box(spot[0]+ux*o,g-.2,spot[1]+uz*o,.07,1.7,.07,dark);k.obox(spot[0],g+.72,spot[1],ux,uz,1.95,.62,.07,'#24496f');for(const f of [1,-1])quad([spot[0]+d.nx*.045*f,g+1.03,spot[1]+d.nz*.045*f],ux*f,uz*f,d.nx*f,d.nz*f,1.9,.55,cx/W,cy/H,(cx+cw)/W,(cy+ch)/H);}
    });
    const t=releaseImage(new THREE.CanvasTexture(cv));t.colorSpace=THREE.SRGBColorSpace;t.anisotropy=8;const g=new THREE.BufferGeometry();g.setAttribute('position',new THREE.Float32BufferAttribute(pos,3));g.setAttribute('normal',new THREE.Float32BufferAttribute(nor,3));g.setAttribute('uv',new THREE.Float32BufferAttribute(uv,2));g.setIndex(idx);
    this.extra.add(new THREE.Mesh(g,new THREE.MeshStandardMaterial({map:t,alphaTest:.35,roughness:.7,emissiveMap:t,emissive:'#ffffff',emissiveIntensity:.12})),k.mesh());
  }
  cars(){
    const S=this.scatter,rnd=random(31),paint=['#eceeed','#e4e6e5','#cfd3d4','#8f979b','#5d6468','#2f3437','#1f2326','#24292d','#b8bec1','#3f526c'];let n=0;
    const add=(x,z,a)=>{const H=(p,q)=>this.t.height(p,q),lean=new THREE.Vector3((H(x-1.2,z)-H(x+1.2,z))/2.4,1,(H(x,z-1.2)-H(x,z+1.2))/2.4).normalize();S.add(CAR_KINDS[Math.floor(rnd()*CAR_KINDS.length)],x,this.t.height(x,z)+.05,z,a,1,paint[Math.floor(rnd()*paint.length)],1,lean);const fx=Math.sin(a),fz=Math.cos(a);for(const o of [-1.4,0,1.4])this.solids.push([x+fx*o,z+fz*o,.95]);n++;};
    // A bay that a road's kerb runs through stays empty.
    const kerb=(x,z,a)=>{const f=[Math.sin(a),Math.cos(a)],w=[];for(const l of [-2.2,0,2.2])for(const o of [-.85,.85])w.push(!!this.s.carriage.hit(x+f[0]*l+f[1]*o,z+f[1]*l-f[0]*o,.15));return w.some(Boolean)&&!w.every(Boolean);};
    for(const p of this.data.parking)for(const b of p.bays||[])if(!kerb(...b))add(...b);
    for(const r of this.s.roads){if(isWalk(r.type)||r.bridge||r.lanes||r.oneway||r.half<2.9||!['service','residential'].includes(r.type)||r.service)continue;this.along(r,6.2,(x,z,ux,uz)=>{if(rnd()<.62)return;const o=r.half-1.15,px=x-uz*o,pz=z+ux*o;if(!this.inCampus(px,pz)||this.s.carriage.hit(px,pz,1.4,r)||this.s.crossings.hit(px,pz,4)||this.s.insideBuilding(px,pz)||this.s.stairs.hit(px,pz,2)||this.s.walks.hit(px,pz,.6)||[...this.doors.values()].some(d=>d&&Math.hypot(d.x-px,d.z-pz)<6))return;add(px,pz,Math.atan2(ux,uz));});}
    this.carCount=n;
  }
}

function segment(x,z,a,b){const dx=b[0]-a[0],dz=b[1]-a[1],t=Math.max(0,Math.min(1,((x-a[0])*dx+(z-a[1])*dz)/(dx*dx+dz*dz||1)));return Math.hypot(x-a[0]-dx*t,z-a[1]-dz*t);}
