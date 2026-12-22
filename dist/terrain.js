import * as THREE from 'three';
import {Kit,PAT,kitMaterial,inside,openRing,ringDistance} from './mesh-kit.js?v=20261222-a';

// Fine 5 m grid over the campus, 25 m elevation samples beyond it. Buildings,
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
export class Terrain {
  constructor(data){
    const t=this.src=data.terrain,raw=atob(t.data),bytes=new Uint8Array(raw.length);for(let i=0;i<raw.length;i++)bytes[i]=raw.charCodeAt(i);
    this.coarse=Float32Array.from(new Uint16Array(bytes.buffer),v=>v*t.scale);
    const n=NX*NZ,natural=new Float32Array(n),h=this.h=new Float32Array(n);
    for(let j=0;j<NZ;j++)for(let i=0;i<NX;i++){const edge=!i||!j||i===NX-1||j===NZ-1;natural[j*NX+i]=edge?this.bilinear(X0+i*STEP,Z0+j*STEP):this.bicubic(X0+i*STEP,Z0+j*STEP);}
    h.set(natural);
    const fixed=new Uint8Array(n),level=new Uint8Array(n),road=new Float32Array(n),weight=new Float32Array(n);
    const pad=(ring,margin,level)=>{const q=openRing(ring);let x0=1e9,z0=1e9,x1=-1e9,z1=-1e9,s=0;
      for(const [x,z] of q){x0=Math.min(x0,x);x1=Math.max(x1,x);z0=Math.min(z0,z);z1=Math.max(z1,z);s+=this.bicubic(x,z);}
      const y=level===undefined?s/q.length:level(q);this.cells(x0-margin,z0-margin,x1+margin,z1+margin,(id,cx,cz)=>{if(inside(cx,cz,q)||ringDistance(cx,cz,q)<margin){h[id]=fixed[id]?(h[id]+y)/2:y;fixed[id]=1;}});return y;};
    for(const l of data.land){if(l.type==='pitch')l.level=pad(l.points,5.2);if(l.type==='water')l.level=pad(l.points,1.5,q=>Math.min(...q.map(p=>this.bicubic(...p)))-.7);}
    for(const p of data.parking||[])if(p.kind==='surface')pad(p.points,1);
    fixed.fill(0);for(const l of data.land)if(l.level!==undefined)this.cells(...this.bounds(l.points,6),(id,x,z)=>{if(inside(x,z,l.points)||ringDistance(x,z,openRing(l.points))<5.2)fixed[id]=1;});
    for(const b of data.buildings){b.ground=pad(b.footprint,3);const q=openRing(b.footprint);this.cells(...this.bounds(q,1),(id,x,z)=>{if(inside(x,z,q)||ringDistance(x,z,q)<1)level[id]=1;});}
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
    const near=data.buildings.map(b=>({b,q:openRing(b.footprint),box:this.bounds(b.footprint,9)}));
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
  inFine(x,z,m=0){return x>X0+m&&z>Z0+m&&x<X0+(NX-1)*STEP-m&&z<Z0+(NZ-1)*STEP-m;}
  sample(i,j){const t=this.src;return this.coarse[Math.max(0,Math.min(t.nz-1,j))*t.nx+Math.max(0,Math.min(t.nx-1,i))];}
  bilinear(x,z){const t=this.src,u=(x-t.x0)/t.step,v=(z-t.z0)/t.step,i=Math.floor(u),j=Math.floor(v),a=u-i,b=v-j;return (this.sample(i,j)*(1-a)+this.sample(i+1,j)*a)*(1-b)+(this.sample(i,j+1)*(1-a)+this.sample(i+1,j+1)*a)*b;}
  bicubic(x,z){const t=this.src,u=(x-t.x0)/t.step,v=(z-t.z0)/t.step,i=Math.floor(u),j=Math.floor(v),a=u-i,b=v-j;
    const w=s=>[(-s*s*s+3*s*s-3*s+1)/6,(3*s*s*s-6*s*s+4)/6,(-3*s*s*s+3*s*s+3*s+1)/6,s*s*s/6],p=w(a),q=w(b);let r=0;for(let m=0;m<4;m++)for(let n=0;n<4;n++)r+=q[m]*p[n]*this.sample(i+n-1,j+m-1);return r;}
  // Matches the rendered triangles exactly, so feet and road edges never float.
  height(x,z){
    if(!this.inFine(x,z))return this.bilinear(x,z);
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
  meshes(data){
    const group=new THREE.Group(),green=data.land.filter(l=>l.type!=='pitch'&&l.type!=='water').map(l=>({...l,box:this.bounds(l.points,0)}));
    const tone={wood:'#78895f',forest:'#7b8c62',scrub:'#87966c',shrubbery:'#81925f',grass:'#8fa268',park:'#8d9f67',base:'#929f74',far:'#8d9c78',mist:'#f4f5f1'};
    const col=Object.fromEntries(Object.entries(tone).map(([k,v])=>[k,new THREE.Color(v)]));
    // Beyond the campus the ground fades to the page colour, so the model has no hard edge.
    const out=new THREE.Color(),fade=(x,z)=>{const d=Math.max(Math.abs(x)-760,Math.abs(z)-1300,0);return out.copy(col.far).lerp(col.mist,Math.min(1,d/620));};
    const build=(nx,nz,at,skip,shade)=>{const p=new Float32Array(nx*nz*3),c=new Float32Array(nx*nz*3),idx=[];
      for(let j=0;j<nz;j++)for(let i=0;i<nx;i++){const k=(j*nx+i)*3,[x,y,z]=at(i,j),s=shade(x,z);p[k]=x;p[k+1]=y;p[k+2]=z;c[k]=s.r;c[k+1]=s.g;c[k+2]=s.b;}
      for(let j=0;j<nz-1;j++)for(let i=0;i<nx-1;i++){if(skip(i,j))continue;const a=j*nx+i;idx.push(a,a+nx,a+1,a+1,a+nx,a+nx+1);}
      const g=new THREE.BufferGeometry();g.setAttribute('position',new THREE.BufferAttribute(p,3));g.setAttribute('color',new THREE.BufferAttribute(c,3));g.setAttribute('pat',new THREE.BufferAttribute(new Float32Array(nx*nz).fill(PAT.grass),1));g.setIndex(idx);g.computeVertexNormals();
      const m=new THREE.Mesh(g,kitMaterial);m.receiveShadow=true;group.add(m);return m;};
    build(NX,NZ,(i,j)=>[X0+i*STEP,this.h[j*NX+i],Z0+j*STEP],()=>false,(x,z)=>{let hit=null;for(const l of green)if(x>=l.box[0]&&x<=l.box[2]&&z>=l.box[1]&&z<=l.box[3]&&inside(x,z,l.points))hit=l.type;if(hit)return col[hit]||col.base;return data.boundary.some(b=>inside(x,z,b))?col.base:fade(x,z);});
    const t=this.src,ia=(X0-t.x0)/t.step,ib=ia+(NX-1)*STEP/t.step,ja=(Z0-t.z0)/t.step,jb=ja+(NZ-1)*STEP/t.step;
    build(t.nx,t.nz,(i,j)=>[t.x0+i*t.step,this.sample(i,j),t.z0+j*t.step],(i,j)=>i>=ia&&i<ib&&j>=ja&&j<jb,(x,z)=>fade(x,z));
    return group;
  }
}
export {Kit};
