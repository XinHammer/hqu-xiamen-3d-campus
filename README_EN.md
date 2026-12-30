<div align="center">

# HQU Xiamen Campus 1:1 3D (V12.6 Open Source)

**69 Pure On-Campus Buildings · 4.55M Watertight Triangles · Blender 5.2 Cycles OptiX 60s Seamless Loop + Three.js Explorer**

[![CI](https://github.com/XinHammer/hqu-xiamen-3d-campus/actions/workflows/ci.yml/badge.svg)](https://github.com/XinHammer/hqu-xiamen-3d-campus/actions/workflows/ci.yml)
[![Code License: MIT](https://img.shields.io/badge/Code-MIT-blue.svg)](./LICENSE)
[![Assets License: CC BY-NC 4.0](https://img.shields.io/badge/3D%20Assets-CC%20BY--NC%204.0-orange.svg)](./LICENSE-ASSETS)
[![Blender 5.2](https://img.shields.io/badge/Blender-5.2%20Cycles%20OptiX-EA7600.svg)](https://www.blender.org/)
[![Three.js + Vite](https://img.shields.io/badge/WebGL-Three.js%20%2B%20Vite-000000.svg)](./web/README.md)

[中文 README](./README.md) · [Architecture Deep Dive](./docs/ARCHITECTURE.md) · [Colab Notebook](./colab/HQU_Xiamen_V12_6_Colab.ipynb) · [Web Explorer](./web/README.md)

<img src="./assets/showcase/01_F0055_gold_scan_half.jpg" alt="V12.6 clay wireframe to photoreal golden scan-line transition" width="100%" />

*Opening F0055: Porcelain clay CAD wireframe transitions to full Cycles OptiX daylight across a diagonal warm-gold scan line (`slope = -0.335`, peak alignment error `0.5625 px`).*

</div>

---

## Verified Highlights

| Metric | Measured V12.6 Value | Notes |
| --- | --- | --- |
| **Pure On-Campus Scope** | **69 buildings** | 353 off-campus blocks stripped; F1316 off-campus forest in frame: `0 / 1,389` |
| **Geometry Scale** | **4,551,088** tris / **1,922** surfaces | Modular V4 watertight solids + 75 `PB6_*` positive-volume court patches |
| **Zero-Clipping Audit** | **0 intersections** across 7,196 segments | Min surface clearance **2.828 m**; West Gate pillar clearance **4.398 m** |
| **Seamless Loop** | **0.0 m / 0.0 deg** (`F1 == F1800`) | Raw frame `loop_mean = 0.00000193`, `loop_tile = 0.00029` |
| **Anti-Flicker Multi-GPU** | Sealed `0444` master + **3 OptiX workers** | F605 probe `mean <= 0.016/255`, `mod2_spread = 0.00586` |
| **CJK Landmark HUD** | **9 cards · 138 / 138 glyphs verified** | Verified against SIL OFL `NotoSansSC-VF.ttf` via `fontTools` |
| **Cloud Cost** | **15.27 Colab CU** (NVIDIA L4, 1,800 frames) | Resumable range rendering; copyright-free silent MP4 by default |
| **Interactive WebGL** | **Three.js + TypeScript + Vite** | 2-level LOD frustum streaming, 5 lighting moods, clay toggle, 5,173 trees |

---

## Landmark Showcase (Cycles OptiX 1920×1080)

| Clay Wireframe Scan (F0055) | South Gate Inscription (F0092) |
| :---: | :---: |
| ![F0055](./assets/showcase/01_F0055_gold_scan_half.jpg) | ![F0092](./assets/showcase/02_F0092_south_gate.jpg) |
| **Admin Tower "Doctoral Cap" (F0227)** | **683 m Academic Corridor (F0352)** |
| ![F0227](./assets/showcase/03_F0227_sunny_main_building.jpg) | ![F0352](./assets/showcase/04_F0352_683m_corridor.jpg) |
| **Zheng Nianjin Library in Rain (F0929)** | **Central 14 Sports Courts (F1220)** |
| ![F0929](./assets/showcase/05_F0929_zhengnianjin_library.jpg) | ![F1220](./assets/showcase/06_F1220_central_14_courts.jpg) |
| **Phoenix Outdoor Courts, Westward (F1316)** | **Blue-Hour Admin Tower (F1668)** |
| ![F1316](./assets/showcase/07_F1316_phoenix_courts_clean.jpg) | ![F1668](./assets/showcase/08_F1668_blue_hour_main_building.jpg) |

---

## Quick Start

### 1. One-Click Google Colab Rendering

Release `v12.6.0` page: [`https://github.com/XinHammer/hqu-xiamen-3d-campus/releases/tag/v12.6.0`](https://github.com/XinHammer/hqu-xiamen-3d-campus/releases/tag/v12.6.0)

| Asset | Direct Download | Size | Description |
| --- | --- | --- | --- |
| `hqu-v126-colab-bundle.zip` | [Download](https://github.com/XinHammer/hqu-xiamen-3d-campus/releases/download/v12.6.0/hqu-v126-colab-bundle.zip) | 44.2 MB | Clean copyright-free Colab render bundle (13 V4 `.blend` scenes + scripts + font) |
| `hqu-campus-glb-assets.zip` | [Download](https://github.com/XinHammer/hqu-xiamen-3d-campus/releases/download/v12.6.0/hqu-campus-glb-assets.zip) | 13.1 MB | 31 pure on-campus GLBs (extract into `web/public/`) |
| `HQU_V12_6_16x9_silent_demo.mp4` | [Download](https://github.com/XinHammer/hqu-xiamen-3d-campus/releases/download/v12.6.0/HQU_V12_6_16x9_silent_demo.mp4) | 137.0 MB | Silent 1080p 30fps 60.000s reference video (H.264 High, 0 audio tracks) |
| `SHA256SUMS.txt` | [Download](https://github.com/XinHammer/hqu-xiamen-3d-campus/releases/download/v12.6.0/SHA256SUMS.txt) | 284 B | SHA-256 checksums for all release assets |

```bash
# Download the Colab bundle and verify its SHA-256 checksum
curl -L -o hqu-v126-colab-bundle.zip https://github.com/XinHammer/hqu-xiamen-3d-campus/releases/download/v12.6.0/hqu-v126-colab-bundle.zip
curl -L -o SHA256SUMS.txt https://github.com/XinHammer/hqu-xiamen-3d-campus/releases/download/v12.6.0/SHA256SUMS.txt
sha256sum -c --ignore-missing SHA256SUMS.txt
```

1. Open [`colab/HQU_Xiamen_V12_6_Colab.ipynb`](./colab/HQU_Xiamen_V12_6_Colab.ipynb) in Google Colab on an **NVIDIA GPU** runtime (L4 or T4 High-RAM recommended).
2. Cell 1 keeps `MOUNT_DRIVE = False` and comes pre-filled with the official `v12.6.0` `BUNDLE_URL` (SHA-256: `748d934360240e60cd758cc07e2fa364c801f0287c9bc64bbf44d84c283403f0`)—just run it to download and verify automatically:
   - `MODE = "LOOKDEV_V126"` renders 16 lookdev pairs (or set `ONLY_FRAMES = "1316"` / `"1220,1316"` for a ~3-minute single-worker check).
   - `MODE = "CINEMA_60S_16X9"` supports resumable `FRAME_START` / `FRAME_END` segments and outputs both labeled and clean 1080p 30fps 60.000s H.264 MP4s.
3. **Optional Royalty-Free Audio**: Zero third-party copyrighted audio is bundled. Leaving `BGM_PATH = ""` outputs a clean silent 60.000s MP4; to add your own licensed/CC0 track, upload it to `/content/` and set `BGM_PATH = "/content/your_track.m4a"` (`.m4a` / `.mp3` / `.wav` / `.aac`).

### 2. Local Three.js Interactive Explorer

```bash
cd web
npm install
# Download hqu-campus-glb-assets.zip (~13.1 MB, 31 pure on-campus GLBs) and extract into web/public/
curl -L -o hqu-campus-glb-assets.zip https://github.com/XinHammer/hqu-xiamen-3d-campus/releases/download/v12.6.0/hqu-campus-glb-assets.zip
unzip -o hqu-campus-glb-assets.zip -d public/
rm hqu-campus-glb-assets.zip
npm run dev
```

Terrain, Egret Lake reflections, roads, plazas, and 5,173 procedural trees render immediately even without the GLB pack. Extracting `hqu-campus-glb-assets.zip` unlocks all 69 V4 high-detail buildings with instant clay-mode switching. Build for static hosting / GitHub Pages with `npm run build`.

### 3. Local Verification & Blender V4 Export

```bash
# Offline Python tests (no Blender required)
python blender/v126_flight.py
python blender/v126_host_test.py

# Headless Blender 5.2+ module export
blender -b --factory-startup --python-exit-code 1 -P blender/builders/build_v4_hero.py -- --variant both
```

---

## Architecture & Engineering

Read [`docs/ARCHITECTURE.md`](./docs/ARCHITECTURE.md) for a deep dive into V4 watertight modeling, `PortableMaterials`, the 4.55M-triangle Embree zero-clipping audit, the sealed `0444` single-master multi-worker anti-flicker design, and the 2-level LOD WebGL streaming pipeline.

---

## Dual License & Attribution

- **Source code**: [**MIT License**](./LICENSE) · `Copyright (c) 2026 XinHammer`.
- **3D geometry, models, showcase renders & video**: Original assets under [**CC BY-NC 4.0**](./LICENSE-ASSETS) (attribution required, non-commercial only).
- **OpenStreetMap-derived data exception (ODbL 1.0)**: `web/public/data/campus.json`, `plazas.json`, `south_gate_osm_exact.json` (and any other JSON derived from OpenStreetMap) are **excluded from CC BY-NC 4.0** and shared solely under [**ODbL 1.0**](https://opendatacommons.org/licenses/odbl/1-0/) (`© OpenStreetMap contributors`), with no NonCommercial restriction.
- **Third-party notices & credits**: See [**THIRD_PARTY_NOTICES.md**](./THIRD_PARTY_NOTICES.md) for Google Draco runtime decoders (Apache-2.0), CC0 1.0 HDRI & PBR textures from [Poly Haven](https://polyhaven.com/), SIL OFL 1.1 Noto CJK font notice ([`blender/v126_Noto_OFL.txt`](./blender/v126_Noto_OFL.txt)), and Web npm dependencies (MIT / BSD-3-Clause / ISC / Apache-2.0).
- **Author**: **XinHammer**. This is an independent non-commercial open-source engineering showcase.
