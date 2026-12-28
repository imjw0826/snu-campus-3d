import { lite, releaseImage } from './device.js?v=20261228-a';
import * as THREE from 'three';

// Ground model from a public DEM (see campus.terrain.source). The grid is a
// regular 10 m lattice; every cell is split along the same diagonal as the
// mesh, so heightAt() returns exactly the rendered surface and roads, trees
// and buildings can be placed on it without floating or sinking.
const LAND_COLORS={residential:'#b4afa5',industrial:'#aeaaa1',construction:'#b9a88c',wood:'#4c7040',forest:'#4c7040',scrub:'#677f42',rock:'#a9a59b',sand:'#d8c9a3',grass:'#7b9148',park:'#7d934d',garden:'#758d47',stadium:'#9a9c96',track:'#b4553f',pitch:'#5e9a4a',parking:'#8a8c8d',water:'#5f8fa6'};
// Ground under each vegetation class: forest floor, park lawn, scrub, town.
const VEG_GROUND=['#7f8f52','#4a6536','#798f4a','#5d763c','#b0aba1','#4e6a3a'];

function decode(base64){
  const bytes=Uint8Array.from(atob(base64),c=>c.charCodeAt(0));
  const view=new DataView(bytes.buffer),out=new Uint16Array(bytes.length/2);
  for(let i=0;i<out.length;i++)out[i]=view.getUint16(i*2,true);
  return out;
}
function inside([x,z],polygon){
  let result=false;
  for(let i=0,j=polygon.length-1;i<polygon.length;j=i++){
    const [ax,az]=polygon[i],[bx,bz]=polygon[j];
    if((az>z)!==(bz>z)&&x<(bx-ax)*(z-az)/(bz-az)+ax)result=!result;
  }
  return result;
}

export class Terrain {
  constructor(t){
    Object.assign(this,{x0:t.x0,z0:t.z0,step:t.step,cols:t.cols,rows:t.rows});
    const raw=decode(t.data);this.h=new Float32Array(raw.length);
    for(let i=0;i<raw.length;i++)this.h[i]=t.datum+raw[i]*t.scale;
    this.width=(this.cols-1)*this.step;this.depth=(this.rows-1)*this.step;
    let sum=0;for(const v of this.h)sum+=v;this.mean=sum/this.h.length;
    this.floor=t.datum-25;
  }
  contains(x,z){return x>=this.x0&&x<=this.x0+this.width&&z>=this.z0&&z<=this.z0+this.depth}
  heightAt(x,z){
    const gx=THREE.MathUtils.clamp((x-this.x0)/this.step,0,this.cols-1.0001),gz=THREE.MathUtils.clamp((z-this.z0)/this.step,0,this.rows-1.0001);
    const i=Math.floor(gx),j=Math.floor(gz),fx=gx-i,fz=gz-j,c=this.cols,h=this.h;
    const a=h[j*c+i],b=h[j*c+i+1],cc=h[(j+1)*c+i],d=h[(j+1)*c+i+1];
    return fx>=fz?a+(b-a)*fx+(d-b)*fz:a+(cc-a)*fz+(d-cc)*fx;
  }
  // Ground along a building outline, sampled every 3 m. On level ground the
  // building stands on the median; on a slope it is set into the hill towards the
  // downhill side, like the campus buildings that open onto two levels: the
  // uphill walls hold back the hillside and the foundation shows below.
  footing(ring){
    const samples=[];
    for(let k=1;k<ring.length;k++){
      const [ax,az]=ring[k-1],[bx,bz]=ring[k],n=Math.max(1,Math.ceil(Math.hypot(bx-ax,bz-az)/3));
      for(let s=0;s<n;s++)samples.push(this.heightAt(ax+(bx-ax)*s/n,az+(bz-az)*s/n));
    }
    samples.sort((p,q)=>p-q);const low=samples[0],high=samples.at(-1),q=Math.max(.2,.5-Math.max(0,high-low-3)/30);
    return {base:samples[Math.floor((samples.length-1)*q)],low,high};
  }
  // Grid points inside a footprint are cut down to the floor level, so the
  // hillside never shows through a roof.
  excavate(buildings,keep){
    for(const b of buildings){
      if(b.base===undefined)continue;
      const xs=b.footprint.map(p=>p[0]),zs=b.footprint.map(p=>p[1]);
      const i0=Math.max(0,Math.floor((Math.min(...xs)-this.x0)/this.step)),i1=Math.min(this.cols-1,Math.ceil((Math.max(...xs)-this.x0)/this.step));
      const j0=Math.max(0,Math.floor((Math.min(...zs)-this.z0)/this.step)),j1=Math.min(this.rows-1,Math.ceil((Math.max(...zs)-this.z0)/this.step));
      for(let j=j0;j<=j1;j++)for(let i=i0;i<=i1;i++){
        const p=[this.x0+i*this.step,this.z0+j*this.step],k=j*this.cols+i;
        if(keep&&p[0]>=keep.x0&&p[0]<=keep.x1&&p[1]>=keep.z0&&p[1]<=keep.z1)continue;
        if(inside(p,b.footprint)&&this.h[k]>b.base)this.h[k]=b.base;
      }
    }
  }
  landTexture(data,renderer){
    const cw=lite?1024:2048,ch=Math.round(cw*this.depth/this.width);
    const canvas=document.createElement('canvas');canvas.width=cw;canvas.height=ch;
    const ctx=canvas.getContext('2d'),sx=cw/this.width,sz=ch/this.depth;
    const path=points=>{ctx.beginPath();points.forEach(([x,z],i)=>ctx[i?'lineTo':'moveTo']((x-this.x0)*sx,(z-this.z0)*sz));ctx.closePath();};
    const line=points=>{ctx.beginPath();points.forEach(([x,z],i)=>ctx[i?'lineTo':'moveTo']((x-this.x0)*sx,(z-this.z0)*sz));};
    ctx.fillStyle=VEG_GROUND[0];ctx.fillRect(0,0,cw,ch);
    // Vegetation raster: forest floor on the hills, town beyond the campus.
    const v=data.vegetation;
    if(v){const cells=Uint8Array.from(atob(v.data),c=>c.charCodeAt(0));
      // Paint one pixel per 10 m cell, then scale it up smoothed so the
      // forest edge is soft rather than stepped.
      const small=document.createElement('canvas');small.width=v.cols;small.height=v.rows;
      const sctx=small.getContext('2d'),img=sctx.createImageData(v.cols,v.rows);
      const rgb=VEG_GROUND.map(h=>[1,3,5].map(k=>parseInt(h.slice(k,k+2),16)));
      for(let k=0;k<cells.length;k++){const c=rgb[cells[k]]||rgb[0];img.data.set([c[0],c[1],c[2],255],k*4);}
      sctx.putImageData(img,0,0);ctx.imageSmoothingEnabled=true;ctx.imageSmoothingQuality='high';
      ctx.drawImage(small,(v.x0-v.step/2-this.x0)*sx,(v.z0-v.step/2-this.z0)*sz,v.cols*v.step*sx,v.rows*v.step*sz);}
    for(const l of data.land){if(l.points.length<4)continue;path(l.points);ctx.fillStyle=LAND_COLORS[l.type]||'#a6b88f';ctx.fill();
      if(l.type==='pitch'){ctx.strokeStyle='rgba(245,247,238,.85)';ctx.lineWidth=Math.max(1,sx*.5);ctx.stroke();}
      if(l.type==='parking'){ctx.strokeStyle='#b9bab6';ctx.lineWidth=Math.max(1,sx*.6);ctx.stroke();}}
    for(const w of data.waterways||[]){if(w.tunnel)continue;line(w.points);ctx.strokeStyle='#5f8fa6';ctx.lineCap='round';ctx.lineWidth=Math.max(2,sx*(w.type==='river'?12:w.type==='canal'?8:3));ctx.stroke();}
    // Fine mottling so lawns and forest floor don't read as flat paint.
    let seed=7;const r=()=>(seed=(seed*16807)%2147483647)/2147483647;
    for(let n=0;n<cw*ch/40;n++){ctx.fillStyle=r()<.5?'rgba(0,0,0,.05)':'rgba(255,255,255,.05)';ctx.fillRect(r()*cw,r()*ch,1+r()*2,1+r()*2);}
    const texture=releaseImage(new THREE.CanvasTexture(canvas));texture.colorSpace=THREE.SRGBColorSpace;
    texture.anisotropy=renderer.capabilities.getMaxAnisotropy();texture.generateMipmaps=true;
    return texture;
  }
  mesh(texture,hole){
    const {cols,rows,step,x0,z0}=this,pos=new Float32Array(cols*rows*3),uv=new Float32Array(cols*rows*2),index=[];
    for(let j=0;j<rows;j++)for(let i=0;i<cols;i++){
      const k=j*cols+i;pos.set([x0+i*step,this.h[k],z0+j*step],k*3);uv.set([i/(cols-1),1-j/(rows-1)],k*2);
      const covered=hole&&x0+i*step>=hole.x0&&x0+i*step<hole.x1&&z0+j*step>=hole.z0&&z0+j*step<hole.z1;
      if(i<cols-1&&j<rows-1&&!covered){const a=k,b=k+1,c=k+cols,d=k+cols+1;index.push(a,c,d,a,d,b);}
    }
    const g=new THREE.BufferGeometry();g.setAttribute('position',new THREE.BufferAttribute(pos,3));g.setAttribute('uv',new THREE.BufferAttribute(uv,2));g.setIndex(index);g.computeVertexNormals();
    const surface=new THREE.Mesh(g,new THREE.MeshStandardMaterial({map:texture,roughness:1,metalness:0}));surface.receiveShadow=true;
    // Cut faces round the edge: the model reads as a terrain block, not as a
    // surface that ends in mid-air.
    const side=[],edge=[];
    for(let i=0;i<cols;i++)edge.push(i);for(let j=1;j<rows;j++)edge.push(j*cols+cols-1);
    for(let i=cols-2;i>=0;i--)edge.push((rows-1)*cols+i);for(let j=rows-2;j>0;j--)edge.push(j*cols);edge.push(0);
    for(let n=1;n<edge.length;n++){
      const p=edge[n-1],q=edge[n],px=pos[p*3],pz=pos[p*3+2],qx=pos[q*3],qz=pos[q*3+2];
      side.push(px,pos[p*3+1],pz,qx,this.floor,qz,qx,pos[q*3+1],qz, px,pos[p*3+1],pz,px,this.floor,pz,qx,this.floor,qz);
    }
    const sg=new THREE.BufferGeometry();sg.setAttribute('position',new THREE.Float32BufferAttribute(side,3));sg.computeVertexNormals();
    const skirt=new THREE.Mesh(sg,new THREE.MeshStandardMaterial({color:'#b9b2a3',roughness:1,side:THREE.DoubleSide}));
    const group=new THREE.Group();group.add(surface,skirt);return group;
  }
  // Splits a polyline into pieces no longer than `max` metres, dropping parts
  // that leave the terrain block.
  drape(points,max=4){
    const runs=[];let run=[];
    for(let k=0;k<points.length;k++){
      if(k){const [ax,az]=points[k-1],[bx,bz]=points[k],n=Math.max(1,Math.ceil(Math.hypot(bx-ax,bz-az)/max));
        for(let s=1;s<=n;s++){const p=[ax+(bx-ax)*s/n,az+(bz-az)*s/n];if(this.contains(...p))run.push(p);else{if(run.length>1)runs.push(run);run=[];}}}
      else if(this.contains(...points[0]))run.push(points[0]);
    }
    if(run.length>1)runs.push(run);
    return runs;
  }
}
