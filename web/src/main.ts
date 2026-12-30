import './style.css';
import * as THREE from 'three';
import { EffectComposer } from 'three/examples/jsm/postprocessing/EffectComposer.js';
import { RenderPass } from 'three/examples/jsm/postprocessing/RenderPass.js';
import { GTAOPass } from 'three/examples/jsm/postprocessing/GTAOPass.js';
import { UnrealBloomPass } from 'three/examples/jsm/postprocessing/UnrealBloomPass.js';
import { OutputPass } from 'three/examples/jsm/postprocessing/OutputPass.js';
import type { CampusData, LandmarkDef, TimeOfDay, ViewMode } from './types';
import { createCampusMaterials } from './world/materials';
import { createLakeReflection } from './world/lakeReflection';
import { createWaterMaterial } from './world/waterShader';
import { SkySystem } from './world/skySystem';
import { buildCampusTerrainAndWater } from './world/campusBuilder';
import { configureTerrain } from './world/terrainElevation';
import {
  loadBlenderCampusAssets,
  resolveCampusRoute,
  type CameraPriorityHint,
  type StreamProgressInfo,
} from './world/blenderCampusLoader';
import { LivingWorld, SHOW_CAMPUS_TREES } from './world/livingWorld';
import { PlayerController } from './gameplay/playerController';
import { CampusMinimap } from './gameplay/minimap';
import { CampusHud } from './ui/hud';

function setLoading(pct: number, text: string) {
  const bar = document.getElementById('loading-bar');
  const status = document.getElementById('loading-status');
  if (bar) bar.style.width = `${pct}%`;
  if (status) status.textContent = text;
}

async function fetchCampusJsonWithRetry(url: string, attempts = 3): Promise<CampusData> {
  const noCache = new URLSearchParams(window.location.search).get('nocache') === '1';
  let lastErr: unknown;
  for (let i = 1; i <= attempts; i++) {
    try {
      const res = await fetch(url, {
        credentials: 'same-origin',
        cache: noCache ? 'no-store' : 'default',
      });
      if (!res.ok) throw new Error(`HTTP ${res.status} (${url})`);
      return (await res.json()) as CampusData;
    } catch (err) {
      lastErr = err;
      if (i < attempts) {
        await new Promise((r) => setTimeout(r, 600 * i));
      }
    }
  }
  throw lastErr instanceof Error ? lastErr : new Error(`无法加载校园数据 (${url})`);
}

function createSafeRenderer(canvas: HTMLCanvasElement, isMobile: boolean): THREE.WebGLRenderer {
  const attempts: THREE.WebGLRendererParameters[] = isMobile
    ? [
        { canvas, antialias: true, powerPreference: 'default' },
        { canvas, antialias: false, powerPreference: 'default' },
      ]
    : [
        { canvas, antialias: true, powerPreference: 'high-performance' },
        { canvas, antialias: false, powerPreference: 'default' },
      ];
  let lastErr: unknown;
  for (const opts of attempts) {
    try {
      return new THREE.WebGLRenderer(opts);
    } catch (err) {
      lastErr = err;
    }
  }
  throw new Error(
    `当前浏览器无法初始化 WebGL 3D 渲染（${lastErr instanceof Error ? lastErr.message : String(lastErr)}），请尝试切换系统浏览器（Safari / Chrome / Edge）打开`,
  );
}

function enrichFullCampusLandmarks(data: CampusData, isLibraryV4: boolean) {
  const byId = new Map<string, LandmarkDef>();
  for (const lm of data.landmarks) byId.set(lm.id, lm);

  const libraryView = byId.get('library');
  if (isLibraryV4 && libraryView) {
    libraryView.dronePos = [120.1, 23.8, 53.8];
    libraryView.walkPos = [138.25, 1.75, 47.72];
    libraryView.target = [183.63, 9.6, -1.85];
  }

  // Curated 12-group Full-Campus V4 tour list (preserving all original landmark IDs!)
  const ordered: LandmarkDef[] = [
    {
      id: 'campus_overview',
      name: '全校高空鸟瞰（V10.1 电影实景版 · 主楼发光大字、黄金光影与写实植被）',
      short: '全校鸟瞰',
      desc: '博士帽主楼楼顶「華僑大學」暖红发光大字、南/西门与图书馆校名夜景照明、黄金时刻低角度暖阳、全校 69 栋万家暖光灯窗、5173 株写实植被与白鹭湖实时倒影',
      target: [80, 10, 40],
      walkPos: [248, 0, 560],
      walkYaw: 0.4,
      dronePos: [445, 315, 765],
      v4AssetId: 'south_gate',
      zoneTag: 'V10.1 总览',
    },
    {
      ...(byId.get('south_gate') || {
        id: 'south_gate',
        name: '南门 · 正大门（廖承志真迹）',
        short: '南门 · 正大门',
        desc: '集美大道668号三道石拱、双镜面水池与东西四坡门房 V4 精模',
        target: [248.1, 14.0, 510.9],
        walkPos: [262.0, 0, 558.0],
        walkYaw: 0.3,
        dronePos: [216.0, 28.0, 608.0],
      }),
      name: '南门 · 正大门（廖承志真迹 V4）',
      v4AssetId: 'south_gate',
      zoneTag: 'V4 门户',
    },
    {
      id: 'south_gate_calib',
      name: '南门 · 行人实景校准机位（拱门框主楼）',
      short: '南门校准机位',
      desc: '独立行人实景对照视角（固定相机 [257.77, 1.77, 540.72] / vFOV 67.76°）',
      target: [246.71, 3.867, 502.275],
      walkPos: [257.768, 1.772, 540.716],
      walkYaw: 0.28,
      dronePos: [257.768, 1.772, 540.716],
      v4AssetId: 'south_gate',
      zoneTag: '实拍机位',
    },
    {
      ...(byId.get('admin_tower') || {
        id: 'admin_tower',
        name: '行政研发大楼（博士帽主楼 V4）',
        short: '博士帽主楼',
        desc: '26 层博士帽塔冠、南北双面真迹题字与 B 区弯月裙楼 V4 精模',
        target: [200.8, 38.0, 289.2],
        walkPos: [224.0, 0, 360.0],
        walkYaw: 0.3,
        dronePos: [324.0, 74.0, 442.0],
      }),
      name: '行政研发大楼（博士帽主楼 V4）',
      v4AssetId: 'admin_tower',
      zoneTag: 'V4 中轴',
    },
    {
      ...(byId.get('library') || {
        id: 'library',
        name: '郑年锦图书馆（V4 精模）',
        short: '郑年锦图书馆',
        desc: '四端方盒、钴蓝玻璃幕墙、红檐悬挑、广场桥与绿篱庭院 V4 精模',
        target: [183.63, 9.6, -1.85],
        walkPos: [138.25, 1.75, 47.72],
        walkYaw: -0.7,
        dronePos: [120.1, 23.8, 53.8],
      }),
      name: '郑年锦图书馆（V4 精模）',
      v4AssetId: 'library',
      zoneTag: 'V4 中轴',
    },
    {
      ...(byId.get('west_gate') || {
        id: 'west_gate',
        name: '华侨大学西门（廖承志真迹 V4）',
        short: '华大西门',
        desc: '兑山西路主入口：中央碑石真迹、左右石构双塔与门禁伸缩门 V4',
        target: [-200.0, 5.5, -228.0],
        walkPos: [-226.0, 0, -254.0],
        walkYaw: -2.35,
        dronePos: [-252.0, 18.0, -280.0],
      }),
      name: '华侨大学西门（廖承志真迹 V4）',
      v4AssetId: 'west_gate',
      zoneTag: 'V6.5 精修',
    },
    {
      id: 'west_gate_motto',
      name: '西门 · 校训影壁（会通中外 并育德才）',
      short: '西门校训影壁',
      desc: '西门校内侧深褐花岗岩 5 拼板校训影壁，实拍矢量化「会通中外 并育德才（李豆林题）」立体金字与阴刻红印',
      target: [-199.5, 1.45, -227.5],
      walkPos: [-189.0, 0, -217.0],
      walkYaw: 0.78,
      dronePos: [-187.5, 3.8, -215.5],
      v4AssetId: 'west_gate',
      zoneTag: 'V6.5 新增',
    },
    {
      ...(byId.get('corridor_aerial') || {
        id: 'corridor_aerial',
        name: '683m 亚洲最长教学长廊（V4 精模）',
        short: '683m红塔长廊',
        desc: '8 对深红主塔、滨湖石拱廊与 683m 贯穿式步行长廊 V4 精模',
        target: [-60.0, 16.0, 145.0],
        walkPos: [-120.0, 0, 165.0],
        walkYaw: -1.0,
        dronePos: [-245.0, 58.0, 18.0],
      }),
      name: '683m 亚洲最长教学长廊（V4 精模）',
      v4AssetId: 'corridor',
      zoneTag: 'V4 中轴',
    },
    {
      ...(byId.get('corridor_walk') || {
        id: 'corridor_walk',
        name: '走进 683m 长廊内部（二层步道）',
        short: '走进683m长廊',
        desc: '落位长廊二层开放红砖步行廊道，第一人称穿行 C–G 教学组团',
        target: [200.8, 26.0, 289.2],
        walkPos: [-145.0, 5.38, 84.0],
        walkYaw: -1.0,
        dronePos: [-145.0, 36.0, 84.0],
      }),
      v4AssetId: 'corridor',
      zoneTag: '漫步体验',
    },
    {
      ...(byId.get('conference') || {
        id: 'conference',
        name: '王源兴国际会议中心（V4 精模）',
        short: '王源兴会议中心',
        desc: '扇形主立面、8K 真迹卧碑、椭圆形报告厅鼓体与红蓝双室外楼梯 V4',
        target: [-306.9, 10.0, -23.6],
        walkPos: [-362.0, 0, 20.0],
        walkYaw: -1.1,
        dronePos: [-395.0, 44.0, 72.0],
      }),
      name: '王源兴国际会议中心（V4 精模）',
      v4AssetId: 'wangyuanxing',
      zoneTag: 'V6.0 精修',
    },
    {
      id: 'lin_plaza',
      name: '林广场学术交流中心 · 南池水榭（V4）',
      short: '林广场',
      desc: '分段环形屋盖、前广场双排方形黄杨花坛、玻璃雨棚、玻璃电梯塔、曲桥廊架与南池水榭 3 栋 V4 组团',
      target: [-210.4, 9.0, -150.0],
      walkPos: [-176.0, 0, -118.0],
      walkYaw: 0.65,
      dronePos: [-145.0, 36.0, -78.0],
      v4AssetId: 'lin_plaza',
      zoneTag: 'V6.0 精修',
    },
    {
      id: 'phoenix_east_pool',
      name: '凤凰东侧泳池球场（50m 泳池 / 6 球场 / 足球场）',
      short: '凤凰东侧泳池球场',
      desc: '凤凰苑东侧 50m 10 泳道露天标准游泳池与更衣淋浴房、6 片天蓝翠绿篮球场（12 副篮架）与东侧 7 人制双色人工草坪足球场',
      target: [558.0, 2.0, -46.0],
      walkPos: [534.0, 0, -42.0],
      walkYaw: -0.6,
      dronePos: [638.0, 62.0, 56.0],
      v4AssetId: 'campus_grounds',
      zoneTag: 'V6.0 新增',
    },
    {
      id: 'sports_courts',
      name: '红蓝网球 / 篮球场（14 片 V4）',
      short: '14片红蓝球场',
      desc: '内河岸边 14 片红蓝绿网球/篮球/排球场、围网篮架、22 座高杆灯与健身广场 V4',
      target: [68.0, 2.0, 56.0],
      walkPos: [32.0, 0, 82.0],
      walkYaw: -2.3,
      dronePos: [-12.0, 62.0, 134.0],
      v4AssetId: 'campus_grounds',
      zoneTag: 'V5.0 场地',
    },
    {
      id: 'roundabout_halls',
      name: '中心转盘 & 4 座红瓦合厅（V4）',
      short: '转盘与红瓦合厅',
      desc: '中心 8 垛绿篱圆形转盘、C–G 第 8 栋东北主力院楼（D西）与 4 座弧顶红瓦阶梯合厅',
      target: [-62.0, 8.0, 58.0],
      walkPos: [-32.0, 0, 10.0],
      walkYaw: 0.5,
      dronePos: [-14.0, 74.0, -34.0],
      v4AssetId: 'teaching_cg',
      zoneTag: 'V5.0 新增',
    },
    {
      id: 'teaching_cg',
      name: 'C–G 区 31 栋教学楼与 4 座红瓦合厅（V4）',
      short: 'C–G 教学楼群',
      desc: '补齐第 8 栋院楼（D西）与 4 座弧顶玻璃砖红瓦阶梯合厅（蓝字 C/D/E/F）完整组团',
      target: [-95.0, 14.0, 115.0],
      walkPos: [-45.0, 0, 148.0],
      walkYaw: 0.5,
      dronePos: [-198.0, 78.0, 238.0],
      v4AssetId: 'teaching_cg',
      zoneTag: 'V4 教学',
    },
    {
      ...(byId.get('phoenix_zone') || {
        id: 'phoenix_zone',
        name: '凤凰苑 1#–5# 公寓与凤凰餐厅（V4）',
        short: '凤凰苑与餐厅',
        desc: '凤凰苑 1#–5# 宿舍公寓与凤凰餐厅 6 栋完整 V4 精模组团',
        target: [458.0, 12.0, -58.0],
        walkPos: [425.0, 0, -18.0],
        walkYaw: -0.6,
        dronePos: [360.0, 52.0, 52.0],
      }),
      name: '凤凰苑 1#–5# 与凤凰餐厅（V4）',
      desc: '凤凰苑 1#–5# 公寓（含 1# 底层学生事务办事大厅 4 级长台阶与 3D 红色立体字）与凤凰餐厅 6 栋 V4 精模组团',
      walkPos: [438.0, 0, -14.0],
      walkYaw: -0.34,
      dronePos: [365.0, 48.0, 48.0],
      target: [455.0, 12.0, -62.0],
      v4AssetId: 'phoenix_dorms',
      zoneTag: 'V6.5 精修',
    },
    {
      ...(byId.get('stadium') || {
        id: 'stadium',
        name: '田径场看台与羽网球馆（V4）',
        short: '田径场 / 羽网馆',
        desc: '东北田径场蓝白拉膜桁架看台、跑道草坪与羽网多功能球馆 V4',
        target: [345.0, 10.0, -445.0],
        walkPos: [418.0, 0, -405.0],
        walkYaw: 0.9,
        dronePos: [478.0, 58.0, -336.0],
      }),
      name: '田径场看台与羽网球馆（V4）',
      v4AssetId: 'sports_music',
      zoneTag: 'V6.0 精修',
    },
    {
      id: 'music_academy',
      name: '李碧葱音乐舞蹈学院与音乐厅（V4）',
      short: '李碧葱音舞学院',
      desc: '白键飘带钢琴立面、北向背立面与西北红瓦尾翼、屋顶三角天窗与圆形音乐厅 2 栋 V4 精模',
      target: [362.0, 11.0, 154.0],
      walkPos: [315.0, 0, 198.0],
      walkYaw: -0.8,
      dronePos: [286.0, 36.0, 224.0],
      v4AssetId: 'sports_music',
      zoneTag: 'V6.0 精修',
    },
    {
      ...(byId.get('zijing_zone') || {
        id: 'zijing_zone',
        name: '北区刺桐/紫荆/莲梅苑与紫荆双餐厅（V4）',
        short: '北区宿舍与餐厅',
        desc: '刺桐 1#–4#、紫荆 1#–3#、莲苑 B/C、梅苑与紫荆一/二餐厅 12 栋 V4',
        target: [215.0, 15.0, -315.0],
        walkPos: [168.0, 0, -315.0],
        walkYaw: -0.4,
        dronePos: [92.0, 74.0, -172.0],
      }),
      name: '北区刺桐/紫荆/莲梅苑与紫荆双餐厅（V4）',
      desc: '刺桐 1#–4#（含刺桐苑阴刻立石碑、4 联分类亭与毓秀侨苑红字文化墙）、紫荆/莲梅苑与紫荆双餐厅 12 栋 V4',
      walkPos: [195.0, 0, -268.0],
      walkYaw: -0.4,
      dronePos: [92.0, 74.0, -172.0],
      target: [215.0, 15.0, -315.0],
      v4AssetId: 'north_dorms',
      zoneTag: 'V6.5 精修',
    },
    {
      id: 'mechatronics_se_stairs',
      name: '机电大楼东南门 · 计算机学院 15 级大台阶',
      short: '机电东南门大台阶',
      desc: '博闻路侧机电信息实验大楼东南主入口：计算机学院 15 级花岗岩玻璃扶手大台阶、深灰人字砖前广场与左侧地下车库坡道口（1:1 对照 2026-12-26 航拍 0029_D）',
      target: [105.26, 3.6, -125.55],
      walkPos: [115.65, 0.0, -114.05],
      walkYaw: 0.735,
      dronePos: [127.72, 36.0, -89.24],
      v4AssetId: 'academic_labs',
      zoneTag: 'V9.5 精校',
    },
    {
      id: 'commute_me_phoenix5',
      name: '机电→凤凰5# 坡道全景（真实 3D 上下坡通勤路网）',
      short: '机电→凤凰5#坡道',
      desc: '从机电大楼东南门 (+0.24m) 经博闻路/紫荆路北支渠人行小桥、刺桐苑、荆桐路上坡直抵凤凰苑 5 号楼 (+5.39m)，一键检阅全段 3D 上下坡通勤路网',
      target: [320.0, 6.0, -162.0],
      walkPos: [120.0, 0.0, -110.0],
      walkYaw: -0.95,
      dronePos: [82.0, 56.0, -52.0],
      v4AssetId: 'phoenix_dorms',
      zoneTag: 'V9.5 通勤',
    },
    {
      id: 'academic_labs',
      name: '机电信息实验大楼、泛华科技大楼与科研实验楼群（V9.5 精修）',
      short: '泛华与实验楼群',
      desc: '机电东南 15 级花岗岩玻璃扶手大台阶与车库坡道、机电西南四柱百叶大台阶、泛华中庭 20 级双跑室外大楼梯、西南 30m 大门洞及综合/李朝耀/建筑/土木/抗火楼群',
      target: [-68.0, 8.0, -278.0],
      walkPos: [-22.0, 0, -242.0],
      walkYaw: 0.7,
      dronePos: [-18.0, 44.0, -252.0],
      v4AssetId: 'academic_labs',
      zoneTag: 'V9.5 精修',
    },
    {
      ...(byId.get('bailu_lake') || {
        id: 'bailu_lake',
        name: '白鹭湖（鹭池）· 生态绿岛与亲水栈道',
        short: '白鹭湖 / 生态绿岛',
        desc: '白鹭湖 4 处 2026 实景自然生态绿岛（零假白石圈）与滨水木栈道',
        target: [-260.0, 4.0, 145.0],
        walkPos: [-225.0, 0, 130.0],
        walkYaw: -1.1,
        dronePos: [-195.0, 58.0, 285.0],
      }),
      name: '白鹭湖（鹭池）· 自然生态绿岛与亲水栈道',
      short: '白鹭湖 / 生态绿岛',
      desc: '对照 2026-12-26 8K 实拍重建白鹭湖 4 处自然有机生态绿岛与滨水木栈道',
      target: [-260.0, 4.0, 145.0],
      dronePos: [-195.0, 58.0, 285.0],
      v4AssetId: 'city_context',
      zoneTag: 'V9.0 重建',
    },
    {
      id: 'mechatronics_stairs',
      name: '机电大楼大台阶（四柱格栅与三段式大台阶）',
      short: '机电大楼大台阶',
      desc: '正对公共基础与机电信息实验大楼西南四柱百叶格栅雨棚与三段式花岗岩大台阶（对照 V26 实景机位）',
      target: [-19.7, 5.5, -144.5],
      walkPos: [-34.5, 0.0, -130.5],
      walkYaw: -0.81,
      dronePos: [-46.5, 14.5, -119.0],
      v4AssetId: 'academic_labs',
      zoneTag: 'V8.0 新增',
    },
    {
      id: 'phoenix_east_stairs',
      name: '凤凰苑东门大坡梯（双绿坡大台阶与白色塔楼）',
      short: '凤凰苑东门大坡梯',
      desc: '正对凤凰学生餐厅南端双绿坡大台阶、白色塔楼与凤凰苑东门主通道（对照 V35 实景机位）',
      target: [418.0, 6.5, 42.0],
      walkPos: [446.5, 0.0, 67.5],
      walkYaw: 0.84,
      dronePos: [476.0, 24.0, 92.0],
      v4AssetId: 'phoenix_dorms',
      zoneTag: 'V8.0 新增',
    },
    {
      id: 'east_gate',
      name: '东门（凤凰苑 / 小吃街口）',
      short: '东门（凤凰苑）',
      desc: '2026-12-26 实拍活跃东门 (518.0, 61.5)，位于凤凰苑 1# 与 8 片灯光篮球场之间，直通东侧小吃街',
      target: [518.0, 4.0, 61.5],
      walkPos: [492.0, 0.0, 64.5],
      walkYaw: -1.45,
      dronePos: [565.0, 34.0, 96.0],
      v4AssetId: 'city_context',
      zoneTag: 'V9.0 实景',
    },
  ];

  // Keep alias support for legacy ids like `fanhua` and `phoenix_5` in __HQU__.teleport()
  data.landmarks = ordered;
}

async function bootstrap() {
  const urlParams = new URLSearchParams(window.location.search);
  const noCacheMode = urlParams.get('nocache') === '1';
  const BASE = import.meta.env.BASE_URL;
  if ('serviceWorker' in navigator && !noCacheMode) {
    window.addEventListener('load', () => {
      navigator.serviceWorker.register(`${BASE}sw.js`, { scope: BASE }).catch((err) => {
        console.warn('[HQU] Service Worker registration skipped:', err);
      });
    });
  }
  const route = resolveCampusRoute(urlParams);
  const { isWhitebox, isFullV4, isClay, heroOnly, southGateVariant, library } = route;

  setLoading(
    12,
    isFullV4
      ? '正在加载华侨大学厦门校区 V12.6 纯校内地形、主楼发光大字与圆弧路网...'
      : '正在加载华侨大学厦门校区地理、跨河桥与校园数据...',
  );
  const data = await fetchCampusJsonWithRetry(`${BASE}data/campus.json?v=10.0`, 3);
  enrichFullCampusLandmarks(data, library.v4);
  configureTerrain(isFullV4 && !heroOnly && !isWhitebox, data.bridges || []);

  // Update version badge & clay toggle label immediately
  const versionBadge = document.getElementById('version-badge');
  const clayBtn = document.getElementById('btn-clay-toggle');
  const treesBtn = document.getElementById('btn-trees');
  if (versionBadge) {
    if (route.mode === 'v4_clay') {
      versionBadge.textContent = 'V12.6 开源版 · 白模';
      versionBadge.classList.add('clay');
    } else if (route.mode === 'legacy') {
      versionBadge.textContent = isWhitebox ? 'Gate 2 白盒' : '旧版对照';
      versionBadge.classList.add('legacy');
    } else {
      versionBadge.textContent = 'V12.6 开源版';
    }
  }
  if (treesBtn && (isClay || isWhitebox || heroOnly)) {
    treesBtn.classList.add('hidden');
  }
  if (clayBtn) {
    clayBtn.textContent = isClay ? '实景' : '白模';
    clayBtn.classList.toggle('active', isClay);
    clayBtn.title = isClay ? '切换回全校 V4 实景材质' : '切换为全校 V4 纯白白模';
  }

  setLoading(24, '正在初始化 PBR 物理引擎、PMREM 天空反射与光影系统...');
  const canvas = document.getElementById('scene-canvas') as HTMLCanvasElement;
  const isMobile = Boolean(window.matchMedia && window.matchMedia('(pointer: coarse)').matches);
  const renderer = createSafeRenderer(canvas, isMobile);
  const isWebGL2 = renderer.capabilities.isWebGL2;
  const initW = Math.max(1, canvas.clientWidth || window.innerWidth);
  const initH = Math.max(1, canvas.clientHeight || window.innerHeight);
  renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, isMobile ? 1.5 : 2));
  renderer.setSize(initW, initH, false);
  renderer.shadowMap.enabled = true;
  // Share one sun atlas across main, reflection and normal/depth passes.
  renderer.shadowMap.autoUpdate = false;
  renderer.shadowMap.type = THREE.PCFSoftShadowMap;
  renderer.toneMapping = THREE.ACESFilmicToneMapping;
  renderer.toneMappingExposure = 1.02;
  renderer.outputColorSpace = THREE.SRGBColorSpace;

  const scene = new THREE.Scene();
  // Start with a healthy near/far ratio (further refined dynamically by camera altitude in animate() for 10x-35x depth precision!)
  const camera = new THREE.PerspectiveCamera(52, initW / initH, 0.65, 3200);

  // Cinema post-processing stack with safe fallback to direct renderer on restricted mobile GPUs
  let composer: EffectComposer | null = null;
  let gtaoPass: GTAOPass | null = null;
  let bloomPass: UnrealBloomPass | null = null;
  try {
    composer = new EffectComposer(renderer);
    composer.addPass(new RenderPass(scene, camera));

    const drawSize = new THREE.Vector2();
    renderer.getDrawingBufferSize(drawSize);

    if (!isMobile && isWebGL2) {
      gtaoPass = new GTAOPass(scene, camera, drawSize.x, drawSize.y);
      gtaoPass.output = GTAOPass.OUTPUT.Default;
      gtaoPass.updateGtaoMaterial({
        radius: 1.4,
        distanceExponent: 1.8,
        thickness: 1.1,
        scale: 1.1,
        samples: 12,
        distanceFallOff: 1.0,
      });
      gtaoPass.updatePdMaterial({
        lumaPhi: 10,
        depthPhi: 2,
        normalPhi: 3,
        radius: 5,
        rings: 2,
        samples: 8,
      });
      gtaoPass.blendIntensity = 0.48;
      // Exclude alpha-cutout foliage cards & transparent water from GTAOPass normal override
      // so tree canopies never flicker as solid rectangular AO blocks during camera movement!
      const origOverrideVis = gtaoPass.overrideVisibility.bind(gtaoPass);
      gtaoPass.overrideVisibility = () => {
        origOverrideVis();
        scene.traverse((obj) => {
          if (obj.userData?.skipGtao) {
            obj.visible = false;
          }
        });
      };
      composer.addPass(gtaoPass);
    }

    bloomPass = new UnrealBloomPass(
      new THREE.Vector2(drawSize.x, drawSize.y),
      0.16,
      0.52,
      0.86,
    );
    composer.addPass(bloomPass);
    composer.addPass(new OutputPass());
  } catch (err) {
    console.warn('[HQU] Post-processing init failed, falling back to direct WebGL render:', err);
    composer = null;
    gtaoPass = null;
    bloomPass = null;
  }

  let lastW = 0;
  let lastH = 0;
  let lastDpr = 0;
  const syncViewport = () => {
    const w = Math.max(1, canvas.clientWidth || window.innerWidth);
    const h = Math.max(1, canvas.clientHeight || window.innerHeight);
    const dpr = Math.min(window.devicePixelRatio || 1, isMobile ? 1.5 : 2);
    if (w === lastW && h === lastH && dpr === lastDpr) return;
    lastW = w;
    lastH = h;
    lastDpr = dpr;
    camera.aspect = w / h;
    camera.updateProjectionMatrix();
    renderer.setPixelRatio(dpr);
    renderer.setSize(w, h, false);
    if (composer) {
      composer.setPixelRatio(dpr);
      composer.setSize(w, h);
      gtaoPass?.setSize(Math.ceil(w*dpr*.66),Math.ceil(h*dpr*.66));
    }
  };
  syncViewport();
  window.addEventListener('resize', syncViewport);
  if (typeof ResizeObserver !== 'undefined') {
    new ResizeObserver(syncViewport).observe(canvas);
  }

  const isV4 = southGateVariant === 'v4' || southGateVariant === 'v4_clay';
  const reviewDay = isFullV4 || isV4 || library.v4 || (heroOnly && library.selected);
  if (composer && reviewDay && !isMobile && isWebGL2) {
    const msaa = Math.min(4, renderer.capabilities.maxSamples || 0);
    if (msaa >= 2) {
      composer.readBuffer.samples = msaa;
      composer.writeBuffer.samples = msaa;
    }
    if (gtaoPass) {
      gtaoPass.updateGtaoMaterial({ radius: 1.05, thickness: 0.62, scale: 1.32, samples: 12 });
      gtaoPass.blendIntensity = 0.58;
    }
  }

  const materials = createCampusMaterials(renderer.capabilities.getMaxAnisotropy());
  const { material: rawWaterMat, uniforms: waterUniforms } = createWaterMaterial();
  const flattenTerrain = isWhitebox || isClay;
  const waterMat: THREE.Material = flattenTerrain
    ? new THREE.MeshStandardMaterial({
        color: isClay ? '#b8c6d1' : '#9cc7df',
        roughness: isClay ? 0.52 : 0.92,
        metalness: 0.0,
      })
    : rawWaterMat;

  if (flattenTerrain) {
    const flattenMat = (m: THREE.MeshStandardMaterial, hex: string) => {
      m.map = null;
      m.bumpMap = null;
      m.normalMap = null;
      m.onBeforeCompile = THREE.Material.prototype.onBeforeCompile;
      m.customProgramCacheKey = THREE.Material.prototype.customProgramCacheKey;
      m.roughnessMap = null;
      m.color.set(hex);
      m.roughness = 0.94;
      m.metalness = 0.0;
      m.needsUpdate = true;
    };
    flattenMat(materials.campusGround, isClay ? '#dde1e6' : '#eaece8');
    flattenMat(materials.campusLawn, isClay ? '#cfd5dc' : '#d4e3cf');
    flattenMat(materials.asphaltCampus, isClay ? '#bfc6ce' : '#c2c7ce');
    flattenMat(materials.asphaltCampusBranch, isClay ? '#c6ccd4' : '#cbd0d6');
    flattenMat(materials.asphaltJimei, isClay ? '#b4bcc4' : '#b6bcc4');
    flattenMat(materials.asphaltMunicipal, isClay ? '#bac2ca' : '#bcc2ca');
    flattenMat(materials.asphaltJunction, isClay ? '#bfc6ce' : '#c2c7ce');
    flattenMat(materials.sidewalkGranite, '#d8dde2');
    flattenMat(materials.sidewalkRedBrickTrim, '#cfd4da');
    flattenMat(materials.bridgeGraniteRail, '#dde1e6');
    flattenMat(materials.whiteGranite, '#e2e5ea');
    flattenMat(materials.walkwayPaver, '#d2d7dd');
    flattenMat(materials.plazaGranite, '#dcdfe4');
    flattenMat(materials.curbStone3D, '#d6dbe0');
    flattenMat(materials.embankmentWall, '#c7cdd4');
    flattenMat(materials.embankmentCoping, '#e0e4e8');
    flattenMat(materials.roadMarking, '#e8ecf0');
    flattenMat(materials.runningTrack, isClay ? '#ccd1d6' : '#e0aba1');
    flattenMat(materials.soccerTurf, isClay ? '#cfd5db' : '#bdd6b3');
    flattenMat(materials.basketballCourt, isClay ? '#c9cfd6' : '#d7b8a8');
    flattenMat(materials.tennisCourt, isClay ? '#c4cbd2' : '#adc9c0');
    flattenMat(materials.curbStone, '#cbd0d6');
  }

  const sky = new SkySystem(scene, renderer, materials, waterUniforms);
  if (reviewDay && !isWhitebox) {
    sky.useV4Daylight(isClay || (heroOnly && (library.selected ? library.variant : southGateVariant) === 'v4_clay'));
    if (isClay && bloomPass) bloomPass.enabled = false;
    if (heroOnly) {
      const ground = new THREE.Mesh(
        new THREE.PlaneGeometry(2100, 2100),
        new THREE.MeshStandardMaterial({ color: '#d9d9d9', roughness: 0.95 }),
      );
      ground.rotation.x = -Math.PI / 2;
      ground.position.y = -0.055;
      ground.receiveShadow = true;
      scene.add(ground);
    }
  }

  setLoading(36, isWhitebox ? '正在构建 Gate 2 纯白模地形、水系与路网...' : '正在构建白鹭湖、绿树半岛、内河水系与校内路网...');
  const built = heroOnly
    ? {
        colliders: [],
        buildingPolys: [],
        waterPolys: [],
        fountainJets: [],
        southGateReflectors: [],
        jimeiPathA: [],
        jimeiPathB: [],
        nightAccentPositions: [],
      }
    : buildCampusTerrainAndWater(scene, data, materials, waterMat);

  if (isWhitebox || isClay) {
    for (const r of built.southGateReflectors) r.visible = false;
    for (const f of built.fountainJets) f.visible = false;
  } else {
    sky.addNightAccentLights(built.nightAccentPositions);
  }

  const hideUi = urlParams.get('hideUi') === '1';
  const streamPill = document.getElementById('stream-pill');
  const streamText = document.getElementById('stream-text');
  const streamFill = document.getElementById('stream-meter-fill');
  const streamRetryBtn = document.getElementById('stream-retry');
  let streamFadeTimer: number | null = null;

  const updateStreamPill = (info: StreamProgressInfo) => {
    if (hideUi || !streamPill || !streamText || !streamFill) return;
    if (streamFadeTimer !== null) {
      window.clearTimeout(streamFadeTimer);
      streamFadeTimer = null;
    }
    const subFrac = !info.done && info.activePct !== null ? Math.min(0.95, info.activePct / 100) : 0;
    const pct = info.totalAll > 0 ? Math.round(((info.loadedAll + subFrac) / info.totalAll) * 100) : 100;
    streamFill.style.width = `${Math.max(10, Math.min(100, pct))}%`;
    streamPill.classList.remove('hidden', 'fade-out');

    if (info.done && info.failedCount > 0) {
      streamPill.classList.remove('done');
      streamPill.classList.add('has-error');
      streamRetryBtn?.classList.remove('hidden');
      streamText.textContent = `已加载 ${info.loadedV4}/${info.totalV4}，${info.failedCount} 个片区超时`;
      return;
    }

    streamPill.classList.remove('has-error');
    streamRetryBtn?.classList.add('hidden');

    if (info.done) {
      streamPill.classList.add('done');
      streamText.textContent = 'V10.1 全校电影精模就绪';
      streamFadeTimer = window.setTimeout(() => {
        streamPill.classList.add('fade-out');
        window.setTimeout(() => streamPill.classList.add('hidden'), 480);
      }, 2600);
    } else {
      streamPill.classList.remove('done');
      const pctSuffix = info.activePct !== null && info.activePct > 0 ? ` ${info.activePct}%` : '';
      if (info.priorityLabel) {
        streamText.textContent = `全校极速就绪 · 优先升级 ${info.priorityLabel}${pctSuffix} (${info.loadedV4}/${info.totalV4})`;
      } else if (info.activeLabel) {
        streamText.textContent = `全校极速就绪 · 1:1 精模升级 ${info.loadedV4}/${info.totalV4} · ${info.activeLabel}${pctSuffix}`;
      } else {
        streamText.textContent = `全校极速就绪 · 1:1 精模升级 ${info.loadedV4}/${info.totalV4}`;
      }
    }
  };

  let bgToast: HTMLDivElement | null = null;
  const setBgStatus = (label: string | null) => {
    if (hideUi || isFullV4) return;
    if (!label) {
      if (bgToast) {
        bgToast.remove();
        bgToast = null;
      }
      return;
    }
    if (!bgToast) {
      bgToast = document.createElement('div');
      bgToast.style.cssText =
        'position:fixed;right:14px;bottom:84px;z-index:45;padding:6px 12px;border-radius:999px;background:rgba(12,18,26,0.78);color:#d7e7f4;border:1px solid rgba(164,198,224,0.25);font:12px/1.4 -apple-system,BlinkMacSystemFont,"PingFang SC","Microsoft YaHei",sans-serif;pointer-events:none;backdrop-filter:blur(8px);';
      document.body.appendChild(bgToast);
    }
    bgToast.textContent = label;
  };

  // Resolve optional ?landmark=<id> deep-link
  const landmarkParam = urlParams.get('landmark')?.trim() || '';
  const landmarkAliasMap: Record<string, string> = {
    fanhua: 'academic_labs',
    phoenix_5: 'phoenix_zone',
    wangyuanxing: 'conference',
    corridor: 'corridor_aerial',
    north_dorms: 'zijing_zone',
    sports_music: 'stadium',
    campus_grounds: 'sports_courts',
    courts: 'sports_courts',
    roundabout: 'roundabout_halls',
    pool: 'phoenix_east_pool',
    phoenix_pool: 'phoenix_east_pool',
    east_courts: 'phoenix_east_pool',
    motto: 'west_gate_motto',
    fanhua_east_stairs: 'mechatronics_se_stairs',
    fanhua_stairs: 'mechatronics_se_stairs',
    me_se_stairs: 'mechatronics_se_stairs',
    commute: 'commute_me_phoenix5',
    me_to_phoenix5: 'commute_me_phoenix5',
    mechatronics: 'mechatronics_stairs',
    jidian: 'mechatronics_stairs',
    phoenix_stairs: 'phoenix_east_stairs',
    phoenix_east_gate: 'east_gate',
    east_gate_phoenix: 'east_gate',
    citong_yuxiu: 'zijing_zone',
    dorm1_hall: 'phoenix_zone',
  };
  const resolvedLandmarkId = landmarkAliasMap[landmarkParam] || landmarkParam;
  const initialLandmark =
    (resolvedLandmarkId ? data.landmarks.find((l) => l.id === resolvedLandmarkId) : undefined) ||
    (library.selected ? data.landmarks.find((l) => l.id === 'library') : undefined) ||
    data.landmarks.find((l) => l.id === 'south_gate') ||
    data.landmarks[0];

  // Live camera frustum & look-ahead hint so background streaming ALWAYS prioritizes
  // whichever unloaded district the user flies toward or is currently looking at!
  const priorityFrustum = new THREE.Frustum();
  const priorityProjMat = new THREE.Matrix4();
  const priorityCamDir = new THREE.Vector3();
  const getCameraPriorityHint = (): CameraPriorityHint => {
    camera.updateMatrixWorld();
    priorityProjMat.multiplyMatrices(camera.projectionMatrix, camera.matrixWorldInverse);
    priorityFrustum.setFromProjectionMatrix(priorityProjMat);
    camera.getWorldDirection(priorityCamDir);
    const lookDist = Math.min(340, Math.max(110, camera.position.y * 2.2));
    return {
      pos: [camera.position.x, camera.position.y, camera.position.z],
      lookPoint: [
        camera.position.x + priorityCamDir.x * lookDist,
        camera.position.y + priorityCamDir.y * lookDist,
        camera.position.z + priorityCamDir.z * lookDist,
      ],
      frustum: priorityFrustum,
    };
  };

  // Load Stage 0 core heroes + foliage first (~1.28 MB) and launch camera-prioritized non-blocking streaming!
  const blenderAssets = await loadBlenderCampusAssets(
    scene,
    materials,
    renderer.capabilities.getMaxAnisotropy(),
    (pct, label) => setLoading(pct, label),
    data.buildings,
    setBgStatus,
    updateStreamPill,
    initialLandmark?.v4AssetId,
    getCameraPriorityHint,
  );
  streamRetryBtn?.addEventListener('click', () => {
    void blenderAssets.retryFailedAssets();
  });

  const stage0WallMs = Math.round(performance.now());
  let allReadyWallMs: number | null = null;
  blenderAssets.deferredReady?.then(() => {
    allReadyWallMs = Math.round(performance.now());
  });

  setLoading(
    92,
    isWhitebox || isClay
      ? 'V10.1 电影实景白模全校极速就绪...'
      : SHOW_CAMPUS_TREES
        ? '正在种植 5173 株华大特色林木、点亮主楼大字与 340 盏路灯...'
        : 'V10.1 纯基建模式就绪（真实东坡地形 + 拱桥 + 圆弧路口 + 白鹭湖倒影）...',
  );
  const living = isWhitebox || heroOnly || isClay ? null : new LivingWorld(scene, data, materials, built, blenderAssets);

  if (library.v4 && living) {
    // Remove legacy rooftop planters at 12.85 m that float over Library V4 entrance
    const transform = new THREE.Matrix4();
    const position = new THREE.Vector3();
    scene.traverse((obj) => {
      if (!(obj instanceof THREE.InstancedMesh)) return;
      let active = 0;
      for (let i = 0; i < obj.count; ++i) {
        obj.getMatrixAt(i, transform);
        position.setFromMatrixPosition(transform);
        const x = position.x - 96.42, z = position.z + 54.29;
        const u = 0.67506 * x + 0.73777 * z, v = 0.73777 * x - 0.67506 * z;
        if ((Math.abs(position.y - 12.85) < 0.01 && u > 0 && u < 155 && v > -15 && v < 80) ||
            (u > 89 && u < 121 && v > -38 && v < 46)) continue;
        if (i !== active) obj.setMatrixAt(active, transform);
        ++active;
      }
      if (active !== obj.count) {
        obj.count = active;
        obj.instanceMatrix.needsUpdate = true;
      }
    });
  }

  const CALIB_PRESET_B = {
    pos: new THREE.Vector3(257.768, 1.772, 540.716),
    target: new THREE.Vector3(246.71, 3.867, 502.275),
    fov: 67.762,
  };

  let calibCameraLock: { pos: THREE.Vector3; target: THREE.Vector3; fov: number } | null = null;
  let fpsAvg = 60;
  let activeLandmarkId = initialLandmark?.id || 'south_gate';

  const unlockCalibCamera = () => {
    if (calibCameraLock) {
      calibCameraLock = null;
      if (camera.view?.enabled) camera.clearViewOffset();
      if (Math.abs(camera.fov - 52) > 0.01) {
        camera.fov = 52;
        camera.updateProjectionMatrix();
      }
    }
  };

  const applyCalibCamera = (pos: [number, number, number], target: [number, number, number], fov: number, shiftY = 0) => {
    calibCameraLock = {
      pos: new THREE.Vector3(pos[0], pos[1], pos[2]),
      target: new THREE.Vector3(target[0], target[1], target[2]),
      fov,
    };
    camera.fov = fov;
    if (shiftY) camera.setViewOffset(camera.aspect, 1, 0, -shiftY, camera.aspect, 1);
    else if (camera.view?.enabled) camera.clearViewOffset();
    camera.position.copy(calibCameraLock.pos);
    camera.lookAt(calibCameraLock.target);
    camera.updateProjectionMatrix();
    camera.updateMatrixWorld();
  };

  const player = new PlayerController(scene, camera, canvas, built.colliders);
  player.setMode('drone');
  player.teleportToLandmark(initialLandmark);

  const minimapCanvas = document.getElementById('minimap-canvas') as HTMLCanvasElement;
  const minimap = new CampusMinimap(minimapCanvas, data, (wx, wz) => {
    unlockCalibCamera();
    player.teleportToXZ(wx, wz);
  });

  // =========================================================================
  // Accidental Ctrl+W / Tab-Close Protection:
  //   1. Smart `beforeunload` confirmation guard armed after first user interaction (skipped in ?nocache=1)
  //   2. Fullscreen API + Chromium `navigator.keyboard.lock()` truly blocks Ctrl+W from closing the tab
  //   3. One-time subtle Ctrl toast guiding users to Q/C descend and F fullscreen lock
  // =========================================================================
  type KeyboardLockNavigator = Navigator & {
    keyboard?: {
      lock?: (keyCodes?: string[]) => Promise<void>;
      unlock?: () => void;
    };
  };
  let hasUserInteracted = false;
  let bypassUnloadGuard = false;
  let keyboardLocked = false;
  let ctrlToastShown = false;

  const markUserInteracted = () => {
    hasUserInteracted = true;
  };
  canvas.addEventListener('pointerdown', markUserInteracted, { passive: true });
  canvas.addEventListener('wheel', markUserInteracted, { passive: true });
  window.addEventListener('keydown', markUserInteracted, { passive: true });

  window.addEventListener('beforeunload', (e) => {
    if (hasUserInteracted && !bypassUnloadGuard && !noCacheMode) {
      e.preventDefault();
      e.returnValue = '';
    }
  });

  const syncFullscreenAndKeyboardLock = async () => {
    const fsActive = Boolean(document.fullscreenElement);
    hud.setFullscreenState(fsActive);
    const navKb = (navigator as KeyboardLockNavigator).keyboard;
    if (fsActive && navKb?.lock) {
      try {
        await navKb.lock(['KeyW', 'KeyA', 'KeyS', 'KeyD', 'ControlLeft', 'ControlRight']);
        keyboardLocked = true;
      } catch {
        keyboardLocked = false;
      }
    } else {
      if (keyboardLocked && navKb?.unlock) {
        try {
          navKb.unlock();
        } catch {
          // ignore
        }
      }
      keyboardLocked = false;
    }
  };

  const toggleFullscreenMode = async () => {
    try {
      if (!document.fullscreenElement) {
        const target = document.documentElement;
        if (target.requestFullscreen) {
          await target.requestFullscreen();
        }
      } else if (document.exitFullscreen) {
        await document.exitFullscreen();
      }
    } catch (err) {
      console.warn('[HQU] Fullscreen toggle skipped:', err);
    }
  };

  document.addEventListener('fullscreenchange', () => {
    void syncFullscreenAndKeyboardLock();
  });

  const hud = new CampusHud(data, {
    onSelectMode: (mode: ViewMode) => {
      unlockCalibCamera();
      player.setMode(mode);
    },
    onSelectTime: (time: TimeOfDay) => sky.setTimeOfDay(time),
    onTeleportLandmark: (lm) => {
      activeLandmarkId = lm.id;
      if (lm.v4AssetId) {
        blenderAssets.prioritizeAsset(lm.v4AssetId);
      }
      if (lm.id === 'south_gate_calib') {
        player.setMode('fpv');
        hud.setActiveMode('fpv');
        applyCalibCamera(
          [CALIB_PRESET_B.pos.x, CALIB_PRESET_B.pos.y, CALIB_PRESET_B.pos.z],
          [CALIB_PRESET_B.target.x, CALIB_PRESET_B.target.y, CALIB_PRESET_B.target.z],
          CALIB_PRESET_B.fov,
        );
      } else {
        unlockCalibCamera();
        player.flyToLandmark(lm);
        hud.setActiveMode(player.mode);
      }
    },
    onToggleTrees: () => {
      if (!living) return false;
      const next = living.setTreesVisible(!living.getTreesVisible());
      hud.showToast(next ? '已开启 V10.1 校园写实植被（5173 株 · 按 V 切换）' : '已隐藏校园植被（纯基建巡检模式 · 按 V 恢复）', 2800);
      return next;
    },
    onToggleClay: () => {
      bypassUnloadGuard = true;
      const nextParams = new URLSearchParams(window.location.search);
      nextParams.delete('southGate');
      nextParams.delete('adminTower');
      nextParams.delete('library');
      nextParams.set('campus', isClay ? 'v4' : 'v4_clay');
      if (activeLandmarkId && activeLandmarkId !== 'south_gate') {
        nextParams.set('landmark', activeLandmarkId);
      }
      window.location.search = nextParams.toString();
    },
    onToggleFullscreen: () => {
      void toggleFullscreenMode();
    },
    onBeforeInternalNavigate: () => {
      bypassUnloadGuard = true;
    },
  });
  hud.setActiveMode('drone');
  const defaultTime: TimeOfDay = isFullV4 && !isClay && !isWhitebox && !heroOnly ? 'golden' : 'day';
  hud.setActiveTime(defaultTime);
  hud.setTreesState(Boolean(living?.getTreesVisible()));

  // Capture Ctrl+W (effective immediately in Fullscreen + Keyboard.lock) & show gentle one-time Ctrl hint
  window.addEventListener(
    'keydown',
    (e) => {
      if ((e.ctrlKey || e.metaKey) && e.code === 'KeyW') {
        e.preventDefault();
        e.stopPropagation();
        if (!ctrlToastShown) {
          ctrlToastShown = true;
          hud.showToast('已拦截 Ctrl+W 防误关 · 下降请按 Q 或 C，按 F 全屏可彻底锁定快捷键');
        }
        return;
      }
      if ((e.code === 'ControlLeft' || e.code === 'ControlRight' || e.key === 'Control') && !e.repeat) {
        if (!ctrlToastShown) {
          ctrlToastShown = true;
          hud.showToast('提示：下降请按 Q 或 C（按 F 进入全屏可防误触 Ctrl+W 关闭网页）');
        }
      }
    },
    { capture: true },
  );

  const calibParam = urlParams.get('calibCam');
  if (calibParam) {
    const nums = calibParam.split(',').map(Number);
    if (nums.length >= 6 && nums.every((n) => Number.isFinite(n))) {
      applyCalibCamera(
        [nums[0], nums[1], nums[2]],
        [nums[3], nums[4], nums[5]],
        nums.length >= 7 && Number.isFinite(nums[6]) ? nums[6] : 52,
        nums[7] ?? 0,
      );
    }
  }
  const timeParam = urlParams.get('time') as TimeOfDay | null;
  const validTimes: TimeOfDay[] = ['dawn', 'day', 'golden', 'sunset', 'night'];
  if (isWhitebox) {
    sky.applyWhiteboxStudio();
    if (bloomPass) bloomPass.enabled = false;
  } else if ((urlParams.get('sun') || '').toLowerCase() === 'warm') {
    sky.applyWarmPhotoSun();
  } else if (!isClay) {
    const startTime: TimeOfDay = timeParam && validTimes.includes(timeParam) ? timeParam : defaultTime;
    if (startTime !== 'day') {
      sky.setTimeOfDay(startTime, true);
    }
    hud.setActiveTime(startTime);
  }
  if (hideUi) {
    document.getElementById('hud-root')?.classList.add('hidden');
    document.getElementById('labels-layer')?.classList.add('hidden');
    document.getElementById('btn-restore-ui')?.classList.add('hidden');
  }
  const showTelemetry = urlParams.get('telemetry') === '1';
  let telemetryEl: HTMLPreElement | null = null;
  if (showTelemetry) {
    telemetryEl = document.createElement('pre');
    telemetryEl.id = 'calib-telemetry';
    telemetryEl.style.cssText =
      'position:fixed;left:8px;bottom:8px;z-index:9999;background:rgba(0,0,0,0.72);color:#d8f8e8;font:11px/1.35 monospace;padding:6px 8px;border-radius:6px;pointer-events:none;margin:0;';
    document.body.appendChild(telemetryEl);
  }

  (window as unknown as Record<string, unknown>).__HQU__ = {
    setTime: (t: TimeOfDay, immediate = false) => {
      sky.setTimeOfDay(t, immediate);
      hud.setActiveTime(t);
    },
    setTrees: (visible: boolean) => {
      if (!living) return false;
      const next = living.setTreesVisible(visible);
      hud.setTreesState(next);
      return next;
    },
    setMode: (m: ViewMode) => {
      unlockCalibCamera();
      player.setMode(m);
      hud.setActiveMode(m);
    },
    teleport: (id: string) => {
      const resolved = landmarkAliasMap[id] || id;
      const lm = data.landmarks.find((l) => l.id === resolved);
      if (lm) {
        activeLandmarkId = lm.id;
        if (lm.v4AssetId) blenderAssets.prioritizeAsset(lm.v4AssetId);
        if (lm.id === 'south_gate_calib') {
          applyCalibCamera(
            [CALIB_PRESET_B.pos.x, CALIB_PRESET_B.pos.y, CALIB_PRESET_B.pos.z],
            [CALIB_PRESET_B.target.x, CALIB_PRESET_B.target.y, CALIB_PRESET_B.target.z],
            CALIB_PRESET_B.fov,
          );
        } else {
          unlockCalibCamera();
          player.teleportToLandmark(lm);
          hud.setActiveMode(player.mode);
        }
      }
    },
    prioritizeAsset: (assetId: string) => blenderAssets.prioritizeAsset(assetId),
    retryFailedAssets: () => blenderAssets.retryFailedAssets(),
    getStreamStats: () => ({
      ...blenderAssets.getStreamStats(),
      stage0WallMs,
      allReadyWallMs,
      swControlled: Boolean('serviceWorker' in navigator && navigator.serviceWorker.controller),
    }),
    waitAllReady: async () => {
      await blenderAssets.deferredReady;
      return {
        ...blenderAssets.getStreamStats(),
        stage0WallMs,
        allReadyWallMs: allReadyWallMs ?? Math.round(performance.now()),
        swControlled: Boolean('serviceWorker' in navigator && navigator.serviceWorker.controller),
      };
    },
    lockCalibCamera: (pos: [number, number, number], target: [number, number, number], fov = 52, shiftY = 0) => {
      applyCalibCamera(pos, target, fov, shiftY);
    },
    unlockCalibCamera,
    getAssetState: async () => {
      await blenderAssets.deferredReady;
      let libraryTriangles = 0;
      const assetRoot = scene.children.find((child) => child.userData.v4AssetId === 'library' || child.userData.campusAsset === library.file);
      assetRoot?.traverseVisible((obj) => {
        if (obj instanceof THREE.Mesh) libraryTriangles += (obj.geometry.index?.count ?? obj.geometry.attributes.position.count) / 3;
      });
      return {
        campusMode: route.mode,
        treesEnabled: living ? living.getTreesVisible() : SHOW_CAMPUS_TREES,
        grates: (scene.getObjectByName('Curb inlets') as THREE.InstancedMesh | undefined)?.count ?? 0,
        covers: (scene.getObjectByName('Inspection covers') as THREE.InstancedMesh | undefined)?.count ?? 0,
        islands: data.islands.filter(i=>scene.getObjectByName(i.id)).length,
        stream: blenderAssets.getStreamStats(),
        libraryTriangles,
        replacedLibraryTriangles: scene.children.reduce((n, o) => n + (o.userData.replacedLibraryTriangles || 0), 0),
        webgl2: renderer.getContext() instanceof WebGL2RenderingContext,
        heroOnly,
        library: library.variant,
        southGate: southGateVariant,
        loaded: scene.children.map((child) => child.userData.campusAsset).filter(Boolean).sort(),
      };
    },
    getCameraState: () => {
      const dir = new THREE.Vector3();
      camera.getWorldDirection(dir);
      return {
        position: [Number(camera.position.x.toFixed(3)), Number(camera.position.y.toFixed(3)), Number(camera.position.z.toFixed(3))],
        direction: [Number(dir.x.toFixed(4)), Number(dir.y.toFixed(4)), Number(dir.z.toFixed(4))],
        fov: camera.fov,
        shiftY: camera.view?.enabled ? -camera.view.offsetY / camera.view.fullHeight : 0,
        aspect: Number(camera.aspect.toFixed(4)),
        viewport: [canvas.clientWidth, canvas.clientHeight],
        timeOfDay: sky.currentMode,
        campusMode: route.mode,
        libraryVariant: library.variant,
        southGateVariant,
      };
    },
    getPerfStats: () => ({
      fps: Number(fpsAvg.toFixed(1)),
      drawCalls: renderer.info.render.calls,
      triangles: renderer.info.render.triangles,
      geometries: renderer.info.memory.geometries,
      textures: renderer.info.memory.textures,
      cameraNear: Number(camera.near.toFixed(3)),
      cameraFar: camera.far,
      gtaoEnabled: Boolean(gtaoPass?.enabled),
      campusMode: route.mode,
      southGateVariant,
      viewport: [canvas.clientWidth, canvas.clientHeight],
    }),
    getGuardState: () => ({
      hasUserInteracted,
      beforeunloadArmed: hasUserInteracted && !bypassUnloadGuard && !noCacheMode,
      fullscreenActive: Boolean(document.fullscreenElement),
      keyboardLockSupported: Boolean((navigator as KeyboardLockNavigator).keyboard?.lock),
      keyboardLocked,
      ctrlToastShown,
    }),
    landmarks: data.landmarks.map((l) => l.id),
  };

  setLoading(100, '欢迎回到华园！');
  syncViewport();
  const splash = document.getElementById('loading-screen');
  setTimeout(() => splash?.classList.add('fade-out'), 220);

  const clock = new THREE.Clock();
  let elapsed = 0;
  let sgReflActive = false;
  let frameSeconds=1/60, slowFor=0, recoveredFor=0, aoQuality=1, economy=false;
  let shadowAge=1, shadowChildren=0;
  const lastSun=new THREE.Vector3(), lastFocus=new THREE.Vector3();
  const reflectLake = isFullV4 && !flattenTerrain && !heroOnly
    ? createLakeReflection(scene, waterUniforms, sky.skyMesh) : null;

  function animate() {
    requestAnimationFrame(animate);
    syncViewport();
    const interval=clock.getDelta();
    const dt = Math.min(interval, 0.06);
    elapsed += dt;

    waterUniforms.uTime.value = elapsed;
    if (interval > .0001) {
      frameSeconds += (interval-frameSeconds)*.07;
      fpsAvg=1/frameSeconds;
      slowFor=fpsAvg<35 ? slowFor+dt : 0;
      recoveredFor=fpsAvg>55 ? recoveredFor+dt : 0;
      if(slowFor>.65) economy=true;
      if(recoveredFor>4) economy=false;
      aoQuality=THREE.MathUtils.damp(aoQuality,economy?0:1,8,dt);
    }
    if (calibCameraLock) {
      if (Math.abs(camera.fov - calibCameraLock.fov) > 0.01) {
        camera.fov = calibCameraLock.fov;
        camera.updateProjectionMatrix();
      }
      camera.position.copy(calibCameraLock.pos);
      camera.lookAt(calibCameraLock.target);
    } else {
      player.update(dt);
    }
    // Dynamic altitude-scaled near plane: keeps 24-bit depth buffer crisp at 10x-35x precision across walk/drone/overview
    const targetNear = library.selected
      ? (calibCameraLock && camera.position.y > 300 ? 18 : 0.55)
      : calibCameraLock
        ? (camera.position.y > 180 ? 10 : THREE.MathUtils.clamp(0.55 + Math.max(0, camera.position.y - 4) * 0.04, 0.55, 8))
        : THREE.MathUtils.clamp(0.6 + Math.max(0, camera.position.y - 4) * 0.045, 0.6, 12);
    if (Math.abs(camera.near - targetNear) > targetNear * 0.04) {
      camera.near = targetNear;
      camera.updateProjectionMatrix();
    }
    // Smoothly fade GTAOPass out at mid/high drone altitude (eliminates sub-pixel AO shimmer & boosts overview FPS)
    if (gtaoPass) {
      const altFade = 1 - THREE.MathUtils.smoothstep(camera.position.y, 52, 108);
      const baseIntensity = reviewDay ? 0.58 : 0.48;
      const effIntensity = baseIntensity * altFade * aoQuality;
      gtaoPass.enabled = effIntensity > 0.02;
      gtaoPass.blendIntensity = effIntensity;
    }
    sky.update(dt, elapsed, camera.position, camera);
    if (library.selected && reviewDay && calibCameraLock &&
        Math.hypot(calibCameraLock.target.x - 162, calibCameraLock.target.z + 17) < 125) {
      const sun = sky.sunLight;
      sun.position.sub(sun.target.position);
      sun.target.position.set(162, 12, -17);
      sun.position.add(sun.target.position);
      sun.target.updateMatrixWorld();
    }
    living?.update(dt, elapsed, sky.currentNightFactor);

    if (bloomPass) {
      bloomPass.enabled = !isWhitebox && !isClay && (!economy || sky.currentNightFactor>.2);
      bloomPass.strength = .12 + sky.currentNightFactor * .28;
    }

    // Performance guard with 15m hysteresis so hovering near 175m NEVER toggles South Gate Reflector on/off rapidly
    if (!isWhitebox && !isClay && built.southGateReflectors.length > 0) {
      const distSg = Math.hypot(camera.position.x - 248.1, camera.position.z - 510.9, isV4 ? camera.position.y : 0);
      if (sgReflActive ? distSg > 185 : distSg < 170) {
        sgReflActive = !sgReflActive;
      }
      for (const r of built.southGateReflectors) r.visible = sgReflActive;
      for (const slab of blenderAssets.getSouthGateStaticBasins()) slab.visible = !sgReflActive;
    }

    const [px, pz] = player.getCurrentXZ();
    minimap.update(px, pz, player.getHeadingRadians());
    hud.update(camera, px, pz, player.hasMoved);

    shadowAge+=interval;
    const sun=sky.sunLight;
    if(shadowAge>.105 || shadowChildren!==scene.children.length ||
       !lastFocus.equals(sun.target.position) || !lastSun.equals(sun.position)) {
      renderer.shadowMap.needsUpdate=true;
      shadowAge=0;
      shadowChildren=scene.children.length;
      lastFocus.copy(sun.target.position);
      lastSun.copy(sun.position);
    }
    reflectLake?.(renderer, camera, elapsed, fpsAvg);
    if (composer) {
      composer.render();
    } else {
      renderer.render(scene, camera);
    }
    if (telemetryEl && Math.floor(elapsed * 2) !== Math.floor((elapsed - dt) * 2)) {
      const dir = new THREE.Vector3();
      camera.getWorldDirection(dir);
      let sceneMeshes = 0;
      let sceneTris = 0;
      scene.traverse((o) => {
        if (o instanceof THREE.Mesh && o.visible && o.geometry) {
          sceneMeshes++;
          const g = o.geometry;
          const baseTris = g.index ? g.index.count / 3 : (g.attributes.position?.count || 0) / 3;
          sceneTris += o instanceof THREE.InstancedMesh ? baseTris * o.count : baseTris;
        }
      });
      telemetryEl.textContent = JSON.stringify({
        mode: route.mode,
        stream: blenderAssets.getStreamStats(),
        pos: [Number(camera.position.x.toFixed(2)), Number(camera.position.y.toFixed(2)), Number(camera.position.z.toFixed(2))],
        dir: [Number(dir.x.toFixed(3)), Number(dir.y.toFixed(3)), Number(dir.z.toFixed(3))],
        fov: camera.fov,
        vp: [canvas.clientWidth, canvas.clientHeight],
        fps: Number(fpsAvg.toFixed(1)),
        sceneMeshes,
        sceneTris: Math.round(sceneTris),
        geoms: renderer.info.memory.geometries,
        texs: renderer.info.memory.textures,
        time: sky.currentMode,
      });
    }
  }
  animate();
}

bootstrap().catch((err) => {
  console.error(err);
  const status = document.getElementById('loading-status');
  if (status) {
    const msg = err instanceof Error ? err.message : typeof err === 'string' ? err : '网络连接不稳定或浏览器受限';
    status.textContent = `加载出错：${msg}`;
    const btn = document.createElement('button');
    btn.type = 'button';
    btn.textContent = '点击重试';
    btn.style.cssText =
      'display:block;margin:12px auto 0;padding:8px 20px;border-radius:999px;border:1px solid rgba(125,226,206,0.55);background:rgba(125,226,206,0.16);color:#eef6fb;font-size:13px;cursor:pointer;';
    btn.addEventListener('click', () => window.location.reload());
    status.appendChild(btn);
  }
});
