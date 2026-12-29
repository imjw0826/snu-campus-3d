import * as THREE from 'three';
import {Kit,PAT,inside,random} from './mesh-kit.js?v=20261229-a';
import {lampLit} from './surface.js?v=20261229-a';
import {roadWidth} from './ground.js?v=20261229-a';
import {releaseImage} from './device.js?v=20261229-a';

// 정문 광장, built from the photos in research/reference/gate. Sizes are read
// off photos and aerial views, so they are estimates.
// Local frame: u to the west along the gate, y up, d to the north (the city).
const STEEL='#e3e3dd',INK='#73777a';
const canvas=(w,h,draw)=>{const c=document.createElement('canvas');c.width=w;c.height=h;draw(c.getContext('2d'));const t=releaseImage(new THREE.CanvasTexture(c));t.colorSpace=THREE.SRGBColorSpace;t.anisotropy=8;return t;};
// Riveted plate, 1.8 m long: upper half for the 1.5 m faces, lower half for the 0.5 m ones.
const plate=()=>{const t=canvas(1024,512,x=>{
  const rnd=random(5);x.fillStyle=STEEL;x.fillRect(0,0,1024,512);
  for(let i=0;i<260;i++){x.fillStyle=`rgba(${rnd()<.5?'90,92,88':'236,236,230'},${.02+rnd()*.04})`;x.fillRect(rnd()*1024,rnd()*512,20+rnd()*160,1+rnd()*4);}
  for(const [y0,h] of [[0,1.5],[256,.5]]){
    const sy=256/h,sx=1024/1.8,rivet=(a,b)=>{const X=a*sx,Y=y0+b*sy,rx=.021*sx,ry=.021*sy;x.fillStyle='rgba(66,68,66,.5)';x.beginPath();x.ellipse(X+rx*.35,Y+ry*.35,rx*1.15,ry*1.15,0,0,7);x.fill();x.fillStyle='#e2e3de';x.beginPath();x.ellipse(X,Y,rx*.8,ry*.8,0,0,7);x.fill();};
    x.fillStyle='rgba(105,107,104,.6)';x.fillRect(1022,y0,4,256);x.fillRect(0,y0,2,256);x.fillRect(0,y0,1024,.012*sy);x.fillRect(0,y0+256-.012*sy,1024,.012*sy);
    for(let i=0;i<14;i++)for(const b of [.06,h-.06])rivet((i+.5)*1.8/14,b);
    const n=Math.round((h-.12)/.13);for(let i=1;i<n;i++)for(const a of [.05,1.75])rivet(a,.06+(h-.12)*i/n);
  }});t.wrapS=THREE.RepeatWrapping;return t;};
class Plates {
  constructor(P){this.P=P;this.p=[];this.n=[];this.uv=[];this.i=[];}
  // Corners a,b run along the member, d,c along its far edge.
  quad(a,b,c,d,out,wide,tone=1){const q=[a,b,c,d].map(v=>this.P(...v)),V=(s,t)=>s.map((e,k)=>t[k]-e),e=V(q[0],q[1]),f=V(q[0],q[3]);let n=[e[1]*f[2]-e[2]*f[1],e[2]*f[0]-e[0]*f[2],e[0]*f[1]-e[1]*f[0]];const l=Math.hypot(...n)||1,o=this.P(0,0,0),w=V(o,this.P(...out)),back=n[0]*w[0]+n[1]*w[1]+n[2]*w[2]<0;n=n.map(v=>v/l*(back?-1:1));
    const s=this.p.length/3,len=v=>Math.hypot(...v),L=[0,len(e),0,0];const along=(r)=>{const g=V(q[0],q[r]);return (g[0]*e[0]+g[1]*e[1]+g[2]*e[2])/(len(e)||1)/1.8;},[v0,v1]=wide?[.502,.998]:[.002,.498];
    q.forEach((v,k)=>{this.p.push(...v);this.n.push(...n);this.uv.push(along(k),k<2?v0:v1);});back?this.i.push(s,s+2,s+1,s,s+3,s+2):this.i.push(s,s+1,s+2,s,s+2,s+3);}
  box(u0,u1,y0,y1,d0,d1,axis){
    const C=(i,j,k)=>[i?u1:u0,j?y1:y0,k?d1:d0],size=[u1-u0,y1-y0,d1-d0];
    for(let a=0;a<3;a++)for(const s of [0,1]){const [b,c]=[0,1,2].filter(v=>v!==a),m=axis===b?b:axis===c?c:size[b]>size[c]?b:c,o=m===b?c:b,at=(i,j)=>{const v=[0,0,0];v[a]=s;v[m]=i;v[o]=j;return C(...v);},out=[0,0,0];out[a]=s?1:-1;this.quad(at(0,0),at(1,0),at(1,1),at(0,1),out,size[o]>.8);}
  }
  // A ㅅ plate: chevron with outer half span W and height H, `t` deep, cut back by `inset` on both edges.
  chevron(W,H,t,d0,d1,inset=0){
    const l=Math.hypot(W,H),sin=H/l,cos=W/l,a=inset,b=t-inset,O=[W-a/sin,H-a/cos],I=[W-b/sin,H-b/cos];
    for(const s of [-1,1]){const q=(r,d)=>[[s*r[0],0,d],[0,r[1],d]],n=[s*sin,cos,0];
      for(const [d,e] of [[d0,-1],[d1,1]]){const [o0,o1]=q(O,d),[i0,i1]=q(I,d);this.quad(o0,o1,i1,i0,[0,0,e],true);}
      {const [x0,x1]=q(O,d0),[y0,y1]=q(O,d1);this.quad(x0,x1,y1,y0,n,false);}{const [x0,x1]=q(I,d0),[y0,y1]=q(I,d1);this.quad(x0,x1,y1,y0,n.map(v=>-v),false);}}
  }
  mesh(){const g=new THREE.BufferGeometry();g.setAttribute('position',new THREE.Float32BufferAttribute(this.p,3));g.setAttribute('normal',new THREE.Float32BufferAttribute(this.n,3));g.setAttribute('uv',new THREE.Float32BufferAttribute(this.uv,2));g.setIndex(this.i);const m=new THREE.Mesh(g,lampLit(new THREE.MeshStandardMaterial({map:plate(),roughness:.62,metalness:.08})));m.castShadow=m.receiveShadow=true;return m;}
}
// Dark granite inlay: shield, open book with VERI TAS · LUX MEA, laurel.
const emblem=()=>canvas(1024,1024,x=>{
  x.translate(512,512);x.fillStyle=x.strokeStyle=INK;
  const leaf=(a,b,r,l,w)=>{x.save();x.translate(a,b);x.rotate(r);x.beginPath();x.ellipse(l/2,0,l/2,w/2,0,0,7);x.fill();x.restore();};
  for(const s of [-1,1]){x.lineWidth=9;x.beginPath();for(let i=0;i<=40;i++){const a=Math.PI/2+s*(.1+i/40*2.55);x.lineTo(Math.cos(a)*405,Math.sin(a)*405);}x.stroke();
    for(let i=1;i<14;i++){const a=Math.PI/2+s*(.1+i/14*2.55),c=Math.cos(a)*405,d=Math.sin(a)*405,t=a+s*Math.PI/2;for(const o of [-1,1])leaf(c,d,t+o*.55,92-i*1.5,34);}leaf(Math.cos(Math.PI/2+s*2.65)*405,Math.sin(Math.PI/2+s*2.65)*405,Math.PI/2+s*2.65+s*Math.PI/2,90,32);}
  x.lineWidth=20;x.beginPath();x.moveTo(-170,-330);x.lineTo(170,-330);x.lineTo(170,-170);x.quadraticCurveTo(165,-30,0,40);x.quadraticCurveTo(-165,-30,-170,-170);x.closePath();x.fill();
  x.strokeStyle='#e4e3de';x.lineWidth=26;x.lineJoin='miter';x.beginPath();x.moveTo(-105,-60);x.lineTo(-25,-190);x.lineTo(60,-60);x.stroke();x.beginPath();x.moveTo(20,-275);x.lineTo(75,-275);x.lineTo(75,-60);x.moveTo(75,-215);x.lineTo(125,-215);x.moveTo(75,-160);x.lineTo(125,-160);x.stroke();
  for(const s of [-1,1]){x.save();x.transform(1,s*-.16,0,1,s*140,130);x.fillStyle=INK;x.fillRect(-132,-95,264,215);x.fillStyle='#ecebe6';x.font='800 92px system-ui, sans-serif';x.textAlign='center';x.textBaseline='middle';const w=s<0?['VERI','TAS']:['LUX','MEA'];x.fillText(w[0],0,-38,236);x.fillText(w[1],0,64,236);x.restore();}
});
export function buildGate(data,terrain,place){
  const lamps=[];
  const p=data.gate.points,mid=(a,b)=>[(a[0]+b[0])/2,(a[1]+b[1])/2],b=mid(p[0],p[3]),a=mid(p[1],p[2]),w=Math.hypot(b[0]-a[0],b[1]-a[1]),ux=(b[0]-a[0])/w,uz=(b[1]-a[1])/w,c=mid(a,b),g=terrain.height(...c)+.07;
  const XZ=(u,d)=>[c[0]+ux*u-uz*d,c[1]+uz*u+ux*d],P=(u,y,d)=>{const q=XZ(u,d);return [q[0],g+y,q[1]];},h=(u,d)=>terrain.height(...XZ(u,d)),plaza=data.streets.find(r=>r.area&&inside(...c,r.points))?.points||[],on=(u,d)=>inside(...XZ(u,d),plaza);
  const group=new THREE.Group(),k=new Kit(),solids=[],solid=(u,d,r)=>solids.push([...XZ(u,d),r]);
  // The gate
  const s=new Plates(P),W=9.05,H=9.75,T=1.5,l=Math.hypot(W,H),cos=W/l,sin=H/l;
  for(const e of [-1,1]){const at=(x0,x1)=>e>0?[x0,x1]:[-x1,-x0];s.chevron(W,H,T,...at(1.6,2.1));s.chevron(W,H,T,...at(.58,1.12));s.chevron(W,H,T,...at(1.12,1.6),.34);
    for(const o of [-1,1])for(let q=.5;q<l-.4;q+=.45){const u=o*(W-q*cos),y=q*sin;if(o>0&&u>7.4)continue;const i=.1;k.beam(P(u-o*i*sin,y-i*cos,e*1.12),P(u-o*i*sin,y-i*cos,e*1.6),.06,'#a9aca8');}
    s.box(7.65,9,0,16.2,...at(1.05,1.55),1);s.box(5.05,7.65,15.05,16.2,...at(1.05,1.55),0);
    for(const y of [13.15,11.4])s.box(9,10,y,y+.95,...at(1.05,1.55),0);}
  s.box(5.05,5.55,15.05,16.2,-1.05,1.05,2);s.box(7.75,8.2,15.35,15.95,-1.05,1.05,2);
  for(const y of [13.15,11.4]){s.box(9.5,10,y,y+.95,-1.05,1.05,2);s.box(7.75,8.2,y+.1,y+.7,-1.05,1.05,2);}
  for(const [o,q] of [[1,.12],[-1,.12],[1,.5],[-1,.5],[1,.86],[-1,.86]]){const u=o*W*q*.98,y=H*(1-q)-.7*1.35;s.box(u-.3,u+.3,y-.3,y+.3,-.58,.58,2);}
  k.beam(P(8.3,16.2,1.3),P(8.3,17.1,1.3),.05,'#8b8f8e');group.add(s.mesh());
  for(const o of [-1,1])for(const d of [-1.9,-.9,.9,1.9])for(const u of [7.6,8.5])solid(o*u,d,.55);
  // Concealed amber strips in the folded channels, estimated from a1.jpg.
  for(const side of [-1,1]){
    for(const hand of [-1,1]){
      const groove=t=>P(hand*(W*(1-t)-.43*sin),H*t-.43*cos,side*1.37);
      k.beam(groove(.087),groove(.94),.055,'#e1c098',PAT.lamp);
    }
    for(const [x,y,w] of [[6.61,15.11,1.96],[9.27,13.21,.5],[9.27,11.46,.5]])
      k.beam(P(x-w/2,y,side*.98),P(x+w/2,y,side*.98),.085,'#e5ca9f',PAT.lamp);
  }
  // Ground: thin dark lines, leaves, pool, emblem
  const strip=(u0,u1,d,t,color,lift=.085)=>{for(let u=u0;u<u1;u+=1.5)if(on(u,d)&&on(u+1.5,d))terrain.drape(k,[XZ(u,d-t/2),XZ(u+1.5,d-t/2),XZ(u+1.5,d+t/2),XZ(u,d+t/2)],lift,color,0);};
  const wet=(u,d)=>d<-22&&d>-41&&Math.abs(u)<4.8-(-23-d)*.27||Math.hypot(u,d+14.4)<6.2;
  for(const side of [-1,1])for(let d=4;d<40;d+=1.2){
    const u=side*5.85;
    if(!on(u,d)||!on(u,d+1.2)||(side>0&&d>22&&d<35))continue;
    for(const [w,ink,lift] of [[.32,'#757771',.10],[.17,'#363d3c',.106]])
      terrain.drape(k,[XZ(u-w/2,d),XZ(u+w/2,d),XZ(u+w/2,d+1.18),XZ(u-w/2,d+1.18)],lift,ink,0);
    if(Math.round((d-4)/1.2)%4===0)
      terrain.drape(k,[XZ(u-.07,d),XZ(u+.07,d),XZ(u+.07,d+.45),XZ(u-.07,d+.45)],.112,'#e8dabe',PAT.lamp);
  }
  for(let d=-68;d<42;d+=12.4){strip(-24,20,d,.28,'#8d8f8d');}
  for(let d=-9;d<13;d+=2.2)for(const [u0,u1] of [[-15,-3],[4,14]])strip(u0,u1,d,.14,'#a3a4a1');
  const rnd=random(19),leaf=(u,d,r,q=1.3)=>{const m=8,o=[];for(let i=0;i<m;i++){const t=i/m*Math.PI*2,x=Math.cos(t)*q/2,z=Math.sin(t)*q*.17*(1-.3*Math.cos(t));o.push(XZ(u+x*Math.cos(r)-z*Math.sin(r),d+x*Math.sin(r)+z*Math.cos(r)));}if(o.every(v=>inside(...v,plaza)))terrain.drape(k,o,.09,INK,0);};
  for(let i=0;i<75;i++){const u=rnd()*40-23,d=rnd()*84-62;if(on(u,d)&&!wet(u,d)&&!(Math.abs(d)<3&&Math.abs(u)<11))leaf(u,d,rnd()*6.28,.9+rnd()*.7);}
  const poly=(q,lift,color,pat)=>{for(let i=1;i<q.length-1;i++)terrain.drape(k,[XZ(...q[0]),XZ(...q[i]),XZ(...q[i+1])],lift,color,pat);};
  poly([[-4.35,-22.85],[4.35,-22.85],[0,-39.8]],.095,'#3a3e40',0);poly([[-4.2,-23],[4.2,-23],[0,-39.5]],.105,'#7d8182',PAT.stone);poly([[-3.7,-23.4],[3.7,-23.4],[.5,-35.9],[-.5,-35.9]],.115,'#1d2427',0);
  {const n=12,S=12.4,pos=[],uv=[],idx=[],nor=[];for(let j=0;j<=n;j++)for(let i=0;i<=n;i++){const u=(i/n-.5)*S,d=(j/n-.5)*S-14.4,q=XZ(u,d);pos.push(q[0],terrain.height(...q)+.095,q[1]);nor.push(0,1,0);uv.push(1-i/n,1-j/n);if(i&&j){const v=j*(n+1)+i;idx.push(v,v-1,v-n-2,v,v-n-2,v-n-1);}}
    const G=new THREE.BufferGeometry();G.setAttribute('position',new THREE.Float32BufferAttribute(pos,3));G.setAttribute('normal',new THREE.Float32BufferAttribute(nor,3));G.setAttribute('uv',new THREE.Float32BufferAttribute(uv.map((v,i)=>i%2?1-v:1-v),2));G.setIndex(idx);
    const ink=emblem();ink.premultiplyAlpha=true;const m=new THREE.Mesh(G,new THREE.MeshStandardMaterial({map:ink,transparent:true,premultipliedAlpha:true,roughness:.8,side:THREE.DoubleSide}));m.receiveShadow=true;group.add(m);}
  // Granite blocks round both feet, seats, lamps
  const stone='#c9c8c2',block=(u,d,r=0)=>{const q=XZ(u,d),y=terrain.height(...q);k.box(q[0],y,q[1],.42,.8,.42,stone,PAT.concrete,r);solid(u,d,.3);};
  for(const o of [-1,1])for(const [u,d] of [[5.6,3.2],[6.9,3.7],[8.2,3.7],[9.9,3.7],[10.9,3.4],[10.9,1.2],[11.2,-.6],[10.9,-3.2],[9.6,-3.6],[7.6,-3.6],[6,-3.2]])block(o*u,d,.12);
  for(const [u,d,r] of [[3,20.7,.1]]){const q=XZ(u,d),y=terrain.height(...q),A=Math.atan2(-uz,ux)+r;leaf(u,d-.1,Math.PI/2-r,2.3);k.box(q[0],y,q[1],.95,.62,.8,stone,PAT.concrete,A);k.box(q[0]-Math.sin(A)*.28,y+.62,q[1]-Math.cos(A)*.28,.95,1.05,.24,stone,PAT.concrete,A);solid(u,d,.6);}
  const lamp=(x,z,dir)=>{const y=terrain.height(x,z),e=Math.cos(dir),f=Math.sin(dir);k.cylinder(x,y,z,.17,.17,.25,'#3c454c',0,8);k.beam([x,y,z],[x,y+7.2,z],.16,'#3c454c');k.beam([x-e*1.05,y+7.2,z-f*1.05],[x+e*1.05,y+7.2,z+f*1.05],.2,'#3c454c',0,.09);solids.push([x,z,.25]);for(const s of [-1,1])k.box(x+e*s*.8,y+7.13,z+f*s*.8,.34,.05,.16,'#fbf5e2',PAT.lamp,-dir);lamps.push([x,y+7,z,24]);};
  for(const [x,z] of [[-553.8,-938],[-551.6,-915.5],[-530.5,-873.5],[-524,-950],[-525.6,-933],[-522,-917.5],[-520.3,-898],[-518,-878]])lamp(x,z,Math.atan2(uz,ux));
  // The low wall along the east side; its top falls towards the south.
  {const A=[-522.1,-952],B=[-517.6,-896],L=Math.hypot(B[0]-A[0],B[1]-A[1]),e=[(B[0]-A[0])/L,(B[1]-A[1])/L],n=[-e[1],e[0]],N=28,q=(t,o,y)=>{const x=A[0]+e[0]*L*t+n[0]*o,z=A[1]+e[1]*L*t+n[1]*o;return [x,terrain.height(A[0]+e[0]*L*t+n[0]*.2,A[1]+e[1]*L*t+n[1]*.2)+y,z];},top=t=>2.05-1.15*t,col='#cdc9be';
    for(let i=0;i<N;i++){const s0=i/N,s1=(i+1)/N;k.face([q(s0,.25,-.4),q(s1,.25,-.4),q(s1,.02,top(s1)),q(s0,.02,top(s0))],col,PAT.concrete,[n[0],0,n[1]]);k.face([q(s0,-.6,-.6),q(s1,-.6,-.6),q(s1,-.4,top(s1)),q(s0,-.4,top(s0))],col,PAT.concrete,[-n[0],0,-n[1]]);k.face([q(s0,.02,top(s0)),q(s1,.02,top(s1)),q(s1,-.4,top(s1)),q(s0,-.4,top(s0))],col,PAT.concrete,[0,1,0]);const v=q(s0+.5/N,-.1,0);solids.push([v[0],v[2],1.01]);}
    for(const t of [0,1])k.face([q(t,.25,-.4),q(t,.02,top(t)),q(t,-.4,top(t)),q(t,-.6,-.6)],col,PAT.concrete,[e[0]*(t?1:-1),0,e[1]*(t?1:-1)]);
    const m=new THREE.Mesh(new THREE.PlaneGeometry(9,.72),new THREE.MeshStandardMaterial({map:canvas(1024,82,x=>{x.fillStyle='#8f8b80';x.font='600 58px Georgia, serif';x.textBaseline='middle';x.textAlign='center';x.fillText('SEOUL NATIONAL UNIVERSITY',512,43,1010);}),transparent:true,roughness:.9}));const v=q(.11,.2,1.15);m.position.set(v[0]+n[0]*.02,v[1],v[2]+n[1]*.02);m.rotation.y=Math.atan2(n[0],n[1]);group.add(m);}
  // Pine on its blue-grey plinth at the north-west corner
  {const [u,d]=[6.4,29.2],r=(a,b,lift,color,pat)=>poly([[u-a,d-b],[u+a,d-b],[u+a,d+b],[u-a,d+b]],lift,color,pat);r(5.4,4.7,.09,'#66753f',PAT.grass);r(4,3.4,.11,'#7f909c',PAT.stone);const q=XZ(u,d);place('pine',...q,1.45);solids.push([...q,.45]);}
  for(const [x,z] of [[-525.2,-929],[-523.8,-908.5]]){place('zelkova',x,z,.42);solids.push([x,z,.25]);}
  // Guide lines in the lanes that leave the campus
  const road=data.streets.find(r=>r.lanes===4&&r.points.some(q=>Math.hypot(q[0]-c[0],q[1]-c[1])<25));
  if(road){const half=roadWidth(road)/2,q=road.points;for(const [o,color] of [[.72,'#c98a93'],[.36,'#4f9cc4']])for(let i=1;i<q.length;i++){const e=q[i-1],f=q[i],m=Math.hypot(f[0]-e[0],f[1]-e[1]),n=[(f[1]-e[1])/m,-(f[0]-e[0])/m],v=(t,s)=>[e[0]+(f[0]-e[0])*t+n[0]*(half*o+s),e[1]+(f[1]-e[1])*t+n[1]*(half*o+s)];terrain.drape(k,[v(0,-.2),v(1,-.2),v(1,.2),v(0,.2)],.052,color,0);}
    for(let i=1;i<q.length;i++){const e=q[i-1],f=q[i],m=Math.hypot(f[0]-e[0],f[1]-e[1]),n=[(f[1]-e[1])/m,-(f[0]-e[0])/m];for(let t=0;t<m;t+=2){const v=(t,o)=>[e[0]+(f[0]-e[0])*Math.min(1,t/m)+n[0]*(half+o),e[1]+(f[1]-e[1])*Math.min(1,t/m)+n[1]*(half+o)],z=v(t,0)[1];if(z>-957&&z<-862)terrain.drape(k,[v(t,.2),v(t+2,.2),v(t+2,4.5),v(t,4.5)],.06,'#dfddd6',PAT.panel);}}}
  group.add(k.mesh());// Lights at its feet wash the gate after dark; their places are estimated.
  for(const [u,d] of [[-7,-5],[7,-5],[0,7],[9,6]]){const x=c[0]+ux*u-uz*d,z=c[1]+uz*u+ux*d;lamps.push([x,terrain.height(x,z)+3.2,z,20]);}
  return {group,solids,plaza,lamps,at:{x:c[0],z:c[1],ux,uz}};
}
