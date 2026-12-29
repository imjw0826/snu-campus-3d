import * as THREE from 'three';
import { OrbitControls } from './assets/OrbitControls.js';
import { createBuildingStructure } from './building-structures.js?v=20261229-a';
import { photoModel, hasPhotoModel, addPhotoParts } from './photo-models.js?v=20261229-a';
import { mergeBuilding } from './optimize.js?v=20261229-a';
import { roadsideTrees } from './landscape.js?v=20261229-a';
import { inside, ringDistance, kitMaterial, PAT } from './mesh-kit.js?v=20261229-a';
import { Ground, FINE, GRID, isWalk, smoothWays } from './ground.js?v=20261229-a';
import { Streets } from './streets.js?v=20261229-a';
import { Furniture, PROPS } from './furniture.js?v=20261229-a';
import { Walker } from './walk.js?v=20261229-a';
import { Relief, Solids, solidJob, solveAll } from './native.js?v=20261229-a';
import { buildTown } from './town.js?v=20261229-a';
import { linkStreets } from './links.js?v=20261229-a';
import { findPassages, carve } from './passages.js?v=20261229-a';
import { lite, release } from './device.js?v=20261229-a';
import { Terrain } from './terrain.js?v=20261229-a';
import { Post } from './post.js?v=20261229-a';
import { LEAF_TIME, loadLeaves } from './foliage.js?v=20261229-a';
import { quality, setQuality, MOODS, skyDome, skyPicture, applySky, skyLight } from './look.js?v=20261229-a';
import { SHARED, loadSurfaces } from './surface.js?v=20261229-a';
import { People } from './people.js?v=20261229-a';
import { buildWear } from './wear.js?v=20261229-a';
import { Traffic } from './traffic.js?v=20261229-a';
import { buildDetails, mappedEntrances } from './details.js?v=20261229-a';
import { genericBuilding, planting, trees, offsetLine, dashes, nearestSegment } from './scenery.js?v=20261229-a';
// Neutral tone curve without its dark offset, which turned brown brick bright red:
// colours below the shoulder reach the screen as they were read from the photos.
THREE.ShaderChunk.tonemapping_pars_fragment=THREE.ShaderChunk.tonemapping_pars_fragment.replace('vec3 CustomToneMapping( vec3 color ) { return color; }',`vec3 CustomToneMapping( vec3 color ) {
  color*=toneMappingExposure;float peak=max(color.r,max(color.g,color.b));if(peak<.76)return color;
  float d=.24,n=1.-d*d/(peak+d-.76);color*=n/peak;return mix(color,vec3(n),1.-1./(.15*(peak-n)+1.));}`);

const UP = new THREE.Vector3(0,1,0);
const reducedMotion = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
const material = color => new THREE.MeshStandardMaterial({color,roughness:.92,metalness:0});
const signedArea = p => p.reduce((a,x,i)=>{const y=p[(i+1)%p.length];return a+x[0]*y[1]-y[0]*x[1]},0)/2;
function shapeOf(points,holes=[]){
  const shape=new THREE.Shape(points.map(([x,z])=>new THREE.Vector2(x,-z)));
  holes.forEach(p=>shape.holes.push(new THREE.Path(p.map(([x,z])=>new THREE.Vector2(x,-z)))));
  return shape;
}
// Concrete sides and a paved top, lifted a little above the levelled ground so
// the floor under a raised building never fights with the lawn for the same height.
function paved(g){
  const n=g.attributes.normal,color=new Float32Array(n.count*3),pat=new Float32Array(n.count),top=new THREE.Color('#b3aea2'),side=new THREE.Color('#bdbab0');
  for(let i=0;i<n.count;i++){const up=n.getY(i)>.5;(up?top:side).toArray(color,i*3);pat[i]=up?PAT.paving:PAT.concrete;}
  g.setAttribute('color',new THREE.BufferAttribute(color,3));g.setAttribute('pat',new THREE.BufferAttribute(pat,1));return g;
}
function geometryOf(points,height,holes=[]){
  const g=height?new THREE.ExtrudeGeometry(shapeOf(points,holes),{depth:height,bevelEnabled:false,steps:1}):new THREE.ShapeGeometry(shapeOf(points,holes));
  g.rotateX(-Math.PI/2);return g;
}
// A strip laid on the terrain: each corner takes the ground height under it.
function stroke(points,width,vertices,lift,ground){
  const at=(x,z)=>[x,ground(x,z)+lift,z];
  for(let i=0;i<points.length-1;i++){
    const a=points[i],b=points[i+1],dx=b[0]-a[0],dz=b[1]-a[1],len=Math.hypot(dx,dz);if(len<.01)continue;
    const ox=-dz/len*width/2,oz=dx/len*width/2;
    const p1=at(a[0]+ox,a[1]+oz),p2=at(a[0]-ox,a[1]-oz),p3=at(b[0]+ox,b[1]+oz),p4=at(b[0]-ox,b[1]-oz);
    vertices.push(...p1,...p2,...p3,...p3,...p2,...p4);
  }
}
function meshFromVertices(vertices,color){
  const g=new THREE.BufferGeometry();g.setAttribute('position',new THREE.Float32BufferAttribute(vertices,3));g.computeVertexNormals();
  const m=new THREE.Mesh(g,new THREE.MeshStandardMaterial({color,roughness:.95,metalness:0,side:THREE.DoubleSide,polygonOffset:true,polygonOffsetFactor:-1,polygonOffsetUnits:-4}));
  m.receiveShadow=true;return m;
}

function insidePoly([x,z],polygon){let r=false;for(let i=0,j=polygon.length-1;i<polygon.length;j=i++){const [ax,az]=polygon[i],[bx,bz]=polygon[j];if((az>z)!==(bz>z)&&x<(bx-ax)*(z-az)/(bz-az)+ax)r=!r;}return r;}

export class CampusRenderer {
  constructor(container,labels,data,profiles,onSelect){
    this.container=container;this.data=data;this.profiles=profiles;this.onSelect=onSelect;this.view='3d';this.scope='all';this.detailed=true;this.selected=null;this.models=new Map();this.labelElements=[];this.picks=[];this.needsRender=true;
    this.scene=new THREE.Scene();this.scene.background=new THREE.Color('#d6e3ea');
    // Always there, only pushed out of sight on the map: switching fog on would compile every shader again.
    this.scene.fog=new THREE.Fog('#c9d9e6',1e6,2e6);
    this.camera=new THREE.OrthographicCamera(-1000,1000,1000,-1000,1,14000);this.camera.position.set(-450,2600,2000);
    this.renderer=new THREE.WebGLRenderer({antialias:true,alpha:false,powerPreference:'high-performance'});this.renderer.setPixelRatio(Math.min(window.devicePixelRatio,1.5));this.renderer.setClearColor('#edf0ed');this.renderer.outputColorSpace=THREE.SRGBColorSpace;this.renderer.toneMapping=THREE.CustomToneMapping;this.renderer.toneMappingExposure=.85;this.renderer.shadowMap.enabled=true;this.renderer.shadowMap.type=lite?THREE.PCFShadowMap:THREE.PCFSoftShadowMap;this.renderer.shadowMap.autoUpdate=false;this.renderer.shadowMap.needsUpdate=true;
    this.renderer.domElement.setAttribute('aria-label','서울대학교 캠퍼스 3D 지도');this.renderer.domElement.setAttribute('role','img');container.append(this.renderer.domElement);
    this.controls=new OrbitControls(this.camera,this.renderer.domElement);this.controls.enableDamping=true;this.controls.dampingFactor=.1;this.controls.minZoom=.45;this.controls.maxZoom=65;this.controls.maxPolarAngle=Math.PI*.46;this.controls.minPolarAngle=.015;this.controls.screenSpacePanning=true;this.applyGestures();this.controls.addEventListener('change',()=>{this.needsRender=true});
    this.hemi=new THREE.HemisphereLight('#eef4f8','#8a9478',2.1);this.scene.add(this.hemi);
    const sun=new THREE.DirectionalLight('#fff3df',2.35);sun.position.set(-1000,2000,-600);sun.castShadow=true;sun.shadow.mapSize.setScalar(lite?2048:4096);Object.assign(sun.shadow.camera,{left:-1800,right:1800,top:2200,bottom:-2200,near:50,far:5000});sun.shadow.normalBias=1.1;sun.shadow.bias=-.0002;sun.shadow.radius=3;this.scene.add(sun);this.scene.add(sun.target);
    // Buildings stand on the median ground along their outline; the terrain
    // inside each outline is then cut down to that floor level.
    this.terrain=new Terrain(data.terrain);
    for(const b of data.buildings)if(!b.parent)Object.assign(b,(({base,low})=>({base,low}))(this.terrain.footing(b.footprint)));
    for(const b of data.buildings)if(b.parent){const p=data.buildings.find(q=>q.id===b.parent);b.base=p.base;b.low=p.low;}
    // The fine grid levels the ground under roads and buildings; everything in
    // the walkable area stands on it, the wider model keeps the 10 m terrain.
    // Loose ends of the mapped ways are joined first, then the ground follows them.
    const linked=linkStreets(data);data.streets=smoothWays(linked.streets);this.router=linked.router;
    this.ground=new Ground({...data,roads:data.streets},this.terrain);
    this.terrain.excavate(data.buildings.filter(b=>!b.parent));
    for(const b of data.buildings)if(!b.parent)b.low=Math.min(b.base,this.ground.lowest(b.footprint));
    const built=data.buildings.filter(b=>!b.parent);this.groundLevel=built.reduce((a,b)=>a+b.base,0)/built.length;
    sun.position.y+=this.groundLevel;sun.target.position.y=this.groundLevel;
    this.sun=sun;this.overviewSun={position:sun.position.clone(),bias:sun.shadow.normalBias};
    // The walking view stands under a photographed sky, turned to where the
    // walking sun stands; the same picture lights the scene as an environment.
    this.mood='day';this.walkSun=new THREE.Vector3(...MOODS.day.sun);
    this.sky=skyDome();applySky(this.sky,'day');this.sky.visible=false;this.scene.add(this.sky);
    this.scene.environment=skyLight(this.renderer,this.sky,'blank');this.scene.environmentIntensity=0;
    this.hq=quality.high;
    for(const b of [...data.buildings.filter(b=>b.review),...data.buildings.filter(b=>!b.review&&b.number)]){
      const el=document.createElement('button');el.className='map-label';el.textContent=b.number;el.setAttribute('tabindex','-1');el.title=`${b.number}동 ${b.name}`;el.addEventListener('click',e=>{e.stopPropagation();onSelect(b.id)});labels.append(el);this.labelElements.push({el,b});
    }
    this.raycaster=new THREE.Raycaster();this.pointer=new THREE.Vector2();let pointerDown;const fingers=new Set();
    // Two fingers turn or zoom the map; lifting them is not a tap on a building.
    this.renderer.domElement.addEventListener('pointerdown',e=>{fingers.add(e.pointerId);pointerDown=fingers.size>1?null:[e.clientX,e.clientY];});
    for(const t of ['pointerup','pointercancel'])addEventListener(t,e=>fingers.delete(e.pointerId));
    this.renderer.domElement.addEventListener('pointerup',e=>{if(e.button!==0||!pointerDown||Math.hypot(e.clientX-pointerDown[0],e.clientY-pointerDown[1])>(e.pointerType==='touch'?12:5)||this.walking)return;const rect=this.renderer.domElement.getBoundingClientRect();
      // On touch screens the number tags let gestures through to the map, so a tap on one is found here.
      if(e.pointerType!=='mouse'){let best=null,near=24;for(const l of this.labelElements){if(l.el.hidden||!l.at)continue;const d=Math.hypot(l.at[0]-e.clientX+rect.left,l.at[1]-18-e.clientY+rect.top);if(d<near){near=d;best=l;}}if(best){this.onSelect(best.b.id);return;}}
      this.pointer.set((e.clientX-rect.left)/rect.width*2-1,-(e.clientY-rect.top)/rect.height*2+1);this.raycaster.setFromCamera(this.pointer,this.camera);const hit=this.raycaster.intersectObjects(this.picks,false).find(h=>this.isVisible(h.object));if(hit)this.onSelect(hit.object.userData.id)});
    this.frustum=2450;
    document.addEventListener('visibilitychange',()=>{this.needsRender=true});
  }
  // Built in steps so the page can report progress between them.
  async build(progress=()=>{}){
    const step=text=>{progress(text);return new Promise(done=>setTimeout(done,16));},all=this.data;
    const site=this.site={...all,buildings:all.buildings.filter(b=>!b.parent),roads:all.streets};
    await step('건물을 세우는 중');this.createBuildings();
    // Walls are solved in workers, and shaders compile in the driver, while the ground and streets are laid.
    this.streets=new Streets(site,this.ground,this.router);
    for(const b of site.buildings)b.reach=Math.max(...b.ring.map(p=>Math.hypot(p[0]-b.center[0],p[1]-b.center[1])));
    const T=this.terrain,relief=[this.ground.h,Object.values(GRID),T.h,[T.x0,T.z0,T.step,T.cols,T.rows]],near=site.buildings.filter(b=>this.ground.inFine(...b.center,60));
    const solving=solveAll(near.map(b=>solidJob(b,b.entries||[])),relief);
    this.renderer.compile(this.scene,this.camera);
    await step('지형을 만드는 중');this.createGround();
    await step('길과 보도를 까는 중');this.streets.build();
    const town=buildTown(all,this.ground.dem===T?{contains:(x,z)=>T.contains(x,z),heightAt:(x,z)=>this.ground.height(x,z)}:T);this.town=new THREE.Group();this.town.add(...town.meshes);
    (await solving).forEach(({mask,floor},i)=>{const b=near[i];b.mask=mask;if(floor.length)b.floor=floor;this.router.stamp3d(mask);});
    this.doors=new Map(site.buildings.map(b=>[b,this.streets.doorway(b)]));this.entrances=mappedEntrances(site);this.streets.landings(this.entrances);this.streetMeshes=this.streets.meshes();this.scene.add(this.streetMeshes,this.town);
    await step('나무와 벤치를 놓는 중');this.createTrees();
    this.walker=new Walker(this,{terrain:this.ground,solver:new Solids(new Relief(...relief)),streets:this.streets,buildings:site.buildings,blocks:town.blocks,solids:this.props.solids,water:all.land.filter(l=>l.type==='water')});
    this.details=buildDetails(site,this.streets,this.ground,this.walker,this.entrances);this.props.lampAt.push(...this.details.lamps);
    this.people=new People(this.walker,this.streets,this.ground,this.doors);this.wear=buildWear(this.streets,this.ground,this.props.planted.broad.filter(t=>t[4]));this.traffic=new Traffic(this.streets,this.ground,PROPS);this.scene.add(this.people.group,this.wear.group,this.traffic.group,this.details.group);
    this.observer=new ResizeObserver(()=>this.resize());this.observer.observe(this.container);this.resize();this.reset();this.renderer.setAnimationLoop(()=>this.frame());
  }
  isVisible(object){for(let item=object;item;item=item.parent)if(!item.visible)return false;return true;}
  createGround(){
    const T=this.terrain,ground=(x,z)=>T.heightAt(x,z),camp=this.data.boundary;
    const land=T.landTexture({...this.data,land:this.data.land.filter(l=>!['pitch','track','stadium','parking'].includes(l.type)||!l.points.every(p=>this.ground.inFine(p[0],p[1])))},this.renderer);this.scene.add(T.mesh(land,FINE),this.ground.mesh(land.image,{...this.data,roads:this.data.streets}));
    // Inside the fine grid the streets module draws roads with kerbs and paving.
    const beyond=runs=>runs.flatMap(run=>{const out=[];let part=[];for(const p of run){if(this.ground.inFine(p[0],p[1],1)){if(part.length){part.push(p);out.push(part);part=[];}}else part.push(p);}if(part.length>1)out.push(part);return out;});
    // Roads are strips draped on the terrain: kerb or verge, then the surface,
    // then paint. Widths follow the road class (OSM has almost no measured widths).
    const WIDTH={trunk:16,primary:14,secondary:12,secondary_link:7,tertiary:10,residential:7,unclassified:6,living_street:5,service:5.5,pedestrian:5,track:3,footway:2.4,cycleway:2.5,path:1.6,steps:2.6,bridleway:2};
    const widthOf=road=>road.main?8.5:WIDTH[road.type]||3;
    const PEDESTRIAN=new Set(['footway','path','pedestrian','cycleway','bridleway','track']);
    const CARS=new Set(['trunk','primary','secondary','secondary_link','tertiary','residential','unclassified','living_street','service']);
    const inCampus=p=>camp.some(poly=>{let r=false;for(let i=0,j=poly.length-1;i<poly.length;j=i++){const [ax,az]=poly[i],[bx,bz]=poly[j];if((az>p[1])!==(bz>p[1])&&p[0]<(bx-ax)*(p[1]-az)/(bz-az)+ax)r=!r;}return r;});
    const L={kerb:[],asphalt:[],paving:[],dirt:[],stairs:[],treads:[],yellow:[],white:[]};
    for(const road of this.data.roads){
      if(road.points.length<2)continue;
      const stepped=road.type==='steps',walk=stepped||PEDESTRIAN.has(road.type),w=widthOf(road);
      const mid=road.points[Math.floor(road.points.length/2)];
      const trail=walk&&!stepped&&(road.surface==='dirt'||road.type==='path'||road.type==='track'||!inCampus(mid));
      for(const run of beyond(T.drape(road.points,stepped?2:4))){
        if(!trail)stroke(run,w+(walk?.7:2.2),L.kerb,walk?.3:.25,ground);
        stroke(run,w,stepped?L.stairs:trail?L.dirt:walk?L.paving:L.asphalt,walk?.38:.33,ground);
        if(!CARS.has(road.type)||road.type==='service'&&!road.main||road.type==='living_street')continue;
        if(['trunk','primary'].includes(road.type)){for(const d of [-.18,.18])stroke(offsetLine(run,d),.14,L.yellow,.4,ground);}
        else stroke(run,.14,L.yellow,.4,ground);
        if(w>=10)for(const d of [-(w/2-.45),w/2-.45])stroke(offsetLine(run,d),.14,L.white,.4,ground);
        if(w>=14)for(const d of [-w/4,w/4])for(const dash of dashes(offsetLine(run,d),3,5))stroke(dash,.14,L.white,.4,ground);
      }
      if(stepped)for(let i=1;i<road.points.length;i++){
        const a=road.points[i-1],c=road.points[i],dx=c[0]-a[0],dz=c[1]-a[1],length=Math.hypot(dx,dz);
        for(let along=.8;along<length;along+=1.5){
          const t=along/length,mx=a[0]+dx*t,mz=a[1]+dz*t,ox=-dz/length*w/2,oz=dx/length*w/2,ux=dx/length*.16,uz=dz/length*.16;
          if(!T.contains(mx,mz)||this.ground.inFine(mx,mz,1))continue;
          const y=(x,z)=>ground(x,z)+.42;
          L.treads.push(mx+ox,y(mx+ox,mz+oz),mz+oz,mx-ox,y(mx-ox,mz-oz),mz-oz,mx+ox+ux,y(mx+ox+ux,mz+oz+uz),mz+oz+uz,
                      mx+ox+ux,y(mx+ox+ux,mz+oz+uz),mz+oz+uz,mx-ox,y(mx-ox,mz-oz),mz-oz,mx-ox+ux,y(mx-ox+ux,mz-oz+uz),mz-oz+uz);
        }
      }
    }
    // Zebra crossings at the mapped crossing points.
    const f=this.data.features||{};
    for(const p of f.crossings||[]){
      const s=nearestSegment(p,this.data.roads,CARS);if(!s||s.d>8||!T.contains(s.x,s.z)||this.ground.inFine(s.x,s.z,1))continue;
      const w=widthOf(s.road),nx=-s.uz,nz=s.ux;
      for(let k=-w/2+.6;k<=w/2-.6;k+=1.0){const cx=s.x+nx*k,cz=s.z+nz*k;stroke([[cx-s.ux*1.6,cz-s.uz*1.6],[cx+s.ux*1.6,cz+s.uz*1.6]],.5,L.white,.42,ground);}
    }
    this.scene.add(meshFromVertices(L.kerb,'#b9b8b1'),meshFromVertices(L.asphalt,'#5b5e61'),meshFromVertices(L.paving,'#cdbfa6'),meshFromVertices(L.dirt,'#a48e6c'),
      meshFromVertices(L.stairs,'#cfc9bb'),meshFromVertices(L.treads,'#a8a293'),meshFromVertices(L.yellow,'#e2b33c'),meshFromVertices(L.white,'#f1f1ec'));
    this.createStreetFurniture(widthOf,CARS);
  }
  createStreetFurniture(widthOf,CARS){
    const T=this.terrain,m=new THREE.Matrix4(),q=new THREE.Quaternion(),Y=new THREE.Vector3(0,1,0),lamps=[],shelters=[];
    // Street lights every ~30 m along campus roads, alternating sides.
    for(const road of this.data.roads){
      if(!CARS.has(road.type)||road.type==='service'&&!road.main)continue;
      const w=widthOf(road);let acc=12,side=1;
      for(let i=1;i<road.points.length;i++){const a=road.points[i-1],b=road.points[i],dx=b[0]-a[0],dz=b[1]-a[1],len=Math.hypot(dx,dz);if(!len)continue;
        while(acc<len){const t=acc/len,x=a[0]+dx*t-dz/len*(w/2+1.1)*side,z=a[1]+dz*t+dx/len*(w/2+1.1)*side;
          if(T.contains(x,z)&&!this.ground.inFine(x,z,1)&&!this.data.buildings.some(bd=>Math.abs(bd.center[0]-x)<60&&Math.abs(bd.center[1]-z)<60&&insidePoly([x,z],bd.footprint)))lamps.push([x,z,Math.atan2(dx,dz)+(side>0?Math.PI/2:-Math.PI/2)]);
          acc+=30;side=-side;}
        acc-=len;}
    }
    for(const p of this.data.features?.busStops||[]){const s=nearestSegment(p,this.data.roads,CARS);if(!s||s.d>14||!T.contains(...p)||this.ground.inFine(...p,1))continue;
      const side=Math.sign((p[0]-s.x)*-s.uz+(p[1]-s.z)*s.ux)||1,w=widthOf(s.road);
      shelters.push([s.x-s.uz*(w/2+2.2)*side,s.z+s.ux*(w/2+2.2)*side,Math.atan2(s.ux,s.uz),side]);}
    const group=new THREE.Group();
    const metal=new THREE.MeshStandardMaterial({color:'#5d6366',roughness:.6,metalness:.3}),light=new THREE.MeshStandardMaterial({color:'#f4f1e2',emissive:'#7a7466',emissiveIntensity:.3});
    const inst=(geo,mat,list,fn)=>{if(!list.length)return;const im=new THREE.InstancedMesh(geo,mat,list.length);list.forEach((v,i)=>{fn(v);im.setMatrixAt(i,m);});im.castShadow=true;group.add(im);};
    const pole=new THREE.CylinderGeometry(.08,.12,8,6);pole.translate(0,4,0);
    const arm=new THREE.BoxGeometry(.1,.1,1.8);arm.translate(0,7.9,.9);
    const head=new THREE.BoxGeometry(.35,.18,.7);head.translate(0,7.8,1.7);
    for(const [geo,mat] of [[pole,metal],[arm,metal],[head,light]])inst(geo,mat,lamps,([x,z,a])=>{q.setFromAxisAngle(Y,a);m.compose(new THREE.Vector3(x,T.heightAt(x,z),z),q,new THREE.Vector3(1,1,1));});
    const roof=new THREE.BoxGeometry(4,.15,1.8);roof.translate(0,2.6,0);
    const back=new THREE.BoxGeometry(3.8,2.1,.06);back.translate(0,1.35,.85);
    const post=new THREE.BoxGeometry(.1,2.6,.1);post.translate(1.85,1.3,.8);
    const glass=new THREE.MeshStandardMaterial({color:'#9fb6bf',transparent:true,opacity:.55,roughness:.2});
    for(const [geo,mat] of [[roof,metal],[back,glass],[post,metal]])inst(geo,mat,shelters,([x,z,a,side])=>{q.setFromAxisAngle(Y,a+(side>0?0:Math.PI));m.compose(new THREE.Vector3(x,T.heightAt(x,z),z),q,new THREE.Vector3(1,1,1));});
    this.furniture=group;this.scene.add(group);
  }
  createTrees(){
    const plan=planting(this.data,roadsideTrees(this.data,900)),near=q=>this.ground.inFine(q[0],q[1],2),far={};
    for(const k of ['broad','conifer','shrub'])far[k]=plan[k].filter(q=>!near(q));
    this.props=new Furniture(this.site,this.ground,this.streets,this.doors,this.entrances,{broad:plan.broad.filter(near),conifer:plan.conifer.filter(near),shrub:plan.shrub.filter(near)});
    // Same trees twice: light ones for the map, detailed ones around a walker.
    const mapTrees=trees(this.props.planted,this.ground).group;this.mapTrees=mapTrees;
    this.farTrees=trees(far,this.terrain).group;this.trees=new THREE.Group();this.trees.add(this.farTrees,mapTrees,this.props.extra);this.scene.add(this.trees);
  }
  createBuildings(){
    const passages=findPassages(this.site);
    // The root stands at the floor level while it is cut, as it does in the scene.
    const opened=(root,b)=>{const way=passages.get(b);if(!way)return;const y=root.position.y;root.position.y=y+b.base;b.lining=carve(root,way,this.ground);root.position.y=y;root.updateMatrixWorld(true);};
    this.opened=opened;
    for(const b of this.data.buildings){
      // Entries inside another building's outline (wings, link blocks) share
      // that building's model; selecting them highlights the shared outline.
      if(b.parent)continue;
      const group=new THREE.Group();group.userData.id=b.id;
      const baseMat=material(b.review?'#72b1a7':b.geometryStatus==='schematic'?'#cab995':'#dce0df');
      // The mapped outline is extruded as drawn. Its foot reaches below the
      // lowest ground on the outline, so no slope leaves it hanging.
      const sink=b.base-b.low+1.5;
      const base=new THREE.Mesh(geometryOf(b.footprint,b.height+sink,b.holes),baseMat);base.position.y=b.base-sink;base.castShadow=true;base.receiveShadow=true;base.userData.id=b.id;group.add(base);this.picks.push(base);
      const outline=new THREE.LineSegments(new THREE.EdgesGeometry(base.geometry,25),new THREE.LineBasicMaterial({color:b.review?'#59958b':'#b9c3c1',transparent:true,opacity:.45}));outline.position.copy(base.position);group.add(outline);
      const flat=new THREE.Mesh(geometryOf(b.footprint,0,b.holes),new THREE.MeshBasicMaterial({color:b.review?'#9ccf8e':b.geometryStatus==='schematic'?'#d2bd96':'#c6cecd'}));flat.position.y=b.base+.7;flat.material.depthTest=false;flat.renderOrder=5;flat.visible=false;flat.userData.id=b.id;group.add(flat);this.picks.push(flat);
      const flatOutline=new THREE.LineSegments(new THREE.EdgesGeometry(flat.geometry),new THREE.LineBasicMaterial({color:b.review?'#6aa85b':'#a2b0b0'}));flatOutline.position.y=b.base+.72;flatOutline.material.depthTest=false;flatOutline.renderOrder=6;flatOutline.visible=false;group.add(flatOutline);
      b.meshes=[];
      let details=b.review?this.createDetailed(b):null;
      // Buildings beyond 35동 use their photo-reference model when one exists;
      // the rest (sheds, off-campus context) keep the generic façade.
      if(!b.review&&(!b.context||hasPhotoModel(b))){const s=photoModel(b)||createBuildingStructure(b);if(s){b.modelled=true;b.detailHeight=s.height;b.entries=s.entries||entrances(s.group,b);opened(s.group,b);const merged=s.ready?s:addPhotoParts(b,mergeBuilding(s.group,b.id,b.number||b.name));this.picks.push(...merged.picks);b.meshes=merged.picks;details=merged.group;}}
      if(!b.review&&!b.modelled){const gen=genericBuilding(b,sink);b.detailHeight=gen.height;const merged=mergeBuilding(gen.group,b.id,b.number||b.name);this.picks.push(...merged.picks);b.meshes=merged.picks;details=merged.group;group.add(details);}
      else if(details){
        details.position.y=b.base;
        // Foundation under a hillside building, in world coordinates (the detail
        // group itself is rotated into the building's own frame).
        if(sink>1.6){const plinth=b.lining?new THREE.Mesh(geometryOf(b.footprint,sink,b.holes),material('#bdbab0')):new THREE.Mesh(paved(geometryOf(b.footprint,sink,b.holes)),kitMaterial);plinth.position.y=b.base-sink+.03;plinth.castShadow=true;plinth.receiveShadow=true;plinth.userData.id=b.id;if(b.lining){const cut=new THREE.Group();cut.add(plinth);carve(cut,passages.get(b),this.ground,0);cut.remove(plinth);}const holder=new THREE.Group();holder.add(plinth,details);this.picks.push(plinth);details=holder;b.meshes.push(plinth);}
        group.add(details);
      }
      if(b.lining){b.lining.userData.id=b.id;group.add(b.lining);b.meshes.push(b.lining);}
      // Only visibility and materials change after construction.
      group.updateMatrixWorld(true);
      group.traverse(o=>{o.matrixAutoUpdate=false;});
      this.models.set(b.id,{b,group,base,outline,flat,flatOutline,details});this.scene.add(group);
    }
    this.updateMode();
  }
  createDetailed(b){
    const structure=photoModel(b)||createBuildingStructure(b);
    if(structure){b.detailHeight=structure.height;b.entries=structure.entries||entrances(structure.group,b);this.opened(structure.group,b);const merged=structure.ready?structure:addPhotoParts(b,mergeBuilding(structure.group,b.id,b.number||b.name));this.picks.push(...merged.picks);b.meshes=merged.picks;return merged.group;}
    const p=this.profiles[b.number]||{};const floors=p.floors||4;const height=floors*(p.floorHeight||3.6);b.detailHeight=height;
    const group=new THREE.Group();const wallMat=material(p.wall||'#a48070');
    const lifted=p.style==='pilotis'||p.style==='fins';const lift=lifted?7.2:0;
    const body=new THREE.Mesh(geometryOf(b.footprint,height-lift,b.holes),wallMat);body.position.y=lift;body.castShadow=true;body.receiveShadow=true;body.userData.id=b.id;group.add(body);this.picks.push(body);
    if(lifted){const inset=b.footprint.map(([x,z])=>[b.center[0]+(x-b.center[0])*.79,b.center[1]+(z-b.center[1])*.79]);const base=new THREE.Mesh(geometryOf(inset,p.style==='pilotis'?3.6:7.2),material('#587983'));base.userData.id=b.id;base.castShadow=true;group.add(base);this.picks.push(base);}
    const roof=new THREE.Mesh(geometryOf(b.footprint,0,b.holes),material(p.roof||'#c8cdca'));roof.position.y=height+.03;roof.receiveShadow=true;group.add(roof);
    const trimMat=material(p.trim||'#d5d5ca');const glassMat=new THREE.MeshStandardMaterial({color:p.glass||'#476373',roughness:.4,metalness:.15});
    const windows=[],bands=[],fins=[],panels=[];const matrix=new THREE.Matrix4();const pos=new THREE.Vector3();const quat=new THREE.Quaternion();const scale=new THREE.Vector3();
    const add=(arr,x,y,z,angle,w,h,d)=>{pos.set(x,y,z);quat.setFromAxisAngle(UP,angle);scale.set(w,h,d);matrix.compose(pos,quat,scale);arr.push(matrix.clone())};
    for(const ring of [b.footprint,...b.holes]){
      const pts=ring[0][0]===ring.at(-1)[0]&&ring[0][1]===ring.at(-1)[1]?ring.slice(0,-1):ring;const sign=signedArea(pts)>0?1:-1;
      for(let i=0;i<pts.length;i++){
        const a=pts[i],c=pts[(i+1)%pts.length],dx=c[0]-a[0],dz=c[1]-a[1],len=Math.hypot(dx,dz);if(len<1)continue;const angle=-Math.atan2(dz,dx);const nx=sign*dz/len,nz=-sign*dx/len;
        const spacing=p.spacing||3.2;const count=Math.floor((len-1.4)/spacing);const ww=p.windowWidth||1.75;const wh=p.windowHeight||1.8;
        if(p.style==='mosaic'){
          const cols=Math.max(1,Math.round(len/1.7)),rows=Math.round(height/1.45);
          for(let row=0;row<rows;row++)for(let col=0;col<cols;col++){
            const t=(col+.5)/cols;add(panels,a[0]+dx*t+nx*.13,(row+.5)*height/rows,a[1]+dz*t+nz*.13,angle,len/cols-.06,height/rows-.06,.16);
          }
          continue;
        }
        for(let f=0;f<floors;f++){
          if(lifted&&f<2)continue;
          if(p.bands!==false)add(bands,(a[0]+c[0])/2+nx*.12,(f+1)*height/floors-.16,(a[1]+c[1])/2+nz*.12,angle,len+.05,p.bandHeight||.32,.28);
          for(let j=0;j<count;j++){
            const t=(j+1)/(count+1),x=a[0]+dx*t+nx*.10,z=a[1]+dz*t+nz*.10;
            const ww2=p.style==='vertical'?(j%3===0?ww*1.8:ww):p.topSmall&&f===floors-1?ww*.7:ww;
            add(windows,x,f*height/floors+height/floors*.57,z,angle,Math.min(ww2,len/count*.85),p.topSmall&&f===floors-1?wh*.7:wh,.12);
            if(p.fins)add(fins,x-ww*.68*dx/len,f*height/floors+height/floors*.54,z-ww*.68*dz/len,angle,.18,height/floors-.12,p.style==='fins'?1:.65);
            if(p.columns&&j%2===0)add(fins,x-ww*.67*dx/len,f*height/floors+height/floors/2,z-ww*.67*dz/len,angle,.23,height/floors,.3);
          }
        }
        add(bands,(a[0]+c[0])/2+nx*.08,height+.32,(a[1]+c[1])/2+nz*.08,angle,len+.3,.6,.34);
        if(p.roofOverhang)add(bands,(a[0]+c[0])/2+nx*.4,height+.12,(a[1]+c[1])/2+nz*.4,angle,len+1,.3,1.1);
        if(lifted){for(let j=0;j<Math.floor(len/7);j++){const t=(j+.5)/Math.floor(len/7);add(fins,a[0]+dx*t-nx*1.8,3.6,a[1]+dz*t-nz*1.8,angle,.7,7.2,.7);}}
      }
    }
    for(const [mat,arr] of [[glassMat,windows],[trimMat,bands],[trimMat,fins]]){if(!arr.length)continue;const m=new THREE.InstancedMesh(new THREE.BoxGeometry(1,1,1),mat,arr.length);arr.forEach((v,i)=>m.setMatrixAt(i,v));m.castShadow=false;group.add(m)}
    if(panels.length){const m=new THREE.InstancedMesh(new THREE.BoxGeometry(1,1,1),new THREE.MeshStandardMaterial({roughness:.38,metalness:.12}),panels.length);const palette=['#5d9299','#96b1ae','#bcc6c0','#7ca5a6','#416b78','#b4c2be'];panels.forEach((v,i)=>{m.setMatrixAt(i,v);m.setColorAt(i,new THREE.Color(palette[(i*7+Math.floor(i/5))%palette.length]))});group.add(m);}
    // Optional volumes are deliberately schematic. Their location/dimensions remain estimates.
    if(p.roofBox){const box=b.box;const m=new THREE.Mesh(new THREE.BoxGeometry(Math.min(box.width*.25,8),2.8,Math.min(box.depth*.35,7)),trimMat);m.position.set(box.center[0],height+1.4,box.center[1]);m.rotation.y=-box.angle;m.castShadow=true;group.add(m)}
    return group;
  }
  updateMode(){
    this.renderer.shadowMap.needsUpdate=true;
    for(const [id,m] of this.models){const showDetail=!!m.details&&this.detailed&&this.view==='3d';m.base.visible=this.view==='3d'&&!showDetail;m.outline.visible=m.base.visible;m.flat.visible=this.view==='2d';m.flatOutline.visible=m.flat.visible;if(m.details)m.details.visible=showDetail;if(m.b.lining)m.b.lining.visible=showDetail;}
    this.needsRender=true;
  }
  // One finger (or left drag) moves the map; two fingers (or right drag) turn the view, pinch zooms.
  applyGestures(){const c=this.controls,flat=this.view==='2d';c.mouseButtons.LEFT=THREE.MOUSE.PAN;c.mouseButtons.RIGHT=flat?THREE.MOUSE.PAN:THREE.MOUSE.ROTATE;c.touches.ONE=THREE.TOUCH.PAN;c.touches.TWO=flat?THREE.TOUCH.DOLLY_PAN:THREE.TOUCH.DOLLY_ROTATE;}
  setDetail(value){this.detailed=value;this.updateMode()}
  setView(view){if(this.view===view)return;this.view=view;this.isolate(null);this.controls.enableRotate=view==='3d';this.applyGestures();const target=this.controls.target.clone();const distance=this.camera.position.distanceTo(target);this.camera.position.copy(target).add(view==='2d'?new THREE.Vector3(0,distance,.01):new THREE.Vector3(-.65,.95,1).normalize().multiplyScalar(distance));this.camera.up.set(0,1,0);this.controls.update();this.updateMode()}
  select(id){if(!id)this.isolate(null);this.selected=id;for(const {el,b} of this.labelElements)el.classList.toggle('selected',b.id===id);for(const [key,m] of this.models){m.flat.material.color.set(key===id?'#5cae4a':m.b.review?'#9ccf8e':m.b.geometryStatus==='schematic'?'#d2bd96':'#c6cecd');m.base.material.emissive.set(key===id?'#1f4a17':'#000000');m.base.material.emissiveIntensity=.15;}
    if(this.selectionOutline){this.scene.remove(this.selectionOutline);this.selectionOutline.geometry.dispose();this.selectionOutline.material.dispose()}
    const b=this.data.buildings.find(b=>b.id===id);if(b){const points=b.footprint.map(([x,z])=>new THREE.Vector3(x,b.base+(this.view==='2d'?1:this.detailed&&b.review?.3:(this.detailed?b.detailHeight||b.height:b.height)+.8),z));this.selectionOutline=new THREE.Line(new THREE.BufferGeometry().setFromPoints(points),new THREE.LineBasicMaterial({color:'#1f776d'}));this.scene.add(this.selectionOutline)}this.needsRender=true;
  }
  focus(b,close=true){
    this.isolate(null);
    const aspect=this.container.clientWidth/this.container.clientHeight;
    const span=close?Math.max(b.box.width,b.box.depth)*Math.max(3.0,1.65/aspect):700;
    const zoom=Math.min(25,this.frustum/span);
    const target=new THREE.Vector3(b.center[0],b.base+(b.detailHeight||b.height)*.45,b.center[1]);
    this.moveTo(this.offsetForInspector(target,zoom),zoom);
  }
  offsetForInspector(target,zoom){
    const panel=document.getElementById('inspector');if(!panel||panel.hidden)return target;
    const mobile=window.innerWidth<=760,worldHeight=this.frustum/zoom;
    const axis=new THREE.Vector3(mobile?0:1,mobile?1:0,0).applyQuaternion(this.camera.quaternion);
    const shift=mobile?-worldHeight*.20:worldHeight*(panel.offsetWidth+24)/this.container.clientHeight*.45;
    return target.addScaledVector(axis,shift);
  }
  facade(b,side=false){
    if(this.view!=='3d')return;
    this.isolate(b.id);this.facadeSide=side;
    const directions={
      '1':[[-.55,.22,1],[1,.22,.65]],'2':[[-.5,.2,1],[-1,.24,.5]],
      '3':[[.45,.2,1],[1,.23,.5]],'5':[[.65,.2,1],[1,.24,.5]],
      '6':[[-.55,.2,1],[-1,.23,.5]],'7':[[-1,.2,.6],[-1,.24,-.5]],
      '8':[[.65,.12,-1],[1,.12,-.45]],'9':[[1,.2,.65],[1,.24,-.5]],
      '10':[[.2,.2,-1],[.8,.24,-1]],'15-1':[[.08,.14,-1],[.7,.3,-1]],'16-1':[[1,.23,-.4],[.6,.26,-1]],'17':[[.15,.17,1],[.7,.25,1]],'20':[[.05,.21,1],[.65,.27,1]],'21':[[.2,.2,1],[.8,.24,1]],'22':[[.2,.2,1],[.8,.24,1]],'23':[[.3,.2,1],[1,.25,.5]],'25-1':[[.18,.23,1],[.8,.26,1]],'28':[[.3,.2,-1],[1,.23,-.6]],'29':[[.08,.16,1],[.65,.23,1]],'30':[[1,.2,.15],[1,.25,1]],'30-2':[[.12,.2,1],[-1,.28,.7]]
    };
    const a=b.box.angle,local=(directions[b.number]?new THREE.Vector3(...directions[b.number][side?1:0]):new THREE.Vector3(side?-1:.15,.34,side?.65:1)).normalize();
    const facadeWidth=(b.box.width*Math.abs(local.z)+b.box.depth*Math.abs(local.x))/Math.hypot(local.x,local.z);
    local.applyAxisAngle(UP,-a);
    const center=new THREE.Vector3(b.box.center[0],b.base+(b.detailHeight||b.height)*.5,b.box.center[1]);
    this.controls.target.copy(center);this.camera.position.copy(center).addScaledVector(local,1500);this.controls.update();
    const aspect=this.container.clientWidth/this.container.clientHeight;
    const zoom=this.frustum/Math.max((facadeWidth+8)/aspect*1.8,(b.detailHeight||b.height)*2.4);
    this.moveTo(this.offsetForInspector(center,zoom),zoom);
  }
  isolate(id){
    this.isolated=id;this.renderer.shadowMap.needsUpdate=true;
    this.trees.visible=!id&&this.view==='3d';
    for(const [key,m] of this.models)m.group.visible=!id||key===id;
    if(this.town)this.town.visible=!id;
    
    this.needsRender=true;
  }
  reset(scope='all'){this.isolate(null);this.scope=scope;const b=this.data.buildings.filter(b=>scope==='review'?b.review:!b.context);const minX=Math.min(...b.map(b=>b.center[0])),maxX=Math.max(...b.map(b=>b.center[0])),minZ=Math.min(...b.map(b=>b.center[1])),maxZ=Math.max(...b.map(b=>b.center[1]));const aspect=this.container.clientWidth/this.container.clientHeight;const span=Math.max((maxX-minX)/aspect,maxZ-minZ)*1.12;this.moveTo(new THREE.Vector3((minX+maxX)/2,this.groundLevel,(minZ+maxZ)/2),this.frustum/span);}
  moveTo(target,zoom){const offset=this.camera.position.clone().sub(this.controls.target);this.animation={start:performance.now(),fromTarget:this.controls.target.clone(),toTarget:target,offset,fromZoom:this.camera.zoom,toZoom:THREE.MathUtils.clamp(zoom,.45,65)};this.needsRender=true;if(reducedMotion)this.animation.start-=600;}
  zoom(factor){this.camera.zoom=THREE.MathUtils.clamp(this.camera.zoom*factor,.45,65);this.camera.updateProjectionMatrix();this.controls.update();this.needsRender=true;this.animation=null}
  north(){const d=this.camera.position.distanceTo(this.controls.target);this.camera.position.copy(this.controls.target).add(this.view==='2d'?new THREE.Vector3(0,d,.01):new THREE.Vector3(0,d*.8,d*.65));this.controls.update();this.needsRender=true}
  resize(){const w=this.container.clientWidth,h=this.container.clientHeight;if(!w||!h)return;if(this.walker){this.walker.camera.aspect=w/h;this.walker.camera.updateProjectionMatrix();}const aspect=w/h;this.frustum=2450;this.camera.left=-this.frustum*aspect/2;this.camera.right=this.frustum*aspect/2;this.camera.top=this.frustum/2;this.camera.bottom=-this.frustum/2;this.camera.updateProjectionMatrix();this.renderer.setSize(w,h);this.needsRender=true;const mobile=window.innerWidth<=760;if(this.lastMobile!==undefined&&this.lastMobile!==mobile){const b=this.data.buildings.find(b=>b.id===this.selected);if(b){if(this.isolated)this.facade(b,this.facadeSide);else this.focus(b,true);}else this.reset(this.scope);}this.lastMobile=mobile;}
  // Where a visit starts: outside the main gate, facing it. The last number is the camera's turn.
  gateFront(){const g=this.props.gateAt,x=g.x-g.uz*34,z=g.z+g.ux*34,campus=[-330,-560],flip=Math.hypot(x-campus[0],z-campus[1])<Math.hypot(g.x*2-x-campus[0],g.z*2-z-campus[1]),px=flip?g.x*2-x:x,pz=flip?g.z*2-z:z;return [px,pz,Math.atan2(px-g.x,pz-g.z)];}
  startWalk(b,onTick,cinema=false){
    if(this.walking)this.walker.leave();
    if(b?.parent)b=this.data.buildings.find(p=>p.id===b.parent);if(b&&!this.ground.inFine(...b.center,30))b=null;
    this.isolate(null);if(this.view==='2d')this.setView('3d');this.detailed=true;this.updateMode();this.select(null);this.animation=null;this.walking=true;this.controls.enabled=false;this.onTick=onTick;
    const door=b&&this.doors.get(b);
    if(door)this.walker.enter(door.x+door.nx*9,door.z+door.nz*9,Math.atan2(door.nx,door.nz));
    else this.walker.enter(...this.gateFront());
    this.walker.cinema=cinema;this.paused=false;this.sky.visible=this.people.group.visible=this.wear.group.visible=this.traffic.group.visible=this.details.group.visible=true;this.lastWalk=0;this.lampsAt=null;this.people.filled=this.traffic.filled=false;this.mapTrees.visible=false;this.daylight();this.prepare();this.renderer.setPixelRatio(Math.min(window.devicePixelRatio,1.5));
    const c=this.sun.shadow.camera,reach=this.hq&&!lite?130:95;Object.assign(c,{left:-reach,right:reach,top:reach,bottom:-reach,near:20,far:700});c.updateProjectionMatrix();this.sun.shadow.normalBias=.09;for(const {el} of this.labelElements)el.hidden=true;this.scatterAt=null;this.renderer.shadowMap.autoUpdate=false;this.renderer.shadowMap.needsUpdate=true;if(lite)this.lighten(true);
  }
  stopWalk(){
    this.walking=false;if(lite)this.lighten(false);this.walker.leave();this.controls.enabled=true;this.sky.visible=this.people.group.visible=this.wear.group.visible=this.traffic.group.visible=this.details.group.visible=false;SHARED.kSkyAt.value.z=0;this.mapTrees.visible=true;this.scene.environmentIntensity=0;this.hemi.intensity=2.1;this.hemi.color.set('#eef4f8');this.hemi.groundColor.set('#8a9478');this.sun.intensity=2.35;this.sun.color.set('#fff3df');this.renderer.toneMappingExposure=.85;Object.assign(this.scene.fog,{near:1e6,far:2e6});this.scene.background=new THREE.Color('#d6e3ea');this.thin(null);this.metre=null;this.props.scatter.update(null);this.props.lawn(null);this.lawnAt=null;this.renderer.setPixelRatio(Math.min(window.devicePixelRatio,1.5));
    const c=this.sun.shadow.camera;Object.assign(c,{left:-1800,right:1800,top:2200,bottom:-2200,near:50,far:5000});c.updateProjectionMatrix();this.sun.shadow.normalBias=this.overviewSun.bias;this.sun.position.copy(this.overviewSun.position);this.sun.target.position.set(0,this.groundLevel,0);this.sun.target.updateMatrixWorld();
    this.renderer.shadowMap.autoUpdate=false;this.renderer.shadowMap.needsUpdate=true;
    const p=this.walker.pos.clone();this.controls.target.copy(p);this.camera.position.copy(p).add(new THREE.Vector3(-.65,.95,1).normalize().multiplyScalar(3000));this.camera.zoom=9;this.camera.updateProjectionMatrix();this.needsRender=true;
  }
  // On a phone only what stands close casts a shadow, and what is lost in the haze is left out.
  lighten(on){
    this.pace=null;if(on)this.renderer.setPixelRatio(Math.min(window.devicePixelRatio,1.25));this.scene.traverse(o=>{if(!o.isMesh)return;const u=o.userData;if(u.casts===undefined)u.casts=o.castShadow;});
    for(const g of [this.farTrees,this.streetMeshes,this.town,this.furniture])g.traverse(o=>{if(o.isMesh){o.castShadow=!on&&o.userData.casts;o.visible=true;}});
  }
  nearby(p){for(const [g,far] of [[this.streetMeshes,420],[this.town,900]])for(const m of g.children){const s=m.geometry.boundingSphere;m.visible=Math.hypot(s.center.x-p.x,s.center.z-p.z)<far+s.radius;}}
  // Frames that take too long are drawn with fewer pixels.
  steady(now){const q=this.pace??={at:now,n:0};if(++q.n<45)return;const ms=(now-q.at)/q.n,r=this.renderer.getPixelRatio();this.pace={at:now,n:0};if(ms>34&&ms<400&&r>.8)this.renderer.setPixelRatio(Math.max(.8,r-.15));}
  // Mullions and rails thinner than half a pixel at their distance are skipped.
  thin(p,map=-1){
    for(const b of this.site.buildings){const d=p?Math.max(1,Math.hypot(b.center[0]-p.x,b.center[1]-p.z)-(b.reach||30)):0;
      for(const m of b.meshes){if(!m.isInstancedMesh){if(lite&&m.geometry.boundingSphere)m.visible=m.geometry.boundingSphere.radius>(p?d*.008:map*4);continue;}if(m.userData.fine===undefined){const M=new THREE.Matrix4(),s=new THREE.Vector3(),g=m.geometry;if(!g.boundingBox)g.computeBoundingBox();const e=g.boundingBox.getSize(new THREE.Vector3());let w=0;for(let i=0;i<m.count;i++){m.getMatrixAt(i,M);s.setFromMatrixScale(M).multiply(e);w=Math.max(w,s.x+s.y+s.z-Math.max(s.x,s.y,s.z)-Math.min(s.x,s.y,s.z));}m.userData.fine=w;}
        m.visible=m.userData.fine>(p?d*(lite?.004:.0015):map);}}
  }
  // Walking light: the sun or moon of the chosen time of day, shade lit by the
  // photographed sky and warm ground, and haze in the distance.
  daylight(){
    const m=MOODS[this.mood],hq=this.hq;applySky(this.sky,this.mood);this.walkSun.set(...m.sun);
    this.scene.environment=skyLight(this.renderer,this.sky,this.skyReady===this.mood?this.mood:"blank");this.scene.environmentIntensity=m.env*(hq?1:.8);
    this.hemi.intensity=m.hemi*(hq?1:1.35);this.hemi.color.set(m.sky);this.hemi.groundColor.set(m.land);this.sun.intensity=m.power;this.sun.color.set(m.light);
    this.pace=null;this.renderer.toneMappingExposure=m.exposure;Object.assign(this.scene.fog,{near:m.near,far:m.far});this.scene.fog.color.set(m.haze);this.scene.background=new THREE.Color(m.haze);this.renderer.shadowMap.needsUpdate=true;
  }
  // Pictures that only the walking view needs: sky, materials and people.
  prepare(){
    const mood=this.mood;loadSurfaces(this.renderer).then(()=>{this.needsRender=true;});this.people.load();loadLeaves();
    return skyPicture(mood).then(t=>{if(this.mood!==mood)return;SHARED.kSkyMap.value=t;this.skyReady=mood;if(this.walking){this.daylight();this.needsRender=true;}}).catch(()=>{});
  }
  // The scene as it stands, as a picture file.
  snapshot(done){this.walkFrame();this.renderer.domElement.toBlob(b=>b&&done(b),'image/jpeg',.93);}
  setTime(mood){this.mood=mood;return this.prepare();}
  lightLamps(p){const L=SHARED.kLamps.value,near=this.props.lampAt.map(l=>[Math.hypot(l[0]-p.x,l[2]-p.z),l]).filter(q=>q[0]<130).sort((a,b)=>a[0]-b[0]);L.forEach((v,i)=>near[i]?v.set(...near[i][1]):v.set(0,-1e4,0,1));}
  setQuality(high){
    setQuality(high);this.hq=high;this.pace=null;
    if(this.walking){this.daylight();const c=this.sun.shadow.camera,reach=high&&!lite?130:95;Object.assign(c,{left:-reach,right:reach,top:reach,bottom:-reach});c.updateProjectionMatrix();}
    this.needsRender=true;
  }
  // High quality draws through the effects chain; otherwise straight to the screen.
  draw(camera,walking){
    if(!this.hq){this.renderer.render(this.scene,camera);return;}
    if(!this.post){this.post=new Post(this.renderer,this.scene);this.post.aoScale=.6;if(lite){this.post.aoScale=.5;this.fx={ao:true,bloom:false,step:2};}}
    if(walking){if(!lite)this.adapt(performance.now());const f=this.fx??={ao:true,bloom:true,step:0};this.post.render(camera,{ao:f.ao,aoRadius:2.2,aoIntensity:1,aoFade:[70,200],bloom:f.bloom,grade:1,vignette:.3,warm:MOODS[this.mood].warm});return;}
    // On the map the occlusion reach follows the zoom: a few metres of shade at the foot of each wall.
    const metre=(this.camera.top-this.camera.bottom)/this.camera.zoom/Math.max(1,this.container.clientHeight);
    this.post.render(camera,{ao:true,aoRadius:THREE.MathUtils.clamp(metre*26,1.5,30),aoIntensity:.8,bloom:false,grade:.35,vignette:.12});
  }
  // A computer that cannot keep up first drops the glow, then halves the
  // occlusion buffer, then the occlusion, and finally draws fewer pixels.
  adapt(now){
    this.fx??={ao:true,bloom:true,step:0};const q=this.pace??={at:now,n:0};if(++q.n<60)return;
    const ms=(now-q.at)/q.n;this.pace={at:now,n:0};if(ms<=30||ms>=400)return;
    const f=this.fx;f.step++;
    if(f.step===1)f.bloom=false;else if(f.step===2)this.post.aoScale=.4;else if(f.step===3)f.ao=false;
    else{const r=this.renderer.getPixelRatio();if(r>.8)this.renderer.setPixelRatio(Math.max(.8,r-.15));}
  }
  walkFrame(){
    const w=this.walker,now=performance.now();w.update(now);LEAF_TIME.value=SHARED.kTime.value=now/1000%3600;const p=w.pos,step=2;this.sun.target.position.set(Math.round(p.x/step)*step,Math.round(p.y/step)*step,Math.round(p.z/step)*step);this.sun.target.updateMatrixWorld();this.sun.position.copy(this.sun.target.position).add(this.walkSun);
    this.sky.position.copy(w.camera.position);const dt=Math.min(.05,(now-(this.lastWalk||now))/1000);this.lastWalk=now;this.people.update(dt,w.camera);if(this.traffic.group.visible)this.traffic.update(dt,p);if(!this.lampsAt||this.lampsAt.distanceTo(p)>4){this.lampsAt=p.clone();this.lightLamps(p);this.wear.update(p);}this.details.update(p,now/1000,SHARED.kSkyAt.value.z);if(!this.scatterAt||this.scatterAt.distanceTo(p)>15){this.scatterAt=p.clone();this.props.scatter.update(p);this.thin(p);if(lite)this.nearby(p);}
    if(!this.lawnAt||this.lawnAt.distanceTo(p)>3){this.lawnAt=p.clone();this.props.lawn(p);}
    this.tick=(this.tick||0)+1;if(this.tick%(lite?3:2)===0)this.renderer.shadowMap.needsUpdate=true;if(lite)this.steady(performance.now());
    this.draw(w.camera,true);this.onTick?.(w);
  }
  frame(){
    // No document.hidden guard: requestAnimationFrame is already throttled in a
    // background tab, and some embedded hosts report a visible page as hidden,
    // which used to leave the canvas permanently blank.
    // A paused game keeps its last picture until something about it changes.
    if(this.walking){if(this.paused&&!this.needsRender)return;this.needsRender=false;this.walkFrame();return;}
    if(!this.needsRender&&!this.animation)return;
    if(this.animation){const a=this.animation;const t=Math.min((performance.now()-a.start)/650,1),e=1-Math.pow(1-t,3);this.controls.target.lerpVectors(a.fromTarget,a.toTarget,e);this.camera.position.copy(this.controls.target).add(a.offset);this.camera.zoom=THREE.MathUtils.lerp(a.fromZoom,a.toZoom,e);this.camera.updateProjectionMatrix();if(t===1)this.animation=null;this.needsRender=true;}
    this.controls.update();if(!this.needsRender)return;
    if(lite){const metre=(this.camera.top-this.camera.bottom)/this.camera.zoom/this.container.clientHeight/this.renderer.getPixelRatio();if(!(Math.abs(Math.log(metre/this.metre))<.2)){this.metre=metre;this.thin(null,metre);}}
    this.draw(this.camera,false);
    const w=this.container.clientWidth,h=this.container.clientHeight;const taken=[];
    for(const label of this.labelElements){const {el,b}=label;if(this.isolated&&this.isolated!==b.id){el.hidden=true;continue;}const p=new THREE.Vector3(b.center[0],b.base+(this.view==='2d'?2:(b.detailHeight||b.height)+9),b.center[1]).project(this.camera);const x=(p.x+1)*w/2,y=(-p.y+1)*h/2;const show=p.z<1&&p.z>-1&&x>12&&x<w-12&&y>12&&y<h-30&&(this.selected===b.id||!taken.some(q=>(q[0]-x)**2+(q[1]-y)**2<27**2));el.hidden=!show;if(!show)continue;el.style.transform=`translate(${x-14}px,${y-30}px)`;taken.push([x,y]);label.at=[x,y];}
    const widthMetres=(this.camera.right-this.camera.left)/this.camera.zoom;const unit=widthMetres>1200?200:widthMetres>600?100:widthMetres>200?50:20;document.getElementById('scale-label').textContent=`${unit} m`;document.getElementById('scale-bar').style.width=`${unit/widthMetres*w}px`;
    const azimuth=this.controls.getAzimuthalAngle();document.querySelector('#north svg').style.transform=`rotate(${-azimuth}rad)`;this.needsRender=false;
  }
}

// Named entrance parts of a building model tell where its doors are.
const ENTRANCE=/(entr|main|front|glass-)[a-z-]*(door|canopy|landing|step|glazing|glass)|^door|^canopy/,NOT_ENTRANCE=/stair|service|roof|terrace|balcony|garage|shutter|sign|post|column|mullion|frame/;
function entrances(root,b){
  const y=root.position.y,out=[];root.updateMatrixWorld(true);const box=new THREE.Box3(),c=new THREE.Vector3();
  root.traverse(m=>{if(!m.isMesh||!ENTRANCE.test(m.name)||NOT_ENTRANCE.test(m.name))return;box.setFromObject(m).getCenter(c);if(box.min.y-y<4.5&&!out.some(q=>Math.hypot(q[0]-c.x,q[1]-c.z)<4))out.push([c.x,c.z]);});
  return out;
}
