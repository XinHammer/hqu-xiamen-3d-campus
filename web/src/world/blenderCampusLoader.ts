import * as THREE from 'three';
import { applySignageGlow, finishArchitecture, type SignageGlowKind } from './surfaceDetail';
import { lakeLayer } from './lakeReflection';
import { GLTFLoader, type GLTF } from 'three/examples/jsm/loaders/GLTFLoader.js';
import { DRACOLoader } from 'three/examples/jsm/loaders/DRACOLoader.js';
import { MeshoptDecoder } from 'three/examples/jsm/libs/meshopt_decoder.module.js';
import type { CampusMaterials } from './materials';
import type { BuildingFeature } from '../types';
import { SHOW_CAMPUS_TREES } from './livingWorld';
import { getTerrainHeight, isTerrainEnabled } from './terrainElevation';
import { sportsPads } from './terrainGrid';

export type CampusMode = 'v4' | 'v4_clay' | 'legacy';

const ASSET_BASE = import.meta.env.BASE_URL;

export interface CampusRouteConfig {
  mode: CampusMode;
  isFullV4: boolean;
  isClay: boolean;
  isWhitebox: boolean;
  heroOnly: boolean;
  southGateVariant: string;
  adminTowerVariant: string;
  library: { v4: boolean; selected: boolean; variant: string; file: string };
}

export interface StreamProgressInfo {
  loadedV4: number;
  totalV4: number;
  loadedAll: number;
  totalAll: number;
  activeLabel: string | null;
  activePct: number | null;
  priorityLabel: string | null;
  failedCount: number;
  done: boolean;
  lod0Ready?: boolean;
}

export interface CameraPriorityHint {
  pos: [number, number, number];
  lookPoint: [number, number, number];
  frustum: THREE.Frustum;
}

export interface LoadedBlenderAssets {
  foliagePrototypes: {
    phoenix: THREE.Object3D | null;
    palm: THREE.Object3D | null;
    banyan: THREE.Object3D | null;
    shrub: THREE.Object3D | null;
  };
  campusMode: CampusMode;
  prioritizeAsset: (assetId: string) => void;
  retryFailedAssets: () => Promise<void>;
  getStreamStats: () => {
    mode: CampusMode;
    loadedIds: string[];
    pendingIds: string[];
    failedIds: string[];
    lod0RemainingIds: string[];
    lod0ReadyMs: number | null;
    stage0Ms: number;
    allReadyMs: number | null;
    v4Count: number;
    v4Total: number;
  };
  getSouthGateStaticBasins: () => THREE.Object3D[];
  deferredReady?: Promise<void>;
}

const V4_ASSET_VER = '6.0';
const V7_ASSET_VER = '7.0';
const V72_ASSET_VER = '7.2';
const V80_ASSET_VER = '8.0';
const V81_ASSET_VER = '8.1';
const V95_ASSET_VER = '9.5';

export const V4_ASSET_LABELS: Record<string, string> = {
  south_gate: '南门 V4（8K 精修门房与角花池）',
  admin_tower: '行政研发大楼 / 博士帽主楼 V4（36 格藻井与双连桥）',
  campus_grounds: '校内场地景观、30 片球场、50m 露天泳池、弯月广场与 2026 实景闭合围墙 V8.1',
  library: '郑年锦图书馆 V4（6 天窗白棚与红 L 梁）',
  corridor: '683m 教学长廊 V4（112 格拼花与双层桁架桥）',
  wangyuanxing: '王源兴国际会议中心 V4',
  west_gate: '华侨大学西门 V4（廖承志校名与李豆林校训影壁）',
  teaching_cg: 'C–G 区 31 栋教学楼与 4 座红瓦阶梯合厅 V4',
  lin_plaza: '林广场学术交流中心 V4',
  phoenix_dorms: '凤凰苑 1#–5# 与凤凰餐厅南端双绿坡大台阶/白塔 V8.0',
  sports_music: '400m 标准田径场、体育场馆与李碧葱音乐舞蹈学院 V7.2',
  north_dorms: '北区刺桐/紫荆/莲梅苑与双餐厅 V4（刺桐碑与毓秀侨苑）',
  academic_labs: '机电东南 15 级大台阶、机电西南四柱百叶大台阶与实验楼群 V9.5',
  city_context: '东门（凤凰苑 / 小吃街口）、龙舟码头与 8 座跨河石桥 V8.1',
};

// Only an explicit library selection opts in to the independent review camera / isolation.
export function libraryRoute(params: URLSearchParams) {
  const key = params.get('library')?.toLowerCase();
  const v4 = key === 'v4' || key === 'v4_clay';
  const selected = v4 || key === 'legacy';
  const variant = v4 ? key : 'legacy';
  const revision = ['127.0.0.1', 'localhost'].includes(location.hostname) ? params.get('libraryReview') : null;
  const version = revision && /^[a-z0-9_]+$/.test(revision) ? revision : V4_ASSET_VER;
  const file = v4 ? `${ASSET_BASE}models/hero_library_${variant}.glb?v=${version}` : `${ASSET_BASE}models/hero_library.glb?v=14`;
  return { v4, selected, variant, file };
}

export function resolveCampusRoute(params: URLSearchParams): CampusRouteConfig {
  const isWhitebox = params.get('whitebox') === '1';
  const campusParam = (params.get('campus') || '').toLowerCase();
  const explicitSg = params.get('southGate')?.toLowerCase();
  const explicitLib = params.get('library')?.toLowerCase();
  const libRoute = libraryRoute(params);

  let mode: CampusMode = 'v4';
  if (isWhitebox || campusParam === 'legacy') {
    mode = 'legacy';
  } else if (campusParam === 'v4_clay') {
    mode = 'v4_clay';
  } else if (campusParam === 'v4') {
    mode = 'v4';
  } else if (explicitSg && !['v4', 'v4_clay'].includes(explicitSg)) {
    mode = 'legacy';
  } else if (explicitLib === 'legacy') {
    mode = 'legacy';
  } else if (explicitSg === 'v4_clay' || explicitLib === 'v4_clay') {
    mode = 'v4_clay';
  }

  const isFullV4 = mode === 'v4' || mode === 'v4_clay';
  const isClay = mode === 'v4_clay';

  const southGateVariant = explicitSg || (isFullV4 ? mode : 'v3');
  const adminTowerVariant = (params.get('adminTower') || (isFullV4 ? mode : southGateVariant === 'v3' || southGateVariant === 'v3_clay' ? southGateVariant : 'legacy')).toLowerCase();

  // In full V4 mode, library always uses V4 unless explicitly overridden via ?library=
  const effectiveLibrary = isFullV4 && !libRoute.selected
    ? {
        v4: true,
        selected: false,
        variant: mode,
        file: `${ASSET_BASE}models/hero_library_${mode}.glb?v=${V4_ASSET_VER}`,
      }
    : libRoute;

  const heroOnly = (isFullV4 || effectiveLibrary.selected) && params.get('heroOnly') === '1';

  return {
    mode,
    isFullV4,
    isClay,
    isWhitebox,
    heroOnly,
    southGateVariant,
    adminTowerVariant,
    library: effectiveLibrary,
  };
}

async function fetchArrayBufferWithRetry(
  url: string,
  attempts = 3,
  onBytesProgress?: (pct: number) => void,
  stallTimeoutMs = 28000,
): Promise<ArrayBuffer> {
  let lastErr: unknown;
  for (let i = 1; i <= attempts; i++) {
    const controller = new AbortController();
    let timer = window.setTimeout(() => controller.abort(), stallTimeoutMs);
    const resetTimer = () => {
      window.clearTimeout(timer);
      timer = window.setTimeout(() => controller.abort(), stallTimeoutMs);
    };
    try {
      const noCache = new URLSearchParams(window.location.search).get('nocache') === '1';
      const res = await fetch(url, {
        credentials: 'same-origin',
        cache: noCache ? 'no-store' : 'default',
        signal: controller.signal,
      });
      if (!res.ok) throw new Error(`HTTP ${res.status} (${url})`);
      const totalBytes = Number(res.headers.get('content-length') || 0);
      if (res.body && onBytesProgress) {
        const reader = res.body.getReader();
        const chunks: Uint8Array[] = [];
        let received = 0;
        let lastEmit = 0;
        for (;;) {
          const { done, value } = await reader.read();
          if (done) break;
          resetTimer();
          if (value) {
            chunks.push(value);
            received += value.byteLength;
            const now = performance.now();
            if (totalBytes > 0 && now - lastEmit > 110) {
              lastEmit = now;
              onBytesProgress(Math.min(99, Math.round((received / totalBytes) * 100)));
            }
          }
        }
        window.clearTimeout(timer);
        const merged = new Uint8Array(received);
        let offset = 0;
        for (const c of chunks) {
          merged.set(c, offset);
          offset += c.byteLength;
        }
        onBytesProgress(100);
        return merged.buffer;
      }
      const buf = await res.arrayBuffer();
      window.clearTimeout(timer);
      onBytesProgress?.(100);
      return buf;
    } catch (err) {
      window.clearTimeout(timer);
      lastErr = err;
      if (i < attempts) {
        await new Promise((r) => setTimeout(r, 600 * Math.pow(2, i - 1)));
      }
    }
  }
  throw lastErr instanceof Error ? lastErr : new Error(`网络请求失败 (${url})`);
}

function yieldToMainThread(): Promise<void> {
  // Use a short macrotask yield instead of requestAnimationFrame so background/unfocused tabs
  // never throttle or freeze campus streaming, while still giving foreground frames breathing room!
  return new Promise((resolve) => window.setTimeout(resolve, 16));
}

interface V4StreamItem {
  id: string;
  file: string;
  label: string;
  shortLabel: string;
  stage: 0 | 1 | 2;
  isCoreV4Hero: boolean;
  isV4Group: boolean;
  castShadow: boolean;
  /** World-space anchor spheres [x, z, radius] for camera-frustum & distance dynamic prioritization */
  anchors: [number, number, number][];
}

/**
 * Loads all Draco-compressed Blender .glb architectural heroes & botanical alpha-card prototypes:
 * - Default Full-Campus V4 Mode: 12 V4 hero groups (69 campus buildings, 100% coverage) + lightweight
 *   1.08 MB campus_city_context_v4.glb, orchestrated in 3 strict priority stages:
 *     Stage 0 (blocking splash gate, ~1.28 MB): South Gate V4 + Admin Tower V4 + foliage prototypes
 *     Stage 1 (central axis, concurrency <= 2): Library V4 -> 683m Corridor V4 -> Wang Yuanxing V4 -> West Gate V4
 *     Stage 2 (full campus districts, concurrency <= 2): Teaching C-G -> Lin Plaza -> Phoenix Dorms ->
 *             Sports & Music -> North Dorms -> Academic Labs -> City Context & Bridges
 *   With on-demand priority queue promotion (`prioritizeAsset`) whenever the user teleports to an unloaded landmark!
 * - Legacy / Whitebox / HeroOnly Mode: Preserved intact for `?campus=legacy`, `?southGate=v3`, `?whitebox=1`, etc.
 */
export async function loadBlenderCampusAssets(
  scene: THREE.Scene,
  mats: CampusMaterials,
  maxAnisotropy: number,
  onProgress?: (pct: number, label: string) => void,
  campusBuildings?: BuildingFeature[],
  onBackgroundStatus?: (label: string | null) => void,
  onStreamProgress?: (info: StreamProgressInfo) => void,
  initialPriorityAssetId?: string,
  getCameraPriorityHint?: () => CameraPriorityHint | null,
): Promise<LoadedBlenderAssets> {
  const tStart = performance.now();
  const isMobile = Boolean(window.matchMedia && window.matchMedia('(pointer: coarse)').matches);
  const loader = new GLTFLoader();
  await MeshoptDecoder.ready;
  loader.setMeshoptDecoder(MeshoptDecoder);
  let draco = new DRACOLoader();
  draco.setDecoderPath(`${ASSET_BASE}draco/`);
  draco.setWorkerLimit(isMobile ? 1 : 2);
  loader.setDRACOLoader(draco);

  let usedJsDracoFallback = false;
  let dracoDisposed = false;
  const ensureDracoAlive = () => {
    if (dracoDisposed) {
      draco = new DRACOLoader();
      draco.setDecoderPath(`${ASSET_BASE}draco/`);
      if (usedJsDracoFallback) draco.setDecoderConfig({ type: 'js' });
      draco.setWorkerLimit(isMobile || usedJsDracoFallback ? 1 : 2);
      loader.setDRACOLoader(draco);
      dracoDisposed = false;
    }
  };
  const parseGlbBufferResilient = async (buffer: ArrayBuffer): Promise<GLTF> => {
    ensureDracoAlive();
    try {
      return await loader.parseAsync(buffer.slice(0), '');
    } catch (err) {
      if (!usedJsDracoFallback) {
        usedJsDracoFallback = true;
        console.warn('[HQU] Draco WASM decode failed, switching to JS decoder fallback:', err);
        draco.dispose();
        draco = new DRACOLoader();
        draco.setDecoderPath(`${ASSET_BASE}draco/`);
        draco.setDecoderConfig({ type: 'js' });
        draco.setWorkerLimit(1);
        loader.setDRACOLoader(draco);
        dracoDisposed = false;
        return await loader.parseAsync(buffer.slice(0), '');
      }
      throw err;
    }
  };
  const loadGlbResilient = async (url: string, onBytesProgress?: (pct: number) => void): Promise<GLTF> => {
    const buffer = await fetchArrayBufferWithRetry(url, 3, onBytesProgress);
    return await parseGlbBufferResilient(buffer);
  };

  const disposeDracoSafely = () => {
    if (!dracoDisposed) {
      dracoDisposed = true;
      draco.dispose();
    }
  };

  const V = '?v=14';
  const params = new URLSearchParams(window.location.search);
  const route = resolveCampusRoute(params);
  const { isWhitebox, isFullV4, isClay, heroOnly, southGateVariant, adminTowerVariant, library } = route;
  const isV4 = southGateVariant === 'v4' || southGateVariant === 'v4_clay';
  const isWarmSun = (params.get('sun') || '').toLowerCase() === 'warm';
  const waitAll = isWhitebox || params.get('waitAll') === '1';

  const seenMats = new Set<THREE.Material>();
  const aniso = Math.min(isMobile ? 4 : 8, Math.max(1, maxAnisotropy));

  const tuneTextures = (m: THREE.MeshStandardMaterial) => {
    for (const tex of [m.map, m.normalMap, m.roughnessMap, m.emissiveMap, m.aoMap]) {
      if (tex) {
        tex.anisotropy = aniso;
        tex.needsUpdate = true;
      }
    }
  };

  // Shared monochrome clay material for city context / bridges in ?campus=v4_clay mode
  const contextClayMat = new THREE.MeshStandardMaterial({
    color: '#e2e5ea',
    roughness: 0.90,
    metalness: 0.0,
    envMapIntensity: 0.45,
  });

  const enhanceMaterial = (m: THREE.Material, isOriginalThreeCoreHero = false) => {
    if (seenMats.has(m)) return;
    seenMats.add(m);
    if (!(m instanceof THREE.MeshStandardMaterial)) return;
    tuneTextures(m);

    const name = (m.name || '').toLowerCase();
    if (name.startsWith('v4_')) {
      if (isOriginalThreeCoreHero) {
        // South Gate V4, Admin Tower V4, Library V4 — preserve exact calibrated shaders
        m.envMapIntensity = name.includes('glazing') ? 1.65 : 0.88;
        if (/^v4_lib_(blue|ocean|skylight)$/.test(name)) {
          m.envMapIntensity = name === 'v4_lib_blue' ? 1.65 : 1.45;
          m.transparent = true;
          m.opacity = name === 'v4_lib_blue' ? 0.69 : 0.6;
          m.side = THREE.FrontSide;
          m.depthWrite = false;
        }
        if (name === 'v4_lib_mirror') m.envMapIntensity = 1.65;
        if (/^v4_lib_(leaf|buxus|rubra)$/.test(name)) {
          m.onBeforeCompile = (shader) => {
            shader.vertexShader =
              'varying vec3 vHedge;\n' +
              shader.vertexShader.replace('#include <begin_vertex>', '#include <begin_vertex>\nvHedge = (modelMatrix * vec4(position, 1.0)).xyz;');
            shader.fragmentShader =
              'varying vec3 vHedge;\n' +
              shader.fragmentShader.replace(
                '#include <roughnessmap_fragment>',
                `#include <roughnessmap_fragment>
              vec3 h = fract(floor(vHedge * 23.0) * vec3(0.1031,0.1030,0.0973));
              h += dot(h,h.yzx+33.33);
              float mask = 1.0-smoothstep(0.02,0.085,length(fwidth(vHedge)));
              diffuseColor.rgb *= 1.0 + (fract((h.x+h.y)*h.z)-0.5)*mask*0.70;`,
              );
          };
          m.customProgramCacheKey = () => 'hqu-library-hedge-2';
        }
        if (name === 'v4_water') {
          m.polygonOffset = true;
          m.polygonOffsetUnits = -2;
        }
        if (/^v4_(ashlar\d|stone|limestone|plinth|paving|road|tablet)$/.test(name)) {
          m.onBeforeCompile = (shader) => {
            shader.vertexShader =
              'varying vec3 vStone;\n' +
              shader.vertexShader.replace('#include <begin_vertex>', '#include <begin_vertex>\nvStone = (modelMatrix * vec4(position, 1.0)).xyz;');
            shader.fragmentShader =
              'varying vec3 vStone;\n' +
              shader.fragmentShader.replace(
                '#include <roughnessmap_fragment>',
                `#include <roughnessmap_fragment>
              vec3 cell = floor(vStone * 94.0);
              vec3 h = fract(cell * vec3(0.1031,0.1030,0.0973));
              h += dot(h,h.yzx+33.33);
              float grain = (fract((h.x+h.y)*h.z)-0.5) * (1.0-smoothstep(0.006,0.023,length(fwidth(vStone))));
              roughnessFactor = clamp(roughnessFactor + grain * 0.19, 0.04, 1.0);
              diffuseColor.rgb *= 1.0 + grain * 0.145;`,
              );
          };
          m.customProgramCacheKey = () => 'hqu-v4-stone-2';
        }
        if (name.includes('glazing') || name.includes('clerestory')) {
          m.transparent = true;
          m.opacity = name.includes('glazing') ? 0.63 : 0.76;
          m.depthWrite = false;
        }
      } else {
        // Newer 9 V4 campus district groups: keep faithful calibrated PBR from their preview builds,
        // enhance sky IBL reflection on glass/metal/water and protect site ground layers from Z-fighting.
        if (name.includes('glazing') || name.includes('glass') || name.includes('clerestory') || name.includes('skylight')) {
          m.envMapIntensity = 1.55;
          if (name === 'v4_backboard_glass') {
            m.transparent = true;
            m.opacity = 0.42;
            m.depthWrite = false;
          }
        } else if (name.includes('water') || name.includes('pond')) {
          m.envMapIntensity = 1.55;
          m.polygonOffset = true;
          m.polygonOffsetFactor = -0.5;
          m.polygonOffsetUnits = -1;
        } else if (name.includes('gold') || name.includes('silver') || name.includes('steel') || name.includes('metal') || name.includes('chrome') || name.includes('bronze')) {
          m.envMapIntensity = 1.38;
        } else if (name === 'v4_fence_iron_dark') {
          m.envMapIntensity = 1.05;
        } else if (name.includes('line_') || name.includes('pool_lane_line')) {
          // Topmost crisp markings & crosswalk zebra bars -> always cleanly above courts & roads
          m.envMapIntensity = 0.85;
          m.polygonOffset = true;
          m.polygonOffsetFactor = -2;
          m.polygonOffsetUnits = -4;
        } else if (name === 'v4_court_red' || name === 'v4_court_green') {
          // Painted basketball keys & center circles (9mm above teal/sky-blue floors) -> zero bleed/Z-fighting!
          m.envMapIntensity = 0.85;
          m.polygonOffset = true;
          m.polygonOffsetFactor = -1;
          m.polygonOffsetUnits = -2;
        } else if (
          name.includes('track_red') ||
          name.includes('turf_') ||
          name.includes('pool_deck') ||
          name.includes('plaza_granite') ||
          name.includes('road') ||
          name.includes('paving') ||
          name.includes('court_')
        ) {
          // Base court floors & paving stay at offset 0 so keys (-1,-2) and markings (-2,-4) win monotonically!
          m.envMapIntensity = 0.85;
          m.polygonOffset = false;
        } else if (name === 'v4_white_clay') {
          m.envMapIntensity = 0.55;
        } else {
          m.envMapIntensity = 0.90;
        }
      }
    } else if (name.includes('glass_cobalt_lib')) {
      m.roughness = 0.05;
      m.metalness = 0.36;
      m.envMapIntensity = 2.85;
      m.emissive = new THREE.Color('#2d6db5');
      mats.nightEmissiveMaterials.push({ mat: m, maxIntensity: 0.65 });
    } else if (name.includes('glass_entry_door')) {
      m.color.set('#5a86a8');
      m.roughness = 0.07;
      m.metalness = 0.40;
      m.envMapIntensity = 2.65;
    } else if (name.includes('glass_curtain')) {
      m.color.set('#b8d6ee');
      m.roughness = 0.08;
      m.metalness = 0.36;
      m.envMapIntensity = 2.75;
      if (m.emissiveMap) {
        m.emissive = new THREE.Color('#ffe2b4');
        m.emissiveIntensity = 0.0;
        mats.nightEmissiveMaterials.push({ mat: m, maxIntensity: 1.15 });
      }
    } else if (name.includes('glass_skylight')) {
      m.transparent = true;
      m.opacity = 0.56;
      m.roughness = 0.08;
      m.metalness = 0.2;
      m.envMapIntensity = 2.2;
    } else if (name.includes('solar_panel')) {
      m.roughness = 0.14;
      m.metalness = 0.45;
      m.envMapIntensity = 1.9;
    } else if (name.includes('laundry_') || name.includes('tent_red')) {
      m.roughness = 0.88;
      m.metalness = 0.0;
      m.envMapIntensity = 0.55;
    } else if (name.includes('bollards_glow')) {
      m.emissive = new THREE.Color('#ffd48c');
      mats.nightEmissiveMaterials.push({ mat: m, maxIntensity: 2.6 });
    } else if (name.includes('metal_silver')) {
      m.roughness = 0.24;
      m.metalness = 0.84;
      m.envMapIntensity = 1.6;
    } else if (name.includes('gold_metal') || name.includes('dragon_gold')) {
      m.roughness = 0.22;
      m.metalness = 0.88;
      m.envMapIntensity = 1.65;
      m.emissive = new THREE.Color('#d99b38');
      mats.nightEmissiveMaterials.push({ mat: m, maxIntensity: 0.9 });
    } else if (name.includes('sign_building_atlas')) {
      m.roughness = 0.30;
      m.metalness = 0.06;
      m.envMapIntensity = 0.80;
      if (m.map) {
        m.map.anisotropy = Math.min(16, Math.max(aniso, maxAnisotropy));
        m.map.needsUpdate = true;
      }
    } else if (name.includes('sign_')) {
      m.roughness = 0.28;
      m.envMapIntensity = 0.85;
      if (m.map) {
        m.emissive = new THREE.Color('#ffffff');
        m.emissiveMap = m.map;
        m.emissiveIntensity = 0.0;
      }
      mats.nightEmissiveMaterials.push({ mat: m, maxIntensity: 1.05 });
    } else if (name.includes('stone_light') && (southGateVariant === 'calibrated' || southGateVariant === 'v2' || southGateVariant === 'v3')) {
      if (southGateVariant !== 'v3') m.map = mats.whiteGranite.map;
      m.color.set(isWarmSun ? '#f6efe2' : '#ece8df');
      m.roughness = 0.70;
      m.metalness = 0.02;
      m.envMapIntensity = isWarmSun ? 1.15 : 0.96;
    } else if (name.includes('concrete_white')) {
      m.color.set(isWarmSun ? '#faf6ee' : '#f4f2ec');
      m.roughness = 0.58;
      m.envMapIntensity = isWarmSun ? 1.15 : 1.02;
    } else if (name.includes('teaching_cream_brick')) {
      m.color.set('#f5ede0');
      m.roughness = 0.72;
      m.envMapIntensity = 0.96;
    } else if (name.includes('hqu_tower_red')) {
      m.color.set('#b83e32');
      m.roughness = 0.68;
      m.envMapIntensity = 0.92;
    } else if (name.includes('granite_plaza') && (southGateVariant === 'calibrated' || southGateVariant === 'v2' || southGateVariant === 'v3')) {
      if (southGateVariant !== 'v3') m.map = mats.plazaGranite.map;
      m.color.set(isWarmSun ? '#ded6c7' : '#d2ccc1');
      m.roughness = 0.78;
      m.metalness = 0.02;
      m.envMapIntensity = isWarmSun ? 1.05 : 0.90;
    } else if (name.includes('plaza_asphalt') && (southGateVariant === 'calibrated' || southGateVariant === 'v2' || southGateVariant === 'v3')) {
      if (southGateVariant !== 'v3') m.map = mats.asphaltJunction.map;
      m.color.set(isWarmSun ? '#c2c4c6' : '#b4b8be');
      m.roughness = 0.90;
      m.metalness = 0.02;
      m.envMapIntensity = 0.78;
    } else if (name.includes('granite_plaza') || name.includes('granite_light')) {
      m.envMapIntensity = 1.25;
    } else if (name.includes('stadium_blue') || name.includes('stadium_red')) {
      m.roughness = 0.42;
      m.envMapIntensity = 1.05;
    } else if (name.includes('maroon_granite')) {
      m.roughness = 0.18;
      m.metalness = 0.1;
      m.envMapIntensity = 1.4;
    } else {
      m.envMapIntensity = 0.88;
    }
    if (isFullV4 && !isClay && !isWhitebox) finishArchitecture(m,name);
    m.needsUpdate = true;
  };

  // Helper to load botanical foliage prototypes (0.36 MB)
  const loadFoliagePrototypes = async () => {
    let phoenix: THREE.Object3D | null = null;
    let palm: THREE.Object3D | null = null;
    let banyan: THREE.Object3D | null = null;
    let shrub: THREE.Object3D | null = null;

    const enhanceFoliageMat = (m: THREE.Material) => {
      if (!(m instanceof THREE.MeshStandardMaterial)) return;
      tuneTextures(m);
      const n = (m.name || '').toLowerCase();
      if (n.includes('leaf_') || n.includes('alpha')) {
        m.transparent = false;
        // CRITICAL: glTF alphaMode="BLEND" initializes depthWrite=false. Switching to opaque alpha-cutout
        // without restoring depthWrite=true allows later-streamed V4 buildings & slabs to overwrite canopies,
        // leaving bare Y-shaped trunks and leafless palm poles!
        m.depthWrite = true;
        m.depthTest = true;
        m.alphaTest = n.includes('palm') ? 0.14 : 0.28;
        m.side = THREE.DoubleSide;
        m.color.set(isWarmSun ? '#e8f2d8' : '#d8e6c8');
        m.roughness = 0.62;
        m.metalness = 0.0;
        m.envMapIntensity = isWarmSun ? 1.42 : 1.15;
        m.needsUpdate = true;
      } else {
        m.depthWrite = true;
        m.roughness = 0.88;
        m.envMapIntensity = 0.65;
      }
    };

    try {
      const foliageGltf = await loadGlbResilient(`${ASSET_BASE}models/foliage_assets.glb${V}`);
      foliageGltf.scene.traverse((obj) => {
        if (obj instanceof THREE.Mesh) {
          obj.frustumCulled = true;
          if (Array.isArray(obj.material)) {
            obj.material.forEach(enhanceFoliageMat);
          } else if (obj.material) {
            enhanceFoliageMat(obj.material);
          }
        }
        const n = obj.name || '';
        if (n === 'Tree_Phoenix') phoenix = obj;
        else if (n === 'Tree_Palm') palm = obj;
        else if (n === 'Tree_Banyan') banyan = obj;
        else if (n === 'Shrub_Lush') shrub = obj;
      });
    } catch (err) {
      console.warn('[HQU] Foliage model failed after retries, continuing without instanced trees:', err);
    }
    return { phoenix, palm, banyan, shrub };
  };

  // =========================================================================
  // FULL-CAMPUS V7.0 ULTRA-FAST MODE (2-Level LOD + Meshopt + Brotli + SW):
  // Stage 0: campus_lod0_shell[_clay].glb + campus_city_context_v4.glb (+ foliage)
  //   -> All 69 campus buildings + grounds + east gate + 8 bridges appear in 3-5s!
  // Stage 1/2: Camera-frustum & distance dynamically prioritized streaming of all
  //   13 1:1 V4 Meshopt hero packs from /models/v7/. Each group atomically hides
  //   and disposes its matching LOD0_<group> node on the exact same frame!
  // =========================================================================
  if (isFullV4 && !isWhitebox) {
    const suffix = isClay ? '_clay' : '';
    const vq7 = `?v=${V7_ASSET_VER}`;
    const vq72 = `?v=${V72_ASSET_VER}`;
    const vq80 = `?v=${V80_ASSET_VER}`;
    const vq81 = `?v=${V81_ASSET_VER}`;
    const vq95 = `?v=${V95_ASSET_VER}`;
    const lod0ShellFile = `${ASSET_BASE}models/v7/campus_lod0_shell${suffix}.glb${vq95}`;
    const v4Catalog: V4StreamItem[] = [
      // Stage 0 infrastructure (V8.1 aerial-verified East Gate + bridges -> ?v=8.1)
      { id: 'city_context', file: `${ASSET_BASE}models/v7/campus_city_context_v4.glb${vq81}`, label: V4_ASSET_LABELS.city_context, shortLabel: '东门与跨河桥', stage: 0, isCoreV4Hero: false, isV4Group: false, castShadow: true, anchors: [[180, 40, 120], [518, 62, 40]] },
      // 13 1:1 Hero Groups: V9.5 updated academic_labs & campus_lod0_shell (?v=9.5); unchanged 11 groups keep original versions (0 re-download!)
      { id: 'south_gate', file: `${ASSET_BASE}models/v7/hero_south_gate_v4${suffix}.glb${vq7}`, label: V4_ASSET_LABELS.south_gate, shortLabel: '南门 V4', stage: 1, isCoreV4Hero: true, isV4Group: true, castShadow: true, anchors: [[248, 511, 55]] },
      { id: 'admin_tower', file: `${ASSET_BASE}models/v7/hero_admin_tower_v4${suffix}.glb${vq7}`, label: V4_ASSET_LABELS.admin_tower, shortLabel: '博士帽主楼', stage: 1, isCoreV4Hero: true, isV4Group: true, castShadow: true, anchors: [[201, 289, 85]] },
      { id: 'campus_grounds', file: `${ASSET_BASE}models/v7/hero_campus_grounds_v4${suffix}.glb${vq81}`, label: V4_ASSET_LABELS.campus_grounds, shortLabel: '球场泳池与实景围墙', stage: 1, isCoreV4Hero: false, isV4Group: true, castShadow: true, anchors: [[201, 295, 130], [70, 62, 110], [-40, 20, 45], [568, -45, 95], [471, 101, 65], [-286, -128, 45]] },
      { id: 'library', file: library.selected ? library.file : `${ASSET_BASE}models/v7/hero_library_v4${suffix}.glb${vq7}`, label: V4_ASSET_LABELS.library, shortLabel: '郑年锦图书馆', stage: 1, isCoreV4Hero: true, isV4Group: true, castShadow: true, anchors: [[172, -28, 70]] },
      { id: 'corridor', file: `${ASSET_BASE}models/v7/hero_corridor_v4${suffix}.glb${vq7}`, label: V4_ASSET_LABELS.corridor, shortLabel: '683m 长廊', stage: 1, isCoreV4Hero: false, isV4Group: true, castShadow: true, anchors: [[-125, 115, 220], [-250, 45, 120], [15, 190, 120]] },
      { id: 'wangyuanxing', file: `${ASSET_BASE}models/v7/hero_wangyuanxing_v4${suffix}.glb${vq72}`, label: V4_ASSET_LABELS.wangyuanxing, shortLabel: '王源兴中心', stage: 1, isCoreV4Hero: false, isV4Group: true, castShadow: true, anchors: [[-307, -24, 70]] },
      { id: 'west_gate', file: `${ASSET_BASE}models/v7/hero_west_gate_v4${suffix}.glb${vq72}`, label: V4_ASSET_LABELS.west_gate, shortLabel: '华大西门', stage: 1, isCoreV4Hero: false, isV4Group: true, castShadow: true, anchors: [[-200, -228, 45]] },
      { id: 'academic_labs', file: `${ASSET_BASE}models/v7/hero_academic_labs_v4${suffix}.glb${vq95}`, label: V4_ASSET_LABELS.academic_labs, shortLabel: '机电东南大台阶与实验楼群', stage: 1, isCoreV4Hero: false, isV4Group: true, castShadow: true, anchors: [[25, -245, 165], [-20, -145, 65], [-62, -304, 55], [108, -122, 95]] },
      { id: 'teaching_cg', file: `${ASSET_BASE}models/v7/hero_teaching_cg_v4${suffix}.glb${vq7}`, label: V4_ASSET_LABELS.teaching_cg, shortLabel: 'C–G 教学楼与合厅', stage: 2, isCoreV4Hero: false, isV4Group: true, castShadow: true, anchors: [[-95, 115, 210], [-215, 45, 110], [20, 185, 110]] },
      { id: 'lin_plaza', file: `${ASSET_BASE}models/v7/hero_lin_plaza_v4${suffix}.glb${vq7}`, label: V4_ASSET_LABELS.lin_plaza, shortLabel: '林广场', stage: 2, isCoreV4Hero: false, isV4Group: true, castShadow: true, anchors: [[-210, -150, 70]] },
      { id: 'phoenix_dorms', file: `${ASSET_BASE}models/v7/hero_phoenix_dorms_v4${suffix}.glb${vq80}`, label: V4_ASSET_LABELS.phoenix_dorms, shortLabel: '凤凰苑与南端大坡梯', stage: 2, isCoreV4Hero: false, isV4Group: true, castShadow: true, anchors: [[455, -62, 120], [422, 62, 55]] },
      { id: 'sports_music', file: `${ASSET_BASE}models/v7/hero_sports_music_v4${suffix}.glb${vq72}`, label: V4_ASSET_LABELS.sports_music, shortLabel: '田径场与音舞学院', stage: 2, isCoreV4Hero: false, isV4Group: true, castShadow: true, anchors: [[345, -445, 95], [426, -432, 95], [360, 155, 70]] },
      { id: 'north_dorms', file: `${ASSET_BASE}models/v7/hero_north_dorms_v4${suffix}.glb${vq7}`, label: V4_ASSET_LABELS.north_dorms, shortLabel: '北区宿舍与餐厅', stage: 2, isCoreV4Hero: false, isV4Group: true, castShadow: true, anchors: [[225, -315, 175], [260, -165, 110], [265, -90, 55], [185, -425, 115]] },
    ];

    const selectedCatalog = heroOnly
      ? v4Catalog.filter((it) =>
          library.selected
            ? it.id === 'library'
            : it.id === 'south_gate' || it.id === 'admin_tower',
        )
      : v4Catalog;

    // Safe legacy guard: strip only obsolete flat red-track / lane-line / green-turf pitch overlay slabs
    // if ever encountered inside SM4_Site_Context (world x > 382 / local x > 32.0, z < -350, y < 0.25).
    const stripSportsPitchSlabs = (siteRoot: THREE.Object3D) => {
      siteRoot.updateMatrixWorld(true);
      const tmpV = new THREE.Vector3();
      siteRoot.traverse((child) => {
        if (!(child instanceof THREE.Mesh) || !child.geometry) return;
        const matsArr = Array.isArray(child.material) ? child.material : [child.material];
        const isLegacyPitchSlabMat = matsArr.some(
          (m) => m && /^v4_(track_red|turf_green|line_white)$/i.test(m.name || ''),
        );
        if (!isLegacyPitchSlabMat) return;
        const geo = child.geometry as THREE.BufferGeometry;
        const pos = geo.attributes.position;
        if (!pos) return;
        const isPitchVert = (vi: number) => {
          tmpV.fromBufferAttribute(pos, vi).applyMatrix4(child.matrixWorld);
          return tmpV.x > 382.0 && tmpV.z < -350.0 && tmpV.y < 0.25;
        };

        if (geo.index) {
          const idx = geo.index;
          const kept: number[] = [];
          let removedTris = 0;
          for (let j = 0; j < idx.count; j += 3) {
            const a = idx.getX(j);
            const b = idx.getX(j + 1);
            const c = idx.getX(j + 2);
            if (isPitchVert(a) && isPitchVert(b) && isPitchVert(c)) {
              removedTris++;
            } else {
              kept.push(a, b, c);
            }
          }
          if (removedTris > 0) {
            if (kept.length === 0) {
              child.visible = false;
            } else {
              geo.setIndex(kept);
              geo.computeBoundingBox();
              geo.computeBoundingSphere();
            }
          }
        } else {
          let allPitch = true;
          for (let i = 0; i < pos.count; i++) {
            if (!isPitchVert(i)) {
              allPitch = false;
              break;
            }
          }
          if (allPitch) child.visible = false;
        }
      });
    };

    const southGateStaticBasins: THREE.Object3D[] = [];
    let lod0Root: THREE.Object3D | null = null;
    const lod0NodesByGroup = new Map<string, THREE.Object3D>();
    let lod0ReadyMs: number | null = null;

    const disposeObjectTree = (root: THREE.Object3D) => {
      root.traverse((o) => {
        if (o instanceof THREE.Mesh) {
          o.geometry?.dispose();
        }
      });
    };

    // Atomic same-frame hide & dispose of LOD0_<group> when its 1:1 V4 hero finishes attaching!
    const removeAndDisposeLod0Group = (groupId: string) => {
      const lodNode = lod0NodesByGroup.get(groupId);
      if (!lodNode) return;
      lodNode.visible = false;
      lodNode.parent?.remove(lodNode);
      disposeObjectTree(lodNode);
      lod0NodesByGroup.delete(groupId);
      if (lod0NodesByGroup.size === 0 && lod0Root) {
        lod0Root.visible = false;
        lod0Root.parent?.remove(lod0Root);
        lod0Root = null;
      }
    };

    const hasAncestorMatching = (obj: THREE.Object3D, pattern: RegExp): boolean => {
      let cur: THREE.Object3D | null = obj;
      while (cur) {
        if (cur.name && pattern.test(cur.name)) return true;
        cur = cur.parent;
      }
      return false;
    };

    const getMeshMatNames = (mesh: THREE.Mesh): string[] => {
      const arr = Array.isArray(mesh.material) ? mesh.material : mesh.material ? [mesh.material] : [];
      return arr.map((m) => (m?.name || '').toLowerCase());
    };

    // =========================================================================
    // V9.5 Unified 3D Terrain Grounding Engine (LOD0 + 13 Hero Packs + Clay Mode!)
    // - Shared PadRegistry computes identical padY = getTerrainHeight(cx, cz) for
    //   both campus_lod0_shell and all 13 V4 hero GLBs -> 0.000m jump on LOD swap!
    // - Continuous structures (3.65 km perimeter wall CG4_PerimeterWall_*, site
    //   contexts) drape vertex-by-vertex via y += getTerrainHeight(wx, wz).
    // - Automatic solid light-gray granite/concrete Foundation Skirts close every
    //   sloped building/court pad where maxCornerY - minCornerY > 0.12m!
    // =========================================================================
    interface GroundPad {
      id: string;
      outer: [number, number][];
      extraPolys?: [number, number][][];
      skirtPolys?: [number, number][][];
      center: [number, number];
      padY: number;
      minX: number;
      maxX: number;
      minZ: number;
      maxZ: number;
      isSports: boolean;
      minCornerY: number;
      maxCornerY: number;
    }

    const ptInPoly2D = (x: number, z: number, poly: [number, number][]): boolean => {
      let inside = false;
      for (let i = 0, j = poly.length - 1; i < poly.length; j = i++) {
        const xi = poly[i][0];
        const zi = poly[i][1];
        const xj = poly[j][0];
        const zj = poly[j][1];
        if (zi > z !== zj > z && x < ((xj - xi) * (z - zi)) / (zj - zi + 1e-10) + xi) {
          inside = !inside;
        }
      }
      return inside;
    };

    const distToPoly2D = (x: number, z: number, poly: [number, number][]): number => {
      if (ptInPoly2D(x, z, poly)) return 0;
      let best = Infinity;
      const n = poly.length;
      for (let i = 0; i < n; i++) {
        const a = poly[i];
        const b = poly[(i + 1) % n];
        const dx = b[0] - a[0];
        const dz = b[1] - a[1];
        const l2 = dx * dx + dz * dz;
        const t = l2 > 1e-9 ? Math.max(0, Math.min(1, ((x - a[0]) * dx + (z - a[1]) * dz) / l2)) : 0;
        const d = Math.hypot(x - (a[0] + t * dx), z - (a[1] + t * dz));
        if (d < best) best = d;
      }
      return best;
    };

    const groundPads: GroundPad[] = [];
    const sportsOnlyPads: GroundPad[] = [];
    const terrainActive = isTerrainEnabled();

    if (terrainActive) {
      const makePad = (
        id: string,
        outer: [number, number][],
        center: [number, number],
        isSports: boolean,
        extraPolys?: [number, number][][],
        overridePadY?: number,
        skirtPolys?: [number, number][][],
      ): GroundPad => {
        let minX = Infinity;
        let maxX = -Infinity;
        let minZ = Infinity;
        let maxZ = -Infinity;
        for (const poly of [outer, ...(extraPolys || []), ...(skirtPolys || [])]) {
          for (const [px, pz] of poly) {
            if (px < minX) minX = px;
            if (px > maxX) maxX = px;
            if (pz < minZ) minZ = pz;
            if (pz > maxZ) maxZ = pz;
          }
        }
        const padY = overridePadY ?? getTerrainHeight(center[0], center[1]);
        let minCornerY = padY;
        let maxCornerY = padY;
        const skirtRings = skirtPolys && skirtPolys.length > 0 ? skirtPolys : [outer];
        for (const ring of skirtRings) {
          for (let i = 0; i < ring.length; i++) {
            const a = ring[i];
            const b = ring[(i + 1) % ring.length];
            const segLen = Math.hypot(b[0] - a[0], b[1] - a[1]);
            const steps = Math.max(1, Math.ceil(segLen / 3.0));
            for (let s = 0; s < steps; s++) {
              const f = s / steps;
              const h = getTerrainHeight(a[0] + (b[0] - a[0]) * f, a[1] + (b[1] - a[1]) * f);
              if (h < minCornerY) minCornerY = h;
              if (h > maxCornerY) maxCornerY = h;
            }
          }
        }
        return { id, outer, extraPolys, skirtPolys, center, padY, minX, maxX, minZ, maxZ, isSports, minCornerY, maxCornerY };
      };

      // Build exact 400m athletics track oval surround ring (matches SM4_Track_Field R_SURROUND=49.2m)
      // so the foundation skirt tightly hugs the oval fence and NEVER crosses nearby roads!
      const buildStadiumOvalSkirt = (): [number, number][] => {
        const ang = (-5.671 * Math.PI) / 180;
        const ca = Math.cos(ang);
        const sa = Math.sin(ang);
        const toXZ = (lx: number, ly: number): [number, number] => [
          431.29 + lx * ca - ly * sa,
          -(432.45 + lx * sa + ly * ca),
        ];
        const ring: [number, number][] = [];
        for (let i = 0; i <= 16; i++) {
          const th = (Math.PI * i) / 16;
          ring.push(toXZ(0.5 + 49.2 * Math.cos(th), 42.2 + 49.2 * Math.sin(th)));
        }
        for (let i = 0; i <= 16; i++) {
          const th = Math.PI + (Math.PI * i) / 16;
          ring.push(toXZ(0.5 + 49.2 * Math.cos(th), -42.2 + 49.2 * Math.sin(th)));
        }
        return ring;
      };

      // 1) Sports pads (track, 50m pool, Phoenix East courts/football, Phoenix South 8 courts)
      let trackPadY: number | undefined;
      for (const sp of sportsPads as { id: string; center: [number, number]; outer: [number, number][] }[]) {
        const isTrack = sp.id.startsWith('track');
        const extras: [number, number][][] | undefined = isTrack
          ? [[[398, -533], [460, -533], [460, -510], [398, -510]]]
          : undefined;
        const skirts: [number, number][][] | undefined = isTrack ? [buildStadiumOvalSkirt()] : undefined;
        const pad = makePad(sp.id, sp.outer, sp.center, true, extras, undefined, skirts);
        if (isTrack) trackPadY = pad.padY;
        groundPads.push(pad);
        sportsOnlyPads.push(pad);
      }

      // 2) All in-campus buildings (excluding flat-valley corridor_spine)
      for (const b of campusBuildings || []) {
        if (!b.inCampus || b.category === 'corridor_spine' || !b.outer || b.outer.length < 3) continue;
        let extras: [number, number][][] | undefined;
        let skirts: [number, number][][] | undefined;
        let overrideY: number | undefined;
        if (b.id === 'rel_6140107') {
          // Mechatronics SE forecourt plaza, 15-step grand stairs, underground garage ramp & NE fire-lane hardstand
          extras = [[[56, -90], [129, -153], [147, -134], [84, -74]]];
        } else if (b.id === 'rel_6140047') {
          // Phoenix Canteen south twin green-slope grand stairs, bollard forecourt & flanking planters
          extras = [[[348, -126], [435, -126], [435, 80], [348, 80]]];
          skirts = [
            b.outer,
            [[408.63, 68.72], [430.8, 60.08], [431.89, 62.87], [429.42, 67.27], [423.98, 71.76], [412.33, 76.3], [410.81, 74.31]],
            [[405.54, 77.87], [411.69, 75.47], [409.51, 69.88], [403.36, 72.28]],
            [[426.75, 60.16], [429.17, 59.21], [426.34, 51.94], [423.92, 52.89]],
          ];
        } else if (b.id === 'way_410478467' && trackPadY !== undefined) {
          // Lock stadium grandstand coplanar with 400m athletics track pad
          overrideY = trackPadY;
        }
        groundPads.push(makePad(b.id, b.outer, b.center, false, extras, overrideY, skirts));
      }

      // 3) East Gate (Phoenix Dorms / Snack Street entrance at 518.0, 61.5)
      groundPads.push(
        makePad(
          'HQU_EastGate_Phoenix_V8',
          [[513.5, 56.0], [520.5, 56.0], [520.5, 67.0], [513.5, 67.0]],
          [518.0, 61.5],
          false,
        ),
      );
    }

    const resolvePadHeight = (x: number, z: number, pads: GroundPad[], maxMargin: number): number => {
      let bestDist = maxMargin;
      let bestY: number | null = null;
      for (let i = 0; i < pads.length; i++) {
        const p = pads[i];
        if (x < p.minX - bestDist || x > p.maxX + bestDist || z < p.minZ - bestDist || z > p.maxZ + bestDist) {
          continue;
        }
        let d = distToPoly2D(x, z, p.outer);
        if (d > 0 && p.extraPolys) {
          for (const ep of p.extraPolys) {
            const de = distToPoly2D(x, z, ep);
            if (de < d) d = de;
          }
        }
        if (d === 0) return p.padY;
        if (d < bestDist) {
          bestDist = d;
          bestY = p.padY;
        }
      }
      return bestY !== null ? bestY : getTerrainHeight(x, z);
    };

    const groundMeshToTerrain = (obj: THREE.Mesh, mode: 'drape' | 'rigid' | 'lod0_grounds') => {
      if (!terrainActive || !obj.geometry || obj.userData.terrainGrounded) return;
      const g = obj.geometry as THREE.BufferGeometry;
      const pos = g.getAttribute('position');
      if (!pos || pos.count === 0) return;

      g.computeBoundingBox();
      if (g.boundingBox) {
        const bb = g.boundingBox.clone().applyMatrix4(obj.matrixWorld);
        // Fast flat-valley early exit: if 3x3 bbox samples and overlapping pads are all flat zero, skip allocation!
        let maxProbe = 0;
        for (let ix = 0; ix <= 2; ix++) {
          const px = bb.min.x + (bb.max.x - bb.min.x) * (ix * 0.5);
          for (let iz = 0; iz <= 2; iz++) {
            const pz = bb.min.z + (bb.max.z - bb.min.z) * (iz * 0.5);
            const h = getTerrainHeight(px, pz);
            if (h > maxProbe) maxProbe = h;
          }
        }
        if (maxProbe < 0.0005) {
          const hasSlopedPad = groundPads.some(
            (p) =>
              p.padY > 0.0005 &&
              p.maxX >= bb.min.x - 14 &&
              p.minX <= bb.max.x + 14 &&
              p.maxZ >= bb.min.z - 14 &&
              p.minZ <= bb.max.z + 14,
          );
          if (!hasSlopedPad) {
            obj.userData.terrainGrounded = true;
            return;
          }
        }
      }

      const inv = obj.matrixWorld.clone().invert();
      // For draped site contexts (e.g. 66m/92m 8-vertex alley boxes), subdivide long horizontal edges <= 4.5m
      // before draping so paving hugs curved hillsides smoothly without slicing through terrain!
      if (mode === 'drape' && !g.getAttribute('color') && !g.getAttribute('tangent')) {
        const idxAttr = g.getIndex();
        const triCount = idxAttr ? idxAttr.count / 3 : pos.count / 3;
        const vA = new THREE.Vector3();
        const vB = new THREE.Vector3();
        const vC = new THREE.Vector3();
        let needsSubdiv = false;
        const maxEdgeSq = 4.5 * 4.5;
        for (let t = 0; t < triCount; t++) {
          const ia = idxAttr ? idxAttr.getX(t * 3) : t * 3;
          const ib = idxAttr ? idxAttr.getX(t * 3 + 1) : t * 3 + 1;
          const ic = idxAttr ? idxAttr.getX(t * 3 + 2) : t * 3 + 2;
          vA.fromBufferAttribute(pos, ia).applyMatrix4(obj.matrixWorld);
          vB.fromBufferAttribute(pos, ib).applyMatrix4(obj.matrixWorld);
          vC.fromBufferAttribute(pos, ic).applyMatrix4(obj.matrixWorld);
          const dAB = (vA.x - vB.x) ** 2 + (vA.z - vB.z) ** 2;
          const dBC = (vB.x - vC.x) ** 2 + (vB.z - vC.z) ** 2;
          const dCA = (vC.x - vA.x) ** 2 + (vC.z - vA.z) ** 2;
          if (dAB > maxEdgeSq || dBC > maxEdgeSq || dCA > maxEdgeSq) {
            needsSubdiv = true;
            break;
          }
        }
        if (needsSubdiv) {
          const normAttr = g.getAttribute('normal');
          const uvAttr = g.getAttribute('uv');
          const outPos: number[] = [];
          const outNorm: number[] = [];
          const outUv: number[] = [];
          interface Vtx { p: [number, number, number]; n: [number, number, number]; u: [number, number]; }
          const readV = (vi: number): Vtx => {
            vA.fromBufferAttribute(pos, vi).applyMatrix4(obj.matrixWorld);
            const n: [number, number, number] = normAttr
              ? [normAttr.getX(vi), normAttr.getY(vi), normAttr.getZ(vi)]
              : [0, 1, 0];
            const u: [number, number] = uvAttr ? [uvAttr.getX(vi), uvAttr.getY(vi)] : [0, 0];
            return { p: [vA.x, vA.y, vA.z], n, u };
          };
          const midV = (a: Vtx, b: Vtx): Vtx => ({
            p: [(a.p[0] + b.p[0]) * 0.5, (a.p[1] + b.p[1]) * 0.5, (a.p[2] + b.p[2]) * 0.5],
            n: [(a.n[0] + b.n[0]) * 0.5, (a.n[1] + b.n[1]) * 0.5, (a.n[2] + b.n[2]) * 0.5],
            u: [(a.u[0] + b.u[0]) * 0.5, (a.u[1] + b.u[1]) * 0.5],
          });
          const emitTri = (a: Vtx, b: Vtx, c: Vtx, depth: number) => {
            const dAB = (a.p[0] - b.p[0]) ** 2 + (a.p[2] - b.p[2]) ** 2;
            const dBC = (b.p[0] - c.p[0]) ** 2 + (b.p[2] - c.p[2]) ** 2;
            const dCA = (c.p[0] - a.p[0]) ** 2 + (c.p[2] - a.p[2]) ** 2;
            const maxD = Math.max(dAB, dBC, dCA);
            if (depth < 6 && maxD > maxEdgeSq) {
              if (dAB === maxD) {
                const m = midV(a, b);
                emitTri(a, m, c, depth + 1);
                emitTri(m, b, c, depth + 1);
              } else if (dBC === maxD) {
                const m = midV(b, c);
                emitTri(a, b, m, depth + 1);
                emitTri(a, m, c, depth + 1);
              } else {
                const m = midV(c, a);
                emitTri(a, b, m, depth + 1);
                emitTri(m, b, c, depth + 1);
              }
              return;
            }
            for (const vt of [a, b, c]) {
              vA.set(vt.p[0], vt.p[1] + getTerrainHeight(vt.p[0], vt.p[2]), vt.p[2]).applyMatrix4(inv);
              outPos.push(vA.x, vA.y, vA.z);
              if (normAttr) outNorm.push(vt.n[0], vt.n[1], vt.n[2]);
              if (uvAttr) outUv.push(vt.u[0], vt.u[1]);
            }
          };
          for (let t = 0; t < triCount; t++) {
            const ia = idxAttr ? idxAttr.getX(t * 3) : t * 3;
            const ib = idxAttr ? idxAttr.getX(t * 3 + 1) : t * 3 + 1;
            const ic = idxAttr ? idxAttr.getX(t * 3 + 2) : t * 3 + 2;
            emitTri(readV(ia), readV(ib), readV(ic), 0);
          }
          g.setIndex(null);
          g.setAttribute('position', new THREE.Float32BufferAttribute(outPos, 3));
          if (normAttr) g.setAttribute('normal', new THREE.Float32BufferAttribute(outNorm, 3));
          if (uvAttr) g.setAttribute('uv', new THREE.Float32BufferAttribute(outUv, 2));
          g.computeBoundingBox();
          g.computeBoundingSphere();
          obj.userData.terrainGrounded = true;
          return;
        }
      }

      const out = new THREE.Float32BufferAttribute(new Float32Array(pos.count * 3), 3);
      const v = new THREE.Vector3();
      for (let i = 0; i < pos.count; i++) {
        v.fromBufferAttribute(pos, i).applyMatrix4(obj.matrixWorld);
        const liftY =
          mode === 'drape'
            ? getTerrainHeight(v.x, v.z)
            : mode === 'lod0_grounds'
              ? resolvePadHeight(v.x, v.z, sportsOnlyPads, 1.4)
              : resolvePadHeight(v.x, v.z, groundPads, 12.0);
        v.y += liftY;
        v.applyMatrix4(inv);
        out.setXYZ(i, v.x, v.y, v.z);
      }
      g.setAttribute('position', out);
      g.computeBoundingBox();
      g.computeBoundingSphere();
      obj.userData.terrainGrounded = true;
    };

    const buildFoundationSkirts = () => {
      if (!terrainActive) return;
      const skirtPos: number[] = [];
      const skirtUvs: number[] = [];
      const skirtIdx: number[] = [];

      for (const pad of groundPads) {
        const delta = Math.max(pad.maxCornerY - pad.minCornerY, pad.padY - pad.minCornerY);
        if (delta <= 0.12) continue;
        const topY = pad.padY + 0.04;
        const botY = pad.minCornerY - 1.4;
        const rings = pad.skirtPolys && pad.skirtPolys.length > 0 ? pad.skirtPolys : [pad.outer];
        for (const ring of rings) {
          const n = ring.length;
          if (n < 3) continue;
          let distAcc = 0;
          for (let i = 0; i < n; i++) {
            const a = ring[i];
            const b = ring[(i + 1) % n];
            const segLen = Math.hypot(b[0] - a[0], b[1] - a[1]);
            if (segLen < 0.05) continue;
            const u0 = distAcc / 4.0;
            const u1 = (distAcc + segLen) / 4.0;
            const vSpan = (topY - botY) / 2.2;
            const base = skirtPos.length / 3;
            skirtPos.push(
              a[0], botY, a[1],
              b[0], botY, b[1],
              b[0], topY, b[1],
              a[0], topY, a[1],
            );
            skirtUvs.push(u0, 0, u1, 0, u1, vSpan, u0, vSpan);
            skirtIdx.push(base, base + 1, base + 2, base, base + 2, base + 3);
            distAcc += segLen;
          }
        }
      }

      if (skirtPos.length === 0) return;
      const geo = new THREE.BufferGeometry();
      geo.setAttribute('position', new THREE.Float32BufferAttribute(skirtPos, 3));
      geo.setAttribute('uv', new THREE.Float32BufferAttribute(skirtUvs, 2));
      geo.setIndex(skirtIdx);
      geo.computeVertexNormals();
      geo.computeBoundingBox();
      geo.computeBoundingSphere();

      const skirtMat = isClay
        ? new THREE.MeshStandardMaterial({
            color: '#dde1e6',
            roughness: 0.90,
            metalness: 0.0,
            envMapIntensity: 0.45,
            side: THREE.DoubleSide,
            polygonOffset: true,
            polygonOffsetFactor: 1,
            polygonOffsetUnits: 1,
          })
        : new THREE.MeshStandardMaterial({
            map: mats.curbStone3D.map,
            bumpMap: mats.curbStone3D.bumpMap,
            bumpScale: 0.025,
            color: '#c9cdd1',
            roughness: 0.86,
            metalness: 0.02,
            envMapIntensity: 0.72,
            side: THREE.DoubleSide,
            polygonOffset: true,
            polygonOffsetFactor: 1,
            polygonOffsetUnits: 1,
          });
      const skirtMesh = new THREE.Mesh(geo, skirtMat);
      skirtMesh.name = 'HQU_Terrain_Foundation_Skirts';
      skirtMesh.castShadow = true;
      skirtMesh.receiveShadow = true;
      skirtMesh.layers.enable(lakeLayer);
      scene.add(skirtMesh);
    };

    buildFoundationSkirts();

    const attachLod0Shell = (gltf: GLTF) => {
      lod0Root = gltf.scene;
      lod0Root.userData.campusAsset = lod0ShellFile;
      lod0Root.userData.isLod0Shell = true;
      lod0Root.updateMatrixWorld(true);
      lod0Root.traverse((obj) => {
        if (obj.name && obj.name.startsWith('LOD0_')) {
          const gid = obj.name.slice('LOD0_'.length);
          if (!lod0NodesByGroup.has(gid)) {
            lod0NodesByGroup.set(gid, obj);
          }
        }
        if (obj instanceof THREE.Mesh) {
          const effName = obj.name || obj.parent?.name || '';
          if (effName.startsWith('HQU_City_Skyline')) {
            obj.visible = false;
            return;
          }
          // Suppress duplicate standalone preview road slabs inside Phoenix Dorms & Wang Yuanxing LOD0 shells
          if (
            hasAncestorMatching(obj, /^LOD0_(phoenix_dorms|wangyuanxing)$/) &&
            getMeshMatNames(obj).some((mn) => /^v4_road(\.\d+)?$/.test(mn))
          ) {
            obj.visible = false;
            return;
          }
          const isLod0Grounds = hasAncestorMatching(obj, /^LOD0_campus_grounds$/);
          groundMeshToTerrain(obj, isLod0Grounds ? 'lod0_grounds' : 'rigid');
          if (obj.geometry) {
            obj.geometry.computeBoundingSphere();
          }
          obj.frustumCulled = true;
          obj.castShadow = true;
          obj.receiveShadow = true;
          if (Array.isArray(obj.material)) {
            obj.material.forEach((mm) => enhanceMaterial(mm, false));
          } else if (obj.material) {
            enhanceMaterial(obj.material, false);
          }
        }
      });
      scene.add(lod0Root);
      // If any 1:1 group already loaded before LOD0 finished (rare), drop its LOD0 immediately
      for (const gid of loadedIds) {
        removeAndDisposeLod0Group(gid);
      }
      lod0ReadyMs = Math.round(performance.now() - tStart);
    };

    // v7.5. Work in decoded world metres. The clay packs collapse materials, so use
    // named parents and measured elevation bands, never mesh indices or root offsets.
    const refineSiteMesh = (obj: THREE.Mesh, id: string) => {
      const under = (re: RegExp) => hasAncestorMatching(obj, re);
      const north = id === 'north_dorms' && under(/^ND4_Site_Context$/);
      const lin = id === 'lin_plaza' && under(/^LP4_Site_Plaza$/);
      const bridge = id === 'city_context' && under(/^HQU_Campus_Bridges_V4$/);
      const arcs = id === 'campus_grounds' && under(/^CG4_Roundabout_Sidewalks$/);
      const lines = id === 'campus_grounds' && under(/^CG4_Crossings_Markings$/);
      const library = id === 'library' && under(/^L4_(Plaza|Granite_Inlays)$/);
      if (id === 'city_context' && under(/^HQU_DragonBoat_Dock$/)) obj.visible=false;
      if (!(north || lin || bridge || arcs || lines || library)) return;
      const g = obj.geometry as THREE.BufferGeometry;
      const p = g.getAttribute('position'), index = g.getIndex();
      if (!index) return;
      const wp = Array.from({length:p.count}, (_,i)=>new THREE.Vector3().fromBufferAttribute(p,i).applyMatrix4(obj.matrixWorld));
      if (arcs || lines || bridge) {
        const keep:number[]=[];
        // The bridge approach ribbons already carry their own yellow centre
        // dashes. Retire the displaced duplicate from the old site overlay.
        const duplicateStripe=lines && getMeshMatNames(obj).includes('v4_line_yellow');
        for(let i=0;i<index.count;i+=3){
          const a=index.getX(i), b=index.getX(i+1), c=index.getX(i+2);
          const mid=wp[a].clone().add(wp[b]).add(wp[c]).multiplyScalar(1/3);
          const dist=Math.hypot(mid.x+40.16,mid.z-20.32);
          // Keep the southwest courtyard apron, original exterior crossings and five other spans.
          const retire = bridge ?
            Math.hypot(mid.x-20.87,mid.z+36.815)<25 ||
            Math.hypot(mid.x-145.53,mid.z+117.08)<8 ||
            Math.hypot(mid.x-189.16,mid.z+159.28)<10 ||
            Math.hypot(mid.x-267.515,mid.z+232.7)<10 :
            arcs ? dist<24.3 : dist<32.5;
          const approach=duplicateStripe && Math.min(Math.hypot(mid.x-4.85,mid.z+21.18),
              Math.hypot(mid.x-37.89,mid.z+53.43))<46;
          if (!retire && !approach) keep.push(a,b,c);
        }
        g.setIndex(keep);
        if(lines) {
          // Quantized GLB crossings have a 70 mm extrusion and float above
          // the surveyed .06 m carriageway. Keep the footprint and compress
          // the paint into the .068–.073 m interval. The separate municipal
          // carriageways are higher and never use these campus markings.
          const inv=obj.matrixWorld.clone().invert();
          const paint=new THREE.Float32BufferAttribute(new Float32Array(p.count*3),3);
          wp.forEach((v,i)=>{
            const q=v.clone();
            q.y=.068+THREE.MathUtils.clamp((q.y-.139)/.070,0,1)*.005;
            q.applyMatrix4(inv);
            paint.setXYZ(i,q.x,q.y,q.z);
          });
          g.setAttribute('position',paint);
          g.computeBoundingBox();g.computeBoundingSphere();
        }
        return;
      }
      const names=getMeshMatNames(obj);
      const paved=names.some(n=>/^v4_(paving|cobble)/.test(n));
      if (north || lin) {
        if (!isClay && !paved && !names.includes('v4_metal')) return;
        const inv=obj.matrixWorld.clone().invert();
        const fp=new THREE.Float32BufferAttribute(new Float32Array(p.count*3),3);
        wp.forEach((v,i)=>{
          const q=v.clone();
          if (north && Math.abs(v.y+.02)<.002) q.y=.027;
          if (lin && v.y>-.021 && v.y<.014) q.y+=.044;
          q.applyMatrix4(inv);
          fp.setXYZ(i,q.x,q.y,q.z);
        });
        g.setAttribute('position',fp);
        g.computeBoundingBox();g.computeBoundingSphere();
      }
      if (isClay) return;
      if (paved) {
        const uv=new THREE.Float32BufferAttribute(new Float32Array(p.count*2),2);
        wp.forEach((v,i)=>uv.setXY(i,(v.x*.68+v.z*.733)/7.2,(v.z*.68-v.x*.733)/7.2));
        g.setAttribute('uv',uv);
        obj.material=names.includes('v4_cobble')?mats.site.pebble:north?mats.site.bond:mats.site.slab;
      }
      if (library && !Array.isArray(obj.material)) {
        // L4 quantizes several flagstone tops to exactly 0.2102. Keep the engraved
        // marks above the dressed flags, above the structural slab, with positive offsets.
        const mat=obj.material.clone() as THREE.MeshStandardMaterial;
        mat.polygonOffset=true;
        mat.polygonOffsetFactor=mat.polygonOffsetUnits=under(/^L4_Plaza$/)?1.8:paved?1.15:.45;
        if (paved) {
          const original=obj.material.onBeforeCompile.bind(obj.material);
          mat.onBeforeCompile=(shader,renderer)=>{
            original(shader,renderer);
            shader.fragmentShader=shader.fragmentShader.replace('#include <color_fragment>',`
              #include <color_fragment>
              vec2 d=vSite.xz-vec2(194.1,-3.7);
              float radius=length(d);
              float theta=atan(d.y,d.x)*12.;
              float spoke=abs(sin(theta))*radius/12.;
              float fade=1.-smoothstep(.015,.09,fwidth(radius));
              float joint=min(spoke,abs(fract(radius/1.15+.5)-.5));
              diffuseColor.rgb*=1.-.32*fade*(1.-smoothstep(.012,.043,joint))*(1.-smoothstep(6.6,7.,radius));
              diffuseColor.rgb=mix(diffuseColor.rgb,vec3(.29,.076,.04),1.-smoothstep(.58,.63,radius));
            `);
          };
          mat.customProgramCacheKey=()=> 'L4-radial-v75';
        }
        obj.material=mat;
      }
    };

    const attachV4Model = (item: V4StreamItem, gltf: GLTF) => {
      let hasLegacyWestGateExtendedRoad = false;
      const signageCloneCache = new Map<string, THREE.MeshStandardMaterial>();
      const attachSignageGlowOnMesh = (mesh: THREE.Mesh) => {
        if (isClay || isWhitebox) return;
        const resolveKind = (matName: string): SignageGlowKind | null => {
          if (item.id === 'admin_tower') {
            if (matName === 'v4_red' && hasAncestorMatching(mesh, /^A4_Title_(SSE|NNW)$/)) {
              return 'admin_red';
            }
            if (matName === 'v4_soffit' && hasAncestorMatching(mesh, /^A4_Mortarboard$/)) {
              return 'mortarboard_soffit';
            }
          } else if (item.id === 'south_gate') {
            if (matName === 'v4_gold' && hasAncestorMatching(mesh, /^SG4_Bronze_Front$/)) {
              return 'landmark_gold';
            }
            if (matName === 'v4_light' && hasAncestorMatching(mesh, /^SG4_Monument_Grazers$/)) {
              return 'fixture_warm';
            }
            if (
              /^v4_(ashlar[012]|stone)$/.test(matName) &&
              hasAncestorMatching(mesh, /^SG4_Arch_([123]_Ashlar|Reveal_Ties)$/)
            ) {
              return 'arch_soffit';
            }
          } else if (item.id === 'west_gate') {
            if (
              (matName === 'v4_gold' && hasAncestorMatching(mesh, /^WG4_Inscription_Gold$/)) ||
              (matName === 'v4_motto_gold' && hasAncestorMatching(mesh, /^WG4_Motto_(Gold|Signature|Seal)$/))
            ) {
              return 'landmark_gold';
            }
            if (matName === 'v4_motto_red' && hasAncestorMatching(mesh, /^WG4_Motto_Seal$/)) {
              return 'motto_seal_red';
            }
            if (
              matName === 'v4_light' &&
              hasAncestorMatching(mesh, /^WG4_(Monument_Uplights|Monument_Wall|(ne|sw)_Slot_Lights)$/)
            ) {
              return 'fixture_warm';
            }
          } else if (item.id === 'library') {
            if (matName === 'v4_lib_brass' && hasAncestorMatching(mesh, /^L4_Inscription_name$/)) {
              return 'landmark_gold';
            }
            if (matName === 'v4_lib_brass' && hasAncestorMatching(mesh, /^L4_Burnished_Entrance$/)) {
              return 'entrance_brass';
            }
            if (matName === 'v4_light' && hasAncestorMatching(mesh, /^L4_Context_bridge_290127045$/)) {
              return 'fixture_warm';
            }
          }
          return null;
        };

        const upgrade = (m: THREE.Material): THREE.Material => {
          if (!(m instanceof THREE.MeshStandardMaterial)) return m;
          const mn = (m.name || '').toLowerCase();
          const kind = resolveKind(mn);
          if (!kind) return m;
          const cacheKey = `${m.uuid}:${kind}`;
          let cloned = signageCloneCache.get(cacheKey);
          if (!cloned) {
            cloned = m.clone();
            applySignageGlow(cloned, kind);
            signageCloneCache.set(cacheKey, cloned);
          }
          return cloned;
        };

        if (Array.isArray(mesh.material)) {
          mesh.material = mesh.material.map(upgrade);
        } else if (mesh.material) {
          mesh.material = upgrade(mesh.material);
        }
      };

      gltf.scene.updateMatrixWorld(true);
      gltf.scene.traverse((obj) => {
        const effName = obj.name || obj.parent?.name || '';
        // Library V4: hide standalone river/road/bank context in full campus mode; keep refined plaza bridge!
        if (item.id === 'library' && !heroOnly && obj.name.startsWith('L4_Context_')) {
          obj.visible = obj.name.startsWith('L4_Context_bridge_290127045');
        }
        // Sports & Music V4: clip only stadium track/turf overlay slabs, preserving all grandstand steps & Music College site!
        if (item.id === 'sports_music' && obj.name === 'SM4_Site_Context') {
          stripSportsPitchSlabs(obj);
        }
        // Raise Lin Plaza South Reflecting Pond water (+0.23m) once cleanly above campus lawn (0.025m)
        if (item.id === 'lin_plaza' && obj.name === 'LP4_South_Reflecting_Pond' && !obj.userData.pondRaised) {
          obj.position.y += 0.23;
          obj.userData.pondRaised = true;
        }
        // Track South Gate static water basins (works for both direct Mesh and gltfpack wrapper Object3D!)
        if (item.id === 'south_gate' && !isClay && /^SG4_(west|east)_Water$/.test(obj.name)) {
          southGateStaticBasins.push(obj);
        }
        if (obj instanceof THREE.Mesh) {
          const matNames = getMeshMatNames(obj);
          // Strict guard: hide any off-campus skyline mesh if ever present in full V4 mode
          if (effName.startsWith('HQU_City_Skyline')) {
            obj.visible = false;
            return;
          }
          // Eliminate duplicate standalone preview roads (V4_road) inside PHX4_Site_Context & WYX4_Site_Plaza
          // so only the single unified OSM campus road network renders (zero gray/black dual-road crossing!).
          if (
            !heroOnly &&
            ((item.id === 'phoenix_dorms' && hasAncestorMatching(obj, /^PHX4_Site_Context$/)) ||
              (item.id === 'wangyuanxing' && hasAncestorMatching(obj, /^WYX4_Site_Plaza$/))) &&
            matNames.length > 0 &&
            matNames.every((mn) => /^v4_road(\.\d+)?$/.test(mn))
          ) {
            obj.visible = false;
            return;
          }
          // Detect whether West Gate GLB is legacy V7.1 (extended V4_road slab crossing Duishan West Rd)
          // vs V7.2 (V4_gate_asphalt cleanly ending at ly=-7.65m flush with Duishan West Rd).
          if (
            item.id === 'west_gate' &&
            hasAncestorMatching(obj, /^WG4_Site_Plaza$/) &&
            matNames.some((mn) => /^v4_road(\.\d+)?$/.test(mn)) &&
            obj.geometry
          ) {
            obj.geometry.computeBoundingBox();
            if (obj.geometry.boundingBox) {
              const bb = obj.geometry.boundingBox.clone().applyMatrix4(obj.matrixWorld);
              if (bb.min.x < -240 || bb.min.z < -265) {
                hasLegacyWestGateExtendedRoad = true;
              }
            }
          }
          // V6.5 Stone Bridge Balustrade Upgrade + dual-road safety guard on city_context
          if (item.id === 'city_context') {
            const matArr = Array.isArray(obj.material) ? obj.material : obj.material ? [obj.material] : [];
            const isLegacyBridgeRail =
              matArr.length === 1 &&
              /^(ctx_bridge_parapet|ctx_bridge_railing)$/i.test(matArr[0]?.name || '');
            const isDuplicateGroundRoad =
              !hasAncestorMatching(obj, /^HQU_Campus_Bridges_V4$/) &&
              matNames.length > 0 &&
              matNames.every((mn) => /^(v4_road|ctx_road|asphalt_road)/.test(mn));
            if (isLegacyBridgeRail || isDuplicateGroundRoad) {
              obj.visible = false;
              return;
            }
          }
          if (obj.geometry) {
            obj.geometry.computeBoundingSphere();
          }
          obj.frustumCulled = true;
          const noShadowHero =
            (item.id === 'library' && effName === 'L4_Curtain_Panes') ||
            ((item.id === 'south_gate' || item.id === 'admin_tower') && /^(SG4_(west|east)_Water|A4_IGU)$/.test(effName)) ||
            (item.id === 'sports_music' && hasAncestorMatching(obj, /^SM4_Track_(Field|Lines)$/)) ||
            (item.id === 'campus_grounds' &&
              hasAncestorMatching(
                obj,
                /^(CG4_Courts_Base_Curbs|CG4_Courts_Surfaces|CG4_Courts_Markings|CG4_Crescent_Paving|CG4_Crescent_Inlays|CG4_Crossings_Markings|CG4_Crossings_Curbs|CG4_Roundabout_Sidewalks|CG4_PhoenixEast_Pool_Deck|CG4_PhoenixEast_Courts_Surfaces|CG4_PhoenixEast_Courts_Markings|CG4_PhoenixEast_Pool_Water|CG4_PhoenixSouth_Surfaces|CG4_PhoenixSouth_Markings|CG4_LinPlazaTennis_Surfaces|CG4_LinPlazaTennis_Markings)$/,
              ));
          obj.castShadow = item.castShadow && !noShadowHero;
          obj.receiveShadow = true;

          if (item.id === 'city_context' && isClay) {
            obj.material = contextClayMat;
          } else if (Array.isArray(obj.material)) {
            obj.material.forEach((mm) => enhanceMaterial(mm, item.isCoreV4Hero));
          } else if (obj.material) {
            enhanceMaterial(obj.material, item.isCoreV4Hero);
          }
          attachSignageGlowOnMesh(obj);
          if (!heroOnly) refineSiteMesh(obj,item.id);
          // V9.5 3D Terrain Grounding: drape continuous perimeter walls & site contexts vertex-by-vertex;
          // lift independent buildings, flat courts/pool/stadium & East Gate to exact shared padY!
          const isDrapedStructure =
            (item.id === 'campus_grounds' && hasAncestorMatching(obj, /^CG4_PerimeterWall_(Iron|Stone)$/)) ||
            (item.id === 'north_dorms' && hasAncestorMatching(obj, /^ND4_Site_Context$/)) ||
            (item.id === 'phoenix_dorms' && hasAncestorMatching(obj, /^PHX4_Site_Context$/)) ||
            (item.id === 'sports_music' && hasAncestorMatching(obj, /^SM4_Site_Context$/));
          groundMeshToTerrain(obj, isDrapedStructure ? 'drape' : 'rigid');
          if (!isClay && !matNames.some(n=>/water|pond|line_|court|turf|flag/.test(n))) {
            obj.layers.enable(lakeLayer);
            // The GLBs also contain paving without usable texture coordinates.
            if (!Array.isArray(obj.material) && /^v4_(paving|plaza_granite)$/.test(obj.material.name.toLowerCase())) {
              const g=obj.geometry, pos=g.getAttribute('position');
              const uv=new THREE.Float32BufferAttribute(new Float32Array(pos.count*2),2);
              const v=new THREE.Vector3();
              for (let i=0;i<pos.count;i++) {
                v.fromBufferAttribute(pos,i).applyMatrix4(obj.matrixWorld);
                uv.setXY(i,(v.x*.68+v.z*.733)/7.2,(v.z*.68-v.x*.733)/7.2);
              }
              g.setAttribute('uv',uv);
              obj.material=mats.site.bond;
            }
          }
          // Protect Admin Tower Crescent Plaza dark-granite radial inlays (17mm above light granite paving) from distant Z-fighting
          if (item.id === 'campus_grounds' && effName === 'CG4_Crescent_Inlays' && obj.material && !Array.isArray(obj.material)) {
            const inlayMat = obj.material.clone();
            inlayMat.polygonOffset = true;
            inlayMat.polygonOffsetFactor = -1;
            inlayMat.polygonOffsetUnits = -2;
            obj.material = inlayMat;
          }
        }
      });

      // Compatibility bridge: if legacy V7.1 West Gate GLB (extended V4_road slab + bollards across Duishan West Rd)
      // is active, hide the overlapping procedural Duishan West Rd segment so zero black asphalt cuts through bollards.
      // When V7.2 West Gate GLB is baked (gate_asphalt trimmed to ly=-7.65m), Duishan West Rd stays seamlessly visible!
      if (item.id === 'west_gate') {
        scene.traverse((o) => {
          if (o.userData?.westGateDuishanOverlay) {
            o.visible = !hasLegacyWestGateExtendedRoad;
          }
        });
      }

      gltf.scene.userData.campusAsset = item.file;
      gltf.scene.userData.v4AssetId = item.id;
      scene.add(gltf.scene);
      // Atomic same-frame swap: immediately hide & dispose matching LOD0 group so zero ghosting/Z-fighting occurs!
      if (item.isV4Group) {
        removeAndDisposeLod0Group(item.id);
      }
    };

    const loadedIds = new Set<string>();
    const failedIds = new Set<string>();
    const inFlightIds = new Set<string>();
    const totalV4Groups = selectedCatalog.filter((it) => it.isV4Group).length;
    const totalAll = selectedCatalog.length;
    let pinnedAssetId: string | null = null;
    let priorityLabel: string | null = null;
    let currentActiveLabel: string | null = null;
    let currentActivePct: number | null = null;
    let stage0Ms = 0;
    let allReadyMs: number | null = null;
    let streamRunning = false;

    const emitStream = (activeLabel: string | null, activePct: number | null, done = false) => {
      currentActiveLabel = activeLabel;
      currentActivePct = activePct;
      const loadedV4 = selectedCatalog.filter((it) => it.isV4Group && loadedIds.has(it.id)).length;
      const loadedAll = loadedIds.size;
      onStreamProgress?.({
        loadedV4,
        totalV4: totalV4Groups,
        loadedAll,
        totalAll,
        activeLabel,
        activePct,
        priorityLabel,
        failedCount: failedIds.size,
        done,
        lod0Ready: lod0ReadyMs !== null,
      });
      if (done) {
        onBackgroundStatus?.(null);
      } else if (priorityLabel) {
        const pctStr = activePct !== null ? ` ${activePct}%` : '';
        onBackgroundStatus?.(`全校极速就绪 · 优先升级 ${priorityLabel}${pctStr} (${loadedV4}/${totalV4Groups})`);
      } else if (activeLabel) {
        const pctStr = activePct !== null ? ` ${activePct}%` : '';
        onBackgroundStatus?.(`全校极速就绪 · 1:1 精模升级 ${loadedV4}/${totalV4Groups} · ${activeLabel}${pctStr}`);
      } else {
        onBackgroundStatus?.(`全校极速就绪 · 1:1 精模升级 ${loadedV4}/${totalV4Groups}`);
      }
    };

    // Stage 0: Ultra-fast full-campus gate:
    // - Full campus mode: campus_lod0_shell[_clay].glb (ALL 69 buildings!) + campus_city_context_v4.glb (+ foliage)
    // - HeroOnly mode: requested hero(es) directly without LOD0 shell
    const useLod0Shell = !heroOnly;
    const stage0Items = heroOnly
      ? selectedCatalog.slice()
      : selectedCatalog.filter((it) => it.stage === 0 || (library.selected && it.id === 'library'));
    const pendingQueue = selectedCatalog.filter((it) => !stage0Items.includes(it));

    // Explicit priority promotion (triggered by landmark button click or ?landmark= deep link)
    const promoteInQueue = (assetId: string, labelOverride?: string) => {
      if (!assetId || loadedIds.has(assetId) || inFlightIds.has(assetId)) return;
      const idx = pendingQueue.findIndex((it) => it.id === assetId);
      if (idx >= 0) {
        const [item] = pendingQueue.splice(idx, 1);
        pendingQueue.unshift(item);
        pinnedAssetId = assetId;
        priorityLabel = labelOverride || item.shortLabel;
        emitStream(currentActiveLabel || item.shortLabel, currentActivePct, false);
      }
    };

    if (initialPriorityAssetId) {
      promoteInQueue(initialPriorityAssetId);
    }

    onProgress?.(
      46,
      isClay
        ? '正在极速加载全校 69 栋 V9.6 实景精修白模远景壳...'
        : '正在极速加载全校 69 栋 V9.6 实景精修远景壳与 2026 实景东门...',
    );

    const loadFoliageInStage0 = SHOW_CAMPUS_TREES && !heroOnly && !isClay;
    const totalStage0Tasks = stage0Items.length + (useLod0Shell ? 1 : 0) + (loadFoliageInStage0 ? 1 : 0);
    let stage0Done = 0;

    // Load Stage 0 in parallel (~1.0-1.4 MB Brotli total -> all 69 buildings visible in 3-5 seconds!)
    const [foliagePrototypes] = await Promise.all([
      loadFoliageInStage0
        ? loadFoliagePrototypes().then((res) => {
            stage0Done++;
            onProgress?.(46 + Math.round((stage0Done / totalStage0Tasks) * 44), '已加载凤凰木与大王椰子植物原型');
            return res;
          })
        : Promise.resolve({ phoenix: null, palm: null, banyan: null, shrub: null }),
      useLod0Shell
        ? loadGlbResilient(lod0ShellFile).then((gltf) => {
            attachLod0Shell(gltf);
            stage0Done++;
            onProgress?.(
              46 + Math.round((stage0Done / totalStage0Tasks) * 44),
              isClay ? '全校 69 栋白模极速壳已就绪' : '全校 69 栋建筑极速远景壳已就绪',
            );
          })
        : Promise.resolve(),
      ...stage0Items.map(async (item) => {
        const gltf = await loadGlbResilient(item.file);
        attachV4Model(item, gltf);
        loadedIds.add(item.id);
        stage0Done++;
        onProgress?.(46 + Math.round((stage0Done / totalStage0Tasks) * 44), `已加载 ${item.label}`);
      }),
    ]);

    stage0Ms = Math.round(performance.now() - tStart);
    if (pendingQueue.length > 0) {
      emitStream(null, 0, false);
    }

    // Camera-frustum & distance dynamic selector:
    // Whenever the user flies anywhere, the next downloaded 1:1 Meshopt hero pack is ALWAYS
    // the closest unloaded district inside the active camera view!
    const tmpSphere = new THREE.Sphere();
    const pickNextByCamera = (): V4StreamItem | undefined => {
      if (pendingQueue.length === 0) return undefined;

      // 1) Explicit pinned target (clicked landmark or ?landmark= param) always wins first
      if (pinnedAssetId) {
        const pIdx = pendingQueue.findIndex((it) => it.id === pinnedAssetId);
        if (pIdx >= 0) {
          pinnedAssetId = null;
          return pendingQueue.splice(pIdx, 1)[0];
        }
        pinnedAssetId = null;
      }

      // 2) Score every remaining district against live camera frustum & look-ahead focus point
      const hint = getCameraPriorityHint?.();
      if (!hint) {
        return pendingQueue.shift();
      }
      const [cx, , cz] = hint.pos;
      const [lx, , lz] = hint.lookPoint;
      let bestIdx = 0;
      let bestScore = Infinity;

      for (let i = 0; i < pendingQueue.length; i++) {
        const item = pendingQueue[i];
        let minItemScore = Infinity;
        for (const [ax, az, rad] of item.anchors) {
          tmpSphere.center.set(ax, 12, az);
          tmpSphere.radius = rad;
          const inFrustum = hint.frustum.intersectsSphere(tmpSphere);
          const dLook = Math.max(0, Math.hypot(ax - lx, az - lz) - rad * 0.75);
          const dCam = Math.max(0, Math.hypot(ax - cx, az - cz) - rad * 0.75);
          const distScore = dLook * 0.65 + dCam * 0.35;
          const score = (inFrustum ? -10000 : 0) + distScore;
          if (score < minItemScore) minItemScore = score;
        }
        if (minItemScore < bestScore) {
          bestScore = minItemScore;
          bestIdx = i;
        }
      }
      return pendingQueue.splice(bestIdx, 1)[0];
    };

    // Pipelined single-stream network fetch + overlapped Meshopt/Draco decode:
    // On a single-origin ~3-4 Mbps ECS link, 1 active download gets 100% of bandwidth while
    // overlapping decode of the previous packet so each 1:1 hero swaps in seamlessly!
    const runBackgroundStream = async () => {
      if (streamRunning) return;
      if (pendingQueue.length === 0) {
        if (allReadyMs === null) allReadyMs = stage0Ms;
        emitStream(null, 100, true);
        if (failedIds.size === 0) disposeDracoSafely();
        return;
      }

      streamRunning = true;
      let prevDecode: Promise<void> = Promise.resolve();

      try {
        while (pendingQueue.length > 0) {
          const item = pickNextByCamera();
          if (!item) break;
          inFlightIds.add(item.id);
          emitStream(item.shortLabel, 0, false);

          let buffer: ArrayBuffer | null = null;
          try {
            buffer = await fetchArrayBufferWithRetry(
              item.file,
              3,
              (pct) => emitStream(item.shortLabel, pct, false),
              28000,
            );
          } catch (err) {
            failedIds.add(item.id);
            inFlightIds.delete(item.id);
            if (priorityLabel === item.shortLabel || priorityLabel === item.label) priorityLabel = null;
            console.warn(`[HQU] V7 streaming fetch failed after retries (${item.file}):`, err);
            emitStream(null, null, false);
            continue;
          }

          await prevDecode;
          const readyBuf = buffer;
          prevDecode = (async () => {
            try {
              const gltf = await parseGlbBufferResilient(readyBuf);
              attachV4Model(item, gltf);
              loadedIds.add(item.id);
              failedIds.delete(item.id);
            } catch (err) {
              failedIds.add(item.id);
              console.warn(`[HQU] V7 decode failed (${item.file}):`, err);
            } finally {
              inFlightIds.delete(item.id);
              if (priorityLabel === item.shortLabel || priorityLabel === item.label) priorityLabel = null;
            }
            emitStream(currentActiveLabel, currentActivePct, false);
            await yieldToMainThread();
          })();
        }

        await prevDecode;
        allReadyMs = Math.round(performance.now() - tStart);
        emitStream(null, 100, true);
        if (failedIds.size === 0) {
          disposeDracoSafely();
        }
      } finally {
        streamRunning = false;
      }
    };

    const retryFailedAssets = async () => {
      if (failedIds.size === 0 || streamRunning) return;
      const toRetry = selectedCatalog.filter((it) => failedIds.has(it.id));
      failedIds.clear();
      for (const it of toRetry) {
        if (!loadedIds.has(it.id) && !pendingQueue.includes(it)) {
          pendingQueue.push(it);
        }
      }
      await runBackgroundStream();
    };

    let deferredReady: Promise<void>;
    if (waitAll) {
      await runBackgroundStream();
      deferredReady = Promise.resolve();
    } else {
      deferredReady = runBackgroundStream();
    }

    return {
      foliagePrototypes,
      campusMode: route.mode,
      prioritizeAsset: (assetId: string) => promoteInQueue(assetId),
      retryFailedAssets,
      getStreamStats: () => ({
        mode: route.mode,
        loadedIds: [...loadedIds],
        pendingIds: [...inFlightIds, ...pendingQueue.map((q) => q.id)],
        failedIds: [...failedIds],
        lod0RemainingIds: [...lod0NodesByGroup.keys()],
        lod0ReadyMs,
        stage0Ms,
        allReadyMs,
        v4Count: selectedCatalog.filter((it) => it.isV4Group && loadedIds.has(it.id)).length,
        v4Total: totalV4Groups,
      }),
      getSouthGateStaticBasins: () => southGateStaticBasins,
      deferredReady,
    };
  }

  // =========================================================================
  // LEGACY / WHITEBOX MODE (?campus=legacy, ?southGate=v3/v2/legacy, ?whitebox=1)
  // =========================================================================
  const southGateFileMap: Record<string, string> = {
    legacy: `${ASSET_BASE}models/hero_south_gate_legacy.glb${V}`,
    clay: `${ASSET_BASE}models/hero_south_gate_clay.glb${V}`,
    calibrated: `${ASSET_BASE}models/hero_south_gate_v2.glb${V}`,
    v2: `${ASSET_BASE}models/hero_south_gate_v2.glb${V}`,
    v3_clay: `${ASSET_BASE}models/hero_south_gate_v3_clay.glb${V}`,
    v3: `${ASSET_BASE}models/hero_south_gate_v3.glb${V}`,
    v4: `${ASSET_BASE}models/hero_south_gate_v4.glb?v=${V4_ASSET_VER}`,
    v4_clay: `${ASSET_BASE}models/hero_south_gate_v4_clay.glb?v=${V4_ASSET_VER}`,
  };
  const adminTowerFileMap: Record<string, string> = {
    legacy: `${ASSET_BASE}models/hero_admin_tower.glb${V}`,
    v3_clay: `${ASSET_BASE}models/hero_admin_tower_v3_clay.glb${V}`,
    v3: `${ASSET_BASE}models/hero_admin_tower_v3.glb${V}`,
    v4: `${ASSET_BASE}models/hero_admin_tower_v4.glb?v=${V4_ASSET_VER}`,
    v4_clay: `${ASSET_BASE}models/hero_admin_tower_v4_clay.glb?v=${V4_ASSET_VER}`,
  };
  const southGateFile = southGateFileMap[southGateVariant] || `${ASSET_BASE}models/hero_south_gate.glb${V}`;
  const adminTowerFile = adminTowerFileMap[adminTowerVariant] || `${ASSET_BASE}models/hero_admin_tower.glb${V}`;

  const archFiles: { file: string; label: string; castShadow: boolean; wbTier: 'hero' | 'campus' | 'city' }[] = [
    { file: southGateFile, label: `南门模型 (${southGateVariant})`, castShadow: true, wbTier: 'hero' },
    { file: `${ASSET_BASE}models/hero_west_east_gates.glb${V}`, label: '实景坐标西门（兑山西路中轴）、东门石牌坊与东2门（V7）', castShadow: true, wbTier: 'hero' },
    { file: adminTowerFile, label: `26层博士帽主楼与弯月裙楼 (${adminTowerVariant})`, castShadow: true, wbTier: 'hero' },
    { file: `${ASSET_BASE}models/hero_corridor_conference.glb${V}`, label: '683m红砖可步行长廊、红塔群、王源兴与龙舟码头（V7）', castShadow: true, wbTier: 'hero' },
    { file: library.file, label: `郑年锦图书馆（${library.variant}）`, castShadow: true, wbTier: 'hero' },
    { file: `${ASSET_BASE}models/campus_architecture.glb${V}`, label: '全校52栋楼牌、散水铺装、屋顶机房与宿舍双杆晾衣架（V7）', castShadow: true, wbTier: 'campus' },
  ];

  // Gate 2 color-coded architectural whitebox helpers
  const wbHeroMat = new THREE.MeshStandardMaterial({ color: '#e8766a', roughness: 0.90, metalness: 0.0 });
  const wbCampusVertexMat = new THREE.MeshStandardMaterial({ vertexColors: true, roughness: 0.90, metalness: 0.0 });
  const wbEdgeHeroMat = new THREE.LineBasicMaterial({ color: '#4d2b28', transparent: true, opacity: 0.28 });
  const wbEdgeCampusMat = new THREE.LineBasicMaterial({ color: '#39414a', transparent: true, opacity: 0.24 });

  const wbCatColor = (cat: string): THREE.Color => {
    if (cat === 'teaching_ag') return new THREE.Color('#f2de86');
    if (cat === 'academic_lab' || cat === 'academic_center') return new THREE.Color('#c8a5ee');
    if (cat === 'dormitory') return new THREE.Color('#84bff2');
    if (cat === 'canteen') return new THREE.Color('#f5b36d');
    if (cat === 'lin_rotunda' || cat === 'stadium_stand' || cat === 'sports_hall' || cat === 'admin_tower' || cat === 'admin_podium' || cat === 'library' || cat === 'conference' || cat === 'corridor_spine' || cat === 'gate_wing') {
      return new THREE.Color('#e8766a');
    }
    if (cat === 'campus_misc') return new THREE.Color('#9de0b5');
    return new THREE.Color('#e5e3de');
  };

  const wbBuildingBoxes = (isWhitebox && campusBuildings ? campusBuildings.filter((b) => b.inCampus) : []).map((b) => {
    let minX = Infinity, maxX = -Infinity, minZ = Infinity, maxZ = -Infinity;
    for (const [px, pz] of b.outer) {
      if (px < minX) minX = px;
      if (px > maxX) maxX = px;
      if (pz < minZ) minZ = pz;
      if (pz > maxZ) maxZ = pz;
    }
    return { minX: minX - 4.5, maxX: maxX + 4.5, minZ: minZ - 4.5, maxZ: maxZ + 4.5, col: wbCatColor(b.category) };
  });

  const colorizeCampusWhitebox = (mesh: THREE.Mesh) => {
    const geo = mesh.geometry;
    const pos = geo.attributes.position;
    if (!pos) return;
    mesh.updateMatrixWorld(true);
    const v = new THREE.Vector3();
    const defCol = new THREE.Color('#e4e2dc');
    const cols = new Float32Array(pos.count * 3);
    for (let i = 0; i < pos.count; i++) {
      v.fromBufferAttribute(pos, i).applyMatrix4(mesh.matrixWorld);
      let c = defCol;
      for (let j = 0; j < wbBuildingBoxes.length; j++) {
        const bb = wbBuildingBoxes[j];
        if (v.x >= bb.minX && v.x <= bb.maxX && v.z >= bb.minZ && v.z <= bb.maxZ) {
          c = bb.col;
          break;
        }
      }
      cols[i * 3] = c.r;
      cols[i * 3 + 1] = c.g;
      cols[i * 3 + 2] = c.b;
    }
    geo.setAttribute('color', new THREE.BufferAttribute(cols, 3));
    mesh.material = wbCampusVertexMat;
  };

  const buildExactOsmBZonePodium = (whiteMat: THREE.Material, glassMat: THREE.Material, roofMat: THREE.Material): THREE.Group => {
    const grp = new THREE.Group();
    grp.name = 'HQU_AdminTower_BZone_ExactOSM';
    grp.position.set(200.8, 0, 289.2);

    const addPart = (geo: THREE.BufferGeometry, mat: THREE.Material, x: number, y: number, z: number, ry: number) => {
      const m = new THREE.Mesh(geo, mat);
      m.position.set(x, y, z);
      m.rotation.y = ry;
      m.castShadow = true;
      m.receiveShadow = true;
      grp.add(m);
    };

    const rMid = 51.2;
    const nSeg = 26;
    const aStart = THREE.MathUtils.degToRad(37.0);
    const aEnd = THREE.MathUtils.degToRad(-112.0);
    for (let i = 0; i < nSeg; i++) {
      const a0 = aStart + (i / nSeg) * (aEnd - aStart);
      const a1 = aStart + ((i + 1) / nSeg) * (aEnd - aStart);
      const am = 0.5 * (a0 + a1);
      const segLen = Math.abs(rMid * (a1 - a0)) + 0.55;
      const ca = Math.cos(am);
      const sa = Math.sin(am);
      const px = ca * rMid;
      const pz = sa * rMid;
      const ry = -am;
      addPart(new THREE.BoxGeometry(19.6, 12.2, segLen), glassMat, px, 6.1, pz, ry);
      addPart(new THREE.BoxGeometry(20.6, 0.72, segLen + 0.25), roofMat, px, 12.55, pz, ry);
      addPart(new THREE.BoxGeometry(21.4, 0.45, segLen + 0.3), whiteMat, px, 13.05, pz, ry);
      for (const zb of [0.6, 4.4, 8.4]) {
        addPart(new THREE.BoxGeometry(20.4, 0.52, segLen + 0.22), whiteMat, px, zb, pz, ry);
      }
      addPart(new THREE.BoxGeometry(0.95, 13.0, 0.65), whiteMat, ca * (rMid + 10.2), 6.5, sa * (rMid + 10.2), ry);
      addPart(new THREE.BoxGeometry(0.85, 13.0, 0.60), whiteMat, ca * (rMid - 10.1), 6.5, sa * (rMid - 10.1), ry);
      addPart(new THREE.BoxGeometry(21.6, 0.92, 0.65), whiteMat, px, 14.2, pz, ry);
    }

    const wingCx = -88.9;
    const wingCz = -38.6;
    const wingLen = 149.0;
    const wingRy = Math.atan2(31.8, 145.6);
    addPart(new THREE.BoxGeometry(wingLen, 12.4, 19.4), glassMat, wingCx, 6.2, wingCz, wingRy);
    addPart(new THREE.BoxGeometry(wingLen + 0.8, 0.85, 20.6), whiteMat, wingCx, 12.85, wingCz, wingRy);
    for (const zb of [0.6, 4.4, 8.4]) {
      addPart(new THREE.BoxGeometry(wingLen + 0.4, 0.48, 20.0), whiteMat, wingCx, zb, wingCz, wingRy);
    }
    const ux = Math.cos(wingRy);
    const uz = -Math.sin(wingRy);
    const nx = -uz;
    const nz = ux;
    for (let s = -70; s <= 70; s += 7) {
      for (const side of [-9.9, 9.9]) {
        addPart(new THREE.BoxGeometry(0.75, 13.0, 0.85), whiteMat, wingCx + ux * s + nx * side, 6.5, wingCz + uz * s + nz * side, wingRy);
      }
    }
    return grp;
  };

  let plazaBridge: THREE.Object3D | undefined;
  const replacePlazaBridge = (root: THREE.Object3D) => {
    if (!plazaBridge) return;
    const expected = new Map([
      ['granite_dark', 888], ['granite_plaza', 432], ['stone_light', 384],
      ['metal_dark_railing', 336], ['bike_blue', 84], ['bike_yellow', 84],
    ]);
    const edits = new Map<THREE.BufferGeometry, number[]>();
    const len = Math.hypot(-36.4, 32.34), ux = -36.4 / len, uz = 32.34 / len;
    const c = Math.cos(0.58), s = Math.sin(0.58);
    root.traverse((obj) => {
      if (!(obj instanceof THREE.Mesh) || Array.isArray(obj.material)) return;
      const name = obj.material.name;
      if (!expected.has(name)) return;
      const geo: THREE.BufferGeometry = obj.geometry;
      const idx = geo.index;
      if (!idx) return;
      const pos = geo.attributes.position;
      const inside = new Uint8Array(pos.count);
      for (let i = 0; i < pos.count; ++i) {
        const y = pos.getY(i);
        if (y > 1.7 || y < -0.4) continue;
        const x = pos.getX(i), z = pos.getZ(i);
        const bx = x - 137.42, bz = z - 48.61, t = bx * ux + bz * uz;
        const dx = x - 122, dz = z - 48, r = dx * c + dz * s;
        if ((t >= -0.2 && t <= len + 0.2 && Math.abs(bx * uz - bz * ux) < 3.38) ||
            (r >= -0.4 && r <= 14.05 && Math.abs(dx * s - dz * c) < 0.85)) inside[i] = 1;
      }
      const removed: number[] = [];
      for (let j = 0; j < idx.count; j += 3) {
        if (inside[idx.getX(j)] && inside[idx.getX(j + 1)] && inside[idx.getX(j + 2)]) removed.push(j);
      }
      if (removed.length === expected.get(name)) edits.set(geo, removed);
    });
    if (edits.size !== expected.size) {
      plazaBridge.visible = false;
      return;
    }
    for (const [geo, removed] of edits) {
      const index = geo.index!;
      let end = index.count;
      for (let i = removed.length - 1; i >= 0; --i) {
        end -= 3;
        index.array.copyWithin(removed[i], end, end + 3);
      }
      geo.setIndex(new THREE.BufferAttribute(index.array.slice(0, end), 1));
    }
    root.userData.replacedLibraryTriangles = [...expected.values()].reduce((sum, n) => sum + n, 0);
    plazaBridge.visible = true;
  };

  const attachArchModel = (
    item: { file: string; label: string; castShadow: boolean; wbTier: 'hero' | 'campus' | 'city' },
    gltf: GLTF,
  ) => {
    if (item.file === adminTowerFile && (adminTowerVariant === 'v3' || adminTowerVariant === 'v3_clay')) {
      const toRemove: THREE.Object3D[] = [];
      gltf.scene.traverse((o) => {
        if (o.name === 'HQU_AdminTower_Crescent_Podium' || o.name === 'HQU_AdminTower_BZone_Bridge') {
          toRemove.push(o);
        }
      });
      for (const o of toRemove) o.parent?.remove(o);
      const bWhite = new THREE.MeshStandardMaterial({ color: isWarmSun ? '#faf6ee' : '#f4f2ec', roughness: 0.56, metalness: 0.02 });
      const bGlass = new THREE.MeshStandardMaterial({ color: '#9cc4e4', roughness: 0.10, metalness: 0.34, envMapIntensity: 2.2 });
      const bRoof = new THREE.MeshStandardMaterial({ color: '#5c7c94', roughness: 0.65, metalness: 0.08 });
      gltf.scene.add(buildExactOsmBZonePodium(bWhite, bGlass, bRoof));
    }
    if (library.v4 && item.wbTier === 'campus' && !isWhitebox) replacePlazaBridge(gltf.scene);
    const meshesToEdge: THREE.Mesh[] = [];
    gltf.scene.traverse((obj) => {
      if (library.v4 && item.file === library.file && !heroOnly && obj.name.startsWith('L4_Context_')) {
        obj.visible = obj.name.startsWith('L4_Context_bridge_290127045') && !isWhitebox;
        if (obj.visible && obj.name === 'L4_Context_bridge_290127045') plazaBridge = obj;
      }
      if (obj instanceof THREE.Mesh) {
        obj.frustumCulled = true;
        obj.castShadow = item.castShadow && !(library.v4 && obj.name === 'L4_Curtain_Panes') && !(isV4 && /^(SG4_(west|east)_Water|A4_IGU)$/.test(obj.name));
        obj.receiveShadow = true;
        if (isWhitebox) {
          if (item.wbTier === 'hero') {
            obj.material = wbHeroMat;
          } else {
            colorizeCampusWhitebox(obj);
          }
          meshesToEdge.push(obj);
        } else if (Array.isArray(obj.material)) {
          obj.material.forEach((mm) => enhanceMaterial(mm, true));
        } else if (obj.material) {
          enhanceMaterial(obj.material, true);
        }
      }
    });
    if (isWhitebox) {
      const edgeMat = item.wbTier === 'hero' ? wbEdgeHeroMat : wbEdgeCampusMat;
      for (const m of meshesToEdge) {
        const edges = new THREE.LineSegments(new THREE.EdgesGeometry(m.geometry, 34), edgeMat);
        m.add(edges);
      }
    }
    gltf.scene.userData.campusAsset = item.file;
    scene.add(gltf.scene);
  };

  let loadedCount = 0;
  const loadedLegacy: string[] = [];
  const selected = heroOnly
    ? archFiles.filter((item) =>
        (library.selected && item.file === library.file) ||
        (isV4 && (item.file === southGateFile || item.file === adminTowerFile)))
    : archFiles;

  const deferredItems = waitAll || heroOnly
    ? []
    : selected.filter((item) => item.wbTier === 'campus');
  const blockingItems = selected.filter((item) => !deferredItems.includes(item));
  const coreHeroItems = blockingItems.filter((item) => item.file === southGateFile || item.file === adminTowerFile ||
    (library.selected && item.file === library.file));
  const secondaryItems = blockingItems.filter((item) => !coreHeroItems.includes(item));
  const totalBlocking = blockingItems.length + (isWhitebox || heroOnly ? 0 : 1);

  onProgress?.(44, isWhitebox ? '正在加载 Gate 2 分色纯白模几何体...' : library.selected ? '正在优先加载郑年锦图书馆...' : '正在加载旧版对照校园模型...');
  await Promise.all(
    coreHeroItems.map(async (item) => {
      const gltf = await loadGlbResilient(item.file);
      attachArchModel(item, gltf);
      loadedLegacy.push(item.file);
      loadedCount++;
      onProgress?.(42 + Math.round((loadedCount / Math.max(1, totalBlocking)) * 44), `已加载 ${item.label}`);
    }),
  );

  if (secondaryItems.length > 0) {
    await Promise.all(
      secondaryItems.map(async (item) => {
        try {
          const gltf = await loadGlbResilient(item.file);
          attachArchModel(item, gltf);
          loadedLegacy.push(item.file);
        } catch (err) {
          console.warn(`[HQU] Secondary model failed after retries (${item.file}):`, err);
        }
        loadedCount++;
        onProgress?.(42 + Math.round((loadedCount / Math.max(1, totalBlocking)) * 44), `已加载 ${item.label}`);
      }),
    );
  }

  if (isWhitebox || heroOnly) {
    disposeDracoSafely();
    const elapsedMs = Math.round(performance.now() - tStart);
    return {
      foliagePrototypes: { phoenix: null, palm: null, banyan: null, shrub: null },
      campusMode: route.mode,
      prioritizeAsset: () => {},
      retryFailedAssets: async () => {},
      getStreamStats: () => ({
        mode: route.mode,
        loadedIds: loadedLegacy,
        pendingIds: [],
        failedIds: [],
        lod0RemainingIds: [],
        lod0ReadyMs: null,
        stage0Ms: elapsedMs,
        allReadyMs: elapsedMs,
        v4Count: 0,
        v4Total: 0,
      }),
      getSouthGateStaticBasins: () => [],
    };
  }

  const foliagePrototypes = SHOW_CAMPUS_TREES
    ? (onProgress?.(86, '正在加载 Blender Alpha 镂空叶片凤凰木 / 大王椰子 / 南洋榕树...'), await loadFoliagePrototypes())
    : { phoenix: null, palm: null, banyan: null, shrub: null };
  const stage0Ms = Math.round(performance.now() - tStart);
  let allReadyMs: number | null = deferredItems.length === 0 ? stage0Ms : null;

  let deferredReady: Promise<void> | undefined;
  if (deferredItems.length > 0) {
    deferredReady = (async () => {
      onBackgroundStatus?.('正在后台补全旧版全校 52 栋教学楼与宿舍建筑...');
      try {
        for (const item of deferredItems) {
          try {
            const gltf = await loadGlbResilient(item.file);
            attachArchModel(item, gltf);
            loadedLegacy.push(item.file);
          } catch (err) {
            console.warn(`[HQU] Deferred campus model failed (${item.file}):`, err);
          }
        }
      } finally {
        allReadyMs = Math.round(performance.now() - tStart);
        disposeDracoSafely();
        onBackgroundStatus?.(null);
      }
    })();
  } else {
    disposeDracoSafely();
  }

  return {
    foliagePrototypes,
    campusMode: route.mode,
    prioritizeAsset: () => {},
    retryFailedAssets: async () => {},
    getStreamStats: () => ({
      mode: route.mode,
      loadedIds: loadedLegacy,
      pendingIds: [],
      failedIds: [],
      lod0RemainingIds: [],
      lod0ReadyMs: null,
      stage0Ms,
      allReadyMs,
      v4Count: 0,
      v4Total: 0,
    }),
    getSouthGateStaticBasins: () => [],
    deferredReady,
  };
}
