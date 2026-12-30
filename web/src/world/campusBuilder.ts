import {getTerrainHeight} from './terrainElevation';
import {drape, gradedPolygon, groundMatrix, resample} from './terrainMesh';
import * as THREE from 'three';
import { lakeLayer, waterLevel as WATER_Y } from './lakeReflection';
import { Reflector } from 'three/examples/jsm/objects/Reflector.js';
import type { CampusData, ColliderBox, RoadFeature } from '../types';
import type { CampusMaterials } from './materials';
import { surfaceDetail } from './surfaceDetail';
import { applyWorldTerrainBreakup } from './materials';
import { survey, buildSite, renewedBridge, dockCut, shoreStation, trimSpoke } from './siteWorks';

export interface BuiltCampusResult {
  colliders: ColliderBox[];
  waterPolys: [number, number][][];
  buildingPolys: [number, number][][];
  nightAccentPositions: [number, number, number][];
  jimeiPathA: THREE.Vector3[];
  jimeiPathB: THREE.Vector3[];
  fountainJets: THREE.Points[];
  southGateReflectors: THREE.Object3D[];
}

// ============================================================================
// V7.3 Strict Monotonic Elevation Constants (Zero Coplanar Z-Fighting!)
// ============================================================================
const LAKEBED_Y = -1.85;
const EMBANKMENT_TOP_Y = 0.02;
const COPING_BOT_Y = -0.02;
const COPING_TOP_Y = 0.14;

// ============================================================================
// Geometry & Topology Helpers (Polygon Cleaning, Smoothing, Winding, Splicing)
// ============================================================================
function signedAreaXZ(poly: [number, number][]): number {
  let a = 0;
  const n = poly.length;
  for (let i = 0; i < n; i++) {
    const j = (i + 1) % n;
    a += poly[i][0] * poly[j][1] - poly[j][0] * poly[i][1];
  }
  return a * 0.5;
}

function cleanPolygonRing(raw: [number, number][], minDist = 0.3): [number, number][] {
  const pts: [number, number][] = [];
  for (const p of raw) {
    if (pts.length === 0 || Math.hypot(p[0] - pts[pts.length - 1][0], p[1] - pts[pts.length - 1][1]) >= minDist) {
      pts.push([p[0], p[1]]);
    }
  }
  while (
    pts.length > 2 &&
    Math.hypot(pts[0][0] - pts[pts.length - 1][0], pts[0][1] - pts[pts.length - 1][1]) < minDist
  ) {
    pts.pop();
  }
  return pts;
}

function ensureAreaSignXZ(poly: [number, number][], positive: boolean): [number, number][] {
  const area = signedAreaXZ(poly);
  if ((positive && area < 0) || (!positive && area > 0)) {
    return poly.slice().reverse();
  }
  return poly.slice();
}

function segmentsIntersect2D(
  a: [number, number],
  b: [number, number],
  c: [number, number],
  d: [number, number],
): boolean {
  const ccw = (p: [number, number], q: [number, number], r: [number, number]) =>
    (r[1] - p[1]) * (q[0] - p[0]) > (q[1] - p[1]) * (r[0] - p[0]);
  return ccw(a, c, d) !== ccw(b, c, d) && ccw(a, b, c) !== ccw(a, b, d);
}

function hasSelfIntersection(poly: [number, number][]): boolean {
  const n = poly.length;
  for (let i = 0; i < n; i++) {
    const a = poly[i];
    const b = poly[(i + 1) % n];
    for (let j = i + 2; j < n; j++) {
      if (i === 0 && j === n - 1) continue;
      const c = poly[j];
      const d = poly[(j + 1) % n];
      if (segmentsIntersect2D(a, b, c, d)) return true;
    }
  }
  return false;
}

/**
 * Controlled corner rounding for water shorelines: softens jagged polygonal kinks
 * into smooth natural lake/canal bends while keeping long straight embankments crisp
 * and strictly guaranteeing 0 self-intersections for Earcut hole triangulation!
 */
function smoothWaterPolygon(raw: [number, number][]): [number, number][] {
  const cleaned = ensureAreaSignXZ(cleanPolygonRing(raw, 0.35), true);
  if (cleaned.length < 4) return cleaned;

  const trySmooth = (src: [number, number][], maxCutFrac: number, maxCutM: number, passes: number) => {
    let cur = src;
    for (let pass = 0; pass < passes; pass++) {
      const n = cur.length;
      const next: [number, number][] = [];
      for (let i = 0; i < n; i++) {
        const prev = cur[(i - 1 + n) % n];
        const pt = cur[i];
        const nxt = cur[(i + 1) % n];
        const ax = pt[0] - prev[0];
        const az = pt[1] - prev[1];
        const bx = nxt[0] - pt[0];
        const bz = nxt[1] - pt[1];
        const la = Math.hypot(ax, az);
        const lb = Math.hypot(bx, bz);
        if (la < 0.8 || lb < 0.8) {
          next.push(pt);
          continue;
        }
        const cosA = Math.max(-1, Math.min(1, (ax * bx + az * bz) / (la * lb)));
        const turnDeg = (Math.acos(cosA) * 180) / Math.PI;
        if (turnDeg < 11) {
          next.push(pt);
          continue;
        }
        const d = Math.min(la * maxCutFrac, lb * maxCutFrac, maxCutM);
        if (d < 0.35) {
          next.push(pt);
          continue;
        }
        const pIn: [number, number] = [pt[0] - (ax / la) * d, pt[1] - (az / la) * d];
        const pOut: [number, number] = [pt[0] + (bx / lb) * d, pt[1] + (bz / lb) * d];
        // Quadratic Bezier corner arc (3 crisp samples)
        next.push(pIn);
        next.push([
          0.25 * pIn[0] + 0.5 * pt[0] + 0.25 * pOut[0],
          0.25 * pIn[1] + 0.5 * pt[1] + 0.25 * pOut[1],
        ]);
        next.push(pOut);
      }
      cur = cleanPolygonRing(next, 0.35);
    }
    return ensureAreaSignXZ(cur, true);
  };

  const cand1 = trySmooth(cleaned, 0.24, 2.8, 2);
  if (!hasSelfIntersection(cand1)) return cand1;
  const cand2 = trySmooth(cleaned, 0.16, 1.5, 1);
  if (!hasSelfIntersection(cand2)) return cand2;
  return cleaned;
}

function pointInPolyXZ(x: number, z: number, poly: [number, number][]): boolean {
  let inside = false;
  for (let i = 0, j = poly.length - 1; i < poly.length; j = i++) {
    const xi = poly[i][0];
    const zi = poly[i][1];
    const xj = poly[j][0];
    const zj = poly[j][1];
    const intersect = zi > z !== zj > z && x < ((xj - xi) * (z - zi)) / (zj - zi + 1e-10) + xi;
    if (intersect) inside = !inside;
  }
  return inside;
}

function pointToSegDistXZ(px: number, pz: number, x0: number, z0: number, x1: number, z1: number): number {
  const dx = x1 - x0;
  const dz = z1 - z0;
  const l2 = dx * dx + dz * dz;
  const t = l2 > 1e-9 ? Math.max(0, Math.min(1, ((px - x0) * dx + (pz - z0) * dz) / l2)) : 0;
  return Math.hypot(px - (x0 + t * dx), pz - (z0 + t * dz));
}

function pointToPolyEdgeDistXZ(px: number, pz: number, poly: [number, number][]): number {
  let best = Infinity;
  const n = poly.length;
  for (let i = 0; i < n; i++) {
    const a = poly[i];
    const b = poly[(i + 1) % n];
    const d = pointToSegDistXZ(px, pz, a[0], a[1], b[0], b[1]);
    if (d < best) best = d;
  }
  return best;
}

/**
 * Computes offset polyline vertices at signed perpendicular distance `offset` (+left / -right)
 * using clamped miter joins so canal & road edges maintain exact true width without pinching.
 */
function offsetPolylineXZ(pts: [number, number][], offset: number): [number, number][] {
  const out: [number, number][] = [];
  for (let i = 0; i < pts.length; i++) {
    const cur = pts[i];
    let px: number;
    let pz: number;
    if (i === 0) {
      const dx = pts[1][0] - cur[0];
      const dz = pts[1][1] - cur[1];
      const len = Math.hypot(dx, dz) || 1;
      px = -dz / len;
      pz = dx / len;
    } else if (i === pts.length - 1) {
      const dx = cur[0] - pts[i - 1][0];
      const dz = cur[1] - pts[i - 1][1];
      const len = Math.hypot(dx, dz) || 1;
      px = -dz / len;
      pz = dx / len;
    } else {
      const ax = cur[0] - pts[i - 1][0];
      const az = cur[1] - pts[i - 1][1];
      const la = Math.hypot(ax, az) || 1;
      const n0x = -az / la;
      const n0z = ax / la;
      const bx = pts[i + 1][0] - cur[0];
      const bz = pts[i + 1][1] - cur[1];
      const lb = Math.hypot(bx, bz) || 1;
      const n1x = -bz / lb;
      const n1z = bx / lb;
      let mx = n0x + n1x;
      let mz = n0z + n1z;
      const ml = Math.hypot(mx, mz);
      if (ml < 1e-4) {
        px = n0x;
        pz = n0z;
      } else {
        mx /= ml;
        mz /= ml;
        const dot = Math.max(0.62, mx * n0x + mz * n0z);
        const miter = Math.min(1.42, 1.0 / dot);
        px = mx * miter;
        pz = mz * miter;
      }
    }
    out.push([cur[0] + px * offset, cur[1] + pz * offset]);
  }
  return out;
}

/**
 * Splices the northern campus branch stream (`way_391525134`) cleanly with the adjacent
 * campus pond (`way_391525219`) into ONE single continuous, self-intersection-free sunken canal+pond polygon!
 */
function buildUnifiedStreamAndPondPolygon(
  pondOuter: [number, number][],
  streamPts: [number, number][],
  halfWidth = 2.4,
): [number, number][] | null {
  const pond = cleanPolygonRing(pondOuter, 0.25);
  if (pond.length < 4 || streamPts.length < 4) return null;
  // Find stream vertices matching pond NE/SW inlets (pt[1] & pt[2])
  const pNE = streamPts[1];
  const pSW = streamPts[2];
  let idxNE = -1;
  let idxSW = -1;
  for (let i = 0; i < pond.length; i++) {
    if (Math.hypot(pond[i][0] - pNE[0], pond[i][1] - pNE[1]) < 1.5) idxNE = i;
    if (Math.hypot(pond[i][0] - pSW[0], pond[i][1] - pSW[1]) < 1.5) idxSW = i;
  }
  if (idxNE < 0 || idxSW < 0) return null;

  // Walk pond curved SE shore from idxNE to idxSW (the arc NOT using the direct closing edge)
  const pondArc: [number, number][] = [];
  const step = (idxNE + 1) % pond.length === idxSW ? -1 : 1;
  let cur = idxNE;
  for (let guard = 0; guard < pond.length; guard++) {
    pondArc.push(pond[cur]);
    if (cur === idxSW) break;
    cur = (cur + step + pond.length) % pond.length;
  }

  // Compute SE (+left when walking NE->SW: dx<0, dz>0 => left=(-dz,dx)=(-,-)=NW, right=(+dz,-dx)=(+,+)=SE!)
  // Let's verify: dx = 149-181 = -32, dz = -121-(-152) = +31.
  // (-dz, dx) = (-31, -32) -> points NW (away from pond SE center ~[185,-118])!
  // (+dz, -dx) = (+31, +32) -> points SE (toward pond)!
  const leftNW = offsetPolylineXZ(streamPts, halfWidth);
  const rightSE = offsetPolylineXZ(streamPts, -halfWidth);

  const unified: [number, number][] = [
    // NE reach SE bank: from [292,-257] down to pond NE inlet
    rightSE[0],
    // Curved pond SE shoreline (skip exact duplicate endpoints if rightSE[1] is close)
    ...pondArc.slice(1, pondArc.length - 1),
    // SW reach SE bank: from pond SW outlet down to [62,-56]
    ...rightSE.slice(2),
    // Wrap around SW end and return along entire continuous NW bank back to [292,-257]
    ...leftNW.slice().reverse(),
  ];

  const smoothed = smoothWaterPolygon(unified);
  if (hasSelfIntersection(smoothed)) {
    const cleaned = ensureAreaSignXZ(cleanPolygonRing(unified, 0.35), true);
    return hasSelfIntersection(cleaned) ? null : cleaned;
  }
  return smoothed;
}

function makeShape(outer: [number, number][], holes?: [number, number][][]): THREE.Shape | null {
  const cleanOuter = cleanPolygonRing(outer, 0.25);
  if (cleanOuter.length < 3) return null;
  // In Shape 2D space (x, -z), CCW has NEGATIVE signed area in (x, z)!
  const outerShapePts = ensureAreaSignXZ(cleanOuter, false);
  const shape = new THREE.Shape();
  shape.moveTo(outerShapePts[0][0], -outerShapePts[0][1]);
  for (let i = 1; i < outerShapePts.length; i++) {
    shape.lineTo(outerShapePts[i][0], -outerShapePts[i][1]);
  }
  shape.closePath();

  if (holes) {
    for (const hole of holes) {
      const cleanHole = cleanPolygonRing(hole, 0.25);
      if (cleanHole.length < 3) continue;
      // Holes must be CW in Shape 2D space => POSITIVE signed area in (x, z)!
      const holePts = ensureAreaSignXZ(cleanHole, true);
      const p = new THREE.Path();
      p.moveTo(holePts[0][0], -holePts[0][1]);
      for (let i = 1; i < holePts.length; i++) {
        p.lineTo(holePts[i][0], -holePts[i][1]);
      }
      p.closePath();
      shape.holes.push(p);
    }
  }
  return shape;
}

function createFlatPolygonMesh(
  outer: [number, number][],
  holes: [number, number][][] | undefined,
  y: number,
  mat: THREE.Material,
  uvScale = 10,
): THREE.Mesh | null {
  if(outer.length<3)return null;
  const spacing=uvScale===7 ? 12 : y===0 ? 6 : 3;
  const geo=gradedPolygon([outer,...(holes||[])],spacing,uvScale);
  const mesh = new THREE.Mesh(geo, mat);
  mesh.position.y = y;
  mesh.receiveShadow = true;
  return mesh;
}

// Rasterize distance only in a narrow band around the survey lines. Interpolating
// bank distances over Earcut's long thin triangles produces false shoals.
function shorelineTexture(rings:[number,number][][]) {
  const n=2048, density=n/1280, range=6;
  const pixels=new Uint8Array(n*n).fill(255);
  for (const ring of rings) ring.forEach(([ax,az],i)=>{
    const [bx,bz]=ring[(i+1)%ring.length];
    const left=Math.max(0,Math.floor((Math.min(ax,bx)+640-range)*density));
    const right=Math.min(n,(Math.max(ax,bx)+640+range)*density);
    const top=Math.max(0,Math.floor((Math.min(az,bz)+640-range)*density));
    const bottom=Math.min(n,(Math.max(az,bz)+640+range)*density);
    for(let y=top;y<bottom;y++)for(let x=left;x<right;x++){
      const d=pointToSegDistXZ((x+.5)/density-640,(y+.5)/density-640,ax,az,bx,bz);
      pixels[y*n+x]=Math.min(pixels[y*n+x],d*255/range);
    }
  });
  const tex=new THREE.DataTexture(pixels,n,n,THREE.RedFormat);
  tex.minFilter=tex.magFilter=THREE.LinearFilter;
  tex.needsUpdate=true;
  return tex;
}

function createSunkenWaterMesh(poly:[number,number][], y:number, mat:THREE.Material) {
  if(poly.length<3)return null;
  const geo=gradedPolygon([poly],3);
  const mesh = new THREE.Mesh(geo, mat);
  mesh.position.y = y;
  mesh.userData.skipGtao = true;
  mesh.receiveShadow = true;
  mesh.userData.lakeSurface = y === WATER_Y &&
    !poly.some(([x,z])=>getTerrainHeight(x,z)>.001);
  return mesh;
}

/**
 * Builds true 3D Granite Ashlar Masonry Embankment Walls (from y=-1.85m up to y=+0.02m)
 * + 3D Overhanging Granite Coping Stone Slabs (y=-0.02m to +0.14m, clipped cleanly at bridges & dock)
 * merged into just 2 draw calls across the entire campus water network!
 */
function buildWaterEmbankments3D(
  scene: THREE.Scene,
  waterRings: [number, number][][],
  mats: CampusMaterials,
  isNearBridgeOrDock: (x: number, z: number) => boolean,
) {
  const wallPos: number[] = [];
  const wallUvs: number[] = [];
  const wallIdx: number[] = [];

  const copePos: number[] = [];
  const copeUvs: number[] = [];
  const copeIdx: number[] = [];

  const pushQuad = (
    posArr: number[],
    uvArr: number[],
    idxArr: number[],
    p0: [number, number, number],
    p1: [number, number, number],
    p2: [number, number, number],
    p3: [number, number, number],
    u0: number,
    u1: number,
    v0: number,
    v1: number,
  ) => {
    const b = posArr.length / 3;
    posArr.push(
      p0[0], p0[1], p0[2],
      p1[0], p1[1], p1[2],
      p2[0], p2[1], p2[2],
      p3[0], p3[1], p3[2],
    );
    uvArr.push(u0, v0, u1, v0, u1, v1, u0, v1);
    idxArr.push(b, b + 1, b + 2, b, b + 2, b + 3);
  };

  for (const rawRing of waterRings) {
    // Orient ring to POSITIVE area in (x,z) so inward normal (pointing INTO water) is (-tz, tx)!
    const ring = ensureAreaSignXZ(cleanPolygonRing(rawRing, 0.3), true);
    if (ring.length < 3) continue;
    const n = ring.length;

    // Precompute smooth mitered inward normals per ring vertex
    const inNormals: [number, number][] = [];
    for (let i = 0; i < n; i++) {
      const prev = ring[(i - 1 + n) % n];
      const cur = ring[i];
      const nxt = ring[(i + 1) % n];
      const ax = cur[0] - prev[0];
      const az = cur[1] - prev[1];
      const la = Math.hypot(ax, az) || 1;
      const n0x = -az / la;
      const n0z = ax / la;
      const bx = nxt[0] - cur[0];
      const bz = nxt[1] - cur[1];
      const lb = Math.hypot(bx, bz) || 1;
      const n1x = -bz / lb;
      const n1z = bx / lb;
      let mx = n0x + n1x;
      let mz = n0z + n1z;
      const ml = Math.hypot(mx, mz);
      if (ml < 1e-4) {
        inNormals.push([n0x, n0z]);
      } else {
        mx /= ml;
        mz /= ml;
        const dot = Math.max(0.58, mx * n0x + mz * n0z);
        const miter = Math.min(1.45, 1.0 / dot);
        inNormals.push([mx * miter, mz * miter]);
      }
    }

    let distAcc = 0;
    for (let i = 0; i < n; i++) {
      const p0 = ring[i];
      const p1 = ring[(i + 1) % n];
      const n0 = inNormals[i];
      const n1 = inNormals[(i + 1) % n];
      const segLen = Math.hypot(p1[0] - p0[0], p1[1] - p0[1]);
      if (segLen < 0.05) continue;

      // Split the wall and coping at the same stations along each straight reach.
      const cuts=[0,1];
      const station=(x:number,z:number)=> (x+253.35)*0.875025+(z-127.36)*0.484078;
      const splitAt=(a:number,b:number,targets:number[])=>{
        for (const s of targets) {
          const t=(s-a)/(b-a);
          if(t>0 && t<1) cuts.push(t);
        }
      };
      if (p0[0]<-190 && p1[0]<-190 && p0[1]>80 && p1[1]>80)
        splitAt(station(...p0),station(...p1),[-14.25,14.25]);
      const s0=shoreStation(...p0),s1=shoreStation(...p1);
      if (s0>=0 && s1>=0) splitAt(s0,s1,[8,94]);
      const count=Math.ceil(segLen/2.1);
      for(let i=1;i<count;i++)cuts.push(i/count);
      cuts.sort((a,b)=>a-b);
      for (let k=0;k<cuts.length-1;k++) {
        const tA=cuts[k],tB=cuts[k+1];
        const ax=p0[0]+(p1[0]-p0[0])*tA,az=p0[1]+(p1[1]-p0[1])*tA;
        const bx=p0[0]+(p1[0]-p0[0])*tB,bz=p0[1]+(p1[1]-p0[1])*tB;
        const mx=(ax+bx)/2,mz=(az+bz)/2;
        const s=shoreStation(mx,mz);
        if (s>8 && s<94) continue;
        const underDock = dockCut(mx, mz);
        const wallTopY = underDock ? -0.01 : EMBANKMENT_TOP_Y;
        pushQuad(wallPos,wallUvs,wallIdx,
          [ax,LAKEBED_Y,az],[bx,LAKEBED_Y,bz],[bx,wallTopY,bz],[ax,wallTopY,az],
          (distAcc+segLen*tA)/4.2,(distAcc+segLen*tB)/4.2,0,1);
        if (underDock || isNearBridgeOrDock(mx,mz)) continue;

        const nax = n0[0] + (n1[0] - n0[0]) * tA;
        const naz = n0[1] + (n1[1] - n0[1]) * tA;
        const nbx = n0[0] + (n1[0] - n0[0]) * tB;
        const nbz = n0[1] + (n1[1] - n0[1]) * tB;

        // Coping overhangs +0.07m over water wall and extends -0.49m onto land (total width 0.56m)
        const dIn = 0.07;
        const dOut = -0.49;
        const i0x = ax + nax * dIn;
        const i0z = az + naz * dIn;
        const i1x = bx + nbx * dIn;
        const i1z = bz + nbz * dIn;
        const o0x = ax + nax * dOut;
        const o0z = az + naz * dOut;
        const o1x = bx + nbx * dOut;
        const o1z = bz + nbz * dOut;

        const vA = (distAcc + segLen * tA) / 4.0;
        const vB = (distAcc + segLen * tB) / 4.0;

        // Top face (+Y normal): (o0, i0, i1, o1) => (i0-o0) is inward (-dz,dx); (o1-o0) is tangent (dx,dz).
        // (i0-o0) x (o1-o0) = (-dz,0,dx) x (dx,0,dz) = (0, dx^2+dz^2, 0) = +Y!
        pushQuad(
          copePos, copeUvs, copeIdx,
          [o0x, COPING_TOP_Y, o0z],
          [i0x, COPING_TOP_Y, i0z],
          [i1x, COPING_TOP_Y, i1z],
          [o1x, COPING_TOP_Y, o1z],
          0, 1, vA, vB,
        );
        // Water-facing vertical inner face (inward normal)
        pushQuad(
          copePos, copeUvs, copeIdx,
          [i0x, COPING_BOT_Y, i0z],
          [i1x, COPING_BOT_Y, i1z],
          [i1x, COPING_TOP_Y, i1z],
          [i0x, COPING_TOP_Y, i0z],
          0, 1, vA, vB,
        );
        // Land-facing vertical outer face (outward normal)
        pushQuad(
          copePos, copeUvs, copeIdx,
          [o1x, COPING_BOT_Y, o1z],
          [o0x, COPING_BOT_Y, o0z],
          [o0x, COPING_TOP_Y, o0z],
          [o1x, COPING_TOP_Y, o1z],
          0, 1, vA, vB,
        );
      }
      distAcc += segLen;
    }
  }

  if (wallPos.length > 0) {
    const geo = new THREE.BufferGeometry();
    geo.setAttribute('position', new THREE.Float32BufferAttribute(wallPos, 3));
    geo.setAttribute('uv', new THREE.Float32BufferAttribute(wallUvs, 2));
    geo.setIndex(wallIdx);
    drape(geo);
    const mesh = new THREE.Mesh(geo, mats.embankmentWall);
    mesh.layers.enable(lakeLayer);
    mesh.receiveShadow = true;
    mesh.castShadow = false;
    scene.add(mesh);
  }

  if (copePos.length > 0) {
    const geo = new THREE.BufferGeometry();
    geo.setAttribute('position', new THREE.Float32BufferAttribute(copePos, 3));
    geo.setAttribute('uv', new THREE.Float32BufferAttribute(copeUvs, 2));
    geo.setIndex(copeIdx);
    drape(geo);
    const mesh = new THREE.Mesh(geo, mats.embankmentCoping);
    mesh.layers.enable(lakeLayer);
    mesh.castShadow = true;
    mesh.receiveShadow = true;
    scene.add(mesh);
  }
}

// ============================================================================
// Road Geometry, Curve Smoothing, Per-Side Clipping & 3D Curbstones
// ============================================================================
function createRoadRibbon(
  points: [number, number][],
  width: number,
  y: number,
  mat: THREE.Material,
  vScale?: number,
): THREE.Mesh | null {
  if (points.length < 2) return null;
  const hw = width * 0.5;
  const positions: number[] = [];
  const uvs: number[] = [];
  const indices: number[] = [];
  let distAcc = 0;
  const tileLen = vScale ?? Math.max(width * 1.45, 7.5);

  for (let i = 0; i < points.length; i++) {
    const cur = points[i];
    let px: number;
    let pz: number;
    if (i === 0) {
      const dx = points[1][0] - cur[0];
      const dz = points[1][1] - cur[1];
      const len = Math.hypot(dx, dz) || 1;
      px = -dz / len;
      pz = dx / len;
    } else if (i === points.length - 1) {
      const dx = cur[0] - points[i - 1][0];
      const dz = cur[1] - points[i - 1][1];
      const len = Math.hypot(dx, dz) || 1;
      px = -dz / len;
      pz = dx / len;
    } else {
      const ax = cur[0] - points[i - 1][0];
      const az = cur[1] - points[i - 1][1];
      const la = Math.hypot(ax, az) || 1;
      const n0x = -az / la;
      const n0z = ax / la;

      const bx = points[i + 1][0] - cur[0];
      const bz = points[i + 1][1] - cur[1];
      const lb = Math.hypot(bx, bz) || 1;
      const n1x = -bz / lb;
      const n1z = bx / lb;

      let mx = n0x + n1x;
      let mz = n0z + n1z;
      const ml = Math.hypot(mx, mz);
      if (ml < 1e-4) {
        px = n0x;
        pz = n0z;
      } else {
        mx /= ml;
        mz /= ml;
        const dot = Math.max(0.64, mx * n0x + mz * n0z);
        const miterScale = Math.min(1.42, 1.0 / dot);
        px = mx * miterScale;
        pz = mz * miterScale;
      }
    }

    if (i > 0) {
      distAcc += Math.hypot(cur[0] - points[i - 1][0], cur[1] - points[i - 1][1]);
    }
    // Match the curb stations and sample across the crown as well as along it.
    const segments=Math.ceil(width/1.6);
    for(let j=0;j<=segments;j++){
      const v=j/segments,w=hw-width*v;
      positions.push(cur[0]+px*w,y,cur[1]+pz*w);
      uvs.push(v,distAcc/tileLen);
      if(i>0 && j>0){
        const d=positions.length/3-1,b=d-segments-1;
        indices.push(b-1,d-1,b,b,d-1,d);
      }
    }
  }
  const geo = new THREE.BufferGeometry();
  geo.setAttribute('position', new THREE.Float32BufferAttribute(positions, 3));
  geo.setAttribute('uv', new THREE.Float32BufferAttribute(uvs, 2));
  geo.setAttribute('roadWidth',new THREE.BufferAttribute(new Float32Array(positions.length/3).fill(width),1));
  geo.setIndex(indices);
  drape(geo);
  const mesh = new THREE.Mesh(geo, mat);
  mesh.receiveShadow = true;
  return mesh;
}

/**
 * Smooths interior polyline bends with controlled circular-arc corner fillets
 * while keeping all pinned endpoints, junctions, and bridgeheads 100% locked in place!
 */
function smoothRoadPolyline(
  raw: [number, number][],
  roadWidth: number,
  isPinned: (x: number, z: number) => boolean,
): [number, number][] {
  // Deduplicate tiny steps
  const pts: [number, number][] = [];
  for (const p of raw) {
    if (pts.length === 0 || Math.hypot(p[0] - pts[pts.length - 1][0], p[1] - pts[pts.length - 1][1]) > 0.12) {
      pts.push([p[0], p[1]]);
    }
  }
  if (pts.length < 3) return pts;

  const isClosed =
    pts.length >= 4 && Math.hypot(pts[0][0] - pts[pts.length - 1][0], pts[0][1] - pts[pts.length - 1][1]) < 0.6;
  const out: [number, number][] = [];
  if (!isClosed) out.push(pts[0]);

  const startIdx = isClosed ? 0 : 1;
  const endIdx = isClosed ? pts.length - 1 : pts.length - 1;
  const ringLen = pts.length - 1;

  for (let i = startIdx; i < endIdx; i++) {
    const prev = isClosed ? pts[(i - 1 + ringLen) % ringLen] : pts[i - 1];
    const pt = pts[i];
    const nxt = isClosed ? pts[(i + 1) % ringLen] : pts[i + 1];

    if (!isClosed && isPinned(pt[0], pt[1])) {
      out.push(pt);
      continue;
    }

    const ax = pt[0] - prev[0];
    const az = pt[1] - prev[1];
    const bx = nxt[0] - pt[0];
    const bz = nxt[1] - pt[1];
    const la = Math.hypot(ax, az);
    const lb = Math.hypot(bx, bz);
    if (la < 0.8 || lb < 0.8) {
      out.push(pt);
      continue;
    }

    const cosA = Math.max(-1, Math.min(1, (ax * bx + az * bz) / (la * lb)));
    const turnDeg = (Math.acos(cosA) * 180) / Math.PI;
    if (turnDeg < 7) {
      out.push(pt);
      continue;
    }

    const maxSetback = Math.min(la * 0.36, lb * 0.36, Math.max(roadWidth * 1.1, 4.5));
    if (maxSetback < 0.45) {
      out.push(pt);
      continue;
    }

    const pIn: [number, number] = [pt[0] - (ax / la) * maxSetback, pt[1] - (az / la) * maxSetback];
    const pOut: [number, number] = [pt[0] + (bx / lb) * maxSetback, pt[1] + (bz / lb) * maxSetback];
    const steps = turnDeg > 32 ? 5 : 3;
    for (let s = 0; s <= steps; s++) {
      const t = s / steps;
      const omt = 1 - t;
      out.push([
        omt * omt * pIn[0] + 2 * omt * t * pt[0] + t * t * pOut[0],
        omt * omt * pIn[1] + 2 * omt * t * pt[1] + t * t * pOut[1],
      ]);
    }
  }

  if (isClosed) {
    if (out.length > 0) out.push([out[0][0], out[0][1]]);
  } else {
    out.push(pts[pts.length - 1]);
  }
  return out;
}

interface MeshAccumulator {
  pos: number[];
  uvs: number[];
  idx: number[];
}

function makeAccum(): MeshAccumulator {
  return { pos: [], uvs: [], idx: [] };
}

function appendFlatSideStrip(
  acc: MeshAccumulator,
  pts: [number, number][],
  norms: [number, number][],
  dists: number[],
  d0: number,
  d1: number,
  y: number,
  uTileW: number,
  vTileLen: number,
) {
  if (pts.length < 2) return;
  const base = acc.pos.length / 3;
  const stripW = Math.abs(d1 - d0);
  const uSpan = stripW / Math.max(0.2, uTileW);
  const dMin = Math.min(d0, d1);
  const dMax = Math.max(d0, d1);
  for (let i = 0; i < pts.length; i++) {
    const [cx, cz] = pts[i];
    const [nx, nz] = norms[i];
    const vCoord = dists[i] / vTileLen;
    // Leftmost (+dMax) first, rightmost (+dMin) second => CCW upward normal (+Y)!
    acc.pos.push(cx + nx * dMax, y, cz + nz * dMax);
    acc.pos.push(cx + nx * dMin, y, cz + nz * dMin);
    acc.uvs.push(0, vCoord, uSpan, vCoord);
    if (i < pts.length - 1) {
      const b = base + i * 2;
      acc.idx.push(b, b + 2, b + 1, b + 1, b + 2, b + 3);
    }
  }
}

/**
 * Appends a true solid 3D raised granite curbstone bar (立缘石) with beveled top,
 * road-facing & sidewalk-facing vertical faces, and closed end-caps into a single merged geometry!
 */
function append3DCurbBar(
  acc: MeshAccumulator,
  pts: [number, number][],
  norms: [number, number][],
  dists: number[],
  dRoadSide: number,
  dOuterSide: number,
  yBot: number,
  yTop: number,
) {
  if (pts.length < 2) return;
  const dMin = Math.min(dRoadSide, dOuterSide);
  const dMax = Math.max(dRoadSide, dOuterSide);

  const pushQuad = (
    p0: [number, number, number],
    p1: [number, number, number],
    p2: [number, number, number],
    p3: [number, number, number],
    u0: number,
    u1: number,
    v0: number,
    v1: number,
  ) => {
    const b = acc.pos.length / 3;
    acc.pos.push(
      p0[0], p0[1], p0[2],
      p1[0], p1[1], p1[2],
      p2[0], p2[1], p2[2],
      p3[0], p3[1], p3[2],
    );
    // V follows the chainage around bends so 95 cm joints cross each curb.
    acc.uvs.push(u0, v0, u0, v1, u1, v1, u1, v0);
    acc.idx.push(b, b + 1, b + 2, b, b + 2, b + 3);
  };

  for (let i = 0; i < pts.length - 1; i++) {
    const [x0, z0] = pts[i];
    const [x1, z1] = pts[i + 1];
    const [n0x, n0z] = norms[i];
    const [n1x, n1z] = norms[i + 1];
    const v0 = dists[i] / 3.8;
    const v1 = dists[i + 1] / 3.8;

    const aMax: [number, number] = [x0 + n0x * dMax, z0 + n0z * dMax];
    const bMax: [number, number] = [x1 + n1x * dMax, z1 + n1z * dMax];
    const aMin: [number, number] = [x0 + n0x * dMin, z0 + n0z * dMin];
    const bMin: [number, number] = [x1 + n1x * dMin, z1 + n1z * dMin];

    // Top face (+Y normal)
    pushQuad(
      [aMax[0], yTop, aMax[1]],
      [bMax[0], yTop, bMax[1]],
      [bMin[0], yTop, bMin[1]],
      [aMin[0], yTop, aMin[1]],
      0, 1, v0, v1,
    );
    // +Normal side face (dMax side, facing +N)
    pushQuad(
      [aMax[0], yBot, aMax[1]],
      [bMax[0], yBot, bMax[1]],
      [bMax[0], yTop, bMax[1]],
      [aMax[0], yTop, aMax[1]],
      0, 1, v0, v1,
    );
    // -Normal side face (dMin side, facing -N)
    pushQuad(
      [bMin[0], yBot, bMin[1]],
      [aMin[0], yBot, aMin[1]],
      [aMin[0], yTop, aMin[1]],
      [bMin[0], yTop, bMin[1]],
      0, 1, v1, v0,
    );
  }

  // Start & end caps so intersection cutbacks look like real dressed stone blocks
  const [sx, sz] = pts[0];
  const [snx, snz] = norms[0];
  pushQuad(
    [sx + snx * dMin, yBot, sz + snz * dMin],
    [sx + snx * dMax, yBot, sz + snz * dMax],
    [sx + snx * dMax, yTop, sz + snz * dMax],
    [sx + snx * dMin, yTop, sz + snz * dMin],
    0, 0.3, 0, 0.3,
  );
  const last = pts.length - 1;
  const [ex, ez] = pts[last];
  const [enx, enz] = norms[last];
  pushQuad(
    [ex + enx * dMax, yBot, ez + enz * dMax],
    [ex + enx * dMin, yBot, ez + enz * dMin],
    [ex + enx * dMin, yTop, ez + enz * dMin],
    [ex + enx * dMax, yTop, ez + enz * dMax],
    0, 0.3, 0, 0.3,
  );
}

function finalizeAccumMesh(
  acc: MeshAccumulator,
  mat: THREE.Material,
  castShadow: boolean,
  receiveShadow = true,
): THREE.Mesh | null {
  if (acc.pos.length === 0) return null;
  const geo = new THREE.BufferGeometry();
  geo.setAttribute('position', new THREE.Float32BufferAttribute(acc.pos, 3));
  geo.setAttribute('uv', new THREE.Float32BufferAttribute(acc.uvs, 2));
  geo.setIndex(acc.idx);
  drape(geo);
  const mesh = new THREE.Mesh(geo, mat);
  mesh.castShadow = castShadow;
  mesh.receiveShadow = receiveShadow;
  return mesh;
}

function buildSportsDetails(scene: THREE.Scene, data: CampusData, mats: CampusMaterials) {
  const g = new THREE.Group();
  const metalWhite = new THREE.MeshStandardMaterial({ color: '#eef2f5', roughness: 0.4, metalness: 0.5 });

  const soccer = data.pitches.find((p) => p.sport === 'soccer');
  if (soccer) {
    const [cx, cz] = soccer.center;
    const mastOffsets: [number, number][] = [
      [-62, -62],
      [62, -62],
      [62, 62],
      [-62, 62],
    ];
    for (const [ox, oz] of mastOffsets) {
      const gh = getTerrainHeight(cx + ox, cz + oz);
      const mast = new THREE.Mesh(new THREE.CylinderGeometry(0.32, 0.55, 28, 8), mats.lampPole);
      mast.position.set(cx + ox, gh + 14, cz + oz);
      mast.castShadow = true;
      g.add(mast);
      const bank = new THREE.Mesh(new THREE.BoxGeometry(5.5, 2.2, 0.9), mats.lampBulb);
      bank.position.set(cx + ox, gh + 27.5, cz + oz);
      bank.lookAt(cx, getTerrainHeight(cx, cz), cz);
      g.add(bank);
    }
    for (const gz of [-46, 46]) {
      const gh = getTerrainHeight(cx, cz + gz);
      const bar = new THREE.Mesh(new THREE.CylinderGeometry(0.1, 0.1, 7.4, 8), metalWhite);
      bar.rotation.z = Math.PI / 2;
      bar.position.set(cx, gh + 2.5, cz + gz);
      g.add(bar);
      for (const gx of [-3.7, 3.7]) {
        const post = new THREE.Mesh(new THREE.CylinderGeometry(0.1, 0.1, 2.5, 8), metalWhite);
        post.position.set(cx + gx, gh + 1.25, cz + gz);
        g.add(post);
      }
    }
  }

  const bball = data.pitches.find((p) => p.sport === 'basketball');
  if (bball) {
    const [cx, cz] = bball.center;
    for (const row of [-18, 0, 18]) {
      for (const side of [-12, 12]) {
        const stand = new THREE.Mesh(new THREE.CylinderGeometry(0.1, 0.12, 3.4, 6), mats.lampPole);
        stand.position.set(cx + side, 1.7, cz + row);
        g.add(stand);
        const board = new THREE.Mesh(new THREE.BoxGeometry(0.12, 1.1, 1.8), metalWhite);
        board.position.set(cx + side * 0.94, 3.25, cz + row);
        g.add(board);
      }
    }
  }
  scene.add(g);
}

/**
 * V7.3 Campus Stone Bridge Balustrades + Deep Submerged Granite Abutments & Piers
 * - Adds square-pillar + double-rail Fujian granite balustrades to the 8 bridges in city_context
 * - Anchors ALL 9 bridges (including Library plaza bridge_290127045!) cleanly into the sunken riverbed
 *   (y = -1.85m up to +0.18m) so zero bridge abutment or pier ever floats above the lowered -0.68m water!
 */
function buildStoneBridgeBalustradesAndAbutments(
  scene: THREE.Scene,
  data: CampusData,
  mats: CampusMaterials,
) {
  const allBridges = data.bridges || [];
  if (allBridges.length === 0) return;

  type BoxXform = { pos: [number, number, number]; rotY: number; rotX: number; scale: [number, number, number] };
  const graniteBoxes: BoxXform[] = [];
  const capBoxes: BoxXform[] = [];
  const brickTrims: BoxXform[] = [];
  const abutmentBoxes: BoxXform[] = [];

  for (const br of allBridges) {
    const [x0, z0] = br.p0;
    const [x1, z1] = br.p1;
    const dx = x1 - x0;
    const dz = z1 - z0;
    const blen = Math.hypot(dx, dz);
    if (blen < 2.0) continue;

    const ux = dx / blen;
    const uz = dz / blen;
    const px = -uz;
    const pz = ux;
    const yaw = Math.atan2(-uz, ux);
    const w = br.id==='bridge_412581716' ? 8.42 : br.width;
    const renewed = renewedBridge(br.id);
    const archH = br.archH;
    const roadW = br.id==='bridge_412581716' ? 5.4 : Math.max(3.6, w - 1.9);

    // 0. Submerged Granite Masonry Abutments & Mid-Span Piers (for ALL 9 bridges -> anchored to y=-1.85m, top cleanly at +0.05m UNDER bridge deck!)
    const abutH = renewed ? 1.90 : 1.93; // y = -1.88m to +0.05m (never pokes through sloped bridge roadway ends!)
    const abutY = -1.88 + abutH * 0.5;
    for (const tEnd of [0.05, 0.95]) {
      abutmentBoxes.push({
        pos: [x0 + ux * (tEnd * blen), abutY, z0 + uz * (tEnd * blen)],
        rotY: yaw,
        rotX: 0,
        scale: [2.8, abutH, w + 0.55],
      });
    }
    // Intermediate stone bridge piers for wide river spans (> 24m)
    if (blen > 24.0) {
      const pierTs = blen > 40 ? [0.30, 0.70] : [0.34, 0.66];
      for (const tp of pierTs) {
        const archY = 0.5 * (1.0 - Math.cos(tp * 2.0 * Math.PI)) * archH;
        const pierTop = (renewed ? -.245 : .08) + archY;
        const pierH = pierTop - LAKEBED_Y;
        abutmentBoxes.push({
          pos: [x0 + ux * (tp * blen), LAKEBED_Y + pierH * 0.5, z0 + uz * (tp * blen)],
          rotY: yaw,
          rotX: 0,
          scale: [1.15, pierH, w - 0.15],
        });
      }
    }

    // Bridge 290127045 already has its own V4 railings inside hero_library_v4.glb
    if (br.id === 'bridge_290127045') continue;

    const tStart = 0.08;
    const tEnd = 0.92;
    const railSpanLen = blen * (tEnd - tStart);
    const nBays = Math.max(4, Math.round(railSpanLen / 2.05));

    const archAt = (t: number) => 0.5 * (1.0 - Math.cos(t * 2.0 * Math.PI)) * archH;
    const deckYAt = (t: number) => (renewed ? .125 : .235) + archAt(t);

    for (const side of [-1, 1]) {
      const isNarrowFootbridge = w < 4.0;
      const railOff = side * (w * 0.5 - (isNarrowFootbridge ? 0.12 : 0.16));
      const brickOff = side * (roadW * 0.5 + 0.17);

      // 1. Square granite pillars & stepped caps at each bay post
      for (let i = 0; i <= nBays; i++) {
        const t = tStart + ((tEnd - tStart) * i) / nBays;
        const cx = x0 + ux * (t * blen) + px * railOff;
        const cz = z0 + uz * (t * blen) + pz * railOff;
        const yBase = deckYAt(t);
        if (br.id==='bridge_412581716' && Math.min(Math.abs(t*blen-4.1),Math.abs((1-t)*blen-4.1),Math.abs(t-.5)*blen)<.55) continue;
        const isEnd = i === 0 || i === nBays;
        const pw = isNarrowFootbridge ? (isEnd ? 0.22 : 0.16) : (isEnd ? 0.34 : 0.24);
        const ph = isNarrowFootbridge ? (isEnd ? 0.94 : 0.88) : (isEnd ? 1.02 : 0.94);

        graniteBoxes.push({
          pos: [cx, yBase + ph * 0.5, cz],
          rotY: yaw,
          rotX: 0,
          scale: [pw, ph, pw],
        });
        capBoxes.push({
          pos: [cx, yBase + ph + 0.045, cz],
          rotY: yaw,
          rotX: 0,
          scale: [pw + 0.06, 0.09, pw + 0.06],
        });
      }

      // 2. Continuous low granite base plinth + double horizontal granite rails + centered stone spacer
      for (let i = 0; i < nBays; i++) {
        const ta = tStart + ((tEnd - tStart) * i) / nBays;
        const tb = tStart + ((tEnd - tStart) * (i + 1)) / nBays;
        const tm = 0.5 * (ta + tb);
        const ya = deckYAt(ta);
        const yb = deckYAt(tb);
        const ym = 0.5 * (ya + yb);
        const bayLen = (tb - ta) * blen;
        const slopePitch = Math.atan2(yb - ya, bayLen);
        const segLen = Math.hypot(bayLen, yb - ya);
        const cx = x0 + ux * (tm * blen) + px * railOff;
        const cz = z0 + uz * (tm * blen) + pz * railOff;

        graniteBoxes.push({
          pos: [cx, ym + 0.08, cz],
          rotY: yaw,
          rotX: slopePitch,
          scale: [segLen + 0.02, 0.16, 0.20],
        });
        graniteBoxes.push({
          pos: [cx, ym + 0.36, cz],
          rotY: yaw,
          rotX: slopePitch,
          scale: [segLen, 0.12, 0.12],
        });
        graniteBoxes.push({
          pos: [cx, ym + 0.75, cz],
          rotY: yaw,
          rotX: slopePitch,
          scale: [segLen, 0.14, 0.14],
        });
        graniteBoxes.push({
          pos: [cx, ym + 0.555, cz],
          rotY: yaw,
          rotX: 0,
          scale: [0.11, 0.34, 0.11],
        });
      }

      // 3. Restrained muted terracotta red-brick trim strip along main bridge sidewalk road edge
      if (w >= 6.0 && !renewed) {
        const nTrim = Math.max(8, Math.round(blen / 2.6));
        for (let i = 0; i < nTrim; i++) {
          const ta = i / nTrim;
          const tb = (i + 1) / nTrim;
          const tm = 0.5 * (ta + tb);
          const ya = deckYAt(ta);
          const yb = deckYAt(tb);
          const ym = 0.5 * (ya + yb);
          const segLen = Math.hypot((tb - ta) * blen, yb - ya);
          const slopePitch = Math.atan2(yb - ya, (tb - ta) * blen);
          const cx = x0 + ux * (tm * blen) + px * brickOff;
          const cz = z0 + uz * (tm * blen) + pz * brickOff;
          brickTrims.push({
            pos: [cx, ym + 0.015, cz],
            rotY: yaw,
            rotX: slopePitch,
            scale: [segLen + 0.04, 0.026, 0.28],
          });
        }
      }
    }
  }

  const unitBox = new THREE.BoxGeometry(1, 1, 1);
  const dummy = new THREE.Object3D();
  const buildInst = (items: BoxXform[], mat: THREE.Material, castShadow: boolean) => {
    if (items.length === 0) return;
    const inst = new THREE.InstancedMesh(unitBox, mat, items.length);
    inst.layers.enable(lakeLayer);
    inst.frustumCulled = false;
    inst.castShadow = castShadow;
    inst.receiveShadow = true;
    const qYaw = new THREE.Quaternion();
    const qPitch = new THREE.Quaternion();
    const yAxis = new THREE.Vector3(0, 1, 0);
    const zAxis = new THREE.Vector3(0, 0, 1);
    for (let i = 0; i < items.length; i++) {
      const it = items[i];
      dummy.position.set(it.pos[0], it.pos[1], it.pos[2]);
      qYaw.setFromAxisAngle(yAxis, it.rotY);
      if (it.rotX !== 0) {
        qPitch.setFromAxisAngle(zAxis, it.rotX);
        dummy.quaternion.copy(qYaw).multiply(qPitch);
      } else {
        dummy.quaternion.copy(qYaw);
      }
      dummy.scale.set(it.scale[0], it.scale[1], it.scale[2]);
      dummy.updateMatrix();
      inst.setMatrixAt(i, groundMatrix(dummy.matrix));
    }
    inst.instanceMatrix.needsUpdate = true;
    scene.add(inst);
  };

  buildInst(abutmentBoxes, mats.embankmentWall, true);
  buildInst(graniteBoxes, mats.bridgeGraniteRail, true);
  buildInst(capBoxes, mats.whiteGranite, true);
  const bridgeBrickMat = mats.sidewalkRedBrickTrim.clone();
  bridgeBrickMat.polygonOffset = false;
  buildInst(brickTrims, bridgeBrickMat, false);
}

/**
 * V6.5 Procedural HQU Campus Road Signs ("博学路 BOXUE ROAD")
 */
function buildBoxueRoadSigns(scene: THREE.Scene, mats: CampusMaterials, isClayOrWhitebox: boolean) {
  const createSignHeaderTex = () => {
    const c = document.createElement('canvas');
    c.width = 512;
    c.height = 160;
    const ctx = c.getContext('2d')!;
    ctx.fillStyle = '#9c2429';
    ctx.fillRect(0, 0, 512, 160);
    ctx.strokeStyle = 'rgba(255,255,255,0.42)';
    ctx.lineWidth = 4;
    ctx.strokeRect(8, 8, 496, 144);
    ctx.fillStyle = '#f8fafc';
    ctx.textAlign = 'center';
    ctx.textBaseline = 'middle';
    ctx.font = '700 54px "Microsoft YaHei", "PingFang SC", "Noto Sans SC", sans-serif';
    ctx.fillText('博  学  路', 256, 62);
    ctx.font = '600 26px "Segoe UI", Arial, sans-serif';
    ctx.fillText('BOXUE  ROAD', 256, 118);
    ctx.font = '700 28px Arial, sans-serif';
    ctx.fillText('←', 44, 88);
    ctx.fillText('→', 468, 88);
    const tex = new THREE.CanvasTexture(c);
    tex.colorSpace = THREE.SRGBColorSpace;
    tex.anisotropy = 8;
    tex.needsUpdate = true;
    return tex;
  };

  const createInfoBoardTex = () => {
    const c = document.createElement('canvas');
    c.width = 256;
    c.height = 340;
    const ctx = c.getContext('2d')!;
    ctx.fillStyle = '#ede6d8';
    ctx.fillRect(0, 0, 256, 340);
    ctx.fillStyle = '#8b6f47';
    ctx.fillRect(14, 14, 228, 312);
    ctx.fillStyle = '#d9ccb2';
    ctx.fillRect(24, 24, 208, 292);
    ctx.fillStyle = '#5f7d58';
    ctx.fillRect(38, 44, 180, 146);
    ctx.fillStyle = '#4c7b8f';
    ctx.fillRect(38, 128, 180, 24);
    ctx.fillStyle = '#8f3a2e';
    ctx.fillRect(58, 72, 46, 32);
    ctx.fillRect(128, 66, 62, 40);
    ctx.fillRect(72, 166, 108, 16);
    ctx.fillStyle = '#5a5146';
    ctx.font = '600 18px "Microsoft YaHei", sans-serif';
    ctx.textAlign = 'center';
    ctx.fillText('校园导览', 128, 232);
    ctx.fillStyle = 'rgba(90,81,70,0.45)';
    ctx.fillRect(54, 256, 148, 8);
    ctx.fillRect(54, 274, 122, 8);
    ctx.fillRect(54, 292, 136, 8);
    const tex = new THREE.CanvasTexture(c);
    tex.colorSpace = THREE.SRGBColorSpace;
    tex.anisotropy = 4;
    tex.needsUpdate = true;
    return tex;
  };

  const frameMat = isClayOrWhitebox
    ? mats.curbStone
    : new THREE.MeshStandardMaterial({ color: '#3b4046', roughness: 0.48, metalness: 0.58 });
  const redSideMat = isClayOrWhitebox
    ? mats.curbStone
    : new THREE.MeshStandardMaterial({ color: '#9c2429', roughness: 0.36, metalness: 0.12 });
  const headerFaceMat = isClayOrWhitebox
    ? mats.whiteGranite
    : new THREE.MeshStandardMaterial({ map: createSignHeaderTex(), roughness: 0.34, metalness: 0.06 });
  const infoFaceMat = isClayOrWhitebox
    ? mats.whiteGranite
    : new THREE.MeshStandardMaterial({ map: createInfoBoardTex(), roughness: 0.52, metalness: 0.04 });
  const headerMats = [redSideMat, redSideMat, redSideMat, redSideMat, headerFaceMat, headerFaceMat];
  const boardMats = [frameMat, frameMat, frameMat, frameMat, infoFaceMat, infoFaceMat];

  const placements: { pos: [number, number]; yaw: number }[] = [
    { pos: [-2.6, -18.2], yaw: -0.78 },
    { pos: [43.2, -49.0], yaw: 2.36 },
  ];

  const postGeo = new THREE.BoxGeometry(0.08, 2.25, 0.08);
  const plinthGeo = new THREE.BoxGeometry(1.06, 0.18, 0.24);
  const headerGeo = new THREE.BoxGeometry(1.24, 0.36, 0.10);
  const boardGeo = new THREE.BoxGeometry(0.92, 1.24, 0.09);

  for (const pl of placements) {
    const g = new THREE.Group();
    g.position.set(pl.pos[0], getTerrainHeight(...pl.pos)+0.08, pl.pos[1]);
    g.rotation.y = pl.yaw;

    const plinth = new THREE.Mesh(plinthGeo, frameMat);
    plinth.position.y = 0.09;
    plinth.castShadow = true;
    plinth.receiveShadow = true;
    g.add(plinth);

    for (const sx of [-0.46, 0.46]) {
      const post = new THREE.Mesh(postGeo, frameMat);
      post.position.set(sx, 1.16, 0);
      post.castShadow = true;
      g.add(post);
    }

    const board = new THREE.Mesh(boardGeo, boardMats);
    board.position.set(0, 1.02, 0);
    board.castShadow = true;
    board.receiveShadow = true;
    g.add(board);

    const header = new THREE.Mesh(headerGeo, headerMats);
    header.position.set(0, 2.18, 0);
    header.castShadow = true;
    g.add(header);

    scene.add(g);
  }
}

/**
 * V7.3 Sunken River/Lake Terrain Excavation, 3D Granite Embankments,
 * Photorealistic Deep-Jade Water & True 3-Tier Campus Road Infrastructure Builder.
 */
export function buildCampusTerrainAndWater(
  scene: THREE.Scene,
  data: CampusData,
  mats: CampusMaterials,
  waterMaterial: THREE.Material,
): BuiltCampusResult {
  const mode = new URLSearchParams(location.search).get('campus');
  const isWhiteboxSite = !(waterMaterial instanceof THREE.ShaderMaterial);
  const colliders: ColliderBox[] = [];
  const waterPolys: [number, number][][] = [];
  const buildingPolys: [number, number][][] = [];
  const fountainJets: THREE.Points[] = [];
  const southGateReflectors: THREE.Object3D[] = [];

  // ============================================================================
  // 1. Prepare Sunken Water Basin Polygons (Smoothed Bailu Lake + Unified North Canal/Pond + NE Pond)
  // ============================================================================
  const bridges = data.bridges || [];
  const builtBridgeRoadIds = new Set(bridges.map((b) => b.id.replace('bridge_', 'way_')));
  const isNearBridge = (x: number, z: number, pad = 2.0): boolean => {
    for (const br of bridges) {
      if (pointToSegDistXZ(x, z, br.p0[0], br.p0[1], br.p1[0], br.p1[1]) < br.width * 0.56 + pad) {
        return true;
      }
    }
    return false;
  };
  const isNearBridgeOrDock = (x: number, z: number): boolean => {
    if (isNearBridge(x, z, 1.6)) return true;
    return dockCut(x,z);
  };

  const sunkenWaterRings: [number, number][][] = [];
  let unifiedStreamHandled = false;
  const primaryStream = (data.streams || [])[0];

  for (const w of data.waters) {
    if (w.kind === 'gate_basin') continue;
    // ND4 owns the northern pond. Do not excavate a second, offset basin underneath.
    if (w.id === 'way_391525664' && mode!=='legacy') {
      waterPolys.push([[213,-278],[233,-282],[236,-312],[229,-342],[216,-344],[211,-316]]);
      continue;
    }
    if (w.id === 'way_391525219' && primaryStream) {
      const merged = buildUnifiedStreamAndPondPolygon(w.outer, primaryStream.points, 2.4);
      if (merged) {
        sunkenWaterRings.push(merged);
        waterPolys.push(merged);
        unifiedStreamHandled = true;
        continue;
      }
    }
    const smoothed = smoothWaterPolygon(w.outer);
    sunkenWaterRings.push(smoothed);
    waterPolys.push(smoothed);
  }

  // Fallback for any stream not spliced into way_391525219
  if (!unifiedStreamHandled) {
    for (const s of data.streams || []) {
      const hw = Math.max(s.width * 0.5, 2.2);
      const l = offsetPolylineXZ(s.points, hw);
      const r = offsetPolylineXZ(s.points, -hw).reverse();
      const poly = smoothWaterPolygon([...l, ...r]);
      if (!hasSelfIntersection(poly)) {
        sunkenWaterRings.push(poly);
        waterPolys.push(poly);
      }
    }
  }

  // ============================================================================
  // 2. True Excavated Terrain: Outer Ground (with Campus Hole) + Campus Base (with ALL Water Holes!)
  // ============================================================================
  const cleanBoundary = ensureAreaSignXZ(cleanPolygonRing(data.campusBoundary, 0.35), false);
  const outerRect: [number, number][] = [
    [-1900, -1900],
    [-1900, 1900],
    [1900, 1900],
    [1900, -1900],
  ];
  const outerGroundMat = mats.campusGround.clone();
  outerGroundMat.polygonOffset = true;
  outerGroundMat.polygonOffsetFactor = 4;
  outerGroundMat.polygonOffsetUnits = 4;
  if (!isWhiteboxSite) {
    // V10.0 Graceful Campus-Edge Horizon Convergence:
    // Muted deep subtropical forest-slate apron outside the campus fence that blends
    // seamlessly into atmospheric blue-gray coastal mist toward the horizon (no harsh bright-green slab!).
    outerGroundMat.color.set('#7a8778');
    outerGroundMat.roughness = 0.98;
    outerGroundMat.onBeforeCompile = (shader) => {
      shader.vertexShader =
        'varying vec3 vOuterWorld;\n' +
        shader.vertexShader.replace(
          '#include <project_vertex>',
          `vOuterWorld = (modelMatrix * vec4(transformed, 1.0)).xyz;
           #include <project_vertex>`,
        );
      shader.fragmentShader =
        'varying vec3 vOuterWorld;\n' +
        shader.fragmentShader.replace(
          '#include <color_fragment>',
          `#include <color_fragment>
           float rDist = length(vOuterWorld.xz);
           float woodFade = smoothstep(520.0, 1280.0, rDist);
           float mistFade = smoothstep(1080.0, 1880.0, rDist);
           // Subtle coastal bay tint toward SE (+X, +Z Xinglin Bay) vs deep wooded hills toward N/NE
           float bayFactor = smoothstep(-0.15, 0.75, normalize(vOuterWorld.xz + vec2(0.001)).y);
           vec3 forestEdge = vec3(0.20, 0.25, 0.21);
           vec3 coastalMist = mix(vec3(0.32, 0.39, 0.44), vec3(0.38, 0.46, 0.52), bayFactor);
           diffuseColor.rgb = mix(diffuseColor.rgb * 0.76, forestEdge, woodFade * 0.78);
           diffuseColor.rgb = mix(diffuseColor.rgb, coastalMist, mistFade * 0.85);`,
        );
    };
    outerGroundMat.customProgramCacheKey = () => 'hqu-v10-outer-horizon-fade';
  } else {
    applyWorldTerrainBreakup(outerGroundMat);
  }
  const outerGround = createFlatPolygonMesh(outerRect, [cleanBoundary], -0.02, outerGroundMat, 7);
  if (outerGround) scene.add(outerGround);

  // V10.0 Multi-Layer Atmospheric Blue-Teal Silhouette Ranges
  // Prominent Tianma Mountain (天马山) ridges to the North/Northeast; open low Xinglin Bay horizon to the South/Southeast!
  if (!isWhiteboxSite) {
    const mountainLayers: [number, number, number, number, THREE.Color, THREE.Color, number][] = [
      // Near wooded foothill veil (N/NE/W hills)
      [1240, 1680, 108, 180, new THREE.Color('#2c3c38'), new THREE.Color('#475c64'), 0.4],
      // Mid Tianma Mountain main ridge (layered blue-teal atmospheric perspective)
      [1620, 2180, 180, 180, new THREE.Color('#3b505f'), new THREE.Color('#607a8e'), 1.7],
      // Far misty coastal peak silhouette
      [2060, 2680, 215, 180, new THREE.Color('#4d6478'), new THREE.Color('#738ca0'), 3.1],
    ];
    for (const [rInner, rOuter, maxH, segsA, baseCol, ridgeCol, phaseOff] of mountainLayers) {
      const rings = 9;
      const posArr: number[] = [];
      const colArr: number[] = [];
      const idxArr: number[] = [];
      const tmpC = new THREE.Color();
      for (let ri = 0; ri < rings; ri++) {
        const f = ri / (rings - 1);
        const rad = THREE.MathUtils.lerp(rInner, rOuter, f);
        const profile = Math.pow(Math.sin(f * Math.PI), 0.78);
        for (let ai = 0; ai <= segsA; ai++) {
          const ang = (ai / segsA) * Math.PI * 2;
          const ridge =
            Math.sin(ang * 3.0 + phaseOff) * 0.34 +
            Math.cos(ang * 6.0 - phaseOff * 1.4) * 0.24 +
            Math.sin(ang * 11.0 + phaseOff * 2.1) * 0.16 +
            Math.cos(ang * 19.0 - phaseOff * 0.7) * 0.10 +
            Math.sin(ang * 31.0 + phaseOff * 1.1) * 0.05;
          // North (-Z -> -sin(ang) > 0) & NE (+X,-Z) feature real Tianma Mountain peaks;
          // South/SE (+Z -> Xinglin Bay / Jimei coast) opens low to the sea horizon!
          const northPeak = THREE.MathUtils.smoothstep(-Math.sin(ang) * 0.85 + Math.cos(ang) * 0.35, -0.35, 0.72);
          const bayOpen = 1.0 - THREE.MathUtils.smoothstep(Math.sin(ang) * 0.8 + Math.cos(ang) * 0.35, 0.25, 0.92) * 0.82;
          const elevAmp = (0.14 + 0.92 * northPeak) * bayOpen;
          const rawH = maxH * (0.44 + ridge) * elevAmp * profile - 3.5;
          const h = Math.max(-5.5, rawH);
          posArr.push(Math.cos(ang) * rad, h, Math.sin(ang) * rad);
          const heightFrac = THREE.MathUtils.clamp((h + 4.0) / (maxH * 0.78), 0, 1);
          tmpC.lerpColors(baseCol, ridgeCol, Math.pow(heightFrac, 0.72));
          colArr.push(tmpC.r, tmpC.g, tmpC.b);
        }
      }
      const stride = segsA + 1;
      for (let ri = 0; ri < rings - 1; ri++) {
        for (let ai = 0; ai < segsA; ai++) {
          const a = ri * stride + ai;
          const b = (ri + 1) * stride + ai;
          idxArr.push(a, b, a + 1, a + 1, b, b + 1);
        }
      }
      const mGeo = new THREE.BufferGeometry();
      mGeo.setAttribute('position', new THREE.Float32BufferAttribute(posArr, 3));
      mGeo.setAttribute('color', new THREE.Float32BufferAttribute(colArr, 3));
      mGeo.setIndex(idxArr);
      mGeo.computeVertexNormals();
      const mMesh = new THREE.Mesh(
        mGeo,
        new THREE.MeshStandardMaterial({
          vertexColors: true,
          roughness: 0.98,
          metalness: 0.0,
          side: THREE.DoubleSide,
        }),
      );
      mMesh.layers.enable(lakeLayer);
      scene.add(mMesh);
    }
  }

  // Campus base terrain with TRUE sunken water holes punched out via Earcut!
  waterPolys.push(survey.pond);
  const campusBase = createFlatPolygonMesh(cleanBoundary, [...sunkenWaterRings,survey.pond], 0.0, mats.campusGround, 6);
  if (campusBase) scene.add(campusBase);

  // Real OSM manicured lawns (strictly excluding any lawn overlapping water)
  data.grasses.forEach((g, idx) => {
    const mesh = createFlatPolygonMesh(g.outer, undefined, 0.020 + (idx % 5) * 0.001, mats.campusLawn, 5);
    if (mesh) scene.add(mesh);
  });

  // Legacy sports fallback (only when ?campus=legacy or ?whitebox=1)
  const urlP0 = new URLSearchParams(window.location.search);
  const campusParam0 = (urlP0.get('campus') || '').toLowerCase();
  const explicitSg0 = urlP0.get('southGate')?.toLowerCase();
  const isLegacyPitchMode =
    isWhiteboxSite || campusParam0 === 'legacy' || (explicitSg0 !== undefined && !['v4', 'v4_clay'].includes(explicitSg0));

  if (isLegacyPitchMode) {
    for (const tr of data.tracks) {
      const mesh = createFlatPolygonMesh(tr.outer, tr.holes, 0.056, mats.runningTrack, 12);
      if (mesh) scene.add(mesh);
    }
    for (const pt of data.pitches) {
      const mat =
        pt.sport === 'soccer'
          ? mats.soccerTurf
          : pt.sport === 'tennis'
            ? mats.tennisCourt
            : mats.basketballCourt;
      const mesh = createFlatPolygonMesh(pt.outer, undefined, 0.068, mat, 22);
      if (mesh) scene.add(mesh);
    }
    buildSportsDetails(scene, data, mats);
  }

  // ============================================================================
  // 3. Sunken Lakebed (strictly scoped to water polygons only!), 3D Granite Embankments & Water Surface (y = -0.68m)
  // ============================================================================
  const lakeBedMat = new THREE.MeshStandardMaterial({
    color: '#0e1e1c',
    roughness: 0.98,
    metalness: 0.0,
    polygonOffset: true,
    polygonOffsetFactor: 5,
    polygonOffsetUnits: 5,
  });

  if (waterMaterial instanceof THREE.ShaderMaterial) {
    waterMaterial.uniforms.uShore.value=shorelineTexture([
      ...sunkenWaterRings, survey.pond, ...(data.islands||[]).map(i=>i.outer||[]),
    ]);
  }
  for (let i = 0; i < sunkenWaterRings.length; i++) {
    const ring = sunkenWaterRings[i];
    const bed = createFlatPolygonMesh(ring, undefined, LAKEBED_Y, lakeBedMat, 24);
    if (bed) scene.add(bed);
    const waterMesh = createSunkenWaterMesh(ring, WATER_Y, waterMaterial);
    if (waterMesh) scene.add(waterMesh);
  }

  buildWaterEmbankments3D(scene, sunkenWaterRings, mats, isNearBridgeOrDock);
  const courtyardBed=createFlatPolygonMesh(survey.pond,undefined,-.85,lakeBedMat,5);
  const courtyardWater=createSunkenWaterMesh(survey.pond,-.275,waterMaterial);
  if(courtyardBed)scene.add(courtyardBed);
  if(courtyardWater)scene.add(courtyardWater);
  buildSite(scene,mats,data.roads,bridges.map(b=>b.id==='bridge_412581716'?{...b,width:8.42}:b),isWhiteboxSite);

  // Signed shoreline distance keeps the concave double-lobed islands intact.
  // Each island has one continuous surface including its submerged skirt.
  const islandMat = mats.campusLawn.clone();
  islandMat.polygonOffset = false;
  if (!isWhiteboxSite) {
    islandMat.vertexColors = true;
    applyWorldTerrainBreakup(islandMat);
  }
  (data.islands || []).forEach((isl, islIdx) => {
    // Use exact 2026 aerial-verified irregular polygon when present; otherwise fallback organic ring
    let baseRing: [number, number][];
    if (isl.outer && isl.outer.length >= 4) {
      baseRing = smoothWaterPolygon(isl.outer);
    } else {
      const pts: [number, number][] = [];
      const c = Math.cos(-isl.rot);
      const s = Math.sin(-isl.rot);
      for (let k = 0; k < 24; k++) {
        const a = (k / 24) * Math.PI * 2;
        const rMod = 0.92 + 0.10 * Math.sin(a * 3 + islIdx) + 0.06 * Math.cos(a * 5 - islIdx * 2);
        const lx = Math.cos(a) * isl.rx * rMod;
        const lz = Math.sin(a) * isl.rz * rMod;
        pts.push([isl.center[0] + lx * c - lz * s, isl.center[1] + lx * s + lz * c]);
      }
      baseRing = pts;
    }

    const xs = baseRing.map(p=>p[0]), zs = baseRing.map(p=>p[1]);
    const x0 = Math.min(...xs)-2, z0 = Math.min(...zs)-2, step = .5;
    const nx = Math.ceil((Math.max(...xs)+2-x0)/step), nz = Math.ceil((Math.max(...zs)+2-z0)/step);
    const pos:number[]=[], uv:number[]=[], colors:number[]=[], indices:number[]=[];
    const radius = Math.min(isl.rx,isl.rz);
    const height = Math.max(isl.rx,isl.rz)>22 ? 1.37 : 1.12;
    for(let j=0;j<=nz;j++) for(let i=0;i<=nx;i++) {
      const x=x0+i*step, z=z0+j*step;
      const d=pointToPolyEdgeDistXZ(x,z,baseRing)*(pointInPolyXZ(x,z,baseRing)?1:-1);
      const ripple=.10*Math.sin(x*.55+z*.32)+.08*Math.cos(z*.83-x*.17)+.045*Math.cos(2.1*x+1.5*z);
      const t=Math.tanh((d+ripple*1.4)/(.37*radius));
      const y=Math.max(-1.2,WATER_Y+(height-WATER_Y)*t+ripple*Math.max(0,t));
      pos.push(x,y,z);
      uv.push(x/5,z/5);
      const grass=THREE.MathUtils.smoothstep(y+ripple,-.66,-.18);
      colors.push(1.76-grass*1.05,.86-grass*.08,.59+grass*.22);
      const a=j*(nx+1)+i;
      if(i && j && d>-2) indices.push(a-nx-2,a-1,a,a-nx-2,a,a-nx-1);
    }
    const geo=new THREE.BufferGeometry();
    geo.setAttribute('position',new THREE.Float32BufferAttribute(pos,3));
    geo.setAttribute('uv',new THREE.Float32BufferAttribute(uv,2));
    if(!isWhiteboxSite) geo.setAttribute('color',new THREE.Float32BufferAttribute(colors,3));
    geo.setIndex(indices);
    geo.computeVertexNormals();
    const mound=new THREE.Mesh(geo,islandMat);
    mound.name=isl.id;
    mound.castShadow=mound.receiveShadow=true;
    mound.layers.enable(lakeLayer);
    scene.add(mound);
  });

  // ============================================================================
  // 4. South Gate Twin Reflecting Pools (preserved 1:1 with V4 South Gate GLB)
  // ============================================================================
  const urlP = new URLSearchParams(window.location.search);
  const campusParam = (urlP.get('campus') || '').toLowerCase();
  const explicitSg = urlP.get('southGate')?.toLowerCase();
  const isLegacyCampus = campusParam === 'legacy' || (explicitSg !== undefined && !['v4', 'v4_clay'].includes(explicitSg));
  const sgVariant = explicitSg || (campusParam === 'v4_clay' ? 'v4_clay' : isLegacyCampus ? 'v3' : 'v4');
  const isV4Sg = sgVariant === 'v4' || sgVariant === 'v4_clay';
  const twinBasins = isV4Sg || sgVariant === 'v3' || sgVariant === 'v3_clay';
  const isCalibSg = sgVariant === 'calibrated' || sgVariant === 'v2' || sgVariant === 'clay' || twinBasins;

  if (twinBasins) {
    const osmBasins: [number, number][][] = [
      [
        [236.62, 486.83], [227.41, 493.22], [221.96, 502.19], [220.19, 511.49],
        [221.28, 520.8], [224.27, 528.35], [228.47, 533.06], [237.83, 518.49],
        [236.34, 515.12], [235.94, 511.36], [236.9, 507.4], [239.22, 503.84], [242.31, 501.65],
      ],
      [
        [237.21, 538.73], [243.64, 540.85], [250.64, 541.35], [257.81, 539.87],
        [264.41, 535.94], [268.03, 532.5], [271.74, 527.02], [274.62, 520.15],
        [275.45, 511.89], [259.54, 512.21], [258.88, 516.39], [256.75, 519.9],
        [254.1, 522.33], [251.06, 523.75], [246.19, 524.25],
      ],
    ];
    for (const basin of osmBasins) {
      waterPolys.push(basin);
      const shape = makeShape(basin);
      if (!shape) continue;
      if (sgVariant === 'v4_clay') continue;
      if (sgVariant === 'v3' || sgVariant === 'v4') {
        const isMobileDevice = Boolean(window.matchMedia && window.matchMedia('(pointer: coarse)').matches);
        const reflSize = isV4Sg ? (isMobileDevice ? 512 : 1024) : 512;
        const reflGeo = new THREE.ShapeGeometry(shape, 8);
        const refl = new Reflector(reflGeo, {
          clipBias: isV4Sg ? 0 : 0.004,
          textureWidth: reflSize,
          textureHeight: reflSize,
          color: isV4Sg ? 0x8ea49d : 0x627364,
        });
        if (isV4Sg) {
          const m = refl.material as THREE.ShaderMaterial;
          const varyings = 'varying vec4 vUv; varying vec2 vPool;';
          m.vertexShader = m.vertexShader.replace('varying vec4 vUv;', varyings)
            .replace('vUv = textureMatrix', 'vPool = position.xy; vUv = textureMatrix');
          m.fragmentShader = m.fragmentShader.replace('varying vec4 vUv;', varyings)
            .replace('vec4 base = texture2DProj( tDiffuse, vUv );', `
              vec4 projected = vUv;
              float calm = 1.0 - smoothstep(0.045, 0.25, length(fwidth(vPool)));
              vec2 slopes = sin(vPool.xy * vec2(15.,26.) + vPool.yx * 7.3)
                          + sin(vPool.xy * vec2(22.,19.) - vPool.yx * 14.3) * 0.6;
              projected.xy += vec2(0.00075,0.00155) * slopes * calm * vUv.w;
              vec4 base = texture2DProj(tDiffuse, projected);`);
        }
        refl.rotation.x = -Math.PI / 2;
        refl.position.y = isV4Sg ? 0.226 : 0.22;
        refl.userData.skipGtao = true;
        scene.add(refl);
        southGateReflectors.push(refl);

        const veilGeo = new THREE.ShapeGeometry(shape, 8);
        veilGeo.rotateX(-Math.PI / 2);
        const veil = new THREE.Mesh(
          veilGeo,
          new THREE.MeshStandardMaterial({
            color: '#1b352d',
            transparent: true,
            opacity: isV4Sg ? 0.36 : 0.24,
            roughness: 0.08,
            metalness: 0.05,
            depthWrite: false,
            polygonOffset: true,
            polygonOffsetFactor: -1,
            polygonOffsetUnits: -2,
          }),
        );
        veil.position.y = 0.238;
        veil.userData.skipGtao = true;
        scene.add(veil);
        if (isV4Sg) southGateReflectors.push(veil);
      } else {
        const clayWaterGeo = new THREE.ShapeGeometry(shape, 8);
        clayWaterGeo.rotateX(-Math.PI / 2);
        const clayWater = new THREE.Mesh(clayWaterGeo, waterMaterial);
        clayWater.position.y = 0.22;
        scene.add(clayWater);
      }
    }
  } else {
    const gatePoolRadius = isCalibSg ? 21.65 : 19.4;
    const gatePoolGeo = new THREE.CircleGeometry(gatePoolRadius, 64);
    if (sgVariant === 'calibrated' || sgVariant === 'v2') {
      const mirrorPool = new Reflector(gatePoolGeo, {
        clipBias: 0.004,
        textureWidth: 512,
        textureHeight: 512,
        color: 0x526356,
      });
      mirrorPool.rotation.x = -Math.PI / 2;
      mirrorPool.position.set(248.1, 0.22, 510.9);
      scene.add(mirrorPool);
      southGateReflectors.push(mirrorPool);
      const veilGeo = new THREE.CircleGeometry(gatePoolRadius, 64);
      veilGeo.rotateX(-Math.PI / 2);
      const veil = new THREE.Mesh(
        veilGeo,
        new THREE.MeshStandardMaterial({
          color: '#1b352c',
          transparent: true,
          opacity: 0.28,
          roughness: 0.08,
          metalness: 0.05,
          depthWrite: false,
        }),
      );
      veil.position.set(248.1, 0.235, 510.9);
      scene.add(veil);
    } else {
      gatePoolGeo.rotateX(-Math.PI / 2);
      const gatePool = new THREE.Mesh(gatePoolGeo, waterMaterial);
      gatePool.position.set(248.1, 0.24, 510.9);
      scene.add(gatePool);
    }
  }

  if (!isCalibSg) {
    const fCount = 128;
    const fPos = new Float32Array(fCount * 3);
    for (let i = 0; i < fCount; i++) {
      fPos[i * 3] = 248.1;
      fPos[i * 3 + 1] = 0.45;
      fPos[i * 3 + 2] = 510.9;
    }
    const fGeo = new THREE.BufferGeometry();
    fGeo.setAttribute('position', new THREE.BufferAttribute(fPos, 3));
    const fPts = new THREE.Points(
      fGeo,
      new THREE.PointsMaterial({ color: '#e6f7ff', size: 0.36, transparent: true, opacity: 0.72, depthWrite: false }),
    );
    fPts.userData = { bx: 248.1, bz: 510.9 };
    scene.add(fPts);
    fountainJets.push(fPts);
  }

  // ============================================================================
  // 5. V7.3 True 3-Tier Campus Road Network:
  //    - Tier 1 (Primary Campus Avenues & Perimeter Roads): Weathered mid-gray asphalt PBR,
  //      authentic yellow dashed centerline + white edges, 3D raised granite curbstones,
  //      granite square-paver sidewalks, and restrained muted terracotta trim (campus_main ONLY!)
  //    - Tier 2 (Secondary Campus Lanes): Lighter weathered asphalt PBR + 3D granite curbstones
  //      + granite sidewalks (ZERO yellow stripes, ZERO red brick trim!)
  //    - Tier 3 (Pedestrian Walkways & 1.23km Lakeside Promenade): Warm Fujian granite square pavers
  //      (ZERO asphalt, ZERO red brick trim!)
  //    - Curve rounding + Topology-aware unified intersection aprons + per-side curb/trim cutback!
  // ============================================================================
  const WG_OX = -200.0;
  const WG_OZ = -228.0;
  const WG_YAW = 0.785 + Math.PI;
  const WG_COS = Math.cos(WG_YAW);
  const WG_SIN = Math.sin(WG_YAW);
  const toWestGateLocal = (wx: number, wz: number): [number, number] => {
    const dx = wx - WG_OX;
    const dy = -wz - -WG_OZ;
    return [dx * WG_COS + dy * WG_SIN, -dx * WG_SIN + dy * WG_COS];
  };
  const isInsideWestGateThroat = (wx: number, wz: number): boolean => {
    const [lx, ly] = toWestGateLocal(wx, wz);
    return Math.abs(lx) <= 29.8 && ly >= -14.2 && ly <= 10.95;
  };
  const isInsideWestGateDuishanSpan = (wx: number, wz: number): boolean => {
    const [lx, ly] = toWestGateLocal(wx, wz);
    return Math.abs(lx) <= 35.8 && ly >= -35.8 && ly <= 12.0;
  };
  const splitPolylineByPredicate = (
    pts: [number, number][],
    predicate: (x: number, z: number) => boolean,
  ): { outside: [number, number][][]; inside: [number, number][][] } => {
    const outside: [number, number][][] = [];
    const inside: [number, number][][] = [];
    let curSeg: [number, number][] = [];
    let curIn: boolean | null = null;
    const flush = () => {
      if (curSeg.length >= 2 && curIn !== null) {
        (curIn ? inside : outside).push(curSeg);
      }
      curSeg = [];
    };
    const pushPoint = (pt: [number, number], state: boolean) => {
      if (curIn !== null && curIn !== state) flush();
      curIn = state;
      if (curSeg.length === 0 || Math.hypot(curSeg[curSeg.length - 1][0] - pt[0], curSeg[curSeg.length - 1][1] - pt[1]) > 0.02) {
        curSeg.push(pt);
      }
    };
    for (let i = 0; i < pts.length - 1; i++) {
      const p0 = pts[i];
      const p1 = pts[i + 1];
      const segLen = Math.hypot(p1[0] - p0[0], p1[1] - p0[1]);
      const steps = Math.max(1, Math.ceil(segLen / 1.5));
      for (let s = 0; s < steps; s++) {
        const t0 = s / steps;
        const t1 = (s + 1) / steps;
        const a: [number, number] = [p0[0] + (p1[0] - p0[0]) * t0, p0[1] + (p1[1] - p0[1]) * t0];
        const b: [number, number] = [p0[0] + (p1[0] - p0[0]) * t1, p0[1] + (p1[1] - p0[1]) * t1];
        const inA = predicate(a[0], a[1]);
        const inB = predicate(b[0], b[1]);
        if (inA === inB) {
          pushPoint(a, inA);
          pushPoint(b, inB);
        } else {
          let lo = 0;
          let hi = 1;
          for (let k = 0; k < 8; k++) {
            const mid = 0.5 * (lo + hi);
            const mx = a[0] + (b[0] - a[0]) * mid;
            const mz = a[1] + (b[1] - a[1]) * mid;
            if (predicate(mx, mz) === inA) lo = mid;
            else hi = mid;
          }
          const tMid = 0.5 * (lo + hi);
          const midPt: [number, number] = [a[0] + (b[0] - a[0]) * tMid, a[1] + (b[1] - a[1]) * tMid];
          pushPoint(a, inA);
          pushPoint(midPt, inA);
          flush();
          pushPoint(midPt, inB);
          pushPoint(b, inB);
        }
      }
    }
    flush();
    return { outside, inside };
  };

  // V8.0 Authoritative 3-tier classification directly from rebuilt GIS campus.json:
  // - Tier 1 (campus_main): weathered asphalt + yellow dashed centerline + 3D granite curbs + granite sidewalks + restrained terracotta trim
  // - Tier 2 (campus_branch): lighter weathered gray asphalt + 3D granite curbs + granite sidewalks (ZERO yellow stripes, ZERO red trim!)
  // - Tier 3 (walkway): Fujian granite square pavers (ZERO black asphalt, ZERO red trim!)
  const PROMOTED_CAMPUS_MAIN = new Set([
    'way_412581717',
    'way_166403406',
    'way_166403396',
    'way_166403402',
    'way_166403397',
    'way_173710759',
    'way_393312690',
    'way_166403403',
    'way_412581724',
    'way_166403405',
  ]);
  const PROMOTED_WALKWAY = new Set(['way_393312691']);
  const SKIP_OFFCAMPUS_STUBS = new Set(['way_1561679266', 'way_1580137582', 'way_1580137583', 'way_290126837']);

  type ResolvedTier = 'boulevard' | 'arterial' | 'municipal' | 'campus_main' | 'campus_branch' | 'walkway';
  interface ProcessedRoad {
    raw: RoadFeature;
    roadIdx: number;
    tier: ResolvedTier;
    effWidth: number;
    swWidth: number;
    y: number;
    mat: THREE.Material;
    hasRedBrickTrim: boolean;
    isVehicular: boolean;
    points: [number, number][];
    bbox: { minX: number; maxX: number; minZ: number; maxZ: number };
  }

  // Step 5A: Identify all topology pin points (shared road vertices, endpoints, bridgeheads, junctions)
  const vertexCounts = new Map<string, number>();
  const addPinKey = (x: number, z: number) => {
    const k = `${Math.round(x * 0.67)}_${Math.round(z * 0.67)}`;
    vertexCounts.set(k, (vertexCounts.get(k) || 0) + 1);
  };
  for (const r of data.roads) {
    if (SKIP_OFFCAMPUS_STUBS.has(r.id)) continue;
    for (const [x, z] of r.points) addPinKey(x, z);
  }
  const junctionPts: [number, number][] = (data.junctions || []).map((j) => [j.pos[0], j.pos[1]]);
  const isPinnedRoadVertex = (x: number, z: number): boolean => {
    const k = `${Math.round(x * 0.67)}_${Math.round(z * 0.67)}`;
    if ((vertexCounts.get(k) || 0) >= 2) return true;
    for (const [jx, jz] of junctionPts) {
      if (Math.hypot(x - jx, z - jz) < 2.2) return true;
    }
    for (const br of bridges) {
      if (Math.hypot(x - br.p0[0], z - br.p0[1]) < 3.0 || Math.hypot(x - br.p1[0], z - br.p1[1]) < 3.0) {
        return true;
      }
    }
    return false;
  };

  // Step 5B: Classify, filter & smooth all roads
  const processedRoads: ProcessedRoad[] = [];
  const profiledRoads: RoadFeature[] = data.roads.flatMap((r):RoadFeature[]=>{
    if(r.id==='way_166403402')return []; // exact tangent perimeter in buildSite
    return [{...r,points:trimSpoke(r)}];
  });
  profiledRoads.forEach((r, roadIdx) => {
    if (r.bridge && builtBridgeRoadIds.has(r.id)) return;
    if (SKIP_OFFCAMPUS_STUBS.has(r.id)) return;

    let tier: ResolvedTier =
      (r.tier as ResolvedTier) ??
      (r.highway === 'primary' ? 'boulevard' : r.highway === 'footway' ? 'walkway' : 'campus_branch');

    if (PROMOTED_WALKWAY.has(r.id)) {
      tier = 'walkway';
    } else if (PROMOTED_CAMPUS_MAIN.has(r.id)) {
      tier = 'campus_main';
    }

    // Skip far off-campus disconnected footways so the pure campus base looks clean & uncluttered
    if (tier === 'walkway' && !r.points.some(([px, pz]) => pointInPolyXZ(px, pz, cleanBoundary))) {
      return;
    }

    const stagger = (roadIdx % 5) * 0.0007;
    let mat: THREE.Material;
    let y: number;
    let swWidth = 0;
    let effWidth = r.width;
    let hasRedBrickTrim = false;

    if (tier === 'boulevard') {
      mat = mats.asphaltJimei;
      y = r.bridge ? 0.56 : 0.174 + stagger;
      swWidth = 1.25;
    } else if (tier === 'arterial') {
      mat = r.width >= 9 ? mats.asphaltJimei : mats.asphaltCampus;
      y = r.bridge ? 0.56 : 0.168 + stagger;
      swWidth = 1.05;
    } else if (tier === 'municipal') {
      mat = r.width >= 10.5 ? mats.asphaltMunicipal : mats.asphaltCampus;
      y = r.bridge ? 0.56 : 0.162 + stagger;
      swWidth = 1.15;
    } else if (tier === 'campus_main') {
      mat = mats.asphaltCampus;
      y = .064 + stagger;
      effWidth=Math.max(r.width,5.4);
      swWidth=1.35;
      hasRedBrickTrim=true;
    } else if (tier === 'campus_branch') {
      mat = mats.asphaltCampusBranch;
      y = .058 + stagger;
      effWidth = Math.max(3.8, Math.min(r.width, 4.4));
      swWidth = 0.85;
      hasRedBrickTrim = false;
    } else {
      mat = mats.walkwayPaver;
      y = .045 + stagger;
      effWidth = PROMOTED_WALKWAY.has(r.id) ? 3.15 : Math.min(r.width,2.3);
      swWidth = 0;
      hasRedBrickTrim = false;
    }

    const smoothedPts = resample(r.bridge ? r.points : smoothRoadPolyline(r.points, effWidth, isPinnedRoadVertex),2.2);
    let minX = Infinity;
    let maxX = -Infinity;
    let minZ = Infinity;
    let maxZ = -Infinity;
    for (const [px, pz] of smoothedPts) {
      if (px < minX) minX = px;
      if (px > maxX) maxX = px;
      if (pz < minZ) minZ = pz;
      if (pz > maxZ) maxZ = pz;
    }
    const pad = effWidth + swWidth + 3.0;
    processedRoads.push({
      raw: r,
      roadIdx,
      tier,
      effWidth,
      swWidth,
      y,
      mat,
      hasRedBrickTrim,
      isVehicular: tier !== 'walkway',
      points: smoothedPts,
      bbox: { minX: minX - pad, maxX: maxX + pad, minZ: minZ - pad, maxZ: maxZ + pad },
    });
  });

  if (!isWhiteboxSite) {
    // World-space verge mask. Mip filtering softens the worn strip from above.
    const sheet=document.createElement('canvas');
    sheet.width=sheet.height=2048;
    const context=sheet.getContext('2d')!;
    context.setTransform(1.6,0,0,1.6,1024,1024);
    context.lineJoin=context.lineCap='round';
    context.strokeStyle='white';
    const stroke=(path:[number,number][], width:number, closed=false)=>{
      if(!path.length)return;
      context.lineWidth=width;
      context.beginPath();
      context.moveTo(...path[0]);
      for(let i=1;i<path.length;i++)context.lineTo(...path[i]);
      if(closed)context.closePath();
      context.stroke();
    };
    for(const r of processedRoads) if(!r.raw.bridge) stroke(r.points,r.effWidth+2*r.swWidth+1.05);
    for(const zone of survey.zones) for(const face of zone.polygons) for(const ring of face) stroke(ring,1.25,true);
    for(const face of survey.paths) for(const ring of face) stroke(ring,1,true);
    // Premultiply alpha to preserve coverage at antialiased stroke edges.
    const verge=new THREE.CanvasTexture(sheet);
    verge.flipY=false;
    verge.premultiplyAlpha=true;
    for(const mat of [mats.campusGround,mats.campusLawn,outerGroundMat])surfaceDetail(mat,'lawn',verge);
  }

  const vehicularRoads = processedRoads.filter((pr) => pr.isVehicular && !pr.raw.bridge);

  // Helper: test if a side-edge point (sx, sz) of road `selfId` encroaches into ANY OTHER vehicular road
  // (used per-side so T-junction through-sides stay continuous while branching sides open cleanly!)
  const encroachesOtherVehicularRoad = (sx: number, sz: number, selfId: string, margin = 0.95): boolean => {
    for (const other of vehicularRoads) {
      if (other.raw.id === selfId) continue;
      if (sx < other.bbox.minX || sx > other.bbox.maxX || sz < other.bbox.minZ || sz > other.bbox.maxZ) continue;
      const clearR = other.effWidth * 0.5 + margin;
      const pts = other.points;
      for (let i = 0; i < pts.length - 1; i++) {
        if (pointToSegDistXZ(sx, sz, pts[i][0], pts[i][1], pts[i + 1][0], pts[i + 1][1]) < clearR) {
          return true;
        }
      }
    }
    return false;
  };

  // Helper: test if a point falls inside any sunken water basin (prevents sidewalks/curbs floating over water)
  const isInsideAnyWater = (x: number, z: number): boolean => {
    for (const wp of waterPolys) {
      if (pointInPolyXZ(x, z, wp)) return true;
    }
    return false;
  };

  // ============================================================================
  // Step 5C (V9.6): Exact Topological Junction Graph, Per-Side Independent Curb
  // Trimming, Smooth Circular Fillet Curbs & Fan Sidewalks, Unified Draped
  // Concave-Fillet Junction Asphalt & Cleanly Broken Solid White Edge Lines!
  // ============================================================================
  const sidewalkAcc = makeAccum();
  const brickTrimAcc = makeAccum();
  const curb3DAcc = makeAccum();
  const duishanSwAcc = makeAccum();
  const duishanCurbAcc = makeAccum();
  const junctionAsphaltAcc = makeAccum();
  const duishanJuncAcc = makeAccum();
  const markingAcc = makeAccum();

  // Helper: variable-width flat strip with +Y upward winding (norms on +theta / right side of pts[0]->pts[N])
  const appendVariableFlatStrip = (
    acc: MeshAccumulator,
    pts: [number, number][],
    norms: [number, number][],
    dists: number[],
    dInner: number,
    dOuters: number[],
    y: number,
    uTileW: number,
    vTileLen: number,
  ) => {
    if (pts.length < 2) return;
    const base = acc.pos.length / 3;
    for (let i = 0; i < pts.length; i++) {
      const [cx, cz] = pts[i];
      const [nx, nz] = norms[i];
      const dMax = Math.max(dInner, dOuters[i]);
      const dMin = Math.min(dInner, dOuters[i]);
      const uSpan = Math.abs(dMax - dMin) / Math.max(0.2, uTileW);
      const vCoord = dists[i] / vTileLen;
      acc.pos.push(cx + nx * dMax, y, cz + nz * dMax);
      acc.pos.push(cx + nx * dMin, y, cz + nz * dMin);
      acc.uvs.push(0, vCoord, uSpan, vCoord);
      if (i < pts.length - 1) {
        const b = base + i * 2;
        acc.idx.push(b, b + 2, b + 1, b + 1, b + 2, b + 3);
      }
    }
  };

  // Precompute cumulative arc length & point/tangent sampler along each vehicular road polyline
  interface RoadSpline {
    pr: ProcessedRoad;
    cumD: number[];
    totalLen: number;
  }
  const roadSplines = new Map<string, RoadSpline>();
  for (const pr of vehicularRoads) {
    const cumD: number[] = [0];
    for (let i = 1; i < pr.points.length; i++) {
      cumD.push(cumD[i - 1] + Math.hypot(pr.points[i][0] - pr.points[i - 1][0], pr.points[i][1] - pr.points[i - 1][1]));
    }
    roadSplines.set(pr.raw.id, { pr, cumD, totalLen: cumD[cumD.length - 1] });
  }

  const sampleSplineAt = (sp: RoadSpline, sRaw: number): { pt: [number, number]; tan: [number, number] } => {
    const pts = sp.pr.points;
    const cumD = sp.cumD;
    const s = Math.max(0, Math.min(sp.totalLen, sRaw));
    let lo = 0;
    let hi = cumD.length - 2;
    while (lo < hi) {
      const mid = (lo + hi + 1) >> 1;
      if (cumD[mid] <= s) lo = mid;
      else hi = mid - 1;
    }
    const segLen = Math.max(1e-6, cumD[lo + 1] - cumD[lo]);
    const t = Math.max(0, Math.min(1, (s - cumD[lo]) / segLen));
    const a = pts[lo];
    const b = pts[lo + 1];
    const dx = b[0] - a[0];
    const dz = b[1] - a[1];
    const L = Math.hypot(dx, dz) || 1;
    return {
      pt: [a[0] + dx * t, a[1] + dz * t],
      tan: [dx / L, dz / L],
    };
  };

  const closestStationOnSpline = (sp: RoadSpline, x: number, z: number): { dist: number; s: number; pt: [number, number] } => {
    const pts = sp.pr.points;
    let bestD = Infinity;
    let bestS = 0;
    let bestPt: [number, number] = pts[0];
    for (let i = 0; i < pts.length - 1; i++) {
      const a = pts[i];
      const b = pts[i + 1];
      const dx = b[0] - a[0];
      const dz = b[1] - a[1];
      const l2 = dx * dx + dz * dz;
      const t = l2 > 1e-9 ? Math.max(0, Math.min(1, ((x - a[0]) * dx + (z - a[1]) * dz) / l2)) : 0;
      const px = a[0] + t * dx;
      const pz = a[1] + t * dz;
      const d = Math.hypot(x - px, z - pz);
      if (d < bestD) {
        bestD = d;
        bestS = sp.cumD[i] + t * Math.sqrt(l2);
        bestPt = [px, pz];
      }
    }
    return { dist: bestD, s: bestS, pt: bestPt };
  };

  const segIntersectPt2D = (
    a: [number, number],
    b: [number, number],
    c: [number, number],
    d: [number, number],
  ): [number, number] | null => {
    const rx = b[0] - a[0];
    const rz = b[1] - a[1];
    const sx = d[0] - c[0];
    const sz = d[1] - c[1];
    const denom = rx * sz - rz * sx;
    if (Math.abs(denom) < 1e-9) return null;
    const t = ((c[0] - a[0]) * sz - (c[1] - a[1]) * sx) / denom;
    const u = ((c[0] - a[0]) * rz - (c[1] - a[1]) * rx) / denom;
    if (t >= -0.002 && t <= 1.002 && u >= -0.002 && u <= 1.002) {
      return [a[0] + t * rx, a[1] + t * rz];
    }
    return null;
  };

  // Detect all vehicular-to-vehicular contact points and cluster into topological junction nodes
  interface TopoCluster {
    x: number;
    z: number;
    pts: [number, number][];
    roadIds: Set<string>;
  }
  const topoClusters: TopoCluster[] = [];
  const registerContact = (x: number, z: number, idA: string, idB: string) => {
    for (const c of topoClusters) {
      if (Math.hypot(c.x - x, c.z - z) < 4.2) {
        c.pts.push([x, z]);
        c.roadIds.add(idA);
        c.roadIds.add(idB);
        c.x = c.pts.reduce((s, p) => s + p[0], 0) / c.pts.length;
        c.z = c.pts.reduce((s, p) => s + p[1], 0) / c.pts.length;
        return;
      }
    }
    topoClusters.push({ x, z, pts: [[x, z]], roadIds: new Set([idA, idB]) });
  };

  for (let i = 0; i < vehicularRoads.length; i++) {
    const r1 = vehicularRoads[i];
    for (let j = i + 1; j < vehicularRoads.length; j++) {
      const r2 = vehicularRoads[j];
      if (
        r1.bbox.maxX < r2.bbox.minX ||
        r1.bbox.minX > r2.bbox.maxX ||
        r1.bbox.maxZ < r2.bbox.minZ ||
        r1.bbox.minZ > r2.bbox.maxZ
      ) {
        continue;
      }
      const pairHits: [number, number][] = [];
      for (let a = 0; a < r1.points.length - 1; a++) {
        for (let b = 0; b < r2.points.length - 1; b++) {
          const hit = segIntersectPt2D(r1.points[a], r1.points[a + 1], r2.points[b], r2.points[b + 1]);
          if (hit) pairHits.push(hit);
        }
      }
      const sp1 = roadSplines.get(r1.raw.id)!;
      const sp2 = roadSplines.get(r2.raw.id)!;
      for (const ep of [r1.points[0], r1.points[r1.points.length - 1]]) {
        const cl = closestStationOnSpline(sp2, ep[0], ep[1]);
        if (cl.dist < 3.4) pairHits.push(cl.pt);
      }
      for (const ep of [r2.points[0], r2.points[r2.points.length - 1]]) {
        const cl = closestStationOnSpline(sp1, ep[0], ep[1]);
        if (cl.dist < 3.4) pairHits.push(cl.pt);
      }
      const uniqHits: [number, number][] = [];
      for (const p of pairHits) {
        if (uniqHits.every((q) => Math.hypot(p[0] - q[0], p[1] - q[1]) > 5.0)) {
          uniqHits.push(p);
        }
      }
      for (const p of uniqHits) registerContact(p[0], p[1], r1.raw.id, r2.raw.id);
    }
  }

  // Per-road, per-side cut intervals (side = +1 or -1) + station list of all junctions on each road
  type CutInterval = [number, number];
  const sideCutIntervals = new Map<string, { pos: CutInterval[]; neg: CutInterval[] }>();
  const getSideCuts = (roadId: string) => {
    let rec = sideCutIntervals.get(roadId);
    if (!rec) {
      rec = { pos: [], neg: [] };
      sideCutIntervals.set(roadId, rec);
    }
    return rec;
  };
  const addSideCut = (roadId: string, side: number, s0: number, s1: number) => {
    const rec = getSideCuts(roadId);
    const lo = Math.min(s0, s1);
    const hi = Math.max(s0, s1);
    if (hi - lo < 0.05) return;
    (side > 0 ? rec.pos : rec.neg).push([lo, hi]);
  };

  interface JunctionArm {
    roadId: string;
    pr: ProcessedRoad;
    sp: RoadSpline;
    sAtJunction: number;
    signAlongRoad: 1 | -1;
    dir: [number, number];
    theta: number;
    hw: number;
    sw: number;
    hasRed: boolean;
    y: number;
    maxSafeCut: number;
    cutRight: number; // +theta side tangency distance from sAtJunction
    cutLeft: number;  // -theta side tangency distance from sAtJunction
  }
  interface ResolvedJunction {
    x: number;
    z: number;
    arms: JunctionArm[];
    isDuishanWG: boolean;
  }

  const resolvedJunctions: ResolvedJunction[] = [];
  const roadJunctionStations = new Map<string, number[]>();

  for (const cl of topoClusters) {
    if (Math.hypot(cl.x + 40.16, cl.z - 20.32) < 25.0) continue; // Central Roundabout (siteWorks.ts)
    if (isInsideAnyWater(cl.x, cl.z) || isNearBridge(cl.x, cl.z, 1.5)) continue;
    if (Math.hypot(cl.x - 248.1, cl.z - 510.9) < 35.0) continue; // South Gate plaza
    if (Math.hypot(cl.x - 200.8, cl.z - 289.2) < 44.0) continue; // Admin crescent plaza
    if (!isLegacyCampus && isInsideWestGateThroat(cl.x, cl.z)) continue;

    const rawArms: JunctionArm[] = [];
    for (const rid of cl.roadIds) {
      const sp = roadSplines.get(rid);
      if (!sp) continue;
      const hit = closestStationOnSpline(sp, cl.x, cl.z);
      if (hit.dist > sp.pr.effWidth * 0.8 + 2.4) continue;
      const sJ = hit.s;
      const pJ = sampleSplineAt(sp, sJ).pt;

      const pushArm = (sign: 1 | -1) => {
        const avail = sign > 0 ? sp.totalLen - sJ : sJ;
        if (avail < 2.2) return;
        const probeS = Math.max(0, Math.min(sp.totalLen, sJ + sign * Math.min(4.0, avail)));
        const pFar = sampleSplineAt(sp, probeS).pt;
        const dx = pFar[0] - pJ[0];
        const dz = pFar[1] - pJ[1];
        const L = Math.hypot(dx, dz);
        if (L < 0.2) return;
        const dir: [number, number] = [dx / L, dz / L];
        rawArms.push({
          roadId: rid,
          pr: sp.pr,
          sp,
          sAtJunction: sJ,
          signAlongRoad: sign,
          dir,
          theta: Math.atan2(dir[1], dir[0]),
          hw: sp.pr.effWidth * 0.5,
          sw: sp.pr.swWidth,
          hasRed: sp.pr.hasRedBrickTrim,
          y: sp.pr.y,
          maxSafeCut: Math.max(0.5, avail - 0.15),
          cutRight: 0,
          cutLeft: 0,
        });
      };
      pushArm(1);
      pushArm(-1);

      let arr = roadJunctionStations.get(rid);
      if (!arr) {
        arr = [];
        roadJunctionStations.set(rid, arr);
      }
      arr.push(sJ);
    }

    if (rawArms.length < 2) continue;
    rawArms.sort((a, b) => a.theta - b.theta);
    // Deduplicate nearly collinear overlapping stubs (< 15 deg), keeping wider/higher-tier arm
    const arms: JunctionArm[] = [];
    for (const arm of rawArms) {
      const dupIdx = arms.findIndex((existing) => {
        let diff = Math.abs(existing.theta - arm.theta);
        if (diff > Math.PI) diff = 2 * Math.PI - diff;
        return diff < (15 * Math.PI) / 180;
      });
      if (dupIdx >= 0) {
        if (arm.hw > arms[dupIdx].hw) arms[dupIdx] = arm;
      } else {
        arms.push(arm);
      }
    }
    if (arms.length < 2) continue;
    arms.sort((a, b) => a.theta - b.theta);
    resolvedJunctions.push({
      x: cl.x,
      z: cl.z,
      arms,
      isDuishanWG: !isLegacyCampus && isInsideWestGateDuishanSpan(cl.x, cl.z),
    });
  }

  // Clamp each arm's maxSafeCut so neighboring junctions (e.g., J29 & J65 only 7.4m apart) NEVER overlap!
  for (const rj of resolvedJunctions) {
    for (const arm of rj.arms) {
      const stList = roadJunctionStations.get(arm.roadId) || [];
      let nearest = Infinity;
      for (const sOther of stList) {
        const diff = (sOther - arm.sAtJunction) * arm.signAlongRoad;
        if (diff > 1.5 && diff < nearest) nearest = diff;
      }
      if (nearest < Infinity) {
        arm.maxSafeCut = Math.min(arm.maxSafeCut, Math.max(0.6, nearest * 0.48));
      }
    }
  }

  // Emit smooth circular fillet curbs, curved red-brick trims, fan granite sidewalks & draped unified junction asphalt!
  const TAU = Math.PI * 2;
  const pushDrapedJunctionPolygon = (ring: [number, number][], yLevel: number, acc: MeshAccumulator) => {
    const cleaned = cleanPolygonRing(ring, 0.08);
    if (cleaned.length < 3) return;
    const oriented = ensureAreaSignXZ(cleaned, true);
    if (!hasSelfIntersection(oriented)) {
      const geo = gradedPolygon([oriented], 2.0, 8.0);
      const pos = geo.getAttribute('position');
      const uv = geo.getAttribute('uv');
      const idx = geo.getIndex();
      if (pos && uv && idx && idx.count > 0) {
        const base = acc.pos.length / 3;
        for (let i = 0; i < pos.count; i++) {
          acc.pos.push(pos.getX(i), yLevel, pos.getZ(i));
          acc.uvs.push(uv.getX(i), uv.getY(i));
        }
        for (let i = 0; i < idx.count; i++) {
          acc.idx.push(base + idx.getX(i));
        }
        geo.dispose();
        return;
      }
      geo.dispose();
    }
    // Safe fallback: triangulate flat ring with ShapeUtils if nearly self-touching
    const shape = makeShape(oriented);
    if (!shape) return;
    const tris = THREE.ShapeUtils.triangulateShape(
      oriented.map(([x, z]) => new THREE.Vector2(x, -z)),
      [],
    );
    const base = acc.pos.length / 3;
    for (const [x, z] of oriented) {
      acc.pos.push(x, yLevel, z);
      acc.uvs.push(x / 8.0, z / 8.0);
    }
    for (const [a, b, c] of tris) {
      acc.idx.push(base + a, base + b, base + c);
    }
  };

  for (const rj of resolvedJunctions) {
    const { arms, isDuishanWG } = rj;
    const targetSw = isDuishanWG ? duishanSwAcc : sidewalkAcc;
    const targetCurb = isDuishanWG ? duishanCurbAcc : curb3DAcc;
    const targetJunc = isDuishanWG ? duishanJuncAcc : junctionAsphaltAcc;
    const maxArmY = Math.max(...arms.map((a) => a.y));
    const juncY = maxArmY + 0.0038;
    const curbW = 0.16;
    const brickW = 0.30;

    interface SectorFillet {
      isStraightThrough: boolean;
      arcFromAToB: [number, number][]; // starts on Arm A (+theta edge), ends on Arm B (-theta edge)
    }
    const sectors: SectorFillet[] = [];

    for (let k = 0; k < arms.length; k++) {
      const A = arms[k];
      const B = arms[(k + 1) % arms.length];
      let dTheta = (B.theta - A.theta + TAU) % TAU;
      if (dTheta < 1e-4) dTheta = TAU;

      // Case 1: Straight / nearly-straight non-branch side (e.g. opposite side of a T-junction!).
      // DO NOT cut curb, red brick, sidewalk, or white edge line on this side!
      const isThroughSameRoad = A.roadId === B.roadId && dTheta >= (150 * Math.PI) / 180 && dTheta <= (210 * Math.PI) / 180;
      const isCollinearJoin = dTheta >= (164 * Math.PI) / 180 && dTheta <= (196 * Math.PI) / 180;
      if (isThroughSameRoad || isCollinearJoin) {
        sectors.push({ isStraightThrough: true, arcFromAToB: [] });
        continue;
      }

      // Case 2: Genuine turning corner between Arm A (+theta side) and Arm B (-theta side)
      const sideOnRoadA = A.signAlongRoad;
      const sideOnRoadB = -B.signAlongRoad;
      const clampedD = Math.max((20 * Math.PI) / 180, Math.min((160 * Math.PI) / 180, dTheta));
      const sinD = Math.sin(clampedD);
      const cosD = Math.cos(clampedD);
      const sCorner = (B.hw + A.hw * cosD) / sinD;
      const tCorner = (A.hw + B.hw * cosD) / sinD;

      const cotHalf = 1.0 / Math.tan(clampedD * 0.5);
      const baseR = Math.max(2.5, Math.min(4.0, 0.65 * Math.min(A.hw, B.hw) + 1.55));
      const maxRA = Math.max(0.15, (A.maxSafeCut - Math.max(0, sCorner)) / Math.max(0.22, cotHalf));
      const maxRB = Math.max(0.15, (B.maxSafeCut - Math.max(0, tCorner)) / Math.max(0.22, cotHalf));
      const maxRAcute = 5.4 / Math.max(0.22, cotHalf);
      const R = Math.max(0.25, Math.min(baseR, maxRA, maxRB, maxRAcute));

      const sTan = Math.max(0.35, Math.min(A.maxSafeCut, sCorner + R * cotHalf));
      const tTan = Math.max(0.35, Math.min(B.maxSafeCut, tCorner + R * cotHalf));
      A.cutRight = Math.max(A.cutRight, sTan);
      B.cutLeft = Math.max(B.cutLeft, tTan);

      // Cut ONLY the branch-facing side of Road A and Road B — NEVER the opposite side!
      const sA_tan = Math.max(0, Math.min(A.sp.totalLen, A.sAtJunction + A.signAlongRoad * sTan));
      const sB_tan = Math.max(0, Math.min(B.sp.totalLen, B.sAtJunction + B.signAlongRoad * tTan));
      addSideCut(A.roadId, sideOnRoadA, A.sAtJunction, sA_tan);
      addSideCut(B.roadId, sideOnRoadB, B.sAtJunction, sB_tan);

      // Exact tangency points on each road's actual smoothed centerline + outward edge normal
      const sampA = sampleSplineAt(A.sp, sA_tan);
      const uA: [number, number] = [sampA.tan[0] * A.signAlongRoad, sampA.tan[1] * A.signAlongRoad];
      const nA: [number, number] = [-uA[1], uA[0]]; // +theta outward normal of Arm A
      const pStart: [number, number] = [sampA.pt[0] + nA[0] * A.hw, sampA.pt[1] + nA[1] * A.hw];

      const sampB = sampleSplineAt(B.sp, sB_tan);
      const uB: [number, number] = [sampB.tan[0] * B.signAlongRoad, sampB.tan[1] * B.signAlongRoad];
      const nB: [number, number] = [uB[1], -uB[0]]; // -theta outward normal of Arm B
      const pEnd: [number, number] = [sampB.pt[0] + nB[0] * B.hw, sampB.pt[1] + nB[1] * B.hw];

      // Fillet circle center (exact perpendicular offset average); if two close junctions clamp one arm tightly
      // so the perpendicular centers diverge, fall back cleanly to a tangent-exact quadratic Bezier corner (0 pinch!).
      const cAx = pStart[0] + nA[0] * R;
      const cAz = pStart[1] + nA[1] * R;
      const cBx = pEnd[0] + nB[0] * R;
      const cBz = pEnd[1] + nB[1] * R;
      const centerDrift = Math.hypot(cAx - cBx, cAz - cBz);
      const useBezierFallback = R < 0.9 || centerDrift > R * 0.35;

      const N_ARC = 10;
      const arcAB: [number, number][] = [];
      const arcOutAB: [number, number][] = [];
      const arcSwAB: number[] = [];

      if (useBezierFallback) {
        // Intersect inward tangent rays pStart - t1*uA and pEnd - t2*uB for exact C1-tangent control point V
        const det = uA[0] * uB[1] - uA[1] * uB[0];
        let vx = 0.5 * (pStart[0] + pEnd[0]);
        let vz = 0.5 * (pStart[1] + pEnd[1]);
        if (Math.abs(det) > 0.08) {
          const dx = pEnd[0] - pStart[0];
          const dz = pEnd[1] - pStart[1];
          const t1 = (dx * (-uB[1]) - dz * (-uB[0])) / (-det);
          const chord = Math.hypot(dx, dz);
          if (t1 > 0.05 && t1 < chord * 1.4) {
            vx = pStart[0] - uA[0] * t1;
            vz = pStart[1] - uA[1] * t1;
          }
        }
        for (let s = 0; s <= N_ARC; s++) {
          const f = s / N_ARC;
          const om = 1 - f;
          const px = om * om * pStart[0] + 2 * om * f * vx + f * f * pEnd[0];
          const pz = om * om * pStart[1] + 2 * om * f * vz + f * f * pEnd[1];
          arcAB.push([px, pz]);
          if (s === 0) arcOutAB.push(nA);
          else if (s === N_ARC) arcOutAB.push(nB);
          else {
            // Derivative along pStart -> pEnd; outward normal is to the LEFT (-theta) of pStart->pEnd = (dz, -dx)
            const tx = 2 * om * (vx - pStart[0]) + 2 * f * (pEnd[0] - vx);
            const tz = 2 * om * (vz - pStart[1]) + 2 * f * (pEnd[1] - vz);
            const tl = Math.hypot(tx, tz) || 1;
            arcOutAB.push([tz / tl, -tx / tl]);
          }
          arcSwAB.push(A.sw + (B.sw - A.sw) * f);
        }
      } else {
        const cx = 0.5 * (cAx + cBx);
        const cz = 0.5 * (cAz + cBz);
        const rStart = Math.hypot(pStart[0] - cx, pStart[1] - cz) || R;
        const rEnd = Math.hypot(pEnd[0] - cx, pEnd[1] - cz) || R;
        const angStart = Math.atan2(pStart[1] - cz, pStart[0] - cx);
        const angEnd = Math.atan2(pEnd[1] - cz, pEnd[0] - cx);
        let angDelta = angEnd - angStart;
        while (angDelta > Math.PI) angDelta -= TAU;
        while (angDelta < -Math.PI) angDelta += TAU;

        for (let s = 0; s <= N_ARC; s++) {
          const f = s / N_ARC;
          if (s === 0) {
            arcAB.push(pStart);
            arcOutAB.push(nA);
          } else if (s === N_ARC) {
            arcAB.push(pEnd);
            arcOutAB.push(nB);
          } else {
            const ang = angStart + angDelta * f;
            const rad = rStart + (rEnd - rStart) * f;
            const px = cx + Math.cos(ang) * rad;
            const pz = cz + Math.sin(ang) * rad;
            arcAB.push([px, pz]);
            arcOutAB.push([-Math.cos(ang), -Math.sin(ang)]);
          }
          arcSwAB.push(A.sw + (B.sw - A.sw) * f);
        }
      }

      sectors.push({ isStraightThrough: false, arcFromAToB: arcAB });

      // Emit curved 3D granite curbstone + curved red-brick trim + curved fan granite sidewalk!
      // Reverse order (pEnd -> pStart) so outward normal is strictly on the +theta (right) side -> +Y upward normals!
      const revPts = arcAB.slice().reverse();
      const revNorms = arcOutAB.slice().reverse();
      const revSw = arcSwAB.slice().reverse();
      const revDists: number[] = [0];
      for (let i = 1; i < revPts.length; i++) {
        revDists.push(revDists[i - 1] + Math.hypot(revPts[i][0] - revPts[i - 1][0], revPts[i][1] - revPts[i - 1][1]));
      }
      const midP = revPts[Math.floor(revPts.length / 2)];
      const skipCurb = isInsideAnyWater(midP[0], midP[1]) || isNearBridge(midP[0], midP[1], 1.5);
      if (!skipCurb && (A.sw > 0 || B.sw > 0)) {
        const cornerY = Math.max(A.y, B.y);
        append3DCurbBar(targetCurb, revPts, revNorms, revDists, 0, curbW, 0.012, cornerY + 0.085);
        const outerSwMidX = midP[0] + revNorms[Math.floor(revNorms.length / 2)][0] * (curbW + 0.6);
        const outerSwMidZ = midP[1] + revNorms[Math.floor(revNorms.length / 2)][1] * (curbW + 0.6);
        if (!isInsideAnyWater(outerSwMidX, outerSwMidZ)) {
          appendVariableFlatStrip(
            targetSw,
            revPts,
            revNorms,
            revDists,
            curbW * 0.8,
            revSw.map((w) => curbW + Math.max(0.65, w)),
            0.0455,
            2.4,
            2.4,
          );
          if ((A.hasRed || B.hasRed) && !isDuishanWG) {
            appendFlatSideStrip(
              brickTrimAcc,
              revPts,
              revNorms,
              revDists,
              curbW,
              curbW + brickW,
              0.0525,
              0.6,
              1.8,
            );
          }
        }
      }
    }

    // Ensure straight-through sides have matching cutback distance across their arm width for the asphalt patch
    for (let k = 0; k < arms.length; k++) {
      const arm = arms[k];
      const baseCut = Math.max(arm.cutLeft, arm.cutRight, arm.hw * 0.5 + 0.4);
      if (arm.cutLeft <= 0) arm.cutLeft = Math.min(arm.maxSafeCut, baseCut);
      if (arm.cutRight <= 0) arm.cutRight = Math.min(arm.maxSafeCut, baseCut);
    }

    // Build exact concave-fillet unified junction asphalt outer ring (ZERO circular discs!)
    const jRing: [number, number][] = [];
    for (let k = 0; k < arms.length; k++) {
      const A = arms[k];
      const B = arms[(k + 1) % arms.length];
      const sL = Math.max(0, Math.min(A.sp.totalLen, A.sAtJunction + A.signAlongRoad * A.cutLeft));
      const sampL = sampleSplineAt(A.sp, sL);
      const uL: [number, number] = [sampL.tan[0] * A.signAlongRoad, sampL.tan[1] * A.signAlongRoad];
      const nL: [number, number] = [uL[1], -uL[0]]; // -theta edge
      const pL: [number, number] = [sampL.pt[0] + nL[0] * A.hw, sampL.pt[1] + nL[1] * A.hw];

      const sR = Math.max(0, Math.min(A.sp.totalLen, A.sAtJunction + A.signAlongRoad * A.cutRight));
      const sampR = sampleSplineAt(A.sp, sR);
      const uR: [number, number] = [sampR.tan[0] * A.signAlongRoad, sampR.tan[1] * A.signAlongRoad];
      const nR: [number, number] = [-uR[1], uR[0]]; // +theta edge
      const pR: [number, number] = [sampR.pt[0] + nR[0] * A.hw, sampR.pt[1] + nR[1] * A.hw];

      jRing.push(pL, pR);

      const sec = sectors[k];
      if (!sec.isStraightThrough && sec.arcFromAToB.length > 2) {
        for (let m = 1; m < sec.arcFromAToB.length - 1; m++) {
          jRing.push(sec.arcFromAToB[m]);
        }
      } else if (sec.isStraightThrough && A.roadId === B.roadId) {
        // Sample along the continuous non-branch edge so asphalt hugs slightly curved through-roads!
        const sStart = sR;
        const sEnd = Math.max(0, Math.min(B.sp.totalLen, B.sAtJunction + B.signAlongRoad * B.cutLeft));
        const steps = Math.max(2, Math.ceil(Math.abs(sEnd - sStart) / 2.0));
        for (let m = 1; m < steps; m++) {
          const sm = sStart + ((sEnd - sStart) * m) / steps;
          const spm = sampleSplineAt(A.sp, sm);
          const um: [number, number] = [spm.tan[0] * A.signAlongRoad, spm.tan[1] * A.signAlongRoad];
          const nm: [number, number] = [-um[1], um[0]];
          jRing.push([spm.pt[0] + nm[0] * A.hw, spm.pt[1] + nm[1] * A.hw]);
        }
      }
    }
    pushDrapedJunctionPolygon(jRing, juncY, targetJunc);
  }

  const grates:THREE.Matrix4[]=[], covers:THREE.Matrix4[]=[];
  const emitSideInfrastructure = (
    pr: ProcessedRoad,
    pts: [number, number][],
    tagDuishanOverlay: boolean,
  ) => {
    if (!pr.isVehicular || pr.raw.bridge || pr.swWidth <= 0 || pts.length < 2) return;

    const spFull = roadSplines.get(pr.raw.id);
    const cutsRec = sideCutIntervals.get(pr.raw.id);

    // Collect exact station breakpoints (every <= 1.8m plus every exact fillet tangency station on both sides!)
    const segCum: number[] = [0];
    for (let i = 1; i < pts.length; i++) {
      segCum.push(segCum[i - 1] + Math.hypot(pts[i][0] - pts[i - 1][0], pts[i][1] - pts[i - 1][1]));
    }
    const segTotal = segCum[segCum.length - 1];
    if (segTotal < 0.2) return;

    // Map local segment stations to full-road arc station `sGlobal` (handles West Gate split segments accurately!)
    const globalStartS = spFull ? closestStationOnSpline(spFull, pts[0][0], pts[0][1]).s : 0;
    const stationSet = new Set<number>([0, segTotal]);
    for (let i = 0; i < pts.length - 1; i++) {
      const a = segCum[i];
      const b = segCum[i + 1];
      const nSub = Math.max(1, Math.ceil((b - a) / 1.8));
      for (let s = 1; s < nSub; s++) stationSet.add(a + ((b - a) * s) / nSub);
      stationSet.add(b);
    }
    if (cutsRec) {
      for (const arr of [cutsRec.pos, cutsRec.neg]) {
        for (const [c0, c1] of arr) {
          for (const gS of [c0, c1]) {
            const locS = gS - globalStartS;
            if (locS > 0.05 && locS < segTotal - 0.05) {
              stationSet.add(locS);
            }
          }
        }
      }
    }
    const rawStations = [...stationSet].sort((a, b) => a - b);
    const stations: number[] = [];
    for (const s of rawStations) {
      if (stations.length === 0 || s - stations[stations.length - 1] > 0.04) stations.push(s);
    }
    if (stations[stations.length - 1] < segTotal - 0.01) stations.push(segTotal);

    const sampleLocal = (s: number): [number, number] => {
      let lo = 0;
      let hi = segCum.length - 2;
      while (lo < hi) {
        const mid = (lo + hi + 1) >> 1;
        if (segCum[mid] <= s) lo = mid;
        else hi = mid - 1;
      }
      const len = Math.max(1e-6, segCum[lo + 1] - segCum[lo]);
      const t = Math.max(0, Math.min(1, (s - segCum[lo]) / len));
      return [
        pts[lo][0] + (pts[lo + 1][0] - pts[lo][0]) * t,
        pts[lo][1] + (pts[lo + 1][1] - pts[lo][1]) * t,
      ];
    };

    const dense: [number, number][] = stations.map(sampleLocal);
    const dists = stations;
    const norms: [number, number][] = [];
    for (let i = 0; i < dense.length; i++) {
      const cur = dense[i];
      let px: number;
      let pz: number;
      if (i === 0) {
        const dx = dense[1][0] - cur[0];
        const dz = dense[1][1] - cur[1];
        const len = Math.hypot(dx, dz) || 1;
        px = -dz / len;
        pz = dx / len;
      } else if (i === dense.length - 1) {
        const dx = cur[0] - dense[i - 1][0];
        const dz = cur[1] - dense[i - 1][1];
        const len = Math.hypot(dx, dz) || 1;
        px = -dz / len;
        pz = dx / len;
      } else {
        const ax = cur[0] - dense[i - 1][0];
        const az = cur[1] - dense[i - 1][1];
        const la = Math.hypot(ax, az) || 1;
        const n0x = -az / la;
        const n0z = ax / la;
        const bx = dense[i + 1][0] - cur[0];
        const bz = dense[i + 1][1] - cur[1];
        const lb = Math.hypot(bx, bz) || 1;
        const n1x = -bz / lb;
        const n1z = bx / lb;
        let mx = n0x + n1x;
        let mz = n0z + n1z;
        const ml = Math.hypot(mx, mz);
        if (ml < 1e-4) {
          px = n0x;
          pz = n0z;
        } else {
          mx /= ml;
          mz /= ml;
          const dot = Math.max(0.65, mx * n0x + mz * n0z);
          const miter = Math.min(1.38, 1.0 / dot);
          px = mx * miter;
          pz = mz * miter;
        }
      }
      norms.push([px, pz]);
    }

    const hw = pr.effWidth * 0.5;
    const curbW = 0.16;
    const brickW = 0.30;
    const targetSw = tagDuishanOverlay ? duishanSwAcc : sidewalkAcc;
    const targetCurb = tagDuishanOverlay ? duishanCurbAcc : curb3DAcc;
    const curbYTop = pr.y + 0.085;
    const curbYBot = 0.012;

    const isMidInSideCut = (sMidGlobal: number, side: number): boolean => {
      if (!cutsRec) return false;
      const list = side > 0 ? cutsRec.pos : cutsRec.neg;
      for (const [c0, c1] of list) {
        if (sMidGlobal > c0 + 0.02 && sMidGlobal < c1 - 0.02) return true;
      }
      return false;
    };

    for (const side of [1, -1]) {
      // Evaluate segment-by-segment (midpoint between dense[i] and dense[i+1]) so exact cut endpoints match fillets!
      let runPts: [number, number][] = [];
      let runNorms: [number, number][] = [];
      let runDists: number[] = [];
      let runEmitSw = true;

      const flushRun = () => {
        if (runPts.length >= 2) {
          const runLen = runDists[runDists.length - 1] - runDists[0];
          if (runLen >= 0.30) {
            if (!isWhiteboxSite && !tagDuishanOverlay && pr.tier === 'campus_main' && runLen >= 16) {
              for (let station = runDists[0] + 12; station < runDists[0] + runLen - 5; station += 28) {
                const k = runDists.findIndex((s) => s >= station);
                if (k <= 0) continue;
                const [ax, az] = runPts[k - 1];
                const [bx, bz] = runPts[k];
                const angle = Math.atan2(bz - az, bx - ax);
                const u = Math.cos(angle);
                const v = Math.sin(angle);
                const t = station - runDists[k - 1];
                const x = ax + u * t;
                const z = az + v * t;
                if (
                  junctionPts.some(([a, b]) => Math.hypot(x - a, z - b) < 12) ||
                  isNearBridge(x, z, 10) ||
                  encroachesOtherVehicularRoad(x, z, pr.raw.id, 5) ||
                  Math.hypot(x + 40.16, z - 20.32) < 42 ||
                  Math.hypot(x - WG_OX, z - WG_OZ) < 45
                ) {
                  continue;
                }
                const place = (off: number) =>
                  new THREE.Matrix4().makeRotationY(-angle).setPosition(x - v * off, pr.y + 0.007, z + u * off);
                grates.push(place(side * (hw - 0.185)));
                if (side === 1 && grates.length % 4 === 1) covers.push(place(-hw * 0.43));
              }
            }
            // 1. Solid 3D Raised Granite Curbstone right along asphalt edge!
            append3DCurbBar(
              targetCurb,
              runPts,
              runNorms,
              runDists,
              side * hw,
              side * (hw + curbW),
              curbYBot,
              curbYTop,
            );
            // 2. Crisp Procedural Solid White Edge Line ONLY on surviving campus_main curb runs
            //    (100% continuous on T-junction non-branch sides, 100% broken at branch mouths!)
            if (pr.tier === 'campus_main' && !tagDuishanOverlay) {
              appendFlatSideStrip(
                markingAcc,
                runPts,
                runNorms,
                runDists,
                side * (hw - 0.22),
                side * (hw - 0.10),
                pr.y + 0.009,
                0.2,
                2.0,
              );
            }
            // 3. Fujian Granite Square-Paver Sidewalk cleanly outside the 3D curbstone (when dry)
            if (runEmitSw) {
              appendFlatSideStrip(
                targetSw,
                runPts,
                runNorms,
                runDists,
                side * (hw + curbW * 0.8),
                side * (hw + curbW + pr.swWidth),
                0.045 + (pr.roadIdx % 5) * 0.0006,
                2.4,
                2.4,
              );
              // 4. Restrained Muted Terracotta Brick Trim ONLY on Tier 1 campus_main, right behind curbstone!
              if (pr.hasRedBrickTrim && !tagDuishanOverlay) {
                appendFlatSideStrip(
                  brickTrimAcc,
                  runPts,
                  runNorms,
                  runDists,
                  side * (hw + curbW),
                  side * (hw + curbW + brickW),
                  0.052 + (pr.roadIdx % 5) * 0.0006,
                  0.6,
                  1.8,
                );
              }
            }
          }
        }
        runPts = [];
        runNorms = [];
        runDists = [];
      };

      for (let i = 0; i < dense.length - 1; i++) {
        const sMid = 0.5 * (dists[i] + dists[i + 1]);
        const sMidGlobal = globalStartS + sMid;
        const cx = 0.5 * (dense[i][0] + dense[i + 1][0]);
        const cz = 0.5 * (dense[i][1] + dense[i + 1][1]);
        const nx = 0.5 * (norms[i][0] + norms[i + 1][0]);
        const nz = 0.5 * (norms[i][1] + norms[i + 1][1]);
        const nl = Math.hypot(nx, nz) || 1;
        const unx = nx / nl;
        const unz = nz / nl;

        const sx = cx + unx * (side * (hw + 0.18));
        const sz = cz + unz * (side * (hw + 0.18));
        const outerProbeX = cx + unx * (side * (hw + curbW + pr.swWidth * 0.7));
        const outerProbeZ = cz + unz * (side * (hw + curbW + pr.swWidth * 0.7));

        // V9.5 Mechatronics SE frontage (0029_D.JPG): open NW-side Bowwen Rd curb/sidewalk seamlessly
        let inMechatronicsSEOpening = false;
        if (!isLegacyCampus && pr.raw.id === 'way_412581717') {
          const mdx = sx - 72.85;
          const mdz = sz + 96.23;
          const mu = mdx * 0.7416 + mdz * -0.6709;
          const mn = mdx * 0.6709 + mdz * 0.7416;
          if (mn > 12.0 && mn < 20.5 && ((mu >= 0.8 && mu <= 6.8) || (mu >= 32.5 && mu <= 54.5) || (mu >= 65.0 && mu <= 77.5))) {
            inMechatronicsSEOpening = true;
          }
        }

        // Strict per-side junction cut test (NEVER bleeds to opposite side of T-junction!)
        const inCut = isMidInSideCut(sMidGlobal, side);
        const curbBlocked =
          inCut ||
          isNearBridge(sx, sz, 1.55) ||
          isInsideAnyWater(sx, sz) ||
          Math.hypot(sx - 248.1, sz - 510.9) < 35.0 || // South Gate V4 twin basin plaza
          Math.hypot(sx - 200.8, sz - 289.2) < 44.0 || // Admin Tower crescent granite plaza
          inMechatronicsSEOpening ||
          (!isLegacyCampus && isInsideWestGateThroat(sx, sz));

        const swDry = !isInsideAnyWater(outerProbeX, outerProbeZ);

        if (curbBlocked) {
          flushRun();
        } else {
          if (runPts.length > 0 && runEmitSw !== swDry) {
            flushRun();
          }
          runEmitSw = swDry;
          if (runPts.length === 0) {
            runPts.push(dense[i]);
            runNorms.push(norms[i]);
            runDists.push(dists[i]);
          }
          runPts.push(dense[i + 1]);
          runNorms.push(norms[i + 1]);
          runDists.push(dists[i + 1]);
        }
      }
      flushRun();
    }
  };

  for (const pr of processedRoads) {
    const emitAsphaltSegments = (segments: [number, number][][], tagDuishanOverlay = false) => {
      for (const pts of segments) {
        if (pts.length < 2) continue;
        emitSideInfrastructure(pr, pts, tagDuishanOverlay);
        const vScale = pr.tier === 'walkway' ? 2.4 : Math.max(pr.effWidth * 1.45, 7.5);
        const mesh = createRoadRibbon(pts, pr.effWidth, pr.y, pr.mat, vScale);
        if (mesh) {
          if (tagDuishanOverlay) mesh.userData.westGateDuishanOverlay = true;
          scene.add(mesh);
        }
      }
    };

    if (!isLegacyCampus && !pr.raw.bridge) {
      if (pr.raw.id === 'way_289975915') {
        const { outside, inside } = splitPolylineByPredicate(pr.points, isInsideWestGateDuishanSpan);
        emitAsphaltSegments(outside, false);
        emitAsphaltSegments(inside, true);
        continue;
      }
      if (pr.points.some(([px, pz]) => Math.hypot(px - WG_OX, pz - WG_OZ) < 95)) {
        const { outside } = splitPolylineByPredicate(pr.points, isInsideWestGateThroat);
        emitAsphaltSegments(outside, false);
        continue;
      }
    }

    emitAsphaltSegments([pr.points], false);
  }

  // Recesses and raised ribs share the same footprint and material response.
  for(const [list,round] of [[grates,false],[covers,true]] as const) {
    if(!list.length)continue;
    const canvas=document.createElement('canvas');
    canvas.width=canvas.height=256;
    const ctx=canvas.getContext('2d')!;
    ctx.fillStyle='#363431';ctx.fillRect(0,0,256,256);
    ctx.strokeStyle='#686158';ctx.lineWidth=6;
    if(round){
      for(const r of [51,103,119]){ctx.beginPath();ctx.arc(128,128,r,0,Math.PI*2);ctx.stroke();}
      for(let i=0;i<24;i++){
        const a=i*Math.PI/12;
        ctx.beginPath();ctx.moveTo(128+Math.cos(a)*55,128+Math.sin(a)*55);
        ctx.lineTo(128+Math.cos(a)*98,128+Math.sin(a)*98);ctx.stroke();
      }
    }else{
      ctx.strokeRect(6,8,244,240);
      for(let i=0;i<12;i++)for(let j=0;j<2;j++){
        ctx.fillStyle='#151515';ctx.fillRect(15+i*19,22+j*112,11,99);
        ctx.fillStyle='#766f62';ctx.fillRect(26+i*19,22+j*112,3,99);
      }
    }
    const map=new THREE.CanvasTexture(canvas);map.colorSpace=THREE.SRGBColorSpace;
    const geo=round?new THREE.CircleGeometry(.325,32):new THREE.PlaneGeometry(.69,.29);
    geo.rotateX(-Math.PI/2);
    const metal=new THREE.MeshStandardMaterial({map,bumpMap:map,bumpScale:.022,roughness:.63,metalness:.58,
      polygonOffset:true,polygonOffsetFactor:.12,polygonOffsetUnits:.12});
    const inst=new THREE.InstancedMesh(geo,metal,list.length);
    inst.name=round?'Inspection covers':'Curb inlets';
    list.forEach((matrix,i)=>inst.setMatrixAt(i,groundMatrix(matrix)));
    inst.receiveShadow=true;
    scene.add(inst);
  }

  // Finalize merged 3D curbstones, granite sidewalks, muted terracotta trim & unified draped junction asphalt!
  const swMesh = finalizeAccumMesh(sidewalkAcc, mats.sidewalkGranite, false, true);
  if (swMesh) scene.add(swMesh);
  const brickMesh = finalizeAccumMesh(brickTrimAcc, mats.sidewalkRedBrickTrim, false, true);
  if (brickMesh) scene.add(brickMesh);
  const curbMesh = finalizeAccumMesh(curb3DAcc, mats.curbStone3D, true, true);
  if (curbMesh) scene.add(curbMesh);
  const juncMesh = finalizeAccumMesh(junctionAsphaltAcc, mats.asphaltJunction, false, true);
  if (juncMesh) scene.add(juncMesh);

  const duishanSwMesh = finalizeAccumMesh(duishanSwAcc, mats.sidewalkGranite, false, true);
  if (duishanSwMesh) {
    duishanSwMesh.userData.westGateDuishanOverlay = true;
    scene.add(duishanSwMesh);
  }
  const duishanCurbMesh = finalizeAccumMesh(duishanCurbAcc, mats.curbStone3D, true, true);
  if (duishanCurbMesh) {
    duishanCurbMesh.userData.westGateDuishanOverlay = true;
    scene.add(duishanCurbMesh);
  }
  const duishanJuncMesh = finalizeAccumMesh(duishanJuncAcc, mats.asphaltJunction, false, true);
  if (duishanJuncMesh) {
    duishanJuncMesh.userData.westGateDuishanOverlay = true;
    scene.add(duishanJuncMesh);
  }

  // Step 5E: Crisp Thermoplastic Zebra Crossings & Stop Lines at Key Tier 1 Bridgeheads & Main Junctions
  // (skipping V4-built crossings near Central Roundabout & West Gate so zero duplicate decals!)
  const pushZebraCrossing = (
    cx: number,
    cz: number,
    ux: number,
    uz: number,
    roadWidth: number,
    y: number,
  ) => {
    // Skip near Central Roundabout & West Gate where V4 GLBs already place zebra crossings
    if (Math.hypot(cx - (-40.16), cz - 20.32) < 34.0) return;
    if (Math.hypot(cx - WG_OX, cz - WG_OZ) < 42.0) return;
    if (isInsideAnyWater(cx, cz) || isNearBridge(cx, cz, 0.8)) return;

    const px = -uz;
    const pz = ux;
    const usableW = roadWidth - 0.7;
    const barW = 0.40;
    const nBars = Math.max(4, Math.floor(usableW / 0.82));
    const totalSpan = (nBars - 1) * 0.82;
    const halfLen = 1.45;

    const addRect = (lx0: number, lx1: number, across0: number, across1: number) => {
      const b = markingAcc.pos.length / 3;
      const p0x = cx + ux * lx0 + px * across0;
      const p0z = cz + uz * lx0 + pz * across0;
      const p1x = cx + ux * lx1 + px * across0;
      const p1z = cz + uz * lx1 + pz * across0;
      const p2x = cx + ux * lx1 + px * across1;
      const p2z = cz + uz * lx1 + pz * across1;
      const p3x = cx + ux * lx0 + px * across1;
      const p3z = cz + uz * lx0 + pz * across1;
      markingAcc.pos.push(
        p0x, y, p0z,
        p1x, y, p1z,
        p2x, y, p2z,
        p3x, y, p3z,
      );
      markingAcc.uvs.push(0, 0, 1, 0, 1, 1, 0, 1);
      markingAcc.idx.push(b, b + 2, b + 1, b, b + 3, b + 2);
    };

    for (let i = 0; i < nBars; i++) {
      const off = -totalSpan * 0.5 + i * 0.82;
      addRect(-halfLen, halfLen, off - barW * 0.5, off + barW * 0.5);
    }
    // Crisp stop-line bar 1.2m back from zebra stripes
    addRect(-halfLen - 1.35, -halfLen - 1.05, -usableW * 0.48, usableW * 0.48);
  };

  // Place clean zebra crossings at major bridgehead approaches (skip bridge_412581716 where hero_campus_grounds_v4.glb already builds crisp V4 crossings!)
  for (const br of bridges) {
    if (br.width < 6.0 || br.id === 'bridge_290127045' || br.id === 'bridge_412581716') continue;
    const dx = br.p1[0] - br.p0[0];
    const dz = br.p1[1] - br.p0[1];
    const len = Math.hypot(dx, dz) || 1;
    const ux = dx / len;
    const uz = dz / len;
    // Place 4.5m outside each bridgehead onto the approaching avenue
    pushZebraCrossing(br.p0[0] - ux * 4.5, br.p0[1] - uz * 4.5, ux, uz, Math.min(br.width, 5.8), .072);
    pushZebraCrossing(br.p1[0] + ux * 4.5, br.p1[1] + uz * 4.5, -ux, -uz, Math.min(br.width, 5.8), .072);
  }

  // V10.0 Crisp Thermoplastic Lane Directional Arrows & 18 Core Campus Junction Zebra Crossings
  // (merged directly into markingAcc -> ZERO extra DrawCalls, 100% terrain-draped via finalizeAccumMesh!)
  const pushDirectionalArrow = (
    cx: number,
    cz: number,
    fwdX: number,
    fwdZ: number,
    kind: 'straight' | 'straight_left' | 'straight_right',
    y: number,
  ) => {
    if (Math.hypot(cx + 40.16, cz - 20.32) < 34.0) return;
    if (Math.hypot(cx - WG_OX, cz - WG_OZ) < 42.0) return;
    if (isInsideAnyWater(cx, cz) || isNearBridge(cx, cz, 2.5)) return;
    const px = -fwdZ;
    const pz = fwdX;
    const emitQuad = (l0: number, l1: number, w0: number, w1: number) => {
      const b = markingAcc.pos.length / 3;
      markingAcc.pos.push(
        cx + fwdX * l0 + px * w0, y, cz + fwdZ * l0 + pz * w0,
        cx + fwdX * l1 + px * w0, y, cz + fwdZ * l1 + pz * w0,
        cx + fwdX * l1 + px * w1, y, cz + fwdZ * l1 + pz * w1,
        cx + fwdX * l0 + px * w1, y, cz + fwdZ * l0 + pz * w1,
      );
      markingAcc.uvs.push(0, 0, 1, 0, 1, 1, 0, 1);
      markingAcc.idx.push(b, b + 2, b + 1, b, b + 3, b + 2);
    };
    const emitTri = (
      a: [number, number],
      bPt: [number, number],
      cPt: [number, number],
    ) => {
      const b = markingAcc.pos.length / 3;
      markingAcc.pos.push(
        cx + fwdX * a[0] + px * a[1], y, cz + fwdZ * a[0] + pz * a[1],
        cx + fwdX * bPt[0] + px * bPt[1], y, cz + fwdZ * bPt[0] + pz * bPt[1],
        cx + fwdX * cPt[0] + px * cPt[1], y, cz + fwdZ * cPt[0] + pz * cPt[1],
      );
      markingAcc.uvs.push(0, 0, 1, 0, 0.5, 1);
      // Guarantee upward (+Y) normal in XZ regardless of triangle handedness
      const cross2 = (bPt[0] - a[0]) * (cPt[1] - a[1]) - (bPt[1] - a[1]) * (cPt[0] - a[0]);
      if (cross2 >= 0) markingAcc.idx.push(b, b + 2, b + 1);
      else markingAcc.idx.push(b, b + 1, b + 2);
    };
    // Straight shaft (length 2.8m, width 0.24m) + crisp arrowhead (length 1.15m, width 0.78m)
    emitQuad(-1.6, 1.15, -0.12, 0.12);
    emitTri([1.05, -0.39], [2.20, 0.0], [1.05, 0.39]);
    if (kind === 'straight_left' || kind === 'straight_right') {
      const sgn = kind === 'straight_right' ? 1 : -1;
      emitQuad(-0.15, 0.10, sgn * 0.10, sgn * 0.56);
      emitTri([0.30, sgn * 0.52], [-0.02, sgn * 0.94], [-0.34, sgn * 0.52]);
    }
  };

  // Select top 18 on-campus main avenue intersections (3+ arms with at least one campus_main arm)
  const coreJunctionCandidates = resolvedJunctions
    .filter((j) => {
      if (j.isDuishanWG) return false;
      if (j.arms.length < 3) return false;
      if (!pointInPolyXZ(j.x, j.z, cleanBoundary)) return false;
      if (!j.arms.some((a) => a.pr.raw.tier === 'campus_main')) return false;
      return true;
    })
    .sort((a, b) => {
      const score = (j: ResolvedJunction) =>
        j.arms.length * 10 + j.arms.filter((arm) => arm.pr.raw.tier === 'campus_main').length * 6;
      return score(b) - score(a);
    });

  const selectedCoreJunctions: ResolvedJunction[] = [];
  for (const cand of coreJunctionCandidates) {
    if (selectedCoreJunctions.some((s) => Math.hypot(s.x - cand.x, s.z - cand.z) < 22.0)) continue;
    selectedCoreJunctions.push(cand);
    if (selectedCoreJunctions.length >= 18) break;
  }

  for (const junc of selectedCoreJunctions) {
    for (const arm of junc.arms) {
      if (arm.pr.raw.tier !== 'campus_main' && arm.pr.raw.width < 4.2) continue;
      const cutDist = Math.max(arm.cutLeft, arm.cutRight);
      const zebraStation = arm.sAtJunction + arm.signAlongRoad * (cutDist + 2.6);
      if (zebraStation < 3.0 || zebraStation > arm.sp.totalLen - 3.0) continue;
      const zSample = sampleSplineAt(arm.sp, zebraStation);
      const zUx = zSample.tan[0] * arm.signAlongRoad;
      const zUz = zSample.tan[1] * arm.signAlongRoad;
      pushZebraCrossing(zSample.pt[0], zSample.pt[1], zUx, zUz, Math.min(arm.pr.effWidth, 5.4), arm.y + 0.011);

      // Emit crisp directional road arrow 10.5m upstream in the right-hand approaching lane!
      if (arm.pr.raw.tier === 'campus_main') {
        const arrowStation = arm.sAtJunction + arm.signAlongRoad * (cutDist + 10.5);
        if (arrowStation > 4.0 && arrowStation < arm.sp.totalLen - 4.0) {
          const aSample = sampleSplineAt(arm.sp, arrowStation);
          // Approaching direction points TOWARD the junction (-signAlongRoad * tan)
          const fwdX = -aSample.tan[0] * arm.signAlongRoad;
          const fwdZ = -aSample.tan[1] * arm.signAlongRoad;
          // Right-hand lane perpendicular vector in XZ (+Z south, +X east => right = (-fwdZ, fwdX))
          const rightX = -fwdZ;
          const rightZ = fwdX;
          const laneOff = Math.max(1.15, arm.hw * 0.48);
          const kind = junc.arms.length >= 4 ? 'straight_right' : 'straight';
          pushDirectionalArrow(
            aSample.pt[0] + rightX * laneOff,
            aSample.pt[1] + rightZ * laneOff,
            fwdX,
            fwdZ,
            kind,
            arm.y + 0.011,
          );
        }
      }
    }
  }
  const markingMesh = finalizeAccumMesh(markingAcc, mats.roadMarking, false, true);
  if (markingMesh) scene.add(markingMesh);

  // V7.3 Stone Bridge Balustrades + Deep Submerged Abutments & Piers + Boxue Road Signs
  buildStoneBridgeBalustradesAndAbutments(scene, data, mats);
  buildBoxueRoadSigns(scene, mats, isWhiteboxSite);

  // Legacy Admin Tower granite apron
  if (twinBasins && isLegacyCampus) {
    const plazaRing = new THREE.Mesh(new THREE.CircleGeometry(41.5, 48), mats.plazaGranite);
    plazaRing.rotation.x = -Math.PI / 2;
    plazaRing.position.set(200.8, 0.082, 289.2);
    plazaRing.receiveShadow = true;
    scene.add(plazaRing);

    const entryApron = new THREE.Mesh(new THREE.PlaneGeometry(32.0, 42.0), mats.plazaGranite);
    entryApron.rotation.x = -Math.PI / 2;
    entryApron.rotation.z = -0.22;
    entryApron.position.set(209.5, 0.086, 336.0);
    entryApron.receiveShadow = true;
    scene.add(entryApron);
  }

  // 6. Register on-campus building footprints for collision & clearance
  for (const b of data.buildings) {
    if (!b.inCampus) continue;
    buildingPolys.push(b.outer);
    if (b.category !== 'corridor_spine' && b.category !== 'gate_wing' && b.category !== 'admin_podium') {
      let minX = Infinity;
      let maxX = -Infinity;
      let minZ = Infinity;
      let maxZ = -Infinity;
      for (const [x, z] of b.outer) {
        if (x < minX) minX = x;
        if (x > maxX) maxX = x;
        if (z < minZ) minZ = z;
        if (z > maxZ) maxZ = z;
      }
      colliders.push({ minX, maxX, minZ, maxZ, poly: b.outer });
    }
  }

  // 7. Curated warm architectural dusk/night uplighting positions
  const nightAccentPositions: [number, number, number][] = [
    [248.1, 14, 510.9],
    [228.0, 5.5, 476.0],
    [200.8, 24, 300.0],
    [200.8, 96, 289.2],
    [171.5, 16, 8.0],
    [-306.9, 14, -18.0],
    [-92.0, 9.5, 118.0],
    [-108.0, 4.5, 198.0],
    [352.0, 18.0, -427.0],
    [282.0, 7.5, 574.0],
  ];

  // 8. Two-way traffic curves along rebuilt GIS 集美大道 dual carriageways
  const jimeiPathA: THREE.Vector3[] = [];
  const jimeiPathB: THREE.Vector3[] = [];
  const jimeiNEStart = new THREE.Vector3(-768, 0.178, -54);
  const jimeiNEEnd = new THREE.Vector3(557, 0.178, 769);
  const jimeiSWStart = new THREE.Vector3(560, 0.178, 853.5);
  const jimeiSWEnd = new THREE.Vector3(-775, 0.178, 24.7);
  for (let i = 0; i <= 12; i++) {
    const t = i / 12;
    jimeiPathA.push(jimeiNEStart.clone().lerp(jimeiNEEnd, t));
    jimeiPathB.push(jimeiSWStart.clone().lerp(jimeiSWEnd, t));
  }

  return {
    colliders,
    waterPolys,
    buildingPolys,
    nightAccentPositions: nightAccentPositions.map(([x,y,z])=>[x,y+getTerrainHeight(x,z),z]),
    jimeiPathA,
    jimeiPathB,
    fountainJets,
    southGateReflectors,
  };
}
