import * as THREE from 'three';
import { getTerrainHeight } from './terrainElevation';
import { lakeLayer } from './lakeReflection';
import type { CampusData } from '../types';
import type { BuiltCampusResult } from './campusBuilder';

// ============================================================================
// Geometry & Spatial Utilities (shared with campusPropsV10.ts)
// ============================================================================
export function mulberry32(seed: number): () => number {
  let a = seed >>> 0;
  return () => {
    a |= 0;
    a = (a + 0x6d2b79f5) | 0;
    let t = Math.imul(a ^ (a >>> 15), 1 | a);
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}

export function pointInPoly(x: number, z: number, poly: [number, number][]): boolean {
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

export function pointToSegDist(px: number, pz: number, x0: number, z0: number, x1: number, z1: number): number {
  const dx = x1 - x0;
  const dz = z1 - z0;
  const l2 = dx * dx + dz * dz;
  const t = l2 > 1e-9 ? Math.max(0, Math.min(1, ((px - x0) * dx + (pz - z0) * dz) / l2)) : 0;
  return Math.hypot(px - (x0 + t * dx), pz - (z0 + t * dz));
}

export function pointInPolyBuffered(x: number, z: number, poly: [number, number][], bufferM: number): boolean {
  if (pointInPoly(x, z, poly)) return true;
  if (bufferM <= 0) return false;
  for (let i = 0, j = poly.length - 1; i < poly.length; j = i++) {
    if (pointToSegDist(x, z, poly[j][0], poly[j][1], poly[i][0], poly[i][1]) < bufferM) {
      return true;
    }
  }
  return false;
}

// V7.2 Track B surveyed sports court polygons & buffer distances
const V72_COURT_EXCLUSIONS: {
  id: string;
  buffer: number;
  minX: number;
  maxX: number;
  minZ: number;
  maxZ: number;
  poly: [number, number][];
}[] = [
  {
    id: 'CG4_PhoenixSouth_8Basketball',
    buffer: 2.8,
    minX: 429.18,
    maxX: 512.79,
    minZ: 65.15,
    maxZ: 137.47,
    poly: [
      [429.18, 75.0],
      [504.64, 65.15],
      [512.79, 127.62],
      [437.33, 137.47],
    ],
  },
  {
    id: 'CG4_LinPlazaTennis_2Courts',
    buffer: 2.5,
    minX: -310.83,
    maxX: -260.34,
    minZ: -153.09,
    maxZ: -102.6,
    poly: [
      [-310.83, -126.5],
      [-284.24, -153.09],
      [-260.34, -129.19],
      [-286.93, -102.6],
    ],
  },
  {
    id: 'CG4_PhoenixEast_50mPool',
    buffer: 2.6,
    minX: 529.87,
    maxX: 581.15,
    minZ: -136.22,
    maxZ: -45.83,
    poly: [
      [529.87, -50.88],
      [540.46, -136.22],
      [581.15, -131.17],
      [570.55, -45.83],
    ],
  },
  {
    id: 'CG4_PhoenixEast_6BlueCourts_MiniFootball',
    buffer: 2.6,
    minX: 528.44,
    maxX: 612.18,
    minZ: -41.12,
    maxZ: 43.58,
    poly: [
      [531.74, 43.58],
      [528.44, -37.86],
      [608.88, -41.12],
      [612.18, 40.32],
    ],
  },
  {
    id: 'CG4_Central_14Courts_Strip',
    buffer: 2.6,
    minX: -23.27,
    maxX: 148.63,
    minZ: -20.68,
    maxZ: 157.31,
    poly: [
      [10.14, -20.68],
      [148.63, 125.69],
      [115.21, 157.31],
      [-23.27, 10.93],
    ],
  },
];

// V7.2 3.65 km campus perimeter granite+iron wall corridor
const V72_WALL_CORRIDOR_HALF_WIDTH = 2.3;
const V72_WALL_POLYLINE_XZ: [number, number][] = [
  [258.55, 577.65], [354.91, 498.3], [362.42, 462.9], [361.49, 440.39], [359.9, 405.87],
  [372.77, 343.83], [385.95, 305.44], [368.19, 231.59], [368.08, 219.84], [369.72, 198.6],
  [381.25, 174.9], [400.99, 159.38], [433.09, 147.94], [469.3, 139.76], [510.23, 135.07],
  [512.49, 67.66], [518.2, -92.69], [532.5, -180.0], [534.68, -180.0], [519.09, -188.05],
  [504.74, -194.25], [494.77, -202.3], [469.44, -201.46], [431.44, -211.7], [407.01, -244.04],
  [440.13, -280.71], [486.51, -300.12], [485.96, -356.72], [488.14, -382.6], [491.71, -404.7],
  [502.57, -423.57], [518.85, -439.21], [519.16, -445.34], [504.23, -462.86], [466.21, -526.21],
  [450.07, -534.7], [440.42, -534.16], [390.48, -523.65], [340.66, -480.93], [334.56, -488.34],
  [294.1, -512.46], [281.21, -523.93], [256.07, -530.86], [155.63, -576.15], [-535.78, 86.62],
  [258.55, 577.65],
];

const V72_WEST_GATE_RETURN_WINGS_XZ: [[number, number], [number, number]][] = [
  [[-183.85, -250.92], [-181.25, -246.75]],
  [[-223.55, -212.88], [-218.75, -209.25]],
];

const V72_WALL_GATE_OPENINGS_XZ: { cx: number; cz: number; r: number }[] = [
  { cx: 248.1, cz: 510.9, r: 68.0 },
  { cx: 259.45, cz: 576.15, r: 72.0 },
  { cx: -203.7, cz: -231.9, r: 27.5 },
  { cx: 485.0, cz: -346.0, r: 15.0 },
  { cx: 518.0, cz: 61.5, r: 12.0 },
];

interface BBoxPoly {
  minX: number;
  maxX: number;
  minZ: number;
  maxZ: number;
  poly: [number, number][];
}

function makeBBoxPoly(poly: [number, number][]): BBoxPoly {
  let minX = Infinity, maxX = -Infinity, minZ = Infinity, maxZ = -Infinity;
  for (const [x, z] of poly) {
    if (x < minX) minX = x;
    if (x > maxX) maxX = x;
    if (z < minZ) minZ = z;
    if (z > maxZ) maxZ = z;
  }
  return { minX, maxX, minZ, maxZ, poly };
}

/**
 * Authoritative V10.0 Spatial Exclusion & 6 Hero Sightline Checker.
 * Shared between campusFloraV10.ts and campusPropsV10.ts so trees, shrubs, streetlamps,
 * vehicles, and bikes obey the exact same non-encroachment and vista-protection rules.
 */
export class CampusExclusionChecker {
  private waterBoxes: BBoxPoly[];
  private buildingBoxes: BBoxPoly[];
  private pitchBoxes: BBoxPoly[];
  private trackBoxes: BBoxPoly[];
  private data: CampusData;
  private isFullV4: boolean;

  constructor(data: CampusData, built: BuiltCampusResult, isFullV4: boolean) {
    this.data = data;
    this.isFullV4 = isFullV4;
    this.waterBoxes = built.waterPolys.map(makeBBoxPoly);
    this.buildingBoxes = built.buildingPolys.map(makeBBoxPoly);
    this.pitchBoxes = data.pitches.map((p) => makeBBoxPoly(p.outer));
    this.trackBoxes = data.tracks.map((t) => makeBBoxPoly(t.outer));
  }

  public isInsideCampus(x: number, z: number): boolean {
    return pointInPoly(x, z, this.data.campusBoundary);
  }

  public isNearWater(x: number, z: number, bufferM = 3.5): boolean {
    for (const wb of this.waterBoxes) {
      if (x < wb.minX - bufferM || x > wb.maxX + bufferM || z < wb.minZ - bufferM || z > wb.maxZ + bufferM) continue;
      if (pointInPolyBuffered(x, z, wb.poly, bufferM)) return true;
    }
    for (const s of this.data.streams || []) {
      const clear = s.width * 0.55 + bufferM;
      for (let i = 0; i < s.points.length - 1; i++) {
        if (pointToSegDist(x, z, s.points[i][0], s.points[i][1], s.points[i + 1][0], s.points[i + 1][1]) < clear) {
          return true;
        }
      }
    }
    return false;
  }

  public isNearBuilding(x: number, z: number, bufferM = 1.5): boolean {
    for (const bb of this.buildingBoxes) {
      if (x < bb.minX - bufferM || x > bb.maxX + bufferM || z < bb.minZ - bufferM || z > bb.maxZ + bufferM) continue;
      if (pointInPolyBuffered(x, z, bb.poly, bufferM)) return true;
    }
    return false;
  }

  public isNearRoad(x: number, z: number, extraMargin = 1.2, includeWalkways = false): boolean {
    for (const rd of this.data.roads) {
      if (!includeWalkways && rd.tier === 'walkway') continue;
      const sideWalkAllowance =
        rd.tier === 'campus_main' ? 1.85 : rd.tier === 'campus_branch' ? 1.2 : rd.tier === 'walkway' ? 0.25 : 2.1;
      const cr = rd.width * 0.5 + sideWalkAllowance + extraMargin;
      for (let i = 0; i < rd.points.length - 1; i++) {
        const [x0, z0] = rd.points[i];
        const [x1, z1] = rd.points[i + 1];
        const minX = (x0 < x1 ? x0 : x1) - cr;
        const maxX = (x0 > x1 ? x0 : x1) + cr;
        if (x < minX || x > maxX) continue;
        const minZ = (z0 < z1 ? z0 : z1) - cr;
        const maxZ = (z0 > z1 ? z0 : z1) + cr;
        if (z < minZ || z > maxZ) continue;
        if (pointToSegDist(x, z, x0, z0, x1, z1) < cr) return true;
      }
    }
    return false;
  }

  public isNearBridge(x: number, z: number, bufferM = 7.0): boolean {
    for (const br of this.data.bridges || []) {
      const [x0, z0] = br.p0;
      const [x1, z1] = br.p1;
      if (pointToSegDist(x, z, x0, z0, x1, z1) < br.width * 0.65 + bufferM) return true;
      if (Math.hypot(x - x0, z - z0) < bufferM + 2.5 || Math.hypot(x - x1, z - z1) < bufferM + 2.5) return true;
    }
    return false;
  }

  public isNearSportsOrWall(x: number, z: number, courtExtra = 0): boolean {
    for (const p of this.pitchBoxes) {
      const b = 2.5 + courtExtra;
      if (x >= p.minX - b && x <= p.maxX + b && z >= p.minZ - b && z <= p.maxZ + b && pointInPolyBuffered(x, z, p.poly, b)) {
        return true;
      }
    }
    for (const tr of this.trackBoxes) {
      const b = 2.5 + courtExtra;
      if (x >= tr.minX - b && x <= tr.maxX + b && z >= tr.minZ - b && z <= tr.maxZ + b && pointInPolyBuffered(x, z, tr.poly, b)) {
        return true;
      }
    }
    for (const c of V72_COURT_EXCLUSIONS) {
      const b = c.buffer + courtExtra;
      if (x >= c.minX - b && x <= c.maxX + b && z >= c.minZ - b && z <= c.maxZ + b && pointInPolyBuffered(x, z, c.poly, b)) {
        return true;
      }
    }
    // 400m NE Athletics Stadium + north bleacher
    if (x >= 362.0 && x <= 492.0 && z >= -536.0 && z <= -334.0) {
      if (pointToSegDist(x, z, 426.7, -468.5, 426.7, -396.5) < 62.5 + courtExtra) return true;
      if (x >= 397.0 && x <= 461.0 && z >= -533.0 && z <= -509.0) return true;
    }
    // Perimeter wall & West Gate return wings
    for (const [p0, p1] of V72_WEST_GATE_RETURN_WINGS_XZ) {
      if (pointToSegDist(x, z, p0[0], p0[1], p1[0], p1[1]) < V72_WALL_CORRIDOR_HALF_WIDTH) return true;
    }
    let inGateOpening = false;
    for (const g of V72_WALL_GATE_OPENINGS_XZ) {
      if (Math.hypot(x - g.cx, z - g.cz) < g.r) {
        inGateOpening = true;
        break;
      }
    }
    if (!inGateOpening) {
      for (let i = 0; i < V72_WALL_POLYLINE_XZ.length - 1; i++) {
        const [x0, z0] = V72_WALL_POLYLINE_XZ[i];
        const [x1, z1] = V72_WALL_POLYLINE_XZ[i + 1];
        const minX = (x0 < x1 ? x0 : x1) - V72_WALL_CORRIDOR_HALF_WIDTH;
        const maxX = (x0 > x1 ? x0 : x1) + V72_WALL_CORRIDOR_HALF_WIDTH;
        if (x < minX || x > maxX) continue;
        const minZ = (z0 < z1 ? z0 : z1) - V72_WALL_CORRIDOR_HALF_WIDTH;
        const maxZ = (z0 > z1 ? z0 : z1) + V72_WALL_CORRIDOR_HALF_WIDTH;
        if (z < minZ || z > maxZ) continue;
        if (pointToSegDist(x, z, x0, z0, x1, z1) < V72_WALL_CORRIDOR_HALF_WIDTH) return true;
      }
    }
    return false;
  }

  /**
   * 6 Core Hero Landmark 100% Clear Sightline Corridors (plus V5/V6/V7 grounds additions).
   * Returns the violated sightline name if blocked, or null if 100% clear.
   */
  public getHeroSightlineViolation(x: number, z: number, allowLowShrub = false): string | null {
    // 1. South Gate Liao Chengzhi plaque, twin mirror pools & framing axis toward Admin Tower
    {
      const dx = x - 248.1;
      const dy = 510.9 - z;
      const across = dx * Math.cos(0.568848) - dy * Math.sin(0.568848);
      const depth = dx * Math.sin(0.568848) + dy * Math.cos(0.568848);
      if (Math.hypot(x - 248.1, z - 510.9) < (allowLowShrub ? 42 : 49)) return 'south_gate_plaza';
      if (Math.abs(across) < (allowLowShrub ? 32 : 36) && depth > -70 && depth < 36) return 'south_gate_plaque_front';
      if (depth > 22 && depth < 236 && Math.abs(across) < (allowLowShrub ? 19 : 22)) return 'south_gate_admin_axis';
    }
    // 2. Admin Tower (博士帽) front facade & radial crescent granite plaza
    if (Math.hypot(x - 200.8, z - 289.2) < (allowLowShrub ? 54 : 62)) return 'admin_tower_plaza';
    // 3. Zheng Nianjin Library front SW facade, stepped lawn courtyard & plaza bridge sightline
    if (Math.hypot(x - 150.0, z - 6.0) < (allowLowShrub ? 34 : 44)) return 'library_front_bridge';
    if (Math.hypot(x - 138.0, z - 46.0) < (allowLowShrub ? 24 : 32)) return 'library_front_vista';
    if (x > 106 && x < 194 && z > -32 && z < 54) return 'library_sw_facade';
    // 4. West Gate plaque & Motto Screen Wall (会通中外 并育德才)
    if (Math.hypot(x + 200.0, z + 228.0) < 35.0) return 'west_gate_plaza';
    if (Math.hypot(x + 190.0, z + 218.0) < 19.0) return 'west_gate_motto';
    if (Math.hypot(x + 234.0, z + 262.0) < 26.0) return 'west_gate_approach';
    // 5. Mechatronics SW 4-column grand stairs + SE 15-step CS College grand stairs & garage ramp
    if (Math.hypot(x + 22.0, z + 138.0) < (allowLowShrub ? 20 : 26)) return 'mechatronics_sw_stairs';
    {
      // Rotated frame aligned with Mechatronics SE facade (center ~102, -118)
      const dx = x - 102.0;
      const dz = z - (-118.0);
      const u = dx * 0.742 + dz * (-0.670);
      const v = dx * 0.670 + dz * 0.742;
      if (Math.abs(u) < (allowLowShrub ? 26 : 32) && v > -16 && v < 24) return 'mechatronics_se_stairs';
    }
    // 6. Phoenix Canteen South 33-step grand ramp/stairs & Phoenix Dorm 1# Student Affairs Hall
    if (pointToSegDist(x, z, 412.0, 34.0, 448.0, 70.0) < (allowLowShrub ? 15 : 22)) return 'phoenix_33step_stairs';
    if (x >= 436.0 && x <= 463.0 && z >= -14.0 && z <= 38.0) return 'phoenix_dorm1_hall';
    // Additional V5/V6/V7 architectural plazas & additions
    if (this.isFullV4) {
      // Central Roundabout (R=25.5m)
      if (Math.hypot(x + 40.16, z - 20.32) < 25.5) return 'central_roundabout';
      // Wang Yuanxing front plaza
      if (Math.hypot(x + 307.0, z + 24.0) < (allowLowShrub ? 28 : 36)) return 'wangyuanxing_plaza';
      // Lin Plaza front flower beds & canopy
      if (x >= -207 && x <= -161 && z >= -212 && z <= -162) return 'lin_plaza_front';
      // Fanhua atrium & east terrace
      if (x > -66 && x < -26 && z > -288 && z < -246) return 'fanhua_east_terrace';
      if (pointInPoly(x, z, [[-116, -284], [-67, -326], [-26, -282], [-34, -246], [-76, -220], [-118, -264]])) {
        return 'fanhua_atrium';
      }
      if (Math.hypot(x - 56.6, z + 131.5) < 40.0) return 'mechatronics_courtyards';
      // Citong stele & Yuxiu Qiaoyuan red gate
      if (x >= 246.0 && x <= 282.0 && z >= -104.0 && z <= -70.0) return 'citong_stele';
      // Active East Gate (Phoenix / Snack street)
      if (Math.hypot(x - 518.0, z - 61.5) < 16.0) return 'east_gate_phoenix';
      // Teaching C-G 8K additions (D-west & 4 red-roof lecture halls)
      {
        const bx = x;
        const by = -z;
        const dx = bx - (-347.09);
        const dy = by - (-37.83);
        const yaw = -0.5603840564748011;
        const c = Math.cos(-yaw);
        const s = Math.sin(-yaw);
        const u = dx * c - dy * s;
        const v = dx * s + dy * c;
        if (u > 270.5 && u < 301.5 && v > 88.5 && v < 133.5) return 'cg_dwest';
        if (v > 115.5 && v < 142.5) {
          if ((u > 84.5 && u < 104.5) || (u > 190.0 && u < 211.5) || (u > 296.5 && u < 318.5) || (u > 403.5 && u < 418.0)) {
            return 'cg_lecture_halls';
          }
        }
      }
      // Central 14-court strip frame
      {
        const dx = x - 4.85;
        const dz = z + 21.18;
        const ax = 93.35 - 4.85;
        const az = 72.36 + 21.18;
        const al = Math.hypot(ax, az);
        const ux = ax / al, uz = az / al;
        const nx = -uz, nz = ux;
        const u = dx * ux + dz * uz;
        const v = dx * nx + dz * nz;
        if (u > 3.5 && u < 154.5 && v > 2.0 && v < 43.0) return 'central_14courts_a';
        if (u > 151.0 && u < 206.0 && v > -3.5 && v < 33.0) return 'central_14courts_b';
      }
    }
    return null;
  }

  public isClearForTree(x: number, z: number, waterBuf = 3.5, roadBuf = 1.25, bldBuf = 1.65): boolean {
    if (Math.abs(x) > 740 || Math.abs(z) > 720) return false;
    if (this.getHeroSightlineViolation(x, z, false) !== null) return false;
    if (this.isNearWater(x, z, waterBuf)) return false;
    if (this.isNearBuilding(x, z, bldBuf)) return false;
    if (this.isNearSportsOrWall(x, z, 0)) return false;
    if (this.isNearBridge(x, z, 7.0)) return false;
    if (this.isNearRoad(x, z, roadBuf, false)) return false;
    return true;
  }

  public isClearForShrub(x: number, z: number): boolean {
    if (Math.abs(x) > 680 || Math.abs(z) > 680) return false;
    if (this.getHeroSightlineViolation(x, z, true) !== null) return false;
    if (this.isNearWater(x, z, 2.2)) return false;
    if (this.isNearBuilding(x, z, 0.95)) return false;
    if (this.isNearSportsOrWall(x, z, -0.4)) return false;
    if (this.isNearBridge(x, z, 5.2)) return false;
    if (this.isNearRoad(x, z, 0.55, false)) return false;
    return true;
  }
}

// ============================================================================
// Pure Procedural Multi-Attribute BufferGeometry Merger & Organic Sculptors
// ============================================================================
interface PartGeo {
  geo: THREE.BufferGeometry;
  leafParam?: [number, number]; // [crownHeight 0..1, swayWeight 0..1]
  vertexTint?: [number, number, number];
}

function mergeProceduralParts(parts: PartGeo[], withLeafAttr: boolean, withColorAttr: boolean): THREE.BufferGeometry {
  let totalVerts = 0;
  const expanded: {
    g: THREE.BufferGeometry;
    lp: [number, number];
    vt: [number, number, number];
  }[] = [];

  for (const p of parts) {
    const g = p.geo.index ? p.geo.toNonIndexed() : p.geo.clone();
    if (!g.attributes.normal) g.computeVertexNormals();
    totalVerts += g.attributes.position.count;
    expanded.push({
      g,
      lp: p.leafParam ?? [0.5, 0.0],
      vt: p.vertexTint ?? [1, 1, 1],
    });
  }

  const pos = new Float32Array(totalVerts * 3);
  const norm = new Float32Array(totalVerts * 3);
  const leafParam = withLeafAttr ? new Float32Array(totalVerts * 2) : null;
  const colors = withColorAttr ? new Float32Array(totalVerts * 3) : null;

  let offset = 0;
  for (const { g, lp, vt } of expanded) {
    const pAttr = g.attributes.position as THREE.BufferAttribute;
    const nAttr = g.attributes.normal as THREE.BufferAttribute;
    const cAttr = g.attributes.color as THREE.BufferAttribute | undefined;
    const lAttr = g.attributes.aLeafParam as THREE.BufferAttribute | undefined;
    const count = pAttr.count;

    for (let i = 0; i < count; i++) {
      const i3 = (offset + i) * 3;
      pos[i3] = pAttr.getX(i);
      pos[i3 + 1] = pAttr.getY(i);
      pos[i3 + 2] = pAttr.getZ(i);
      norm[i3] = nAttr.getX(i);
      norm[i3 + 1] = nAttr.getY(i);
      norm[i3 + 2] = nAttr.getZ(i);
      if (leafParam) {
        const i2 = (offset + i) * 2;
        leafParam[i2] = lAttr ? lAttr.getX(i) : lp[0];
        leafParam[i2 + 1] = lAttr ? lAttr.getY(i) : lp[1];
      }
      if (colors) {
        colors[i3] = (cAttr ? cAttr.getX(i) : 1) * vt[0];
        colors[i3 + 1] = (cAttr ? cAttr.getY(i) : 1) * vt[1];
        colors[i3 + 2] = (cAttr ? cAttr.getZ(i) : 1) * vt[2];
      }
    }
    offset += count;
    g.dispose();
  }

  const out = new THREE.BufferGeometry();
  out.setAttribute('position', new THREE.BufferAttribute(pos, 3));
  out.setAttribute('normal', new THREE.BufferAttribute(norm, 3));
  if (leafParam) out.setAttribute('aLeafParam', new THREE.BufferAttribute(leafParam, 2));
  if (colors) out.setAttribute('color', new THREE.BufferAttribute(colors, 3));
  out.computeBoundingSphere();
  return out;
}

/**
 * Builds an organically ruffled leaf-bough cluster with ArchViz spherical-blended normals
 * so overlapping boughs light as a plush, soft volumetric tree crown instead of harsh spheres.
 */
function makeOrganicLeafCluster(
  cx: number,
  cy: number,
  cz: number,
  rx: number,
  ry: number,
  rz: number,
  seed: number,
  crownCenterY: number,
  crownHalfH: number,
  detail = 1,
): THREE.BufferGeometry {
  // Use INDEXED SphereGeometry so computeVertexNormals() yields silky-smooth volumetric
  // normals (ZERO flat triangular facets!), then convert to non-indexed for merging.
  const g = detail > 0
    ? new THREE.SphereGeometry(1.0, 9, 7)
    : new THREE.SphereGeometry(1.0, 7, 5);
  const pos = g.attributes.position as THREE.BufferAttribute;
  const leafAttr = new Float32Array(pos.count * 2);
  const v = new THREE.Vector3();

  for (let i = 0; i < pos.count; i++) {
    v.fromBufferAttribute(pos, i);
    // Multi-frequency organic ruffling for natural leafy bough silhouette
    const n1 = Math.sin(v.x * 4.3 + seed * 1.7) * Math.cos(v.y * 3.9 - seed * 2.3) * Math.sin(v.z * 4.7 + seed);
    const n2 = Math.cos(v.x * 7.8 - v.z * 6.2 + seed * 3.1) * 0.45;
    const disp = 1.0 + n1 * 0.24 + n2 * 0.11;
    const wx = cx + v.x * rx * disp;
    const wy = cy + v.y * ry * disp;
    const wz = cz + v.z * rz * disp;
    pos.setXYZ(i, wx, wy, wz);

    const hNorm = THREE.MathUtils.clamp((wy - (crownCenterY - crownHalfH)) / Math.max(0.5, crownHalfH * 2.0), 0, 1);
    const radial = Math.min(1, Math.hypot(wx, wz) / Math.max(1.5, Math.max(rx, rz) * 2.4));
    leafAttr[i * 2] = hNorm;
    leafAttr[i * 2 + 1] = 0.35 + 0.65 * Math.max(hNorm * 0.6, radial);
  }
  g.computeVertexNormals();

  // Blend smooth local bough normal with overall crown upward-radial normal (ArchViz plush lighting trick!)
  const norm = g.attributes.normal as THREE.BufferAttribute;
  const radialN = new THREE.Vector3();
  const localN = new THREE.Vector3();
  for (let i = 0; i < pos.count; i++) {
    localN.fromBufferAttribute(norm, i);
    radialN.set(pos.getX(i), (pos.getY(i) - crownCenterY) * 1.15 + 0.62, pos.getZ(i)).normalize();
    localN.lerp(radialN, 0.56).normalize();
    norm.setXYZ(i, localN.x, localN.y, localN.z);
  }
  g.setAttribute('aLeafParam', new THREE.BufferAttribute(leafAttr, 2));
  return g.toNonIndexed();
}

function makeTaperedBranch(
  p0: THREE.Vector3,
  p1: THREE.Vector3,
  r0: number,
  r1: number,
  radialSegs = 6,
): THREE.BufferGeometry {
  const dir = new THREE.Vector3().subVectors(p1, p0);
  const len = dir.length();
  const g = new THREE.CylinderGeometry(r1, r0, len, radialSegs, 1, false);
  g.translate(0, len * 0.5, 0);
  const q = new THREE.Quaternion().setFromUnitVectors(new THREE.Vector3(0, 1, 0), dir.clone().normalize());
  g.applyQuaternion(q);
  g.translate(p0.x, p0.y, p0.z);
  return g;
}

// ============================================================================
// 6 HQU Xiamen Campus Signature Tree & Shrub Prototypes
// ============================================================================

/** 1. 大王椰 / Royal Palm (spindle pale-gray trunk + green crownshaft + 14 arched pinnate fronds) */
function buildRoyalPalmPrototype() {
  const trunkParts: PartGeo[] = [];
  // Spindle-swollen ringed trunk (y = -0.35 -> 8.2m)
  const rings: [number, number][] = [
    [-0.35, 0.34], [0.5, 0.28], [2.0, 0.31], [3.8, 0.35], [5.6, 0.29], [7.2, 0.22], [8.1, 0.20],
  ];
  for (let i = 0; i < rings.length - 1; i++) {
    const [y0, r0] = rings[i];
    const [y1, r1] = rings[i + 1];
    const seg = new THREE.CylinderGeometry(r1, r0, y1 - y0, 8, 1);
    seg.translate(0, (y0 + y1) * 0.5, 0);
    trunkParts.push({ geo: seg, vertexTint: [0.56, 0.54, 0.50] });
  }
  // Smooth emerald-green crownshaft (y = 8.05 -> 9.45m)
  const shaft = new THREE.CylinderGeometry(0.20, 0.25, 1.50, 8, 1);
  shaft.translate(0, 8.78, 0);
  trunkParts.push({ geo: shaft, vertexTint: [0.22, 0.48, 0.20] });

  // 16 Lush Arched Feathery Pinnate Fronds (3 tiers: 4 upright, 6 spreading, 6 arching downward)
  const frondParts: PartGeo[] = [];
  const crownY = 9.38;
  const tiers = [
    { count: 4, pitchStart: 0.92, droop: 0.55, len: 2.85, width: 1.24, yOff: 0.34, tint: [1.08, 1.14, 0.92] as [number, number, number] },
    { count: 6, pitchStart: 0.50, droop: 0.88, len: 3.55, width: 1.42, yOff: 0.08, tint: [0.94, 1.02, 0.84] as [number, number, number] },
    { count: 6, pitchStart: 0.14, droop: 1.28, len: 3.75, width: 1.48, yOff: -0.18, tint: [0.78, 0.88, 0.72] as [number, number, number] },
  ];

  for (let ti = 0; ti < tiers.length; ti++) {
    const tier = tiers[ti];
    for (let f = 0; f < tier.count; f++) {
      const yaw = (f / tier.count) * Math.PI * 2 + ti * 0.39;
      const segs = 6;
      const pos: number[] = [];
      const norm: number[] = [];
      const lp: number[] = [];
      const col: number[] = [];

      const spinePt = (t: number): THREE.Vector3 => {
        const r = t * tier.len;
        const y = crownY + tier.yOff + Math.sin(tier.pitchStart) * r - tier.droop * t * t * 1.45;
        return new THREE.Vector3(Math.cos(yaw) * r, y, Math.sin(yaw) * r);
      };
      const sideDir = new THREE.Vector3(-Math.sin(yaw), 0, Math.cos(yaw));

      for (let s = 0; s < segs; s++) {
        const t0 = s / segs;
        const t1 = (s + 1) / segs;
        const p0 = spinePt(t0);
        const p1 = spinePt(t1);
        const w0 = Math.sin(Math.pow(t0, 0.65) * Math.PI) * tier.width * 0.5 + 0.05;
        const w1 = Math.sin(Math.pow(t1, 0.65) * Math.PI) * tier.width * 0.5 + 0.03;
        const vDrop0 = -w0 * 0.32;
        const vDrop1 = -w1 * 0.34;

        for (const side of [-1, 1]) {
          const a = p0.clone();
          const b = p1.clone();
          const c = p1.clone().addScaledVector(sideDir, side * w1);
          c.y += vDrop1;
          const d = p0.clone().addScaledVector(sideDir, side * w0);
          d.y += vDrop0;

          const tri = side > 0 ? [a, b, c, a, c, d] : [a, c, b, a, d, c];
          const tn = new THREE.Vector3(Math.cos(yaw) * 0.25, 0.92, Math.sin(yaw) * 0.25).normalize();
          for (const pt of tri) {
            pos.push(pt.x, pt.y, pt.z);
            norm.push(tn.x, tn.y, tn.z);
            const hVal = THREE.MathUtils.clamp((pt.y - (crownY - 1.5)) / 3.2, 0.15, 1.0);
            lp.push(hVal, 0.35 + 0.65 * Math.min(1, Math.hypot(pt.x, pt.z) / tier.len));
            col.push(tier.tint[0], tier.tint[1], tier.tint[2]);
          }
        }
      }
      const fg = new THREE.BufferGeometry();
      fg.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3));
      fg.setAttribute('normal', new THREE.Float32BufferAttribute(norm, 3));
      fg.setAttribute('aLeafParam', new THREE.Float32BufferAttribute(lp, 2));
      fg.setAttribute('color', new THREE.Float32BufferAttribute(col, 3));
      frondParts.push({ geo: fg });
    }
  }

  return {
    trunkGeo: mergeProceduralParts(trunkParts, false, true),
    canopyGeo: mergeProceduralParts(frondParts, true, true),
  };
}

/** 2. 高大香樟 / 大榕树行道树 (forked trunk w/ whitewash attribute + 6-tier lush sculpted crown, ~10.8m base height) */
function buildCamphorBanyanPrototype() {
  const trunkParts: PartGeo[] = [];
  // Flared root base + main trunk (y = -0.35 -> 3.6m)
  trunkParts.push({ geo: makeTaperedBranch(new THREE.Vector3(0, -0.35, 0), new THREE.Vector3(0.05, 1.4, -0.04), 0.42, 0.29, 7) });
  trunkParts.push({ geo: makeTaperedBranch(new THREE.Vector3(0.05, 1.35, -0.04), new THREE.Vector3(-0.04, 3.65, 0.06), 0.29, 0.23, 7) });

  // 4 primary forked limbs spreading into canopy
  const limbs: [THREE.Vector3, THREE.Vector3, number, number][] = [
    [new THREE.Vector3(-0.04, 3.4, 0.05), new THREE.Vector3(1.55, 6.1, 0.85), 0.19, 0.09],
    [new THREE.Vector3(-0.04, 3.5, 0.05), new THREE.Vector3(-1.45, 6.2, 0.95), 0.18, 0.09],
    [new THREE.Vector3(-0.04, 3.55, 0.05), new THREE.Vector3(0.35, 6.5, -1.55), 0.18, 0.09],
    [new THREE.Vector3(-0.04, 3.6, 0.05), new THREE.Vector3(-0.75, 6.8, -0.85), 0.16, 0.08],
  ];
  for (const [a, b, r0, r1] of limbs) {
    trunkParts.push({ geo: makeTaperedBranch(a, b, r0, r1, 5) });
  }

  // 16 organically ruffled multi-tier canopy boughs (5–7 visual tiers, rich deep-to-bright layering)
  const canopyParts: PartGeo[] = [];
  const clusters: [number, number, number, number, number, number, [number, number, number]][] = [
    // Lower skirt boughs (darker cool emerald)
    [2.15, 5.45, 1.15, 1.65, 1.15, 1.55, [0.76, 0.84, 0.74]],
    [-2.05, 5.55, 1.25, 1.60, 1.15, 1.50, [0.78, 0.86, 0.75]],
    [0.55, 5.50, -2.15, 1.70, 1.18, 1.60, [0.74, 0.82, 0.73]],
    [-1.75, 5.75, -1.45, 1.55, 1.15, 1.55, [0.76, 0.85, 0.75]],
    [1.85, 5.80, -1.25, 1.50, 1.12, 1.55, [0.78, 0.87, 0.76]],
    // Mid-tier plush boughs
    [1.60, 7.10, 0.95, 1.95, 1.45, 1.85, [0.92, 0.98, 0.86]],
    [-1.65, 7.25, 0.90, 1.90, 1.45, 1.80, [0.94, 1.00, 0.88]],
    [0.15, 7.20, -1.65, 1.95, 1.50, 1.85, [0.90, 0.97, 0.86]],
    [-0.95, 7.45, -1.10, 1.85, 1.45, 1.75, [0.93, 0.99, 0.87]],
    [0.35, 7.15, 1.75, 1.80, 1.38, 1.75, [0.95, 1.01, 0.88]],
    // Upper sunlit dome tiers
    [0.85, 8.65, 0.45, 1.85, 1.38, 1.75, [1.06, 1.10, 0.92]],
    [-0.90, 8.75, 0.35, 1.80, 1.35, 1.70, [1.04, 1.08, 0.90]],
    [0.05, 8.85, -0.85, 1.75, 1.35, 1.70, [1.05, 1.09, 0.92]],
    [0.05, 9.75, 0.05, 1.65, 1.25, 1.60, [1.14, 1.16, 0.94]],
    [-0.55, 9.45, 0.65, 1.35, 1.05, 1.30, [1.12, 1.14, 0.93]],
    [0.65, 9.40, -0.45, 1.30, 1.00, 1.30, [1.10, 1.13, 0.92]],
  ];
  clusters.forEach(([cx, cy, cz, rx, ry, rz, tint], idx) => {
    canopyParts.push({
      geo: makeOrganicLeafCluster(cx, cy, cz, rx, ry, rz, 11 + idx * 3.7, 7.5, 3.3, 1),
      vertexTint: tint,
    });
  });

  return {
    trunkGeo: mergeProceduralParts(trunkParts, false, false),
    canopyGeo: mergeProceduralParts(canopyParts, true, true),
  };
}

/** 3. 华大标志凤凰木 / Phoenix Flamboyant (wide umbrella crown + fiery crimson-orange blossom clusters) */
function buildPhoenixFlamboyantPrototype() {
  const trunkParts: PartGeo[] = [];
  trunkParts.push({ geo: makeTaperedBranch(new THREE.Vector3(0, -0.35, 0), new THREE.Vector3(0.08, 2.75, 0.05), 0.38, 0.25, 7) });
  const spreadLimbs: [THREE.Vector3, THREE.Vector3][] = [
    [new THREE.Vector3(0.08, 2.6, 0.05), new THREE.Vector3(2.4, 5.1, 1.2)],
    [new THREE.Vector3(0.08, 2.65, 0.05), new THREE.Vector3(-2.3, 5.2, 1.4)],
    [new THREE.Vector3(0.08, 2.65, 0.05), new THREE.Vector3(0.6, 5.3, -2.5)],
    [new THREE.Vector3(0.08, 2.7, 0.05), new THREE.Vector3(-1.8, 5.2, -1.9)],
    [new THREE.Vector3(0.08, 2.7, 0.05), new THREE.Vector3(2.0, 5.0, -1.6)],
  ];
  for (const [a, b] of spreadLimbs) {
    trunkParts.push({ geo: makeTaperedBranch(a, b, 0.16, 0.07, 5) });
  }

  // Umbrella wide fern-green under-canopy + fiery scarlet-vermilion blossom tufts on top!
  const canopyParts: PartGeo[] = [];
  const greenPads: [number, number, number, number, number, number][] = [
    [0.0, 5.8, 0.0, 2.9, 1.05, 2.8],
    [2.7, 5.5, 1.3, 2.1, 0.85, 2.0],
    [-2.5, 5.6, 1.4, 2.1, 0.85, 2.0],
    [0.6, 5.7, -2.7, 2.1, 0.88, 2.0],
    [-2.0, 5.6, -2.0, 2.0, 0.85, 2.0],
    [2.2, 5.5, -1.7, 1.9, 0.82, 1.9],
  ];
  greenPads.forEach(([cx, cy, cz, rx, ry, rz], idx) => {
    canopyParts.push({
      geo: makeOrganicLeafCluster(cx, cy, cz, rx, ry, rz, 41 + idx * 5.1, 6.2, 2.0, 1),
      vertexTint: [0.36, 0.62, 0.28],
    });
  });

  // Fiery vermilion / crimson Phoenix flower clusters crowning the umbrella
  const flowerPuffs: [number, number, number, number, number, number, [number, number, number]][] = [
    [0.2, 6.85, 0.1, 2.15, 0.78, 2.05, [1.28, 0.34, 0.16]],
    [2.5, 6.25, 1.1, 1.65, 0.68, 1.60, [1.34, 0.38, 0.18]],
    [-2.2, 6.35, 1.2, 1.65, 0.68, 1.60, [1.25, 0.30, 0.15]],
    [0.5, 6.45, -2.3, 1.60, 0.65, 1.55, [1.32, 0.40, 0.18]],
    [-1.7, 6.35, -1.7, 1.55, 0.65, 1.50, [1.26, 0.32, 0.16]],
    [1.9, 6.20, -1.5, 1.50, 0.62, 1.45, [1.35, 0.42, 0.20]],
    [-0.6, 7.25, -0.3, 1.45, 0.62, 1.40, [1.38, 0.44, 0.20]],
  ];
  flowerPuffs.forEach(([cx, cy, cz, rx, ry, rz, tint], idx) => {
    canopyParts.push({
      geo: makeOrganicLeafCluster(cx, cy, cz, rx, ry, rz, 73 + idx * 4.3, 6.4, 2.0, 1),
      vertexTint: tint,
    });
  });

  return {
    trunkGeo: mergeProceduralParts(trunkParts, false, false),
    canopyGeo: mergeProceduralParts(canopyParts, true, true),
  };
}

/** 4. 暖橙 / 粉花异木棉点缀树 (graceful tall ornamental tree tinted per-instance pink or warm amber) */
function buildAutumnSilkFlossPrototype() {
  const trunkParts: PartGeo[] = [];
  trunkParts.push({ geo: makeTaperedBranch(new THREE.Vector3(0, -0.35, 0), new THREE.Vector3(0.04, 3.2, -0.02), 0.30, 0.18, 6) });
  for (let i = 0; i < 3; i++) {
    const a = (i / 3) * Math.PI * 2 + 0.5;
    trunkParts.push({
      geo: makeTaperedBranch(
        new THREE.Vector3(0.04, 3.05, -0.02),
        new THREE.Vector3(Math.cos(a) * 1.15, 5.4, Math.sin(a) * 1.15),
        0.13,
        0.06,
        5,
      ),
    });
  }

  const canopyParts: PartGeo[] = [];
  const puffs: [number, number, number, number, number, number, [number, number, number]][] = [
    [0.0, 6.2, 0.0, 2.05, 1.35, 2.0, [0.96, 0.96, 0.96]],
    [1.45, 5.65, 0.85, 1.45, 1.05, 1.4, [0.88, 0.86, 0.88]],
    [-1.40, 5.75, 0.90, 1.40, 1.05, 1.4, [0.90, 0.88, 0.90]],
    [0.20, 5.70, -1.55, 1.45, 1.05, 1.4, [0.87, 0.86, 0.88]],
    [-1.15, 5.85, -1.05, 1.35, 1.00, 1.35, [0.92, 0.90, 0.92]],
    [0.65, 7.35, 0.35, 1.45, 1.15, 1.40, [1.06, 1.05, 1.04]],
    [-0.65, 7.45, -0.25, 1.40, 1.15, 1.35, [1.08, 1.06, 1.05]],
    [0.0, 8.25, 0.05, 1.20, 1.00, 1.18, [1.14, 1.12, 1.10]],
  ];
  puffs.forEach(([cx, cy, cz, rx, ry, rz, tint], idx) => {
    canopyParts.push({
      geo: makeOrganicLeafCluster(cx, cy, cz, rx, ry, rz, 107 + idx * 3.9, 6.6, 2.6, 1),
      vertexTint: tint,
    });
  });

  return {
    trunkGeo: mergeProceduralParts(trunkParts, false, false),
    canopyGeo: mergeProceduralParts(canopyParts, true, true),
  };
}

/** 5. 滨水垂柳 / Weeping Willow (gracefully leaning trunk + cascading elongated leafy curtains) */
function buildWeepingWillowPrototype() {
  const trunkParts: PartGeo[] = [];
  trunkParts.push({ geo: makeTaperedBranch(new THREE.Vector3(0, -0.4, 0), new THREE.Vector3(0.45, 2.6, 0.15), 0.32, 0.21, 6) });
  trunkParts.push({ geo: makeTaperedBranch(new THREE.Vector3(0.45, 2.5, 0.15), new THREE.Vector3(0.95, 5.1, 0.35), 0.20, 0.10, 5) });
  trunkParts.push({ geo: makeTaperedBranch(new THREE.Vector3(0.45, 2.55, 0.15), new THREE.Vector3(-0.75, 4.9, -0.45), 0.17, 0.08, 5) });

  const canopyParts: PartGeo[] = [];
  // Upper soft dome
  canopyParts.push({
    geo: makeOrganicLeafCluster(0.35, 6.1, 0.1, 2.25, 1.45, 2.20, 151, 5.2, 3.2, 1),
    vertexTint: [1.06, 1.12, 0.88],
  });
  // 10 drooping willow curtain clusters hanging down toward Bailu Lake water!
  for (let i = 0; i < 10; i++) {
    const a = (i / 10) * Math.PI * 2;
    const rad = 1.65 + (i % 2) * 0.45;
    const cx = 0.35 + Math.cos(a) * rad;
    const cz = 0.10 + Math.sin(a) * rad;
    const cy = 3.95 - (i % 3) * 0.38;
    canopyParts.push({
      geo: makeOrganicLeafCluster(cx, cy, cz, 0.72, 1.95, 0.72, 163 + i * 5.3, 4.8, 3.3, 0),
      vertexTint: i % 2 === 0 ? [0.88, 0.98, 0.76] : [0.82, 0.93, 0.72],
    });
  }

  return {
    trunkGeo: mergeProceduralParts(trunkParts, false, false),
    canopyGeo: mergeProceduralParts(canopyParts, true, true),
  };
}

/** 6. 建筑裙脚灌木 & 花境 / Foundation Shrub Cluster */
function buildFoundationShrubPrototype() {
  const parts: PartGeo[] = [
    { geo: makeOrganicLeafCluster(0.0, 0.56, 0.0, 0.92, 0.68, 0.88, 211, 0.6, 0.7, 0), vertexTint: [0.95, 1.0, 0.92] },
    { geo: makeOrganicLeafCluster(0.68, 0.44, 0.34, 0.68, 0.52, 0.66, 223, 0.6, 0.7, 0), vertexTint: [0.86, 0.94, 0.84] },
    { geo: makeOrganicLeafCluster(-0.62, 0.46, -0.28, 0.72, 0.54, 0.70, 239, 0.6, 0.7, 0), vertexTint: [1.04, 1.08, 0.94] },
  ];
  return mergeProceduralParts(parts, true, true);
}

// ============================================================================
// Custom GLSL Shaders: Translucent SSS Leaf Shader + Lime-Whitewash Bark Shader
// ============================================================================
function createFoliageLeafMaterial(
  baseHex: string,
  sssHex: string,
  swayAmp: number,
  timeUniform: { value: number },
  isClay: boolean,
  cacheKey: string,
  doubleSided = false,
): THREE.MeshStandardMaterial {
  if (isClay) {
    return new THREE.MeshStandardMaterial({
      color: '#dfe3e8',
      roughness: 0.92,
      metalness: 0.0,
      envMapIntensity: 0.42,
      side: doubleSided ? THREE.DoubleSide : THREE.FrontSide,
    });
  }

  const mat = new THREE.MeshStandardMaterial({
    color: baseHex,
    vertexColors: true,
    roughness: 0.80,
    metalness: 0.0,
    envMapIntensity: 0.68,
    side: doubleSided ? THREE.DoubleSide : THREE.FrontSide,
  });

  const sssCol = new THREE.Color(sssHex);
  mat.onBeforeCompile = (shader) => {
    shader.uniforms.uWindTime = timeUniform;
    shader.uniforms.uSssColor = { value: sssCol };
    shader.uniforms.uSwayAmp = { value: swayAmp };

    shader.vertexShader =
      `attribute vec2 aLeafParam;
       uniform float uWindTime;
       uniform float uSwayAmp;
       varying vec2 vLeafParam;
       varying vec3 vWorldLeafPos;
       varying vec3 vWorldLeafNorm;\n` +
      shader.vertexShader.replace(
        '#include <begin_vertex>',
        `#include <begin_vertex>
         vLeafParam = aLeafParam;
         vec3 instOrigin = vec3(0.0);
         #ifdef USE_INSTANCING
           instOrigin = vec3(instanceMatrix[3][0], instanceMatrix[3][1], instanceMatrix[3][2]);
         #endif
         float phase = instOrigin.x * 0.13 + instOrigin.z * 0.17 + position.y * 0.55;
         float gust = sin(uWindTime * 1.45 + phase) * 0.7 + sin(uWindTime * 2.8 + phase * 1.7) * 0.3;
         transformed.x += gust * uSwayAmp * aLeafParam.y;
         transformed.z += cos(uWindTime * 1.2 + phase) * uSwayAmp * 0.65 * aLeafParam.y;`,
      ).replace(
        '#include <project_vertex>',
        `vec4 wlp = vec4(transformed, 1.0);
         #ifdef USE_INSTANCING
           wlp = instanceMatrix * wlp;
         #endif
         vWorldLeafPos = (modelMatrix * wlp).xyz;
         mat3 normMatW = mat3(modelMatrix);
         #ifdef USE_INSTANCING
           normMatW = normMatW * mat3(instanceMatrix);
         #endif
         vWorldLeafNorm = normalize(normMatW * objectNormal);
         #include <project_vertex>`,
      );

    shader.fragmentShader =
      `uniform vec3 uSssColor;
       varying vec2 vLeafParam;
       varying vec3 vWorldLeafPos;
       varying vec3 vWorldLeafNorm;
       float leafHash3(vec3 p) {
         p = fract(p * vec3(0.1031, 0.1030, 0.0973));
         p += dot(p, p.yxz + 33.33);
         return fract((p.x + p.y) * p.z);
       }\n` +
      shader.fragmentShader.replace(
        '#include <color_fragment>',
        `#include <color_fragment>
         // ArchViz canopy vertical AO + sunlit crown top warm lift
         float crownAO = mix(0.54, 1.18, smoothstep(0.0, 1.0, vLeafParam.x));
         // Fine leafy micro-dapple in world space (eliminates smooth plastic look close-up)
         float dapple = leafHash3(floor(vWorldLeafPos * 3.4));
         float micro = mix(0.84, 1.14, dapple) * (1.0 - smoothstep(0.06, 0.28, length(fwidth(vWorldLeafPos))));
         float microMix = mix(1.0, micro, 0.68);
         diffuseColor.rgb *= crownAO * microMix;`,
      ).replace(
        '#include <emissivemap_fragment>',
        `#include <emissivemap_fragment>
         // Soft translucent backlit subsurface scattering & sky-rim lift on outer leaves
         vec3 viewDirW = normalize(cameraPosition - vWorldLeafPos);
         float rim = pow(1.0 - max(dot(normalize(vWorldLeafNorm), viewDirW), 0.0), 2.2);
         float sunTop = smoothstep(0.25, 0.95, vLeafParam.x) * max(0.0, vWorldLeafNorm.y * 0.5 + 0.5);
         totalEmissiveRadiance += diffuseColor.rgb * uSssColor * (rim * 0.16 + sunTop * 0.09);`,
      );
  };
  mat.customProgramCacheKey = () => `hqu-v10-leaf-${cacheKey}`;
  return mat;
}

function createV10BarkMaterial(isClay: boolean, enableWhitewash: boolean, useVertexColor = false): THREE.MeshStandardMaterial {
  if (isClay) {
    return new THREE.MeshStandardMaterial({
      color: '#cfd5dc',
      roughness: 0.92,
      metalness: 0.0,
      envMapIntensity: 0.38,
    });
  }

  const mat = new THREE.MeshStandardMaterial({
    color: useVertexColor ? '#ffffff' : '#5b4b3c',
    vertexColors: useVertexColor,
    roughness: 0.88,
    metalness: 0.0,
    envMapIntensity: 0.55,
  });

  if (!enableWhitewash) return mat;

  mat.onBeforeCompile = (shader) => {
    shader.vertexShader =
      'attribute float aWhitewash;\nvarying float vWhitewash;\nvarying vec3 vTrunkLocal;\nvarying float vTrunkHeight;\n' +
      shader.vertexShader.replace(
        '#include <begin_vertex>',
        `#include <begin_vertex>
         vWhitewash = aWhitewash;
         vTrunkLocal = position;
         #ifdef USE_INSTANCING
           float sy = length(vec3(instanceMatrix[1][0], instanceMatrix[1][1], instanceMatrix[1][2]));
           vTrunkHeight = position.y * sy;
         #else
           vTrunkHeight = position.y;
         #endif`,
      );
    shader.fragmentShader =
      'varying float vWhitewash;\nvarying vec3 vTrunkLocal;\nvarying float vTrunkHeight;\n' +
      shader.fragmentShader.replace(
        '#include <color_fragment>',
        `#include <color_fragment>
         if (vWhitewash > 0.5) {
           float ang = atan(vTrunkLocal.z, vTrunkLocal.x);
           float edgeWave = 0.03 * sin(ang * 5.0 + vTrunkLocal.y * 3.0);
           float band = 1.0 - smoothstep(1.08 + edgeWave, 1.16 + edgeWave, vTrunkHeight);
           float grain = 0.94 + 0.06 * sin(ang * 22.0 + vTrunkLocal.y * 16.0);
           diffuseColor.rgb = mix(diffuseColor.rgb, vec3(0.84, 0.83, 0.79) * grain, band * 0.92);
         }`,
      );
  };
  mat.customProgramCacheKey = () => 'hqu-v10-bark-whitewash';
  return mat;
}

// ============================================================================
// Main V10.0 Campus Flora System
// ============================================================================
export interface FloraPlacement {
  x: number;
  yOff: number;
  z: number;
  scale: number;
  rotY: number;
  whitewash: number;
  color: THREE.Color;
}

export interface FloraStats {
  totalInstances: number;
  drawCalls: number;
  bySpecies: {
    royalPalm: number;
    camphorBanyan: number;
    phoenixFlamboyant: number;
    autumnSilkFloss: number;
    weepingWillow: number;
    foundationShrub: number;
  };
  sightlineViolations: number;
}

export class CampusFloraV10 {
  private windTime = { value: 0 };
  private meshes: THREE.InstancedMesh[] = [];
  public stats: FloraStats;

  constructor(
    scene: THREE.Scene,
    data: CampusData,
    built: BuiltCampusResult,
    checker: CampusExclusionChecker,
    isClay: boolean,
  ) {
    const rng = mulberry32(20261010);

    const palms: FloraPlacement[] = [];
    const camphors: FloraPlacement[] = [];
    const phoenixes: FloraPlacement[] = [];
    const silkFloss: FloraPlacement[] = [];
    const willows: FloraPlacement[] = [];
    const shrubs: FloraPlacement[] = [];

    // Spatial hash to guarantee minimum spacing between tall tree trunks (zero messy trunk collisions!)
    const cellSize = 4.2;
    const occupiedTrees = new Map<string, [number, number][]>();
    const canPlaceTree = (x: number, z: number, minSpacing: number): boolean => {
      const gx = Math.floor(x / cellSize);
      const gz = Math.floor(z / cellSize);
      const rCells = Math.ceil(minSpacing / cellSize);
      for (let ix = gx - rCells; ix <= gx + rCells; ix++) {
        for (let iz = gz - rCells; iz <= gz + rCells; iz++) {
          const list = occupiedTrees.get(`${ix},${iz}`);
          if (!list) continue;
          for (const [ox, oz] of list) {
            if (Math.hypot(x - ox, z - oz) < minSpacing) return false;
          }
        }
      }
      return true;
    };
    const markTree = (x: number, z: number) => {
      const key = `${Math.floor(x / cellSize)},${Math.floor(z / cellSize)}`;
      let list = occupiedTrees.get(key);
      if (!list) {
        list = [];
        occupiedTrees.set(key, list);
      }
      list.push([x, z]);
    };

    const occupiedShrubs = new Map<string, [number, number][]>();
    const canPlaceShrub = (x: number, z: number, minSpacing = 1.9): boolean => {
      const gx = Math.floor(x / 3.0);
      const gz = Math.floor(z / 3.0);
      for (let ix = gx - 1; ix <= gx + 1; ix++) {
        for (let iz = gz - 1; iz <= gz + 1; iz++) {
          const list = occupiedShrubs.get(`${ix},${iz}`);
          if (!list) continue;
          for (const [ox, oz] of list) {
            if (Math.hypot(x - ox, z - oz) < minSpacing) return false;
          }
        }
      }
      return true;
    };
    const markShrub = (x: number, z: number) => {
      const key = `${Math.floor(x / 3.0)},${Math.floor(z / 3.0)}`;
      let list = occupiedShrubs.get(key);
      if (!list) {
        list = [];
        occupiedShrubs.set(key, list);
      }
      list.push([x, z]);
    };

    const pickCamphorTint = () => {
      const c = new THREE.Color().setHSL(0.295 + (rng() - 0.5) * 0.05, 0.34 + rng() * 0.12, 0.27 + rng() * 0.09);
      return c;
    };
    const pickPalmTint = () =>
      new THREE.Color().setHSL(0.285 + (rng() - 0.5) * 0.035, 0.40 + rng() * 0.12, 0.28 + rng() * 0.08);
    const pickPhoenixTint = () =>
      new THREE.Color().setRGB(0.90 + rng() * 0.12, 0.88 + rng() * 0.10, 0.86 + rng() * 0.08);
    const pickSilkFlossTint = (preferPink: boolean) =>
      preferPink
        ? new THREE.Color().setHSL(0.955 + (rng() - 0.5) * 0.03, 0.46 + rng() * 0.12, 0.62 + rng() * 0.09)
        : new THREE.Color().setHSL(0.075 + (rng() - 0.5) * 0.03, 0.58 + rng() * 0.12, 0.48 + rng() * 0.09);
    const pickWillowTint = () =>
      new THREE.Color().setHSL(0.265 + (rng() - 0.5) * 0.035, 0.38 + rng() * 0.10, 0.33 + rng() * 0.08);
    const pickShrubTint = () => {
      const r = rng();
      if (r < 0.64) return new THREE.Color().setHSL(0.30 + (rng() - 0.5) * 0.045, 0.36 + rng() * 0.12, 0.22 + rng() * 0.07);
      if (r < 0.90) return new THREE.Color().setHSL(0.24 + (rng() - 0.5) * 0.04, 0.40 + rng() * 0.10, 0.28 + rng() * 0.08);
      return new THREE.Color().setHSL(0.96 + (rng() - 0.5) * 0.03, 0.42 + rng() * 0.10, 0.36 + rng() * 0.08); // Restrained dark crimson bougainvillea
    };

    const tryPushTree = (
      bucket: FloraPlacement[],
      x: number,
      z: number,
      scale: number,
      color: THREE.Color,
      minSpacing: number,
      whitewash = 0,
      yOff = 0,
      skipClearance = false,
      waterBuf = 3.5,
      roadBuf = 1.25,
    ): boolean => {
      if (!skipClearance && !checker.isClearForTree(x, z, waterBuf, roadBuf)) return false;
      if (!canPlaceTree(x, z, minSpacing)) return false;
      markTree(x, z);
      bucket.push({ x, yOff, z, scale, rotY: rng() * Math.PI * 2, whitewash, color });
      return true;
    };

    // ------------------------------------------------------------------------
    // 1. South Gate Formal Royal Palm Boulevard (outside the 100% clear plaque axis!)
    //    & Admin Tower outer royal palm ring
    // ------------------------------------------------------------------------
    const sgYaw = 0.568848;
    for (let depth = 38; depth <= 216; depth += 13.5) {
      for (const side of [-1, 1]) {
        const across = side * 24.5;
        const wx = 248.1 + across * Math.cos(sgYaw) + depth * Math.sin(sgYaw);
        const wz = 510.9 - (-across * Math.sin(sgYaw) + depth * Math.cos(sgYaw));
        tryPushTree(palms, wx, wz, 0.94 + rng() * 0.24, pickPalmTint(), 6.5, 0);
      }
    }
    // Admin Tower outer celebratory Royal Palm & Phoenix ring (R=65..78m, well outside 62m plaza!)
    for (let deg = 0; deg < 360; deg += 15) {
      const a = (deg * Math.PI) / 180;
      const rr = 66 + (deg % 30 === 0 ? 0 : 9);
      const wx = 200.8 + Math.cos(a) * rr;
      const wz = 289.2 + Math.sin(a) * rr;
      if (deg % 45 === 0) {
        tryPushTree(phoenixes, wx, wz, 0.92 + rng() * 0.22, pickPhoenixTint(), 8.5, 0);
      } else {
        tryPushTree(palms, wx, wz, 0.90 + rng() * 0.24, pickPalmTint(), 6.5, 0);
      }
    }

    // ------------------------------------------------------------------------
    // 2. Bailu Lake (白鹭湖) 4 Ecological Islands + Waterfront Weeping Willows & Palms
    // ------------------------------------------------------------------------
    for (const isl of data.islands || []) {
      const count = isl.rx > 24 ? 38 : 20;
      for (let i = 0; i < count; i++) {
        const a = rng() * Math.PI * 2;
        const r = Math.sqrt(rng()) * 0.78;
        const lx = Math.cos(a) * isl.rx * r;
        const lz = Math.sin(a) * isl.rz * r;
        const c = Math.cos(-isl.rot);
        const s = Math.sin(-isl.rot);
        const wx = isl.center[0] + lx * c - lz * s;
        const wz = isl.center[1] + lx * s + lz * c;
        const sc = 0.82 + rng() * 0.36;
        if (r > 0.52 && i % 2 === 0) {
          tryPushTree(willows, wx, wz, sc * 0.95, pickWillowTint(), 4.5, 0, 0.55, true);
        } else if (i % 6 === 0) {
          tryPushTree(phoenixes, wx, wz, sc * 0.95, pickPhoenixTint(), 5.5, 0, 0.65, true);
        } else if (i % 5 === 1) {
          tryPushTree(palms, wx, wz, sc * 0.92, pickPalmTint(), 4.8, 0, 0.65, true);
        } else {
          tryPushTree(camphors, wx, wz, sc * 0.85, pickCamphorTint(), 5.0, 0, 0.65, true);
        }
      }
    }

    // Bailu Lake shoreline weeping willows & lakeside palms (reflecting in lakeLayer!)
    const bailuPoly = data.waters[0]?.outer || [];
    for (let i = 0; i < bailuPoly.length; i++) {
      const a = bailuPoly[i];
      const b = bailuPoly[(i + 1) % bailuPoly.length];
      const segL = Math.hypot(b[0] - a[0], b[1] - a[1]);
      if (segL < 8) continue;
      const ux = (b[0] - a[0]) / segL;
      const uz = (b[1] - a[1]) / segL;
      const nx = -uz;
      const nz = ux;
      for (let d = 5; d < segL - 4; d += 14) {
        const bx = a[0] + ux * d;
        const bz = a[1] + uz * d;
        // Probe outward normal away from water
        for (const sgn of [-1, 1]) {
          const px = bx + nx * sgn * 5.2;
          const pz = bz + nz * sgn * 5.2;
          if (pointInPoly(px, pz, bailuPoly)) continue;
          const roll = rng();
          if (roll < 0.46) {
            tryPushTree(willows, px, pz, 0.88 + rng() * 0.32, pickWillowTint(), 7.5, 0, 0, false, 3.6, 1.3);
          } else if (roll < 0.78) {
            tryPushTree(palms, px, pz, 0.88 + rng() * 0.28, pickPalmTint(), 7.0, 0, 0, false, 3.6, 1.3);
          } else {
            tryPushTree(phoenixes, px, pz, 0.88 + rng() * 0.25, pickPhoenixTint(), 8.5, 0, 0, false, 3.8, 1.3);
          }
          break;
        }
      }
    }

    // ------------------------------------------------------------------------
    // 3. Zheng Nianjin Library Rooftop Garden + East Forest Wall (matching real 8K drone!)
    // ------------------------------------------------------------------------
    const libYaw = -0.58;
    const lc = Math.cos(libYaw);
    const ls = Math.sin(libYaw);
    const roofSpots: [number, number, boolean, number][] = [
      [22, -4, true, 0.44], [26, -15, false, 1.05], [34, -14, true, 0.42],
      [39, -6, true, 0.45], [31, -2, false, 1.15], [24, -12, false, 0.95], [41, -16, false, 1.05],
    ];
    for (const [lx, ly, isTree, sc] of roofSpots) {
      const wx = 171.5 + (lx * lc - ly * ls);
      const wz = -27.6 - (lx * ls + ly * lc);
      if (isTree) {
        camphors.push({ x: wx, yOff: 12.85, z: wz, scale: sc, rotY: rng() * Math.PI * 2, whitewash: 0, color: pickCamphorTint() });
      } else {
        shrubs.push({ x: wx, yOff: 12.85, z: wz, scale: sc, rotY: rng() * Math.PI * 2, whitewash: 0, color: pickShrubTint() });
      }
    }
    // Library East Forest Wall (east of Library, clear of front SW facade!)
    for (let i = 0; i < 160; i++) {
      const wx = 202 + rng() * 92;
      const wz = -90 + rng() * 155;
      const roll = rng();
      if (roll < 0.62) tryPushTree(camphors, wx, wz, 0.85 + rng() * 0.36, pickCamphorTint(), 7.8, 0);
      else if (roll < 0.80) tryPushTree(phoenixes, wx, wz, 0.88 + rng() * 0.28, pickPhoenixTint(), 8.8, 0);
      else tryPushTree(silkFloss, wx, wz, 0.85 + rng() * 0.26, pickSilkFlossTint(false), 8.2, 0);
    }

    // ------------------------------------------------------------------------
    // 4. Campus Avenue Tree Tunnels (8.5-13.5m Camphor/Banyan w/ lime-whitewash trunks
    //    + Mechatronics Bowen Rd Pink Silk Floss + Phoenix Hillside Flamboyant + Jimei Royal Palms!)
    //    Acts as vertical perspective rulers revealing V10.0 road slopes!
    // ------------------------------------------------------------------------
    const slopeCorridorIds = new Set([
      'way_412581717', // 博闻路 / 紫荆路
      'way_166403397', // 荆桐路
      'way_166403405', // 志学路
      'way_412581724', // 志学路北
      'way_173710759', // 博学路
      'way_290127044', // 凤凰路
      'way_290127042', // 凤凰东门通道
      'way_phoenix_north_link', // 凤凰北支路
      'way_391525667', // 刺桐苑中路
      'way_166403407', // 承志北路
      'way_412581720', // 承志南路
      'way_393312690', // 博通路
      'way_173710753', // 会通路
    ]);

    for (const r of data.roads) {
      if (r.bridge || r.tier === 'walkway') continue;
      const isJimei = r.name.includes('集美大道');
      const isSlopeAve = slopeCorridorIds.has(r.id) || r.tier === 'campus_main';
      if (!isJimei && !isSlopeAve && r.width < 4.0) continue;

      const swAllow = r.tier === 'campus_main' ? 1.85 : r.tier === 'campus_branch' ? 1.2 : 2.1;
      const offset = r.width * 0.5 + swAllow + 1.55;
      const step = isJimei ? 15.0 : isSlopeAve ? 11.2 : 13.5;
      const isBowenMe = r.id === 'way_412581717';
      const isPhoenixRoad = r.id === 'way_290127044' || r.id === 'way_290127042' || r.id === 'way_phoenix_north_link';

      for (let i = 0; i < r.points.length - 1; i++) {
        const [x0, z0] = r.points[i];
        const [x1, z1] = r.points[i + 1];
        const len = Math.hypot(x1 - x0, z1 - z0);
        if (len < 7) continue;
        const ux = (x1 - x0) / len;
        const uz = (z1 - z0) / len;
        const px = -uz;
        const pz = ux;

        for (let d = 4.0; d < len - 3.0; d += step) {
          for (const side of [-1, 1]) {
            const tx = x0 + ux * d + px * offset * side;
            const tz = z0 + uz * d + pz * offset * side;
            const scale = 0.84 + rng() * 0.34; // ~9.0 - 12.8m camphor height

            if (isJimei) {
              tryPushTree(palms, tx, tz, 0.94 + rng() * 0.28, pickPalmTint(), 7.5, 0);
            } else if (isBowenMe && tz > -205 && tz < -75 && rng() < 0.36) {
              // Authentic pink Silk Floss Trees along Mechatronics Bowen Rd (view29.jpg!)
              tryPushTree(silkFloss, tx, tz, 0.82 + rng() * 0.24, pickSilkFlossTint(true), 6.8, 1);
            } else if (isPhoenixRoad && rng() < 0.34) {
              tryPushTree(phoenixes, tx, tz, 0.86 + rng() * 0.26, pickPhoenixTint(), 7.6, 1);
            } else if (rng() < 0.14) {
              tryPushTree(phoenixes, tx, tz, 0.88 + rng() * 0.26, pickPhoenixTint(), 7.8, 1);
            } else if (rng() < 0.08) {
              tryPushTree(silkFloss, tx, tz, 0.85 + rng() * 0.24, pickSilkFlossTint(rng() < 0.45), 7.2, 1);
            } else {
              tryPushTree(camphors, tx, tz, scale, pickCamphorTint(), 7.2, 1);
            }

            // Road-edge corner understory shrub cushions
            if (rng() < 0.45) {
              const sx = tx + (rng() - 0.5) * 2.8 + px * side * 0.9;
              const sz = tz + (rng() - 0.5) * 2.8 + pz * side * 0.9;
              if (checker.isClearForShrub(sx, sz) && canPlaceShrub(sx, sz, 2.1)) {
                markShrub(sx, sz);
                shrubs.push({ x: sx, yOff: -0.04, z: sz, scale: 0.78 + rng() * 0.45, rotY: rng() * Math.PI * 2, whitewash: 0, color: pickShrubTint() });
              }
            }
          }
        }
      }
    }

    // ------------------------------------------------------------------------
    // 5. Building Foundation Shrub Belts & Floral Borders (wrapping all 69 building roots!)
    // ------------------------------------------------------------------------
    for (const b of data.buildings) {
      if (!b.inCampus || b.outer.length < 3) continue;
      if (b.category === 'corridor_spine' || b.category === 'gate_wing') continue;
      const ring = b.outer;
      for (let i = 0; i < ring.length; i++) {
        const a = ring[i];
        const c = ring[(i + 1) % ring.length];
        const segLen = Math.hypot(c[0] - a[0], c[1] - a[1]);
        if (segLen < 3.5) continue;
        const ux = (c[0] - a[0]) / segLen;
        const uz = (c[1] - a[1]) / segLen;
        const nx = -uz;
        const nz = ux;
        // Determine outward normal from building polygon
        const midX = (a[0] + c[0]) * 0.5;
        const midZ = (a[1] + c[1]) * 0.5;
        const outSign = pointInPoly(midX + nx * 0.4, midZ + nz * 0.4, ring) ? -1 : 1;

        for (let d = 1.6; d < segLen - 1.4; d += 3.1) {
          const offset = 1.55 + rng() * 0.65;
          const sx = a[0] + ux * d + nx * outSign * offset;
          const sz = a[1] + uz * d + nz * outSign * offset;
          if (!checker.isClearForShrub(sx, sz) || !canPlaceShrub(sx, sz, 2.0)) continue;
          markShrub(sx, sz);
          shrubs.push({
            x: sx,
            yOff: -0.06,
            z: sz,
            scale: 0.72 + rng() * 0.48,
            rotY: rng() * Math.PI * 2,
            whitewash: 0,
            color: pickShrubTint(),
          });
        }
      }
    }

    // ------------------------------------------------------------------------
    // 6. Natural Campus-Wide Wooded Grooves, Phoenix Hillside & Soft Perimeter Forest
    //    (eliminating bald green billiard-table lawns while preserving open breathing lawns!)
    // ------------------------------------------------------------------------
    const campusRoads = data.roads.filter((rd) => rd.tier === 'campus_main' || rd.tier === 'campus_branch');
    const isNearCampusAve = (x: number, z: number): boolean => {
      for (const rd of campusRoads) {
        for (let i = 0; i < rd.points.length - 1; i++) {
          if (pointToSegDist(x, z, rd.points[i][0], rd.points[i][1], rd.points[i + 1][0], rd.points[i + 1][1]) < 13.0) {
            return true;
          }
        }
      }
      return false;
    };

    for (let i = 0; i < 6200; i++) {
      const x = -640 + rng() * 1340;
      const z = -620 + rng() * 1260;
      const inCampus = checker.isInsideCampus(x, z);
      // Outside campus fence: lush soft perimeter forest ring up to 110m outside wall (frames the campus!)
      if (!inCampus && (x < -580 || x > 680 || z < -610 || z > 620)) continue;

      const isPhoenixHillside = x > 330 && z > -220 && z < 160;
      const isBailuZone = x > -340 && x < 160 && z > 80 && z < 380;
      const ww = inCampus && isNearCampusAve(x, z) ? 1 : 0;
      const roll = rng();

      if (roll < 0.44) {
        tryPushTree(camphors, x, z, 0.78 + rng() * 0.46, pickCamphorTint(), inCampus ? 8.2 : 9.4, ww);
      } else if (roll < (isPhoenixHillside ? 0.64 : 0.54)) {
        tryPushTree(phoenixes, x, z, 0.82 + rng() * 0.36, pickPhoenixTint(), 9.2, ww);
      } else if (roll < (isBailuZone ? 0.72 : 0.62)) {
        tryPushTree(palms, x, z, 0.84 + rng() * 0.36, pickPalmTint(), 8.4, 0);
      } else if (roll < 0.70) {
        tryPushTree(silkFloss, x, z, 0.78 + rng() * 0.32, pickSilkFlossTint(x < 220 && z < -40), 8.6, ww);
      } else if (inCampus && checker.isClearForShrub(x, z) && canPlaceShrub(x, z, 3.2)) {
        markShrub(x, z);
        shrubs.push({ x, yOff: -0.05, z, scale: 0.75 + rng() * 0.65, rotY: rng() * Math.PI * 2, whitewash: 0, color: pickShrubTint() });
      }
    }

    // Hard final sightline audit on all tall tree placements (guaranteeing 0 violations!)
    let violations = 0;
    const tallBuckets = [palms, camphors, phoenixes, silkFloss, willows];
    for (const bucket of tallBuckets) {
      for (let i = bucket.length - 1; i >= 0; i--) {
        const p = bucket[i];
        // Island & rooftop trees have yOff > 0.4; check all ground trees against the 6 hero sightlines
        if (p.yOff < 0.4 && checker.getHeroSightlineViolation(p.x, p.z, false) !== null) {
          bucket.splice(i, 1);
          violations++;
        }
      }
    }

    // Clamp to crisp GPU instance budgets
    const finalPalms = palms.slice(0, 560);
    const finalCamphors = camphors.slice(0, 1650);
    const finalPhoenixes = phoenixes.slice(0, 440);
    const finalSilkFloss = silkFloss.slice(0, 340);
    const finalWillows = willows.slice(0, 260);
    const finalShrubs = shrubs.slice(0, 2150);

    // ------------------------------------------------------------------------
    // Build Prototypes & Instantiate with <= 12 Total DrawCalls!
    // ------------------------------------------------------------------------
    const dummy = new THREE.Object3D();
    let drawCalls = 0;

    const emitInstanced = (
      name: string,
      geo: THREE.BufferGeometry,
      mat: THREE.Material,
      list: FloraPlacement[],
      useInstanceColor: boolean,
      enableWhitewash: boolean,
      castShadow: boolean,
      inLakeReflection: boolean,
    ) => {
      if (list.length === 0) return;
      if (enableWhitewash) {
        const wwAttr = new THREE.InstancedBufferAttribute(
          Float32Array.from(list, (p) => p.whitewash),
          1,
        );
        geo.setAttribute('aWhitewash', wwAttr);
      }
      const mesh = new THREE.InstancedMesh(geo, mat, list.length);
      mesh.name = name;
      mesh.frustumCulled = false;
      mesh.castShadow = castShadow;
      mesh.receiveShadow = true;
      mesh.userData.skipGtao = true;
      if (inLakeReflection) mesh.layers.enable(lakeLayer);

      for (let i = 0; i < list.length; i++) {
        const p = list[i];
        const gy = getTerrainHeight(p.x, p.z) + p.yOff;
        dummy.position.set(p.x, gy, p.z);
        dummy.rotation.set(0, p.rotY, 0);
        dummy.scale.setScalar(p.scale);
        dummy.updateMatrix();
        mesh.setMatrixAt(i, dummy.matrix);
        if (useInstanceColor && !isClay) {
          mesh.setColorAt(i, p.color);
        }
      }
      mesh.instanceMatrix.needsUpdate = true;
      if (mesh.instanceColor) mesh.instanceColor.needsUpdate = true;
      scene.add(mesh);
      this.meshes.push(mesh);
      drawCalls++;
    };

    // 1. Royal Palm (2 DCs)
    const palmProto = buildRoyalPalmPrototype();
    emitInstanced('V10_Palm_Trunks', palmProto.trunkGeo, createV10BarkMaterial(isClay, false, true), finalPalms, false, false, true, true);
    emitInstanced(
      'V10_Palm_Fronds',
      palmProto.canopyGeo,
      createFoliageLeafMaterial('#ffffff', '#8bb54c', 0.14, this.windTime, isClay, 'palm', true),
      finalPalms,
      true,
      false,
      true,
      true,
    );

    // 2. Camphor / Banyan Avenue Trees (2 DCs)
    const camphorProto = buildCamphorBanyanPrototype();
    emitInstanced('V10_Camphor_Trunks', camphorProto.trunkGeo, createV10BarkMaterial(isClay, true, false), finalCamphors, false, true, true, true);
    emitInstanced(
      'V10_Camphor_Canopies',
      camphorProto.canopyGeo,
      createFoliageLeafMaterial('#ffffff', '#8ab04b', 0.08, this.windTime, isClay, 'camphor'),
      finalCamphors,
      true,
      false,
      true,
      true,
    );

    // 3. Phoenix Flamboyant (2 DCs)
    const phoenixProto = buildPhoenixFlamboyantPrototype();
    emitInstanced('V10_Phoenix_Trunks', phoenixProto.trunkGeo, createV10BarkMaterial(isClay, true, false), finalPhoenixes, false, true, true, true);
    emitInstanced(
      'V10_Phoenix_Canopies',
      phoenixProto.canopyGeo,
      createFoliageLeafMaterial('#ffffff', '#ff8c42', 0.09, this.windTime, isClay, 'phoenix'),
      finalPhoenixes,
      true,
      false,
      true,
      true,
    );

    // 4. Autumn / Pink Silk Floss Ornamental Trees (2 DCs)
    const silkProto = buildAutumnSilkFlossPrototype();
    emitInstanced('V10_SilkFloss_Trunks', silkProto.trunkGeo, createV10BarkMaterial(isClay, true, false), finalSilkFloss, false, true, true, true);
    emitInstanced(
      'V10_SilkFloss_Canopies',
      silkProto.canopyGeo,
      createFoliageLeafMaterial('#ffffff', '#ffb899', 0.09, this.windTime, isClay, 'silkfloss'),
      finalSilkFloss,
      true,
      false,
      true,
      true,
    );

    // 5. Bailu Lake Weeping Willows (2 DCs)
    const willowProto = buildWeepingWillowPrototype();
    emitInstanced('V10_Willow_Trunks', willowProto.trunkGeo, createV10BarkMaterial(isClay, false, false), finalWillows, false, false, true, true);
    emitInstanced(
      'V10_Willow_Canopies',
      willowProto.canopyGeo,
      createFoliageLeafMaterial('#ffffff', '#a4c75c', 0.16, this.windTime, isClay, 'willow'),
      finalWillows,
      true,
      false,
      true,
      true,
    );

    // 6. Foundation Shrubs & Floral Borders (1 DC)
    const shrubGeo = buildFoundationShrubPrototype();
    emitInstanced(
      'V10_Foundation_Shrubs',
      shrubGeo,
      createFoliageLeafMaterial('#ffffff', '#7ca146', 0.035, this.windTime, isClay, 'shrub'),
      finalShrubs,
      true,
      false,
      false,
      false,
    );

    this.stats = {
      totalInstances:
        finalPalms.length +
        finalCamphors.length +
        finalPhoenixes.length +
        finalSilkFloss.length +
        finalWillows.length +
        finalShrubs.length,
      drawCalls,
      bySpecies: {
        royalPalm: finalPalms.length,
        camphorBanyan: finalCamphors.length,
        phoenixFlamboyant: finalPhoenixes.length,
        autumnSilkFloss: finalSilkFloss.length,
        weepingWillow: finalWillows.length,
        foundationShrub: finalShrubs.length,
      },
      sightlineViolations: violations,
    };
  }

  public setVisible(visible: boolean) {
    for (const m of this.meshes) {
      m.visible = visible;
    }
  }

  public update(elapsed: number) {
    this.windTime.value = elapsed;
  }
}
