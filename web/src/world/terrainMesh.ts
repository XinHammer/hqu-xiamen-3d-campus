import * as THREE from 'three';
import {getTerrainHeight, getTerrainNormal} from './terrainElevation.ts';

type XZ=[number,number];
type Edge={a:XZ,b:XZ,ring:number};
const at=(e:Edge,z:number)=>e.a[0]+(z-e.a[1])*(e.b[0]-e.a[0])/(e.b[1]-e.a[1]);

// Sweep between event rows. The active edges bound trapezoids; intermediate
// knots on each row are shared by both strips. Negative rings cut real holes,
// including the stream where its end meets another basin.
export function gradedPolygon(rings:XZ[][], step:number, scale=1) {
  const edges:Edge[]=[], events=new Set<number>();
  for(const [ring,pts] of rings.entries())pts.forEach((a,i)=>{
    const b=pts[(i+1)%pts.length];
    events.add(a[1]);
    if(a[1]!==b[1])edges.push(a[1]<b[1]?{a,b,ring}:{a:b,b:a,ring});
  });
  const low=Math.min(...events),high=Math.max(...events);
  for(let z=Math.ceil(low/step)*step;z<high;z+=step)events.add(z);
  const rows=[...events].sort((a,b)=>a-b);
  const pos:number[]=[],uv:number[]=[],idx:number[]=[],normals:number[]=[];
  const normal=new THREE.Vector3();
  let previous=new Map<number,number>();
  function line(lo:number,hi:number,z:number,cache:Map<number,number>) {
    if(lo>hi){const tmp=lo;lo=hi;hi=tmp;}
    const indexes:number[]=[];
    function point(x:number) {
      const key=Math.round(x*1e6);
      let i=cache.get(key);
      if(i===undefined) {
        i=pos.length/3;
        cache.set(key,i);
        pos.push(x,getTerrainHeight(x,z),z);
        getTerrainNormal(x,z,normal);
        normals.push(normal.x,normal.y,normal.z);
        uv.push(x/scale,z/scale);
      }
      if(indexes.at(-1)!==i)indexes.push(i);
    }
    point(lo);
    for(let x=(Math.floor(lo/step)+1)*step;x<hi;x+=step)point(x);
    point(hi);
    return indexes;
  }
  for(let r=1;r<rows.length;r++){
    const z=rows[r-1],w=rows[r],mid=(z+w)*.5;
    const next=new Map<number,number>();
    const cuts=edges.filter(e=>e.a[1]<=mid && e.b[1]>mid).sort((a,b)=>at(a,mid)-at(b,mid));
    const active=new Set<number>();
    for(let k=0;k<cuts.length-1;k++){
      const l=cuts[k],h=cuts[k+1];
      if(active.has(l.ring))active.delete(l.ring);else active.add(l.ring);
      if(!active.has(0)||active.size>1)continue;
      const a=line(at(l,z),at(h,z),z,previous),b=line(at(l,w),at(h,w),w,next);
      let i=0,j=0;
      while(i+1<a.length||j+1<b.length) {
        if(j+1===b.length || (i+1<a.length && pos[a[i+1]*3]<pos[b[j+1]*3]))
          idx.push(a[i],b[j],a[++i]);
        else idx.push(a[i],b[j],b[++j]);
      }
    }
    previous=next;
  }
  const geo=new THREE.BufferGeometry();
  geo.setIndex(idx);
  geo.setAttribute('position',new THREE.Float32BufferAttribute(pos,3));
  geo.setAttribute('normal',new THREE.Float32BufferAttribute(normals,3));
  geo.setAttribute('uv',new THREE.Float32BufferAttribute(uv,2));
  return geo;
}

export function drape(g:THREE.BufferGeometry) {
  const p=g.getAttribute('position');
  for(let i=0;i<p.count;i++)p.setY(i,p.getY(i)+getTerrainHeight(p.getX(i),p.getZ(i)));
  p.needsUpdate=true;
  g.computeVertexNormals();
  g.computeBoundingSphere();
}

export function resample(points:XZ[],step=3) {
  if(points.length<2)return points.slice();
  const dense:XZ[]=[points[0]];
  for(let i=1;i<points.length;i++) {
    const [x,z]=points[i-1], dx=points[i][0]-x,dz=points[i][1]-z;
    const n=Math.ceil(Math.hypot(dx,dz)/step);
    for(let j=1;j<=n;j++)dense.push([x+dx*j/n,z+dz*j/n]);
  }
  return dense;
}

// Project horizontal local axes onto the tangent plane while retaining vertical
// posts. Affine shear keeps the rail ends coincident at shared stations.
export function groundMatrix(m:THREE.Matrix4) {
  const e=m.elements,x=e[12],z=e[14],n=getTerrainNormal(x,z);
  for(const j of [0,4,8])e[j+1]-=(e[j]*n.x+e[j+2]*n.z)/n.y;
  e[13]+=getTerrainHeight(x,z);
  return m;
}
