import * as THREE from 'three';

// Procedural scenery for everything that has no photo-based model: facades for
// mapped buildings, trees, street markings and street furniture. Facades follow
// the mapped outline and floor count; materials and window rhythm are chosen
// from a few typical campus styles, so they read as real buildings without
// claiming to be a survey of each facade.

const signedArea=p=>p.reduce((a,x,i)=>{const y=p[(i+1)%p.length];return a+x[0]*y[1]-y[0]*x[1]},0)/2;
const hash=s=>{let h=2166136261;for(const c of String(s))h=Math.imul(h^c.charCodeAt(0),16777619);return h>>>0;};
const pick=(list,seed)=>list[seed%list.length];
function inside([x,z],polygon){
  let result=false;
  for(let i=0,j=polygon.length-1;i<polygon.length;j=i++){
    const [ax,az]=polygon[i],[bx,bz]=polygon[j];
    if((az>z)!==(bz>z)&&x<(bx-ax)*(z-az)/(bz-az)+ax)result=!result;
  }
  return result;
}
const open=ring=>ring[0][0]===ring.at(-1)[0]&&ring[0][1]===ring.at(-1)[1]?ring.slice(0,-1):ring;

// ---------- building styles ----------
const STYLES={
  brick:   {walls:['#9b6a57','#a47562','#8c5e4d','#a8806b'],spacing:3.0,ww:1.6,wh:1.75,cornice:true},
  concrete:{walls:['#c9c5bb','#bdb8ac','#d2cec4'],spacing:3.4,ribbon:true,wh:1.5,bands:true},
  white:   {walls:['#e3e1db','#dcdcd6','#e8e4da'],spacing:3.4,ww:1.9,wh:1.9,fins:true},
  glass:   {walls:['#6d8794','#5f7b89','#7d95a0'],spacing:1.6,curtain:true},
  residence:{walls:['#e4dccd','#d8cab2','#e9e3d6','#cdbfa8'],spacing:2.8,ww:1.3,wh:1.4,balcony:true},
  shed:    {walls:['#cbc4b4','#b8b2a5','#c2bfb6'],spacing:4.5,ww:1.0,wh:.9},
  town:    {walls:['#d9d1c3','#c8c0b3','#e2ddd3','#b9a998','#cfc6b8'],spacing:3.0,ww:1.4,wh:1.4},
};
export function styleOf(b){
  const name=b.name||'',seed=hash(b.id),floors=Math.max(1,Math.round(b.height/3.6));
  if(b.footprintSource==='link')return 'glass';
  if(floors<=1&&(b.area||0)<120)return 'shed';
  if(/관악사|생활관|기숙사|아파트|교수회관|게스트|하우스|동관|서관|호암/.test(name)||/^9\d\d/.test(b.number||''))return 'residence';
  if(b.context)return floors>=6?'residence':'town';
  if(/연구소|센터|글로벌|첨단|데이터|IT|AI|혁신|컨벤션|라운지/.test(name))return seed%3?'glass':'white';
  return pick(['brick','brick','brick','concrete','concrete','white','glass'],seed>>>3);
}

// A building is merged into one geometry with vertex colours: one draw call,
// one pick target, and the same outline as the mapped footprint.
class Builder{
  constructor(){this.p=[];this.n=[];this.c=[];}
  quad(a,b,c,d,normal,color){ // corners in order around the face
    const col=new THREE.Color(color);
    const e1=new THREE.Vector3().subVectors(b,a),e2=new THREE.Vector3().subVectors(c,a),face=new THREE.Vector3().crossVectors(e1,e2);
    const tri=face.dot(normal)>=0?[a,b,c,a,c,d]:[a,c,b,a,d,c];
    for(const v of tri){this.p.push(v.x,v.y,v.z);this.n.push(normal.x,normal.y,normal.z);this.c.push(col.r,col.g,col.b);}
  }
  // Axis-aligned in the frame (u along the wall, n outward, y up).
  box(origin,u,n,along,up,out,w,h,d,color,faces=6){
    const o=new THREE.Vector3(origin.x+u.x*along+n.x*out,origin.y+up,origin.z+u.z*along+n.z*out);
    const U=u.clone().multiplyScalar(w/2),N=n.clone().multiplyScalar(d/2),H=new THREE.Vector3(0,h,0);
    const P=(su,sn,sh)=>o.clone().addScaledVector(U,su).addScaledVector(N,sn).addScaledVector(H,sh);
    const Y=new THREE.Vector3(0,1,0);
    this.quad(P(-1,1,0),P(1,1,0),P(1,1,1),P(-1,1,1),n,color);
    if(faces<2)return;
    this.quad(P(-1,-1,1),P(1,-1,1),P(1,1,1),P(-1,1,1),Y,color);
    this.quad(P(-1,-1,0),P(-1,1,0),P(-1,1,1),P(-1,-1,1),u.clone().negate(),color);
    this.quad(P(1,-1,0),P(1,1,0),P(1,1,1),P(1,-1,1),u,color);
    if(faces>4)this.quad(P(-1,-1,0),P(1,-1,0),P(1,-1,1),P(-1,-1,1),n.clone().negate(),color);
  }
  add(geometry,color){
    const g=geometry.index?geometry.toNonIndexed():geometry;const p=g.attributes.position,nr=g.attributes.normal,col=new THREE.Color(color);
    for(let i=0;i<p.count;i++){this.p.push(p.getX(i),p.getY(i),p.getZ(i));this.n.push(nr.getX(i),nr.getY(i),nr.getZ(i));this.c.push(col.r,col.g,col.b);}
  }
  geometry(){
    const g=new THREE.BufferGeometry();
    g.setAttribute('position',new THREE.Float32BufferAttribute(this.p,3));
    g.setAttribute('normal',new THREE.Float32BufferAttribute(this.n,3));
    g.setAttribute('color',new THREE.Float32BufferAttribute(this.c,3));
    return g;
  }
}

function shapeOf(points,holes=[]){
  const shape=new THREE.Shape(points.map(([x,z])=>new THREE.Vector2(x,-z)));
  holes.forEach(p=>shape.holes.push(new THREE.Path(p.map(([x,z])=>new THREE.Vector2(x,-z)))));
  return shape;
}
function extrude(points,holes,height,y){
  const g=new THREE.ExtrudeGeometry(shapeOf(points,holes),{depth:height,bevelEnabled:false,steps:1});g.rotateX(-Math.PI/2);g.translate(0,y,0);return g;
}
function cap(points,holes,y){const g=new THREE.ShapeGeometry(shapeOf(points,holes));g.rotateX(-Math.PI/2);g.translate(0,y,0);return g;}

export const buildingMaterial=new THREE.MeshStandardMaterial({vertexColors:true,roughness:.86,metalness:.02});

export function genericBuilding(b,sink){
  const style=styleOf(b),S=STYLES[style],seed=hash(b.id);
  const wall=pick(S.walls,seed>>>5),height=b.height,floors=Math.max(1,Math.round(height/3.6)),fh=height/floors,base=b.base;
  const trim=new THREE.Color(wall).offsetHSL(0,-.04,style==='glass'?.18:.07).getStyle();
  const glass=pick(['#4d6b7a','#56778a','#5d7d8c','#47677a'],seed>>>9);
  const roof=style==='shed'||style==='town'?pick(['#8d8f8c','#a3a29c','#7a6a5e'],seed>>>4):pick(['#8ea493','#9fa7a1','#a9aba7','#7f9b88'],seed>>>4);
  const B=new Builder();
  // walls and roof
  const body=extrude(b.footprint,b.holes,height,base);
  const pos=body.attributes.position,nrm=body.attributes.normal;
  for(let i=0;i<pos.count;i++){const up=Math.abs(nrm.getY(i))>.9;const c=new THREE.Color(up?roof:wall);B.p.push(pos.getX(i),pos.getY(i),pos.getZ(i));B.n.push(nrm.getX(i),nrm.getY(i),nrm.getZ(i));B.c.push(c.r,c.g,c.b);}
  if(sink>.05)B.add(extrude(b.footprint,b.holes,sink,base-sink),'#a9a59b');
  const rings=[b.footprint,...b.holes];let longest=null;
  rings.forEach((ring,ri)=>{
    const pts=open(ring);const sign=signedArea(pts)>0?1:-1;
    for(let i=0;i<pts.length;i++){
      const a=pts[i],c=pts[(i+1)%pts.length],dx=c[0]-a[0],dz=c[1]-a[1],len=Math.hypot(dx,dz);if(len<1.2)continue;
      const u=new THREE.Vector3(dx/len,0,dz/len),n=new THREE.Vector3(sign*dz/len,0,-sign*dx/len);if(ri>0)n.negate();
      const origin=new THREE.Vector3(a[0],base,a[1]);
      if(ri===0&&(!longest||len>longest.len))longest={origin,u,n,len};
      // parapet / cornice
      if(style!=='shed'&&style!=='town'||floors>1)B.box(origin,u,n,len/2,height,-.15,len+.3,S.cornice?.75:.9,.35,trim,5);
      if(style==='shed'){if(len>4)B.box(origin,u,n,len/2,fh*.45,.04,Math.min(S.ww,len*.3),S.wh,.08,glass,1);continue;}
      if(S.curtain){
        for(let t=0;t<=len;t+=S.spacing)B.box(origin,u,n,Math.min(t,len),0,.06,.12,height,.12,trim,5);
        for(let f=1;f<floors;f++)B.box(origin,u,n,len/2,f*fh-.25,.05,len,.5,.1,'#55707c',5);
        B.box(origin,u,n,len/2,0,.02,len-.1,height,.04,glass,1);
        continue;
      }
      const count=Math.floor((len-1)/S.spacing);if(count<1)continue;const step=len/count;
      for(let f=0;f<floors;f++){
        const y0=f*fh+(fh-(S.wh||1.5))/2+.15;
        if(S.ribbon){B.box(origin,u,n,len/2,y0,.05,len-1.2,S.wh,.08,glass,1);}
        else for(let j=0;j<count;j++){
          const t=(j+.5)*step,ww=Math.min(S.ww,step*.7);
          B.box(origin,u,n,t,y0,.05,ww,S.wh,.08,(hash(seed+f*131+j*17+i)%9===0)?'#6d8a96':glass,1);
          if(S.fins)B.box(origin,u,n,t-ww/2-.25,f*fh,.18,.22,fh,.36,trim,5);
        }
        if(S.bands&&f>0)B.box(origin,u,n,len/2,f*fh-.2,.08,len,.4,.16,trim,5);
        if(S.balcony&&f>0&&len>6)B.box(origin,u,n,len/2,f*fh,.6,len-1,.25,1.2,trim,5);
        if(S.cornice&&f>0&&f%floors!==0&&floors>2&&f===1)B.box(origin,u,n,len/2,fh-.18,.06,len,.3,.12,trim,5);
      }
    }
  });
  // entrance on the longest wall
  if(longest&&style!=='shed'){
    const {origin,u,n,len}=longest,t=len*(.35+(seed%30)/100);
    B.box(origin,u,n,t,0,.06,Math.min(4,len*.3),2.6,.1,'#2f3d44',1);
    B.box(origin,u,n,t,2.9,1.1,Math.min(5,len*.35),.25,2.4,trim,6);
  }else if(longest)B.box(longest.origin,longest.u,longest.n,longest.len*.5,0,.05,1.1,2.1,.08,'#5b5148',1);
  // rooftop plant and stair cores on larger roofs
  if((b.area||0)>350&&style!=='town'){
    const xs=b.footprint.map(p=>p[0]),zs=b.footprint.map(p=>p[1]);
    const minX=Math.min(...xs),maxX=Math.max(...xs),minZ=Math.min(...zs),maxZ=Math.max(...zs);
    const units=Math.min(4,1+Math.floor((b.area||0)/900));let placed=0;
    for(let k=0;k<40&&placed<units;k++){
      const r1=hash(seed+k*7)%1000/1000,r2=hash(seed+k*13)%1000/1000;
      const x=minX+(maxX-minX)*r1,z=minZ+(maxZ-minZ)*r2,w=2.5+hash(seed+k)%4,d=2+hash(seed+k*3)%3,h=k%2?2.6:1.6;
      if(![[x-w/2,z-d/2],[x+w/2,z-d/2],[x+w/2,z+d/2],[x-w/2,z+d/2]].every(p=>inside(p,b.footprint)))continue;
      const g=new THREE.BoxGeometry(w,h,d);g.rotateY(-(b.box?.angle||0));g.translate(x,base+height+h/2,z);B.add(g,k%2?trim:'#b9bcb8');placed++;
    }
  }
  const mesh=new THREE.Mesh(B.geometry(),buildingMaterial);mesh.castShadow=true;mesh.receiveShadow=true;mesh.userData.id=b.id;
  const edges=new THREE.LineSegments(new THREE.EdgesGeometry(body,25),new THREE.LineBasicMaterial({color:new THREE.Color(wall).multiplyScalar(.7),transparent:true,opacity:.35}));
  const group=new THREE.Group();group.add(mesh,edges);
  return {group,pick:mesh,height:height+(S.cornice?.75:.9)};
}

// ---------- trees ----------
export function planting(data,roadside){
  const v=data.vegetation;const cells=v?Uint8Array.from(atob(v.data),c=>c.charCodeAt(0)):new Uint8Array(0);
  const broad=[],conifer=[],shrub=[];
  for(let j=0;j<(v?.rows||0);j++)for(let i=0;i<v.cols;i++){
    const k=j*v.cols+i,cls=cells[k];if(!cls||cls===4)continue;
    const x0=v.x0+i*v.step,z0=v.z0+j*v.step;
    if(cls===1){
      const n=1+(rnd(k*3)<.35?1:0);
      for(let m=0;m<n;m++){const x=x0+(rnd(k*7+m)-.5)*v.step,z=z0+(rnd(k*11+m)-.5)*v.step;(rnd(k*5+m)<.33?conifer:broad).push([x,z,.85+rnd(k*13+m)*.5,k*31+m,false]);}
    }else if(cls===2){if(rnd(k*17)<.3)broad.push([x0+(rnd(k*7)-.5)*v.step,z0+(rnd(k*11)-.5)*v.step,.8+rnd(k*13)*.4,k,true]);}
    else if(cls===3){shrub.push([x0+(rnd(k*7)-.5)*v.step,z0+(rnd(k*11)-.5)*v.step,.6+rnd(k)*.5,k]);}
  }
  roadside.forEach(([x,z],i)=>broad.push([x,z,.75+rnd(i*19)*.3,i*7919,true]));
  return {broad,conifer,shrub};
}
// Distant crowns are simple solids; shading them as rounded, lumpy masses of
// leaves (light and dark clumps, a soft round normal) makes them read as trees.
function foliageMass(material){
  material.onBeforeCompile=s=>{
    s.vertexShader='varying vec3 vMassN;varying vec3 vMassP;\n'+s.vertexShader.replace('#include <begin_vertex>',`#include <begin_vertex>
      {mat4 im=modelMatrix;
      #ifdef USE_INSTANCING
        im=modelMatrix*instanceMatrix;
      #endif
      vMassN=normalize(mat3(viewMatrix)*mat3(im)*normalize(position*vec3(1.,.55,1.)+vec3(0.,.25,0.)));vMassP=(im*vec4(position,1.)).xyz;}`);
    s.fragmentShader='varying vec3 vMassN;varying vec3 vMassP;\nfloat mH(vec3 p){p=fract(p*.3183+.1);p*=17.;return fract(p.x*p.y*p.z*(p.x+p.y+p.z));}\nfloat mN(vec3 x){vec3 i=floor(x),f=fract(x);f=f*f*(3.-2.*f);return mix(mix(mix(mH(i),mH(i+vec3(1,0,0)),f.x),mix(mH(i+vec3(0,1,0)),mH(i+vec3(1,1,0)),f.x),f.y),mix(mix(mH(i+vec3(0,0,1)),mH(i+vec3(1,0,1)),f.x),mix(mH(i+vec3(0,1,1)),mH(i+vec3(1,1,1)),f.x),f.y),f.z);}\n'+s.fragmentShader
      .replace('#include <normal_fragment_begin>',`#include <normal_fragment_begin>
      float mass=mN(vMassP*.9)*.6+mN(vMassP*2.3)*.4;
      {vec2 dh=vec2(dFdx(mass),dFdy(mass))*1.4;vec3 sx=dFdx(-vViewPosition),sy=dFdy(-vViewPosition);normal=normalize(vMassN);vec3 r1=cross(sy,normal),r2=cross(normal,sx);float det=dot(sx,r1);normal=normalize(abs(det)*normal-sign(det)*(dh.x*r1+dh.y*r2));}`)
      .replace('#include <color_fragment>','#include <color_fragment>\n diffuseColor.rgb*=.62+.62*(mN(vMassP*.9)*.6+mN(vMassP*2.3)*.4);');
  };
  material.customProgramCacheKey=()=>'foliage-mass';
  return material;
}
const rnd=s=>(hash(s)%10000)/10000;
export function trees({broad,conifer,shrub},terrain){
  const trunks=[];
  const group=new THREE.Group(),m=new THREE.Matrix4(),q=new THREE.Quaternion(),c=new THREE.Color();
  const leaf=['#4f7a3c','#5c8645','#46703a','#668f4b','#577f3f','#6b8f45','#4a6f37'];
  const pine=['#3c6a3d','#447245','#386339','#4a7843'];
  const make=(geo,mat,list,fn)=>{const im=new THREE.InstancedMesh(geo,mat,Math.max(1,list.length));im.count=list.length;list.forEach((t,i)=>fn(im,t,i));if(im.instanceColor)im.instanceColor.needsUpdate=true;im.castShadow=true;im.receiveShadow=true;group.add(im);return im;};
  const mat=foliageMass(new THREE.MeshStandardMaterial({roughness:.95,flatShading:true}));
  make(new THREE.IcosahedronGeometry(1,0),mat,broad,(im,[x,z,s,seed,lone],i)=>{
    const y=terrain.heightAt(x,z),r=(lone?2.6:3.4)*s,h=(lone?7.5:11)*s;
    q.setFromAxisAngle(new THREE.Vector3(0,1,0),rnd(seed)*6.28);
    im.setMatrixAt(i,m.compose(new THREE.Vector3(x,y+h-r*.9,z),q,new THREE.Vector3(r,r*1.05,r)));
    im.setColorAt(i,c.set(leaf[seed%leaf.length]));
    if(lone)trunks.push([x,z,y,h-r*1.4,s]);
  });
  make(new THREE.ConeGeometry(1,1,7),mat,conifer,(im,[x,z,s,seed],i)=>{
    const y=terrain.heightAt(x,z),r=2.6*s,h=13*s;
    q.setFromAxisAngle(new THREE.Vector3(0,1,0),rnd(seed)*6.28);
    im.setMatrixAt(i,m.compose(new THREE.Vector3(x,y+h*.58,z),q,new THREE.Vector3(r,h*.85,r)));
    im.setColorAt(i,c.set(pine[seed%pine.length]));
  });
  make(new THREE.IcosahedronGeometry(1,0),mat,shrub,(im,[x,z,s,seed],i)=>{
    const y=terrain.heightAt(x,z);im.setMatrixAt(i,m.compose(new THREE.Vector3(x,y+.8*s,z),q.identity(),new THREE.Vector3(1.8*s,1.1*s,1.8*s)));im.setColorAt(i,c.set(leaf[(seed+3)%leaf.length]));
  });
  const trunkMat=new THREE.MeshStandardMaterial({color:'#6b5a49',roughness:1});
  make(new THREE.CylinderGeometry(.18,.3,1,5),trunkMat,trunks,(im,[x,z,y,h,s],i)=>{im.setMatrixAt(i,m.compose(new THREE.Vector3(x,y+h/2,z),q.identity(),new THREE.Vector3(s,h,s)));});
  return {group,counts:{broad:broad.length,conifer:conifer.length,shrub:shrub.length}};
}

// ---------- road markings and street furniture ----------
export function offsetLine(points,d){
  return points.map((p,i)=>{
    const a=points[Math.max(0,i-1)],b=points[Math.min(points.length-1,i+1)],dx=b[0]-a[0],dz=b[1]-a[1],l=Math.hypot(dx,dz)||1;
    return [p[0]-dz/l*d,p[1]+dx/l*d];
  });
}
export function dashes(points,on,off){
  const out=[];let run=[points[0]],acc=0,drawing=true;
  for(let i=1;i<points.length;i++){
    let [ax,az]=points[i-1];const [bx,bz]=points[i];let seg=Math.hypot(bx-ax,bz-az);
    while(seg>0){
      const left=(drawing?on:off)-acc;
      if(seg<left){acc+=seg;if(drawing)run.push([bx,bz]);seg=0;}
      else{const t=left/seg,px=ax+(bx-ax)*t,pz=az+(bz-az)*t;if(drawing){run.push([px,pz]);out.push(run);}else run=[[px,pz]];drawing=!drawing;acc=0;ax=px;az=pz;seg=Math.hypot(bx-ax,bz-az);if(drawing)run=[[ax,az]];}
    }
  }
  if(drawing&&run.length>1)out.push(run);
  return out;
}
export function nearestSegment(p,roads,types){
  let best=null;
  for(const r of roads){if(!types.has(r.type))continue;
    for(let i=1;i<r.points.length;i++){const a=r.points[i-1],b=r.points[i],dx=b[0]-a[0],dz=b[1]-a[1],L=dx*dx+dz*dz;if(!L)continue;
      const t=Math.max(0,Math.min(1,((p[0]-a[0])*dx+(p[1]-a[1])*dz)/L)),x=a[0]+dx*t,z=a[1]+dz*t,d=Math.hypot(p[0]-x,p[1]-z);
      if(!best||d<best.d)best={d,x,z,ux:dx/Math.sqrt(L),uz:dz/Math.sqrt(L),road:r};}}
  return best;
}
