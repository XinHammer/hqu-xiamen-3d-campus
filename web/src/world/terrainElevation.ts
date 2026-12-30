import { Vector3 } from 'three';
import { rows } from './terrainGrid.ts';
import type { BridgeFeature } from '../types';

// Uniform cubic B-spline, compact support [-2,2]. Coefficients in lake-relative mm.
// Zero padding extends the surface continuously onto the distant horizon.
const stride = 606;
const mm = new Uint16Array(532 * stride);
for (const [z,x,s] of rows) {
  const bytes=atob(s);
  let k=(z+990)/3*stride+(x+810)/3;
  for(let i=0;i<bytes.length;i+=2) mm[k++]=bytes.charCodeAt(i) | bytes.charCodeAt(i+1)<<8;
}
let enabled=true;
let decks: BridgeFeature[]=[];
export function isTerrainEnabled(): boolean {
  return enabled;
}
export function configureTerrain(active:boolean,bridges:BridgeFeature[]) {
  // Isolated material turntables and pre-V4 comparisons use the original datum.
  enabled=active;
  decks=active?bridges:[];
}
function cubic(k:number,a:number,b:number,c:number,d:number) {
  return mm[k]*a+mm[k+1]*b+mm[k+2]*c+mm[k+3]*d;
}
export function getTerrainHeight(x:number,z:number):number {
  if(!enabled || x<=-807 || x>=999 || z<=-987 || z>=597)return 0;
  const u=(x+810)/3, v=(z+990)/3, i=Math.floor(u), j=Math.floor(v);
  const t=u-i, s=v-j, k=(j-1)*stride+i-1;
  const a=(1-t)**3, b=4-6*t*t+3*t*t*t, c=1+3*t+3*t*t-3*t*t*t, d=t*t*t;
  return (cubic(k,a,b,c,d)*(1-s)**3+cubic(k+stride,a,b,c,d)*(4-6*s*s+3*s*s*s)
    +cubic(k+2*stride,a,b,c,d)*(1+3*s+3*s*s-3*s*s*s)+cubic(k+3*stride,a,b,c,d)*s*s*s)/36000;
}
export function getTerrainNormal(x:number,z:number,out=new Vector3()) {
  return out.set(getTerrainHeight(x-.25,z)-getTerrainHeight(x+.25,z),.5,
                 getTerrainHeight(x,z-.25)-getTerrainHeight(x,z+.25)).normalize();
}
/** Interleaved x,z pairs. Pass an output buffer to avoid allocating per frame. */
export function getTerrainHeightBatch(xz:ArrayLike<number>,out=new Float32Array(xz.length/2)) {
  if(xz.length%2 || out.length<xz.length/2)throw new RangeError('Expected complete XZ pairs and one output per pair');
  for(let i=0;i<xz.length;i+=2)out[i/2]=getTerrainHeight(xz[i],xz[i+1]);
  return out;
}
// Shared with siteWorks and equivalent to campusBuilder's raised cosine.
// Both ends meet the approach with zero additional pitch.
export function archRise(b: BridgeFeature, t: number) {
  return t <= 0 || t >= 1 ? 0 : b.archH * Math.sin(t*Math.PI)**2;
}
export function bridgeWidth(b: BridgeFeature) {
  return b.id === 'bridge_412581716' ? 8.42 : b.width;
}
export function bridgeLane(b: BridgeFeature) {
  return b.id === 'bridge_412581716' ? 5.4 : b.width < 4 ? b.width-.55 : b.width-1.9;
}

// The library's archived deck has a 165 mm datum and 61 mm side bands.
// Ease the last 3 m of pavement into it without changing its 420 mm crown.
export function libraryApron(distance: number, side: boolean) {
  const t = Math.max(0,Math.min(1,1-distance/3));
  return (.102+(side ? .061 : 0))*t*t*(3-2*t);
}

export function walkingHeight(x:number,z:number) {
  let deck=0;
  for(const b of decks) {
    const dx=b.p1[0]-b.p0[0], dz=b.p1[1]-b.p0[1], l2=dx*dx+dz*dz;
    if(l2<1e-6)continue;
    const u=x-b.p0[0], v=z-b.p0[1];
    const t=(u*dx+v*dz)/l2;
    const offset = Math.hypot(u-t*dx,v-t*dz);
    if (b.id==='bridge_290127045' && offset<=b.width/2) {
      const distance=Math.max(0,-t,t-1)*Math.sqrt(l2);
      deck=Math.max(deck,archRise(b,t)+libraryApron(distance,offset>b.width/2-.81));
    } else if(t>=0 && t<=1 && offset <= bridgeWidth(b)/2) {
      const apron = b.id==='bridge_412581716' ? 4.2 : 0;
      const sidewalk = offset>bridgeLane(b)/2 &&
        Math.min(t,1-t)*Math.sqrt(l2)>=apron;
      deck=Math.max(deck,archRise(b,t)+(sidewalk ? .065 : 0));
    }
  }
  return getTerrainHeight(x,z)+(enabled?.063:0)+deck;
}
