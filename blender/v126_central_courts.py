"""Aerial-verified surgical patches for V12.6 Sports Courts (Central & Phoenix East/South).

Applies watertight metric geometry & material refinements in memory without modifying frozen
campus_grounds_v4.blend:
  1. Central Sports Courts (CG4_Courts_*, aerial-verified):
     - Strips the 4 mistaken 2.24 m volleyball nets inside the Pickleball zone from CG4_Courts_Equipment.
     - Adds 8 crisp white Pickleball center service lines dividing each backcourt into L/R boxes.
     - Adds 4 authentic 0.91 m low black T-base portable Pickleball net assemblies.
     - Adds crisp yellow inner training/short-court lines on the 2 Green/Slate Tennis Courts.
  2. Phoenix East & Phoenix South Refinements (aerial-verified):
     - Removes the 4 invented East Gate grey pillar objects ('East gate granite' / 'East gate cap')
       created by assemble_full_campus_v11.py site() on the lane between the two court complexes.
     - Strips the 6 oversized wide white bench blocks (0.92 m wide) on the Phoenix East central green
       aisle from CG4_PhoenixEast_Courts_Props and replaces them with 9 authentic slim two-part white
       stone benches (0.48 m x 1.96 m seat slab on twin recessed stone legs, aerial-verified).
     - Copies and deepens V4_court_red & V4_court_teal exclusively on CG4_PhoenixSouth_Surfaces to rich
       matte brick-red + deep emerald-green (aerial-verified, zero grazing pink glare, leaving
       CG4_Courts_Surfaces in F1220 100% untouched).
"""
import math
import numpy as np

# 1. Central Sports Courts StripFrame (matching campus_grounds_v4.py build_sports_courts)
OX, OZ = 4.85, -21.18
_UX_RAW, _UZ_RAW = 93.35 - 4.85, 72.36 - (-21.18)
_LEN = math.hypot(_UX_RAW, _UZ_RAW)
UX, UZ = _UX_RAW / _LEN, _UZ_RAW / _LEN
NX, NZ = -UZ, UX  # +v in campus (East, South)

# 2. Phoenix East Basketball Courts StripFrame (matching campus_grounds_v4.py Module 5B)
PE_OX, PE_OZ = 533.5, 37.5
_PE_UX_RAW, _PE_UZ_RAW = -3.0, -74.0
_PE_LEN = math.hypot(_PE_UX_RAW, _PE_UZ_RAW)
PE_UX, PE_UZ = _PE_UX_RAW / _PE_LEN, _PE_UZ_RAW / _PE_LEN
PE_NX, PE_NZ = -PE_UZ, PE_UX  # +v = ENE across the 3 court columns
PE_PAD_Z = 9.80  # Exact pad elevation of CG4_PhoenixEast_Courts_* after v.lift(xy, v.pads())
PE_OLD_BENCH_V = (6.5, 13.5, 20.5, 28.5, 35.5, 42.5)
PE_NEW_BENCH_V = (4.2, 9.2, 14.2, 19.6, 24.6, 29.6, 34.8, 39.8, 44.8)  # 9 slim benches clear of poles (1.2,16.8,32.2,47.8)

FACES = np.array([[0, 3, 2, 1], [4, 5, 6, 7], [0, 1, 5, 4], [1, 2, 6, 5], [2, 3, 7, 6], [3, 0, 4, 7]], dtype='i')
TRIS = np.vstack([FACES[:, [0, 1, 2]], FACES[:, [0, 2, 3]]])


def court_pt(u, v, h):
    """Return campus (East, South, Elevation) coordinates on Central Courts StripFrame."""
    return (OX + u * UX + v * NX, OZ + u * UZ + v * NZ, float(h))


def es_to_uv(e, s):
    de, ds = e - OX, s - OZ
    return de * UX + ds * UZ, de * NX + ds * NZ


def pe_court_pt(u, v, h):
    """Return campus (East, South, Elevation) coordinates on Phoenix East StripFrame."""
    return (PE_OX + u * PE_UX + v * PE_NX, PE_OZ + u * PE_UZ + v * PE_NZ, float(h))


def pe_es_to_uv(e, s):
    de, ds = e - PE_OX, s - PE_OZ
    return de * PE_UX + ds * PE_UZ, de * PE_NX + ds * PE_NZ


def is_old_pickleball_net(centroids_es_z):
    """Mask for the 4 mistaken 2.24m volleyball nets inside the Pickleball zone (u in [28.5,49.5], v in [5.5,40.0])."""
    u, v = es_to_uv(centroids_es_z[:, 0], centroids_es_z[:, 1])
    return (u >= 28.5) & (u <= 49.5) & (v >= 5.5) & (v <= 40.0) & (centroids_es_z[:, 2] > 0.22)


def is_old_phoenix_bench(centroids_es_z):
    """Mask for ONLY the 6 oversized wide white blocks on Phoenix East central green aisle (u=36.5, z<10.60)."""
    u, v = pe_es_to_uv(centroids_es_z[:, 0], centroids_es_z[:, 1])
    near_old_v = np.zeros(len(u), dtype=bool)
    for vb in PE_OLD_BENCH_V:
        near_old_v |= (np.abs(v - vb) < 1.05)
    return (u >= 35.8) & (u <= 37.2) & near_old_v & (centroids_es_z[:, 2] < PE_PAD_Z + 0.80)


def solids():
    """Return list of (name, mat_key, 8x3 campus-ESZ vertices) watertight boxes."""
    result = []

    def box(tag, mat, u0, u1, v0, v1, z0, z1, pt_fn=court_pt):
        assert u1 > u0 and v1 > v0 and z1 > z0
        # Counter-clockwise in Blender (E, -S) -> outward-facing positive-volume box
        xyz = np.array([pt_fn(x, y, z) for z in (z0, z1) for x, y in ((u0, v0), (u0, v1), (u1, v1), (u1, v0))])
        result.append(('PB6_' + tag, mat, xyz))

    z_apron = 0.160
    z_l0, z_l1 = z_apron + 0.001, z_apron + 0.024

    # ------------------------------------------------------------------
    # 1. 4 Blue/Pink Pickleball Courts (2x2 Grid, u=28.5..49.5, v=5.5..40.0)
    # ------------------------------------------------------------------
    vb_u0, vb_u1, vb_v0, vb_v1 = 28.5, 49.5, 5.5, 40.0
    u_mid_vb = 0.5 * (vb_u0 + vb_u1)
    v_mid_vb = 0.5 * (vb_v0 + vb_v1)

    for cu0, cu1 in ((vb_u0, u_mid_vb), (u_mid_vb, vb_u1)):
        for cv0, cv1 in ((vb_v0, v_mid_vb), (v_mid_vb, vb_v1)):
            iu0, iu1 = cu0 + 1.35, cu1 - 1.35
            iv0, iv1 = cv0 + 1.65, cv1 - 1.65
            um = 0.5 * (iu0 + iu1)
            vm = 0.5 * (iv0 + iv1)
            # 1a. Crisp white Pickleball Center Service Lines (backcourt L/R split, aerial-verified)
            lw = 0.085
            box('Markings', 'line_white', um - lw * 0.5, um + lw * 0.5, iv0 + 0.05, vm - 2.55, z_l0, z_l1)
            box('Markings', 'line_white', um - lw * 0.5, um + lw * 0.5, vm + 2.55, iv1 - 0.05, z_l0, z_l1)

            # 1b. Authentic 0.91m Low Black T-Base Portable Pickleball Net (aerial-verified)
            u0_n, u1_n = iu0 - 0.36, iu1 + 0.36
            for u_end in (u0_n, u1_n):
                box('Nets', 'frame_dark', u_end - 0.055, u_end + 0.055, vm - 0.62, vm + 0.62, z_apron + 0.002, z_apron + 0.055)
                box('Nets', 'frame_dark', u_end - 0.042, u_end + 0.042, vm - 0.042, vm + 0.042, z_apron + 0.055, z_apron + 0.925)
            box('Nets', 'frame_dark', u0_n + 0.042, u1_n - 0.042, vm - 0.032, vm + 0.032, z_apron + 0.025, z_apron + 0.072)
            box('Nets', 'frame_dark', um - 0.028, um + 0.028, vm - 0.028, vm + 0.028, z_apron + 0.072, z_apron + 0.865)
            box('Nets', 'net_dark', u0_n + 0.042, u1_n - 0.042, vm - 0.012, vm + 0.012, z_apron + 0.072, z_apron + 0.865)
            box('Nets', 'line_white', u0_n + 0.042, u1_n - 0.042, vm - 0.024, vm + 0.024, z_apron + 0.865, z_apron + 0.925)

    # ------------------------------------------------------------------
    # 2. 2 Green/Slate Tennis Courts Yellow Training/Short-Court Overlay Lines (aerial-verified)
    # ------------------------------------------------------------------
    tn_u0, tn_u1, tn_v0, tn_v1 = 50.0, 79.5, 5.5, 40.0
    u_mid_tn = 0.5 * (tn_u0 + tn_u1)
    vc_tn = 0.5 * (tn_v0 + tn_v1)
    hw, hl = 10.97 * 0.5, 23.77 * 0.5
    yw = 0.068
    for cu0, cu1 in ((tn_u0, u_mid_tn), (u_mid_tn, tn_u1)):
        uc = 0.5 * (cu0 + cu1)
        yu0, yu1 = uc - hw + 0.45, uc + hw - 0.45
        yv0, yv1 = vc_tn - hl + 1.40, vc_tn + hl - 1.40
        box('YellowLines', 'line_yellow', yu0 - yw * 0.5, yu0 + yw * 0.5, yv0, yv1, z_l0, z_l1)
        box('YellowLines', 'line_yellow', yu1 - yw * 0.5, yu1 + yw * 0.5, yv0, yv1, z_l0, z_l1)
        for dv_y in (-4.80, 4.80):
            box('YellowLines', 'line_yellow', yu0 + 0.04, yu1 - 0.04, vc_tn + dv_y - yw * 0.5, vc_tn + dv_y + yw * 0.5, z_l0, z_l1)

    # ------------------------------------------------------------------
    # 3. 9 Slim White Stone Benches on Phoenix East Central Green Aisle (aerial-verified)
    #    Replaces the 6 oversized 0.92m wide blocks with authentic 0.48m x 1.96m two-part benches.
    # ------------------------------------------------------------------
    z_pe_floor = PE_PAD_Z + z_apron  # 9.960 m exact flush on CG4_PhoenixEast_Courts_Surfaces green aisle
    for vb in PE_NEW_BENCH_V:
        # Slim white granite seat slab (0.48 m wide x 1.96 m long x 0.10 m thick)
        box('PhoenixBenches', 'bench_stone', 36.5 - 0.24, 36.5 + 0.24, vb - 0.98, vb + 0.98,
            z_pe_floor + 0.36, z_pe_floor + 0.46, pt_fn=pe_court_pt)
        # Twin recessed stone support legs underneath (0.34 m wide x 0.22 m long x 0.36 m tall)
        for lv in (-0.64, 0.64):
            box('PhoenixBenches', 'bench_base', 36.5 - 0.17, 36.5 + 0.17, vb + lv - 0.11, vb + lv + 0.11,
                z_pe_floor, z_pe_floor + 0.36, pt_fn=pe_court_pt)

    return result


def build(v):
    """Apply in-memory Central & Phoenix sports court patches during Colab master assembly."""
    from collections import defaultdict
    import bpy, bmesh

    # 1. Strip ONLY the 4 mistaken 2.24m volleyball nets inside the Pickleball zone from CG4_Courts_Equipment.
    removed_nets = 0
    for ob in list(v.scene.objects):
        if ob.type != 'MESH' or not ob.name.startswith('CG4_Courts_Equipment'):
            continue
        bm = bmesh.new()
        bm.from_mesh(ob.data)
        mat_w = ob.matrix_world
        to_del = []
        for f in bm.faces:
            c = mat_w @ f.calc_center_median()
            u, vv = es_to_uv(c.x, -c.y)
            if 28.5 <= u <= 49.5 and 5.5 <= vv <= 40.0 and c.z > 0.22:
                to_del.append(f)
        if to_del:
            bmesh.ops.delete(bm, geom=to_del, context='FACES')
            bm.to_mesh(ob.data)
            ob.data.update()
            removed_nets += len(to_del)
        bm.free()
    assert removed_nets > 0, 'Expected mistaken 2.24m nets in CG4_Courts_Equipment to be stripped'

    # 2. Remove the 4 invented East Gate grey pillar objects ('East gate granite' & 'East gate cap')
    #    created in assemble_full_campus_v11.py site() on the narrow lane between Phoenix East & South (aerial-verified).
    removed_gate = 0
    for ob in list(v.scene.objects):
        if ob.name.startswith(('East gate granite', 'East gate cap')):
            data_ref = ob.data
            bpy.data.objects.remove(ob, do_unlink=True)
            if data_ref and data_ref.users == 0:
                bpy.data.meshes.remove(data_ref)
            removed_gate += 1
    assert removed_gate >= 4, f'Expected >=4 invented East gate pillar objects removed, got {removed_gate}'

    # 3. Strip ONLY the 6 oversized wide white bench blocks from CG4_PhoenixEast_Courts_Props (aerial-verified).
    removed_benches = 0
    for ob in list(v.scene.objects):
        if ob.type != 'MESH' or not ob.name.startswith('CG4_PhoenixEast_Courts_Props'):
            continue
        bm = bmesh.new()
        bm.from_mesh(ob.data)
        mat_w = ob.matrix_world
        to_del = []
        for f in bm.faces:
            c = mat_w @ f.calc_center_median()
            u, vv = pe_es_to_uv(c.x, -c.y)
            if 35.8 <= u <= 37.2 and c.z < PE_PAD_Z + 0.80 and any(abs(vv - vb) < 1.05 for vb in PE_OLD_BENCH_V):
                to_del.append(f)
        if to_del:
            bmesh.ops.delete(bm, geom=to_del, context='FACES')
            bm.to_mesh(ob.data)
            ob.data.update()
            removed_benches += len(to_del)
        bm.free()
    assert removed_benches > 0, 'Expected 6 oversized wide bench blocks in CG4_PhoenixEast_Courts_Props to be stripped'

    # 4. Copy & deepen V4_court_red & V4_court_teal EXCLUSIVELY on CG4_PhoenixSouth_Surfaces (aerial-verified)
    #    Leaves CG4_Courts_Surfaces (F1220) original materials 100% untouched!
    south_overrides = {
        'V4_court_red': ((0.245, 0.052, 0.044, 1.0), 0.88, 0.14),   # Deep matte brick terracotta-red surround
        'V4_court_teal': ((0.032, 0.145, 0.088, 1.0), 0.88, 0.14),  # Deep saturated emerald-green playing floor
    }
    cloned_cache = {}
    updated_south_mats = 0
    for ob in list(v.scene.objects):
        if ob.type != 'MESH' or not ob.name.startswith('CG4_PhoenixSouth_Surfaces'):
            continue
        for slot in ob.material_slots:
            orig = slot.material
            if not orig:
                continue
            for prefix, (rgba, rough, spec) in south_overrides.items():
                if orig.name.startswith(prefix):
                    if prefix not in cloned_cache:
                        mat_copy = orig.copy()
                        mat_copy.name = prefix + '_phx_south'
                        if mat_copy.use_nodes and mat_copy.node_tree:
                            bs = mat_copy.node_tree.nodes.get('Principled BSDF')
                            if bs:
                                bs.inputs['Base Color'].default_value = rgba
                                bs.inputs['Roughness'].default_value = rough
                                if 'Specular IOR Level' in bs.inputs:
                                    bs.inputs['Specular IOR Level'].default_value = spec
                        cloned_cache[prefix] = mat_copy
                    slot.material = cloned_cache[prefix]
                    updated_south_mats += 1
                    break
    assert len(cloned_cache) == 2 and updated_south_mats >= 2, (cloned_cache, updated_south_mats)

    # 5. Build watertight PB6_* solids batched by (tag, material)
    colors = {
        'line_white': ((0.94, 0.94, 0.93), 0.75),
        'line_yellow': ((0.92, 0.78, 0.22), 0.75),
        'frame_dark': ((0.10, 0.11, 0.12), 0.42),
        'net_dark': ((0.07, 0.08, 0.09), 0.75),
        'bench_stone': ((0.84, 0.83, 0.80), 0.78),
        'bench_base': ((0.68, 0.67, 0.64), 0.82),
    }
    mats = {k: v.material('PB6_' + k, c, r) for k, (c, r) in colors.items()}
    batches = defaultdict(list)
    for name, mat, p in solids():
        batches[(name, mat)].append(p)
    for (name, mat), parts in batches.items():
        verts = (np.vstack(parts) * [1, -1, 1]).tolist()
        faces = np.vstack([FACES + 8 * i for i in range(len(parts))]).tolist()
        v.make_mesh(f'{name}_{mat}', verts, faces, [mats[mat]])
    print(
        'V12.6 sports patch: stripped', removed_nets, 'old net faces,', removed_benches,
        'wide bench faces,', removed_gate, 'invented East gate objs; deepened', len(cloned_cache),
        'PhoenixSouth mats; added', len(solids()), 'watertight solids', flush=True
    )
    return len(batches)
