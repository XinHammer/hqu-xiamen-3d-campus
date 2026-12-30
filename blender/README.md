# Blender V4 Modular Geometry & V12.6 Cycles Pipeline

This directory contains the clean, relative-path **V4 architectural modeling modules** and the **V12.6 Colab Cycles OptiX showcase pipeline** for Huaqiao University Xiamen Campus (pure on-campus scope).

## Directory Layout

- `modules/` — 15 modular watertight V4 building scripts (`south_gate_v4.py`, `admin_tower_v4.py`, `library_v4.py`, `corridor_v4.py`, `wangyuanxing_v4.py`, `west_gate_v4.py`, `academic_labs_v4.py`, `teaching_cg_v4.py`, `lin_plaza_v4.py`, `phoenix_dorms_v4.py`, `sports_music_v4.py`, `north_dorms_v4.py`, `campus_grounds_v4.py`) plus shared base (`hero_geometry_v4.py`, `hero_materials_v4.py`) and 11 vectorized 3D calligraphy/signage JSON meshes (including Liao Chengzhi's `hqu_inscription_v4.json`).
- `builders/` — 13 headless Blender 5.2+ `.blend`/Draco-`.glb` export scripts. All default to writing into `../build_out/`.
- `data/` — Public CC0 Poly Haven manifest (`polyhaven_manifest.json`), precomputed 1,800-frame seamless camera trajectory (`flight.npy`), and deterministic planting/lamp placements (`v11_sites.npz`).
- `assemble_full_campus_v11.py` & `assemble_full_campus_v126_showcase.py` — Cloud-only Cycles 5.2 master scene builder (`chmod 0444` sealed single-master architecture).
- `v126_flight.py` — Self-contained 13-span periodic Hermite/Gaussian-smoothed 60s trajectory generator (`--save` optional).
- `v126_central_courts.py` & `v126_site.py` — In-memory aerial-verified sports court & vegetation surgical patches.
- `v126_hud.py`, `v126_scan.py`, `v126_metrics.py`, `v126_finish.py`, `v126_cloud.py` — 9-card CJK HUD compositor (138/138 glyphs), Way-A clay wireframe golden scan-line float compositor, temporal anti-flicker gate, optional user BGM muxing, and adaptive 2/3-worker OptiX orchestrator.
- `v126_host_test.py` — Local Python regression test suite (no Blender required).
- `make_v126_release_bundle.py` — Reproducible CLI packager for `hqu-v126-colab-bundle.zip` (zero copyrighted audio).

## Local Checks (No Blender Required)

```bash
python blender/v126_flight.py
python blender/v126_host_test.py
python blender/v126_scan.py
```

## Exporting V4 Modules (Blender 5.2+)

```bash
blender -b --factory-startup --python-exit-code 1 -P blender/builders/build_v4_hero.py -- --variant both
blender -b --factory-startup --python-exit-code 1 -P blender/builders/build_library_v4.py -- --variant both
```

## Packaging for Google Colab

Obtain the 13 `*_v4.blend` scenes (exported locally or from GitHub Releases) and SIL OFL `NotoSansSC-VF.ttf`:

```bash
python blender/make_v126_release_bundle.py \
  --scenes-dir build_out/blender/scenes \
  --font /path/to/NotoSansSC-VF.ttf \
  --output-zip hqu-v126-colab-bundle.zip \
  --update-notebook colab/HQU_Xiamen_V12_6_Colab.ipynb
```
