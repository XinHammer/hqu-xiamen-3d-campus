# Contributing to `hqu-xiamen-3d-campus`

Thank you for helping improve this pure on-campus 1:1 3D reconstruction of Huaqiao University (Xiamen Campus).

## Core Principles

1. **Pure On-Campus Scope**: Contributions must strictly stay within the 69 on-campus buildings and campus grounds. Do **not** add off-campus city skyline meshes, urban village blocks, or speculative third-party storefronts.
2. **Zero Copyrighted Media & Zero Privacy Leakage**:
   - Never commit `.m4a`, `.mp3`, `.wav`, or other copyrighted music files.
   - Never commit raw personal drone footage, street photos (which may contain EXIF GPS coordinates, faces, or license plates), personal emails, real names, or local absolute paths (`C:\...`, `D:\...`).
   - Use `Path(__file__).resolve()` relative paths in Python and `import.meta.env.BASE_URL` in web code.
3. **Watertight Metric Geometry**: All new Blender V4 solids should be positive-volume, manifold, watertight meshes built in metres through `blender/modules/hero_geometry_v4.py`.
4. **Dual Licensing**:
   - Code contributions are accepted under the **MIT License** (`LICENSE`).
   - 3D geometry/asset contributions are accepted under **CC BY-NC 4.0** (`LICENSE-ASSETS`).

## Verification Checklist Before Opening a PR

```bash
# 1. Python syntax check
python -m compileall -q blender

# 2. Trajectory & host scheduler unit tests (no Blender needed)
python blender/v126_flight.py
python blender/v126_host_test.py

# 3. Web frontend type check & production build
cd web && npm ci && npm run build
```

Keep PRs focused, include before/after metrics (triangle count, clearance, or build size), and describe how you verified your changes without launching heavy renders in CI.
