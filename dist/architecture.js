import {Kit,PAT,clip,offsetRing,openRing,ringSign,ringDistance,signedArea,random,inside} from './mesh-kit.js?v=20261222-a';

// Photo-derived massing for every building outside the hand-built set in
// building-structures.js. A profile names the elements seen in the photographs
// (frame, louvre, slit window, pilotis, gable…); dimensions are estimates.
const COLOR={white:'#dedcd4',cream:'#d9ccb0',steel:'#8d979c',concrete:'#b3afa5',zinc:'#a9b0b3',slate:'#565c60',granite:'#cbc8be',pinkgranite:'#cbb9ab',brown:'#7d5e51',umber:'#62493f',darkbrick:'#5f463d',red:'#8f5443',redbrown:'#875646',orange:'#b27656',tan:'#c69c6d',taupe:'#a48d7c',peach:'#d3a78b',rust:'#a56d59',maroon:'#6e4438',stone:'#b7a88e',black:'#2c2f31',rosewood:'#713a2a',wood:'#8f5f3b',crimson:'#6d2730',yellow:'#d9a22c',mint:'#8fb9a8',pink:'#d5a08a',terracotta:'#a5512f',green:'#3f8f74',bluetri:'#3f74b8',bluecross:'#3c5673',asphalt:'#4a4d4e',roof:'#a3a59f',deck:'#8f958f',frame:'#3b4143',alu:'#c3c9ca',void:'#1f2224',gold:'#c9a86a'};
const GLASS={def:'#4d6a72',clear:'#6d8b93',teal:'#2f7f7c',cyan:'#2f8fa3',blue:'#3a73a5',deepblue:'#24476b',mint:'#7fb3a4',graphite:'#59656d',bronze:'#5d4a35',dark:'#2f3d42'};
const BRICKS=new Set(['brown','umber','darkbrick','red','redbrown','orange','tan','taupe']);
const patOf=(name,pat)=>pat==='panel'?PAT.panel:pat==='wood'?PAT.wood:pat==='tile'?PAT.smalltile:pat==='brick'||BRICKS.has(name)?PAT.brick:name==='stone'?PAT.stone:name==='concrete'?PAT.concrete:name==='slate'?PAT.seam:PAT.none;

export function describe(b,profiles){
  return profiles[b.number]?.mass||profiles[b.name]?.mass||(b.area&&b.area>450?{f:3,wall:'brown',long:'paired',end:'blank',win:[1.8,1.7,4.6]}:{f:1,h:3.6,wall:'brown',long:'punched',end:'punched',win:[1.6,1.3,3.4]});
}
export function createArchitecture(b,spec,context){
  const kit=new Kit(),rand=random(hash(b.id)),[ox,oz]=b.box.center,ring=openRing(b.footprint).map(([x,z])=>[x-ox,z-oz]);
  const flip=b.box.depth>b.box.width,ang=b.box.angle+(flip?Math.PI/2:0),U=[Math.cos(ang),Math.sin(ang)],V=[-U[1],U[0]];
  const proj=(p,a)=>p[0]*a[0]+p[1]*a[1],range=a=>[Math.min(...ring.map(p=>proj(p,a))),Math.max(...ring.map(p=>proj(p,a)))];
  const ru=range(U),rv=range(V),at=(u,v)=>{const s=ru[0]+(ru[1]-ru[0])*u,t=rv[0]+(rv[1]-rv[0])*v;return [U[0]*s+V[0]*t,U[1]*s+V[1]*t];};
  const env={b,kit,rand,ring,U,V,ru,rv,at,spec,glass:GLASS[spec.glass]||GLASS.def,entry:context.entry,passages:context.passages,height:0,open:[],platforms:[]};
  if(spec.bespoke)BESPOKE[spec.bespoke](env);
  else {
    const parts=(spec.parts||[{}]).map(p=>({...spec,...p,parts:undefined}));
    for(const p of parts){
      let q=ring;const cut=(axis,r,k)=>{if(!k)return;const s=r[0]+(r[1]-r[0])*k[0],e=r[0]+(r[1]-r[0])*k[1];if(k[0]>0)q=clip(q,axis[0]*s,axis[1]*s,axis[0],axis[1]);if(k[1]<1)q=clip(q,axis[0]*e,axis[1]*e,-axis[0],-axis[1]);};
      cut(U,ru,p.u);cut(V,rv,p.v);if(q.length<3||Math.abs(signedArea(q))<4)continue;
      // Mapped walkways through a building become a real opening at ground level.
      let bodies=[{q,lift:0}];
      for(const w of context.passages){const dx=w.b[0]-w.a[0],dz=w.b[1]-w.a[1],l=Math.hypot(dx,dz),nx=-dz/l,nz=dx/l,cx=w.a[0]-ox,cz=w.a[1]-oz,h=w.w/2;
        bodies=bodies.flatMap(o=>{if(o.lift)return [o];const A=clip(o.q,cx+nx*h,cz+nz*h,nx,nz),B=clip(o.q,cx-nx*h,cz-nz*h,-nx,-nz),M=clip(clip(o.q,cx-nx*h,cz-nz*h,nx,nz),cx+nx*h,cz+nz*h,-nx,-nz);return [{q:A,lift:0},{q:B,lift:0},{q:M,lift:1}].filter(o=>o.q.length>2&&Math.abs(signedArea(o.q))>3);});}
      for(const o of bodies)volume(env,p,o.q,o.lift);
    }
    extras(env);
    if(env.entry&&spec.end!=='connector')entrance(env);
  }
  const mesh=kit.mesh();mesh.userData.id=b.id;
  return {mesh,height:env.height,open:env.open,platforms:env.platforms,sign:env.wallSign,tiers:env.tiers};
}
const hash=s=>{let h=2166136261;for(const c of String(s))h=Math.imul(h^c.charCodeAt(0),16777619);return h>>>0;};

function edges(ring,env){
  const sign=ringSign(ring),out=[];
  for(let i=0;i<ring.length;i++){const a=ring[i],c=ring[(i+1)%ring.length],dx=c[0]-a[0],dz=c[1]-a[1],len=Math.hypot(dx,dz);if(len<.3)continue;
    let ux=dx/len,uz=dz/len,o=a;const nx=sign*uz,nz=-sign*ux;if(-uz*nx+ux*nz<0){ux=-ux;uz=-uz;o=c;}
    const mid=[(a[0]+c[0])/2,(a[1]+c[1])/2],outer=ringDistance(mid[0],mid[1],env.ring)<.6;
    out.push({o,ux,uz,nx,nz,len,mid,kind:!outer?'cut':Math.abs(ux*env.U[0]+uz*env.U[1])>.72?'long':'end'});}
  return out;
}
const on=(e,s,o)=>[e.o[0]+e.ux*s+e.nx*o,e.o[1]+e.uz*s+e.nz*o];
// Slab/strip attached to a facade: s centre along it, from depth o0 to o1.
function strip(k,e,s,y,w,h,o0,o1,color,pat=0){const [x,z]=on(e,s,(o0+o1)/2);k.obox(x,y,z,e.ux,e.uz,w,h,o1-o0,COLOR[color]||color,pat,true);}
function pane(k,e,s,y,w,h,o,color){const a=on(e,s-w/2,o),c=on(e,s+w/2,o);k.face([[a[0],y,a[1]],[c[0],y,c[1]],[c[0],y+h,c[1]],[a[0],y+h,a[1]]],color,PAT.glass,[e.nx,0,e.nz]);}
function windowUnit(k,e,s,y,w,h,glass,trim='frame',mullions=1){
  pane(k,e,s,y,w,h,.02,glass);const t=.07;
  strip(k,e,s,y-.1,w+.24,.1,0,.2,trim==='frame'?'alu':trim);strip(k,e,s,y+h,w+.14,t,0,.13,trim);
  strip(k,e,s-w/2-t/2,y,t,h,0,.13,trim);strip(k,e,s+w/2+t/2,y,t,h,0,.13,trim);
  for(let i=1;i<=mullions;i++)strip(k,e,s-w/2+w*i/(mullions+1),y,.05,h,.02,.09,trim);
  if(h>1.6)strip(k,e,s,y+h*.68,w,.05,.02,.08,trim);
}
function curtain(k,e,y,h,fh,glass,trim='frame',step=1.6,out=.12){
  pane(k,e,e.len/2,y,e.len,h,.06,glass);const n=Math.max(1,Math.round(e.len/step));
  for(let i=0;i<=n;i++)strip(k,e,Math.min(e.len-.04,Math.max(.04,e.len*i/n)),y,.07,h,.05,.05+out,trim);
  for(let f=0;f<=Math.round(h/fh);f++){strip(k,e,e.len/2,Math.min(y+h-.1,y+f*fh),e.len,.12,.05,.08+out,trim);if(f*fh+fh*.32<h)strip(k,e,e.len/2,y+f*fh+fh*.32,e.len,.06,.05,.04+out,trim);}
}
const spread=(len,step,pad=.8)=>{const n=Math.max(0,Math.floor((len-pad*2)/step));return Array.from({length:n},(_,i)=>pad+(len-pad*2)*(i+.5)/n);};

function facade(env,e,s,style,y0,floors,fh,isTop){
  const k=env.kit,g=GLASS[s.glass]||env.glass,r=env.rand,H=floors*fh,L=e.len,W=s.win||[1.8,1.7,3.6];
  if(e.kind==='cut'||L<1.4||style==='blank'||!floors)return;
  const each=fn=>{for(let f=0;f<floors;f++)fn(y0+f*fh,f,f===floors-1);};
  const w2=s.w2||s.wall,p2=patOf(w2,w2===s.wall?s.pat:undefined);
  const sill=(fh-W[1])*.52;
  switch(style){
    case 'punched':case 'big':case 'wide':case 'square':case 'arch':
      each(y=>{for(const x of spread(L,W[2])){windowUnit(k,e,x,y+sill,W[0],W[1],g,s.lintel?'white':'frame',W[0]>3?3:W[0]>1.9?2:1);
        if(s.lintel){strip(k,e,x,y+sill+W[1]+.06,W[0]+.5,.26,0,.12,'white');strip(k,e,x,y+sill-.24,W[0]+.5,.18,0,.16,'white');}
        if(s.hood)strip(k,e,x,y+sill+W[1]+.05,W[0]+.6,.35,0,.6,'cream');
        if(style==='arch')strip(k,e,x,y+sill+W[1]+.05,W[0]+.7,.3,0,.18,s.wall,PAT.brick);}
        if(style==='square')strip(k,e,L/2,y-.03,L,.06,0,.05,'slate');});break;
    case 'sparse':each(y=>{for(const x of spread(L,W[2]))if(r()<.75)windowUnit(k,e,x,y+sill,W[0],W[1],g,'white');});break;
    case 'scatter':each(y=>{for(const x of spread(L,3.1)){const w=.8+r()*.9;if(r()<.8)windowUnit(k,e,x+(r()-.5),y+.9+r()*1.3,w,w,g,'frame',0);}});break;
    case 'paired':each((y,f)=>{for(const x of spread(L,W[2]))for(const d of [-1,1]){windowUnit(k,e,x+d*(W[0]/2+.16),y+sill,W[0],W[1],g,'frame',1);if(s.grilles&&f===0)for(let q=0;q<7;q++)strip(k,e,x+d*(W[0]/2+.16)+W[0]*(q/6-.5)*.96,y+sill,.03,W[1],.16,.2,'white');}
      if(s.belt)strip(k,e,L/2,y+sill-.32,L,.18,0,.09,s.belt);});break;
    case 'grille':case 'strip':each(y=>{for(const x of spread(L,5.2)){windowUnit(k,e,x,y+fh*.42,3.6,style==='strip'?.95:1.5,g,'frame',3);if(style==='grille')for(let q=0;q<14;q++)strip(k,e,x-1.75+q*.27,y+fh*.42,.03,1.5,.15,.19,'alu');}});break;
    case 'slits':each(y=>{const h=Math.min(W[1],fh*.74);for(const x of spread(L,W[2]))windowUnit(k,e,x,y+(fh-h)*.5,Math.min(W[0],1.4),h,g,'frame',0);});break;
    case 'lowslits':for(const x of spread(L,W[2]))windowUnit(k,e,x,y0+.5,W[0],W[1],g,'frame',0);break;
    case 'dorm':case 'dormwood':case 'dormpair':each(y=>{spread(L,style==='dormpair'?2.7:3.5).forEach((x,i)=>{const small=style==='dormpair'&&i%2;windowUnit(k,e,x,y+.95,small?.7:1.6,small?.7:1.4,style==='dormpair'?'#5f7476':g,'white',small?0:1);
      if(style==='dormwood'&&r()<.16)strip(k,e,x+1.75,y+.95,1.5,1.4,0,.05,'#8a4a24',PAT.wood);});if(s.belt)strip(k,e,L/2,y+fh-.45,L,.32,0,.05,s.belt);});break;
    case 'ribbon':case 'ribbonthin':each(y=>{const h=fh*(style==='ribbon'?.5:.27),b=y+fh*(style==='ribbon'?.3:.42),w=L-1.1;pane(k,e,L/2,b,w,h,.02,g);strip(k,e,L/2,b-.12,w+.1,.12,0,.2,s.belt||'alu');strip(k,e,L/2,b+h,w+.1,.1,0,.2,s.belt||'alu');
      const n=Math.max(1,Math.round(w/1.55));for(let i=0;i<=n;i++)strip(k,e,.55+w*i/n,b,.06,h,.02,.12,'frame');strip(k,e,L/2,b+h*.3,w,.05,.02,.1,'frame');});break;
    case 'curtain':curtain(k,e,y0,H,fh,g,s.trim||'frame');break;
    case 'gridframe':curtain(k,e,y0,H,fh,g,'alu',1.5,.06);for(const x of [0,...spread(L,3.2,0),L])strip(k,e,Math.min(L-.1,Math.max(.1,x)),y0,.16,H,.7,.9,s.trim||'cream');each(y=>{strip(k,e,L/2,y+fh-.2,L,.2,0,.95,s.trim||'cream');strip(k,e,L/2,y+fh*.33,L,.08,.7,.86,s.trim||'cream');});break;
    case 'shelf':each(y=>{pane(k,e,L/2,y+.75,L-.6,fh-1.25,.03,g);const n=Math.round(L/2);for(let i=0;i<=n;i++)strip(k,e,.3+(L-.6)*i/n,y+.75,.07,fh-1.25,.03,.12,'alu');for(let q=0;q<4;q++)strip(k,e,L/2,y+fh-.42,L,.07,.3+q*.3,.42+q*.3,'white');for(const x of spread(L,4))strip(k,e,x,y+fh-.52,.09,.1,0,1.3,'alu');});break;
    case 'frame':{const bays=Math.max(1,Math.round((L-.6)/W[2])),bw=(L-.6)/bays;each(y=>{strip(k,e,L/2,y+.42,L-.5,fh-.8,0,.03,w2,p2);for(let i=0;i<bays;i++)windowUnit(k,e,.3+bw*(i+.5),y+fh*.4,Math.min(W[0],bw-.35),Math.min(W[1],fh*.46),g,'frame',2);strip(k,e,L/2,y+fh-.42,L+.1,.5,0,.5,s.wall);strip(k,e,L/2,y+fh*.4-.24,L-.4,.14,0,.24,s.wall);});
      strip(k,e,L/2,y0,L,.42,0,.4,s.wall);for(let i=0;i<=bays;i+=2)strip(k,e,Math.min(L-.25,Math.max(.25,.3+bw*i)),y0,.42,H,0,.42,s.wall);break;}
    case 'infill':{const n=Math.max(1,Math.round(L/6));for(let i=0;i<n;i++)strip(k,e,L*(i+.5)/n,y0+.2,L/n-.6,H*.6,0,.05,w2,patOf(w2));for(let i=0;i<=n;i++)strip(k,e,Math.min(L-.25,Math.max(.25,L*i/n)),y0,.5,H,0,.3,s.wall);strip(k,e,L/2,y0+H*.62,L,H*.38,0,.2,s.wall);for(const x of spread(L,6))windowUnit(k,e,x,y0+H*.4,2.8,H*.16,g,'frame',2);break;}
    case 'grid':{const n=Math.max(1,Math.round((L-.4)/W[2])),bw=(L-.4)/n;each(y=>{strip(k,e,L/2,y+.25,L-.3,fh-.4,0,.03,w2,p2);for(let i=0;i<n;i++)windowUnit(k,e,.2+bw*(i+.5),y+(fh-W[1])*.55,Math.min(W[0],bw-.5),W[1],g,'frame',1);strip(k,e,L/2,y+fh-.3,L+.1,.4,0,.95,s.wall,patOf(s.wall,s.pat));});strip(k,e,L/2,y0,L,.2,0,.95,s.wall);for(let i=0;i<=n;i++)strip(k,e,Math.min(L-.15,Math.max(.15,.2+bw*i)),y0,.28,H,0,.9,s.wall);break;}
    case 'louver':each(y=>{strip(k,e,L/2,y+fh-.35,L,.4,0,1.1,'concrete',PAT.concrete);const n=Math.max(1,Math.round(L/3.6)),bw=L/n;for(let i=0;i<n;i++){const x=bw*(i+.5);pane(k,e,x,y+.5,bw-.4,fh-1,.04,g);strip(k,e,bw*i+.1,y,.2,fh,0,1,'concrete',PAT.concrete);if((i+Math.round(y))%2)for(let q=0;q<9;q++)strip(k,e,x-bw*.2+q*bw*.055,y+.1,.07,fh-.5,.7,.9,'wood');else{strip(k,e,x,y+1,bw-.3,.05,.85,.9,'alu');strip(k,e,x,y+.6,bw-.3,.04,.85,.9,'alu');}}});break;
    case 'woodfins':case 'darkfins':case 'goldfins':case 'finsglass':{
      const spec={woodfins:['wood',.62,.55],darkfins:['slate',1.7,.8],goldfins:['cream',1.05,.4],finsglass:['white',1.5,.6]}[style];
      if(style==='woodfins'){each(y=>{for(const x of spread(L,2.4))pane(k,e,x,y+.4,1.3,fh-.7,.04,g);});}else curtain(k,e,y0,H,fh,g,'frame',spec[1]*1.5,.05);
      if(style!=='finsglass')each(y=>strip(k,e,L/2,y+fh-.2,L,.22,0,spec[2],style==='woodfins'?s.wall:spec[0]));
      for(const x of spread(L,spec[1],.2)){if(style==='finsglass'||style==='darkfins')strip(k,e,x,y0,style==='darkfins'?.5:.12,H+(style==='darkfins'?r()*1.6:0),.1,spec[2]+.15,spec[0],style==='darkfins'?PAT.seam:0);else each(y=>{if(r()<(style==='woodfins'?.86:.7))strip(k,e,x+(r()-.5)*.12,y,.13,fh,.12,spec[2],style==='woodfins'?(r()<.25?'#a7825c':'wood'):spec[0]);});}break;}
    case 'louverw':each((y,f)=>{for(const x of spread(L,3.4))windowUnit(k,e,x,y+1,2,1.7,g);strip(k,e,L/2,y+fh-.3,L,.24,0,.12,s.belt||'white');if(f>=floors/2)for(let q=0;q<7;q++)strip(k,e,L*.36,y+.25+q*.48,L*.62,.12,.35,.5,'white');});break;
    case 'deck':each(y=>{strip(k,e,L/2,y+1.1,L-.6,fh-1.4,0,.02,'void');strip(k,e,L/2,y,L,1.05,0,.2,s.wall,PAT.concrete);for(const x of spread(L,6))strip(k,e,x,y,.5,fh,0,.12,s.wall);});break;
    case 'apt':{const n=Math.max(1,Math.round(L/3.8)),bw=L/n;each(y=>{for(let i=0;i<n;i++){const x=bw*(i+.5);pane(k,e,x,y+.2,bw-.5,fh-.45,.03,g);strip(k,e,x,y+.2,.07,fh-.45,.03,.1,'white');strip(k,e,x,y+1.45,bw-.5,.06,.03,.1,'white');strip(k,e,x,y+.12,bw-.5,.55,1.05,1.15,(i+Math.round(y/fh))%3?w2:'white');for(let q=0;q<9;q++)strip(k,e,x-bw*.42+q*bw*.105,y+.65,.03,.5,1.08,1.12,'frame');strip(k,e,x,y+1.13,bw-.4,.05,1.06,1.14,'frame');strip(k,e,bw*i+.13,y,.26,fh,0,1.2,'white');}strip(k,e,L/2,y+fh-.12,L,.22,0,1.25,'white');});break;}
    case 'aptbrick':{const n=Math.max(1,Math.round(L/3.7)),bw=L/n;each((y,f)=>{for(let i=0;i<n;i++){const x=bw*(i+.5);if(i%3===2){if(f){const [cx,cz]=on(e,x,.05);k.face(Array.from({length:12},(_,q)=>{const a=q/12*Math.PI*2;return [cx+e.ux*Math.cos(a)*.62,y+1.3+Math.sin(a)*.62,cz+e.uz*Math.cos(a)*.62];}),g,PAT.glass,[e.nx,0,e.nz]);strip(k,e,x,y+1.24,1.3,.08,.05,.13,'white');}continue;}
      pane(k,e,x,y+.35,bw-.7,fh-.8,.03,g);strip(k,e,x,y+.35,.07,fh-.8,.03,.1,'white');strip(k,e,x,y+fh-.42,bw-.5,.34,0,.22,'white');strip(k,e,x,y+1.1,bw-.6,.05,.4,.45,'green');for(let q=0;q<10;q++)strip(k,e,x-bw*.4+q*bw*.089,y+.35,.03,.78,.41,.44,'green');strip(k,e,x,y+.22,bw-.5,.12,0,.5,'white');}});break;}
    case 'slit':{for(const x of [...spread(L,3.1,.2)]){strip(k,e,x-.75,y0,1.35,H,0,.4,s.wall,PAT.brick);each(y=>{windowUnit(k,e,x+.8,y+.95,1.1,1.25,g,'frame',1);strip(k,e,x+.8,y+2.25,1.3,.5,0,.16,'white');strip(k,e,x+.8,y+.5,1.3,.32,0,.16,'white');});strip(k,e,x+1.5,y0,.12,H,0,.3,'taupe');}break;}
    case 'loggia':case 'balcony':each((y,f)=>{const wide=Math.min(L*.42,8);if(style==='loggia'){pane(k,e,L/2,y+.1,wide,fh-.45,.03,g);strip(k,e,L/2,y+fh-.3,wide+.4,.42,0,.7,'white');strip(k,e,L/2,y+1.05,wide,.05,.6,.65,'frame');for(let q=0;q<=wide*3;q++)strip(k,e,L/2-wide/2+q/3,y+.12,.03,.95,.61,.64,'frame');for(const x of [L/2-wide/2-2,L/2+wide/2+2])if(x>1.2&&x<L-1.2)windowUnit(k,e,x,y+.9,1.4,1.5,g);}
      else if(f){strip(k,e,L*.5,y,2.6,.7,0,1.5,'white');strip(k,e,L*.5,y+1.1,2.5,.05,1.4,1.46,'frame');for(let q=0;q<10;q++)strip(k,e,L*.5-1.2+q*.27,y+.7,.03,.42,1.41,1.45,'frame');strip(k,e,L*.5,y+.7,1.2,1.9,0,.06,'void');if(L>8)windowUnit(k,e,L*.5+3.1,y+.95,1.2,1.4,g);}});break;
    case 'stairglass':strip(k,e,L*.5,y0,2.2,H+.5,0,.3,'white');curtain(k,{...e,o:on(e,L*.5-.85,.32),len:1.7},y0+.3,H,fh,g,'frame',1.7,.05);each(y=>{for(const x of [L*.5-3.4,L*.5+3.4])if(x>1&&x<L-1)windowUnit(k,e,x,y+.95,1.5,1.4,g,'white');});break;
    case 'firestair':each((y,f)=>{if(f===0)return;const x=L*.5;strip(k,e,x,y-.1,4.6,.2,0,2,'white');strip(k,e,x,y+.05,4.6,.95,1.85,2,'white');for(const d of [-1,1])strip(k,e,x+d*2.22,y+.05,.15,.95,0,2,'white');strip(k,e,x+1,y,1.1,2.1,0,.05,'void');const a=on(e,x-2,1),c=on(e,x+2,1);const p=f%2?[a,c]:[c,a];k.beam([p[0][0],y-fh+.1,p[0][1]],[p[1][0],y,p[1][1]],1,COLOR.white,0,.3);});break;
    case 'pilaster':each((y,f)=>{for(const x of spread(L,W[2])){windowUnit(k,e,x,y+(fh-W[1])*.5,W[0],W[1],g,'frame',0);strip(k,e,x+W[2]/2,y,.5,fh,0,.35,s.wall,patOf(s.wall,s.pat));}if(s.fascia)strip(k,e,L/2,y+fh-1.1,L+1.2,1.3,0,1.1,s.fascia,PAT.seam);});break;
    case 'woodtop':curtain(k,e,y0,H,fh,g,'frame',2,.1);for(const x of spread(L,2.2,.1))strip(k,e,x,y0,.14,H,.2,.62,'frame');for(let q=0;q<6;q++)strip(k,e,L/2,y0+H-1.5+q*.2,L,.07,.3,.4,'wood');break;
    case 'slabs':curtain(k,e,y0,H,fh,g,'frame',1.4,.05);for(let x=0;x<L;){const w=Math.min(L-x,4+r()*5);if(w<1.2)break;const a=on(e,x,.1),c=on(e,x+w,.1),lean=(r()-.5)*1.6,d=on(e,x+w+lean,.1),q=on(e,x+lean*.4,.1),o=.55;const F=[[a[0],y0,a[1]],[c[0],y0,c[1]],[d[0],y0+H+.6,d[1]],[q[0],y0+H+.6,q[1]]].map(p=>[p[0]+e.nx*o,p[1],p[2]+e.nz*o]);k.face(F,COLOR.rosewood,PAT.wood,[e.nx,0,e.nz]);for(let m=0;m<4;m++){const A=F[m],B=F[(m+1)%4];k.face([A,B,[B[0]-e.nx*o,B[1],B[2]-e.nz*o],[A[0]-e.nx*o,A[1],A[2]-e.nz*o]],COLOR.rosewood,PAT.wood,m===1?[e.ux,0,e.uz]:m===3?[-e.ux,0,-e.uz]:[0,m===2?1:-1,0]);}x+=w+1.1+r();}break;
    case 'center':{const w=Math.min(L*.5,9),h=Math.min(H*.5,8);curtain(k,{...e,o:on(e,L/2-w/2,0),len:w},y0+H*.42,h,fh,g,'frame',1.5,.08);strip(k,e,L/2,y0+H*.42+h,w+1.6,.6,0,.5,s.wall);strip(k,e,L/2,y0+H*.42-.5,w+1.6,.5,0,.5,s.wall);for(const d of [-1,1]){strip(k,e,L/2+d*(w/2+.4),y0+H*.42,.8,h,0,.5,s.wall);each(y=>windowUnit(k,e,L/2+d*(w/2+2.2),y+.5,.8,fh-1,g,'frame',0));}break;}
    case 'glasscorner':{const w=Math.min(L*.5,12);curtain(k,{...e,o:on(e,L-w,1),len:w},y0,H*.9,fh,g,'white',1.5,.12);strip(k,e,L-w/2,y0,w,H*.9,0,1,'deepglass'in GLASS?'white':GLASS.blue,PAT.glass);each(y=>{for(const x of spread(L-w,W[2]))windowUnit(k,e,x,y+sill,W[0],W[1],g);});break;}
    case 'balcony2':case 'balcony1':case 'connector':each(y=>{pane(k,e,L/2,y+.8,Math.max(1,L-.8),fh-1.4,.03,g);for(let i=0;i<=L/1.6;i++)strip(k,e,Math.min(L-.1,.1+i*1.6),y+.8,.07,fh-1.4,.03,.1,'alu');strip(k,e,L/2,y+fh-.4,L,.4,0,.25,s.wall);});break;
    case 'slope':each((y,f)=>{for(const x of [L*.3,L*.7])if(L>5)windowUnit(k,e,x,y+1.1,1.5,1.2,g,'frame',0);strip(k,e,L*.5,y+fh-.25,.5,.12,0,.2,s.wall);});break;
  }
}
function core(q,d){const per=q.reduce((s,p,i)=>s+Math.hypot(p[0]-q[(i+1)%q.length][0],p[1]-q[(i+1)%q.length][1]),0),lim=Math.abs(signedArea(q))/per*.9;return offsetRing(q,-Math.min(d,lim));}
function volume(env,s,q,lift){
  const k=env.kit,fh=s.h||3.6,total=Math.max(1,s.f+(s.top?-s.top.f:0)),wallC=COLOR[s.wall],wp=patOf(s.wall,s.pat);
  let y=0,f=0;const base=s.base;
  const es=edges(q,env);
  if(lift){f=Math.min(total,Math.ceil(4/fh));y=f*fh;if(f===total)k.prism(q,y-.5,.5,wallC,wp);}
  else if(base&&total>base.n){
    const bh=(base.h||fh)*base.n,bs={...s,...base,wall:base.wall||s.wall,pat:base.wall?undefined:s.pat,glass:s.glass};
    if(base.s==='pilotis'||(base.inset&&base.inset>=1)){
      const inner=core(q,base.inset||3.2);k.prism(inner,-.1,bh+.1,COLOR[base.wall&&base.wall!==s.wall?base.wall:'slate'],patOf(base.wall||'x'));
      for(const e of edges(inner,{...env,ring:inner})){if(e.len>1.5)base.long&&base.s==='wall'?facade(env,e,bs,base.long,0,base.n,base.h||fh,false):curtain(k,e,.15,bh-.5,base.h||fh,env.glass,'frame',1.8,.08);}
      if(base.s==='pilotis'||base.columns)for(const e of es)if(e.kind!=='cut'){const n=Math.max(1,Math.round(e.len/6.5));for(let i=0;i<n;i++){const [x,z]=on(e,e.len*(i+.5)/n,-.75);if(base.square)k.obox(x,-.2,z,e.ux,e.uz,1,bh+.2,1,COLOR[base.wall||'concrete'],patOf(base.wall||'concrete'));else k.cylinder(x,-.2,z,.36,.36,bh+.2,COLOR.concrete,PAT.concrete,10,false);}}
      if(base.s==='pilotis')env.open.push({inner,outer:q});
    }else{
      const ringB=base.out?offsetRing(q,base.out):q,glassy=base.s==='glass';
      k.prism(ringB,-.1,bh+.1,glassy?COLOR.slate:COLOR[bs.wall],glassy?0:patOf(bs.wall,bs.pat),COLOR.deck,PAT.paving);
      for(const e of edges(ringB,{...env,ring:ringB})){if(base.endwall&&e.kind==='end'){strip(k,e,e.len/2,0,e.len,bh,0,.1,bs.wall,PAT.brick);continue;}
        glassy?curtain(k,e,.1,bh-.4,base.h||fh,env.glass,'frame',1.9,.1):facade(env,e,{...bs,win:base.s==='arch'?[2.4,2.2,4.2]:s.win},base.s==='arch'?'arch':base.long||(e.kind==='end'?s.end:s.long),0,base.n,base.h||fh,false);
        if(glassy&&base.columns)for(const x of spread(e.len,5))strip(k,e,x,0,.6,bh,0,.7,s.wall,wp);}
    }
    y=bh;f=base.n;
  }
  const floors=total-f,top=y+Math.max(0,floors)*fh;
  if(floors>0){
    k.prism(q,y-(y?0:.1),top-y+(y?0:.1),wallC,wp,COLOR.roof,PAT.concrete);
    if(y)k.polygon(q,y-.02,COLOR.white,PAT.panel,false);
    for(const e of es){facade(env,e,s,e.kind==='end'?s.end:s.long,y,floors,fh,true);
      if(e.kind==='cut')continue;
      if(s.belt&&!['ribbon','paired','dormpair','louverw'].includes(s.long))for(let i=0;i<floors;i++)strip(k,e,e.len/2,y+i*fh-.12,e.len,.3,0,.1,s.belt);
      if(s.accent==='rust'||s.accent==='yellow'||s.accent==='mint')strip(k,e,e.len/2,y+fh*Math.max(1,floors-2)-.2,e.len,.7,0,.06,s.accent);
      if(s.accent==='bluecross'){strip(k,e,e.len/2,top-fh*1.4,e.len*.8,.35,0,.14,'bluecross');strip(k,e,e.len*.3,y+1,.35,top-y-2,0,.14,'bluecross');}
      if(s.accent==='bluetri'&&e.kind==='long')for(let x=2;x<e.len-4;x+=5.2){const a=on(e,x,.06),c=on(e,x+3.6,.06);for(let i=1;i<floors;i+=2)k.face([[a[0],y+i*fh,a[1]],[c[0],y+i*fh,c[1]],[c[0],y+i*fh+fh*.9,c[1]]],COLOR.bluetri,PAT.panel,[e.nx,0,e.nz]);}
      if(s.topfins)for(let x=.3;x<e.len;x+=.42)strip(k,e,x,top-fh,.12,fh+.2,.25,.7,s.topfins);
      if(s.topglass)curtain(k,e,top-fh+.4,fh-.6,fh,GLASS.clear,'white',1.4,.1);
      if(s.topband)strip(k,e,e.len/2,top-fh*2,e.len,fh*2,0,.08,s.topband,PAT.panel);
      if(s.pipes)for(let x=6;x<e.len-1;x+=12)strip(k,e,x,0,.16,top,0,.24,s.wall==='brown'?'rust':'alu');
      if(s.strips&&e.kind==='long')for(let x=e.len/4;x<e.len-2;x+=e.len/4){strip(k,e,x,y,1.8,top-y+1.2,0,.35,'white');pane(k,e,x,y+.5,1.3,top-y,.38,GLASS.dark);}
      if(s.notch&&e.kind==='long')for(const x of [e.len*.34,e.len*.66]){strip(k,e,x,y,1.7,top-y,.1,.32,'void');for(let i=0;i<floors;i+=1)strip(k,e,x,y+i*fh,2.1,.5,.1,.5,'slate');}
    }
  }
  roof(env,s,q,es,Math.max(top,y),fh);
  if(s.top&&!lift){const u=core(q,s.top.inset),h=s.top.f*fh;k.prism(u,top,h,COLOR[s.top.wall||s.wall],patOf(s.top.wall||s.wall),COLOR.roof,PAT.concrete);env.height=Math.max(env.height,top+h);}
  env.height=Math.max(env.height,top);
  if(!env.wallSign&&!lift&&floors>0){const e=[...es].filter(e=>e.kind!=='cut'&&e.len>6).sort((a,b)=>b.len-a.len)[0];if(e){const p=on(e,e.len-2.6,.62);env.wallSign={x:p[0],y:top-1.15,z:p[1],nx:e.nx,nz:e.nz};}}
}
function roof(env,s,q,es,top,fh){
  const k=env.kit,wp=patOf(s.wall,s.pat);
  if(s.roof==='gable'){ // ridge along the long axis, tiled
    const r=q.map(p=>[p[0]*env.U[0]+p[1]*env.U[1],p[0]*env.V[0]+p[1]*env.V[1]]),v0=Math.min(...r.map(p=>p[1])),v1=Math.max(...r.map(p=>p[1])),mid=(v0+v1)/2,rise=Math.min(3.2,(v1-v0)*.24),c=COLOR[s.tiles||'slate'];
    const ov=offsetRing(q,.55),hy=p=>top+rise*(1-Math.abs((p[0]*env.V[0]+p[1]*env.V[1])-mid)/((v1-v0)/2+.6));
    for(const side of [1,-1]){const h=clip(ov,env.V[0]*mid,env.V[1]*mid,env.V[0]*side,env.V[1]*side);if(h.length>2)k.polygon(h,(x,z)=>hy([x,z]),c,PAT.tile,true);
      for(let i=0;i<h.length;i++){const a=h[i],b=h[(i+1)%h.length],ya=hy(a),yb=hy(b);const m=[(a[0]+b[0])/2,(a[1]+b[1])/2];if(ringDistance(m[0],m[1],ov)>.1)continue;k.face([[a[0],top-.25,a[1]],[b[0],top-.25,b[1]],[b[0],yb,b[1]],[a[0],ya,a[1]]],ya-top>.8||yb-top>.8?COLOR[s.wall]:COLOR.white,ya-top>.8||yb-top>.8?wp:0,[m[0]-(ov[0][0]+ov[1][0])*0,0,m[1]]);}}
    k.polygon(ov,top-.25,COLOR.white,0,false);env.height=Math.max(env.height,top+rise);return;
  }
  if(s.roof==='over'||s.roof==='canopyroof'){const o=offsetRing(q,s.roof==='over'?1.1:3.4),h=s.roof==='over'?.35:.8;k.prism(o,top,h,COLOR[s.roof==='over'?'steel':'black'],PAT.seam);if(s.roof==='canopyroof')for(let i=0;i<4;i++){const p=env.at(.06+i*.05,.5);k.obox(p[0],top+h,p[1],env.V[0],env.V[1],env.rv[1]-env.rv[0]-2,.06,.9,GLASS.clear,PAT.glass);}env.height=Math.max(env.height,top+h);return;}
  if(s.roof==='arena'){k.prism(offsetRing(q,1.2),top,1.4,COLOR.white,PAT.panel);const c=[0,0];const R=Math.min(env.ru[1]-env.ru[0],env.rv[1]-env.rv[0])*.42;for(let i=0;i<6;i++){const a=i/6*Math.PI/2,b=(i+1)/6*Math.PI/2;k.cylinder(c[0],top+1.4+Math.sin(a)*R*.28,c[1],Math.cos(a)*R,Math.cos(b)*R,(Math.sin(b)-Math.sin(a))*R*.28,COLOR.alu,PAT.seam,28,false);}env.height=Math.max(env.height,top+1.4+R*.28);return;}
  const parapet=s.roof==='fascia'?1.5:.75,out=s.roof==='fascia'?1.1:.12;
  for(const e of es){strip(k,e,e.len/2,top,e.len+out*1.6,parapet,-.25,out,s.cap||s.wall,s.cap?0:wp);strip(k,e,e.len/2,top+parapet,e.len+out*1.8,.08,-.3,out+.05,'alu');
    if(s.roof==='crown'){for(let x=.6;x<e.len;x+=1.9)strip(k,e,x,top+parapet,.8,.55,-.2,out+.3,s.wall);strip(k,e,e.len/2,top+.1,e.len+1,.4,0,1,s.wall);}}
  if(s.roof==='butterfly'){const o=offsetRing(q,1.2),r=env.rv[1]-env.rv[0];k.polygon(o,(x,z)=>top+2.2+((x*env.U[0]+z*env.U[1])-env.ru[0])/(env.ru[1]-env.ru[0])*2.4,COLOR.green,PAT.seam,true);k.polygon(o,(x,z)=>top+2.05+((x*env.U[0]+z*env.U[1])-env.ru[0])/(env.ru[1]-env.ru[0])*2.4,COLOR.white,0,false);k.prism(core(q,2),top,2.3,GLASS.teal,PAT.glass);env.height=Math.max(env.height,top+4.6);}
  if(s.roof==='lattice'){const o=offsetRing(q,3.4),hy=(x,z)=>top+3+((x*env.U[0]+z*env.U[1])-env.ru[0])/(env.ru[1]-env.ru[0])*3;k.prism(core(q,2.5),top,3,GLASS.blue,PAT.glass);const u0=Math.min(...o.map(p=>p[0]*env.U[0]+p[1]*env.U[1])),u1=Math.max(...o.map(p=>p[0]*env.U[0]+p[1]*env.U[1])),v0=Math.min(...o.map(p=>p[0]*env.V[0]+p[1]*env.V[1])),v1=Math.max(...o.map(p=>p[0]*env.V[0]+p[1]*env.V[1]));const P=(u,v)=>{const x=env.U[0]*u+env.V[0]*v,z=env.U[1]*u+env.V[1]*v;return [x,hy(x,z),z];};for(let u=u0;u<=u1+.1;u+=1.1)k.beam(P(u,v0),P(u,v1),.09,COLOR.white,0,.3);for(let v=v0;v<=v1+.1;v+=1.1)k.beam(P(u0,v),P(u1,v),.09,COLOR.white,0,.3);env.height=Math.max(env.height,top+6);}
  // rooftop plant and stair head, standing back from the parapet
  const area=Math.abs(signedArea(q));if(area>260&&!s.top&&s.roof!=='butterfly'&&s.roof!=='lattice'){const c=q.reduce((a,p)=>[a[0]+p[0]/q.length,a[1]+p[1]/q.length],[0,0]);if(inside(c[0],c[1],q)){k.obox(c[0],top,c[1],env.U[0],env.U[1],6,2.7,4.4,COLOR[s.wall],wp);for(let i=0;i<4;i++){const x=c[0]+env.U[0]*(5+i*2.3),z=c[1]+env.U[1]*(5+i*2.3);if(inside(x,z,q)&&ringDistance(x,z,q)>1.6)k.obox(x,top+.15,z,env.U[0],env.U[1],1.5,1.25,1,COLOR.alu,PAT.seam);}}}
  env.height=Math.max(env.height,top+parapet);
}
function extras(env){
  const {kit:k,spec:s,at,U,V,ru,rv}=env,H=env.height,fh=s.h||3.6,top=s.f*fh;
  if(s.tower){const t=s.tower,p=at(t.u,t.v),h=top+t.up,col=t.wall||s.wall;const q=ring4(p,U,V,t.w,t.d);k.prism(q,-.1,h,t.s==='glass'?COLOR.alu:COLOR[t.s==='dark'?'slate':col],patOf(t.s==='dark'?'slate':col,s.pat),COLOR.roof);
    for(const e of edges(q,{...env,ring:q}))if(t.s==='glass')curtain(k,e,.2,h-.6,fh,GLASS[s.glass]||GLASS.teal,'alu',1.3,.08);else if(t.w>2&&e.len>4)for(let y=1.6;y<h-2;y+=fh)windowUnit(k,e,e.len/2,y,1.5,1.2,env.glass);env.height=Math.max(env.height,h);}
  if(s.boxes)for(let i=0;i<s.boxes;i++){const p=at((i+.5)/s.boxes,.5);k.prism(ring4(p,U,V,5,Math.min(6,(rv[1]-rv[0])*.7)),top,4.2,COLOR.white,0,COLOR.roof);env.height=Math.max(env.height,top+4.2);}
  if(s.bow){const p=at(.38,.98),r=Math.min(11,(ru[1]-ru[0])*.2);k.cylinder(p[0],.8,p[1],r,r,top*.72,COLOR[s.bow],PAT.smalltile,26);for(let f=0;f<Math.floor(top*.72/fh);f++)k.cylinder(p[0],1.9+f*fh,p[1],r+.05,r+.05,1.3,env.glass,PAT.glass,26,false);}
  if(s.cyl){const p=at(.7,.97);k.cylinder(p[0],0,p[1],2.3,2.3,top+3,COLOR.alu,PAT.smalltile,18);for(let f=0;f<s.f;f++)k.cylinder(p[0],f*fh+.5,p[1],2.36,2.36,fh-.8,GLASS.clear,PAT.smalltile,18,false);}
  if(s.bay&&env.entry){const e=env.entry,x=e.x-env.b.box.center[0],z=e.z-env.b.box.center[1];const q=(o,w)=>[x+e.nx*o-e.nz*w,z+e.nz*o+e.nx*w];k.prism([q(0,-2),q(1.7,0),q(0,2),q(-.4,0)],top*.55,top*.4,GLASS.teal,PAT.glass,COLOR.white);const c=q(.3,0);k.obox(c[0],top*.72,c[1],-e.nz,e.nx,9,.35,.7,COLOR.white);}
  if(s.pergola||s.solar||s.screen){const w=(ru[1]-ru[0])*.5,d=(rv[1]-rv[0])*.5,c=at(.5,.5);const P=(u,y,v)=>[c[0]+U[0]*u+V[0]*v,y,c[1]+U[1]*u+V[1]*v];if(inside(c[0],c[1],env.ring)){const y=top+3;for(const a of [-1,1])for(const b of [-1,1])k.beam(P(a*w/2,top,b*d/2),P(a*w/2,y,b*d/2),.16,COLOR.alu);if(s.solar)k.face([P(-w/2,y-.5,-d/2),P(w/2,y-.5,-d/2),P(w/2,y+.7,d/2),P(-w/2,y+.7,d/2)],'#27384f',PAT.panel,[0,1,0]);else for(let i=0;i<=w/1.2;i++)k.beam(P(-w/2+i*1.2,y,-d/2),P(-w/2+i*1.2,y,d/2),.1,s.screen?COLOR.white:COLOR.wood,0,.24);env.height=Math.max(env.height,y+.7);}}
  if(s.skirt&&env.entry){const o=env.entry,x=o.x-env.b.box.center[0],z=o.z-env.b.box.center[1],P=(w,y,d)=>[x-o.nz*w+o.nx*d,y,z+o.nx*w+o.nz*d];k.face([P(-26,4,9),P(26,4,9),P(12,9,0),P(-12,9,0)],GLASS.clear,PAT.glass,[o.nx,1,o.nz]);k.face([P(-26,4,9),P(-12,9,0),P(-26,4,0)],GLASS.clear,PAT.glass,[0,1,0]);k.face([P(26,4,9),P(12,9,0),P(26,4,0)],GLASS.clear,PAT.glass,[0,1,0]);k.beam(P(-26,3.9,9),P(26,3.9,9),.3,COLOR.black);for(let w=-24;w<=24;w+=8)k.beam(P(w,0,8.6),P(w,3.9,8.6),.4,COLOR.black);}
  if(s.ridge){const a=at(.3,.5),b=at(.62,.5);k.beam([a[0],6.8,a[1]],[b[0],12.6,b[1]],5,GLASS.graphite,PAT.glass,.9);const p=at(.9,.3);k.cylinder(p[0],0,p[1],8,8,13.4,COLOR.pinkgranite,PAT.panel,30);k.cylinder(p[0],13.4,p[1],8.15,8.15,.5,COLOR.maroon,0,30);env.height=Math.max(env.height,13.9);}
  if(s.flags&&env.entry){const e=env.entry,x=e.x-env.b.box.center[0],z=e.z-env.b.box.center[1],c=['#c8383d','#2f61a8','#e0b03a','#3c8a55','#ffffff','#d1742f'];for(let i=0;i<10;i++){const px=x+e.nx*8-e.nz*(i*2.4-11),pz=z+e.nz*8+e.nx*(i*2.4-11);k.cylinder(px,0,pz,.06,.04,9,COLOR.alu,0,6);k.face([[px,7.6,pz],[px-e.nz*1.5,7.5,pz+e.nx*1.5],[px-e.nz*1.5,8.5,pz+e.nx*1.5],[px,8.7,pz]],c[i%6]);k.face([[px+.01,7.6,pz],[px,8.7,pz],[px-e.nz*1.5,8.5,pz+e.nx*1.5],[px-e.nz*1.5,7.5,pz+e.nx*1.5]],c[i%6]);}}
  if(s.stonewall&&env.entry){const e=env.entry,x=e.x-env.b.box.center[0],z=e.z-env.b.box.center[1];k.obox(x+e.nx*2-e.nz*9,-.3,z+e.nz*2+e.nx*9,-e.nz,e.nx,11,3.2,.7,COLOR.stone,PAT.stone);}
}
const ring4=(p,U,V,w,d)=>[[-1,-1],[1,-1],[1,1],[-1,1]].map(([a,b])=>[p[0]+U[0]*a*w/2+V[0]*b*d/2,p[1]+U[1]*a*w/2+V[1]*b*d/2]);
function entrance(env){
  const {kit:k,spec:s,entry:o}=env,x=o.x-env.b.box.center[0],z=o.z-env.b.box.center[1],e={o:[x+o.nz*0-(-o.nz)*0,z],ux:-o.nz,uz:o.nx,nx:o.nx,nz:o.nz};
  // e runs along the wall with its outward normal; s is measured from the door centre
  if(e.ux*o.nz*-1+e.uz*o.nx<0){e.ux=-e.ux;e.uz=-e.uz;}
  const w=Math.min(o.len-1,s.canopy?.w?Math.min(8,s.canopy.w*.6):env.b.area>500?4.4:1.8),n=Math.min(6,s.steps||1),y=n*.15,cw=Math.min(o.len,s.canopy?.w||w+1.6);
  const atrium=s.door==='atrium',h=atrium?7:s.door==='shutter'?4:2.75;
  strip(k,e,0,y,w+.5,h+.3,0,.35,s.door==='shutter'?'concrete':'frame');
  if(s.door==='shutter')strip(k,e,0,y,w,h,.3,.4,'alu',PAT.seam);
  else{pane(k,e,0,y+.05,w,h-.1,.37,atrium?GLASS.teal:GLASS.dark);const m=Math.max(2,Math.round(w/1.1));for(let i=0;i<=m;i++)strip(k,e,-w/2+w*i/m,y,.07,h,.36,.45,'alu');strip(k,e,0,y+2.2,w,.08,.36,.45,'alu');for(let i=0;i<m;i++)strip(k,e,-w/2+w*(i+.8)/m,y+.9,.04,.5,.44,.52,'alu');}
  for(let i=0;i<n;i++)strip(k,e,0,0,w+2+i*.3-(n-1)*.3+(n-1-i)*.6,.15*(i+1),0,1.5+(n-i-1)*.36,'granite',PAT.stone);
  if(n>1){const [a,b]=on(e,0,(1.5+n*.36)/2);env.platforms.push({x:a+env.b.box.center[0],z:b+env.b.box.center[1],ux:e.ux,uz:e.uz,nx:e.nx,nz:e.nz,w:w+2.4,d:1.5+(n-1)*.36,land:1.5,h:y});
    for(const d of [-1,1]){const q=on(e,d*(w/2+1),1.5),r=on(e,d*(w/2+1),1.5+(n-1)*.36);k.beam([q[0],y+.95,q[1]],[r[0],1.05,r[1]],.05,COLOR.alu);k.beam([r[0],0,r[1]],[r[0],1.05,r[1]],.05,COLOR.alu);k.beam([q[0],y,q[1]],[q[0],y+.95,q[1]],.05,COLOR.alu);}}
  const c=s.canopy?.s||(env.b.area>500?'slab':null);if(!c)return;const cy=y+(atrium?3:3.05),d=c==='slab'?2.6:3.2;
  if(c==='gable'){for(const q of [-1,1])for(const t of [2.7])strip(k,e,q*(cw/2-.5),y,.6,2.9,t-.3,t+.3,'granite');const P=(a,t,b)=>{const p=on(e,a,b);return [p[0],cy+t,p[1]];};for(const q of [-1,1])k.face([P(q*(cw/2+.4),0,0),P(q*(cw/2+.4),0,3.4),P(0,1.6,3.4),P(0,1.6,0)],COLOR.white,0,[e.ux*q,1,e.uz*q]);k.face([P(-cw/2-.4,0,3.4),P(cw/2+.4,0,3.4),P(0,1.6,3.4)],COLOR.white,0,[e.nx,0,e.nz]);strip(k,e,0,cy-.4,cw,.4,0,3.3,'white');}
  else if(c==='green'){for(let i=0;i<6;i++){const a=i/6*Math.PI,b=(i+1)/6*Math.PI,P=(t,o)=>{const p=on(e,-Math.cos(t)*cw/2,o);return [p[0],cy+Math.sin(t)*.9-.4,p[1]];};k.face([P(a,.2),P(b,.2),P(b,3.4),P(a,3.4)],COLOR.green,PAT.glass,[0,1,0]);k.face([P(a,.2),P(a,3.4),P(b,3.4),P(b,.2)],COLOR.green,0,[0,-1,0]);}for(const q of [-1,1])strip(k,e,q*cw/2,0,.09,cy-.4,3.2,3.3,'green');}
  else if(c==='glass'){const P=(a,t,b)=>{const p=on(e,a,b);return [p[0],cy+t,p[1]];};k.face([P(-cw/2,.4,5),P(cw/2,.4,5),P(cw/2-2,2.8,0),P(-cw/2+2,2.8,0)],GLASS.mint,PAT.glass,[e.nx,1,e.nz]);k.face([P(-cw/2,.38,5),P(cw/2,.38,5),P(cw/2-2,2.78,0),P(-cw/2+2,2.78,0)],GLASS.mint,PAT.glass,[-e.nx,-1,-e.nz]);strip(k,e,0,cy,cw,.4,4.8,5,'slate');for(const q of [-1,1])strip(k,e,q*(cw/2-.4),0,.5,cy,4.3,4.8,'black');}
  else{strip(k,e,0,cy,cw,c==='dark'?.8:.35,0,d,c==='dark'?'black':c==='red'?'crimson':'white');if(cw>5)for(const q of [-1,1]){const p=on(e,q*(cw/2-.5),d-.4);k.cylinder(p[0],0,p[1],.14,.14,cy,COLOR.alu,0,8,false);}}
}

const BESPOKE={
  // 관정관: a long cladded bar floating on a dark stone core, with the library steps passing under it
  kwanjeong(env){
    const {kit:k,U,V,ru,rv,at,ring}=env,q=offsetRing(ring,2.2);let base=clip(ring,U[0]*(ru[0]+(ru[1]-ru[0])*.62),U[1]*(ru[0]+(ru[1]-ru[0])*.62),U[0],U[1]),low=clip(ring,U[0]*(ru[0]+(ru[1]-ru[0])*.3),U[1]*(ru[0]+(ru[1]-ru[0])*.3),-U[0],-U[1]);
    // the public stair slips under the overhang, past the end of the stone base
    const cx=env.b.box.center,mid=(ru[0]+ru[1])/2,open=r=>{for(const p of env.passages||[]){const t=[p.a,p.b].map(q=>(q[0]-cx[0])*U[0]+(q[1]-cx[1])*U[1]),lo=Math.min(...t)-3.4,hi=Math.max(...t)+3.4;r=(lo+hi)/2>mid?clip(r,U[0]*lo,U[1]*lo,-U[0],-U[1]):clip(r,U[0]*hi,U[1]*hi,U[0],U[1]);}return r;};base=open(base);low=open(low);
    for(const [r,c] of [[base,'#4b4d4e'],[low,'#54575a']]){k.prism(r,-.2,19,c,PAT.stone);for(const e of edges(r,{...env,ring:r})){if(e.len<4)continue;for(const y of [4.5,9,13.5])pane(k,e,e.len/2,y,Math.min(8,e.len*.6),1.4,.05,GLASS.dark);curtain(k,{...e,o:on(e,e.len*.2,0),len:e.len*.6},.1,3.4,3.4,GLASS.dark,'frame',1.6,.08);}}
    k.prism(q,18.5,14.5,'#8f8d85',0,COLOR.roof,PAT.concrete);k.polygon(q,18.46,'#6f6a60',PAT.panel,false);
    const tone=['#a59d8d','#8e897f','#716f69','#3d6ea5','#a59d8d','#c1b9a8'];
    for(const e of edges(q,{...env,ring:q})){const n=Math.round(e.len/1.5);for(let r=0;r<9;r++)for(let i=0;i<n;i++){const x=(i+.5+(r%2)*.5)*e.len/n;if(x>e.len-.4)continue;const [a,b]=on(e,x-.6,.05),[c,d]=on(e,x+.6,.5),[g,h]=on(e,x-.6,.5*0+.05),y=18.7+r*1.58,t=tone[(i*5+r*3+(i*r)%4)%6];
      k.face([[a,y,b],[c,y,d],[c,y+1.45,d],[g,y+1.45,h]],t,t==='#3d6ea5'?PAT.glass:0,[e.nx,0,e.nz]);k.face([[c,y,d],[c,y+1.45,d],[c-e.nx*.5,y+1.45,d-e.nz*.5],[c-e.nx*.5,y,d-e.nz*.5]],'#4c4a45',0,[e.ux,0,e.uz]);}}
    env.height=33.2;env.open.push({inner:base,outer:ring,extra:[low]});
    const e=edges(ring,env).sort((a,b)=>b.len-a.len)[0],p=on(e,5,2.9);env.wallSign={x:p[0],y:31,z:p[1],nx:e.nx,nz:e.nz};
  },
  // 포스코스포츠센터: elliptical metal tube, glazed ends and a glass seam across the middle
  posco(env){
    const {kit:k,U,V,ru,rv,at}=env,L=ru[1]-ru[0]-2,w=(rv[1]-rv[0])/2-1,c=at(.5,.5),cy=8.2,ry=7.4,N=26;
    k.prism(offsetRing(env.ring,-3),-.2,3.4,COLOR.granite,PAT.panel);
    const P=(u,a,s=1)=>{const lean=Math.sin(a)*2.4*Math.sign(u);return [c[0]+U[0]*(u+lean)+V[0]*Math.cos(a)*w*s,cy+Math.sin(a)*ry*s,c[1]+U[1]*(u+lean)+V[1]*Math.cos(a)*w*s];};
    for(let i=0;i<N;i++){const a=i/N*Math.PI*2,b=(i+1)/N*Math.PI*2,m=(a+b)/2,n=[V[0]*Math.cos(m)/w,Math.sin(m)/ry,V[1]*Math.cos(m)/w];
      for(const [u,v,col,pat] of [[-L/2,-4,'#b9ac97',PAT.seam],[-4,4,GLASS.mint,PAT.glass],[4,L/2,'#b9ac97',PAT.seam]]){const side=Math.sin(m)<-.05&&Math.sin(m)>-.75;k.face([P(u,a),P(v,a),P(v,b),P(u,b)],side?GLASS.teal:col,side?PAT.glass:pat,n);}
      for(const d of [-1,1]){k.face([P(d*L/2,a,.9),P(d*L/2,b,.9),[c[0]+U[0]*d*L/2,cy,c[1]+U[1]*d*L/2]],GLASS.teal,PAT.glass,[U[0]*d,0,U[1]*d]);k.beam(P(d*(L/2),a,.98),P(d*(L/2),b,.98),1.1,COLOR.cream,0,.9);}}
    for(const d of [-1,1]){for(let t=-.7;t<=.71;t+=.28){const s=Math.sqrt(1-t*t)*.88,A=[c[0]+U[0]*d*(L/2+.1)+V[0]*t*w,cy-s*ry,c[1]+U[1]*d*(L/2+.1)+V[1]*t*w];k.beam(A,[A[0],cy+s*ry,A[2]],.12,COLOR.alu);}}
    env.height=cy+ry;if(env.entry)entrance({...env,spec:{canopy:{s:'slab',w:14},steps:1}});
  },
  // 규장각: stone podium, round columns, dark upper storey and a hipped tile roof with lifted corners
  kyujanggak(env){
    const {kit:k,ring,at,U,V,ru,rv}=env,pod=5;k.prism(ring,-.2,pod+.2,COLOR.stone,PAT.stone,'#a9a294',PAT.paving);
    for(const e of edges(ring,env)){strip(k,e,e.len/2,pod-.5,e.len+.4,1.1,0,.35,'slate',PAT.brick);strip(k,e,e.len/2,pod+.6,e.len+.7,.22,-.35,.5,'slate',PAT.tile);if(e.len>12)curtain(k,{...e,o:on(e,e.len*.12,.05),len:e.len*.6},.2,3.6,3.8,GLASS.dark,'frame',2,.1);}
    const w=(ru[1]-ru[0])*.62,d=(rv[1]-rv[0])*.6,c=at(.36,.45),P=(a,b)=>[c[0]+U[0]*a*w/2+V[0]*b*d/2,c[1]+U[1]*a*w/2+V[1]*b*d/2];
    const body=[P(-1,-1),P(1,-1),P(1,1),P(-1,1)];k.prism(offsetRing(body,-4),pod,4,COLOR.stone,PAT.smalltile);
    for(let i=0;i<=5;i++)for(const b of [-.93,.93]){const p=P(-.95+i*.38,b);k.cylinder(p[0],pod,p[1],.62,.62,4,COLOR.concrete,PAT.concrete,14,false);}
    for(let i=1;i<4;i++)for(const a of [-.95,.95]){const p=P(a,-.93+i*.465);k.cylinder(p[0],pod,p[1],.62,.62,4,COLOR.concrete,PAT.concrete,14,false);}
    k.prism(body,pod+4,4.2,'#55534f',PAT.panel);for(const e of edges(body,{...env,ring:body})){pane(k,e,e.len/2,pod+5.5,e.len-2,1.6,.05,GLASS.dark);for(let x=1;x<e.len;x+=1.8)strip(k,e,x,pod+5.5,.1,1.6,.05,.15,'alu');}
    const y=pod+8.2,O=1.24,ridge=[P(-.42,0),P(.42,0)],R=8;
    // each roof plane is a curved strip mesh: eaves sweep up toward the corners
    const eave=[[-O,-O*1.06],[O,-O*1.06],[O,O*1.06],[-O,O*1.06]];
    for(let s=0;s<4;s++){const A=eave[s],B=eave[(s+1)%4],ra=s===0?ridge[0]:s===1?ridge[1]:s===2?ridge[1]:ridge[0],rb=s===0?ridge[1]:s===1?ridge[1]:s===2?ridge[0]:ridge[0];
      const G=(t,v)=>{const m=[A[0]+(B[0]-A[0])*t,A[1]+(B[1]-A[1])*t],e=P(...m),r=[ra[0]+(rb[0]-ra[0])*t,ra[1]+(rb[1]-ra[1])*t],lift=1.9*Math.pow(Math.abs(t*2-1),3)*(1-v);return [e[0]+(r[0]-e[0])*v,y+lift+R*(v*.62+v*v*.38),e[1]+(r[1]-e[1])*v];};
      for(let i=0;i<14;i++)for(let j=0;j<6;j++){const a=G(i/14,j/6),b=G((i+1)/14,j/6),c2=G((i+1)/14,(j+1)/6),d2=G(i/14,(j+1)/6);k.face([a,b,c2],'#5c5f5e',PAT.tile,[0,1,0]);k.face([a,c2,d2],'#5c5f5e',PAT.tile,[0,1,0]);if(!j)k.face([a,b,[b[0],b[1]-.7,b[2]],[a[0],a[1]-.7,a[2]]],COLOR.concrete,0,[(a[0]+b[0])/2-c[0],0,(a[2]+b[2])/2-c[1]]);}
      for(let i=0;i<14;i++){const a=G(i/14,0),b=G((i+1)/14,0),p=P(A[0]/O*.98,A[1]/O*.95),r=P(B[0]/O*.98,B[1]/O*.95);const m=t=>[p[0]+(r[0]-p[0])*t,y,p[1]+(r[1]-p[1])*t];k.face([[a[0],a[1]-.7,a[2]],[b[0],b[1]-.7,b[2]],m((i+1)/14),m(i/14)],COLOR.concrete,PAT.concrete,[0,-1,0]);}}
    k.beam([ridge[0][0],y+R+.2,ridge[0][1]],[ridge[1][0],y+R+.2,ridge[1][1]],.8,'#474a49',0,.9);env.height=y+R+.6;if(env.entry)entrance({...env,spec:{canopy:{s:'slab',w:12},steps:1}});
  },
  // 버들골 풍산마당(노천강당): turfed, curved seating around a stage — walkable, not a building
  amphi(env){
    const {kit:k,at,U,V,ru,rv}=env,c=at(.5,.12),R=Math.min(ru[1]-ru[0],(rv[1]-rv[0]))*.92,a0=Math.atan2(V[1],V[0]);
    const P=(r,a,y)=>[c[0]+Math.cos(a)*r,y,c[1]+Math.sin(a)*r];
    for(let t=0;t<9;t++){const r0=R*.3+t*R*.077,r1=r0+R*.077,y=.4*(t+1);for(let i=0;i<20;i++){const a=a0-1.15+i*.115,b=a+.115;k.face([P(r0,a,y),P(r0,b,y),P(r1,b,y),P(r1,a,y)],t%2?'#8ea567':'#99ae74',PAT.grass,[0,1,0]);k.face([P(r0,a,y-.42),P(r0,b,y-.42),P(r0,b,y),P(r0,a,y)],COLOR.granite,PAT.stone,[-Math.cos(a),0,-Math.sin(a)]);k.face([P(r0,a,y+.02),P(r0,b,y+.02),P(r0+.5,b,y+.02),P(r0+.5,a,y+.02)],COLOR.granite,PAT.stone,[0,1,0]);}}
    for(let i=0;i<20;i++){const a=a0-1.15+i*.115,b=a+.115,r=R*.993;k.face([P(r,a,-.5),P(r,b,-.5),P(r,b,3.6),P(r,a,3.6)],COLOR.stone,PAT.stone,[Math.cos(a),0,Math.sin(a)]);}
    const s=at(.5,.05);k.obox(s[0],-.1,s[1],U[0],U[1],16,.9,8,'#a07f5b',PAT.wood);for(const d of [-1,1])k.beam([s[0]+U[0]*d*8,0,s[1]+U[1]*d*8],[s[0]+U[0]*d*7,8,s[1]+U[1]*d*7],.4,COLOR.alu);k.beam([s[0]-U[0]*7,8,s[1]-U[1]*7],[s[0]+U[0]*7,8,s[1]+U[1]*7],.5,COLOR.alu);
    env.height=8.2;env.open.push({inner:null,outer:env.ring});env.tiers={x:c[0],z:c[1],r0:R*.3,step:R*.077,n:9,rise:.4,a:a0,span:1.15};
  },
  stand(env){
    // the seats look at the running track
    const {kit:k,U,V,ru,rv}=env,at=(u,v)=>env.at(u,1-v),w=ru[1]-ru[0],d=rv[1]-rv[0],P=(u,y,v)=>{const p=at(u,v);return [p[0],y,p[1]];};
    for(let i=0;i<8;i++){const p=at(.5,(i+.5)/9);k.obox(p[0],-.2,p[1],U[0],U[1],w,.7+i*.5,d/9+.04,COLOR.granite,PAT.concrete);k.obox(p[0],.5+i*.5,p[1],U[0],U[1],w-.6,.12,.35,'#3f74a8');}
    const b=at(.5,.95);k.obox(b[0],-.2,b[1],U[0],U[1],w,5,d*.1,COLOR.granite,PAT.panel);
    for(const u of [.05,.35,.65,.95])k.beam(P(u,0,.95),P(u,9.4,.9),.35,COLOR.white);for(const s of [1,-1])k.face([P(-.03,9.4,1.05),P(1.03,9.4,1.05),P(1.03,10.6,-.1),P(-.03,10.6,-.1)],COLOR.alu,PAT.seam,[0,s,0]);env.height=10.6;
  },
  // 미술관: translucent box sliced on the diagonal, balanced on a small core
  moa(env){
    const {kit:k,at,U,V,ru,rv,ring}=env,P=(u,y,v)=>{const p=at(u,v);return [p[0],y,p[1]];},H=16.5,yb=u=>u<.3?1.2+(.3-u)*0:1.2+Math.max(0,u-.38)*13.5,yl=u=>u<.38?1.2+(.38-u)*12:yb(u);
    const M=16,g='#9fb8b1';
    for(const v of [0,1])for(let i=0;i<M;i++){const a=i/M,b=(i+1)/M;k.face([P(a,yl(a),v),P(b,yl(b),v),P(b,H,v),P(a,H,v)],g,PAT.seam,[V[0]*(v?1:-1),0,V[1]*(v?1:-1)]);}
    for(let i=0;i<M;i++){const a=i/M,b=(i+1)/M;k.face([P(a,yl(a),0),P(b,yl(b),0),P(b,yl(b),1),P(a,yl(a),1)],COLOR.alu,PAT.panel,[0,-1,0]);}
    for(const u of [0,1])k.face([P(u,yl(u),0),P(u,yl(u),1),P(u,H,1),P(u,H,0)],g,PAT.seam,[U[0]*(u?1:-1),0,U[1]*(u?1:-1)]);
    k.face([P(0,H,0),P(1,H,0),P(1,H,1),P(0,H,1)],COLOR.white,PAT.panel,[0,1,0]);
    for(const v of [-.006,1.006]){for(let i=0;i<8;i++){const a=i/8,b=(i+1)/8;k.beam(P(a,yl(a),v),P(a,H,v),.22,COLOR.white);k.beam(P(i%2?a:b,yl(i%2?a:b),v),P(i%2?b:a,H,v),.26,COLOR.white);k.beam(P(a,yl(a),v),P(b,yl(b),v),.3,COLOR.white);}k.beam(P(0,H,v),P(1,H,v),.6,COLOR.white);k.beam(P(0,H*.62,v),P(1,H*.62,v),.2,COLOR.white);}
    for(const u of [-.004,1.004]){k.beam(P(u,H,0),P(u,H,1),.6,COLOR.white);k.beam(P(u,yl(u>.5?1:0),0),P(u,yl(u>.5?1:0),1),.4,COLOR.white);for(let i=0;i<4;i++)k.beam(P(u,i%2?yl(u>.5?1:0):H,i/4),P(u,i%2?H:yl(u>.5?1:0),(i+1)/4),.24,COLOR.white);}
    const c=[P(.28,0,.25),P(.5,0,.25),P(.5,0,.75),P(.28,0,.75)].map(p=>[p[0],p[2]]);k.prism(c,-.2,4,COLOR.concrete,PAT.concrete);for(const e of edges(c,{...env,ring:c}))curtain(k,{...e,o:on(e,e.len*.15,0),len:e.len*.7},.1,2.8,3,GLASS.clear,'white',1.4,.08);
    env.height=H+.4;env.open.push({inner:c,outer:ring});
  },
  // 엔지니어하우스: low hall with sloping corrugated roof, skylight and leaning struts
  engineerhouse(env){
    const {kit:k,at,U,V,ru,rv,ring}=env,q=core(ring,2.5);k.prism(q,-.1,3.8,COLOR.cream,0);
    for(const e of edges(ring,env)){if(e.len<4)continue;curtain(k,{...e,o:on(e,0,-2.6),len:e.len},.1,3.4,3.4,GLASS.def,'frame',2,.08);for(const x of spread(e.len,6)){const a=on(e,x,-2.2),b=on(e,x,.9);k.beam([a[0],0,a[1]],[b[0],3.9,b[1]],.32,COLOR.white);}strip(k,e,e.len/2,3.8,e.len+2,.35,-3,1.2,'white');}
    const top=core(ring,5),n=ring.length;for(let i=0;i<n;i++){const a=ring[i],b=ring[(i+1)%n],c=top[(i+1)%n],d=top[i];k.face([[a[0],4.1,a[1]],[b[0],4.1,b[1]],[c[0],8.4,c[1]]],COLOR.concrete,PAT.seam,[0,1,0]);k.face([[a[0],4.1,a[1]],[c[0],8.4,c[1]],[d[0],8.4,d[1]]],COLOR.concrete,PAT.seam,[0,1,0]);}
    k.polygon(top,8.4,COLOR.roof,PAT.concrete);const w=(ru[1]-ru[0])*.7;for(let i=0;i<8;i++){const a=at(.15+i*.0875,.5),b=at(.15+(i+1)*.0875,.5),m=[(a[0]+b[0])/2,(a[1]+b[1])/2];k.beam([a[0],8.5,a[1]],[m[0],10.4,m[1]],.2,COLOR.white);k.beam([m[0],10.4,m[1]],[b[0],8.5,b[1]],.2,COLOR.white);k.beam([a[0],10.4,a[1]],[b[0],10.4,b[1]],.2,COLOR.white);}
    const o=env.entry;if(o){const x=o.x-env.b.box.center[0],z=o.z-env.b.box.center[1],P=(a,y,d)=>[x-o.nz*a+o.nx*d,y,z+o.nx*a+o.nz*d];k.face([P(-7,4.6,1),P(7,4.6,1),P(7,9.6,-6),P(-7,9.6,-6)],GLASS.deepblue,PAT.glass,[o.nx,1,o.nz]);for(let i=-7;i<=7;i+=1.4)k.beam(P(i,4.65,1.05),P(i,9.65,-5.95),.1,COLOR.alu);entrance({...env,spec:{canopy:{s:'slab',w:12},steps:1}});}
    env.height=10.5;
  },
};
