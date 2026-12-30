<div align="center">

# 华侨大学厦门校区 1:1 3D 校园（V12.6 开源全栈代表作）

**纯校内 69 栋建筑 · 455 万三角面零穿模 · Blender 5.2 Cycles OptiX 60 秒无缝闭环大片 + Three.js 实时漫游**

[![CI](https://github.com/XinHammer/hqu-xiamen-3d-campus/actions/workflows/ci.yml/badge.svg)](https://github.com/XinHammer/hqu-xiamen-3d-campus/actions/workflows/ci.yml)
[![Code License: MIT](https://img.shields.io/badge/Code-MIT-blue.svg)](./LICENSE)
[![Assets License: CC BY-NC 4.0](https://img.shields.io/badge/3D%20Assets-CC%20BY--NC%204.0-orange.svg)](./LICENSE-ASSETS)
[![Blender 5.2](https://img.shields.io/badge/Blender-5.2%20Cycles%20OptiX-EA7600.svg)](https://www.blender.org/)
[![Three.js + Vite](https://img.shields.io/badge/WebGL-Three.js%20%2B%20Vite-000000.svg)](./web/README.md)

[English README](./README_EN.md) · [技术架构拆解](./docs/ARCHITECTURE.md) · [Colab 渲染脚本](./colab/HQU_Xiamen_V12_6_Colab.ipynb) · [Web 实时漫游](./web/README.md)

<img src="./assets/showcase/01_F0055_gold_scan_half.jpg" alt="V12.6 方式 A 白模线框暖金扫描线半幅撕开" width="100%" />

*开场 F0055：南大门陶瓷白漫反射 CAD 线框与实景蓝天碧水经暖金扫描线（`slope = -0.335`，对齐误差 `0.5625 px`）丝滑撕开。*

</div>

---

## 核心亮点与硬核实测指标

| 指标 | V12.6 实测数据 | 说明 |
| --- | --- | --- |
| **纯校内范围** | **69 栋校内建筑** | 彻底剔除 353 栋校外城市/民房块，F1316 校外东侧林木入画 `0 / 1,389` |
| **三角面规模** | **4,551,088** 三角面 / **1,922** 表面 | 含 V4 水密建筑 + 75 件 `PB6_*` 正体积球场补丁 |
| **零穿模校验** | **0 交点** / 7,196 段密集 Hermite 轨迹 | 最近表面净空 **2.828 m**，西门柱廊净空 **4.398 m** |
| **首尾无缝闭环** | **0.0 m / 0.0°**（F1 == F1800） | 原图 `loop_mean = 0.00000193`，`loop_tile = 0.00029` |
| **防闪屏多卡架构** | 单只读 `0444` 母版 + **3 路 OptiX** | F605 跨进程探针 `mean <= 0.016/255`，`mod2_spread = 0.00586` |
| **中文名牌排版** | **9 组地标 · 138 / 138 字零缺字** | 基于 SIL OFL `NotoSansSC-VF.ttf`，预检无豆腐块 |
| **云端算力成本** | L4 GPU 全片 1,800 帧仅 **15.27 CU** | 支持分段断点续渲，无版权音频默认输出纯净静音 60.000s 成片 |
| **实时 Web 端** | **Three.js + TypeScript + Vite** | 2 级 LOD 视锥流式加载、5 时段光影、白模一键切换、5,173 株植被 |

---

## 八大地标渲染画廊（Cycles OptiX 1920×1080）

| 白模扫描撕开（F0055） | 南大门 · 廖承志题名（F0092） |
| :---: | :---: |
| ![F0055](./assets/showcase/01_F0055_gold_scan_half.jpg) | ![F0092](./assets/showcase/02_F0092_south_gate.jpg) |
| **晴日行政研发大楼「博士帽」（F0227）** | **683 米综合教学长廊（F0352）** |
| ![F0227](./assets/showcase/03_F0227_sunny_main_building.jpg) | ![F0352](./assets/showcase/04_F0352_683m_corridor.jpg) |
| **郑年锦图书馆 · 滨湖雨景（F0929）** | **中区 14 片四色运动球场（F1220）** |
| ![F0929](./assets/showcase/05_F0929_zhengnianjin_library.jpg) | ![F1220](./assets/showcase/06_F1220_central_14_courts.jpg) |
| **凤凰苑室外篮球场 · 纯校内东向西（F1316）** | **蓝调行政研发大楼（F1668）** |
| ![F1316](./assets/showcase/07_F1316_phoenix_courts_clean.jpg) | ![F1668](./assets/showcase/08_F1668_blue_hour_main_building.jpg) |

---

## 目录结构

```text
hqu-xiamen-3d-campus/
├── assets/showcase/           # 8 张 1920×1080 纯渲染剧照（无 EXIF）
├── blender/
│   ├── modules/               # 15 个 V4 水密建筑模块 + 11 个矢量 3D 碑刻/标牌 JSON
│   ├── builders/              # 13 个 Blender 5.2+ 无头 .blend/.glb 导出脚本
│   ├── data/                  # Poly Haven CC0 清单、flight.npy、v11_sites.npz
│   ├── assemble_full_campus_*.py
│   ├── v126_*.py              # 自包含轨迹、球场补丁、白模扫描、中文名牌、防闪门禁、云端调度
│   ├── v126_host_test.py      # 纯 Python 离线回归测试（免 Blender）
│   └── make_v126_release_bundle.py  # 无版权 Colab 资产包 CLI 打包器
├── colab/
│   └── HQU_Xiamen_V12_6_Colab.ipynb # 一键云端复现 Notebook（默认静音无版权音轨）
├── docs/
│   └── ARCHITECTURE.md        # 深度工程架构文档
├── web/                       # Three.js + Vite 纯校内交互式 3D 校园前端
├── LICENSE                    # MIT License（源代码）
├── LICENSE-ASSETS             # CC BY-NC 4.0（原创 3D 模型、渲染作品；不含 OSM ODbL 例外数据）
├── THIRD_PARTY_NOTICES.md     # 第三方协议与归属声明（Draco / Noto / Poly Haven / OSM / npm）
└── CONTRIBUTING.md
```

---

## 快速开始

### 1. 一键 Google Colab 云端渲染复现

Release `v12.6.0` 总页：[`https://github.com/XinHammer/hqu-xiamen-3d-campus/releases/tag/v12.6.0`](https://github.com/XinHammer/hqu-xiamen-3d-campus/releases/tag/v12.6.0)

| 附件 | 直链下载 | 体积 | 说明 |
| --- | --- | --- | --- |
| `hqu-v126-colab-bundle.zip` | [下载](https://github.com/XinHammer/hqu-xiamen-3d-campus/releases/download/v12.6.0/hqu-v126-colab-bundle.zip) | 44.2 MB | Colab 洁净无版权渲染资产包（13 个 V4 `.blend` + 脚本 + 字体） |
| `hqu-campus-glb-assets.zip` | [下载](https://github.com/XinHammer/hqu-xiamen-3d-campus/releases/download/v12.6.0/hqu-campus-glb-assets.zip) | 13.1 MB | 31 个纯校内 GLB 模型包（解压至 `web/public/`） |
| `HQU_V12_6_16x9_silent_demo.mp4` | [下载](https://github.com/XinHammer/hqu-xiamen-3d-campus/releases/download/v12.6.0/HQU_V12_6_16x9_silent_demo.mp4) | 137.0 MB | 无版权静音演示成片（1920×1080，30fps，60.000s，H.264 High，0 音轨） |
| `SHA256SUMS.txt` | [下载](https://github.com/XinHammer/hqu-xiamen-3d-campus/releases/download/v12.6.0/SHA256SUMS.txt) | 284 B | 全部附件 SHA-256 校验清单 |

```bash
# 一键下载 Colab 资产包与校验文件并核对
curl -L -o hqu-v126-colab-bundle.zip https://github.com/XinHammer/hqu-xiamen-3d-campus/releases/download/v12.6.0/hqu-v126-colab-bundle.zip
curl -L -o SHA256SUMS.txt https://github.com/XinHammer/hqu-xiamen-3d-campus/releases/download/v12.6.0/SHA256SUMS.txt
sha256sum -c --ignore-missing SHA256SUMS.txt
```

1. 在 Google Colab 打开 [`colab/HQU_Xiamen_V12_6_Colab.ipynb`](./colab/HQU_Xiamen_V12_6_Colab.ipynb)，选择 **NVIDIA GPU**（推荐 L4 或 T4 High-RAM）。
2. 第 1 格已默认保持 `MOUNT_DRIVE = False` 并预填 `v12.6.0` 官方 `BUNDLE_URL`（核对 SHA-256：`748d934360240e60cd758cc07e2fa364c801f0287c9bc64bbf44d84c283403f0`），直接运行即可自动下载并校验：
   - `MODE = "LOOKDEV_V126"`：渲染 16 帧关键时刻审片图；可填 `ONLY_FRAMES = "1316"` 或 `"1220,1316"` 极速单帧复验。
   - `MODE = "CINEMA_60S_16X9"`：断点续渲 1–1,800 帧并输出 1080p 30fps 双版成片（带名牌版 + 纯净无字版）。
3. **如何添加自己的无版权配乐**：开源发行包**严禁且不含任何第三方版权音频**。`BGM_PATH` 留空时默认生成纯净静音 `60.000s` MP4；若需配乐，上传你拥有授权/CC0 的音频至 `/content/` 并填写 `BGM_PATH = "/content/your_bgm.m4a"`（支持 `.m4a` / `.mp3` / `.wav` / `.aac`）。

### 2. 本地运行 Three.js 实时 3D 漫游

```bash
cd web
npm install
# 一键下载纯校内 GLB 模型包（31 个 GLB，~13.1 MB）并解压到 web/public/
curl -L -o hqu-campus-glb-assets.zip https://github.com/XinHammer/hqu-xiamen-3d-campus/releases/download/v12.6.0/hqu-campus-glb-assets.zip
unzip -o hqu-campus-glb-assets.zip -d public/
rm hqu-campus-glb-assets.zip
npm run dev
```

即使暂未下载 GLB，打开网页也能立即浏览地形、白鹭湖倒影、路网、广场与 5,173 株程序化植被；解压 GLB 后即解锁全校 69 栋 1:1 精模与白模一键切换。支持 `npm run build` 一键打包至 GitHub Pages 或任意静态托管。

### 3. 本地验证与 Blender V4 导出

```bash
# 免 Blender 离线校验轨迹与调度测试
python blender/v126_flight.py
python blender/v126_host_test.py

# 使用 Blender 5.2+ 无头导出单个 V4 建筑模块
blender -b --factory-startup --python-exit-code 1 -P blender/builders/build_v4_hero.py -- --variant both
```

---

## 技术架构总览

详见 [`docs/ARCHITECTURE.md`](./docs/ARCHITECTURE.md)，完整拆解：
- V4 米制水密建模规范与 `PortableMaterials` 双端导出上下文
- 455 万三角面离线 Embree 射线零穿模与 F1316 纯校内视角审计
- 单只读 `0444` 母版 + F605 跨进程探针防闪屏架构
- Way-A 白模线框暖金扫描线浮点合成与 Colab 低内存分段续渲流水线

---

## 双协议声明与署名

- **源代码**（`.py`、`.ts`、`.js`、`.css`、`.html`、`.ipynb` 脚本）：采用 [**MIT License**](./LICENSE) · `Copyright (c) 2026 XinHammer`。
- **3D 几何数据、建筑模型、渲染剧照与演示视频**：原创部分采用 [**CC BY-NC 4.0**](./LICENSE-ASSETS)（署名 · 非商业性使用 · 严禁未经授权的商用搬运或售卖）。
- **OSM 衍生数据例外（ODbL 1.0）**：`web/public/data/campus.json`、`plazas.json`、`south_gate_osm_exact.json`（及任何衍生自 OpenStreetMap 的 JSON）**不在 CC BY-NC 4.0 覆盖范围内**，统一依据 [**ODbL 1.0**](https://opendatacommons.org/licenses/odbl/1-0/)（`© OpenStreetMap contributors`）共享，不受 NC 限制。
- **第三方致谢与完整声明**：详见 [**THIRD_PARTY_NOTICES.md**](./THIRD_PARTY_NOTICES.md)——涵盖 Google Draco 运行时解码器（Apache-2.0）、HDRI 与 PBR 贴图 [Poly Haven](https://polyhaven.com/)（CC0 1.0）、Release 包内中文排版字体 `NotoSansSC-VF.ttf`（SIL OFL 1.1，详见 [`blender/v126_Noto_OFL.txt`](./blender/v126_Noto_OFL.txt)）及 Web 端 npm 依赖（MIT / BSD-3-Clause / ISC / Apache-2.0）。
- **项目署名**：**XinHammer（大锤）**。本项目为非商业学术与 3D 工程技术展示开源作品，与校方官方宣传平台无商业隶属关系。
