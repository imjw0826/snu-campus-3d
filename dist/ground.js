import { lite, release, releaseImage } from './device.js?v=20261223-a';
import * as THREE from 'three';
import {Kit,patterned,inside,openRing,ringDistance} from './mesh-kit.js?v=20261223-a';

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
    const T=this.dem=terrain;this.src={x0:T.x0,z0:T.z0,step:T.step,nx:T.cols,nz:T.rows};this.coarse=T.h.slice();
    const n=NX*NZ,natural=new Float32Array(n),h=this.h=new Float32Array(n);
    for(let j=0;j<NZ;j++)for(let i=0;i<NX;i++){const edge=!i||!j||i===NX-1||j===NZ-1;natural[j*NX+i]=edge?T.heightAt(X0+i*STEP,Z0+j*STEP):this.bicubic(X0+i*STEP,Z0+j*STEP);}
    h.set(natural);
    const fixed=new Uint8Array(n),level=new Uint8Array(n),road=new Float32Array(n),weight=new Float32Array(n);
    const pad=(ring,margin,level)=>{const q=openRing(ring);let x0=1e9,z0=1e9,x1=-1e9,z1=-1e9,s=0;
      for(const [x,z] of q){x0=Math.min(x0,x);x1=Math.max(x1,x);z0=Math.min(z0,z);z1=Math.max(z1,z);s+=this.bicubic(x,z);}
      const y=level===undefined?s/q.length:level(q);this.cells(x0-margin,z0-margin,x1+margin,z1+margin,(id,cx,cz)=>{if(inside(cx,cz,q)||ringDistance(cx,cz,q)<margin){h[id]=fixed[id]?(h[id]+y)/2:y;fixed[id]=1;}});return y;};
    this.courts=data.land.filter(l=>l.type==='pitch').map(l=>{const x=l.points.map(p=>p[0]),z=l.points.map(p=>p[1]);return {p:l.points,a:Math.min(...x),b:Math.max(...x),c:Math.min(...z),d:Math.max(...z)};});
    for(const l of data.land){if(l.type==='pitch')l.level=pad(l.points,5.2);if(l.type==='water')l.level=pad(l.points,1.5,q=>Math.min(...q.map(p=>this.bicubic(...p)))-.7);}
    for(const p of data.parking||[])if(p.kind==='surface')pad(p.points,1);
    fixed.fill(0);for(const l of data.land)if(l.level!==undefined)this.cells(...this.bounds(l.points,6),(id,x,z)=>{if(inside(x,z,l.points)||ringDistance(x,z,openRing(l.points))<5.2)fixed[id]=1;});
    for(const b of data.buildings){if(b.parent)continue;pad(b.footprint,3,()=>b.base);b.ground=b.base;const q=openRing(b.footprint);this.cells(...this.bounds(q,1),(id,x,z)=>{if(inside(x,z,q)||ringDistance(x,z,q)<1)level[id]=1;});}
    for(const l of data.land)if(l.level!==undefined)this.cells(...this.bounds(l.points,6),(id,x,z)=>{if(inside(x,z,l.points)||ringDistance(x,z,openRing(l.points))<5.2)level[id]=1;});
    this.grade(data,road,weight);
    for(let id=0;id<n;id++)if(weight[id]>4&&fixed[id]&&!level[id])fixed[id]=0;
    for(let pass=0;pass<46;pass++)for(let j=1;j<NZ-1;j++)for(let i=1;i<NX-1;i++){const id=j*NX+i;if(fixed[id])continue;
      const avg=(h[id-1]+h[id+1]+h[id-NX]+h[id+NX])/4;h[id]=weight[id]?avg*.2+road[id]/weight[id]*.8:avg*.93+natural[id]*.07;}
  }
  // Give the whole path network one smooth long profile: junctions share a node,
  // buildings draw nearby nodes to their floor, everything else follows the hill.
  grade(data,road,weight){
    const nodes=[],index=new Map(),ways=[];
    const near=data.buildings.filter(b=>!b.parent).map(b=>({b,q:openRing(b.footprint),box:this.bounds(b.footprint,9)}));
    const node=(x,z,key)=>{if(key&&index.has(key))return index.get(key);const n={x,z,y:0,base:this.bicubic(x,z),pull:.05,links:[]};
      for(const {b,q,box} of near){if(x<box[0]||z<box[1]||x>box[2]||z>box[3])continue;const d=inside(x,z,q)?0:ringDistance(x,z,q);if(d<9){const w=d<1?1:.3*(1-d/9);if(w>n.pull){n.pull=w;n.base=b.ground;}}}
      n.y=n.base;nodes.push(n);if(key)index.set(key,n);return n;};
    for(const r of data.roads){if(r.bridge||r.type==='steps')continue;const list=[];
      r.points.forEach((b,k)=>{const end=node(b[0],b[1],b[0].toFixed(1)+','+b[1].toFixed(1));if(k){const a=r.points[k-1],l=Math.hypot(b[0]-a[0],b[1]-a[1]),m=Math.max(1,Math.round(l/3));for(let i=1;i<m;i++)list.push(node(a[0]+(b[0]-a[0])*i/m,a[1]+(b[1]-a[1])*i/m));}list.push(end);});
      for(let i=1;i<list.length;i++){list[i].links.push(list[i-1]);list[i-1].links.push(list[i]);}ways.push([r,list]);}
    for(let pass=0;pass<160;pass++)for(const n of nodes){if(!n.links.length||n.pull===1)continue;let s=0;for(const m of n.links)s+=m.y;n.y=s/n.links.length*(1-n.pull)+n.base*n.pull;}
    for(const [r,list] of ways){const foot=isWalk(r.type),reach=roadWidth(r)/2+(foot?3:7.1),share=foot?1:8;
      for(const p of list){if(!this.inFine(p.x,p.z,20))continue;this.cells(p.x-reach,p.z-reach,p.x+reach,p.z+reach,(id,cx,cz)=>{const d=Math.hypot(cx-p.x,cz-p.z);if(d<reach){const w=share/(1+d*d);road[id]+=p.y*w;weight[id]+=w;}});}}
  }
  bounds(p,m){return [Math.min(...p.map(q=>q[0]))-m,Math.min(...p.map(q=>q[1]))-m,Math.max(...p.map(q=>q[0]))+m,Math.max(...p.map(q=>q[1]))+m];}
  cells(x0,z0,x1,z1,visit){for(let j=Math.max(1,Math.ceil((z0-Z0)/STEP));j<=Math.min(NZ-2,Math.floor((z1-Z0)/STEP));j++)for(let i=Math.max(1,Math.ceil((x0-X0)/STEP));i<=Math.min(NX-2,Math.floor((x1-X0)/STEP));i++)visit(j*NX+i,X0+i*STEP,Z0+j*STEP);}
  heightAt(x,z){return this.height(x,z);}
  inFine(x,z,m=0){return x>X0+m&&z>Z0+m&&x<X0+(NX-1)*STEP-m&&z<Z0+(NZ-1)*STEP-m;}
  sample(i,j){const t=this.src;return this.coarse[Math.max(0,Math.min(t.nz-1,j))*t.nx+Math.max(0,Math.min(t.nx-1,i))];}
  bicubic(x,z){const t=this.src,u=(x-t.x0)/t.step,v=(z-t.z0)/t.step,i=Math.floor(u),j=Math.floor(v),a=u-i,b=v-j;
    const w=s=>[(-s*s*s+3*s*s-3*s+1)/6,(3*s*s*s-6*s*s+4)/6,(-3*s*s*s+3*s*s+3*s+1)/6,s*s*s/6],p=w(a),q=w(b);let r=0;for(let m=0;m<4;m++)for(let n=0;n<4;n++)r+=q[m]*p[n]*this.sample(i+n-1,j+m-1);return r;}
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
