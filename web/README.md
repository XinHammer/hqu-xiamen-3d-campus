# HQU Xiamen Campus — Three.js Interactive 3D Explorer

Pure on-campus 1:1 WebGL interactive walkthrough built with **Three.js + TypeScript + Vite**.

## Highlights

- **Pure On-Campus Scope**: Filtered `public/data/campus.json` includes only the **69 on-campus buildings** (zero off-campus city skyline or urban village blocks).
- **2-Level LOD + Frustum-Prioritized Streaming**: Loads `campus_lod0_shell` first for instant campus overview, then streams all 13 V4 Meshopt/Draco hero packs based on camera frustum and distance.
- **5 Time-of-Day Presets & Clay Toggle**: Dawn / Day / Golden Hour / Sunset / Night (with warm campus facade uplights and rooftop signage glow), plus instant switch between textured PBR and pure white architectural clay.
- **4 Camera Modes**: First-Person Walk (`1`), Third-Person Roam (`2`), Drone Fly (`3`), and Auto Cinema (`4`).
- **GitHub Pages Ready**: Configured with `base: './'` and subpath-safe Service Worker caching.

## Quick Start

```bash
cd web
npm install
# Download hqu-campus-glb-assets.zip from GitHub Releases and extract into web/public/
npm run dev
```

For a production build:

```bash
npm run build
npm run preview
```

See [public/models/README.md](./public/models/README.md) for the exact GLB extraction layout.

## Controls

| Key | Action |
|---|---|
| `WASD` | Move |
| Mouse Drag | Look around |
| `Shift` | Sprint / faster fly |
| `E` / `Q` / `C` | Ascend / descend (drone mode) |
| `1`–`4` | Walk / Roam / Drone / Cinema |
| `T` | Landmark quick teleport |
| `V` | Toggle procedural vegetation |
| `L` / `M` | Toggle building labels / minimap |
| `H` | Pure recording mode (hide UI) |
| `F` | Fullscreen |
