import * as THREE from 'three';
import {Kit,PAT,inside,openRing,ringDistance,ringSign,segmentDistance,random} from './mesh-kit.js?v=20261228-a';
import {roadWidth,isWalk,underground} from './ground.js?v=20261228-a';
import {regions,Approaches} from './native.js?v=20261228-a';

const C={asphalt:'#77756f',lane:'#7f7d77',paving:'#b9b4a8',plaza:'#c2b8a6',red:'#a4705c',dirt:'#a08e6e',kerb:'#cfccc4',step:'#bdb8ac',white:'#eceae2',yellow:'#e0a92e',rail:'#4b5355',tactile:'#dcae3c',deck:'#a8a59d',blue:'#2b5d9b',granite:'#dfddd6'};
const TILE=200;
// Stadium oval (two straights, two half circles) or rectangle fitted to a ring: the direction of
// least width gives the radius (half the width), the extent across it the straights.
function oval(q){let b=null;for(let d=0;d<180;d+=.5){const a=d*Math.PI/180,e=[Math.cos(a),Math.sin(a)],n=[-e[1],e[0]];let u0=1e9,u1=-1e9,v0=1e9,v1=-1e9;for(const p of q){const u=p[0]*e[0]+p[1]*e[1],v=p[0]*n[0]+p[1]*n[1];u0=Math.min(u0,u);u1=Math.max(u1,u);v0=Math.min(v0,v);v1=Math.max(v1,v);}if(!b||v1-v0<b.w)b={w:v1-v0,len:u1-u0,e,n,u:(u0+u1)/2,v:(v0+v1)/2};}
  const {e,n}=b,c=[e[0]*b.u+n[0]*b.v,e[1]*b.u+n[1]*b.v],r=b.w/2,a=Math.max(0,b.len/2-r),s=Math.max(2,Math.round(a)),m=Math.max(8,Math.round(Math.PI*(r+5)/.8)),at=(u,v)=>[c[0]+e[0]*u+n[0]*v,c[1]+e[1]*u+n[1]*v];
  return {c,e,n,r,a,w:b.w,len:b.len,at,loop:R=>{const o=[];for(let i=0;i<s;i++)o.push(at(-a+2*a*i/s,-R));for(let i=0;i<m;i++){const t=-Math.PI/2+Math.PI*i/m;o.push(at(a+Math.cos(t)*R,Math.sin(t)*R));}for(let i=0;i<s;i++)o.push(at(a-2*a*i/s,R));for(let i=0;i<m;i++){const t=Math.PI/2+Math.PI*i/m;o.push(at(-a+Math.cos(t)*R,Math.sin(t)*R));}o.push(o[0]);return o;}};}
// Spatial index of line pieces, for "am I inside a carriageway here?" queries.
class LineIndex {
  constructor(size=24){this.size=size;this.map=new Map();}
  add(a,b,half,road){const s=this.size,x0=Math.floor((Math.min(a[0],b[0])-half)/s),x1=Math.floor((Math.max(a[0],b[0])+half)/s),z0=Math.floor((Math.min(a[1],b[1])-half)/s),z1=Math.floor((Math.max(a[1],b[1])+half)/s),item={a,b,half,road};
    for(let i=x0;i<=x1;i++)for(let j=z0;j<=z1;j++){const k=i*4096+j;(this.map.get(k)||this.map.set(k,[]).get(k)).push(item);}}
  at(x,z){return this.map.get(Math.floor(x/this.size)*4096+Math.floor(z/this.size))||[];}
  hit(x,z,grow=0,skip=null,interior=false){for(const l of this.at(x,z)){if(l.road===skip)continue;const dx=l.b[0]-l.a[0],dz=l.b[1]-l.a[1],q=dx*dx+dz*dz||1,t=((x-l.a[0])*dx+(z-l.a[1])*dz)/q;if(interior&&(t<.02||t>.98)&&(l.end0||l.end1||true)&&(t<0||t>1))continue;const u=Math.max(0,Math.min(1,t));if(Math.hypot(x-l.a[0]-dx*u,z-l.a[1]-dz*u)<l.half+grow)return l;}return null;}
}
export class Streets {
  constructor(data,terrain,router){
    this.router=router;this.data=data;this.terrain=terrain;this.kits=new Map();this.carriage=new LineIndex();this.walks=new LineIndex();this.crossings=new LineIndex();this.decks=[];this.stairs=new LineIndex();this.solids=[];
    this.points=new LineIndex(30);
    for(const b of data.buildings){const q=openRing(b.footprint);b.ring=q;for(let i=0;i<q.length;i++)this.points.add(q[i],q[(i+1)%q.length],3,b);}
    this.footprints=regions(data.buildings.map(b=>b.ring));
    this.roads=data.roads.filter(r=>r.points.some(p=>terrain.inFine(p[0],p[1],30)));
    this.areas=this.roads.filter(r=>r.area).map(r=>r.points);
    for(const r of this.roads){const w=roadWidth(r)/2,ix=isWalk(r.type)?(r.type==='steps'?this.stairs:r.footway==='crossing'?this.crossings:this.walks):this.carriage;r.half=w;if(r.bridge)continue;for(let i=1;i<r.points.length;i++)ix.add(r.points[i-1],r.points[i],w,r);}
    this.approaches=new Approaches(Float64Array.from(this.roads.flatMap((r,i)=>r.bridge||r.type==='path'?[]:[r.half,i,r.points.length,...r.points.flat()])));
  }
  kit(x,z){const k=Math.floor(x/TILE)+'_'+Math.floor(z/TILE);if(!this.kits.has(k))this.kits.set(k,new Kit());return this.kits.get(k);}
  building(x,z,grow=0){let last;for(const l of this.points.at(x,z)){const b=l.road;if(b===last)continue;last=b;if(inside(x,z,b.ring)||(grow&&ringDistance(x,z,b.ring)<grow))return b;}return null;}
  // Any point deeper than one index cell inside a footprint is caught here.
  insideBuilding(x,z){const i=this.footprints.at(x,z);return i<0?null:this.data.buildings[i];}
  h(x,z){return this.terrain.height(x,z);}
  sides(points,half){ // mitred left/right outlines so bends have no gaps
    const L=[],R=[];for(let i=0;i<points.length;i++){const p=points[i],a=points[Math.max(0,i-1)],b=points[Math.min(points.length-1,i+1)];let n=[0,0],k=1;const u=(q,r)=>{const dx=r[0]-q[0],dz=r[1]-q[1],l=Math.hypot(dx,dz)||1;return [-dz/l,dx/l];};
      if(i===0)n=u(p,b);else if(i===points.length-1)n=u(a,p);else{const s=u(a,p),t=u(p,b);n=[s[0]+t[0],s[1]+t[1]];const l=Math.hypot(...n)||1;n=[n[0]/l,n[1]/l];k=Math.min(1.7,1/Math.max(.5,n[0]*s[0]+n[1]*s[1]));}
      L.push([p[0]+n[0]*half*k,p[1]+n[1]*half*k]);R.push([p[0]-n[0]*half*k,p[1]-n[1]*half*k]);}
    return [L,R];
  }
  resample(points,step){const out=[points[0]];for(let i=1;i<points.length;i++){const a=points[i-1],b=points[i],l=Math.hypot(b[0]-a[0],b[1]-a[1]),n=Math.max(1,Math.round(l/step));for(let j=1;j<=n;j++)out.push([a[0]+(b[0]-a[0])*j/n,a[1]+(b[1]-a[1])*j/n]);}return out;}
  ribbon(points,half,lift,color,pat){const [L,R]=this.sides(points,half);for(let i=1;i<points.length;i++)this.quad(this.kit(...points[i]),L[i-1],L[i],R[i],R[i-1],lift,color,pat);}
  // Two triangles: at tight bends a mitred quad may fold, and a folded quad cannot be clipped.
  quad(kit,a,b,c,d,lift,color,pat){this.terrain.drape(kit,[a,b,c],lift,color,pat);this.terrain.drape(kit,[a,c,d],lift,color,pat);}
  disc(x,z,r,lift,color,pat){this.terrain.drape(this.kit(x,z),Array.from({length:10},(_,i)=>[x+Math.cos(i*.6283)*r,z+Math.sin(i*.6283)*r]),lift,color,pat);}
  rail(a,b,ya,yb,kit,color=C.rail,height=1.05,bars=2){const l=Math.hypot(b[0]-a[0],b[1]-a[1]),n=Math.max(1,Math.round(l/2));for(let i=0;i<=n;i++){const t=i/n,x=a[0]+(b[0]-a[0])*t,z=a[1]+(b[1]-a[1])*t,y=ya+(yb-ya)*t;kit.beam([x,y-.1,z],[x,y+height,z],.05,color);}for(let q=0;q<bars;q++){const h=height-q*.45;kit.beam([a[0],ya+h,a[1]],[b[0],yb+h,b[1]],.05,color);}}
  build(){
    for(const r of this.roads){if(underground(r))continue;if(r.bridge){this.bridge(r);continue;}if(r.area){this.terrain.drapePolygon(this.kit(...r.points[0]),r.points,.07,r.id==='1154919683'?C.granite:C.plaza,r.id==='1154919683'?PAT.panel:PAT.paving);continue;}
      if(!isWalk(r.type))this.carriageway(r);else if(r.type==='steps')this.steps(r);else if(r.footway==='crossing')this.zebra(r);else this.footway(r);}
    const near=(p,ix)=>ix.hit(p[0],p[1],1.5);
    for(const p of this.data.features.crossing){if(near(p,this.crossings))continue;const l=this.carriage.hit(p[0],p[1],1);if(!l)continue;const dx=l.b[0]-l.a[0],dz=l.b[1]-l.a[1],m=Math.hypot(dx,dz)||1,nx=-dz/m,nz=dx/m,w=l.half+.5;this.zebra({points:[[p[0]-nx*w,p[1]-nz*w],[p[0]+nx*w,p[1]+nz*w]]});this.crossings.add([p[0]-nx*w,p[1]-nz*w],[p[0]+nx*w,p[1]+nz*w],1.6,{});}
    for(const l of this.data.land)if(l.type==='parking')this.terrain.drapePolygon(this.kit(...l.points[0]),l.points,.03,C.lane,PAT.asphalt);
    for(const p of this.data.parking)if(p.kind==='surface')this.parking(p);
    for(const l of this.data.land)if(l.type==='track'&&l.holes?.length)this.track(l);
    for(const l of this.data.land){if(l.type==='pitch')this.pitch(l);if(l.type==='water')this.pond(l);}
    for(const w of this.data.waterways||[])if(!w.tunnel)this.creek(w);
    for(const w of this.data.walls||[])this.wall(w);
  }
  carriageway(r){
    this.ribbon(r.points,r.half,.04,C.asphalt,PAT.asphalt);for(const p of [r.points[0],r.points.at(-1)])this.disc(p[0],p[1],r.half*.98,.04,C.asphalt,PAT.asphalt);
    const pts=this.resample(r.points,2),[L,R]=this.sides(pts,r.half),[Lo,Ro]=this.sides(pts,r.half+.2),wide=r.half>=2.9&&r.service!=='parking_aisle';
    const [Li,Ri]=this.sides(pts,r.half-.35),[Lj,Rj]=this.sides(pts,r.half-.5);
    const strip=(p,q,i,lift,color,pat=0)=>this.terrain.drape(this.kit(...pts[i]),[p[i-1],p[i],q[i],q[i-1]],lift,color,pat);
    const lines=[];if(wide){const lanes=r.lanes||(r.oneway?1:2);if(!r.oneway&&lanes>=2){lines.push([.1,.24,'yellow',0],[-.24,-.1,'yellow',0]);}const each=r.half*2/lanes;for(let k=1;k<lanes;k++){const o=-r.half+each*k;if(!r.oneway&&Math.abs(o)<.5)continue;lines.push([o-.07,o+.07,'white',1]);}}
    const rails=lines.map(([a,b,c,dash])=>[this.sides(pts,a)[0],this.sides(pts,b)[0],c,dash]);
    for(let i=1;i<pts.length;i++){const m=[(pts[i-1][0]+pts[i][0])/2,(pts[i-1][1]+pts[i][1])/2],cross=this.crossings.hit(m[0],m[1],1.8),junction=this.carriage.hit(m[0],m[1],-.6,r,true);
      if(!cross&&!junction)for(const [a,b,c,dash] of rails)if(!dash||i%4<2)strip(a,b,i,.055,C[c],PAT.paint);
      for(const [e,o,j,q] of [[L,Lo,Li,Lj],[R,Ro,Ri,Rj]]){const x=(o[i-1][0]+o[i][0])/2,z=(o[i-1][1]+o[i][1])/2;if(this.carriage.hit(x,z,.05,r)||this.insideBuilding(x,z))continue;const drop=this.crossings.hit(x,z,.3)||this.stairs.hit(x,z,0);
        this.kerb(e[i-1],e[i],o[i],o[i-1],drop?.05:.17);if(wide&&!cross)strip(j,q,i,.055,C.yellow,PAT.paint);}}
  }
  kerb(a,b,c,d,up){if(![a,b,c,d].every(p=>this.terrain.inFine(p[0],p[1],1)))return;const k=this.kit(a[0],a[1]),y=p=>this.h(p[0],p[1]),v=(p,o)=>[p[0],y(p)+o,p[1]];const n=[a[0]-d[0],0,a[1]-d[1]];k.face([v(a,up),v(b,up),v(c,up),v(d,up)],C.kerb,PAT.stone,[0,1,0]);k.face([v(a,-.1),v(b,-.1),v(b,up),v(a,up)],C.kerb,PAT.stone,n);k.face([v(d,-.1),v(c,-.1),v(c,up),v(d,up)],C.kerb,PAT.stone,[-n[0],0,-n[2]]);}
  footway(r){
    const dirt=r.type==='path'||/dirt|earth|ground|unpaved/.test(r.surface||''),asphalt=r.surface==='asphalt',lift=dirt?.05:.13,pts=this.resample(r.points,1.5),[L,R]=this.sides(pts,r.half),[Lo,Ro]=this.sides(pts,r.half+.14);
    const color=dirt?C.dirt:asphalt?C.lane:r.footway==='sidewalk'?(hashId(r.id)%3?C.red:C.paving):r.type==='pedestrian'?C.plaza:C.paving,pat=dirt?PAT.grass:asphalt?PAT.asphalt:color===C.red?PAT.brickpave:PAT.paving;
    for(let i=1;i<pts.length;i++){const m=[(pts[i-1][0]+pts[i][0])/2,(pts[i-1][1]+pts[i][1])/2];if(this.carriage.hit(m[0],m[1],-.1)||this.stairs.hit(m[0],m[1],-1.2)||this.areas.some(q=>inside(...m,q)))continue;
      this.quad(this.kit(...m),L[i-1],L[i],R[i],R[i-1],lift,color,pat);if(dirt)continue;
      for(const [e,o] of [[L,Lo],[R,Ro]]){const x=(o[i-1][0]+o[i][0])/2,z=(o[i-1][1]+o[i][1])/2;if(this.walks.hit(x,z,.05,r)||this.carriage.hit(x,z,.1)||this.stairs.hit(x,z,.1)||this.insideBuilding(x,z))continue;this.kerb(o[i-1],o[i],e[i],e[i-1],lift+.03);}}
  }
  zebra(r){
    const pts=this.resample(r.points,.45);for(let i=1;i<pts.length;i++){const a=pts[i-1],b=pts[i],m=[(a[0]+b[0])/2,(a[1]+b[1])/2],l=Math.hypot(b[0]-a[0],b[1]-a[1])||1,nx=-(b[1]-a[1])/l*1.7,nz=(b[0]-a[0])/l*1.7,quad=[[a[0]+nx,a[1]+nz],[b[0]+nx,b[1]+nz],[b[0]-nx,b[1]-nz],[a[0]-nx,a[1]-nz]];
      if(this.carriage.hit(m[0],m[1],-.2)){if(i%2)this.terrain.drape(this.kit(...m),quad,.06,C.white,PAT.paint);}else this.terrain.drape(this.kit(...m),quad,.075,this.carriage.hit(m[0],m[1],1.1)?C.tactile:C.paving,PAT.paving);}
  }
  steps(r){
    for(let i=1;i<r.points.length;i++){const a=r.points[i-1],b=r.points[i],l=Math.hypot(b[0]-a[0],b[1]-a[1]);if(l<.4)continue;const ha=this.h(...a),hb=this.h(...b),n=Math.max(2,Math.min(Math.round(l/.32),Math.max(Math.ceil(Math.abs(hb-ha)/.17),Math.round(l/1.5)))),ux=(b[0]-a[0])/l,uz=(b[1]-a[1])/l,k=this.kit(...a);
      // Treads climb evenly from end to end; each is a solid block down to the lowest ground under it.
      const up=hb>=ha;for(let j=0;j<n;j++){const s=l*(j+.5)/n,x=a[0]+ux*s,z=a[1]+uz*s,y=ha+(hb-ha)*(up?j+1:j)/n+.05,g=Math.min(this.h(a[0]+ux*l*j/n,a[1]+uz*l*j/n),this.h(a[0]+ux*l*(j+1)/n,a[1]+uz*l*(j+1)/n),this.h(x-uz*1.5,z+ux*1.5),this.h(x+uz*1.5,z-ux*1.5)),d=Math.max(.7,y-g+.3);k.obox(x,y-d,z,-uz,ux,3.2,d,l/n+.02,C.step,PAT.stone);
        for(const e of [-1,1])k.obox(x-uz*1.72*e,y-d,z+ux*1.72*e,-uz,ux,.24,d+.25,l/n+.02,C.kerb,PAT.concrete);}
      if(Math.abs(hb-ha)>.8&&l>2.5)for(const d of [-1,1]){const o=1.6*d;this.rail([a[0]-uz*o,a[1]+ux*o],[b[0]-uz*o,b[1]+ux*o],ha+.15,hb+.15,k,C.rail,1,1);}}
  }
  bridge(r){
    // A raised walkway between buildings meets a floor of each; any other deck
    // starts at the path's ground and never dips into the ground under it.
    const p=this.resample(r.points,6),first=p[0],last=p.at(-1),len=p.slice(1).reduce((s,q,i)=>s+Math.hypot(q[0]-p[i][0],q[1]-p[i][1]),0),lift=(+r.layer||1)>=2||r.bridge==='viaduct'?5.6:0,
      end=e=>{const y=this.h(...e)+lift;if(!lift)return y;const b=this.building(e[0],e[1],3);if(!b||b.base===undefined)return y;return b.base+Math.max(1,Math.round((y-b.base)/3.6))*3.6;},ha=end(first),hb=end(last),w=r.half,k=this.kit(...first),at=t=>{const i=Math.min(p.length-1,Math.round(t));return Math.max(ha+(hb-ha)*t/(p.length-1),this.h(...p[i])+(lift?2.6:.3));};let s=0;
    for(let i=1;i<p.length;i++){const a=p[i-1],b=p[i],l=Math.hypot(b[0]-a[0],b[1]-a[1]);if(l<.1)continue;const y0=i===1?ha:at(i-1),y1=i===p.length-1?hb:at(i),ux=(b[0]-a[0])/l,uz=(b[1]-a[1])/l;s+=l;
      const q=(e,y,d,o)=>[e[0]-uz*d,y+o,e[1]+ux*d];k.face([q(a,y0,-w,.12),q(b,y1,-w,.12),q(b,y1,w,.12),q(a,y0,w,.12)],isWalk(r.type)?C.paving:C.asphalt,isWalk(r.type)?PAT.paving:PAT.asphalt,[0,1,0]);k.face([q(a,y0,-w,-.45),q(b,y1,-w,-.45),q(b,y1,w,-.45),q(a,y0,w,-.45)],C.deck,PAT.concrete,[0,-1,0]);
      for(const d of [-1,1]){k.face([q(a,y0,w*d,-.45),q(b,y1,w*d,-.45),q(b,y1,w*d,.2),q(a,y0,w*d,.2)],C.deck,PAT.concrete,[-uz*d,0,ux*d]);this.rail([a[0]-uz*w*d,a[1]+ux*w*d],[b[0]-uz*w*d,b[1]+ux*w*d],y0+.12,y1+.12,k,'#8b9496',1.15,3);}
      this.decks.push({a,b,y0:y0+.12,y1:y1+.12,half:w});
      const n=Math.max(1,Math.floor(l/12));for(let j=0;j<n;j++){const t=(j+.5)/n,x=a[0]+(b[0]-a[0])*t,z=a[1]+(b[1]-a[1])*t,g=this.h(x,z),top=y0+(y1-y0)*t-.45;if(top-g>1.5&&!this.carriage.hit(x,z,.6))k.cylinder(x,g-.3,z,.45,.45,top-g+.3,C.deck,PAT.concrete,12,false);}}
  }
  parking(p){
    const q=openRing(p.points),k=this.kit(...q[0]);this.terrain.drapePolygon(k,q,.035,C.asphalt,PAT.asphalt);let best=0,e=0;for(let i=0;i<q.length;i++){const l=Math.hypot(q[(i+1)%q.length][0]-q[i][0],q[(i+1)%q.length][1]-q[i][1]);if(l>best){best=l;e=i;}}
    const a=q[e],b=q[(e+1)%q.length],l=best,ux=(b[0]-a[0])/l,uz=(b[1]-a[1])/l,s=ringSign(q),nx=-s*uz,nz=s*ux,rand=random(Math.round(a[0]*7+a[1]*3));p.bays=[];
    for(let row=0;row<10;row++){const o=.6+Math.floor(row/2)*16.4+(row%2)*11;for(let u=.8;u<l-2.4;u+=2.55){const at=(du,dv)=>[a[0]+ux*(u+du)+nx*(o+dv),a[1]+uz*(u+du)+nz*(o+dv)],c=[at(0,0),at(2.45,0),at(2.45,4.9),at(0,4.9)];if(!c.every(v=>inside(v[0],v[1],q)&&!this.insideBuilding(v[0],v[1])))continue;
      for(const d of [0,2.45])this.terrain.drape(k,[at(d-.05,0),at(d+.05,0),at(d+.05,4.9),at(d-.05,4.9)],.05,C.white,PAT.paint);if(rand()<.62){const m=at(1.22,2.45);p.bays.push([m[0],m[1],Math.atan2(nx,nz)+(rand()<.5?Math.PI:0)]);}}}
  }
  pitch(l){
    const q=openRing(l.points),k=this.kit(...q[0]),tennis=l.sport==='tennis',color=tennis?'#3f7f6d':l.sport==='basketball'?'#9a5a45':'#6f9355';
    if(l.sport==='soccer'){this.football(k,q,l);return;}
    this.terrain.drapePolygon(k,q,.03,color,l.sport==='basketball'||tennis?PAT.asphalt:PAT.grass);
    const sgn=ringSign(q),scaled=(f)=>{const c=q.reduce((a,p)=>[a[0]+p[0]/q.length,a[1]+p[1]/q.length],[0,0]);return q.map(p=>{const d=Math.hypot(p[0]-c[0],p[1]-c[1]);return [c[0]+(p[0]-c[0])*(1-f/d),c[1]+(p[1]-c[1])*(1-f/d)];});};
    const ring=(pts,w,lift,c)=>{const n=pts.length,cx=pts.reduce((s,p)=>s+p[0]/n,0),cz=pts.reduce((s,p)=>s+p[1]/n,0);for(let i=0;i<n;i++){const a=pts[i],b=pts[(i+1)%n],f=p=>{const d=Math.hypot(p[0]-cx,p[1]-cz)||1;return [p[0]-(p[0]-cx)/d*w,p[1]-(p[1]-cz)/d*w];};this.terrain.drape(k,[a,b,f(b),f(a)],lift,c,0);}};
    {ring(scaled(.6),.1,.055,C.white);if(q.length===4){const m=(a,b,t=.5)=>[a[0]+(b[0]-a[0])*t,a[1]+(b[1]-a[1])*t],L=Math.hypot(q[1][0]-q[0][0],q[1][1]-q[0][1])>Math.hypot(q[2][0]-q[1][0],q[2][1]-q[1][1]),a=L?m(q[0],q[1]):m(q[1],q[2]),b=L?m(q[3],q[2]):m(q[0],q[3]),d=Math.hypot(b[0]-a[0],b[1]-a[1])||1,ox=-(b[1]-a[1])/d*.06,oz=(b[0]-a[0])/d*.06,y=this.h(...a);this.terrain.drape(k,[[a[0]+ox,a[1]+oz],[b[0]+ox,b[1]+oz],[b[0]-ox,b[1]-oz],[a[0]-ox,a[1]-oz]],.055,C.white,PAT.paint);
      if(tennis){k.beam([a[0],y+.95,a[1]],[b[0],y+.95,b[1]],.03,'#eef0ec',0,.07);for(let u=0;u<=d;u+=.28){const x=a[0]+(b[0]-a[0])*u/d,z=a[1]+(b[1]-a[1])*u/d;k.beam([x,y+.06,z],[x,y+.93,z],.014,'#2f3a36');}for(let u=.12;u<.9;u+=.2)k.beam([a[0],y+u,a[1]],[b[0],y+u,b[1]],.012,'#2f3a36');for(const p of [a,b])k.beam([p[0],y,p[1]],[p[0],y+1.05,p[1]],.08,'#3a4b45');for(let i=0;i<q.length;i++){const u=q[i],v=q[(i+1)%q.length];this.rail(u,v,this.h(...u),this.h(...v),k,'#3e6f58',3,6);}}
      if(l.sport==='basketball')for(const e of L?[[q[1],q[2]],[q[0],q[3]]]:[[q[0],q[1]],[q[3],q[2]]]){const c=m(...e);k.beam([c[0],y,c[1]],[c[0],y+3.4,c[1]],.16,C.rail);const g=m(c,m(a,b),.09);k.beam([c[0],y+3.3,c[1]],[g[0],y+3.3,g[1]],.1,C.rail);k.beam([g[0]+(e[1][0]-e[0][0])/16,y+3.4,g[1]+(e[1][1]-e[0][1])/16],[g[0]-(e[1][0]-e[0][0])/16,y+3.4,g[1]-(e[1][1]-e[0][1])/16],.06,C.white,0,1.05);}}}
  }
  // 400 m athletics track: tartan over the mapped area, the mapped inner ring as grass infield, and
  // eight 1.22 m lanes, a kerb line and a finish line on the oval fitted to that ring.
  track(l){const k=this.kit(...l.points[0]),hole=openRing(l.holes[0]),o=oval(hole),out=openRing(l.points),paint=(A,B,lift)=>{for(let i=1;i<A.length;i++){const m=[(A[i][0]+B[i][0]+A[i-1][0]+B[i-1][0])/4,(A[i][1]+B[i][1]+A[i-1][1]+B[i-1][1])/4];if(inside(...m,out)&&!inside(...m,hole))this.terrain.drape(k,[A[i-1],A[i],B[i],B[i-1]],lift,C.white,PAT.paint);}};
    this.terrain.drapePolygon(k,out,.03,'#b0533e',PAT.asphalt);this.terrain.drapePolygon(k,hole,.045,'#5f8d4e',PAT.grass);
    for(let i=0;i<=8;i++){const r=o.r+i*1.22,w=i?.05:.12;paint(o.loop(r-w/2),o.loop(r+w/2),.05);}
    const side=inside(...o.at(0,o.r+13),out)?1:-1,fin=[[o.at(o.a-.05,side*o.r),o.at(o.a-.05,side*(o.r+9.76))],[o.at(o.a+.05,side*o.r),o.at(o.a+.05,side*(o.r+9.76))]];paint(fin[0],fin[1],.055);}
  // Football pitch: turf in mown stripes and FIFA-size markings on the rectangle fitted to the mapped
  // pitch (105 x 68 m where it fits), with goals.
  football(k,q,l){const f=oval(q),L=Math.min(105,f.len-4),W=Math.min(68,f.w-3),hl=L/2,hw=W/2,at=(u,v)=>f.at(u,v),turf=l.surface==='artificial_turf'||L>90?'#4e8a43':'#6f9355';
    this.terrain.drapePolygon(k,q,.06,turf,PAT.grass);if(L<30||W<20)return;
    for(let i=1;i<12;i+=2)this.terrain.drape(k,[at(-hl+L*i/12,-hw),at(-hl+L*(i+1)/12,-hw),at(-hl+L*(i+1)/12,hw),at(-hl+L*i/12,hw)],.065,'#457d3b',PAT.grass);
    const seg=(u0,v0,u1,v1)=>{const a=at(u0,v0),b=at(u1,v1),d=Math.hypot(b[0]-a[0],b[1]-a[1])||1,x=-(b[1]-a[1])/d*.06,z=(b[0]-a[0])/d*.06;this.terrain.drape(k,[[a[0]+x,a[1]+z],[b[0]+x,b[1]+z],[b[0]-x,b[1]-z],[a[0]-x,a[1]-z]],.075,C.white,PAT.paint);};
    const arc=(u,v,r,t0,t1)=>{const n=Math.max(4,Math.round(r*(t1-t0)/1.2));for(let i=0;i<n;i++){const a=t0+(t1-t0)*i/n,b=t0+(t1-t0)*(i+1)/n;seg(u+Math.cos(a)*r,v+Math.sin(a)*r,u+Math.cos(b)*r,v+Math.sin(b)*r);}};
    seg(-hl,-hw,hl,-hw);seg(hl,-hw,hl,hw);seg(hl,hw,-hl,hw);seg(-hl,hw,-hl,-hw);seg(0,-hw,0,hw);arc(0,0,9.15,0,Math.PI*2);arc(0,0,.2,0,Math.PI*2);
    for(const s of [-1,1]){const e=s*hl,p=Math.min(20.16,hw-2);seg(e,-p,e-s*16.5,-p);seg(e-s*16.5,-p,e-s*16.5,p);seg(e-s*16.5,p,e,p);seg(e,-9.16,e-s*5.5,-9.16);seg(e-s*5.5,-9.16,e-s*5.5,9.16);seg(e-s*5.5,9.16,e,9.16);arc(e-s*11,0,.2,0,Math.PI*2);
      const t=Math.acos(5.5/9.15);arc(e-s*11,0,9.15,s>0?Math.PI-t:-t,s>0?Math.PI+t:t);
      const g=[at(e+s*.1,-3.66),at(e+s*.1,3.66)],y=Math.min(this.h(...g[0]),this.h(...g[1]));for(const p of g)k.beam([p[0],y,p[1]],[p[0],y+2.44,p[1]],.06,C.white);k.beam([g[0][0],y+2.44,g[0][1]],[g[1][0],y+2.44,g[1][1]],.06,C.white);}}
  // Open stretches of a stream: shallow water between boulders. Where a road or
  // building stands on the mapped line the stream runs in a culvert; streams
  // mapped as tunnel=covered are not drawn at all.
  creek(w){const pts=this.resample(w.points,1.6).filter(p=>this.terrain.inFine(p[0],p[1],8)),half=w.type==='river'?3.2:1.1,[L,R]=pts.length>1?this.sides(pts,half):[[],[]],rand=random(pts.length*13);
    for(let i=1;i<pts.length;i++){const p=pts[i],q=pts[i-1];if(Math.hypot(p[0]-q[0],p[1]-q[1])>3||this.carriage.hit(p[0],p[1],half+1)||this.walks.hit(p[0],p[1],half+.3)||this.stairs.hit(p[0],p[1],half)||this.building(p[0],p[1],half+1.5))continue;const k=this.kit(...p);this.quad(k,L[i-1],L[i],R[i],R[i-1],.04,'#5d7466',PAT.water);
      for(const e of [L[i],R[i]]){const r=.28+rand()*.5,x=e[0]+(rand()-.5)*.8,z=e[1]+(rand()-.5)*.8;k.sphere(x,this.h(x,z)+r*.1,z,r,r*.6,r*.85,['#8f8b80','#7b776c','#a09b8f'][Math.floor(rand()*3)],PAT.concrete,6,4);}}}
  // Pond water. Rocky banks (banks:'rock', 자하연 photos 01-n-*): rough stacked stones from below the
  // water up to the ground behind the outline, stepped back as they rise; elsewhere a ring of boulders.
  pond(l){const q=openRing(l.points),k=this.kit(...q[0]),W=l.level+.45;k.polygon(q,W,'#4f7f78',PAT.water);const rand=random(q.length*77);const n=q.length,sgn=ringSign(q);
    if(l.banks==='rock'){const tone=['#7f786b','#8d8677','#6e695e','#99917f','#837b6a'];for(let i=0;i<n;i++){const a=q[i],b=q[(i+1)%n],len=Math.hypot(b[0]-a[0],b[1]-a[1]),ux=(b[0]-a[0])/len,uz=(b[1]-a[1])/len,nx=sgn*uz,nz=-sgn*ux;
      for(let s=.4;s<len;s+=.9+rand()*.5){const x=a[0]+ux*s,z=a[1]+uz*s,top=Math.max(W+.35,this.h(x+nx*1.8,z+nz*1.8)+.15);let y=W-.35,o=-.15;
        while(y<top-.1){const h=.4+rand()*.35,w=.7+rand()*.8,d=.55+rand()*.45,t=(rand()-.5)*.7,c=Math.cos(t),e=Math.sin(t),dx=ux*c-nx*e,dz=uz*c-nz*e,j=(rand()-.5)*.35;k.obox(x+nx*(o+d/2)+ux*j,y,z+nz*(o+d/2)+uz*j,dx,dz,w,Math.min(h,top-y+.05),d,tone[Math.floor(rand()*tone.length)],PAT.concrete);y+=h*.85;o+=.22+rand()*.12;}}}return;}
    for(let i=0;i<n;i++){const a=q[i],b=q[(i+1)%n],len=Math.hypot(b[0]-a[0],b[1]-a[1]);for(let s=0;s<len;s+=1.1){const x=a[0]+(b[0]-a[0])*s/len,z=a[1]+(b[1]-a[1])*s/len,r=.45+rand()*.5;k.sphere(x,l.level+.45+rand()*.25,z,r,r*.6,r*.8,['#9a958a','#87837a','#aaa598'][Math.floor(rand()*3)],PAT.concrete,6,4);}}}
  wall(w){const h=w.type==='fence'?1.4:1.3;for(let i=1;i<w.points.length;i++){const a=w.points[i-1],b=w.points[i],k=this.kit(...a);if(!this.terrain.inFine(...a,5)||!this.terrain.inFine(...b,5))continue;if(w.type==='fence'){this.rail(a,b,this.h(...a),this.h(...b),k,C.rail,h,3);continue;}const pts=this.resample([a,b],3);for(let j=1;j<pts.length;j++){const p=pts[j-1],q=pts[j],l=Math.hypot(q[0]-p[0],q[1]-p[1]),x=(p[0]+q[0])/2,z=(p[1]+q[1])/2;k.obox(x,this.h(x,z)-.8,z,(q[0]-p[0])/l,(q[1]-p[1])/l,l+.05,h+.8,.35,'#aaa49a',PAT.stone);}}}
  // Short paved link from a door to the closest mapped path or road.
  doorway(b){
    const edges=b.ring.map((a,i)=>{const c=b.ring[(i+1)%b.ring.length];return {a,c,l:Math.hypot(c[0]-a[0],c[1]-a[1]),m:[(a[0]+c[0])/2,(a[1]+c[1])/2]};}).filter(e=>e.l>=2);
    const doors=(b.entries||[]).map(p=>edges.map(e=>{const t=Math.max(0,Math.min(1,((p[0]-e.a[0])*(e.c[0]-e.a[0])+(p[1]-e.a[1])*(e.c[1]-e.a[1]))/(e.l*e.l))),m=[e.a[0]+(e.c[0]-e.a[0])*t,e.a[1]+(e.c[1]-e.a[1])*t];return {...e,m,d:Math.hypot(m[0]-p[0],m[1]-p[1])};}).sort((e,f)=>e.d-f.d)[0]).filter(Boolean);
    let best=null;const options=[];for(const {a,c,l,m} of doors.length?doors:edges.filter(e=>e.l>=3)){const s=ringSign(b.ring),nx=s*(c[1]-a[1])/l,nz=-s*(c[0]-a[0])/l,o=[m[0]+nx*3,m[1]+nz*3];if(this.insideBuilding(...o))continue;
      const w=this.approaches.nearest(o[0],o[1],nx,nz),near=w.length?{score:w[0],v:[w[1],w[2]],r:this.roads[w[3]]}:null;
      const score=(near?.score??60)-(doors.length?0:Math.min(l,40)*.35);options.push({score,x:m[0],z:m[1],nx,nz,len:l,near});}
    options.sort((e,f)=>e.score-f.score);best=options[0];const reach=(o,within)=>{for(const k of [2.6,4.5,7]){const w=this.router.find([o.x+o.nx*k,o.z+o.nz*k],undefined,within>40?260:110,within);if(w)return w;}return null;};
    let way=null;for(const within of [7,20,34,70]){for(const o of options)if((way=reach(o,within))){best=o;break;}if(way)break;}
    if(!best||!way&&b.entries?.length)return b.entries?.length?(b.entries=null,this.doorway(b)):null;
    {const s=[best.x+best.nx*.4,best.z+best.nz*.4],m=[best.x+best.nx*2.6,best.z+best.nz*2.6],line=this.resample([s,...(way||(best.near&&best.near.score<45?[m,best.near.v]:[m]))],1.5);const half=b.area>500?1.7:1,r={half,id:'door'+b.id};if(line.length>1){const [L,R]=this.sides(line,half);for(let i=1;i<line.length;i++){if(Math.hypot(line[i][0]-line[i-1][0],line[i][1]-line[i-1][1])>4)continue;if(this.carriage.hit(line[i][0],line[i][1],-.1)||this.stairs.hit(line[i][0],line[i][1],0))break;this.terrain.drape(this.kit(...line[i]),[L[i-1],L[i],R[i],R[i-1]],.12,C.paving,PAT.paving);this.walks.add(line[i-1],line[i],half,r);}}}
    return best;
  }
  // Paved landing from each mapped entrance out to the walkway in front of it.
  landings(entrances){
    for(const e of entrances){if(!this.terrain.inFine(e.x,e.z,6))continue;const ux=e.nz,uz=-e.nx,at=(o,s)=>[e.x+e.nx*o+ux*s,e.z+e.nz*o+uz*s];
      for(let o=-.6;o<9;o+=.8){const m=at(o+.4,0);if(this.carriage.hit(m[0],m[1],.1)||this.stairs.hit(m[0],m[1],.1)||o>1&&(this.walks.hit(m[0],m[1],-.2)||this.insideBuilding(m[0],m[1])))break;if(o>3.4&&!this.nearWalk(e,o))break;this.terrain.drape(this.kit(...m),[at(o,-1.5),at(o+.8,-1.5),at(o+.8,1.5),at(o,1.5)],.115,C.paving,PAT.paving);}}
  }
  nearWalk(e,o){for(let k=o;k<9;k+=.8)if(this.walks.hit(e.x+e.nx*k,e.z+e.nz*k,0)||this.carriage.hit(e.x+e.nx*k,e.z+e.nz*k,0))return true;return false;}
  meshes(){const g=new THREE.Group();for(const k of this.kits.values())if(!k.empty)g.add(k.mesh(true,true));this.kits.clear();return g;}
}
const hashId=s=>{let h=7;for(const c of String(s))h=h*31+c.charCodeAt(0)|0;return Math.abs(h);};
