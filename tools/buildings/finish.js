// World-scale procedural finishes. Both the viewer and the streamed world use
// the same material. No UV seams, tile downloads or per-building texture sets.
export function finishFacades(shader) {
  shader.vertexShader = shader.vertexShader
    .replace("#include <common>", "#include <common>\nvarying vec3 facadePosition;")
    .replace(
      "#include <worldpos_vertex>",
      `#include <worldpos_vertex>
    vec4 localPoint = vec4(transformed,1.);
    #ifdef USE_INSTANCING
      localPoint = instanceMatrix * localPoint;
    #endif
    facadePosition = mat3(modelMatrix) * localPoint.xyz;`,
    );
  shader.fragmentShader = shader.fragmentShader
    .replace(
      "#include <common>",
      `#include <common>
    varying vec3 facadePosition;
    float gloss, glazing, soffit;
    float grain(vec2 p) {
      vec3 q=fract(p.xyx*vec3(.1031,.1030,.0973));
      q+=dot(q,q.yzx+33.33);
      return fract((q.x+q.y)*q.z);
    }
    // Smooth stains, stretched downwards by the caller.
    float stain(vec2 p) {
      vec2 i=floor(p), f=fract(p); f*=f*(3.-2.*f);
      return mix(mix(grain(i),grain(i+vec2(1.,0.)),f.x),mix(grain(i+vec2(0.,1.)),grain(i+vec2(1.)),f.x),f.y);
    }
    // Filter both axes separately at grazing angles.
    float seams(vec2 uv, vec2 gap, vec2 footprint) {
      vec2 border=abs(fract(uv+.5)-.5);
      vec2 joint=1.-smoothstep(gap*.5,gap*.5+footprint*.68,border);
      joint*=1.-smoothstep(gap*.6,gap*4.+.025,footprint);
      return max(joint.x,joint.y);
    }`,
    )
    .replace(
      "#include <color_fragment>",
      `
    vec3 p=facadePosition, dx=dFdx(p), dy=dFdy(p);
    vec3 N=normalize(cross(dx,dy));
    vec3 c=vColor.rgb;
    bool roof=abs(N.y)>.72;
    float mean=dot(c,vec3(.333333));
    glazing=step(c.r*1.28,c.b)*step(mean,.35);
    soffit=1.-.45*smoothstep(.5,.95,-N.y);
    vec2 uv=roof?p.xz:vec2(dot(p.xz,normalize(vec2(-N.z,N.x)+.00001)),p.y);
    vec2 px=max(fwidth(uv),vec2(.0001));
    float range=length(vViewPosition);
    float detail=1.-smoothstep(32.,115.,range);
    gloss=.8;
    if(glazing>.5) {
      float facing=abs(dot(normalize(vViewPosition),normalize(cross(dFdx(vViewPosition),dFdy(vViewPosition)))));
      float edge=pow(1.-clamp(facing,0.,1.),3.);
      c=mix(c*.63,c*1.02+vec3(.021,.036,.049),edge);
      gloss=.115;
    } else if(detail>0.) {
      float grainScale=grain(floor(uv*120.))-.5;
      bool masonry=c.r>c.b*1.72 && mean<.48;
      bool whitePanel=distance(c,vec3(176.,177.,171.)/255.)<.009;
      bool alloy=whitePanel || (c.b>c.r*.97 && c.b<c.r*1.28 && mean<.52);
      if(masonry && !roof) {
        vec2 size=vec2(.22,.076);
        vec2 tile=uv/size;
        tile.x+=.5*mod(floor(tile.y),2.);
        float mortar=seams(tile,vec2(.009)/size,px/size);
        // Fired units range from grey to brown; the mean stays near the photo.
        float id=grain(floor(tile)), shade=1.-smoothstep(.025,.12,px.y);
        vec3 burnt=mix(vec3(mean),c,.35)*vec3(.84,.82,.86);
        c=mix(mix(vec3(mean),c,.74),mix(burnt,c*1.08,step(mix(.12,.36,smoothstep(.22,.1,mean)),id)),shade*.62);
        c*=1.+.34*(grain(floor(tile)+7.3)-.5)*shade*detail;
        c=mix(c,vec3(mean)*vec3(1.04,1.,.94)*1.25+.03,.5*mortar*detail);
      } else {
        bool concrete=mean<.32 && !alloy;
        bool painted=mean>.58 && !alloy && !roof;
        vec2 size=painted?vec2(3.6,7.2):roof?vec2(3.,1.5):alloy?vec2(1.24,2.45):concrete?vec2(1.8,.9):vec2(1.06,.53);
        vec2 q=uv/size;
        float gap=seams(q,vec2(alloy?.014:.009)/size,px/size);
        float variation=grain(floor(q))-.5;
        float finish=variation*(roof?.13:painted?.02:.069)-gap*(alloy?.43:painted?.14:.32);
        if(concrete && !roof) {
          vec2 bolt=(fract(q*vec2(3.,2.))-.5)*vec2(.6,.45);
          finish-=.47*(1.-smoothstep(.014,.022+px.x,length(bolt)))*(1.-smoothstep(.01,.045,px.x));
        }
        if(alloy) gloss=.39;
        c*=1.+finish*detail;
      }
      // Rain runs down walls in soft streaks, dust gathers in broad patches.
      if(!roof) {
        float run=stain(vec2(uv.x*2.7,uv.y*.22))*.6+stain(uv*vec2(.5,.31)+19.)*.4;
        c*=mix(vec3(1.),vec3(.90,.885,.86),smoothstep(.42,.86,run)*(1.-.55*smoothstep(.2,.06,mean)));
      }
      c*=1.+grainScale*.11*(1.-smoothstep(.004,.021,max(px.x,px.y)));
    }
    diffuseColor.rgb=c;`,
    )
    .replace("#include <roughnessmap_fragment>", "float roughnessFactor=gloss;")
    .replace("#include <metalnessmap_fragment>", "float metalnessFactor=.24*glazing;")
    .replace(
      "#include <aomap_fragment>",
      `
      float occlusion=soffit*mix(.69,1.,smoothstep(-1.4,4.6,facadePosition.y));
      reflectedLight.indirectDiffuse*=occlusion;
      reflectedLight.indirectSpecular*=mix(.66,1.,occlusion);`,
    );
}
