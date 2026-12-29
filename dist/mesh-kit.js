import * as THREE from 'three';
import { lite, release } from './device.js?v=20261225-d';
import { SURFACE_GLSL, attach } from './surface.js?v=20261225-d';

// Surface patterns are drawn in the shader from world position, so brick courses,
// panel joints and paving stay at true scale on every building without textures.
export const PAT={none:0,brick:1,panel:2,concrete:3,glass:4,asphalt:5,paving:6,brickpave:7,grass:8,seam:9,wood:10,tile:11,stone:12,smalltile:13,water:14,paint:15,lamp:16,carpaint:17,carglass:18,tactile:19,auto:20,land:21};
// Pattern 'auto' reads a plain building material: glass by its finish, brick,
// cladding and render by colour, and gives each the grain the photos show.
const PATTERN_GLSL=`
float kHash(vec2 p){vec3 q=fract(p.xyx*.1031);q+=dot(q,q.yzx+33.33);return fract((q.x+q.y)*q.z);}
float kNoise(vec2 p){vec2 i=floor(p),f=fract(p);f=f*f*(3.-2.*f);return mix(mix(kHash(i),kHash(i+vec2(1,0)),f.x),mix(kHash(i+vec2(0,1)),kHash(i+vec2(1,1)),f.x),f.y);}
float kJoint(vec2 p,vec2 size,float w){vec2 q=abs(fract(p/size)-.5)*size;vec2 d=size*.5-q;return 1.-smoothstep(w*.5,w*1.5,min(d.x,d.y));}
vec3 kSky(vec3 r){vec3 s=mix(vec3(.60,.72,.84),vec3(.13,.29,.56),pow(clamp(r.y,0.,1.),.6));if(kSkyAt.y>.001&&kOn>.5)s=kSkyLook(vec3(r.x,max(r.y,.01),r.z))*1.15;
  float a=atan(r.z,r.x),ridge=.05+.17*kNoise(vec2(a*5.,1.))+.06*kNoise(vec2(a*23.,4.));
  vec3 land=mix(vec3(.05,.075,.04),vec3(.17,.17,.15),step(.55,kNoise(vec2(a*9.,7.))))*(1.-.93*kSkyAt.z);return mix(land,s,smoothstep(ridge-.012,ridge+.012,r.y));}
// A room behind the glass, found by following the eye's line into a box: ceiling
// lights, back wall with a door, shelves along the side and desks by the window.
float kBase;
vec3 kRoom(vec2 at,vec3 d,out float on){
  vec3 R=vec3(4.4,3.6,6.);vec2 id=floor(at/R.xy),q=at-id*R.xy;float h=kHash(id+5.),e=kHash(id+57.);on=step(.5,kHash(id+71.));
  d=mix(d,vec3(1e-3),vec3(lessThan(abs(d),vec3(1e-3))));vec3 t=(step(0.,d)*R-vec3(q,0.))/d;float m=min(t.x,min(t.y,t.z));vec3 s=vec3(q,0.)+d*m;
  vec3 wall=mix(vec3(.60,.57,.50),vec3(.52,.56,.57),h),c=wall;
  if(m==t.y){if(d.y>0.){vec2 g=abs(fract(s.xz/vec2(1.46,2.))-.5);float l=step(g.x,.12)*step(g.y,.36);c=vec3(.62,.62,.59)*(1.-.12*step(.47,max(g.x,g.y)))+l*(.25+on*1.6);}else c=mix(vec3(.23,.18,.14),vec3(.27,.27,.26),step(.5,e));}
  else if(m==t.z){vec2 g=s.xy;c=wall*.92;float door=step(abs(g.x-R.x*(.2+.6*e)),.48)*step(g.y,2.1);c=mix(c,mix(vec3(.30,.19,.11),vec3(.34,.40,.42),h),door);
    float board=step(abs(g.x-R.x*(.75-.5*e)),.95)*step(abs(g.y-1.55),.55)*(1.-door);c=mix(c,h>.55?vec3(.06,.13,.10):vec3(.72,.73,.72),board);}
  else if(e>.42){float x=s.z,y=s.y;float shelf=step(y,2.05)*step(.5,x)*step(x,5.2);float b=kHash(vec2(floor(x*17.),floor(y/.36))+id);c=mix(c,mix(vec3(.20,.13,.08),mix(vec3(.13+.4*b),vec3(.14+.36*b,.13+.2*kHash(vec2(b,3.)),.12+.2*kHash(vec2(b,9.))),.55),step(.05,fract(y/.36))*step(.14,b)),shelf);}
  float near=(1.1+e*.7)/d.z;if(near<m){vec2 g=q+d.xy*near;float u=g.x/R.x;float k=kHash(vec2(floor(g.x/.9),id.y+id.x*3.));float top=.74+.42*step(.45,k)*step(.12,abs(fract(g.x/.9)-.5)*-1.+.5);if(u>.04&&u<.96&&g.y<top&&g.y>0.){c=g.y>.74?vec3(.04,.045,.05):mix(vec3(.36,.27,.18),vec3(.45),step(.5,h))*(g.y>.7?1.2:.5);s.z=1.;}}
  float day=exp(-s.z*.3)*.42+.07;return c*(day*(1.-kSkyAt.z*.96)+on*mix(.16,.62,kSkyAt.z)*vec3(1.,.93,.80));}
vec3 kAuto(vec3 c,vec2 uv,vec2 dx,vec2 dy,float px,float up,vec3 wp,vec3 wn,inout float rough,inout float metal,inout vec3 glow,inout vec2 nrm){
  float hi=max(c.r,max(c.g,c.b)),lo=min(c.r,min(c.g,c.b)),sat=(hi-lo)/max(hi,.001),lum=dot(c,vec3(.3,.59,.11));
  if(rough<.42&&metal>.1&&up<.5){
    vec2 cell=vec2(floor(uv.x/1.5),floor(uv.y/3.4));float q=kHash(cell+3.),w=fract(uv.y/3.4);
    float dye=smoothstep(.3,.6,sat);vec3 tint=mix(vec3(lum),c,dye*.8+.2);c=tint*mix(.5,.85,dye)*(.75+.5*q);
    float near=1.-smoothstep(.15,.6,px);
    float blind=near*step(.6,q)*step(1.-(q-.6)*1.9,w);
    float slat=(1.-smoothstep(.008,.038,px))*sin(uv.y*95.);
    c=mix(c,vec3(.36,.35,.31)*(.95+.15*slat),blind*.67);
    vec3 v=normalize(wp-cameraPosition),n=dot(v,wn)>0.?-wn:wn;float f=1.-clamp(-dot(v,n),0.,1.);vec3 r=reflect(v,n);r=normalize(r+(vec3(kHash(cell),kHash(cell+9.),kHash(cell+5.))-.5)*.03);
    vec3 hue=tint/max(max(tint.r,max(tint.g,tint.b)),.01);glow+=kSky(r)*mix(vec3(1.),hue,.35)*(.2+.8*pow(f,4.))*.75;
${lite?'float deep=0.;':`float deep=(1.-smoothstep(.03,.1,px))*(1.-step(.6,q)*step(1.-(q-.6)*1.9,w))*step(.02,kBase);
    if(deep>.01){vec2 k=normalize(vec2(-n.z,n.x)+vec2(1e-4,0.));vec3 d=vec3(dot(v.xz,k),v.y,max(-dot(v,n),.02));float on;vec3 room=kRoom(vec2(dot(wp.xz,k),wp.y-kBase),d,on);c*=1.-.8*deep;glow+=room*mix(vec3(1.),hue,.45)*(1.-pow(f,3.))*deep*.62;}`}
    if(kSkyAt.z>.01&&deep<.99){float on=step(.62,kHash(cell+71.));glow+=vec3(1.,.74,.42)*on*(.35+.5*kHash(cell+19.))*(.55+.45*smoothstep(0.,.8,w))*kSkyAt.z*.85*(1.-deep);}rough=.23;metal=0.;return c;}
  if(metal>.25)return c*(.94+.1*kNoise(uv*vec2(2.,.3)));
  if(up>.5){kDetail(9.,uv,dx,dy,3.,.8,.6,c,rough,nrm);return c*(.82+.2*kNoise(wp.xz*.5)+.1*kNoise(wp.xz*2.7));}
  float stain=kNoise(vec2(uv.x*1.7,uv.y*.09))*.6+kNoise(uv*.23)*.4;
  if(lum>.16&&sat<.5){vec2 s=vec2(1.2,.6);float f=1.-smoothstep(.06,.3,px);c*=1.-.2*kJoint(uv,s,.012)*f;c*=1.+(kHash(floor(uv/s))-.5)*.07*f;kDetail(1.,uv,dx,dy,2.71,.7,.7,c,rough,nrm);}
  else kDetail(2.,uv,dx,dy,2.,.8,.6,c,rough,nrm);
  // Rain leaves darker streaks under edges and near the ground line.
  return c*(.84+.24*stain)*(1.+(kHash(floor(uv*40.))-.5)*.08*(1.-smoothstep(.01,.05,px)));
}
vec3 kPattern(vec3 c,float id,vec3 wp,vec3 wn,inout float rough,inout float metal,inout vec3 glow,inout vec2 nrm){
  float up=step(.7,abs(wn.y));
  vec2 t=normalize(vec2(-wn.z,wn.x)+vec2(1e-4,0.));
  vec2 uv=mix(vec2(dot(wp.xz,t),wp.y),wp.xz,up);
  vec2 dx=dFdx(uv),dy=dFdy(uv);float px=max(length(abs(dx)+abs(dy)),1e-4);
  if(id<.5)return c;
  // Banks inside a mapped pond stand above the water: damp earth and pebbles, not blue ground.
  if(id>20.5)c=mix(c,mix(vec3(.15,.125,.085),vec3(.10,.11,.05),kNoise(wp.xz*.8)),smoothstep(.5,.72,c.b/max(c.g,.001))*step(c.r,c.b));
  if(id>20.5){float n=kNoise(wp.xz*.07),m=kNoise(wp.xz*.9),f=1.-smoothstep(.02,.12,px),e=kHash(floor(wp.xz*22.))-.5;
    if(c.g>c.r*1.04&&c.g>c.b*1.2){c=mix(c,c*vec3(1.35,1.12,.8),smoothstep(.5,.85,kNoise(wp.xz*.19+7.))*.55);kGround(6.,uv,dx,dy,2.,.85,1.,kNoise(wp.xz*.31),c,rough,nrm);return c*(.66+.34*n+.24*m+e*.3*f)*mix(1.,.72+.56*(kNoise(wp.xz*5.3)*.55+kNoise(wp.xz*16.)*.45),1.-smoothstep(.008,.05,px));}
    if(c.r>c.b*1.6){kGround(7.,uv,dx,dy,2.3,.8,1.,kNoise(wp.xz*.31),c,rough,nrm);return mix(c*(.7+.45*m+e*.45*f),vec3(.09,.13,.04),.5*smoothstep(.45,.75,kNoise(wp.xz*.5)));}
    kDetail(5.,uv,dx,dy,2.4,.9,.8,c,rough,nrm);vec2 s=vec2(.6,.6);return c*(.8+.18*n+.1*m)*(1.-.22*kJoint(wp.xz,s,.013)*(1.-smoothstep(.05,.18,px)));}
  if(id>19.5)return kAuto(c,uv,dx,dy,px,up,wp,wn,rough,metal,glow,nrm);
  if(id>3.5&&id<4.5){rough=.2;metal=.5;return kAuto(c,uv,dx,dy,px,0.,wp,wn,rough,metal,glow,nrm);}
  if(id<1.5){if(up>.5)return c*(.85+.2*kNoise(wp.xz*.9));vec2 s=vec2(.23,.076);float row=floor(uv.y/s.y);vec2 q=uv+vec2(mod(row,2.)*s.x*.5,0.);float f=1.-smoothstep(.02,.085,px),k=kHash(floor(q/s)),l=dot(c,vec3(.3,.59,.11));
    vec3 b=c*(.74+.5*k);b=mix(b,vec3(l)*vec3(.98,.86,.92),.55*step(.7,kHash(floor(q/s)+31.)));vec3 p=c*(1.+(k-.5)*.0);c=mix(c,b,f);c=mix(c,mix(vec3(.40,.37,.33),c*1.35,.35),kJoint(q,s,.011)*f*.55);if(kOn>.5){c=p*(.9+.2*kNoise(uv*1.3+3.));kDetail(0.,uv,dx,dy,1.4,1.,1.2,c,rough,nrm);}
    return c*(.86+.2*kNoise(vec2(uv.x*1.7,uv.y*.09))+.1*kNoise(uv*.23));}
  if(id<2.5){vec2 s=vec2(1.2,.6);float f=1.-smoothstep(.1,.35,px);c*=1.-.3*kJoint(uv,s,.016)*f;kDetail(5.,uv,dx,dy,2.4,.45,.35,c,rough,nrm);return c*(.965+.07*kHash(floor(uv/s))*f);}
  if(id<3.5){float f=1.-smoothstep(.1,.4,px);c*=1.-.14*kJoint(uv,vec2(1.8,.9),.014)*f;kDetail(1.,uv,dx,dy,2.71,.85,.8,c,rough,nrm);return c*(.9+.16*kNoise(uv*vec2(.9,.25)));}
  if(id<5.5){float f=1.-smoothstep(.02,.12,px);if(kOn>.5){float w=smoothstep(.6,.72,kNoise(wp.xz*.13+31.));vec3 a=c,b=c*.94;vec2 na=vec2(0.),nb=vec2(0.);float ra=rough,rb=rough;kGround(3.,uv,dx,dy,4.,1.,.9,kNoise(wp.xz*.21),a,ra,na);if(w>0.)kDetail(4.,uv,dx,dy,3.,.9,1.1,b,rb,nb);c=mix(a,b,w);nrm+=mix(na,nb,w);rough=mix(ra,rb,w);f*=.35;}return c*(.93+.1*kNoise(wp.xz*.22)+(kHash(floor(wp.xz*28.))-.5)*.16*f);}
  if(id<6.5){vec2 s=vec2(.6,.3);float row=floor(uv.y/s.y);vec2 q=uv+vec2(mod(row,2.)*.3,0.);float f=1.-smoothstep(.05,.18,px);c*=mix(1.,.86+.26*kHash(floor(q/s)),f);kDetail(5.,uv+kHash(floor(q/s))*kOn*7.,dx,dy,2.4,1.,.9,c,rough,nrm);c*=.93+.14*kNoise(wp.xz*.35);return c*(1.-.32*kJoint(q,s,.014)*f);}
  if(id<7.5){vec2 s=vec2(.22,.11);float row=floor(uv.y/s.y);vec2 q=uv+vec2(mod(row,2.)*.11,0.);float f=1.-smoothstep(.02,.09,px);c*=mix(1.,.8+.36*kHash(floor(q/s)),f);kDetail(5.,uv+kHash(floor(q/s))*kOn*7.,dx,dy,1.6,1.,.9,c,rough,nrm);c*=.9+.2*kNoise(wp.xz*.35);return c*(1.-.35*kJoint(q,s,.009)*f);}
  if(id<8.5){float n=kNoise(wp.xz*.07)*.5+kNoise(wp.xz*.6)*.3;float f=1.-smoothstep(.02,.15,px);n+=(kHash(floor(wp.xz*18.))-.5)*.2*f;if(c.r>c.g)kGround(12.,uv,dx,dy,1.8,.8,1.,kNoise(wp.xz*.31),c,rough,nrm);else kGround(6.,uv,dx,dy,2.,.85,1.,kNoise(wp.xz*.31),c,rough,nrm);return c*(.78+.42*n)*mix(1.,.72+.56*(kNoise(wp.xz*5.3)*.55+kNoise(wp.xz*16.)*.45),1.-smoothstep(.008,.05,px));}
  if(id<9.5){float f=1.-smoothstep(.06,.2,px);rough=.5;metal=.35;return c*(1.-.35*smoothstep(.86,.97,abs(fract(uv.x/.4)*2.-1.))*f);}
  if(id<10.5){float f=1.-smoothstep(.03,.12,px);c*=mix(1.,.82+.34*kHash(vec2(floor(uv.x/.16),3.)),f);kDetail(8.,uv,dx,dy,.6,.7,.5,c,rough,nrm);return c*(1.-.4*smoothstep(.85,.97,abs(fract(uv.x/.16)*2.-1.))*f);}
  if(id<11.5){float f=1.-smoothstep(.05,.2,px);float v=fract(wp.x*.7+wp.z*.7+wp.y*.0)/1.;return c*(1.-.3*smoothstep(.7,1.,abs(fract((wp.x+wp.z)/.42)*2.-1.))*f-.12*step(.8,fract(wp.y/.22))*f);}
  if(id<12.5){vec2 s=vec2(.75,.42);vec2 cell=floor(uv/s);vec2 q=uv+vec2(mod(cell.y,2.)*.3+kHash(vec2(cell.y,1.))*.2,0.);float f=1.-smoothstep(.06,.25,px);c*=mix(1.,.74+.46*kHash(floor(q/s)),f);kDetail(5.,uv+kHash(floor(q/s))*kOn*5.,dx,dy,1.9,1.,1.,c,rough,nrm);return c*(1.-.4*kJoint(q,s,.03)*f);}
  if(id<13.5){float f=1.-smoothstep(.03,.1,px);return c*(1.-.16*kJoint(uv,vec2(.2),.01)*f);}
  // Water: sky and trees mirrored in small moving ripples, darker where one looks down into it.
  if(id<14.5){vec3 v=normalize(wp-cameraPosition);vec2 a=wp.xz*1.7+vec2(kTime*.32,kTime*.21),b=wp.xz*4.3-vec2(kTime*.45,-kTime*.3);float e=.12,far=1.-smoothstep(.08,.55,px);
    vec2 g=(vec2(kNoise(a+vec2(e,0.))-kNoise(a-vec2(e,0.)),kNoise(a+vec2(0.,e))-kNoise(a-vec2(0.,e)))*.16+vec2(kNoise(b+vec2(e,0.))-kNoise(b-vec2(e,0.)),kNoise(b+vec2(0.,e))-kNoise(b-vec2(0.,e)))*.10)*far;
    // Broad swells survive at grazing angles where small capillaries alias.
    g+=.028*sin(wp.xz*vec2(2.1,3.4)+wp.zx*.83+kTime*vec2(1.1,-1.5));
    vec3 n=normalize(vec3(-g.x,1.,-g.y)),r=reflect(v,n);r.y=abs(r.y);
    float f=pow(1.-clamp(-dot(v,n),0.,1.),4.);
    float sun=max(0.,dot(r,kSunDir));
    glow+=kSky(r)*vec3(.74,.91,.96)*(.09+.75*f);
    glow+=kSunColor*(pow(sun,480.)*1.8+pow(sun,55.)*.085);
    // Fade out the undistorted environment reflection from the standard material.
    rough=.64;metal=0.;return c*(.22+.17*kNoise(wp.xz*.4))*(1.-.66*f);}
  // Studs on the yellow warning tiles at crossings.
  if(id>18.5){
    float dist=length(fract(uv/.06)-.5);
    float near=1.-smoothstep(.009,.032,px);
    return c*(1.-.22*kJoint(uv,vec2(.3),.006)*near+.28*near*(1.-smoothstep(.15,.24,dist)));
  }
  // Car body: colour under a clear coat; car windows: dark glass full of sky.
  if(id>16.5){vec3 v=normalize(wp-cameraPosition),n=dot(v,wn)>0.?-wn:wn,r=reflect(v,n);float f=1.-clamp(-dot(v,n),0.,1.);if(id>17.5){rough=.08;glow+=kSky(r)*(.09+.8*pow(f,4.))*.8;return c*.25;}rough=.3;glow+=kSky(r)*(.035+.5*pow(f,5.));return c;}
  // Lamp glass: white by day, lit after dark.
  if(id>15.5){glow+=vec3(1.,.8,.52)*kSkyAt.z*3.2;return c;}
  // Road paint: worn thin by tyres, with the asphalt showing through.
  {float w=kNoise(wp.xz*9.)*.5+kNoise(wp.xz*31.)*.5,t=smoothstep(.5,1.05,w+.25*kNoise(wp.xz*.7));c=mix(c,vec3(.17,.165,.155),t*.62);kDetail(3.,uv,dx,dy,4.,.7,.7,c,rough,nrm);return c*.93;}
}`;
// Relief: the photographed normals, turned from the wall or ground plane into
// view space, plus the pattern's own joints read as grooves. Phones skip it.
const RELIEF=lite?'#include <normal_fragment_maps>':`#include <normal_fragment_maps>
  {float kpx=length(fwidth(vKPos));vec2 dh=clamp(vec2(dFdx(kH),dFdy(kH)),-.5,.5)*.01*(1.-smoothstep(.004,.02,kpx))*(1.-.6*kOn);vec3 sx=dFdx(-vViewPosition),sy=dFdy(-vViewPosition),r1=cross(sy,normal),r2=cross(normal,sx);
   float det=dot(sx,r1)*faceDirection;normal=normalize(abs(det)*normal-sign(det)*(dh.x*r1+dh.y*r2));
   if(kOn>.5){vec3 kn=normalize(vKNormal);bool ku=abs(kn.y)>.7;vec3 T=ku?vec3(1.,0.,0.):normalize(vec3(-kn.z,0.,kn.x)),B=ku?vec3(0.,0.,1.):vec3(0.,1.,0.);
    normal=normalize(normal+mat3(viewMatrix)*(T*kNrm.x+B*kNrm.y));}}`;
function patch(material,fixed){
  material.onBeforeCompile=s=>{
    attach(s);
    s.vertexShader='flat varying float vKBase;varying vec3 vKPos;varying vec3 vKNormal;\n'+(fixed===undefined?'attribute float pat;varying float vKPat;\n':'')+s.vertexShader.replace('#include <begin_vertex>',`#include <begin_vertex>
      vec4 kp=vec4(position,1.);vec3 kn=normal;
      #ifdef USE_INSTANCING
        kp=instanceMatrix*kp;kn=mat3(instanceMatrix)*kn;
      #endif
      vKPos=(modelMatrix*kp).xyz;vKBase=modelMatrix[3].y;${fixed===undefined?`
      #ifdef USE_INSTANCING_COLOR
        if(pat<16.5||pat>17.5)vColor.rgb=color.rgb; // a car's colour is only on its body
      #endif`:''}
      vKNormal=mat3(modelMatrix)*kn;${fixed===undefined?'vKPat=pat;':''}`);
    s.fragmentShader='flat varying float vKBase;varying vec3 vKPos;varying vec3 vKNormal;\n'+(fixed===undefined?'varying float vKPat;\n':'')+s.fragmentShader
      .replace('#include <common>','#include <common>\n'+SURFACE_GLSL+PATTERN_GLSL)
      .replace('#include <metalnessmap_fragment>',`#include <metalnessmap_fragment>
      kBase=vKBase;vec2 kNrm=vec2(0.);float kL0=dot(diffuseColor.rgb,vec3(.3,.59,.11));
      diffuseColor.rgb=kPattern(diffuseColor.rgb,${fixed===undefined?'floor(vKPat+.5)':fixed.toFixed(1)},vKPos,normalize(vKNormal),roughnessFactor,metalnessFactor,totalEmissiveRadiance,kNrm);
      if(kSkyAt.z>.01)totalEmissiveRadiance+=diffuseColor.rgb*kLampLight(vKPos,normalize(vKNormal))*kSkyAt.z;
      // Darker joints and grain read as relief: the shade the pattern adds becomes a height.
      float kH=roughnessFactor>.25?log2(max(dot(diffuseColor.rgb,vec3(.3,.59,.11)),1e-3)/max(kL0,1e-3)):0.;
      roughnessFactor=min(1.,roughnessFactor*(1.-.35*clamp(kH,-.6,.3)));`)
      .replace('#include <normal_fragment_maps>',RELIEF);
  };
  material.customProgramCacheKey=()=>'kit-'+(fixed===undefined?'attr':fixed);
  return material;
}
export const patterned=(material,name)=>patch(material,PAT[name]);
export const kitMaterial=patch(new THREE.MeshStandardMaterial({vertexColors:true,roughness:.88,metalness:0}));

const colorCache=new Map();
function rgb(value){
  if(Array.isArray(value))return value;
  if(!colorCache.has(value)){const c=new THREE.Color(value);colorCache.set(value,[c.r,c.g,c.b]);}
  return colorCache.get(value);
}
// Numbers are packed as they arrive; plain arrays would hold several times the memory.
class Run {
  constructor(Type){this.a=new Type(96);this.length=0;}
room(n){n+=this.length;if(n>this.a.length){const a=new this.a.constructor(Math.max(n,this.a.length*2));a.set(this.a);this.a=a;}return this.a;}
  push(x,y,z,...more){const a=this.room(3+more.length);let n=this.length;a[n++]=x;if(y!==undefined)a[n++]=y;if(z!==undefined)a[n++]=z;for(const v of more)a[n++]=v;return this.length=n;}
  put3(x,y,z){const a=this.room(3),n=this.length;a[n]=x;a[n+1]=y;a[n+2]=z;this.length=n+3;}
  put4(x,y,z,w){const a=this.room(4),n=this.length;a[n]=x;a[n+1]=y;a[n+2]=z;a[n+3]=w;this.length=n+4;}
  put1(x){this.room(1)[this.length++]=x;}
  pack(Type=this.a.constructor){return Type===this.a.constructor?this.a.slice(0,this.length):Type.from(this.a.subarray(0,this.length));}
}
// Growing triangle soup: many boxes and quads, one draw call.
export class Kit {
  constructor(){this.p=new Run(Float32Array);this.n=new Run(Int8Array);this.c=new Run(lite?Uint8ClampedArray:Float32Array);this.t=new Run(Float32Array);this.i=new Run(Uint32Array);}
  get empty(){return !this.i.length;}
  vertex(x,y,z,nx,ny,nz,c,t){this.p.put3(x,y,z);this.n.put4(Math.round(nx*127),Math.round(ny*127),Math.round(nz*127),0);if(lite)this.c.put4(c[0]*255,c[1]*255,c[2]*255,255);else this.c.put3(c[0],c[1],c[2]);this.t.put1(t);return this.p.length/3-1;}
  // Convex planar polygon; winding follows the requested normal.
  face(points,color,pat=0,normal){
    // Newell sum: still correct when the first corners of a clipped polygon are collinear.
    const c=rgb(color);let nx=0,ny=0,nz=0;const o=points[0];
    for(let k=1;k<points.length-1;k++){const p=points[k],q=points[k+1],ax=p[0]-o[0],ay=p[1]-o[1],az=p[2]-o[2],bx=q[0]-o[0],by=q[1]-o[1],bz=q[2]-o[2];nx+=ay*bz-az*by;ny+=az*bx-ax*bz;nz+=ax*by-ay*bx;}
    const l=Math.sqrt(nx*nx+ny*ny+nz*nz);if(l<1e-9)return;nx/=l;ny/=l;nz/=l;
    const flip=normal&&nx*normal[0]+ny*normal[1]+nz*normal[2]<0;if(flip){nx=-nx;ny=-ny;nz=-nz;}
    const s=this.p.length/3;for(const v of points)this.vertex(v[0],v[1],v[2],nx,ny,nz,c,pat);
    for(let k=1;k<points.length-1;k++)flip?this.i.put3(s,s+k+1,s+k):this.i.put3(s,s+k,s+k+1);
  }
  // Box with local +x along (ux,uz) and local +z along the outward normal.
  obox(cx,y0,cz,ux,uz,w,h,d,color,pat=0,skipBack=false){
    const nx=-uz,nz=ux,a=w/2,b=d/2,y1=y0+h;
    const q=(s,t,y)=>[cx+ux*s*a+nx*t*b,y,cz+uz*s*a+nz*t*b];
    const A=q(-1,-1,y0),B=q(1,-1,y0),C=q(1,1,y0),D=q(-1,1,y0),E=q(-1,-1,y1),F=q(1,-1,y1),G=q(1,1,y1),H=q(-1,1,y1);
    this.face([D,C,G,H],color,pat,[nx,0,nz]);if(!skipBack)this.face([A,B,F,E],color,pat,[-nx,0,-nz]);
    this.face([B,C,G,F],color,pat,[ux,0,uz]);this.face([A,D,H,E],color,pat,[-ux,0,-uz]);
    this.face([E,F,G,H],color,pat,[0,1,0]);this.face([A,B,C,D],color,pat,[0,-1,0]);
  }
  box(cx,y0,cz,w,h,d,color,pat=0,angle=0){this.obox(cx,y0,cz,Math.cos(angle),-Math.sin(angle),w,h,d,color,pat);}
  // Square-section member between two arbitrary points.
  beam(a,b,w,color,pat=0,w2=w){
    const d=new THREE.Vector3(b[0]-a[0],b[1]-a[1],b[2]-a[2]),l=d.length();if(l<1e-4)return;d.divideScalar(l);
    const s=new THREE.Vector3(0,1,0).cross(d);if(s.lengthSq()<1e-6)s.set(1,0,0);s.normalize();const u=d.clone().cross(s);
    const q=(e,i,j)=>[e[0]+s.x*i*w/2+u.x*j*w2/2,e[1]+s.y*i*w/2+u.y*j*w2/2,e[2]+s.z*i*w/2+u.z*j*w2/2];
    const r=[[-1,-1],[1,-1],[1,1],[-1,1]];
    for(let k=0;k<4;k++){const [i,j]=r[k],[m,n]=r[(k+1)%4];this.face([q(a,i,j),q(a,m,n),q(b,m,n),q(b,i,j)],color,pat,[s.x*(i+m)+u.x*(j+n),s.y*(i+m)+u.y*(j+n),s.z*(i+m)+u.z*(j+n)]);}
    this.face(r.map(([i,j])=>q(a,i,j)),color,pat,[-d.x,-d.y,-d.z]);this.face(r.map(([i,j])=>q(b,i,j)),color,pat,[d.x,d.y,d.z]);
  }
  cylinder(x,y0,z,r0,r1,h,color,pat=0,sides=10,cap=true){
    const top=[];for(let k=0;k<sides;k++){const a=k/sides*Math.PI*2,b=(k+1)/sides*Math.PI*2,m=(a+b)/2;
      const A=[x+Math.cos(a)*r0,y0,z+Math.sin(a)*r0],B=[x+Math.cos(b)*r0,y0,z+Math.sin(b)*r0],C=[x+Math.cos(b)*r1,y0+h,z+Math.sin(b)*r1],D=[x+Math.cos(a)*r1,y0+h,z+Math.sin(a)*r1];
      this.face([A,B,C,D],color,pat,[Math.cos(m),0,Math.sin(m)]);top.push(D);}
    if(cap&&r1>.01)this.face(top,color,pat,[0,1,0]);
  }
  // Round limb through [x,y,z,radius] stations, smooth around and along.
  tube(stations,color,sides=8){
    const c=rgb(color),s=this.p.length/3,m=sides+1,d=new THREE.Vector3(),u=new THREE.Vector3(),v=new THREE.Vector3();
    stations.forEach((q,i)=>{const a=stations[Math.max(0,i-1)],b=stations[Math.min(stations.length-1,i+1)];d.set(b[0]-a[0],b[1]-a[1],b[2]-a[2]).normalize();u.set(1,0,0).addScaledVector(d,-d.x);if(u.lengthSq()<.05)u.set(0,0,1).addScaledVector(d,-d.z);u.normalize();v.crossVectors(d,u);
      for(let k=0;k<=sides;k++){const t=k/sides*Math.PI*2,x=u.x*Math.cos(t)+v.x*Math.sin(t),y=u.y*Math.cos(t)+v.y*Math.sin(t),z=u.z*Math.cos(t)+v.z*Math.sin(t);this.vertex(q[0]+x*q[3],q[1]+y*q[3],q[2]+z*q[3],x,y,z,c,0);}});
    for(let i=1;i<stations.length;i++)for(let k=0;k<sides;k++){const a=s+(i-1)*m+k,b=a+m;this.i.push(a,a+1,b,a+1,b+1,b);}
  }
  sphere(x,y,z,rx,ry,rz,color,pat=0,w=8,h=5){
    const c=rgb(color),s=this.p.length/3;
    for(let j=0;j<=h;j++){const v=j/h*Math.PI;for(let i=0;i<=w;i++){const u=i/w*Math.PI*2,nx=Math.sin(v)*Math.cos(u),ny=Math.cos(v),nz=Math.sin(v)*Math.sin(u);this.vertex(x+nx*rx,y+ny*ry,z+nz*rz,nx,ny,nz,c,pat);}}
    for(let j=0;j<h;j++)for(let i=0;i<w;i++){const a=s+j*(w+1)+i,b=a+w+1;this.i.push(a,a+1,b,a+1,b+1,b);}
  }
  polygon(points,y,color,pat=0,up=true,holes=[]){
    const c=rgb(color),v=p=>new THREE.Vector2(p[0],p[1]);
    const outer=points.map(v),inner=holes.map(h=>h.map(v));
    const tri=THREE.ShapeUtils.triangulateShape(outer,inner),all=[...points,...holes.flat()],f=typeof y==='function'?y:()=>y;
    const s=this.p.length/3;for(const p of all)this.vertex(p[0],f(p[0],p[1]),p[1],0,up?1:-1,0,c,pat);
    for(const [a,b,d] of tri){const A=all[a],B=all[b],D=all[d],cross=(B[0]-A[0])*(D[1]-A[1])-(B[1]-A[1])*(D[0]-A[0]);
      (cross<0)===up?this.i.push(s+a,s+b,s+d):this.i.push(s+a,s+d,s+b);}
  }
  prism(points,y0,h,color,pat=0,topColor=color,topPat=pat,sign=ringSign(points)){
    for(let k=0;k<points.length;k++){const a=points[k],b=points[(k+1)%points.length],dx=b[0]-a[0],dz=b[1]-a[1];if(Math.hypot(dx,dz)<.02)continue;
      this.face([[a[0],y0,a[1]],[b[0],y0,b[1]],[b[0],y0+h,b[1]],[a[0],y0+h,a[1]]],color,pat,[sign*dz,0,-sign*dx]);}
    this.polygon(points,y0+h,topColor,topPat,true);if(y0>.6)this.polygon(points,y0,color,pat,false);
  }
  geometry(){
    const g=new THREE.BufferGeometry();
    g.setAttribute('position',new THREE.BufferAttribute(this.p.pack(),3));g.setAttribute('normal',new THREE.BufferAttribute(this.n.pack(),4,true));
    g.setAttribute('color',new THREE.BufferAttribute(this.c.pack(),lite?4:3,lite));g.setAttribute('pat',new THREE.BufferAttribute(this.t.pack(),1));
    g.setIndex(new THREE.BufferAttribute(this.i.pack(this.p.length/3>65535?Uint32Array:Uint16Array),1));
    this.p=this.n=this.c=this.t=this.i=null;return g;
  }
  // `kept` shapes stay readable for picking and collisions.
  mesh(cast=true,receive=true,kept=false){const g=this.geometry(),m=new THREE.Mesh(kept?g:release(g),kitMaterial);m.castShadow=cast;m.receiveShadow=receive;return m;}
}
export const signedArea=p=>p.reduce((a,x,i)=>{const y=p[(i+1)%p.length];return a+x[0]*y[1]-y[0]*x[1];},0)/2;
export const ringSign=p=>signedArea(p)>0?1:-1;
export const openRing=p=>p.length>1&&Math.hypot(p[0][0]-p.at(-1)[0],p[0][1]-p.at(-1)[1])<.01?p.slice(0,-1):p;
export function inside(x,z,q){let r=false;for(let i=0,j=q.length-1;i<q.length;j=i++){const a=q[i],b=q[j];if((a[1]>z)!==(b[1]>z)&&x<(b[0]-a[0])*(z-a[1])/(b[1]-a[1])+a[0])r=!r;}return r;}
export function segmentDistance(x,z,a,b){const dx=b[0]-a[0],dz=b[1]-a[1],l=dx*dx+dz*dz,t=l?Math.max(0,Math.min(1,((x-a[0])*dx+(z-a[1])*dz)/l)):0;return Math.hypot(x-a[0]-t*dx,z-a[1]-t*dz);}
export function ringDistance(x,z,q){let m=1e9;for(let i=0;i<q.length;i++)m=Math.min(m,segmentDistance(x,z,q[i],q[(i+1)%q.length]));return m;}
// Keep the side where (p-o)·n >= 0.
export function clip(points,ox,oz,nx,nz){
  const out=[],d=p=>(p[0]-ox)*nx+(p[1]-oz)*nz;
  for(let i=0;i<points.length;i++){const a=points[i],b=points[(i+1)%points.length],da=d(a),db=d(b);if(da>=0)out.push(a);if((da>=0)!==(db>=0)){const t=da/(da-db);out.push([a[0]+(b[0]-a[0])*t,a[1]+(b[1]-a[1])*t]);}}
  return out.filter((p,i)=>{const q=out[(i+1)%out.length];return Math.hypot(p[0]-q[0],p[1]-q[1])>.03;});
}
export function offsetRing(points,distance,sign=ringSign(points)){
  const n=points.length,out=[];
  for(let i=0;i<n;i++){const p=points[(i-1+n)%n],q=points[i],r=points[(i+1)%n];
    const e=(a,b)=>{const dx=b[0]-a[0],dz=b[1]-a[1],l=Math.hypot(dx,dz)||1;return [sign*dz/l,-sign*dx/l];};
    const a=e(p,q),b=e(q,r);let x=a[0]+b[0],z=a[1]+b[1];const l=Math.hypot(x,z);if(l<1e-6){out.push([q[0]+a[0]*distance,q[1]+a[1]*distance]);continue;}
    x/=l;z/=l;const k=distance/Math.max(.4,a[0]*x+a[1]*z);out.push([q[0]+x*k,q[1]+z*k]);}
  return out;
}
export function random(seed){let s=seed>>>0||1;return()=>{s=Math.imul(s^s>>>15,1|s);s^=s+Math.imul(s^s>>>7,61|s);return((s^s>>>14)>>>0)/4294967296;};}
