// Roadside planting is illustrative, not a surveyed tree inventory.
let placeTrees;
try {
  const placement = await import('./assets/placement.js');
  await placement.default();
  placeTrees = placement.place_trees;
} catch (error) {
  console.warn('Using JavaScript for roadside placement', error);
}

function inside([x,z], polygon) {
  let result=false;
  for(let i=0,j=polygon.length-1;i<polygon.length;j=i++){
    const [ax,az]=polygon[i],[bx,bz]=polygon[j];
    if((az>z)!==(bz>z)&&x<(bx-ax)*(z-az)/(bz-az)+ax)result=!result;
  }
  return result;
}
function distance(p,a,b){
  const dx=b[0]-a[0],dz=b[1]-a[1],length=dx*dx+dz*dz;
  const t=length?Math.max(0,Math.min(1,((p[0]-a[0])*dx+(p[1]-a[1])*dz)/length)):0;
  return Math.hypot(p[0]-a[0]-t*dx,p[1]-a[1]-t*dz);
}
function nearLine(p,points,radius){return points.some((v,i)=>i&&distance(p,points[i-1],v)<radius)}
const WIDTH={trunk:16,primary:14,secondary:12,secondary_link:7,tertiary:10,residential:7,unclassified:6,living_street:5,service:5.5,pedestrian:5,track:3,footway:2.4,cycleway:2.5,path:1.6,steps:2.6};
const halfWidth=road=>(road.main?8.5:WIDTH[road.type]||3)/2+1;
// Avenues are planted first, then the wider walkways, so the limit is spent on
// the routes that actually shape the campus rather than on short back paths.
const PLANTED=[
  {match:road=>!['footway','path','steps','pedestrian','cycleway','track'].includes(road.type),spacing:18,gap:3.3},
  {match:road=>road.type==='pedestrian'||road.type==='footway',spacing:22,gap:3},
];
// Send each layer once, as [count, clearance, x0, z0, ...] records.
function pack(layer, points, clearance) {
  const out = new Float64Array(layer.reduce((n,item)=>n+2+2*points(item).length,0));
  let i=0;
  for (const item of layer) {
    const line=points(item);
    out[i++]=line.length;
    out[i++]=clearance(item);
    for (const [x,z] of line) { out[i++]=x; out[i++]=z; }
  }
  return out;
}

export function roadsideTrees(data,limit=420){
  if(limit<=0)return [];
  const candidates=[];
  for(const pass of PLANTED)for(const road of data.roads){
    if(!pass.match(road))continue;
    for(let i=1;i<road.points.length;i++){
      const a=road.points[i-1],b=road.points[i],dx=b[0]-a[0],dz=b[1]-a[1],length=Math.hypot(dx,dz);
      if(length<pass.spacing*.6)continue;
      for(let along=10;along<length;along+=pass.spacing){
        for(const side of [-1,1]){
          const offset=(halfWidth(road)+pass.gap)*side;
          const p=[a[0]+dx*along/length-dz/length*offset,a[1]+dz*along/length+dx/length*offset];
          candidates.push(p);
        }
      }
    }
  }
  const result=[];
  // Both planting gaps must exceed the clearance from the candidate's own road.
  const clearance=r=>halfWidth(r)+2.7;
  if(placeTrees){
    const coords=placeTrees(new Float64Array(candidates.flat()),
      pack(data.boundary,p=>p,()=>0),pack(data.buildings,b=>b.footprint,()=>5),
      pack(data.roads,r=>r.points,clearance),limit);
    for(let i=0;i<coords.length;i+=2)result.push([coords[i],coords[i+1]]);
  }else{
    // Skip expensive point/segment checks outside each expanded bounding box.
    const bounds=(line,radius)=>{
      const xs=line.map(p=>p[0]),zs=line.map(p=>p[1]);
      return {line,radius,x0:Math.min(...xs)-radius,x1:Math.max(...xs)+radius,
        z0:Math.min(...zs)-radius,z1:Math.max(...zs)+radius};
    };
    const buildings=data.buildings.map(b=>bounds(b.footprint,5));
    const roads=data.roads.map(r=>bounds(r.points,clearance(r)));
    const near=(p,b)=>p[0]>=b.x0&&p[0]<=b.x1&&p[1]>=b.z0&&p[1]<=b.z1;
    for(const p of candidates){
      if(!data.boundary.some(poly=>inside(p,poly)))continue;
      if(buildings.some(b=>near(p,b)&&(inside(p,b.line)||nearLine(p,b.line,b.radius))))continue;
      if(roads.some(r=>near(p,r)&&nearLine(p,r.line,r.radius)))continue;
      if(result.some(q=>Math.hypot(p[0]-q[0],p[1]-q[1])<11))continue;
      result.push(p);if(result.length>=limit)break;
    }
  }
  return result;
}
