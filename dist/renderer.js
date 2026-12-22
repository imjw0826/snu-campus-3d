import * as THREE from 'three';
import { OrbitControls } from './assets/OrbitControls.js';
import { createBuildingStructure } from './building-structures.js?v=20261222-a';
import { openRing, inside, ringDistance } from './mesh-kit.js?v=20261222-a';
import { Terrain, isWalk } from './terrain.js?v=20261222-a';
import { createArchitecture, describe } from './architecture.js?v=20261222-a';
import { Streets } from './streets.js?v=20261222-a';
import { Furniture } from './furniture.js?v=20261222-a';
import { Walker } from './walk.js?v=20261222-a';

const UP = new THREE.Vector3(0,1,0);
const reducedMotion = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
const material = color => new THREE.MeshStandardMaterial({color,roughness:.92,metalness:0});
const signedArea = p => p.reduce((a,x,i)=>{const y=p[(i+1)%p.length];return a+x[0]*y[1]-y[0]*x[1]},0)/2;
function shapeOf(points,holes=[]){
  const shape=new THREE.Shape(points.map(([x,z])=>new THREE.Vector2(x,-z)));
  holes.forEach(p=>shape.holes.push(new THREE.Path(p.map(([x,z])=>new THREE.Vector2(x,-z)))));
  return shape;
}
function geometryOf(points,height,holes=[]){
  const g=height?new THREE.ExtrudeGeometry(shapeOf(points,holes),{depth:height,bevelEnabled:false,steps:1}):new THREE.ShapeGeometry(shapeOf(points,holes));
  g.rotateX(-Math.PI/2);return g;
}
export class CampusRenderer {
  constructor(container,labels,data,profiles,onSelect){
    this.container=container;this.data=data;this.profiles=profiles;this.onSelect=onSelect;this.view='3d';this.scope='all';this.detailed=true;this.selected=null;this.models=new Map();this.labelElements=[];this.picks=[];this.needsRender=true;
    this.scene=new THREE.Scene();this.scene.background=new THREE.Color('#edf0ed');
    this.camera=new THREE.OrthographicCamera(-1000,1000,1000,-1000,1,14000);this.camera.position.set(-450,2600,2000);
    this.renderer=new THREE.WebGLRenderer({antialias:true,alpha:false,powerPreference:'high-performance'});this.renderer.setPixelRatio(Math.min(window.devicePixelRatio,2));this.renderer.setClearColor('#edf0ed');this.renderer.outputColorSpace=THREE.SRGBColorSpace;this.renderer.toneMapping=THREE.ACESFilmicToneMapping;this.renderer.toneMappingExposure=.85;this.renderer.shadowMap.enabled=true;this.renderer.shadowMap.autoUpdate=false;this.renderer.shadowMap.needsUpdate=true;this.renderer.shadowMap.type=THREE.PCFSoftShadowMap;
    this.renderer.domElement.setAttribute('aria-label','서울대학교 캠퍼스 3D 지도');this.renderer.domElement.setAttribute('role','img');container.append(this.renderer.domElement);
    this.controls=new OrbitControls(this.camera,this.renderer.domElement);this.controls.enableDamping=true;this.controls.dampingFactor=.1;this.controls.minZoom=.45;this.controls.maxZoom=65;this.controls.maxPolarAngle=Math.PI*.46;this.controls.minPolarAngle=.015;this.controls.screenSpacePanning=true;this.controls.addEventListener('change',()=>{this.needsRender=true});
    this.scene.add(new THREE.HemisphereLight('#ffffff','#b2bcbd',2.25));
    const sun=new THREE.DirectionalLight('#ffffff',2.15);sun.position.set(-1000,2000,-600);sun.castShadow=true;sun.shadow.mapSize.set(4096,4096);Object.assign(sun.shadow.camera,{left:-1800,right:1800,top:2200,bottom:-2200,near:50,far:5000});sun.shadow.normalBias=1.1;sun.shadow.bias=-.0002;sun.shadow.radius=3;this.scene.add(sun);this.scene.add(sun.target);
    this.sun=sun;this.overviewSun={position:sun.position.clone(),bias:sun.shadow.normalBias};
    const env=new THREE.Scene();env.add(skyDome(50));const pmrem=new THREE.PMREMGenerator(this.renderer);this.scene.environment=pmrem.fromScene(env,.02).texture;this.scene.environmentIntensity=.32;pmrem.dispose();
    this.sky=skyDome(4600);this.sky.visible=false;this.scene.add(this.sky);
    for(const b of data.buildings.filter(b=>b.review)){
      const el=document.createElement('button');el.className='map-label';el.textContent=b.number;el.setAttribute('tabindex','-1');el.title=`${b.number}동 ${b.name}`;el.addEventListener('click',e=>{e.stopPropagation();onSelect(b.id)});labels.append(el);this.labelElements.push({el,b});
    }
    this.raycaster=new THREE.Raycaster();this.pointer=new THREE.Vector2();let pointerDown;
    this.renderer.domElement.addEventListener('pointerdown',e=>{pointerDown=[e.clientX,e.clientY]});
    this.renderer.domElement.addEventListener('pointerup',e=>{if(e.button!==0||!pointerDown||Math.hypot(e.clientX-pointerDown[0],e.clientY-pointerDown[1])>5)return;const rect=this.renderer.domElement.getBoundingClientRect();this.pointer.set((e.clientX-rect.left)/rect.width*2-1,-(e.clientY-rect.top)/rect.height*2+1);this.raycaster.setFromCamera(this.pointer,this.camera);const hit=this.raycaster.intersectObjects(this.picks,false).find(h=>this.isVisible(h.object));if(hit)this.onSelect(hit.object.userData.id)});
    this.frustum=2450;
    document.addEventListener('visibilitychange',()=>{this.needsRender=true});
  }
  isVisible(object){for(let item=object;item;item=item.parent)if(!item.visible)return false;return true;}
  // Terrain first, then buildings (their doors shape the paths), then streets and props.
  async build(progress=()=>{}){
    const step=async(text)=>{progress(text);await new Promise(done=>setTimeout(done,16));},data=this.data;for(const b of data.buildings)b.handmade=b.review&&!this.profiles[b.number||b.name]?.mass;
    await step('지형을 만드는 중');settleSchematic(data);this.terrain=new Terrain(data);this.scene.add(this.terrain.meshes(data));
    await step('길과 보도를 까는 중');this.streets=new Streets(data,this.terrain);this.streets.build();
    this.doors=new Map(data.buildings.map(b=>[b,this.streets.doorway(b)]));this.passages=findPassages(data);
    this.streetGroup=this.streets.meshes();this.scene.add(this.streetGroup);
    await step('건물을 세우는 중');this.createBuildings();
    await step('나무와 벤치를 놓는 중');this.furniture=new Furniture(data,this.terrain,this.streets,this.doors);this.trees=this.furniture.extra;this.scene.add(this.trees);
    this.walker=new Walker(this,{terrain:this.terrain,streets:this.streets,buildings:data.buildings,solids:this.furniture.solids,passages:this.passages,platforms:this.platforms,tiers:this.tiers,water:data.land.filter(l=>l.type==='water')},{});
    this.observer=new ResizeObserver(()=>this.resize());this.observer.observe(this.container);this.resize();this.reset();this.renderer.setAnimationLoop(()=>this.frame());
  }
  createBuildings(){
    this.platforms=[];this.tiers=[];
    for(const b of this.data.buildings){
      const group=new THREE.Group();group.userData.id=b.id;group.position.y=b.ground;
      const baseMat=material(b.review?'#72b1a7':b.geometryStatus==='schematic'?'#cab995':'#dce0df');const box=b.box;
      const base=new THREE.Mesh(new THREE.BoxGeometry(box.width,b.height,box.depth),baseMat);base.position.set(box.center[0],b.height/2,box.center[1]);base.rotation.y=-box.angle;base.castShadow=true;base.receiveShadow=true;base.userData.id=b.id;group.add(base);this.picks.push(base);
      const outline=new THREE.LineSegments(new THREE.EdgesGeometry(base.geometry),new THREE.LineBasicMaterial({color:b.review?'#59958b':'#b9c3c1',transparent:true,opacity:.45}));outline.position.copy(base.position);outline.rotation.copy(base.rotation);group.add(outline);
      const flat=new THREE.Mesh(geometryOf(b.footprint,0,b.holes),new THREE.MeshBasicMaterial({color:b.review?'#9ccf8e':b.geometryStatus==='schematic'?'#d2bd96':'#c6cecd'}));flat.position.y=.7;flat.material.depthTest=false;flat.renderOrder=5;flat.visible=false;flat.userData.id=b.id;group.add(flat);this.picks.push(flat);
      const flatOutline=new THREE.LineSegments(new THREE.EdgesGeometry(geometryOf(b.footprint,0,b.holes)),new THREE.LineBasicMaterial({color:b.review?'#6aa85b':'#a2b0b0'}));flatOutline.position.y=.72;flatOutline.material.depthTest=false;flatOutline.renderOrder=6;flatOutline.visible=false;group.add(flatOutline);
      const details=this.createDetailed(b);if(details)group.add(details);
      this.models.set(b.id,{group,base,outline,flat,flatOutline,details});this.scene.add(group);
    }
    this.updateMode();
  }
  createDetailed(b){
    const structure=createBuildingStructure(b);
    if(structure){foundation(structure.group,b);b.detailHeight=structure.height;const group=bake(structure.group,b.id);group.traverse(m=>{if(m.isMesh&&!m.isInstancedMesh)this.picks.push(m);});return group;}
    const spec=describe(b,this.profiles),made=createArchitecture(b,spec,{entry:this.doors.get(b),passages:this.passages.filter(p=>p.building===b)});
    b.detailHeight=made.height;b.wallSign=made.sign;const [ox,oz]=b.box.center,shift=q=>q&&q.map(([x,z])=>[x+ox,z+oz]);
    b.open=made.open.map(o=>({inner:shift(o.inner),outer:shift(o.outer),extra:o.extra?.map(shift)}));b.openOnly=!!spec.bespoke&&b.open.length>0;
    for(const p of made.platforms)this.platforms.push({...p,ground:b.ground});if(made.tiers)this.tiers.push({...made.tiers,x:made.tiers.x+ox,z:made.tiers.z+oz,ground:b.ground});
    made.mesh.position.set(ox,0,oz);this.picks.push(made.mesh);return made.mesh;
  }
  updateMode(){
    this.renderer.shadowMap.needsUpdate=true;
    for(const [id,m] of this.models){const showDetail=!!m.details&&this.detailed&&this.view==='3d';m.base.visible=this.view==='3d'&&!showDetail;m.outline.visible=m.base.visible;m.flat.visible=this.view==='2d';m.flatOutline.visible=m.flat.visible;if(m.details)m.details.visible=showDetail;}
    this.needsRender=true;
  }
  setDetail(value){this.detailed=value;this.updateMode()}
  setView(view){if(this.view===view)return;this.view=view;this.isolate(null);this.controls.enableRotate=view==='3d';this.controls.mouseButtons.LEFT=view==='2d'?THREE.MOUSE.PAN:THREE.MOUSE.ROTATE;this.controls.touches.ONE=view==='2d'?THREE.TOUCH.PAN:THREE.TOUCH.ROTATE;const target=this.controls.target.clone();const distance=this.camera.position.distanceTo(target);this.camera.position.copy(target).add(view==='2d'?new THREE.Vector3(0,distance,.01):new THREE.Vector3(-.65,.95,1).normalize().multiplyScalar(distance));this.camera.up.set(0,1,0);this.controls.update();this.updateMode()}
  select(id){if(!id)this.isolate(null);this.selected=id;for(const {el,b} of this.labelElements)el.classList.toggle('selected',b.id===id);for(const [key,m] of this.models){m.flat.material.color.set(key===id?'#5cae4a':this.data.buildings.find(b=>b.id===key).review?'#9ccf8e':this.data.buildings.find(b=>b.id===key).geometryStatus==='schematic'?'#d2bd96':'#c6cecd');m.base.material.emissive.set(key===id?'#1f4a17':'#000000');m.base.material.emissiveIntensity=.15;}
    if(this.selectionOutline){this.scene.remove(this.selectionOutline);this.selectionOutline.geometry.dispose();this.selectionOutline.material.dispose()}
    const b=this.data.buildings.find(b=>b.id===id);if(b){const points=b.footprint.map(([x,z])=>new THREE.Vector3(x,b.ground+(this.view==='2d'?1:.5),z));this.selectionOutline=new THREE.Line(new THREE.BufferGeometry().setFromPoints(points),new THREE.LineBasicMaterial({color:'#2f9e3f',depthTest:false}));this.scene.add(this.selectionOutline)}this.needsRender=true;
  }
  focus(b,close=true){
    this.isolate(null);
    const aspect=this.container.clientWidth/this.container.clientHeight;
    const span=close?Math.max(b.box.width,b.box.depth)*Math.max(3.0,1.65/aspect):700;
    const zoom=Math.min(25,this.frustum/span);
    const target=new THREE.Vector3(b.center[0],b.ground+(b.detailHeight||b.height)*.45,b.center[1]);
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
    const door=!directions[b.number]&&this.doors.get(b);
    if(door)local.set(door.nx,0,door.nz).applyAxisAngle(UP,side?-.95:.5).setY(side?.42:.3).normalize();else local.applyAxisAngle(UP,-a);
    const center=new THREE.Vector3(b.box.center[0],b.ground+(b.detailHeight||b.height)*.5,b.box.center[1]);
    this.controls.target.copy(center);this.camera.position.copy(center).addScaledVector(local,1500);this.controls.update();
    const aspect=this.container.clientWidth/this.container.clientHeight;
    const zoom=this.frustum/Math.max((facadeWidth+8)/aspect*1.8,(b.detailHeight||b.height)*2.4);
    this.moveTo(this.offsetForInspector(center,zoom),zoom);
  }
  isolate(id){
    this.isolated=id;
    this.trees.visible=!id&&this.view==='3d';this.renderer.shadowMap.needsUpdate=true;
    for(const [key,m] of this.models)m.group.visible=!id||key===id;
    
    this.needsRender=true;
  }
  reset(scope='all'){this.isolate(null);this.scope=scope;const b=this.data.buildings.filter(b=>scope==='review'?b.review:true);const minX=Math.min(...b.map(b=>b.center[0])),maxX=Math.max(...b.map(b=>b.center[0])),minZ=Math.min(...b.map(b=>b.center[1])),maxZ=Math.max(...b.map(b=>b.center[1]));const aspect=this.container.clientWidth/this.container.clientHeight;const span=Math.max((maxX-minX)/aspect,maxZ-minZ)*1.12;this.moveTo(new THREE.Vector3((minX+maxX)/2,110,(minZ+maxZ)/2),this.frustum/span);}
  moveTo(target,zoom){const offset=this.camera.position.clone().sub(this.controls.target);this.animation={start:performance.now(),fromTarget:this.controls.target.clone(),toTarget:target,offset,fromZoom:this.camera.zoom,toZoom:THREE.MathUtils.clamp(zoom,.45,65)};this.needsRender=true;if(reducedMotion)this.animation.start-=600;}
  zoom(factor){this.camera.zoom=THREE.MathUtils.clamp(this.camera.zoom*factor,.45,65);this.camera.updateProjectionMatrix();this.controls.update();this.needsRender=true;this.animation=null}
  north(){const d=this.camera.position.distanceTo(this.controls.target);this.camera.position.copy(this.controls.target).add(this.view==='2d'?new THREE.Vector3(0,d,.01):new THREE.Vector3(0,d*.8,d*.65));this.controls.update();this.needsRender=true}
  resize(){const w=this.container.clientWidth,h=this.container.clientHeight;if(!w||!h)return;if(this.walker){this.walker.camera.aspect=w/h;this.walker.camera.updateProjectionMatrix();}const aspect=w/h;this.frustum=2450;this.camera.left=-this.frustum*aspect/2;this.camera.right=this.frustum*aspect/2;this.camera.top=this.frustum/2;this.camera.bottom=-this.frustum/2;this.camera.updateProjectionMatrix();this.renderer.setSize(w,h);this.needsRender=true;const mobile=window.innerWidth<=760;if(this.lastMobile!==undefined&&this.lastMobile!==mobile){const b=this.data.buildings.find(b=>b.id===this.selected);if(b){if(this.isolated)this.facade(b,this.facadeSide);else this.focus(b,true);}else this.reset(this.scope);}this.lastMobile=mobile;}
  startWalk(b,onTick){
    this.isolate(null);if(this.view==='2d')this.setView('3d');this.detailed=true;this.updateMode();this.select(null);this.animation=null;this.walking=true;this.controls.enabled=false;this.onTick=onTick;
    const door=b&&this.doors.get(b),g=this.furniture.gateAt;
    if(door)this.walker.enter(door.x+door.nx*9,door.z+door.nz*9,Math.atan2(door.nx,door.nz));
    else{const x=g.x-g.uz*34,z=g.z+g.ux*34,campus=[-330,-560],flip=Math.hypot(x-campus[0],z-campus[1])<Math.hypot(g.x*2-x-campus[0],g.z*2-z-campus[1]),px=flip?g.x*2-x:x,pz=flip?g.z*2-z:z;this.walker.enter(px,pz,Math.atan2(px-g.x,pz-g.z));}
    this.sky.visible=true;this.scene.fog=new THREE.Fog('#d3dfe4',220,2600);this.scene.background=new THREE.Color('#d3dfe4');this.renderer.setPixelRatio(Math.min(window.devicePixelRatio,1.5));
    const c=this.sun.shadow.camera;Object.assign(c,{left:-95,right:95,top:95,bottom:-95,near:20,far:700});c.updateProjectionMatrix();this.sun.shadow.normalBias=.09;for(const {el} of this.labelElements)el.hidden=true;this.scatterAt=null;this.renderer.shadowMap.autoUpdate=true;
  }
  stopWalk(){
    this.walking=false;this.walker.leave();this.controls.enabled=true;this.sky.visible=false;this.scene.fog=null;this.scene.background=new THREE.Color('#edf0ed');this.furniture.scatter.update(null);this.renderer.setPixelRatio(Math.min(window.devicePixelRatio,2));
    const c=this.sun.shadow.camera;Object.assign(c,{left:-1800,right:1800,top:2200,bottom:-2200,near:50,far:5000});c.updateProjectionMatrix();this.sun.shadow.normalBias=this.overviewSun.bias;this.sun.position.copy(this.overviewSun.position);this.sun.target.position.set(0,0,0);this.sun.target.updateMatrixWorld();
    this.renderer.shadowMap.autoUpdate=false;this.renderer.shadowMap.needsUpdate=true;
    const p=this.walker.pos.clone();this.controls.target.copy(p);this.camera.position.copy(p).add(new THREE.Vector3(-.65,.95,1).normalize().multiplyScalar(3000));this.camera.zoom=9;this.camera.updateProjectionMatrix();this.needsRender=true;
  }
  walkFrame(){
    const w=this.walker;w.update(performance.now());const p=w.pos,step=2;this.sun.target.position.set(Math.round(p.x/step)*step,Math.round(p.y/step)*step,Math.round(p.z/step)*step);this.sun.target.updateMatrixWorld();this.sun.position.copy(this.sun.target.position).add(new THREE.Vector3(-170,250,190));
    this.sky.position.copy(w.camera.position);if(!this.scatterAt||this.scatterAt.distanceTo(p)>15){this.scatterAt=p.clone();this.furniture.scatter.update(p);}
    this.renderer.render(this.scene,w.camera);this.onTick?.(w);
  }
  frame(){
    // No document.hidden guard: requestAnimationFrame is already throttled in a
    // background tab, and some embedded hosts report a visible page as hidden,
    // which used to leave the canvas permanently blank.
    if(this.walking){this.walkFrame();return;}
    if(!this.needsRender&&!this.animation)return;
    if(this.animation){const a=this.animation;const t=Math.min((performance.now()-a.start)/650,1),e=1-Math.pow(1-t,3);this.controls.target.lerpVectors(a.fromTarget,a.toTarget,e);this.camera.position.copy(this.controls.target).add(a.offset);this.camera.zoom=THREE.MathUtils.lerp(a.fromZoom,a.toZoom,e);this.camera.updateProjectionMatrix();if(t===1)this.animation=null;this.needsRender=true;}
    this.controls.update();if(!this.needsRender)return;this.renderer.render(this.scene,this.camera);
    const w=this.container.clientWidth,h=this.container.clientHeight;const taken=[];
    for(const {el,b} of this.labelElements){if(this.isolated&&this.isolated!==b.id){el.hidden=true;continue;}const p=new THREE.Vector3(b.center[0],b.ground+(this.view==='2d'?2:(b.detailHeight||b.height)+9),b.center[1]).project(this.camera);const x=(p.x+1)*w/2,y=(-p.y+1)*h/2;const overlap=taken.some(q=>Math.hypot(q[0]-x,q[1]-y)<27);const show=p.z<1&&p.z>-1&&x>12&&x<w-12&&y>12&&y<h-30&&(!overlap||this.selected===b.id);el.hidden=!show;el.style.transform=`translate(${x-14}px,${y-30}px)`;if(show)taken.push([x,y]);}
    const widthMetres=(this.camera.right-this.camera.left)/this.camera.zoom;const unit=widthMetres>1200?200:widthMetres>600?100:widthMetres>200?50:20;document.getElementById('scale-label').textContent=`${unit} m`;document.getElementById('scale-bar').style.width=`${unit/widthMetres*w}px`;
    const azimuth=this.controls.getAzimuthalAngle();document.querySelector('#north svg').style.transform=`rotate(${-azimuth}rad)`;this.needsRender=false;
  }
}

function skyDome(radius){
  const m=new THREE.ShaderMaterial({side:THREE.BackSide,depthWrite:false,fog:false,uniforms:{},vertexShader:'varying vec3 d;void main(){d=normalize(position);gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);}',
    fragmentShader:`varying vec3 d;float h(vec2 p){p=fract(p*vec2(123.34,456.21));p+=dot(p,p+45.32);return fract(p.x*p.y);}float n(vec2 p){vec2 i=floor(p),f=fract(p);f=f*f*(3.-2.*f);return mix(mix(h(i),h(i+vec2(1,0)),f.x),mix(h(i+vec2(0,1)),h(i+vec2(1,1)),f.x),f.y);}
    void main(){vec3 v=normalize(d);float t=max(v.y,0.);vec3 c=mix(vec3(.68,.78,.83),vec3(.20,.42,.70),pow(t,.55));vec2 q=v.xz/(t+.18)*1.4;float f=n(q)*.5+n(q*2.1)*.27+n(q*4.3)*.14+n(q*8.7)*.07;c=mix(c,vec3(.95),smoothstep(.5,.78,f)*smoothstep(.02,.25,t)*.8);
    if(v.y<0.)c=mix(vec3(.68,.78,.83),vec3(.36,.38,.33),min(1.,-v.y*5.));gl_FragColor=vec4(c,1.);
    #include <tonemapping_fragment>
    #include <colorspace_fragment>
    }`});
  const mesh=new THREE.Mesh(new THREE.SphereGeometry(radius,32,20),m);mesh.frustumCulled=false;mesh.renderOrder=-10;return mesh;
}
// Fold the many separate members of a hand-built model into one mesh per material.
function bake(root,id){
  root.updateMatrixWorld(true);const byMaterial=new Map(),out=new THREE.Group(),inverse=root.matrixWorld.clone().invert(),v=new THREE.Vector3(),n=new THREE.Matrix3();out.position.copy(root.position);out.quaternion.copy(root.quaternion);out.userData=root.userData;
  root.traverse(m=>{if(!m.isMesh)return;if(m.isInstancedMesh){out.add(m.clone());return;}if(!byMaterial.has(m.material))byMaterial.set(m.material,[]);byMaterial.get(m.material).push(m);});
  for(const [mat,list] of byMaterial){const p=[],q=[];for(const m of list){const g=m.geometry.index?m.geometry.toNonIndexed():m.geometry,x=new THREE.Matrix4().multiplyMatrices(inverse,m.matrixWorld);n.getNormalMatrix(x);const a=g.attributes.position,b=g.attributes.normal;for(let i=0;i<a.count;i++){v.fromBufferAttribute(a,i).applyMatrix4(x);p.push(v.x,v.y,v.z);v.fromBufferAttribute(b,i).applyMatrix3(n).normalize();q.push(v.x,v.y,v.z);}}
    const g=new THREE.BufferGeometry();g.setAttribute('position',new THREE.Float32BufferAttribute(p,3));g.setAttribute('normal',new THREE.Float32BufferAttribute(q,3));const mesh=new THREE.Mesh(g,mat);mesh.castShadow=mesh.receiveShadow=true;mesh.userData.id=id;out.add(mesh);}
  return out;
}
// Plinth below the hand-built models, so sloping ground never shows a gap.
function foundation(group,b){
  const m=new THREE.Mesh(geometryOf(openRing(b.footprint),2.6),material('#b3afa5'));m.position.set(0,-2.5,0);m.receiveShadow=true;
  const wrap=new THREE.Group();wrap.rotation.y=b.box.angle;m.position.set(-b.box.center[0],-2.5,-b.box.center[1]);
  wrap.add(m);group.add(wrap);
}
// Buildings known only as a point carry a placeholder box; slide it off any carriageway.
function settleSchematic(data){
  const lanes=data.roads.filter(r=>!isWalk(r.type)),hit=q=>lanes.some(r=>r.points.some((p,i)=>i&&(()=>{const a=r.points[i-1],l=Math.hypot(p[0]-a[0],p[1]-a[1]),n=Math.ceil(l/3);for(let k=0;k<=n;k++){const x=a[0]+(p[0]-a[0])*k/n,z=a[1]+(p[1]-a[1])*k/n;if(Math.abs(x-q[0][0])<40&&Math.abs(z-q[0][1])<40&&(inside(x,z,q)||ringDistance(x,z,q)<4))return true;}return false;})()));
  for(const b of data.buildings){if(b.geometryStatus!=='schematic')continue;const ring=openRing(b.footprint);if(!hit(ring))continue;
    search:for(let d=3;d<=24;d+=3)for(let a=0;a<12;a++){const x=Math.cos(a*.5236)*d,z=Math.sin(a*.5236)*d,q=ring.map(p=>[p[0]+x,p[1]+z]);if(hit(q)||data.buildings.some(o=>o!==b&&Math.abs(o.center[0]-q[0][0])<90&&Math.abs(o.center[1]-q[0][1])<90&&q.some(p=>inside(p[0],p[1],o.footprint))))continue;
      b.footprint=b.footprint.map(p=>[p[0]+x,p[1]+z]);b.center=[b.center[0]+x,b.center[1]+z];b.box={...b.box,center:[b.box.center[0]+x,b.box.center[1]+z]};break search;}}
}
// Where a mapped way enters and leaves a footprint, the building gets a real passage.
function findPassages(data){
  const out=[];for(const r of data.roads){if(r.bridge||r.area||r.type==='path')continue;const w=isWalk(r.type)?4.4:6.5;
    for(const b of data.buildings){if(b.geometryStatus==='schematic'&&!isWalk(r.type))continue;const q=b.footprint;if(!r.points.some((p,i)=>{const o=r.points[i-1]||p;return Math.min(p[0],o[0])<b.center[0]+90&&Math.max(p[0],o[0])>b.center[0]-90&&Math.min(p[1],o[1])<b.center[1]+90&&Math.max(p[1],o[1])>b.center[1]-90;}))continue;
      let enter=null,prev=null,was=inside(...r.points[0],q);if(was&&r.tunnel)enter=r.points[0];
      for(let i=1;i<r.points.length;i++){const a=r.points[i-1],c=r.points[i],l=Math.hypot(c[0]-a[0],c[1]-a[1]),n=Math.max(1,Math.ceil(l/.7));for(let k=1;k<=n;k++){const p=[a[0]+(c[0]-a[0])*k/n,a[1]+(c[1]-a[1])*k/n],now=inside(...p,q);if(now&&!was)enter=prev||a;if(!now&&was&&enter){if(Math.hypot(p[0]-enter[0],p[1]-enter[1])>4)out.push({building:b,a:enter,b:p,w,tunnel:r.tunnel});enter=null;}was=now;prev=p;}}
      if(was&&enter&&r.tunnel&&Math.hypot(prev[0]-enter[0],prev[1]-enter[1])>4)out.push({building:b,a:enter,b:prev,w,tunnel:r.tunnel});}}
  // the hand-built models have openings only where the map marks a passage
  return out.filter(p=>!p.building.handmade||p.tunnel);
}
