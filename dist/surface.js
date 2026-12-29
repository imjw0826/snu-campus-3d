import * as THREE from 'three';
import { lite } from './device.js?v=20261225-d';

// Photographed materials (Poly Haven, CC0). `surface` holds each material's
// colour relative to its own average, so a wall keeps the colour read from its
// photo and only gains the grain; `relief` holds the normal and the roughness.
// Until the pictures arrive one neutral texel stands in and nothing changes.
export const LAYER = { brick: 0, concrete: 1, plaster: 2, asphalt: 3, cracked: 4, granite: 5, grass: 6, leaves: 7, wood: 8, slab: 9, zelkova: 10, pine: 11, gravel: 12, stone: 13 };
const LAYERS = 14, blank = v => { const t = new THREE.DataArrayTexture(new Uint8Array(LAYERS * 4).map((_, i) => v[i % 4]), 1, 1, LAYERS); t.needsUpdate = true; return t; };
const sky = new THREE.DataTexture(new Uint8Array([110, 140, 180, 255]), 1, 1); sky.needsUpdate = true;
export const SHARED = {
  kTexC: { value: blank([128, 128, 128, 255]) }, kTexN: { value: blank([128, 128, 230, 255]) }, kOn: { value: 0 }, kTime: { value: 0 },
  // The sky picture that glass mirrors: x turn, y brightness, z night (0..1).
  kSunDir: { value: new THREE.Vector3() }, kSunColor: { value: new THREE.Color(0) },
  kSkyMap: { value: sky }, kSkyAt: { value: new THREE.Vector3(0, 1, 0) }, kSkyTint: { value: new THREE.Color(1, 1, 1) },
  // Nearest street lamps after dark: position and reach.
  kLamps: { value: Array.from({ length: 10 }, () => new THREE.Vector4(0, -1e4, 0, 1)) },
};
export const SURFACE_GLSL = `
precision highp sampler2DArray;
uniform sampler2DArray kTexC,kTexN;uniform float kOn,kTime;uniform sampler2D kSkyMap;uniform vec3 kSkyAt,kSkyTint,kSunDir,kSunColor;uniform vec4 kLamps[10];
vec3 kSkyLook(vec3 d){return textureLod(kSkyMap,vec2(atan(d.z,d.x)*.15915494+kSkyAt.x,clamp(acos(clamp(d.y,.004,1.))/(3.14159265*.53),0.,.94)),0.).rgb*kSkyTint*kSkyAt.y;}
void kDetail(float layer,vec2 uv,vec2 dx,vec2 dy,float size,float amt,float bump,inout vec3 c,inout float rough,inout vec2 nrm){
  vec3 q=vec3(uv.x/size,-uv.y/size,layer);dx=vec2(dx.x,-dx.y)/size;dy=vec2(dy.x,-dy.y)/size;vec3 d=textureGrad(kTexC,q,dx,dy).rgb*2.;c*=mix(vec3(1.),d*d,amt*kOn);
  ${lite ? '' : 'vec3 n=textureGrad(kTexN,q,dx,dy).rgb;nrm+=(n.xy*2.-1.)*bump*kOn;rough=mix(rough,clamp(n.z*1.05,.2,1.),.75*kOn);'}
}
// Two turned copies blended by slow noise, so open ground shows no repeat.
void kGround(float layer,vec2 uv,vec2 dx,vec2 dy,float size,float amt,float bump,float mixer,inout vec3 c,inout float rough,inout vec2 nrm){
  vec3 a=c,b=c;float ra=rough,rb=rough;vec2 na=vec2(0.),nb=vec2(0.);mat2 R=mat2(.8,.6,-.6,.8);float m=smoothstep(.42,.58,mixer);
  if(m<1.)kDetail(layer,uv,dx,dy,size,amt,bump,a,ra,na);if(m>0.){kDetail(layer,R*uv+17.3,R*dx,R*dy,size*1.31,amt,bump,b,rb,nb);nb=nb*R;}
  c=mix(a,b,m);rough=mix(ra,rb,m);nrm+=mix(na,nb,m);
}
vec3 kLampLight(vec3 wp,vec3 wn){vec3 s=vec3(0.);for(int i=0;i<10;i++){vec3 l=kLamps[i].xyz-wp;float d2=dot(l,l),r=kLamps[i].w;if(d2>r*r)continue;float d=sqrt(d2),e=1.-d/r;s+=vec3(1.,.68,.37)*(.22+.78*max(dot(l/max(d,.01),wn),0.))*e*e*(38./(d2+17.));}return s;}
`;
// Lets a plain material take the light of nearby street lamps after dark.
export function lampLit(material) {
  const before = material.onBeforeCompile, key = material.customProgramCacheKey?.() || '';
  material.onBeforeCompile = (s, r) => { before?.call(material, s, r); attach(s); s.vertexShader = 'varying vec3 vLampAt;\n' + s.vertexShader.replace('#include <project_vertex>', '#include <project_vertex>\nvLampAt=(inverse(viewMatrix)*mvPosition).xyz;');
    s.fragmentShader = 'varying vec3 vLampAt;\n' + s.fragmentShader.replace('#include <common>', s.fragmentShader.includes('vec3 kLampLight(') ? '#include <common>' : '#include <common>\n' + SURFACE_GLSL).replace('#include <lights_fragment_end>', '#include <lights_fragment_end>\nif(kSkyAt.z>.01)totalEmissiveRadiance+=diffuseColor.rgb*kLampLight(vLampAt,inverseTransformDirection(normal,viewMatrix))*kSkyAt.z;'); };
  material.customProgramCacheKey = () => 'lamp-' + key; return material;
}
export function attach(shader) { for (const k in SHARED) shader.uniforms[k] = SHARED[k]; }

const picture = async url => { const r = await fetch(url); if (!r.ok) throw new Error(url); return createImageBitmap(await r.blob()); };
export const pictureTexture = async url => {
  const image = await picture(url), t = new THREE.Texture(image); t.flipY = false; t.colorSpace = THREE.SRGBColorSpace; t.wrapS = THREE.RepeatWrapping; t.anisotropy = lite ? 1 : 4; t.generateMipmaps = false; t.minFilter = THREE.LinearFilter; t.needsUpdate = true; return t;
};
async function layers(url, tile) {
  const image = await picture(url), cv = document.createElement('canvas'); cv.width = cv.height = tile;
  const x = cv.getContext('2d', { willReadFrequently: true }), data = new Uint8Array(tile * tile * 4 * LAYERS);
  for (let i = 0; i < LAYERS; i++) {
    x.drawImage(image, (i % 4) * tile, (i >> 2) * tile, tile, tile, 0, 0, tile, tile); data.set(x.getImageData(0, 0, tile, tile).data, i * tile * tile * 4);
    await new Promise(r => setTimeout(r)); // keeps the page moving between tiles
  }
  image.close(); cv.width = 0;
  const t = new THREE.DataArrayTexture(data, tile, tile, LAYERS); t.wrapS = t.wrapT = THREE.RepeatWrapping; t.magFilter = THREE.LinearFilter; t.minFilter = THREE.LinearMipmapLinearFilter; t.generateMipmaps = true; t.anisotropy = lite ? 2 : 8;
  t.onUpdate = () => { t.image.data = null; t.onUpdate = null; }; t.needsUpdate = true; return t;
}
let loading;
export function loadSurfaces(renderer) {
  return loading ||= (async () => {
    const [c, n] = await Promise.all([layers(lite ? './assets/look/surface-small.webp' : './assets/look/surface.webp', lite ? 512 : 1024), lite ? null : layers('./assets/look/relief.webp', 1024)]);
    SHARED.kTexC.value = c; renderer.initTexture(c); if (n) { SHARED.kTexN.value = n; renderer.initTexture(n); } SHARED.kOn.value = 1;
  })().catch(e => { loading = null; console.warn('재질 사진을 불러오지 못했습니다.', e); });
}
