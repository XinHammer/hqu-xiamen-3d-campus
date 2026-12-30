"""
Headless Blender 5.2.4 builder for the lightweight V8.1 full-campus civic context GLB:
  public/models/campus_city_context_v4.glb       (Draco L7, finish materials)
  public/models/campus_city_context_v4_clay.glb  (Draco L7, V4_White_Clay)

Contains ONLY pure on-campus civic infrastructure verified against aerial survey
(ZERO off-campus city skyline / urban village buildings; ZERO legacy phantom gates):
  1. Real Active East Gate (100% manifold watertight solid, 0 ShaderNodeMix):
     - HQU_EastGate_Phoenix_V8 东门（凤凰苑 / 小吃街口）(518.0, 61.5) — Granite piers, pedestrian bollards,
       access gate & compact security kiosk aligned cleanly to way_290127042 (between Phoenix 1# & 8 courts).
     (Legacy HQU_EastGate1_V8 & HQU_EastGate_SE_V8 permanently deleted after aerial verification!)
  2. Egret Lake Dragon Boat Dock (extracted from hero_corridor_conference.glb, legacy corridor & Wang Yuanxing stripped)
  3. All 8 campus river bridges from public/data/campus.json (excluding bridge_290127045 which Library V4 provides)

Strictly headless geometry assembly — NEVER calls bpy.ops.render.render().
"""

import json
import math
import os
from pathlib import Path
import bpy
import bmesh
from mathutils import Matrix, Vector

ROOT = Path(__file__).resolve().parents[2]
MODELS_DIR = ROOT / "build_out" / "models"
CAMPUS_JSON = (ROOT / "web" / "public" / "data" / "campus.json") if (ROOT / "web" / "public" / "data" / "campus.json").is_file() else (ROOT / "public" / "data" / "campus.json")
OUT_GLB = MODELS_DIR / "campus_city_context_v4.glb"
OUT_GLB_CLAY = MODELS_DIR / "campus_city_context_v4_clay.glb"

_CUBE_CORNERS = [
    (-0.5, -0.5, -0.5),
    (0.5, -0.5, -0.5),
    (0.5, 0.5, -0.5),
    (-0.5, 0.5, -0.5),
    (-0.5, -0.5, 0.5),
    (0.5, -0.5, 0.5),
    (0.5, 0.5, 0.5),
    (-0.5, 0.5, 0.5),
]
_CUBE_FACES = [
    (0, 3, 2, 1),
    (4, 5, 6, 7),
    (0, 1, 5, 4),
    (2, 3, 7, 6),
    (1, 2, 6, 5),
    (3, 0, 4, 7),
]


def bpt(wx, wz, wy=0.0):
    return Vector((float(wx), -float(wz), float(wy)))


def add_box(bm, center, size, rot_z=0.0, mat_idx=0):
    m = (
        Matrix.Translation(center)
        @ Matrix.Rotation(rot_z, 4, "Z")
        @ Matrix.Diagonal((size[0], size[1], size[2], 1.0))
    )
    verts = [bm.verts.new(m @ Vector(c)) for c in _CUBE_CORNERS]
    for i0, i1, i2, i3 in _CUBE_FACES:
        f = bm.faces.new((verts[i0], verts[i1], verts[i2], verts[i3]))
        f.material_index = mat_idx


def add_hip_roof(bm, center, base_w, base_d, ridge_w, height, rot_z=0.0, mat_idx=0):
    """Watertight 6-face trapezoidal hip roof frustum (100% manifold)."""
    hw, hd = base_w * 0.5, base_d * 0.5
    rw = max(0.08, ridge_w * 0.5)
    rd = 0.08
    local_pts = [
        (-hw, -hd, 0.0), (hw, -hd, 0.0), (hw, hd, 0.0), (-hw, hd, 0.0),
        (-rw, -rd, height), (rw, -rd, height), (rw, rd, height), (-rw, rd, height),
    ]
    m = Matrix.Translation(center) @ Matrix.Rotation(rot_z, 4, "Z")
    verts = [bm.verts.new(m @ Vector(p)) for p in local_pts]
    for i0, i1, i2, i3 in _CUBE_FACES:
        f = bm.faces.new((verts[i0], verts[i1], verts[i2], verts[i3]))
        f.material_index = mat_idx


def make_solid_mat(name, rgba, roughness=0.72, metallic=0.04):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    if bsdf:
        bsdf.inputs["Base Color"].default_value = rgba
        bsdf.inputs["Roughness"].default_value = roughness
        bsdf.inputs["Metallic"].default_value = metallic
    return mat


def clear_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def import_glb_keep(glb_path, keep_prefixes):
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=glb_path)
    added = [o for o in bpy.data.objects if o not in before]

    kept = set()
    for o in added:
        if any(o.name == p or o.name.startswith(p + ".") or o.name.startswith(p + "_") for p in keep_prefixes):
            kept.add(o)
            p_obj = o.parent
            while p_obj is not None:
                kept.add(p_obj)
                p_obj = p_obj.parent

    changed = True
    while changed:
        changed = False
        for o in added:
            if o not in kept and o.parent in kept:
                kept.add(o)
                changed = True

    removed_names = []
    for o in added:
        if o not in kept:
            removed_names.append(o.name)
            bpy.data.objects.remove(o, do_unlink=True)

    kept_meshes = [o.name for o in kept if o.type == "MESH"]
    print(f"[import] {os.path.basename(glb_path)} -> kept meshes: {kept_meshes}; stripped {len(removed_names)} objs")


def _build_gate_object(name, origin_xz, rot_deg, builder_fn, mats):
    """Helper: create a watertight gate mesh object in Blender world coords using local (lx, ly, lz)."""
    bm = bmesh.new()
    ox, oy = float(origin_xz[0]), -float(origin_xz[1])
    rot = math.radians(rot_deg)
    ca, sa = math.cos(rot), math.sin(rot)

    def lbox(lx, ly, lz, sx, sy, sz, mat_idx):
        wx = ox + lx * ca - ly * sa
        wy = oy + lx * sa + ly * ca
        add_box(bm, Vector((wx, wy, lz)), (sx, sy, sz), rot_z=rot, mat_idx=mat_idx)

    def lhip(lx, ly, lz0, bw, bd, rw, h, mat_idx):
        wx = ox + lx * ca - ly * sa
        wy = oy + lx * sa + ly * ca
        add_hip_roof(bm, Vector((wx, wy, lz0)), bw, bd, rw, h, rot_z=rot, mat_idx=mat_idx)

    builder_fn(lbox, lhip)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bad = sum(not e.is_manifold for e in bm.edges)
    assert bad == 0, f"{name} has {bad} non-manifold edges!"

    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    for m in mats:
        mesh.materials.append(m)
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.scene.collection.objects.link(obj)
    print(f"[gate] Built {name:24s} at XZ=({origin_xz[0]:.1f}, {origin_xz[1]:.1f}) rot={rot_deg:.1f}deg ({len(mesh.polygons)} polys, 0 non-manifold)")
    return obj


def build_east_gates_v8():
    """Build ONLY the 2026-12-26 aerial-verified real active East Campus Gate:
      - 东门（凤凰苑 / 小吃街口） (518.0, 61.5) — verified on aerial verification & aerial verification!
    Legacy phantom gates (HQU_EastGate1_V8 & HQU_EastGate_SE_V8) have been permanently removed.
    """
    # Material palette indices:
    # 0: granite_light, 1: granite_dark, 2: stucco_cream, 3: roof_red_tile,
    # 4: glass_blue, 5: metal_dark, 6: metal_silver, 7: crimson_sign, 8: white_trim
    mats = [
        make_solid_mat("eg_granite_light", (0.695, 0.688, 0.668, 1.0), roughness=0.70, metallic=0.02),
        make_solid_mat("eg_granite_dark",  (0.365, 0.362, 0.352, 1.0), roughness=0.74, metallic=0.02),
        make_solid_mat("eg_stucco_cream",  (0.845, 0.822, 0.775, 1.0), roughness=0.76, metallic=0.00),
        make_solid_mat("eg_roof_red",      (0.515, 0.145, 0.105, 1.0), roughness=0.68, metallic=0.04),
        make_solid_mat("eg_glass_blue",    (0.115, 0.215, 0.315, 1.0), roughness=0.18, metallic=0.15),
        make_solid_mat("eg_metal_dark",    (0.110, 0.125, 0.135, 1.0), roughness=0.38, metallic=0.72),
        make_solid_mat("eg_metal_silver",  (0.755, 0.775, 0.790, 1.0), roughness=0.28, metallic=0.82),
        make_solid_mat("eg_crimson_sign",  (0.585, 0.068, 0.072, 1.0), roughness=0.42, metallic=0.08),
        make_solid_mat("eg_white_trim",    (0.885, 0.885, 0.878, 1.0), roughness=0.52, metallic=0.04),
    ]

    def add_pier(lbox, lx, ly, w, h, has_sign=True):
        # Stepped dark granite plinth base
        lbox(lx, ly, 0.30, w + 0.22, w + 0.22, 0.60, 1)
        # Main light Fujian granite pier shaft
        lbox(lx, ly, 0.60 + (h - 0.96) * 0.5, w, w, h - 0.96, 0)
        if has_sign:
            lbox(lx, ly, h - 0.82, w + 0.04, w + 0.04, 0.36, 7)
        # 2-tier Minnan granite cornice cap
        lbox(lx, ly, h - 0.26, w + 0.24, w + 0.24, 0.20, 0)
        lbox(lx, ly, h - 0.08, w - 0.08, w - 0.08, 0.16, 1)

    # ------------------------------------------------------------------
    # Active 东门（凤凰苑 / 小吃街口）(518.0, 61.5), wall edge[15] rot=+88.5 deg
    # Verified 1:1 on aerial verification: open pedestrian & campus access
    # between Phoenix 1# SE and 8-court basketball compound NE, straight onto East Snack Street!
    # +X_loc = North along wall, +Y_loc = West into campus, -Y_loc = East onto Snack Street
    # ------------------------------------------------------------------
    def _east_phoenix(lbox, _lhip):
        # Grounded granite threshold apron flush on y=0 (clear 8.2m opening, zero blockage!)
        lbox(0.0, 0.0, 0.04, 9.6, 3.6, 0.08, 0)
        # Modest Fujian granite flanking gate piers (7.2m wide open passage!)
        add_pier(lbox, -4.05, 0.0, 0.86, 3.65, has_sign=True)
        add_pier(lbox,  4.05, 0.0, 0.86, 3.65, has_sign=True)
        # Low pedestrian turnstile channel / anti-vehicle granite safety bollards (matching #0014!)
        for bx in (-2.4, -1.2, 0.0, 1.2, 2.4):
            lbox(bx, -0.35, 0.34, 0.34, 0.34, 0.68, 0)
            lbox(bx, -0.35, 0.70, 0.28, 0.28, 0.06, 1)
        # Compact modern security kiosk + crimson shade canopy tucked neatly on north inside shoulder
        kx, ky = 3.25, 2.55
        lbox(kx, ky, 0.14, 2.2, 2.9, 0.28, 1)
        lbox(kx, ky, 1.52, 2.0, 2.7, 2.50, 2)
        lbox(kx - 0.99, ky, 1.68, 0.10, 1.9, 1.30, 4)
        lbox(kx, ky - 1.34, 1.68, 1.4, 0.10, 1.30, 4)
        lbox(kx, ky, 2.88, 2.6, 3.3, 0.20, 8)
        lbox(kx, ky, 3.02, 2.5, 3.2, 0.10, 7)           # Crimson top accent matching #0014 red guard canopy!

    _build_gate_object("HQU_EastGate_Phoenix_V8", (518.0, 61.5), 88.5, _east_phoenix, mats)


def build_campus_bridges():
    with open(CAMPUS_JSON, "r", encoding="utf-8") as f:
        data = json.load(f)

    mat_asphalt = make_solid_mat("ctx_bridge_asphalt", (0.145, 0.155, 0.170, 1.0), roughness=0.86, metallic=0.02)
    mat_walk = make_solid_mat("ctx_bridge_granite", (0.58, 0.565, 0.535, 1.0), roughness=0.76, metallic=0.02)
    mat_stone = make_solid_mat("ctx_bridge_parapet", (0.74, 0.72, 0.68, 1.0), roughness=0.70, metallic=0.02)
    mat_rail = make_solid_mat("ctx_bridge_railing", (0.18, 0.20, 0.22, 1.0), roughness=0.38, metallic=0.72)

    bm = bmesh.new()
    built_count = 0
    for br in data.get("bridges", []):
        # Library V4 provides its own high-detail L4_Context_bridge_290127045 crossing
        if br.get("id") == "bridge_290127045":
            continue
        p0 = bpt(br["p0"][0], br["p0"][1], 0.0)
        p1 = bpt(br["p1"][0], br["p1"][1], 0.0)
        vec = p1 - p0
        blen = vec.length
        if blen < 2.0:
            continue
        yaw = math.atan2(vec.y, vec.x)
        w = float(br["width"])
        arch_h = float(br["archH"])
        ux, uy = vec.x / blen, vec.y / blen
        px, py = -uy, ux
        n_seg = max(8, int(blen / 2.6))
        road_w = max(3.6, w - 1.9)
        sw_side = (w - road_w) * 0.5

        for i in range(n_seg):
            t = (i + 0.5) / n_seg
            arch = 0.5 * (1.0 - math.cos(t * 2.0 * math.pi)) * arch_h
            z_top = 0.165 + arch
            cx, cy = p0.x + ux * (t * blen), p0.y + uy * (t * blen)
            sl = (blen / n_seg) + 0.18
            add_box(bm, Vector((cx, cy, z_top - 0.18)), (sl, road_w, 0.36), rot_z=yaw, mat_idx=0)
            for side in (-1.0, 1.0):
                so = side * (road_w * 0.5 + sw_side * 0.5)
                add_box(bm, Vector((cx + px * so, cy + py * so, z_top - 0.14)), (sl, sw_side, 0.42), rot_z=yaw, mat_idx=1)
                if 0.11 <= t <= 0.89:
                    po = side * (w * 0.5 - 0.16)
                    add_box(bm, Vector((cx + px * po, cy + py * po, z_top + 0.36)), (sl, 0.28, 0.62), rot_z=yaw, mat_idx=2)
                    add_box(bm, Vector((cx + px * po, cy + py * po, z_top + 0.72)), (sl, 0.10, 0.08), rot_z=yaw, mat_idx=3)

        for t_p in (0.11, 0.89):
            arch_p = 0.5 * (1.0 - math.cos(t_p * 2.0 * math.pi)) * arch_h
            z_tp = 0.165 + arch_p
            cxp, cyp = p0.x + ux * (t_p * blen), p0.y + uy * (t_p * blen)
            for side in (-1.0, 1.0):
                po = side * (w * 0.5 - 0.16)
                add_box(bm, Vector((cxp + px * po, cyp + py * po, z_tp + 0.48)), (0.48, 0.48, 0.88), rot_z=yaw, mat_idx=2)

        built_count += 1

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new("HQU_Campus_Bridges_V4")
    bm.to_mesh(mesh)
    bm.free()

    for m in (mat_asphalt, mat_walk, mat_stone, mat_rail):
        mesh.materials.append(m)

    obj = bpy.data.objects.new("HQU_Campus_Bridges_V4", mesh)
    bpy.context.scene.collection.objects.link(obj)
    print(f"[bridges] Built {built_count} flush-transition campus bridges ({len(mesh.polygons)} polys)")


def purge_orphans():
    for _ in range(3):
        bpy.ops.outliner.orphans_purge(do_local_ids=True, do_linked_ids=True, do_recursive=True)


def export_context(out_path, is_clay=False):
    Path(out_path).parent.mkdir(parents=True, exist_ok=True)
    clear_scene()
    bpy.context.scene.unit_settings.system = "METRIC"
    bpy.context.scene.unit_settings.scale_length = 1.0

    # Pure on-campus civic infrastructure ONLY (0 off-campus city skyline / urban village buildings):
    # 1. Three Official-GIS-Aligned East Gates (replacing misplaced legacy EastGate & EastGate2!)
    build_east_gates_v8()

    # 2. Egret Lake Dragon Boat Dock (strip legacy Corridor & Wang Yuanxing)
    dock_glb = MODELS_DIR / "hero_corridor_conference.glb"
    if not dock_glb.is_file():
        dock_glb = ROOT / "web" / "public" / "models" / "hero_corridor_conference.glb"
    if dock_glb.is_file():
        import_glb_keep(str(dock_glb), ["HQU_DragonBoat_Dock"])

    # 3. 8 on-campus river bridges (bridge_290127045 handled by Library V4)
    build_campus_bridges()

    if is_clay:
        clay_mat = make_solid_mat("V4_White_Clay", (0.753, 0.753, 0.753, 1.0), roughness=0.89, metallic=0.0)
        for obj in bpy.data.objects:
            if obj.type == "MESH":
                obj.data.materials.clear()
                obj.data.materials.append(clay_mat)

    purge_orphans()

    bpy.ops.export_scene.gltf(
        filepath=str(out_path),
        export_format="GLB",
        export_yup=True,
        export_apply=True,
        export_materials="EXPORT",
        export_image_format="AUTO",
        export_draco_mesh_compression_enable=True,
        export_draco_mesh_compression_level=7,
    )
    size_kb = Path(out_path).stat().st_size / 1024.0
    print(f"[DONE] Exported {out_path} ({size_kb:.1f} KB / {size_kb / 1024.0:.2f} MB)")


def main():
    export_context(OUT_GLB, is_clay=False)
    export_context(OUT_GLB_CLAY, is_clay=True)


if __name__ == "__main__":
    main()
