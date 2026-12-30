import { getTerrainHeight } from './terrainElevation';
import * as THREE from 'three';
import type { CampusData } from '../types';
import type { CampusMaterials } from './materials';
import type { BuiltCampusResult } from './campusBuilder';
import type { LoadedBlenderAssets } from './blenderCampusLoader';
import {
  CampusExclusionChecker,
  CampusFloraV10,
  mulberry32,
  type FloraStats,
} from './campusFloraV10';
import { CampusPropsV10, type PropsStats } from './campusPropsV10';

/**
 * V10.0 Cinematic Foliage Mode:
 * Campus vegetation is ON by default to deliver rich Xiamen subtropical canopy depth
 * and roadside slope perspective cues. Pass `?trees=0` in the URL for bare-earth inspection.
 */
export const SHOW_CAMPUS_TREES =
  typeof window !== 'undefined' &&
  new URLSearchParams(window.location.search).get('trees') !== '0';

interface EgretAgent {
  group: THREE.Group;
  leftWing: THREE.Mesh;
  rightWing: THREE.Mesh;
  cx: number;
  cz: number;
  rx: number;
  rz: number;
  alt: number;
  speed: number;
  phase: number;
}

interface VehicleAgent {
  group: THREE.Group;
  path: THREE.Vector3[];
  t: number;
  speed: number;
  headlightMat: THREE.MeshStandardMaterial;
  taillightMat: THREE.MeshStandardMaterial;
}

export class LivingWorld {
  private egrets: EgretAgent[] = [];
  private vehicles: VehicleAgent[] = [];
  private fountainJets: THREE.Points[];
  private floraV10: CampusFloraV10 | null = null;
  private propsV10: CampusPropsV10 | null = null;
  private treesVisible: boolean = SHOW_CAMPUS_TREES;
  private sceneRef: THREE.Scene;
  private dataRef: CampusData;
  private builtRef: BuiltCampusResult;
  private checkerRef: CampusExclusionChecker;
  private isClayRef: boolean;

  constructor(
    scene: THREE.Scene,
    data: CampusData,
    mats: CampusMaterials,
    built: BuiltCampusResult,
    blenderAssets: LoadedBlenderAssets,
    isClay = blenderAssets.campusMode === 'v4_clay',
  ) {
    this.fountainJets = built.fountainJets;
    this.sceneRef = scene;
    this.dataRef = data;
    this.builtRef = built;
    this.isClayRef = isClay;
    const isFullV4 = blenderAssets.campusMode !== 'legacy';
    const checker = new CampusExclusionChecker(data, built, isFullV4);
    this.checkerRef = checker;

    // 1. V10.0 Sculpted Multi-Species HQU Subtropical Flora (default ON, ?trees=0 to hide)
    if (SHOW_CAMPUS_TREES) {
      this.floraV10 = new CampusFloraV10(scene, data, built, checker, isClay);
    }

    // 2. V10.0 Street Micro-Landscape (320 curved-arm lamps, Bailu rocks/LEDs, cars/shuttles/bikes)
    this.propsV10 = new CampusPropsV10(scene, data, mats, built, checker, isClay);

    // 3. Preserve original animated Bailu Lake Egret flock & Jimei Ave dynamic traffic
    if (!isClay) {
      this.buildEgretFlock(scene);
      this.buildJimeiTraffic(scene, built.jimeiPathA, built.jimeiPathB);
    }

    // Publish B-line V10.0 diagnostics for runtime inspection without modifying main.ts
    if (typeof window !== 'undefined') {
      (window as unknown as Record<string, unknown>).__HQU_V10_B__ = {
        treesEnabled: SHOW_CAMPUS_TREES,
        isClay,
        flora: this.floraV10?.stats ?? null,
        props: this.propsV10?.stats ?? null,
      } as {
        treesEnabled: boolean;
        isClay: boolean;
        flora: FloraStats | null;
        props: PropsStats | null;
      };
    }
  }

  private buildEgretFlock(scene: THREE.Scene) {
    const whiteMat = new THREE.MeshStandardMaterial({ color: '#f8fafc', roughness: 0.65, side: THREE.DoubleSide });
    const bodyGeo = new THREE.ConeGeometry(0.18, 1.15, 6);
    bodyGeo.rotateX(Math.PI / 2);
    const wingGeo = new THREE.PlaneGeometry(1.35, 0.42);
    wingGeo.translate(0.67, 0, 0);

    const rng = mulberry32(777);
    for (let i = 0; i < 18; i++) {
      const g = new THREE.Group();
      const body = new THREE.Mesh(bodyGeo, whiteMat);
      g.add(body);

      const leftWing = new THREE.Mesh(wingGeo, whiteMat);
      leftWing.rotation.x = -Math.PI / 2;
      const rightWing = new THREE.Mesh(wingGeo, whiteMat);
      rightWing.rotation.x = -Math.PI / 2;
      rightWing.scale.x = -1;
      g.add(leftWing, rightWing);

      const scale = 0.85 + rng() * 0.45;
      g.scale.setScalar(scale);
      scene.add(g);

      this.egrets.push({
        group: g,
        leftWing,
        rightWing,
        cx: -65 + (rng() - 0.5) * 180,
        cz: 270 + (rng() - 0.5) * 170,
        rx: 55 + rng() * 95,
        rz: 40 + rng() * 75,
        alt: 9 + rng() * 24,
        speed: 0.14 + rng() * 0.14,
        phase: rng() * Math.PI * 2,
      });
    }
  }

  private buildJimeiTraffic(scene: THREE.Scene, pathA: THREE.Vector3[], pathB: THREE.Vector3[]) {
    if (pathA.length < 2 || pathB.length < 2) return;
    const carColors = ['#dce2e8', '#2a313b', '#8c96a0', '#1d3c6a', '#7c2020', '#c7b89c'];
    const glassMat = new THREE.MeshStandardMaterial({ color: '#1b2b3b', roughness: 0.18, metalness: 0.6 });
    const wheelMat = new THREE.MeshStandardMaterial({ color: '#1b1d20', roughness: 0.9 });

    const spawnVehicle = (path: THREE.Vector3[], t: number, isBrt: boolean, colorIdx: number) => {
      const g = new THREE.Group();
      const bodyMat = new THREE.MeshStandardMaterial({
        color: isBrt ? '#146cb8' : carColors[colorIdx % carColors.length],
        roughness: 0.35,
        metalness: 0.38,
      });

      const headlightMat = new THREE.MeshStandardMaterial({
        color: '#fffce8',
        emissive: new THREE.Color('#fff5cc'),
        emissiveIntensity: 0.2,
      });
      const taillightMat = new THREE.MeshStandardMaterial({
        color: '#b81c1c',
        emissive: new THREE.Color('#ff2b2b'),
        emissiveIntensity: 0.3,
      });

      if (isBrt) {
        const hull = new THREE.Mesh(new THREE.BoxGeometry(2.6, 2.5, 11.8), bodyMat);
        hull.position.y = 1.6;
        hull.castShadow = true;
        g.add(hull);
        const topWhite = new THREE.Mesh(
          new THREE.BoxGeometry(2.62, 0.75, 11.82),
          new THREE.MeshStandardMaterial({ color: '#f1f5f9', roughness: 0.4 }),
        );
        topWhite.position.y = 2.6;
        g.add(topWhite);
        const win = new THREE.Mesh(new THREE.BoxGeometry(2.66, 1.05, 10.6), glassMat);
        win.position.y = 1.95;
        g.add(win);
        const hl = new THREE.Mesh(new THREE.BoxGeometry(2.1, 0.3, 0.15), headlightMat);
        hl.position.set(0, 0.9, 5.92);
        const tl = new THREE.Mesh(new THREE.BoxGeometry(2.1, 0.3, 0.15), taillightMat);
        tl.position.set(0, 0.9, -5.92);
        g.add(hl, tl);
      } else {
        const lower = new THREE.Mesh(new THREE.BoxGeometry(1.92, 0.72, 4.4), bodyMat);
        lower.position.y = 0.65;
        lower.castShadow = true;
        g.add(lower);
        const cabin = new THREE.Mesh(new THREE.BoxGeometry(1.72, 0.62, 2.35), glassMat);
        cabin.position.set(0, 1.24, -0.2);
        g.add(cabin);
        for (const wx of [-0.92, 0.92]) {
          for (const wz of [-1.35, 1.35]) {
            const w = new THREE.Mesh(new THREE.CylinderGeometry(0.34, 0.34, 0.24, 10), wheelMat);
            w.rotation.z = Math.PI / 2;
            w.position.set(wx, 0.34, wz);
            g.add(w);
          }
        }
        const hl = new THREE.Mesh(new THREE.BoxGeometry(1.5, 0.2, 0.1), headlightMat);
        hl.position.set(0, 0.68, 2.22);
        const tl = new THREE.Mesh(new THREE.BoxGeometry(1.5, 0.2, 0.1), taillightMat);
        tl.position.set(0, 0.68, -2.22);
        g.add(hl, tl);
      }

      scene.add(g);
      this.vehicles.push({
        group: g,
        path,
        t,
        speed: isBrt ? 0.015 : 0.02 + (colorIdx % 3) * 0.005,
        headlightMat,
        taillightMat,
      });
    };

    for (let i = 0; i < 10; i++) {
      spawnVehicle(pathA, i / 10, i % 4 === 0, i);
      spawnVehicle(pathB, (i + 0.35) / 10, i % 5 === 0, i + 3);
    }
  }

  private samplePath(path: THREE.Vector3[], t: number, outPos: THREE.Vector3, outNext: THREE.Vector3) {
    const n = path.length - 1;
    const scaled = (((t % 1) + 1) % 1) * n;
    const idx = Math.floor(scaled);
    const frac = scaled - idx;
    const p0 = path[idx];
    const p1 = path[Math.min(n, idx + 1)];
    outPos.lerpVectors(p0, p1, frac);
    outNext.copy(p1);
  }

  public getTreesVisible(): boolean {
    return this.treesVisible;
  }

  public setTreesVisible(visible: boolean): boolean {
    this.treesVisible = visible;
    if (visible && !this.floraV10) {
      this.floraV10 = new CampusFloraV10(
        this.sceneRef,
        this.dataRef,
        this.builtRef,
        this.checkerRef,
        this.isClayRef,
      );
    }
    this.floraV10?.setVisible(visible);
    if (typeof window !== 'undefined') {
      const diag = (window as unknown as Record<string, unknown>).__HQU_V10_B__ as Record<string, unknown> | undefined;
      if (diag) {
        diag.treesEnabled = visible;
        diag.flora = this.floraV10?.stats ?? null;
      }
    }
    return this.treesVisible;
  }

  public update(dt: number, elapsed: number, nightFactor: number) {
    this.floraV10?.update(elapsed);
    this.propsV10?.update(dt, elapsed, nightFactor);

    for (const e of this.egrets) {
      const a = elapsed * e.speed + e.phase;
      const x = e.cx + Math.cos(a) * e.rx;
      const z = e.cz + Math.sin(a) * e.rz;
      const y = e.alt + Math.sin(elapsed * 0.9 + e.phase) * 2.1;
      const nx = e.cx + Math.cos(a + 0.05) * e.rx;
      const nz = e.cz + Math.sin(a + 0.05) * e.rz;
      e.group.position.set(x, y, z);
      e.group.lookAt(nx, y, nz);

      const flap = Math.sin(elapsed * 5.8 + e.phase * 3) * 0.52;
      e.leftWing.rotation.z = flap;
      e.rightWing.rotation.z = -flap;
    }

    for (const fj of this.fountainJets) {
      const attr = fj.geometry.attributes.position as THREE.BufferAttribute;
      const a = attr.array as Float32Array;
      const { bx, bz } = fj.userData as { bx: number; bz: number };
      const count = a.length / 3;
      for (let i = 0; i < count; i++) {
        const phase = (elapsed * 1.05 + i * 0.045) % 1;
        const ang = -Math.PI * 0.85 + (i / count) * Math.PI * 1.45;
        const rad = 11.8 + phase * 4.6;
        const h = 3.8 * phase * (1 - phase) * 3.1 + 0.35;
        a[i * 3] = bx + Math.cos(ang) * rad;
        a[i * 3 + 1] = h;
        a[i * 3 + 2] = bz + Math.sin(ang) * rad;
      }
      attr.needsUpdate = true;
    }

    const pos = new THREE.Vector3();
    const next = new THREE.Vector3();
    const headIntensity = 0.25 + nightFactor * 2.8;
    const tailIntensity = 0.35 + nightFactor * 2.4;
    for (const v of this.vehicles) {
      v.t = (v.t + dt * v.speed) % 1;
      this.samplePath(v.path, v.t, pos, next);
      pos.y += getTerrainHeight(pos.x, pos.z);
      v.group.position.copy(pos);
      v.group.lookAt(next.x, pos.y, next.z);
      v.headlightMat.emissiveIntensity = headIntensity;
      v.taillightMat.emissiveIntensity = tailIntensity;
    }
  }
}
