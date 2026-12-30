# Architecture & Engineering Deep Dive (V12.6)

This document details the engineering principles behind **`hqu-xiamen-3d-campus` V12.6** — a dual-target pipeline that turns metric campus geometry into both a **60.000s 1080p 30fps Cycles OptiX cinema showcase** and a **real-time Three.js WebGL interactive explorer** covering all **69 on-campus buildings** of Huaqiao University (Xiamen Campus).

---

## 1. End-to-End Pipeline

```mermaid
flowchart LR
    A["Campus GIS + Metric Survey\n(69 on-campus footprints & cubic B-spline DEM)"] --> B["Blender V4 Modular Geometry\n(15 Python modules + 11 3D signage JSONs)"]
    B --> C["13 Frozen V4 .blend Scenes\n(Watertight metric solids)"]
    B --> D["PortableMaterials Context\n(Strip procedural nodes -> Draco/Meshopt GLB)"]
    C --> E["Colab Single-Master Assembly\n(4,551,088 tris + PB6_* court patches)"]
    E --> F["chmod 0444 Sealed Master\n+ SHA-256 Lock"]
    F --> G["Adaptive 2/3-Worker OptiX Render\n+ F605 Cross-Worker Probe"]
    G --> H["Clay Wireframe + Golden Scan Compositor\n+ 9-Card CJK HUD (138/138 glyphs)"]
    H --> I["Temporal mod2/mod3 & Loop Gate\n-> 60.000s 1080p30 H.264 MP4"]
    D --> J["Three.js + Vite WebGL Explorer\n(Stage-0 LOD0 + 13 Streaming V4 Packs)"]
```

---

## 2. V4 Watertight Architectural Modeling Method

Early campus prototypes suffered from flipped normals, open back faces, Z-fighting, and loss of Blender procedural shading when exported to glTF. V4 fixes all four at the primitive level:

- **Metre-based closed solids (`blender/modules/hero_geometry_v4.py`)**: Every architectural group is assembled through `Model` and `Part` primitives (`solid`, `loft`, `prism`, `box`, `rod`, `wall`), grouped into low-draw-call trade batches. Every finished mesh passes through `bmesh.ops.recalc_face_normals()` so volume and winding are consistent for both Cycles path tracing and Embree ray checks.
- **Portable dual-target materials (`blender/modules/hero_materials_v4.py`)**: Cycles finishes use linear reflectance values plus procedural `ShaderNodeTexNoise` micro-roughness/bump. The `PortableMaterials` context manager temporarily disconnects non-portable `Roughness`/`Normal` node links, sets glass transmission to glTF-compatible `Alpha`/`BLENDED` mode, exports clean glTF PBR values, and restores the exact original Blender node graph on exit.
- **Vectorized 3D calligraphy & signage (`blender/modules/*_v4.json`)**: Monument inscriptions and building codes — including the official Liao Chengzhi `華僑大學` wordmark (`hqu_inscription_v4.json`), West Gate motto relief, Library inscription, Lin Plaza & Wang Yuanxing steles, C–G teaching block codes, and North/Phoenix dorm signage — are stored as pre-extruded watertight 3D polygon descriptors. No runtime font files are required inside Blender.
- **Non-destructive surgical patching (`blender/v126_central_courts.py`)**: Rather than mutating frozen `campus_grounds_v4.blend`, V12.6 applies in-memory `bmesh` refinements during master assembly: stripping 320 mistaken volleyball net triangles in the Pickleball zone and 72 oversized bench triangles on the Phoenix East central aisle, removing 4 invented East Gate grey pillars, deepening `V4_court_red` / `V4_court_teal` exclusively on `CG4_PhoenixSouth_Surfaces`, and inserting **75 watertight positive-volume `PB6_*` solids (900 tris)**.

---

## 3. 4.55M-Triangle Zero-Clipping & Pure-Campus Audit

Every trajectory change is verified offline (without launching Blender) against the exact assembled campus triangle soup using Embree ray-casting and closest-point checks:

| Metric | Measured V12.6 Value | Gate |
|---|---:|---|
| Total scene triangles | **4,551,088** across **1,922** surfaces | >= 4,550,000 |
| Dense Hermite segments audited | **7,196** (7,197 samples) | >= 7,196 |
| Trajectory intersections (`crossings`) | **0** | == 0 |
| Minimum surface clearance | **2.828 m** (F72.75 vs. South Gate bridge deck) | > 1.2 m |
| West Gate pillar prism clearance | **4.398 m** (mesh nearest **4.344 m**) | >= 3.5 m |
| Terrain / Building / Bridge clearance | **2.795 m / 3.644 m / 7.329 m** | > 1.2 m |
| Off-campus eastern forest in F1316 | **0 / 1,389** (`look_vec_esz = [-0.9583, 0.0128, -0.2856]`) | == 0 |
| Loop closure (`F1` vs. `F1800`) | **0.0 m / 0.0 deg / 0.0 m/s / 0.0 mm** | < 1e-7 |
| Egret Lake low-altitude transit | **1.37 s** (41 frames) | <= 3.5 s |
| Daylight Main Tower rooftop visibility | **99.18%** min (F120–F254) | > 95% |

- **Self-contained periodic camera design (`blender/v126_flight.py`)**: 13 landmark spans separated by smooth speed-ramped climbing bows (`ramp()` + `sin(pi*u)^2` vertical lead so roofs clear before banking), unwrapped yaw with circular Gaussian smoothing (`mode='wrap'`), ensuring exact `C2`-smooth `F1 == F1800` closure.
- **Deterministic planting filter (`blender/v126_site.py`)**: Uses Shapely hull sight-cone filtering on top of `v12_west.py` to remove only tall trees blocking the Zijing canteen signs, Central Courts apron, and Phoenix South fence, while preserving all remaining campus groves.

---

## 4. Sealed `0444` Single-Master + 3-Worker Anti-Flicker Architecture

Running multiple independent scene-build processes in parallel causes subtle floating-point, RNG, or material divergences that manifest as **modulo-2 / modulo-3 frame flickering** at 30 fps. V12.6 eliminates that by construction:

1. **Single-process master build & immutable seal**: `assemble_full_campus_v126_showcase.py` runs once with `PYTHONHASHSEED=120`, packs all textures, verifies 0 unpacked files and 0 legacy retail objects, writes `hqu_v126_master.blend`, computes its SHA-256, and locks it with **`chmod 0444`**.
2. **Warmup & adaptive worker fan-out (`blender/v126_cloud.py`)**: A single-process `F1` warmup initializes OptiX/OIDN kernels. Host RAM is inspected across `/proc/meminfo` and cgroup limits:
   - `RAM > 20 GiB` -> **3 parallel OptiX workers**
   - `RAM <= 20 GiB` -> **2 parallel OptiX workers**
   Workers render strictly interleaved frames (`(i - 1) % n == w`) from the read-only sealed master with `use_animated_seed = False` and fixed seed `120520`.
3. **Cross-worker pixel consistency probe (F605)**: Every worker renders frame `605` before contributing to final output. `probe_gate()` rejects the run if any pair exceeds `mean > 0.22/255` or `60x60 peak_tile > 1.5/255`. Actual V12.6 L4 measurements:
   - `W0 vs W1`: `mean = 0.01619`, `peak_tile = 0.03278`
   - `W0 vs W2`: `mean = 0.01621`, `peak_tile = 0.03713`
   - `W1 vs W2`: `mean = 0.01615`, `peak_tile = 0.03444`
4. **Temporal `mod2`/`mod3` & loop verification (`blender/v126_finish.py`)**: Measures 8-bit Y-plane `mod2_spread`, `mod3_spread`, `mod2_global`, `mod3_global`, local `60x60` tile alternation, duplicate frames, and `F1 <-> F1800` pixel delta:
   - Original 1,800 PNG frames: `mod2_spread = 0.00586`, `mod3_spread = 0.05645`, `duplicate_frames = []`, `loop_mean = 0.00000193`, `loop_tile = 0.00029`.
   - When high-frequency periodic colonnades/fences triggered local edge aliasing (`tile(14, 0)` on `F1435–1437`), single-process consecutive re-rendering matched the 3-worker frames to **`0.0172–0.0186 / 255`**, proving zero multi-worker flicker and pure geometric spatial aliasing.

---

## 5. Colab T4/L4 Low-RAM Pipeline & Post Compositing

- **Measured cloud run**: NVIDIA L4 (23,034 MiB VRAM) + 52.96 GiB RAM, Blender `5.2.0` Cycles OptiX **48 samples** (beauty) + **12 samples** (107 clay wireframe frames), `~4h 57m` end-to-end, **`15.27` Colab Compute Units**.
- **Segment-resumable rendering**: `FRAME_START`/`FRAME_END` support pausing and resuming across sessions; existing PNGs are verified via magic header, `IEND` trailer, dimensions, and Pillow `load()` against `raw_master.sha256` before being skipped.
- **Way-A clay wireframe & directional golden scan (`blender/v126_scan.py`)**: Material override renders ceramic-white diffuse with pixel-width CAD wireframes (`0.58 px`). Float linear-light compositing blends clay and beauty along a diagonal warm-gold scan line (`slope = -0.335`, peak alignment error `0.5625 px`, zero far-field error) across `F30–F84` and reverses smoothly across `F1776–F1800`.
- **9-card CJK HUD (`blender/v126_hud.py`)**: Pre-verified via `fontTools` against `NotoSansSC-VF.ttf` (`138 / 138` glyphs present, zero tofu).
- **Copyright-free audio design (`blender/v126_finish.py`)**: Defaults to clean silent 60.000s 1080p 30fps CBR 18 Mbps H.264 High MP4 (`-an`); optional user-supplied royalty-free audio is enabled via `HQU_BGM_PATH`.

---

## 6. Three.js 2-Level LOD WebGL Explorer (`web/`)

- **Pure on-campus data**: `web/public/data/campus.json` is filtered to strictly the **69 on-campus buildings** (353 off-campus blocks stripped). `blenderCampusLoader.ts` removes `city_skyline.glb` from every mode and adds runtime visibility guards.
- **Uniform cubic B-spline elevation (`terrainElevation.ts` & `terrainGrid.ts`)**: Shares the exact same `3 m` packed elevation grid and pad flattening formula as Blender's `v11_layout.py`, eliminating ground/foundation mismatch between offline renders and WebGL.
- **3-stage streaming (`blenderCampusLoader.ts`)**:
  - **Stage 0**: `campus_lod0_shell[_clay].glb` + `campus_city_context_v4.glb` (East Gate, dock, 8 bridges) + `foliage_assets.glb` bring all 69 buildings online rapidly.
  - **Stage 1 / 2**: Remaining 13 V4 Meshopt/Draco hero packs stream dynamically prioritized by camera frustum and distance. Each pack atomically hides its matching `LOD0_<group>` node on the exact same frame to prevent overlap or popping.
- **Procedural campus ecology & lighting**: `campusFloraV10.ts` populates 5,173 instanced trees/shrubs respecting building/plaza/vista exclusions, paired with `lakeReflection.ts`, `waterShader.ts`, `skySystem.ts`, and 5 real-time lighting presets (Dawn / Day / Golden / Sunset / Night).
- **Subpath-safe deployment**: Configured with `vite.config.ts` `base: './'`, `import.meta.env.BASE_URL` asset resolution, and a subpath-safe Service Worker (`public/sw.js`) for instant GitHub Pages or local hosting.
