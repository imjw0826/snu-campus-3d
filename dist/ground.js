import { lite, release, releaseImage } from './device.js?v=20261229-a';
import * as THREE from 'three';
import {Kit,patterned,inside,openRing,ringDistance} from './mesh-kit.js?v=20261229-a';
import {shapeGround} from './native.js?v=20261229-a';

// Fine 5 m grid over the campus, laid on the 10 m elevation model of terrain.js. Buildings,
// playing fields and ponds are level pads; the ground between them is relaxed
// back to the mapped elevation, so every road and stair meets its building.
const X0=-800,Z0=-1400,STEP=5,NX=321,NZ=561;
const isWalk=t=>['footway','path','steps','pedestrian','cycleway'].includes(t);
export {isWalk};
export function roadWidth(r){
  switch(r.type){
    case 'footway':return r.footway==='sidewalk'?3:2.7;case 'path':return 1.7;case 'steps':return 3.2;case 'pedestrian':return 5;case 'cycleway':return 2.4;
    case 'primary':return Math.max(11,(r.lanes||3)*3.3);case 'secondary':return 10;case 'residential':case 'living_street':case 'unclassified':return r.lanes?Math.max(6.4,r.lanes*3.2):6.4;
  }
  if(/_link$/.test(r.type))return 6.5;
  if(r.lanes)return Math.max(5,r.lanes*3.2);
  return r.service==='alley'||r.service==='driveway'?4.6:r.oneway?5.2:6;
}
export class Ground {
  constructor(data,terrain){
    const T=this.dem=terrain;
    // Pads, path profiles and the ground between them are solved in Rust (placement/src/ground.rs).
    const pack=(list,record)=>Float64Array.from(list.flatMap(l=>{const [a,b,points]=record(l);return [a,b,points.length,...points.flat()];}));
    this.courts=data.land.filter(l=>l.type==='pitch').map(l=>{const x=l.points.map(p=>p[0]),z=l.points.map(p=>p[1]);return {p:l.points,a:Math.min(...x),b:Math.max(...x),c:Math.min(...z),d:Math.max(...z)};});
    const flat=data.land.filter(l=>l.type==='pitch'||l.type==='water'),own=data.buildings.filter(b=>!b.parent),n=NX*NZ;
    const solved=shapeGround(Float64Array.of(X0,Z0,STEP,NX,NZ),Float64Array.of(T.x0,T.z0,T.step,T.cols,T.rows),T.h,pack(flat,l=>[l.type==='water'?1:0,0,openRing(l.points)]),pack((data.parking||[]).filter(p=>p.kind==='surface'),p=>[0,0,openRing(p.points)]),
      pack(own,b=>[b.base,0,openRing(b.footprint)]),pack(data.roads.filter(r=>!r.bridge&&r.type!=='steps'),r=>[roadWidth(r),isWalk(r.type)?1:0,r.points]));
    this.h=solved.slice(0,n);flat.forEach((l,i)=>{l.level=solved[n+i];});for(const b of own)b.ground=b.base;
    // The 10 m DEM misses the library terrace and the short paved apron
    // under 301's canopy. Grade the shared walking/render grid before the
    // collision workers receive it. Distances in the facade frame are estimates.
    for(const b of own)if(b.number==='62'||b.number==='301'){
      const library=b.number==='62',{angle,center:[x,z]}=b.box,c=Math.cos(angle),s=Math.sin(angle);
      const clamp=t=>Math.max(0,Math.min(1,t));
      for(let i=Math.floor((x-X0-85)/STEP);i<=(x-X0+85)/STEP;i++)
        for(let j=Math.floor((z-Z0-85)/STEP);j<=(z-Z0+85)/STEP;j++){
          const dx=X0+i*STEP-x,dz=Z0+j*STEP-z,u=Math.abs(dx*c+dz*s+(library?0:44)),d=dx*s-dz*c;
          if(d<(library?35:20))continue;
          const blend=library?clamp((24-u)/8)*clamp((68-d)/6):clamp((18-u)/7)*clamp((36-d)/7);
          const target=b.base-(library?Math.max(0,d-44)*.4:0),index=j*NX+i;
          this.h[index]+=(target-this.h[index])*blend;
        }
    }
  }
  bounds(p,m){return [Math.min(...p.map(q=>q[0]))-m,Math.min(...p.map(q=>q[1]))-m,Math.max(...p.map(q=>q[0]))+m,Math.max(...p.map(q=>q[1]))+m];}
  heightAt(x,z){return this.height(x,z);}
  inFine(x,z,m=0){return x>X0+m&&z>Z0+m&&x<X0+(NX-1)*STEP-m&&z<Z0+(NZ-1)*STEP-m;}
  // Matches the rendered triangles exactly, so feet and road edges never float.
  height(x,z){
    if(!this.inFine(x,z))return this.dem.heightAt(x,z);
    const u=(x-X0)/STEP,v=(z-Z0)/STEP,i=Math.floor(u),j=Math.floor(v),a=u-i,b=v-j,id=j*NX+i,h=this.h;
    return a+b<=1?h[id]+(h[id+1]-h[id])*a+(h[id+NX]-h[id])*b:h[id+NX+1]+(h[id+NX]-h[id+NX+1])*(1-a)+(h[id+1]-h[id+NX+1])*(1-b);
  }
  // Cut a convex polygon along the terrain triangles; the result lies in the ground.
  drape(kit,points,lift,color,pat){
    const [x0,z0,x1,z1]=this.bounds(points,0);if(!this.inFine(x0,z0,1)||!this.inFine(x1,z1,1))return;
    const i0=Math.floor((x0-X0)/STEP),i1=Math.floor((x1-X0)/STEP),j0=Math.floor((z0-Z0)/STEP),j1=Math.floor((z1-Z0)/STEP);
    const cut=(p,nx,nz,c)=>{const out=[];for(let k=0;k<p.length;k++){const a=p[k],b=p[(k+1)%p.length],da=a[0]*nx+a[1]*nz-c,db=b[0]*nx+b[1]*nz-c;if(da>=0)out.push(a);if((da>=0)!==(db>=0)){const t=da/(da-db);out.push([a[0]+(b[0]-a[0])*t,a[1]+(b[1]-a[1])*t]);}}return out;};
    for(let j=j0;j<=j1;j++){let row=points;if(j>j0)row=cut(row,0,1,Z0+j*STEP);if(j<j1)row=cut(row,0,-1,-(Z0+(j+1)*STEP));if(row.length<3)continue;
      for(let i=i0;i<=i1;i++){let cell=row;if(i>i0)cell=cut(cell,1,0,X0+i*STEP);if(i<i1)cell=cut(cell,-1,0,-(X0+(i+1)*STEP));if(cell.length<3)continue;
        const s=X0+Z0+(i+j+1)*STEP;for(const q of [cut(cell,-1,-1,-s),cut(cell,1,1,s)])if(q.length>2)kit.face(q.map(([x,z])=>[x,this.height(x,z)+lift,z]),color,pat,[0,1,0]);}}
  }
  drapePolygon(kit,ring,lift,color,pat){const q=openRing(ring),tri=THREE.ShapeUtils.triangulateShape(q.map(p=>new THREE.Vector2(...p)),[]);for(const t of tri)this.drape(kit,t.map(i=>q[i]),lift,color,pat);}
  // Lowest ground along an outline, so foundations always reach it.
  lowest(ring){let y=1e9;for(let k=1;k<ring.length;k++){const a=ring[k-1],b=ring[k],n=Math.max(1,Math.ceil(Math.hypot(b[0]-a[0],b[1]-a[1])/2));for(let i=0;i<n;i++)y=Math.min(y,this.height(a[0]+(b[0]-a[0])*i/n,a[1]+(b[1]-a[1])*i/n));}return y;}
  // Half-metre painting of what covers the ground: planting by default, beds
  // along walls, paving where a building stands close to a road.
  cover(canvas,data){
    const T=this.dem,w=(NX-1)*STEP,d=(NZ-1)*STEP,cw=2048,ch=Math.round(cw*d/w),k=cw/w,layer=()=>{const c=document.createElement('canvas');c.width=cw;c.height=ch;const x=c.getContext('2d',{willReadFrequently:true});x.setTransform(k,0,0,k,-X0*k,-Z0*k);x.lineJoin=x.lineCap='round';return [c,x];},[cv,x]=layer();
    x.drawImage(canvas,(X0-T.x0)/T.width*canvas.width,(Z0-T.z0)/T.depth*canvas.height,w/T.width*canvas.width,d/T.depth*canvas.height,X0,Z0,w,d);
    const path=(c,p,close)=>{c.beginPath();p.forEach((q,i)=>c[i?'lineTo':'moveTo'](q[0],q[1]));if(close)c.closePath();},own=data.buildings.filter(b=>!b.parent&&!b.context);
    x.strokeStyle='#75735f';for(const q of data.waterways||[]){x.lineWidth=q.type==='river'?15:7;path(x,q.points);x.stroke();}
    // forecourts: near a wall and near a road at once
    const [pc,p]=layer(),[rc,r]=layer();p.strokeStyle=p.fillStyle=r.strokeStyle='#aaa598';p.lineWidth=17;for(const b of own){path(p,b.footprint,true);p.stroke();p.fill();}
    for(const q of data.roads){if(q.bridge||q.area||['path','steps'].includes(q.type))continue;r.lineWidth=roadWidth(q)+(isWalk(q.type)?4.5:9);path(r,q.points);r.stroke();}
    p.setTransform(1,0,0,1,0,0);p.globalCompositeOperation='destination-in';p.drawImage(rc,0,0);
    x.strokeStyle='#6a6044';x.lineWidth=5.4;for(const b of own){path(x,b.footprint,true);x.stroke();}
    x.save();x.setTransform(1,0,0,1,0,0);x.drawImage(pc,0,0);x.restore();
    for(const l of data.land)if(l.type==='grass'||l.type==='garden'){path(x,l.points,true);x.fillStyle='#7b9148';x.fill();}
    x.strokeStyle=x.fillStyle='#a19d92';for(const q of data.roads){if(q.bridge||q.type==='path')continue;path(x,q.points,q.area);if(q.area)x.fill();else{x.lineWidth=roadWidth(q)+.3;x.stroke();}}
    const seen=x.getImageData(0,0,cw,ch).data,green=new Uint8Array(cw*ch);for(let i=0;i<green.length;i++){const g=seen[i*4+1];green[i]=g>seen[i*4]+6&&g>seen[i*4+2]+20?1:0;}this.paint={green,cw,ch,k};for(const c of [pc,rc])c.width=c.height=0;const t=releaseImage(new THREE.CanvasTexture(cv));t.colorSpace=THREE.SRGBColorSpace;t.anisotropy=8;t.flipY=false;return t;
  }
  green(x,z){for(const c of this.courts)if(x>c.a&&x<c.b&&z>c.c&&z<c.d&&inside(x,z,c.p))return false;const p=this.paint,i=Math.min(p.ch-1,Math.max(0,Math.floor((z-Z0)*p.k)))*p.cw+Math.min(p.cw-1,Math.max(0,Math.floor((x-X0)*p.k)));return p.green[i]===1;}
  mesh(canvas,data){
    const n=NX*NZ,p=new Float32Array(n*3),uv=new Float32Array(n*2),idx=[];
    for(let j=0;j<NZ;j++)for(let i=0;i<NX;i++){const k=j*NX+i;p.set([X0+i*STEP,this.h[k],Z0+j*STEP],k*3);uv.set([i/(NX-1),j/(NZ-1)],k*2);if(i<NX-1&&j<NZ-1)idx.push(k,k+NX,k+1,k+1,k+NX,k+NX+1);}
    const g=new THREE.BufferGeometry();g.setAttribute('position',new THREE.BufferAttribute(p,3));g.setAttribute('uv',new THREE.BufferAttribute(uv,2));g.setIndex(idx);g.computeVertexNormals();
    const material=patterned(new THREE.MeshStandardMaterial({map:this.cover(canvas,data),roughness:.95}),'land'),land=new THREE.Group(),place=q=>{const m=new THREE.Mesh(q,material);m.receiveShadow=true;land.add(m);};
    if(!lite){place(g);return land;}
    // In pieces, so that ground out of view costs a phone nothing.
    const N=40,v=new THREE.Vector3();for(let b=0;b<NZ-1;b+=N)for(let a=0;a<NX-1;a+=N){const part=[],box=new THREE.Box3();for(let j=b;j<Math.min(b+N,NZ-1);j++)for(let i=a;i<Math.min(a+N,NX-1);i++){const at=(j*(NX-1)+i)*6;for(let e=0;e<6;e++){const k=idx[at+e];part.push(k);box.expandByPoint(v.fromArray(p,k*3));}}
      const q=new THREE.BufferGeometry();for(const n of ['position','normal','uv'])q.setAttribute(n,g.attributes[n]);q.setIndex(part);q.boundingSphere=box.getBoundingSphere(new THREE.Sphere());place(release(q));}
    return land;
  }
}
export {Kit};
export const GRID={x0:X0,z0:Z0,step:STEP,cols:NX,rows:NZ};
export const FINE={x0:X0,z0:Z0,x1:X0+(NX-1)*STEP,z1:Z0+(NZ-1)*STEP};

// Mapped lines have straight pieces between far-apart points. Curves are rounded
// with a spline that still passes through every mapped point; real corners stay.
export function smoothWays(roads){
  return roads.map(r=>{
    if(r.area||r.type==='steps'||r.footway==='crossing'||r.points.length<3)return r;const p=r.points,walk=isWalk(r.type),turn=i=>{if(i<1||i>p.length-2)return 0;const a=Math.atan2(p[i][1]-p[i-1][1],p[i][0]-p[i-1][0]),b=Math.atan2(p[i+1][1]-p[i][1],p[i+1][0]-p[i][0]),d=Math.abs(b-a);return Math.min(d,Math.PI*2-d);},T=p.map((_,i)=>turn(i)),sharp=walk?.7:1.15,out=[p[0]];
    for(let i=1;i<p.length;i++){const a=p[i-1],b=p[i],l=Math.hypot(b[0]-a[0],b[1]-a[1]);if(l>3.5&&Math.max(T[i-1],T[i])>.05){const u=[(b[0]-a[0])/l,(b[1]-a[1])/l],lean=(j,q,s)=>{if(j<1||j>p.length-2||T[j]>sharp)return u;const c=p[j-1],d=p[j+1],m=Math.hypot(d[0]-c[0],d[1]-c[1])||1,e=Math.hypot(q[0]-c[0],q[1]-c[1])||1,f=Math.hypot(d[0]-q[0],d[1]-q[1])||1,x=(q[0]-c[0])/e*f+(d[0]-q[0])/f*e,z=(q[1]-c[1])/e*f+(d[1]-q[1])/f*e,k=Math.hypot(x,z)||m;return [x/k,z/k];},A=lean(i-1,a),B=lean(i,b),n=Math.min(12,Math.ceil(l/2.5));
      for(let k=1;k<n;k++){const t=k/n,s=t*t,c=s*t,h1=c-2*s+t,h2=c-s,h3=3*s-2*c;out.push([a[0]+(b[0]-a[0])*h3+(A[0]*h1+B[0]*h2)*l,a[1]+(b[1]-a[1])*h3+(A[1]*h1+B[1]*h2)*l]);}}out.push(b);}
    return {...r,points:out};});
}
