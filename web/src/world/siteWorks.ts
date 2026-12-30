import {archRise, bridgeLane, getTerrainHeight, libraryApron} from './terrainElevation';
import {gradedPolygon, groundMatrix} from './terrainMesh';
import * as THREE from 'three';
import { lakeLayer } from './lakeReflection';
import type { CampusMaterials, SiteFinish } from './materials';
import type { BridgeFeature, RoadFeature } from '../types';

type XZ = [number,number];
type Face = XZ[][];
interface Survey {
  pond: XZ[]; bank: XZ[]; crossing: XZ[]; paths: Face[];
  zones: {zone: string; surface: SiteFinish; polygons: Face[]; lines: Face[]}[];
}
async function loadSite(): Promise<Survey> {
  const noCache = new URLSearchParams(window.location.search).get('nocache') === '1';
  for (let attempt=0; ; attempt++) {
    try {
      const response=await fetch(`${import.meta.env.BASE_URL}data/plazas.json?v=9.6`, {cache:noCache?'no-store':attempt?'reload':'default'});
      if (!response.ok) throw new Error('Site survey '+response.status);
      return await response.json();
    } catch (err) {
      if (attempt===2) throw err;
      await new Promise(resolve=>setTimeout(resolve,300*(attempt+1)));
    }
  }
}
export const survey = await loadSite();
const add=(a:XZ,b:XZ,t=1):XZ=>[a[0]+b[0]*t,a[1]+b[1]*t];
const sub=(a:XZ,b:XZ):XZ=>add(a,b,-1);
const norm=([x,z]:XZ):XZ=>[-z,x];
const dot=(a:XZ,b:XZ)=>a[0]*b[0]+a[1]*b[1];
const unit=(v:XZ):XZ=>[v[0]/Math.hypot(...v),v[1]/Math.hypot(...v)];
const polar=(a:number):XZ=>[Math.cos(a),Math.sin(a)];
const TAU=2*Math.PI;
const center:XZ=[-40.16,20.32];
const deckMid:XZ=[-253.35,127.36], deckAxis=unit([47.75,26.42]);
export function dockCut(x:number,z:number) {
  const v=sub([x,z],deckMid);
  return Math.abs(dot(v,deckAxis))<=14.25 && Math.abs(dot(v,norm(deckAxis)))<1.6;
}
const slopeStart:XZ=[45.52,-22.85], slopeAxis=unit([74.49,78.18]);
export function shoreStation(x:number,z:number) {
  const v=sub([x,z],slopeStart);
  return Math.abs(dot(v,norm(slopeAxis)))<.35 ? dot(v,slopeAxis) : -1;
}
export const renewedBridge=(id:string)=>id!=='bridge_290127045';
export const deckWidth=bridgeLane;

// The library owns its own crossing. Retire the old stepped city decks as
// one group, regardless of which finishes first (streaming GLB or survey).
function retireCityDecks(scene: THREE.Scene) {
  function retire(root: THREE.Object3D) {
    if(root.userData.v4AssetId!=='city_context') return false;
    const legacy = root.getObjectByName('HQU_Campus_Bridges_V4');
    if(legacy) legacy.visible=false;
    return true;
  }
  function added({child}:{child:THREE.Object3D}) {
    if(retire(child)) scene.removeEventListener('childadded',added);
  }
  if(!scene.children.some(retire)) scene.addEventListener('childadded',added);
}

// Merge horizontal faces and strips by surface. Shared UVs are expressed in metres.
class Batch {
  pos:number[]=[]; uv:number[]=[]; idx:number[]=[];
  point(p:XZ,y:number,u=p[0]/7.2,v=p[1]/7.2) {
    this.pos.push(p[0],y+getTerrainHeight(...p),p[1]);this.uv.push(u,v);
  }
  face(rings:Face,y:number,angle=0) {
    if(!rings.length)return;
    const [a,...h]=rings.map(r=>r.map(([x,z])=>new THREE.Vector2(x,z)));
    const base=this.pos.length/3;
    const u=polar(angle),v=norm(u);
    if(rings.flat().some(p=>getTerrainHeight(...p)>.0001)) {
      const geo=gradedPolygon(rings,2.5), pos=geo.getAttribute('position'), idx=geo.getIndex()!;
      for(let i=0;i<idx.count;i++)this.idx.push(base+idx.getX(i));
      for(let i=0;i<pos.count;i++){
        const p:XZ=[pos.getX(i),pos.getZ(i)];
        this.point(p,y,dot(p,u)/7.2,dot(p,v)/7.2);
      }
      return;
    }
    for(const f of THREE.ShapeUtils.triangulateShape(a,h))this.idx.push(base+f[2],base+f[1],base+f[0]);
    for(const p of rings.flat())this.point(p,y,dot(p,u)/7.2,dot(p,v)/7.2);
  }
  quad(a:XZ,b:XZ,c:XZ,d:XZ,ya:number,yb=ya,yc=ya,yd=ya) {
    const mid=(p:XZ,q:XZ):XZ=>[(p[0]+q[0])/2,(p[1]+q[1])/2];
    if(Math.max(Math.hypot(...sub(a,b)),Math.hypot(...sub(c,d)))>3.5){
      const m=mid(a,b),n=mid(d,c),l=(ya+yb)/2,r=(yd+yc)/2;
      this.quad(a,m,n,d,ya,l,r,yd); this.quad(m,b,c,n,l,yb,yc,r);return;
    }
    if(Math.max(Math.hypot(...sub(a,d)),Math.hypot(...sub(b,c)))>3.5){
      const m=mid(a,d),n=mid(b,c),l=(ya+yd)/2,r=(yb+yc)/2;
      this.quad(a,b,n,m,ya,yb,r,l); this.quad(m,n,c,d,l,r,yc,yd);return;
    }
    const i=this.pos.length/3;
    this.point(a,ya);this.point(b,yb);this.point(c,yc);this.point(d,yd);
    const sign=dot(norm(sub(b,a)),sub(c,a));
    if(sign>0)this.idx.push(i,i+2,i+1,i,i+3,i+2);
    else this.idx.push(i,i+1,i+2,i,i+2,i+3);
  }
  emit(scene:THREE.Scene,mat:THREE.Material,castShadow=false) {
    if(!this.idx.length)return;
    const g=new THREE.BufferGeometry();
    g.setAttribute('position',new THREE.Float32BufferAttribute(this.pos,3));
    g.setAttribute('uv',new THREE.Float32BufferAttribute(this.uv,2));
    g.setIndex(this.idx);g.computeVertexNormals();
    const m=new THREE.Mesh(g,mat); m.receiveShadow=true;
    m.castShadow=castShadow;
    m.layers.enable(lakeLayer);
    m.name='GIS75_'+mat.name; scene.add(m);
  }
}
const spokes=['way_166403406','way_166403396','way_173710753'];
const joint=13;
export function trimSpoke(r:RoadFeature):XZ[] {
  const pts=r.points.slice();
  if(!spokes.includes(r.id))return pts;
  const end=r.id===spokes[2];
  if(end)pts.reverse();
  pts[0]=add(pts[0],unit(sub(pts[1],pts[0])),joint);
  return end?pts.reverse():pts;
}

export function buildSite(scene:THREE.Scene,m:CampusMaterials,roads:RoadFeature[],bridges:BridgeFeature[],clay:boolean) {
  const batches=new Map<THREE.Material,Batch>();
  const batch=(material:THREE.Material)=>{
    let b=batches.get(material);
    if(!b){b=new Batch(); batches.set(material,b)}
    return b;
  };
  const twoSided=(mat:THREE.MeshStandardMaterial)=>{
    const t=mat.clone();t.side=THREE.DoubleSide;
    t.onBeforeCompile=mat.onBeforeCompile;t.customProgramCacheKey=mat.customProgramCacheKey;
    return t;
  };
  const curb=batch(twoSided(m.curbStone3D)), stone=batch(twoSided(m.site.slab));
  const dark=batch(twoSided(m.site.basalt)),gravel=batch(twoSided(m.site.pebble));
  const sw=batch(m.sidewalkGranite),red=batch(m.sidewalkRedBrickTrim);
  const road=batch(m.asphaltJunction), white=batch(m.roadMarking);
  const ochre=m.roadMarking.clone();
  ochre.onBeforeCompile=m.roadMarking.onBeforeCompile;
  ochre.customProgramCacheKey=m.roadMarking.customProgramCacheKey;
  ochre.color.set(clay?0xe5e5e5:0xcfa03a);
  const yellow=batch(ochre);
  const instances=new Map<THREE.Material,THREE.Matrix4[]>();
  function box(mat:THREE.Material,p:XZ,axis:XZ,len:number,w:number,bottom:number,top:number) {
    const xform=new THREE.Matrix4().makeRotationY(-Math.atan2(axis[1],axis[0]));
    xform.scale(new THREE.Vector3(len,top-bottom,w));
    xform.setPosition(p[0],(top+bottom)/2,p[1]);
    if(!instances.has(mat))instances.set(mat,[]);
    instances.get(mat)!.push(xform);
  }
  // Orient each ring so the interior is on its left. Limit mitres on narrow planting beds.
  function edge(r:XZ[],fn:(a:XZ,b:XZ,na:XZ,nb:XZ)=>void) {
    const n=r.length;
    const ns=r.map((p,i)=>norm(unit(sub(r[(i+1)%n],p))));
    const joins=ns.map((p,i)=>{
      const q=add(p,ns[(i+n-1)%n]);
      return add([0,0],q,1/Math.max(.65,dot(q,p)));
    });
    r.forEach((p,i)=>fn(p,r[(i+1)%n],joins[i],joins[(i+1)%n]));
  }
  for(const z of survey.zones) {
    const angle=/PZ(01|1[5-9])/.test(z.zone) ? .56 : -.75;
    for(const f of z.polygons) {
      batch(m.site[z.surface]).face(f,.025,angle);
      for(const ring of f)edge(ring,(a,b,n,k)=>{
        const c=add(b,k,.16),d=add(a,n,.16);
        dark.quad(a,b,c,d,.036);
        dark.quad(a,b,b,a,.012,.012,.036,.036);
        dark.quad(d,c,c,d,.024,.024,.036,.036);
      });
    }
    for(const f of z.lines)white.face(f,.034);
  }
  for(const f of survey.paths)batch(m.site.bond).face(f,.032,.52);
  const pond=survey.bank;
  // GIS outline clockwise in XZ. Choose the inward miter from actual winding.
  const dir=Math.sign(THREE.ShapeUtils.area(pond.map(p=>new THREE.Vector2(...p))));
  const [start,finish]=survey.crossing;
  const axis=unit(sub(finish,start)),across=norm(axis),l=Math.hypot(...sub(finish,start));
  const at=(u:number,v:number)=>add(add(start,axis,u),across,v);
  edge(pond,(a,b,n,k)=>{
    const count=Math.ceil(Math.hypot(...sub(b,a))/.55);
    const interp=(a:XZ,b:XZ,t:number)=>add(a,sub(b,a),t/count);
    for(let j=0;j<count;j++){
      const p=interp(a,b,j),q=interp(a,b,j+1);
      const np=interp(n,k,j),nq=interp(n,k,j+1);
      const mid=add(p,sub(q,p),.5);
      const bridge=Math.abs(dot(sub(mid,start),across))<1.66 && Math.abs(dot(sub(mid,start),axis)-l/2)<l/2+1;
      const pa=add(p,np,-.36*dir),qa=add(q,nq,-.36*dir);
      const pb=add(p,np,.14*dir),qb=add(q,nq,.14*dir);
      gravel.quad(pb,qb,add(q,nq,.58*dir),add(p,np,.58*dir),-.025,-.025,-.46,-.46);
      if(bridge)continue;
      stone.quad(pa,qa,qb,pb,.102);
      stone.quad(pb,qb,qb,pb,.102,.102,-.06,-.06);
      stone.quad(qa,pa,pa,qa,.102,.102,-.015,-.015);
    }
  });
  // Individually bedded cobbles break up the perfectly straight waterline.
  const rocks:THREE.Matrix4[]=[];
  let seed=19092;
  const rand=()=>((seed=Math.imul(1664525,seed)+1013904223>>>0)/4294967296);
  edge(pond,(a,b,n,k)=>{
    const count=Math.ceil(Math.hypot(...sub(b,a))/.21);
    for(let i=0;i<count;i++){
      const t=(i+rand()*.75)/count, normal=add(n,sub(k,n),t);
      const v=add(add(a,sub(b,a),t),normal,dir*(.21+.11*rand()));
      if(Math.abs(dot(sub(v,start),across))<1.6 && Math.abs(dot(sub(v,start),axis)-l/2)<l/2+1)continue;
      const rock=new THREE.Matrix4().makeRotationY(rand()*Math.PI);
      rock.scale(new THREE.Vector3(.09+rand()*.085,.06+rand()*.045,.08+rand()*.046));
      rock.setPosition(v[0],-.145-rand()*.048,v[1]); rocks.push(rock);
    }
  });
  const pebbles=new THREE.InstancedMesh(new THREE.IcosahedronGeometry(1,0),m.site.pebble,rocks.length);
  rocks.forEach((r,i)=>pebbles.setMatrixAt(i,r));pebbles.receiveShadow=true;scene.add(pebbles);
  box(m.site.basalt,at(l/2,0),axis,l+1.8,2.82,-.17,.068);
  for(let i=0;i<22;i++){
    const pitch=(l+1.8)/22;
    box(m.site.slab,at(-.9+(i+.5)*pitch,0),axis,pitch-.012,2.65,.068,.118);
  }
  for(const s of [-1,1]){
    box(m.curbStone3D,at(l/2,s*1.37),axis,l+1.6,.14,.068,.205);
    for(const u of [.15,.5,.85])box(m.site.basalt,at(u*l,s*.95),axis,.36,.36,-1,.0);
  }

  // V09 & S10: 28 m parallel run, perpendicular look-out. The existing dock at (-108,198)
  // is retired by the loader. No second underwater platform is drawn.
  const timber=m.site.teak,post=clay?m.site.basalt:new THREE.MeshStandardMaterial({color:0x805331,roughness:.78});
  const dock=(u:number,v:number)=>add(add(deckMid,deckAxis,u),norm(deckAxis),v);
  function deck(a:number,b:number,v:number,w:number,rows:number) {
    box(post,dock((a+b)/2,(v+w)/2),deckAxis,b-a,w-v,-.19,.031);
    const pitch=(w-v)/rows;
    for(let i=0;i<rows;i++){
      const z=v+(i+.5)*pitch;
      const boards=Math.ceil((b-a)/4);
      for(let j=0;j<boards;j++){
        const step=(b-a)/boards;
        box(timber,dock(a+(j+.5)*step,z),deckAxis,step-.012,pitch-.008,.031,.105);
      }
    }
    for(let u=a+.17;u<b;u+=(b-a-.34)/Math.ceil((b-a)/2.6)) {
      for(const t of [v+.16,w-.16])box(post,dock(u,t),deckAxis,.2,.2,-1.92,-.16);
    }
  }
  deck(-14.25,14.25,-1.07,1.6,17);
  deck(2.1,9.4,1.602,5.1,22);
  for(const u of [-13.9,-10.8,-7.7,-4.6,-1.5,1.6,9.85,13.95]){
    box(timber,dock(u,1.43),deckAxis,.23,.23,-.22,1.05);
    box(post,dock(u,1.43),deckAxis,.26,.26,.89,.94);
  }
  // Grass slope and two flights of water steps along the northeast (library) bank.
  const shore=(s:number,t:number)=>add(add(slopeStart,slopeAxis,s),norm(slopeAxis),t);
  const grass=batch(m.campusLawn);
  for(const [a,b] of [[8,29],[33,65],[69,94]]) {
    grass.quad(shore(a,-.06),shore(b,-.06),shore(b,1.86),shore(a,1.86),.012,.012,-.74,-.74);
    gravel.quad(shore(a,1.86),shore(b,1.86),shore(b,2.5),shore(a,2.5),-.74,-.74,-.95,-.95);
  }
  for(const s of [31,67])for(let i=0;i<6;i++)box(m.site.slab,shore(s,.18+.39*i),slopeAxis,4.02,.392,-1,.055-.144*i);

  // Offset a straight edge by the fillet radius. Intersect it with the concentric
  // circle R+r. The perpendicular projections give both exact tangency points.
  const R=21.45,fillet=4.6;
  const spokesByAngle=spokes.map(id=>{
    const r=roads.find(x=>x.id===id)!;
    const [a,b]=id===spokes[2] ? [...r.points].reverse() : r.points;
    const u=unit(sub(b,a)),n=norm(u);
    const point=(s:number,t:number)=>add(add(a,u,s),n,t);
    const se=id===spokes[2],hw=2.7;
    function corner(side:number){
      const off=side*(hw+fillet),base=sub(point(0,off),center);
      const s=Math.sqrt((R+fillet)**2-dot(base,n)**2)-dot(base,u);
      const c=point(s,off),v=unit(sub(c,center));
      const angle=Math.atan2(v[1],v[0]);
      const target=unit(sub(point(s,side*hw),c));
      const delta=Math.atan2(dot(norm(v),target),-dot(v,target));
      const arc=Array.from({length:17},(_,j)=>{
        const radial=polar(angle-delta*j/16);
        return {p:add(c,radial,-fillet),n:radial};
      });
      arc.push({p:point(9,side*hw),n:add([0,0],n,side)});
      arc.push({p:point(joint,side*(se?1.9:hw)),n:add([0,0],n,side)});
      return {angle,arc};
    }
    const left=corner(-1),right=corner(1);
    const rect=(batch:Batch,s:number,t:number,len:number,w:number)=>{
      batch.quad(point(s,t),point(s+len,t),point(s+len,t+w),point(s,t+w),.072);
    };
    for(let i=-3;i<=3;i++)rect(white,4.3,.73*i-.19,2.95,.38);
    const tri=[point(2.55,1.1),point(3.95,.56),point(3.95,1.64)];
    const inner=tri.map(p=>add(p,sub(point(3.48,1.1),p),.28));
    white.face([tri,inner],.072);
    rect(yellow,8.25,-.062,joint-8.25,.124);
    return {left,right,se,angle:Math.atan2(u[1],u[0])};
  }).sort((a,b)=>a.angle-b.angle);
  const outer:XZ[]=[];
  for(let k=0;k<3;k++){
    const current=spokesByAngle[k],next=spokesByAngle[(k+1)%3];
    const arc=[...current.right.arc].reverse();
    const a=current.right.angle, span=(next.left.angle-a+TAU)%TAU;
    const count=Math.ceil(span*R/.52);
    for(let j=1;j<count;j++){
      const n=polar(a+span*j/count);
      arc.push({p:add(center,n,R),n});
    }
    arc.push(...next.left.arc);
    outer.push(...arc.map(q=>q.p));
    for(let j=0;j<arc.length-1;j++){
      const {p,n}=arc[j],{p:q,n:t}=arc[j+1];
      const A=(s:number)=>add(p,n,s),B=(s:number)=>add(q,t,s);
      const w0=(current.se&&j===0)?1.01:1.51,w1=(next.se&&j===arc.length-2)?1.01:1.51;
      const ped=Math.hypot(p[0]+52.3,p[1]-38.1)<1.65;
      if(!ped){
        curb.quad(p,q,B(.16),A(.16),.145);
        curb.quad(p,q,q,p,.02,.02,.145,.145);
        curb.quad(A(.16),B(.16),B(.16),A(.16),.145,.145,.04,.04);
        red.quad(A(.16),B(.16),B(.46),A(.46),.052);
      }
      sw.quad(A(ped?0:.46),B(ped?0:.46),B(w1),A(w0),.045);
    }
  }
  road.face([outer,Array.from({length:128},(_,j)=>add(center,polar(TAU*j/128),16.17))],.06);
  // Continuous crown, abutments and stone rails share one station curve.
  if(bridges.some(b=>renewedBridge(b.id))) retireCityDecks(scene);
  for(const b of bridges.filter(br=>!renewedBridge(br.id))){
    const hw=b.width/2, lane=hw-.81;
    for(const [a,end] of [[b.p0,b.p1],[b.p1,b.p0]]){
      const axis=unit(sub(a,end)),across=norm(axis);
      const at=(s:number,d:number)=>add(add(a,axis,s),across,d);
      for(let i=0;i<18;i++){
        const s=i/6,e=(i+1)/6;
        const y=(t:number,edge=false)=>.063+libraryApron(t,edge);
        road.quad(at(s,-lane),at(e,-lane),at(e,lane),at(s,lane),y(s),y(e),y(e),y(s));
        for(const sign of [-1,1]){
          const q=lane*sign,h=hw*sign;
          sw.quad(at(s,q),at(e,q),at(e,h),at(s,h),y(s,true),y(e,true),y(e,true),y(s,true));
          curb.quad(at(s,q),at(e,q),at(e,q),at(s,q),y(s),y(e),y(e,true),y(s,true));
          stone.quad(at(s,h),at(e,h),at(e,h),at(s,h),.02,.02,y(e,true),y(s,true));
        }
      }
    }
  }
  for(const b of bridges.filter(br=>renewedBridge(br.id))){
    const main=b.id==='bridge_412581716',L=Math.hypot(...sub(b.p1,b.p0));
    const u=unit(sub(b.p1,b.p0)),n=norm(u),hw=deckWidth(b)/2;
    const p=(s:number,t:number)=>add(add(b.p0,u,s),n,t);
    const y=(s:number)=>.06+archRise(b,s/L);
    const strip=(mat:Batch,from:number,to:number,a:number,h:number,dy:number)=>{
      const count=Math.ceil((to-from)/.24);
      for(let j=0;j<count;j++){
        const s=from+(to-from)*j/count,e=from+(to-from)*(j+1)/count;
        mat.quad(p(s,a),p(e,a),p(e,h),p(s,h),y(s)+dy,y(e)+dy,y(e)+dy,y(s)+dy);
      }
    };
    strip(b.width<4?batch(m.walkwayPaver):road,0,L,-hw,hw,0);
    const apron=main?4.2:0;
    // End the raised walk outside the through lanes. Drop curbs into the pavement.
    if(main)for(const s of [0,L-apron]){
      strip(road,s,s+apron,-b.width/2,-hw,0);
      strip(road,s,s+apron,hw,b.width/2,0);
    }
    strip(dark,0,L,-b.width/2,b.width/2,-.36);
    for(const side of [-1,1]){
      const d=b.width*.5*side;
      strip(sw,apron,L-apron,side*hw,d,.065);
      if(b.width>=6)strip(red,apron,L-apron,side*(hw+.08),side*(hw+.33),.073);
      const segments=Math.ceil(L/.24);
      for(let j=0;j<segments;j++){
        const s=L*j/segments,e=L*(j+1)/segments;
        if(main && ((s+e)/2<apron || (s+e)/2>L-apron)){
          dark.quad(p(s,d),p(e,d),p(e,d),p(s,d),y(s)-.36,y(e)-.36,y(e),y(s));
          continue;
        }
        dark.quad(p(s,d),p(e,d),p(e,d),p(s,d),y(s)-.36,y(e)-.36,y(e)+.065,y(s)+.065);
        curb.quad(p(s,hw*side),p(e,hw*side),p(e,hw*side),p(s,hw*side),y(s),y(e),y(e)+.065,y(s)+.065);
      }
      for(const s of [apron,L-apron])curb.quad(p(s,side*hw),p(s,d),p(s,d),p(s,side*hw),y(s),y(s),y(s)+.065,y(s)+.065);
      if(!main)continue;
      for(const s of [4.1,L*.5,L-4.1]){
        const at=p(s,d-side*.22),base=y(s)+.065;
        box(m.curbStone3D,at,u,.44,.44,base,base+1.36);
        box(m.lampBulb,at,u,.32,.32,base+1.36,base+4.14);
        for(let k=0;k<6;k++)box(m.lampPole,at,u,.36,.36,base+1.36+k*.54,base+1.41+k*.54);
        box(m.lampPole,at,u,.9,.9,base+4.14,base+4.25);
      }
    }
    if(main){
      const setback=1.40+5.2;
      for(const mid of [setback,L-setback])for(let i=-3;i<=3;i++)
        strip(white,mid-1.46,mid+1.46,i*.73-.195,i*.73+.195,.012);
      strip(yellow,setback+1.68,L-setback-1.68,-.068,.068,.012);
    }
  }
  for(const [mat,b] of batches) b.emit(scene,mat,b===dark);
  const cube=new THREE.BoxGeometry();
  for(const [mat,list] of instances){
    const mesh=new THREE.InstancedMesh(cube,mat,list.length);
    list.forEach((x,i)=>mesh.setMatrixAt(i,groundMatrix(x)));mesh.castShadow=true;mesh.receiveShadow=true;
    mesh.layers.enable(lakeLayer);
    scene.add(mesh);
  }
}
