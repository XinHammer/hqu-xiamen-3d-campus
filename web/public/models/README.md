# GLB Models Directory (GitHub Releases Asset Pack)

Large binary `.glb` models are excluded from the Git repository to keep clone sizes fast.
Even without downloading them, the web app renders the full campus terrain, Egret Lake reflections, road network, plazas, and 5,173 procedural trees out of the box.

To enable all **69 pure on-campus V4 high-detail buildings** (13 hero groups + LOD0 shell + clay mode + foliage assets):

1. Download **`hqu-campus-glb-assets.zip`** (~50 MB uncompressed, 31 pure on-campus `.glb` files, zero off-campus city blocks) from this repository's **GitHub Releases** page.
2. Verify its SHA-256 checksum against `SHA256SUMS.txt` on the Releases page.
3. Extract the archive into `web/public/` so the layout looks like:

```text
web/public/models/
├── foliage_assets.glb
└── v7/
    ├── campus_city_context_v4.glb
    ├── campus_city_context_v4_clay.glb
    ├── campus_lod0_shell.glb
    ├── campus_lod0_shell_clay.glb
    ├── hero_academic_labs_v4.glb
    ├── ... (30 files total in v7/)
```

4. Run `npm run dev` (or `npm run build` for static hosting / GitHub Pages).
