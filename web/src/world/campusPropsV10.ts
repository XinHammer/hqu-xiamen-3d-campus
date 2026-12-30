import * as THREE from 'three';
import { getTerrainHeight } from './terrainElevation';
import { groundMatrix } from './terrainMesh';
import { lakeLayer } from './lakeReflection';
import type { CampusData } from '../types';
import type { CampusMaterials } from './materials';
import type { BuiltCampusResult } from './campusBuilder';
import {
  CampusExclusionChecker,
  mulberry32,
  pointInPoly,
  pointToSegDist,
} from './campusFloraV10';

export interface PropsStats {
  drawCalls: number;
  streetLamps: number;
  lakesideRocks: number;
  lakesideLeds: number;
  parkedCars: number;
  campusShuttles: number;
  sharedBikes: number;
}

function mergeSimpleGeos(geos: THREE.BufferGeometry[]): THREE.BufferGeometry {
  let total = 0;
  const list: THREE.BufferGeometry[] = [];
  for (const raw of geos) {
    const g = raw.index ? raw.toNonIndexed() : raw.clone();
    if (!g.attributes.normal) g.computeVertexNormals();
    total += g.attributes.position.count;
    list.push(g);
  }
  const pos = new Float32Array(total * 3);
  const norm = new Float32Array(total * 3);
  let off = 0;
  for (const g of list) {
    const p = g.attributes.position as THREE.BufferAttribute;
    const n = g.attributes.normal as THREE.BufferAttribute;
    for (let i = 0; i < p.count; i++) {
      const i3 = (off + i) * 3;
      pos[i3] = p.getX(i);
      pos[i3 + 1] = p.getY(i);
      pos[i3 + 2] = p.getZ(i);
      norm[i3] = n.getX(i);
      norm[i3 + 1] = n.getY(i);
      norm[i3 + 2] = n.getZ(i);
    }
    off += p.count;
    g.dispose();
  }
  const out = new THREE.BufferGeometry();
  out.setAttribute('position', new THREE.BufferAttribute(pos, 3));
  out.setAttribute('normal', new THREE.BufferAttribute(norm, 3));
  out.computeBoundingSphere();
  return out;
}

function createSoftGlowTexture(): THREE.CanvasTexture {
  const s = 64;
  const c = document.createElement('canvas');
  c.width = s;
  c.height = s;
  const ctx = c.getContext('2d')!;
  const grad = ctx.createRadialGradient(s / 2, s / 2, 1, s / 2, s / 2, s / 2);
  grad.addColorStop(0.0, 'rgba(255, 214, 138, 0.85)');
  grad.addColorStop(0.32, 'rgba(255, 192, 104, 0.42)');
  grad.addColorStop(0.68, 'rgba(255, 168, 72, 0.12)');
  grad.addColorStop(1.0, 'rgba(255, 150, 50, 0.0)');
  ctx.fillStyle = grad;
  ctx.fillRect(0, 0, s, s);
  const tex = new THREE.CanvasTexture(c);
  tex.colorSpace = THREE.SRGBColorSpace;
  tex.needsUpdate = true;
  return tex;
}

/** Modern curved-arm campus streetlamp geometry (pole faces +X toward roadway centerline) */
function buildCurvedLampGeos() {
  const poleParts: THREE.BufferGeometry[] = [];
  // Stepped base plinth
  const base = new THREE.CylinderGeometry(0.15, 0.19, 0.55, 7);
  base.translate(0, 0.22, 0);
  poleParts.push(base);

  // Main tapered shaft (y = 0.48 -> 5.85m)
  const shaft = new THREE.CylinderGeometry(0.068, 0.115, 5.4, 7);
  shaft.translate(0, 3.18, 0);
  poleParts.push(shaft);

  // Graceful curved luminaire arm reaching +1.35m along +X (inward over road)
  const armPts: [number, number][] = [
    [0.0, 5.78], [0.22, 6.18], [0.58, 6.42], [0.98, 6.50], [1.34, 6.46],
  ];
  for (let i = 0; i < armPts.length - 1; i++) {
    const [x0, y0] = armPts[i];
    const [x1, y1] = armPts[i + 1];
    const dx = x1 - x0;
    const dy = y1 - y0;
    const len = Math.hypot(dx, dy);
    const seg = new THREE.CylinderGeometry(0.042, 0.052, len + 0.04, 6);
    seg.translate(0, len * 0.5, 0);
    seg.rotateZ(-Math.atan2(dx, dy));
    seg.translate(x0, y0, 0);
    poleParts.push(seg);
  }
  // Sleek dark flat LED hood housing
  const hood = new THREE.BoxGeometry(0.58, 0.09, 0.26);
  hood.translate(1.42, 6.46, 0);
  poleParts.push(hood);

  // Warm-amber luminous LED lens underside
  const lens = new THREE.BoxGeometry(0.46, 0.06, 0.20);
  lens.translate(1.42, 6.39, 0);

  return {
    poleGeo: mergeSimpleGeos(poleParts),
    lensGeo: lens,
  };
}

/** Low-poly parked sedan prototype (local +Z forward) */
function buildParkedCarGeos() {
  const bodyParts: THREE.BufferGeometry[] = [];
  const lower = new THREE.BoxGeometry(1.78, 0.56, 4.25);
  lower.translate(0, 0.58, 0);
  bodyParts.push(lower);
  const roof = new THREE.BoxGeometry(1.48, 0.10, 1.85);
  roof.translate(0, 1.38, -0.18);
  bodyParts.push(roof);

  const trimParts: THREE.BufferGeometry[] = [];
  const cabin = new THREE.BoxGeometry(1.56, 0.52, 2.15);
  cabin.translate(0, 1.10, -0.18);
  trimParts.push(cabin);
  for (const wx of [-0.82, 0.82]) {
    for (const wz of [-1.28, 1.28]) {
      const w = new THREE.CylinderGeometry(0.30, 0.30, 0.22, 8);
      w.rotateZ(Math.PI / 2);
      w.translate(wx, 0.30, wz);
      trimParts.push(w);
    }
  }
  return {
    bodyGeo: mergeSimpleGeos(bodyParts),
    trimGeo: mergeSimpleGeos(trimParts),
  };
}

/** Iconic HQU Campus Electric White Shuttle Buggy (校园小白车) */
function buildCampusShuttleGeos() {
  const bodyParts: THREE.BufferGeometry[] = [];
  const chassis = new THREE.BoxGeometry(1.52, 0.46, 4.45);
  chassis.translate(0, 0.52, 0);
  bodyParts.push(chassis);
  const frontCowl = new THREE.BoxGeometry(1.48, 0.56, 0.85);
  frontCowl.translate(0, 0.92, 1.72);
  bodyParts.push(frontCowl);
  const canopy = new THREE.BoxGeometry(1.56, 0.12, 4.15);
  canopy.translate(0, 2.02, -0.08);
  bodyParts.push(canopy);
  for (const px of [-0.68, 0.68]) {
    for (const pz of [-1.85, 0.0, 1.45]) {
      const pillar = new THREE.BoxGeometry(0.07, 1.22, 0.07);
      pillar.translate(px, 1.40, pz);
      bodyParts.push(pillar);
    }
  }

  const darkParts: THREE.BufferGeometry[] = [];
  // Windshield + bench seats + 4 wheels
  const ws = new THREE.BoxGeometry(1.38, 0.78, 0.08);
  ws.rotateX(-0.22);
  ws.translate(0, 1.54, 1.50);
  darkParts.push(ws);
  for (const sz of [-1.25, -0.35, 0.55]) {
    const seat = new THREE.BoxGeometry(1.28, 0.38, 0.42);
    seat.translate(0, 0.92, sz);
    darkParts.push(seat);
  }
  for (const wx of [-0.74, 0.74]) {
    for (const wz of [-1.42, 1.38]) {
      const w = new THREE.CylinderGeometry(0.26, 0.26, 0.20, 8);
      w.rotateZ(Math.PI / 2);
      w.translate(wx, 0.26, wz);
      darkParts.push(w);
    }
  }
  return {
    bodyGeo: mergeSimpleGeos(bodyParts),
    darkGeo: mergeSimpleGeos(darkParts),
  };
}

/** Shared Campus Bicycle (compact stylized silhouette for tidy parking rows) */
function buildSharedBikeGeos() {
  const frameParts: THREE.BufferGeometry[] = [];
  const mainBar = new THREE.BoxGeometry(0.06, 0.06, 0.92);
  mainBar.rotateX(0.28);
  mainBar.translate(0, 0.64, 0.0);
  frameParts.push(mainBar);
  const seatPost = new THREE.BoxGeometry(0.06, 0.52, 0.06);
  seatPost.rotateX(-0.18);
  seatPost.translate(0, 0.62, -0.26);
  frameParts.push(seatPost);
  const fork = new THREE.BoxGeometry(0.06, 0.66, 0.06);
  fork.rotateX(0.22);
  fork.translate(0, 0.66, 0.46);
  frameParts.push(fork);
  const basket = new THREE.BoxGeometry(0.28, 0.20, 0.22);
  basket.translate(0, 0.86, 0.54);
  frameParts.push(basket);

  const darkParts: THREE.BufferGeometry[] = [];
  for (const wz of [-0.52, 0.52]) {
    const wheel = new THREE.CylinderGeometry(0.31, 0.31, 0.055, 8);
    wheel.rotateZ(Math.PI / 2);
    wheel.translate(0, 0.31, wz);
    darkParts.push(wheel);
  }
  const handlebar = new THREE.BoxGeometry(0.54, 0.05, 0.05);
  handlebar.translate(0, 0.98, 0.42);
  darkParts.push(handlebar);
  const saddle = new THREE.BoxGeometry(0.14, 0.06, 0.24);
  saddle.translate(0, 0.88, -0.28);
  darkParts.push(saddle);

  return {
    frameGeo: mergeSimpleGeos(frameParts),
    darkGeo: mergeSimpleGeos(darkParts),
  };
}

function buildShorelineRockGeo(): THREE.BufferGeometry {
  const raw = new THREE.OctahedronGeometry(1.0, 1);
  const g = raw.index ? raw.toNonIndexed() : raw;
  const p = g.attributes.position as THREE.BufferAttribute;
  for (let i = 0; i < p.count; i++) {
    const x = p.getX(i), y = p.getY(i), z = p.getZ(i);
    const n = 1.0 + 0.18 * Math.sin(x * 3.7 + z * 2.9) * Math.cos(y * 4.1);
    p.setXYZ(i, x * 1.15 * n, y * 0.62 * n, z * 0.92 * n);
  }
  g.computeVertexNormals();
  return g;
}

export class CampusPropsV10 {
  private lampLensMat: THREE.MeshStandardMaterial;
  private lampGlowMat: THREE.MeshBasicMaterial | null = null;
  private lakeLedMat: THREE.MeshStandardMaterial;
  public stats: PropsStats;

  constructor(
    scene: THREE.Scene,
    data: CampusData,
    mats: CampusMaterials,
    built: BuiltCampusResult,
    checker: CampusExclusionChecker,
    isClay: boolean,
  ) {
    const rng = mulberry32(20261088);
    let drawCalls = 0;

    // ------------------------------------------------------------------------
    // 1. Modern Curved-Arm Streetlamps (~320, staggered BOTH sides of avenues!)
    //    + Soft Warm Ground Glow Halo Decals (3 DCs)
    // ------------------------------------------------------------------------
    interface LampSpot { x: number; z: number; yaw: number }
    const lampSpots: LampSpot[] = [];
    const junctions = data.junctions || [];
    const vehicularRoads = data.roads.filter((rd) => rd.tier !== 'walkway' && !rd.bridge);
    const lampMinSpacing = 14.5;

    const lampTooClose = (x: number, z: number) =>
      lampSpots.some((s) => Math.hypot(x - s.x, z - s.z) < lampMinSpacing);

    for (const r of data.roads) {
      if (r.bridge || r.tier === 'walkway') continue;
      if (r.width < 4.0) continue;
      const isMain = r.tier === 'campus_main' || r.tier === 'boulevard' || r.tier === 'municipal';
      const swAllow = r.tier === 'campus_main' ? 1.55 : r.tier === 'campus_branch' ? 0.95 : 1.75;
      const offset = r.width * 0.5 + swAllow;
      const step = isMain ? 27.0 : 32.0;

      for (let i = 0; i < r.points.length - 1; i++) {
        const [x0, z0] = r.points[i];
        const [x1, z1] = r.points[i + 1];
        const len = Math.hypot(x1 - x0, z1 - z0);
        if (len < 12) continue;
        const ux = (x1 - x0) / len;
        const uz = (z1 - z0) / len;
        const px = -uz;
        const pz = ux;

        let idxAlong = 0;
        for (let d = 9.0; d < len - 7.0; d += step * 0.5) {
          // Stagger alternating left (-1) and right (+1) along the avenue!
          const side = idxAlong % 2 === 0 ? 1 : -1;
          idxAlong++;
          const lx = x0 + ux * d + px * offset * side;
          const lz = z0 + uz * d + pz * offset * side;
          if (Math.abs(lx) > 650 || Math.abs(lz) > 650) continue;
          if (lampTooClose(lx, lz)) continue;
          if (checker.isNearWater(lx, lz, 1.5)) continue;
          if (checker.isNearBuilding(lx, lz, 1.05)) continue;
          if (checker.isNearSportsOrWall(lx, lz, -0.2)) continue;
          if (checker.isNearBridge(lx, lz, 4.8)) continue;
          if (junctions.some((j) => Math.hypot(lx - j.pos[0], lz - j.pos[1]) < j.radius + 4.5)) continue;
          // Keep South Gate front plaza & Music College forecourt clean
          if (Math.hypot(lx - 248.1, lz - 510.9) < 56) continue;
          if (Math.hypot(lx - 200.8, lz - 289.2) < 52) continue;
          if (Math.hypot(lx + 40.16, lz - 20.32) < 26.5) continue;
          if (Math.hypot(lx + 200.0, lz + 228.0) < 30.0) continue;
          if (lx >= 312 && lx <= 398 && lz >= 122 && lz <= 192) continue;
          if (
            vehicularRoads.some((other) => {
              if (other.id === r.id) return false;
              const clearR = other.width * 0.5 + 1.05;
              for (let k = 0; k < other.points.length - 1; k++) {
                if (pointToSegDist(lx, lz, other.points[k][0], other.points[k][1], other.points[k + 1][0], other.points[k + 1][1]) < clearR) {
                  return true;
                }
              }
              return false;
            })
          ) continue;

          // Arm points INWARD toward road centerline: (-px * side, -pz * side)
          const inX = -px * side;
          const inZ = -pz * side;
          const yaw = Math.atan2(-inZ, inX);
          lampSpots.push({ x: lx, z: lz, yaw });
          if (lampSpots.length >= 340) break;
        }
        if (lampSpots.length >= 340) break;
      }
      if (lampSpots.length >= 340) break;
    }

    const lampGeos = buildCurvedLampGeos();
    const poleMat = isClay
      ? new THREE.MeshStandardMaterial({ color: '#c4cad2', roughness: 0.88 })
      : mats.lampPole;
    this.lampLensMat = isClay
      ? new THREE.MeshStandardMaterial({ color: '#eceff2', roughness: 0.5 })
      : new THREE.MeshStandardMaterial({
          color: '#fff4d6',
          emissive: new THREE.Color('#ffbe5e'),
          emissiveIntensity: 0.45,
          roughness: 0.2,
        });

    const dummy = new THREE.Object3D();
    if (lampSpots.length > 0) {
      const poleInst = new THREE.InstancedMesh(lampGeos.poleGeo, poleMat, lampSpots.length);
      const lensInst = new THREE.InstancedMesh(lampGeos.lensGeo, this.lampLensMat, lampSpots.length);
      poleInst.name = 'V10_StreetLamp_Poles';
      lensInst.name = 'V10_StreetLamp_Lenses';
      poleInst.frustumCulled = false;
      lensInst.frustumCulled = false;
      poleInst.castShadow = true;
      poleInst.receiveShadow = true;

      for (let i = 0; i < lampSpots.length; i++) {
        const s = lampSpots[i];
        const gy = getTerrainHeight(s.x, s.z);
        dummy.position.set(s.x, gy, s.z);
        dummy.rotation.set(0, s.yaw, 0);
        dummy.scale.setScalar(1);
        dummy.updateMatrix();
        poleInst.setMatrixAt(i, dummy.matrix);
        lensInst.setMatrixAt(i, dummy.matrix);
      }
      poleInst.instanceMatrix.needsUpdate = true;
      lensInst.instanceMatrix.needsUpdate = true;
      scene.add(poleInst, lensInst);
      drawCalls += 2;

      if (!isClay) {
        const glowGeo = new THREE.PlaneGeometry(7.6, 7.6);
        glowGeo.rotateX(-Math.PI / 2);
        this.lampGlowMat = new THREE.MeshBasicMaterial({
          map: createSoftGlowTexture(),
          transparent: true,
          opacity: 0.14,
          depthWrite: false,
          blending: THREE.AdditiveBlending,
          polygonOffset: true,
          polygonOffsetFactor: -1,
        });
        const glowInst = new THREE.InstancedMesh(glowGeo, this.lampGlowMat, lampSpots.length);
        glowInst.name = 'V10_StreetLamp_GroundGlows';
        glowInst.frustumCulled = false;
        glowInst.userData.skipGtao = true;
        for (let i = 0; i < lampSpots.length; i++) {
          const s = lampSpots[i];
          const gx = s.x + Math.cos(s.yaw) * 1.45;
          const gz = s.z - Math.sin(s.yaw) * 1.45;
          const mat4 = new THREE.Matrix4().makeTranslation(gx, 0.095, gz);
          glowInst.setMatrixAt(i, groundMatrix(mat4));
        }
        glowInst.instanceMatrix.needsUpdate = true;
        scene.add(glowInst);
        drawCalls++;
      }
    }

    // ------------------------------------------------------------------------
    // 2. Bailu Lake Scenic Shoreline Boulders & Boardwalk/Promenade Ground LEDs (2 DCs)
    // ------------------------------------------------------------------------
    const rockMats: THREE.Matrix4[] = [];
    // Boulders hugging the 4 Bailu Lake ecological islands
    for (const isl of data.islands || []) {
      const nRocks = isl.rx > 22 ? 22 : 14;
      for (let i = 0; i < nRocks; i++) {
        const a = (i / nRocks) * Math.PI * 2 + (rng() - 0.5) * 0.25;
        const rFrac = 0.86 + rng() * 0.16;
        const lx = Math.cos(a) * isl.rx * rFrac;
        const lz = Math.sin(a) * isl.rz * rFrac;
        const c = Math.cos(-isl.rot), s = Math.sin(-isl.rot);
        const wx = isl.center[0] + lx * c - lz * s;
        const wz = isl.center[1] + lx * s + lz * c;
        dummy.position.set(wx, -0.35 + rng() * 0.28, wz);
        dummy.rotation.set(rng() * 0.4, rng() * Math.PI * 2, rng() * 0.4);
        dummy.scale.set(0.65 + rng() * 0.95, 0.55 + rng() * 0.65, 0.65 + rng() * 0.85);
        dummy.updateMatrix();
        rockMats.push(dummy.matrix.clone());
      }
    }
    // Scenic lakeside boulders along non-bridge Bailu Lake outer banks
    const bailuPoly = data.waters[0]?.outer || [];
    for (let i = 0; i < bailuPoly.length; i += 3) {
      const a = bailuPoly[i];
      const b = bailuPoly[(i + 1) % bailuPoly.length];
      const mx = (a[0] + b[0]) * 0.5;
      const mz = (a[1] + b[1]) * 0.5;
      if (mx > 130 || mz < -10) continue; // Focus on Bailu Lake western/southern natural basin
      if (checker.isNearBridge(mx, mz, 9.0)) continue;
      if (Math.hypot(mx + 253.35, mz - 127.36) < 18) continue; // Clear of wooden dock
      dummy.position.set(mx, -0.32 + rng() * 0.22, mz);
      dummy.rotation.set(0, rng() * Math.PI * 2, 0);
      dummy.scale.set(0.7 + rng() * 0.8, 0.5 + rng() * 0.5, 0.7 + rng() * 0.8);
      dummy.updateMatrix();
      rockMats.push(dummy.matrix.clone());
    }

    const rockGeo = buildShorelineRockGeo();
    const rockMat = new THREE.MeshStandardMaterial({
      color: isClay ? '#cfd4da' : '#7b7870',
      roughness: 0.88,
      metalness: 0.02,
    });
    if (rockMats.length > 0) {
      const rockInst = new THREE.InstancedMesh(rockGeo, rockMat, rockMats.length);
      rockInst.name = 'V10_Bailu_Shoreline_Rocks';
      rockInst.frustumCulled = false;
      rockInst.receiveShadow = true;
      rockInst.layers.enable(lakeLayer);
      rockMats.forEach((m4, idx) => rockInst.setMatrixAt(idx, m4));
      rockInst.instanceMatrix.needsUpdate = true;
      scene.add(rockInst);
      drawCalls++;
    }

    // Warm Waterfront Boardwalk & Lakeside Promenade Ground LED Beads
    const ledPts: [number, number, number][] = [];
    // Wooden dock edges at (-253.35, 127.36) along axis [47.75, 26.42]
    const dockMid: [number, number] = [-253.35, 127.36];
    const dLen = Math.hypot(47.75, 26.42);
    const dux = 47.75 / dLen, duz = 26.42 / dLen;
    const dnx = -duz, dnz = dux;
    for (let u = -13.5; u <= 13.5; u += 2.7) {
      ledPts.push([dockMid[0] + dux * u + dnx * 1.42, 0.14, dockMid[1] + duz * u + dnz * 1.42]);
    }
    // Lakeside scenic promenade light beads spaced neatly outside Bailu Lake shoreline
    for (let i = 0; i < bailuPoly.length; i++) {
      const a = bailuPoly[i];
      const b = bailuPoly[(i + 1) % bailuPoly.length];
      const segL = Math.hypot(b[0] - a[0], b[1] - a[1]);
      if (segL < 10) continue;
      const ux = (b[0] - a[0]) / segL, uz = (b[1] - a[1]) / segL;
      const nx = -uz, nz = ux;
      for (let d = 4; d < segL - 3; d += 12) {
        const bx = a[0] + ux * d, bz = a[1] + uz * d;
        if (bx > 180 || bz < -45) continue;
        if (checker.isNearBridge(bx, bz, 6.0)) continue;
        for (const sgn of [-1, 1]) {
          const px = bx + nx * sgn * 1.45;
          const pz = bz + nz * sgn * 1.45;
          if (pointInPoly(px, pz, bailuPoly)) continue;
          if (checker.isNearRoad(px, pz, 0.2, false) || checker.isNearBuilding(px, pz, 0.8)) break;
          ledPts.push([px, getTerrainHeight(px, pz) + 0.19, pz]);
          break;
        }
        if (ledPts.length >= 110) break;
      }
      if (ledPts.length >= 110) break;
    }

    this.lakeLedMat = new THREE.MeshStandardMaterial({
      color: isClay ? '#e5e8ec' : '#ffdf9e',
      emissive: new THREE.Color(isClay ? '#000000' : '#ffaa44'),
      emissiveIntensity: isClay ? 0 : 0.45,
      roughness: 0.25,
    });
    if (ledPts.length > 0) {
      const ledGeo = new THREE.CylinderGeometry(0.09, 0.11, 0.24, 6);
      const ledInst = new THREE.InstancedMesh(ledGeo, this.lakeLedMat, ledPts.length);
      ledInst.name = 'V10_Bailu_Lakeside_LEDs';
      ledInst.frustumCulled = false;
      ledInst.layers.enable(lakeLayer);
      ledPts.forEach(([x, y, z], idx) => {
        dummy.position.set(x, y, z);
        dummy.rotation.set(0, 0, 0);
        dummy.scale.setScalar(1);
        dummy.updateMatrix();
        ledInst.setMatrixAt(idx, dummy.matrix);
      });
      ledInst.instanceMatrix.needsUpdate = true;
      scene.add(ledInst);
      drawCalls++;
    }

    // ------------------------------------------------------------------------
    // 3. Parked Cars (~45) in Verified Off-Road Parking Bays (2 DCs)
    // ------------------------------------------------------------------------
    interface VehicleSpot { x: number; z: number; yaw: number; color?: THREE.Color }
    const carPalette = ['#e6eaef', '#2b313a', '#9ea6b0', '#203c64', '#b8ab96', '#6c2424', '#4e5864'];
    const carSpots: VehicleSpot[] = [];

    // Helper: add a tidy row of parked vehicles (automatically skipping any road/building/water/stair conflict!)
    const addParkingRow = (
      x0: number,
      z0: number,
      rowDx: number,
      rowDz: number,
      carYaw: number,
      count: number,
      spacing: number,
      skipRoadCheck = false,
    ) => {
      const rl = Math.hypot(rowDx, rowDz) || 1;
      const ux = rowDx / rl, uz = rowDz / rl;
      for (let i = 0; i < count; i++) {
        const cx = x0 + ux * i * spacing;
        const cz = z0 + uz * i * spacing;
        if (checker.isNearWater(cx, cz, 2.0)) continue;
        if (checker.isNearBuilding(cx, cz, 1.3)) continue;
        if (checker.isNearBridge(cx, cz, 6.0)) continue;
        if (!skipRoadCheck && checker.isNearRoad(cx, cz, 0.5, false)) continue;
        if (checker.isNearSportsOrWall(cx, cz, 0)) continue;
        carSpots.push({
          x: cx,
          z: cz,
          yaw: carYaw + (rng() - 0.5) * 0.06,
          color: new THREE.Color(carPalette[Math.floor(rng() * carPalette.length)]),
        });
      }
    };

    // Real-world parking zones (calibrated against 2026-12-26 8K drone aerials):
    // a) Phoenix Canteen West Upper Plaza (aerial-verified bay)
    addParkingRow(368.0, -39.0, 0.1, 1.0, 1.48, 5, 3.1, true);
    // b) Admin Tower East / North-East parking bays (outside radial crescent)
    addParkingRow(262.0, 252.0, -0.45, 0.89, 2.05, 8, 3.1);
    addParkingRow(246.0, 215.0, 0.72, 0.69, 0.76, 6, 3.1);
    addParkingRow(286.0, 286.0, 0.05, 1.0, 1.52, 6, 3.1);
    // c) Zheng Nianjin Library East/North service parking strip
    addParkingRow(214.0, -56.0, 0.58, 0.81, -0.62, 7, 3.1);
    addParkingRow(226.0, -16.0, 0.58, 0.81, -0.62, 6, 3.1);
    // d) Mechatronics & Academic Labs North-West off-road service aprons
    addParkingRow(-42.0, -206.0, 0.70, -0.71, 0.78, 7, 3.1);
    addParkingRow(52.0, -218.0, 0.72, -0.69, 0.76, 6, 3.1);
    addParkingRow(14.0, -280.0, 0.70, -0.71, 0.78, 6, 3.1);
    // e) North Dorms / Zijing & Sports Hall service aprons
    addParkingRow(268.0, -352.0, 0.75, -0.66, 0.72, 6, 3.1);
    addParkingRow(328.0, -392.0, 0.68, -0.73, 0.80, 6, 3.1);
    addParkingRow(304.0, -456.0, 0.0, 1.0, 1.57, 6, 3.1);
    // f) Teaching C-G & Wang Yuanxing / Music College off-road bays
    addParkingRow(-138.0, 42.0, 0.84, 0.54, -0.57, 6, 3.1);
    addParkingRow(-252.0, -64.0, 0.72, 0.69, 0.76, 6, 3.1);
    addParkingRow(305.0, 108.0, 0.70, 0.71, -0.78, 6, 3.1);

    const finalCars = carSpots.slice(0, 46);
    const carGeos = buildParkedCarGeos();
    const carBodyMat = new THREE.MeshStandardMaterial({
      color: isClay ? '#dce0e6' : '#ffffff',
      roughness: isClay ? 0.88 : 0.34,
      metalness: isClay ? 0.0 : 0.38,
    });
    const carTrimMat = new THREE.MeshStandardMaterial({
      color: isClay ? '#b8c0ca' : '#1b2430',
      roughness: isClay ? 0.88 : 0.22,
      metalness: isClay ? 0.0 : 0.45,
    });
    if (finalCars.length > 0) {
      const carBodyInst = new THREE.InstancedMesh(carGeos.bodyGeo, carBodyMat, finalCars.length);
      const carTrimInst = new THREE.InstancedMesh(carGeos.trimGeo, carTrimMat, finalCars.length);
      carBodyInst.name = 'V10_ParkedCars_Body';
      carTrimInst.name = 'V10_ParkedCars_Trim';
      carBodyInst.frustumCulled = false;
      carTrimInst.frustumCulled = false;
      carBodyInst.castShadow = true;
      carBodyInst.receiveShadow = true;

      for (let i = 0; i < finalCars.length; i++) {
        const c = finalCars[i];
        const m4 = new THREE.Matrix4().makeRotationY(c.yaw);
        m4.setPosition(c.x, 0.03, c.z);
        groundMatrix(m4);
        carBodyInst.setMatrixAt(i, m4);
        carTrimInst.setMatrixAt(i, m4);
        if (!isClay && c.color) carBodyInst.setColorAt(i, c.color);
      }
      carBodyInst.instanceMatrix.needsUpdate = true;
      carTrimInst.instanceMatrix.needsUpdate = true;
      if (carBodyInst.instanceColor) carBodyInst.instanceColor.needsUpdate = true;
      scene.add(carBodyInst, carTrimInst);
      drawCalls += 2;
    }

    // ------------------------------------------------------------------------
    // 4. HQU Iconic White Electric Campus Shuttle Buses / 小白车 (6 units, 2 DCs)
    // ------------------------------------------------------------------------
    const shuttleCandidates: [number, number, number][] = [
      [285.0, 445.0, -0.56],  // South Gate inside east layby
      [258.0, 316.0, 0.22],   // Admin Tower east shoulder
      [206.0, 42.0, -0.78],   // Library south-east layby
      [338.0, 20.0, -0.62],   // Zhixue/Boxue triangle shoulder
      [158.0, -148.0, 0.72],  // Bowen Rd north-canal layby
      [-158.0, -172.0, 0.78], // West Gate inside layby
      [352.0, -278.0, 0.70],  // Zijing / Track south layby
      [414.0, 96.0, -0.45],   // Phoenix south layby
    ];
    const shuttleSpots: [number, number, number][] = [];
    for (const [sx, sz, syaw] of shuttleCandidates) {
      if (shuttleSpots.length >= 6) break;
      if (checker.isNearWater(sx, sz, 1.5) || checker.isNearBuilding(sx, sz, 1.0)) continue;
      shuttleSpots.push([sx, sz, syaw]);
    }
    const shuttleGeos = buildCampusShuttleGeos();
    const shuttleBodyMat = new THREE.MeshStandardMaterial({
      color: isClay ? '#e4e8ed' : '#f4f6f8',
      roughness: 0.36,
      metalness: 0.15,
    });
    const shuttleDarkMat = new THREE.MeshStandardMaterial({
      color: isClay ? '#b8c0ca' : '#22313f',
      roughness: 0.42,
      metalness: 0.25,
    });
    if (shuttleSpots.length > 0) {
      const shBody = new THREE.InstancedMesh(shuttleGeos.bodyGeo, shuttleBodyMat, shuttleSpots.length);
      const shDark = new THREE.InstancedMesh(shuttleGeos.darkGeo, shuttleDarkMat, shuttleSpots.length);
      shBody.name = 'V10_CampusShuttles_Body';
      shDark.name = 'V10_CampusShuttles_Dark';
      shBody.frustumCulled = false;
      shDark.frustumCulled = false;
      shBody.castShadow = true;
      shBody.receiveShadow = true;
      shuttleSpots.forEach(([x, z, yaw], i) => {
        const m4 = new THREE.Matrix4().makeRotationY(yaw);
        m4.setPosition(x, 0.04, z);
        groundMatrix(m4);
        shBody.setMatrixAt(i, m4);
        shDark.setMatrixAt(i, m4);
      });
      shBody.instanceMatrix.needsUpdate = true;
      shDark.instanceMatrix.needsUpdate = true;
      scene.add(shBody, shDark);
      drawCalls += 2;
    }

    // ------------------------------------------------------------------------
    // 5. Tidy Shared Campus Bicycle Rows (~180 bikes, 2 DCs)
    // ------------------------------------------------------------------------
    const bikeColors = ['#2e86de', '#f2b705', '#1fa67a', '#d9534f', '#5c6b73'];
    const bikeSpots: VehicleSpot[] = [];

    const addBikeRow = (x0: number, z0: number, dx: number, dz: number, count: number) => {
      const l = Math.hypot(dx, dz) || 1;
      const ux = dx / l, uz = dz / l;
      const bikeYaw = Math.atan2(-ux, uz); // Parked perpendicular to row line
      for (let i = 0; i < count; i++) {
        const bx = x0 + ux * i * 0.78;
        const bz = z0 + uz * i * 0.78;
        if (checker.isNearWater(bx, bz, 1.5)) continue;
        if (checker.isNearBuilding(bx, bz, 0.85)) continue;
        if (checker.isNearRoad(bx, bz, 0.25, false)) continue;
        if (checker.isNearBridge(bx, bz, 4.5)) continue;
        bikeSpots.push({
          x: bx,
          z: bz,
          yaw: bikeYaw + (rng() - 0.5) * 0.14,
          color: new THREE.Color(bikeColors[Math.floor(rng() * bikeColors.length)]),
        });
      }
    };

    // Authentic campus bike racks beside dorms, canteens, library & teaching blocks
    addBikeRow(432.0, -24.0, 0.0, 1.0, 16);   // Phoenix Canteen east/Phoenix Rd side
    addBikeRow(432.0, -68.0, 0.0, 1.0, 16);   // Phoenix 2#-3# side apron
    addBikeRow(438.0, -138.0, 0.2, -1.0, 16); // Phoenix 4#-5# apron
    addBikeRow(452.0, 56.0, 1.0, -0.08, 18);  // Phoenix 1# south / East Gate bike rack
    addBikeRow(286.0, -126.0, 0.8, 0.6, 16);  // Citong 1# courtyard edge
    addBikeRow(262.0, -196.0, 0.8, 0.6, 14);  // Citong 2# courtyard edge
    addBikeRow(212.0, -214.0, 0.7, 0.7, 16);  // Citong 3# apron
    addBikeRow(188.0, -248.0, 0.7, 0.7, 16);  // Zijing 3# / Canteen bike rack
    addBikeRow(124.0, -356.0, 0.7, 0.7, 16);  // Zijing Canteen 1/2 rack
    addBikeRow(238.0, -392.0, 0.7, 0.7, 16);  // Lianyuan B/C dorm rack
    addBikeRow(192.0, -478.0, 0.7, 0.7, 16);  // Meiyuan dorm rack
    addBikeRow(206.0, -48.0, 0.58, 0.81, 18); // Zheng Nianjin Library east rack
    addBikeRow(74.0, -152.0, 0.74, -0.67, 16);// Mechatronics NE side bay
    addBikeRow(18.0, -210.0, 0.74, -0.67, 16);// Civil/Arch lab side rack
    addBikeRow(-64.0, 66.0, 0.84, 0.54, 18);  // Teaching C-G side rack
    addBikeRow(-156.0, 128.0, 0.84, 0.54, 18);// Teaching E-F side rack
    addBikeRow(-234.0, 18.0, 0.84, 0.54, 16); // Teaching G / Wang Yuanxing rack
    addBikeRow(356.0, 132.0, 0.6, 0.8, 14);   // Music College side rack
    addBikeRow(262.0, 342.0, -0.5, 0.86, 16); // Admin Tower east side rack

    const finalBikes = bikeSpots.slice(0, 185);
    const bikeGeos = buildSharedBikeGeos();
    const bikeFrameMat = new THREE.MeshStandardMaterial({
      color: isClay ? '#d4dae0' : '#ffffff',
      roughness: 0.42,
      metalness: 0.35,
    });
    const bikeDarkMat = new THREE.MeshStandardMaterial({
      color: isClay ? '#b2bac4' : '#25292e',
      roughness: 0.82,
      metalness: 0.15,
    });
    if (finalBikes.length > 0) {
      const bfInst = new THREE.InstancedMesh(bikeGeos.frameGeo, bikeFrameMat, finalBikes.length);
      const bdInst = new THREE.InstancedMesh(bikeGeos.darkGeo, bikeDarkMat, finalBikes.length);
      bfInst.name = 'V10_SharedBikes_Frame';
      bdInst.name = 'V10_SharedBikes_Wheels';
      bfInst.frustumCulled = false;
      bdInst.frustumCulled = false;
      for (let i = 0; i < finalBikes.length; i++) {
        const b = finalBikes[i];
        const m4 = new THREE.Matrix4().makeRotationY(b.yaw);
        m4.setPosition(b.x, 0.02, b.z);
        groundMatrix(m4);
        bfInst.setMatrixAt(i, m4);
        bdInst.setMatrixAt(i, m4);
        if (!isClay && b.color) bfInst.setColorAt(i, b.color);
      }
      bfInst.instanceMatrix.needsUpdate = true;
      bdInst.instanceMatrix.needsUpdate = true;
      if (bfInst.instanceColor) bfInst.instanceColor.needsUpdate = true;
      scene.add(bfInst, bdInst);
      drawCalls += 2;
    }

    this.stats = {
      drawCalls,
      streetLamps: lampSpots.length,
      lakesideRocks: rockMats.length,
      lakesideLeds: ledPts.length,
      parkedCars: finalCars.length,
      campusShuttles: shuttleSpots.length,
      sharedBikes: finalBikes.length,
    };
  }

  public update(_dt: number, elapsed: number, nightFactor: number) {
    // Gently brighten streetlamp lenses & lakeside LED beads during golden hour (nightFactor ~0.35) and full night (1.0)
    const glowFactor = THREE.MathUtils.clamp((nightFactor - 0.08) / 0.92, 0, 1);
    const pulse = 1.0 + Math.sin(elapsed * 1.8) * 0.03;
    this.lampLensMat.emissiveIntensity = (0.35 + glowFactor * 3.4) * pulse;
    this.lakeLedMat.emissiveIntensity = (0.28 + glowFactor * 2.6) * pulse;
    if (this.lampGlowMat) {
      this.lampGlowMat.opacity = 0.05 + glowFactor * 0.52;
    }
  }
}
